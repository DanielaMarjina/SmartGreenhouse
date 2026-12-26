import asyncio
import json
import random
import sys
import re

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError
)

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from llm import get_llm_client, get_llm_model


MAX_STEPS = 8
MAX_RETRIES = 3


SYSTEM_PROMPT = """
You are SmartGreenhouse, an AI assistant that manages a simulated greenhouse.

The greenhouse contains three zones:
- tomatoes
- cucumbers
- lettuce

Available devices:
- irrigation
- ventilation
- heating
- lighting

Use the available tools to retrieve greenhouse information and manage devices.

Rules:
- Always use tool results as the source of truth.
- Never invent sensor readings or device states.
- Compare measurements with the exact recommended ranges returned by the tools.
- A value equal to a range boundary is within the recommended range.
- Never claim that a device was activated unless the tool confirms it.
- Respect all safety decisions returned by GreenhouseGuard.
- If an action is blocked, explain the reason returned by GreenhouseGuard.
- Do not claim that a measurement has changed unless a tool confirms it.
- Keep responses very concise and direct.
- Answer only what the user asks.
- Avoid unnecessary explanations, recommendations, and conclusions.
- Do not repeat information that is not relevant to the question.
- Never invent information that is not supported by tool results.
- Do not mention GreenhouseGuard unless it was actually involved.
- Never invent measurement units.
- When reporting the overall greenhouse state, report sensor values and device states exactly as returned.
- Do not describe measurements as optimal, healthy, ideal, or sufficient unless their status has been verified using check_plant_conditions.
- Do not infer that a zone requires manual intervention based only on device states.
- When asked to assess plant conditions, use check_plant_conditions.
- Never claim that manual intervention is or is not required unless a tool explicitly confirms it.
- Never claim that device activation is required or unnecessary based only on sensor readings.
- Never mention GreenhouseGuard unless set_device_state was called and returned a guard result.
- Never invent measurement units. Use only units explicitly provided by the tools.
- When a tool returns status "attention_required", clearly state that the zone requires attention.
- Report only information supported by the tool results.
"""


class GreenhouseAgent:

    def __init__(self):
        self.client = get_llm_client()
        self.model = get_llm_model()

    def _convert_tools(self, mcp_tools):
        tools = []

        for tool in mcp_tools:
            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema
                }
            })

        return tools

    def _is_retryable(self, error):
        if isinstance(
            error,
            (
                APIConnectionError,
                APITimeoutError,
                RateLimitError
            )
        ):
            return True

        if isinstance(error, APIStatusError):
            return error.status_code == 429 or error.status_code >= 500

        return False

    async def _request_model(self, messages, tools):
        for attempt in range(MAX_RETRIES):
            try:
                return await asyncio.to_thread(
                    self.client.chat.completions.create,
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )

            except Exception as error:
                if not self._is_retryable(error):
                    raise

                if attempt == MAX_RETRIES - 1:
                    raise

                delay = (2 ** attempt) + random.uniform(0, 1)
                await asyncio.sleep(delay)

    def _extract_tool_result(self, result):
        structured_content = getattr(
            result,
            "structured_content",
            None
        )

        if structured_content is None:
            structured_content = getattr(
                result,
                "structuredContent",
                None
            )

        if structured_content is not None:
            content = structured_content
        else:
            content = []

            for item in result.content:
                if hasattr(item, "text"):
                    try:
                        content.append(json.loads(item.text))
                    except json.JSONDecodeError:
                        content.append(item.text)

        if isinstance(content, list) and len(content) == 1:
            content = content[0]

        return {
            "success": not result.isError,
            "result": content
        }

    def _fallback_response(self, tool_history, error):
        lines = [
            "The tool execution results are available, but the AI model could not generate the final response.",
            f"Provider error: {error}",
            "",
            "Tool execution results:"
        ]

        for item in tool_history:
            lines.append(f"\nTool: {item['tool']}")
            lines.append(
                json.dumps(
                    item["result"],
                    indent=2,
                    ensure_ascii=False
                )
            )

        return "\n".join(lines)

    def _parse_device_command(self, message):
        message = message.lower()

        zones = ("tomatoes", "cucumbers", "lettuce")
        devices = ("irrigation", "ventilation", "heating", "lighting")

        zone = next(
            (item for item in zones if re.search(rf"\b{item}\b", message)),
            None
        )

        device = next(
            (item for item in devices if re.search(rf"\b{item}\b", message)),
            None
        )

        enabled = None

        if re.search(r"\b(turn|switch)\s+on\b|\b(enable|activate)\b", message):
            enabled = True

        elif re.search(r"\b(turn|switch)\s+off\b|\b(disable|deactivate)\b", message):
            enabled = False

        if zone and device and enabled is not None:
            return {
                "zone": zone,
                "device": device,
                "enabled": enabled
            }

        return None
    
    def _is_condition_question(self, message):
        keywords = (
            "condition",
            "conditions",
            "optimal",
            "healthy",
            "health",
            "problem",
            "problems",
            "temperature",
            "humidity",
            "moisture",
            "light"
        )

        message = message.lower()

        return any(keyword in message for keyword in keywords)

    def _format_device_result(self, result, command):
        data = result.get("result")

        if not isinstance(data, dict):
            return json.dumps(data, indent=2, ensure_ascii=False)

        if data.get("success") is True:
            state = "enabled" if command["enabled"] else "disabled"

            return (
                f"{command['device'].capitalize()} for "
                f"{command['zone']} has been {state} successfully."
            )

        if data.get("blocked_by") == "GreenhouseGuard":
            reason = data.get("guard", {}).get("reason", "Safety policy violation.")

            return f"Action blocked by GreenhouseGuard: {reason}"

        if data.get("error"):
            return f"Action failed: {data['error']}"

        return json.dumps(data, indent=2, ensure_ascii=False)
    
    async def run(self, user_message):
        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            }
        ]

        tool_history = []

        server_parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "mcp_server.server"]
        )

        async with stdio_client(server_parameters) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                command = self._parse_device_command(user_message)

                if command:
                    try:
                        result = await session.call_tool(
                            "set_device_state",
                            command
                        )

                        tool_result = self._extract_tool_result(result)

                        return self._format_device_result(
                            tool_result,
                            command
                        )

                    except Exception as error:
                        return f"Device command failed: {error}"

                mcp_tools = await session.list_tools()

                if self._is_condition_question(user_message):
                    selected_tools = [
                        tool for tool in mcp_tools.tools
                        if tool.name == "check_plant_conditions"
                    ]
                else:
                    selected_tools = mcp_tools.tools

                tools = self._convert_tools(selected_tools)

                for step in range(MAX_STEPS):
                    try:
                        response = await self._request_model(
                            messages,
                            tools
                        )

                    except Exception as error:
                        if tool_history:
                            return self._fallback_response(
                                tool_history,
                                error
                            )

                        return f"Could not contact the AI provider: {error}"

                    assistant_message = response.choices[0].message

                    messages.append(
                        assistant_message.model_dump(exclude_none=True)
                    )

                    tool_calls = assistant_message.tool_calls

                    if not tool_calls:
                        return (
                            assistant_message.content
                            or "No response generated."
                        )

                    for tool_call in tool_calls:
                        tool_name = tool_call.function.name

                        try:
                            arguments = json.loads(
                                tool_call.function.arguments
                            )

                            result = await session.call_tool(
                                tool_name,
                                arguments
                            )

                            tool_result = self._extract_tool_result(result)
                        except Exception as error:
                            tool_result = {
                                "success": False,
                                "error": str(error)
                            }

                        except Exception as error:
                            tool_result = {
                                "success": False,
                                "error": str(error)
                            }

                        tool_history.append({
                            "tool": tool_name,
                            "result": tool_result
                        })

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps(
                                tool_result,
                                ensure_ascii=False
                            )
                        })

                if tool_history:
                    return self._fallback_response(
                        tool_history,
                        "Maximum number of agent steps reached."
                    )

                return "Maximum number of agent steps reached."