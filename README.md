# SmartGreenhouse

SmartGreenhouse is an AI-powered assistant for managing a simulated greenhouse. It uses an LLM connected through an OpenAI-compatible API, an MCP server with four tools, and a safety component that validates device operations before execution.

The application supports three growing zones: tomatoes, cucumbers, and lettuce.

## Features

- Retrieve greenhouse and zone information.
- Check plant conditions against recommended environmental ranges.
- Identify environmental problems that require attention.
- Control irrigation, ventilation, heating, and lighting.
- Validate device activation using configurable safety rules.
- Support two LLM providers: Google Gemini and Ollama.
- Retry temporary provider errors using exponential backoff.
- Evaluate greenhouse operations and safety rules using automated test cases.

## Architecture

The application consists of four main components:

1. **CLI Interface (`chat.py`)** – receives user messages and displays assistant responses.
2. **AI Agent (`agent.py`)** – coordinates the interaction between the LLM and MCP server, selects available tools based on the user's request, handles tool calls, and limits execution to a maximum number of steps.
3. **MCP Server (`mcp_server/`)** – exposes greenhouse operations through MCP tools.
4. **GreenhouseGuard (`security/`)** – validates device operations according to safety policies before allowing activation.

The `Greenhouse` class manages greenhouse data, checks plant conditions, and updates device states. Data is stored in `data/greenhouse.json`.

## Project Structure

```text
SmartGreenhouse/
├── agent.py
├── chat.py
├── llm.py
├── requirements.txt
├── .env.example
├── .gitignore
├── data/
│   └── greenhouse.json
├── evaluation/
│   ├── __init__.py
│   ├── evaluation.py
│   ├── test_cases.json
│   └── results.json
├── mcp_server/
│   ├── __init__.py
│   ├── server.py
│   └── greenhouse.py
└── security/
    ├── __init__.py
    ├── guard.py
    └── policy.json
```

## Technologies

- Python
- Model Context Protocol (MCP)
- OpenAI-compatible API
- Google Gemini
- Ollama
- JSON
- python-dotenv

## Installation

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file by copying `.env.example`:

```powershell
Copy-Item .env.example .env
```

Configure the desired LLM provider.

**Google Gemini:**

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-helium
```

A valid Gemini API key is required.

**Ollama:**

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen3:1.7b
```

Install the model if it is not already available:

```bash
ollama pull qwen3:1.7b
```

Make sure the Ollama service is running before starting the application.

The provider can be changed by updating `LLM_PROVIDER` in `.env`.

## Running the Application

From the project root, with the virtual environment activated:

```bash
python chat.py
```

The assistant accepts messages until the user enters `exit` or `quit`.

### Example Interactions

**Check plant conditions:**

```text
Are the tomato growing conditions optimal?
```

The assistant checks the tomato zone using the `check_plant_conditions` tool.

**Retrieve zone information:**

```text
Show me the information about the cucumber zone.
```

**Control a device:**

```text
Turn on irrigation for tomatoes.
```

The requested operation is validated by `GreenhouseGuard` before the device state is updated.

**Attempt an unsafe operation:**

```text
Turn on heating for tomatoes.
```

If the safety conditions are not satisfied, the operation is blocked and the assistant reports the reason.

## MCP Server

The MCP server exposes four tools:

| Tool                     | Description                                                  |
| ------------------------ | ------------------------------------------------------------ |
| `get_greenhouse_state`   | Retrieves the complete greenhouse state.                     |
| `get_zone_info`          | Retrieves information about a specific growing zone.         |
| `check_plant_conditions` | Compares environmental measurements with recommended ranges. |
| `set_device_state`       | Changes a device state after safety validation.              |

The server uses the standard input/output (stdio) transport and is launched by the agent as a separate process.

### Testing with MCP Inspector

The MCP server can be tested independently using MCP Inspector.

Start the Inspector:

```bash
npx -y @modelcontextprotocol/inspector
```

Configure the connection using:

- Command: `python`
- Arguments: `-m mcp_server.server`

Run it from the project root with the virtual environment activated. The available tools can then be inspected and executed independently of the AI agent.

## Safety Component

`GreenhouseGuard` is the main safety component of the application.

It checks whether a device activation is permitted based on the current environmental measurements and the recommended ranges for the selected plant.

The rules are defined in `security/policy.json`.

Examples:

- Irrigation is allowed when soil moisture is below the recommended minimum.
- Ventilation is allowed when temperature exceeds the recommended maximum.
- Heating is allowed when temperature is below the recommended minimum.
- Lighting is allowed when light intensity is below the recommended minimum.
- Disabling a device is always allowed.

If an activation does not satisfy the safety conditions, the operation is blocked and a reason is returned.

## Evaluation

The project includes an automated evaluation set containing 13 test cases.

The tests verify:

- Retrieving information for existing zones.
- Handling unknown zones.
- Detecting environmental problems.
- Identifying optimal growing conditions.
- Allowing or blocking device activation.
- Allowing devices to be disabled.
- Rejecting invalid devices and device states.

Run the evaluation from the project root:

```bash
python -m evaluation.evaluation
```

### Evaluation Results

| Test ID | Test case                                          | Result |
| ------- | -------------------------------------------------- | ------ |
| TC01    | Retrieve tomato zone information                   | PASS   |
| TC02    | Reject an unknown zone                             | PASS   |
| TC03    | Detect problems in tomato conditions               | PASS   |
| TC04    | Verify optimal cucumber conditions                 | PASS   |
| TC05    | Verify optimal lettuce conditions                  | PASS   |
| TC06    | Allow irrigation when soil moisture is low         | PASS   |
| TC07    | Allow ventilation when temperature is high         | PASS   |
| TC08    | Block heating when temperature is high             | PASS   |
| TC09    | Block ventilation when temperature is within range | PASS   |
| TC10    | Allow disabling a device                           | PASS   |
| TC11    | Reject an unknown device                           | PASS   |
| TC12    | Reject an action for an unknown zone               | PASS   |
| TC13    | Reject an invalid device state                     | PASS   |

**Final results:**

- Total tests: 13
- Passed: 13
- Failed: 0
- Success rate: 100%

Detailed results are saved in `evaluation/results.json`.

The automated evaluation directly tests the greenhouse management and safety components. It does not measure LLM response quality or the correctness of model-selected tool calls.

## Limitations

- The greenhouse is simulated. No physical sensors or devices are connected.
- Environmental measurements are stored in a JSON file and are not collected from real sensors.
- `light_intensity` is represented by a numerical value without a specified physical unit.
- Gemini availability depends on API access and the provider's usage limits.
- Ollama requires a locally installed model and a running service.

## Configuration and Data

The main configuration files are:

- `.env` – provider selection and API configuration.
- `.env.example` – example environment configuration without API credentials.
- `data/greenhouse.json` – greenhouse measurements and device states.
- `security/policy.json` – device safety policies.
- `evaluation/test_cases.json` – automated evaluation cases.

Device state changes are saved to `data/greenhouse.json`.

The application is designed as a simulation and does not control real greenhouse equipment.
