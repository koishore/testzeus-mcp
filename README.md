# TestZeus Hercules MCP Server

An MCP server that bolts [TestZeus Hercules](https://github.com/test-zeus-ai/testzeus-hercules) onto AI assistants (Claude Desktop, Cursor) and editors (VSCode). Lets you author and run end-to-end tests in plain English instead of clicking through the usual setup.

A small exploration of the MCP protocol — wanted to see how cleanly you could expose a real testing engine through it. Turned out pretty cleanly.

## What's in here

- **MCP server** (Python / FastMCP): exposes `create_test_case`, `run_test`, `get_test_result`, `list_test_cases`, `list_test_results` as tools to any MCP-aware client.
- **VSCode extension** (TypeScript): full editor integration — sidebar tree of test cases, webview for results, a `Hercules: Create Test` command.
- **Claude Desktop / Cursor integration**: ask the assistant to author or run a test in natural language; it routes through the MCP tools.
- **Hercules fallback simulator**: the project runs end-to-end even if the real Hercules binary isn't installed.

## Quick setup

Need:
- Python 3.8+
- Node.js 16+ (for the VSCode extension)
- VSCode, Claude Desktop, or Cursor
- TestZeus Hercules (optional — server will simulate if missing)

```bash
git clone <repo>
cd hercules-mcp-server
pip install -r requirements.txt

# Start the server
python src/main.py

# Build the VSCode extension
cd vscode-extension
npm install && npm run compile
vsce package
code --install-extension hercules-mcp-extension-1.0.0.vsix
```

## Hooking up Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "hercules": {
      "command": "python",
      "args": ["src/main.py"],
      "cwd": "/path/to/hercules-mcp-server"
    }
  }
}
```

Config locations:
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%/Claude/claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

Then ask Claude something like *"Create a test for the login flow"* — it'll use the MCP tools.

## Cursor

Install the VSCode extension (works in Cursor too) or wire MCP directly:

```json
{
  "cursor.mcp.servers": {
    "hercules": {
      "url": "http://localhost:8000",
      "tools": ["create_test_case", "run_test", "get_test_result", "list_test_cases"]
    }
  }
}
```

## Demo

`python demo_script.py` runs the full flow end-to-end.

In VSCode:
1. Cmd+Shift+P → "Hercules: Create Test"
2. Fill in the test details
3. Right-click a test in the sidebar → "Run Test"
4. Results show up in the webview

## How it fits together

```
AI Assistant ↔ MCP Server ↔ TestZeus Hercules
      ↕              ↕
VSCode Plugin    Test Storage
```

Tools exposed by the server:
- `create_test_case` — new test with steps + expected outcome
- `run_test` — execute (real Hercules or simulation)
- `get_test_result` — fetch run results
- `list_test_cases` / `list_test_results` — list everything

## Layout

```
src/                # MCP server
vscode-extension/   # VSCode + Cursor extension
tests/              # Unit tests
scripts/            # Utilities
demo_script.py      # End-to-end demo
```

## API examples

Create a test:

```python
{
  "name": "Login Test",
  "description": "Test user login",
  "steps": ["Navigate to login", "Enter creds", "Click login"],
  "expected_outcome": "User logs in successfully"
}
```

Run a test:

```python
{"test_id": "uuid-string"}
```

Results include status, logs, timing, and errors.

## Tests

```bash
python demo_script.py            # End-to-end
python -m pytest tests/          # Unit tests
cd vscode-extension && npm test  # Extension
```

## Configuration

Env vars:
- `HERCULES_PATH` — path to the Hercules binary
- `MCP_SERVER_PORT` — server port (default 8000)
- `LOG_LEVEL` — logging level

VSCode settings:
- `hercules.mcpServerUrl` — server URL
- `hercules.autoRefresh` — auto-refresh results

## Notes from the build

FastMCP made the server side painless. The bigger lift was the VSCode extension webview talking to the MCP server cleanly — landed on a small HTTP layer between the two.

Hercules integration has a fallback simulation mode so the project stays runnable without the real binary installed. The test-file generator emits Python classes inheriting from `HerculesTest`.

Async test execution took a couple of iterations to get right.

## License

MIT
