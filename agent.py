import asyncio
import json
import random
import sys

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

Always check plant conditions before recommending changes.
Never claim that a device was activated if the tool call failed or was blocked.
Respect all safety decisions returned by GreenhouseGuard.
Explain briefly what actions you performed and why.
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
                    content.append(item.text)

        return {
            "success": not result.isError,
            "result": content
        }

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

        server_parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "mcp_server.server"]
        )

        async with stdio_client(server_parameters) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                mcp_tools = await session.list_tools()
                tools = self._convert_tools(mcp_tools.tools)

                for step in range(MAX_STEPS):
                    response = await self._request_model(
                        messages,
                        tools
                    )

                    assistant_message = response.choices[0].message

                    messages.append(
                        assistant_message.model_dump(exclude_none=True)
                    )

                    tool_calls = assistant_message.tool_calls

                    if not tool_calls:
                        return assistant_message.content or "No response generated."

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

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps(
                                tool_result,
                                ensure_ascii=False
                            )
                        })

                return "Maximum number of agent steps reached."