# TestZeus Hercules MCP Server

A production-ready Model Context Protocol (MCP) server that seamlessly integrates AI assistants with TestZeus Hercules test automation platform. Enables natural language test creation and execution through modern development tools.

## Overview

The TestZeus Hercules MCP Server bridges the gap between AI-powered development tools and automated testing, providing:

- **MCP Server**: FastMCP-based server exposing test lifecycle management as MCP tools
- **VSCode Extension**: Native editor integration with tree views and webview panels
- **AI Integration**: Compatible with Claude Desktop, Cursor, and other MCP-enabled clients
- **Dual Mode Operation**: Real Hercules execution with automatic simulation fallback

**Technology Stack**: FastMCP (Python 3.8+), TypeScript, Pydantic v2, asyncio

## Prerequisites

Before installation, ensure you have:

- **Python 3.8 or higher** - Required for MCP server
- **Node.js 16 or higher** - Required for VSCode extension development
- **VSCode, Claude Desktop, or Cursor** - At least one MCP-enabled client
- **TestZeus Hercules** - Optional; server operates in simulation mode if unavailable

## Installation

### 1. Clone and Setup Python Environment

```bash
# Clone the repository
git clone <repository-url>
cd testzeus-mcp

# Install Python dependencies
pip install -r requirements.txt

# Verify installation
python -c "from src.hercules_manager import HerculesManager; print('✅ Installation successful')"
```

### 2. Start MCP Server

```bash
# Start the server (default port: 8000)
python src/main.py

# Or specify custom port
MCP_SERVER_PORT=9000 python src/main.py

# With custom Hercules path
HERCULES_PATH=/path/to/hercules python src/main.py
```

### 3. Install VSCode Extension (Optional)

```bash
# Navigate to extension directory
cd vscode-extension

# Install dependencies and build
npm install
npm run compile

# Package extension
npm run package

# Install in VSCode
code --install-extension hercules-mcp-extension-1.0.0.vsix
```

### 4. Quick Installation Script

For automated setup, use the provided installation script:

```bash
chmod +x install.sh
./install.sh
```

## Integration with AI Tools

### Claude Desktop

Configure Claude Desktop by adding the following to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "testzeus-hercules": {
      "command": "python",
      "args": ["-m", "src.main"],
      "cwd": "/absolute/path/to/testzeus-mcp",
      "env": {
        "HERCULES_PATH": "/path/to/hercules",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

**Configuration file locations:**
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

**Usage Example:**
```
User: "Create a test case for user login functionality with steps to navigate,
       enter credentials, and verify dashboard access"

Claude: [Uses create_test_case MCP tool to create the test]
```

### Cursor

**Option 1: VSCode Extension** (Recommended)
Install the VSCode extension as described above. It works seamlessly in Cursor.

**Option 2: Direct MCP Integration**
Add to Cursor settings:

```json
{
  "cursor.mcp.servers": {
    "testzeus-hercules": {
      "url": "http://localhost:8000",
      "tools": [
        "create_test_case",
        "run_test",
        "get_test_result",
        "list_test_cases",
        "list_test_results",
        "get_test_status"
      ]
    }
  }
}
```

## Quick Start Demo

### Command Line Demo

Run the interactive demonstration script:

```bash
python demo_script.py
```

This demonstrates the complete workflow:
1. Creates sample test cases
2. Executes tests (with simulation)
3. Retrieves and displays results
4. Lists all tests and results

### VSCode Extension Demo

1. **Open Command Palette**: `Ctrl+Shift+P` (Windows/Linux) or `Cmd+Shift+P` (macOS)
2. **Create Test**: Select "Hercules: Create Test Case"
   - Enter test name (e.g., "Login Flow Test")
   - Enter description
   - Enter comma-separated steps
   - Enter expected outcome
3. **View Test**: Check the "Hercules Tests" panel in the Explorer sidebar
4. **Run Test**: Right-click test → "Run Test"
5. **View Results**: Results appear automatically in the "Test Results" webview panel

## Architecture

```
┌─────────────────┐
│  AI Assistant   │  (Claude Desktop / Cursor)
│  (MCP Client)   │
└────────┬────────┘
         │ MCP Protocol
         ↓
┌─────────────────┐
│   FastMCP       │  ← MCP Tools Exposed
│   Server        │     • create_test_case
│  (Python 3.8+)  │     • run_test
└────────┬────────┘     • get_test_result
         │              • list_test_cases
         ↓              • list_test_results
┌─────────────────┐     • get_test_status
│ HerculesManager │
│  (Test Logic)   │
└────────┬────────┘
         │
         ├─→ Real Hercules Execution (if available)
         └─→ Simulation Mode (fallback)

         ↕
┌─────────────────┐
│  VSCode Plugin  │  ← Alternative UI
│  (TypeScript)   │     • Tree View
└─────────────────┘     • Webview Panel
                        • Command Palette
```

### MCP Tools Reference

| Tool | Purpose | Parameters | Returns |
|------|---------|------------|---------|
| `create_test_case` | Create new test | name, description, steps[], expected_outcome | TestCase object with ID |
| `run_test` | Execute test | test_id | TestResult with status and logs |
| `get_test_result` | Retrieve result | test_id | TestResult object |
| `get_test_status` | Quick status check | test_id | Status, timing info |
| `list_test_cases` | List all tests | - | Array of TestCase objects |
| `list_test_results` | List all results | - | Array of TestResult objects |

## Project Structure

```
testzeus-mcp/
├── src/                          # MCP server source code
│   ├── main.py                   # FastMCP server entry point (182 lines)
│   ├── hercules_manager.py       # Test lifecycle management (242 lines)
│   ├── models.py                 # Pydantic data models (73 lines)
│   └── __init__.py               # Package exports
├── vscode-extension/             # VSCode extension
│   ├── src/
│   │   ├── extension.ts          # Extension activation and commands
│   │   ├── mcpClient.ts          # MCP server HTTP client
│   │   ├── testTreeProvider.ts   # Test tree view provider
│   │   ├── resultsWebviewProvider.ts  # Results webview
│   │   └── types.ts              # TypeScript interfaces
│   ├── package.json              # Extension manifest
│   └── tsconfig.json             # TypeScript configuration
├── tests/                        # Unit tests (pytest)
│   ├── test_server.py            # MCP server tests
│   ├── test_hercules_manager.py  # Manager tests
│   └── conftest.py               # Test fixtures
├── docs/                         # Documentation
│   └── demo_walkthrough.md       # Complete demo guide
├── .github/workflows/            # CI/CD
│   └── ci.yml                    # GitHub Actions workflow
├── requirements.txt              # Python dependencies
├── install.sh                    # Installation script
├── demo_script.py                # Interactive demo
└── README.md                     # This file
```

## API Reference

### TestCase Schema

```typescript
interface TestCase {
  id: string;                  // Auto-generated UUID
  name: string;                // Test name
  description: string;         // Test description
  steps: string[];             // Ordered test steps
  expected_outcome: string;    // Expected result
  created_at: string;          // ISO 8601 timestamp
  file_path?: string;          // Generated test file path
}
```

### TestResult Schema

```typescript
interface TestResult {
  test_id: string;             // Reference to TestCase
  test_name: string;           // Test name
  status: "pending" | "running" | "passed" | "failed" | "error";
  logs: string[];              // Execution logs
  screenshots: string[];       // Screenshot paths (if captured)
  error_message?: string;      // Error details if failed
  execution_time?: number;     // Duration in seconds
  started_at?: string;         // ISO 8601 timestamp
  completed_at?: string;       // ISO 8601 timestamp
}
```

### Example API Usage

**Creating a Test:**
```json
{
  "name": "User Login Flow",
  "description": "Validates user authentication and dashboard access",
  "steps": [
    "Navigate to https://example.com/login",
    "Enter username 'testuser'",
    "Enter password 'password123'",
    "Click login button",
    "Verify dashboard is displayed"
  ],
  "expected_outcome": "User successfully authenticates and accesses dashboard"
}
```

**Running a Test:**
```json
{
  "test_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response Example:**
```json
{
  "success": true,
  "result": {
    "test_id": "550e8400-e29b-41d4-a716-446655440000",
    "test_name": "User Login Flow",
    "status": "passed",
    "execution_time": 2.34,
    "logs": [
      "Starting test: User Login Flow",
      "Step 1: Navigate to https://example.com/login",
      "Step 2: Enter username 'testuser'",
      "Step 3: Enter password 'password123'",
      "Step 4: Click login button",
      "Step 5: Verify dashboard is displayed",
      "Verifying: User successfully authenticates and accesses dashboard",
      "✓ Test passed"
    ],
    "started_at": "2025-01-15T10:30:45.123Z",
    "completed_at": "2025-01-15T10:30:47.456Z"
  }
}
```

## Testing

### Run Unit Tests

```bash
# Run all tests with pytest
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html

# Run specific test file
python -m pytest tests/test_hercules_manager.py -v
```

### Run Demo Script

```bash
# Interactive demonstration
python demo_script.py
```

### Test VSCode Extension

```bash
cd vscode-extension

# Install test dependencies
npm install

# Run tests
npm test

# Run in watch mode
npm run watch
```

### Expected Test Results

All tests should pass. Current test coverage:
- **MCP Server**: Test creation, execution, result retrieval
- **Hercules Manager**: Test lifecycle, simulation mode, file generation
- **Extension**: Command registration, tree view, webview provider

## Configuration

### Environment Variables

| Variable | Description | Default | Example |
|----------|-------------|---------|---------|
| `HERCULES_PATH` | Path to Hercules executable | Auto-detected | `/usr/local/bin/hercules` |
| `MCP_SERVER_PORT` | Server port number | `8000` | `9000` |
| `LOG_LEVEL` | Logging verbosity | `INFO` | `DEBUG`, `WARNING`, `ERROR` |
| `CI` | CI environment detection | - | `true` |
| `GITHUB_ACTIONS` | GitHub Actions detection | - | `true` |

### VSCode Extension Settings

Configure in VSCode settings (`settings.json`):

```json
{
  "hercules.mcpServerUrl": "http://localhost:8000",
  "hercules.autoRefresh": true,
  "hercules.refreshInterval": 5000
}
```

| Setting | Description | Default |
|---------|-------------|---------|
| `hercules.mcpServerUrl` | MCP server URL | `http://localhost:8000` |
| `hercules.autoRefresh` | Auto-refresh test list | `true` |
| `hercules.refreshInterval` | Refresh interval (ms) | `5000` |

## Troubleshooting

### Server Won't Start

**Problem**: `ModuleNotFoundError: No module named 'fastmcp'`
**Solution**: Install dependencies: `pip install -r requirements.txt`

**Problem**: Port already in use
**Solution**: Use custom port: `MCP_SERVER_PORT=9000 python src/main.py`

### Tests Not Running

**Problem**: Hercules not found
**Solution**: Server automatically uses simulation mode. To use real Hercules:
```bash
HERCULES_PATH=/path/to/hercules python src/main.py
```

**Problem**: Test stuck in "running" status
**Solution**: Check server logs for errors. Simulation mode timeout is 0.3s per test.

### VSCode Extension Issues

**Problem**: Extension not appearing
**Solution**:
1. Verify installation: `code --list-extensions | grep hercules`
2. Reload VSCode: `Ctrl+Shift+P` → "Developer: Reload Window"

**Problem**: "Failed to connect to MCP server"
**Solution**:
1. Verify server is running: `curl http://localhost:8000/health`
2. Check `hercules.mcpServerUrl` setting matches server URL
3. Check firewall/network settings

### CI/CD Issues

**Problem**: Tests fail in GitHub Actions
**Solution**: The server detects CI environments and runs in stub mode. Verify:
1. `pytest` tests pass locally
2. Check GitHub Actions logs for specific errors

## Development

### Architecture Decisions

**FastMCP Integration**: Chose FastMCP for its simplicity and MCP protocol compliance. The server implements fallback stubs for environments without FastMCP.

**Dual Mode Operation**: Implemented simulation mode to enable development and testing without Hercules installation. Real execution is attempted first, falling back to simulation.

**Test File Generation**: Dynamically generates Python test classes in temporary directory. Files inherit from hypothetical `HerculesTest` base class with standard lifecycle methods (setup, execute, teardown).

**Async Execution**: Used `asyncio` for non-blocking test execution, allowing concurrent test runs and responsive API.

**In-Memory Storage**: Current implementation uses dictionaries for test/result storage. Production deployment should use persistent database (PostgreSQL, MongoDB, etc.).

### Known Limitations

1. **Storage**: Tests/results stored in memory only (lost on restart)
2. **Simulation Mode**: Always returns "passed" status
3. **Pydantic Compatibility**: Includes v1/v2 compatibility code (can be simplified once Pydantic v2 is standard)
4. **Error Handling**: Some edge cases may not be covered
5. **Concurrency**: No limit on concurrent test executions

### Future Enhancements

- [ ] Persistent database storage (PostgreSQL/MongoDB)
- [ ] Test suite support (group related tests)
- [ ] Real-time WebSocket updates for test progress
- [ ] Screenshot capture integration
- [ ] Configurable simulation behavior (pass/fail scenarios)
- [ ] Test scheduling and cron-like execution
- [ ] Integration with CI/CD platforms
- [ ] Multi-user support with authentication

### Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Run test suite: `pytest tests/`
5. Commit changes: `git commit -m "Description"`
6. Push and create pull request

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions:
- **Issues**: Open a GitHub issue
- **Documentation**: See `docs/demo_walkthrough.md` for detailed walkthrough
- **CI Status**: Check GitHub Actions for build status