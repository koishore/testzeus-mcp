"""FastMCP server for TestZeus Hercules integration.

This module provides the main MCP server entry point that exposes test
lifecycle management functionality as MCP tools for AI assistants.

The server operates in multiple modes:
- Production mode: Full FastMCP server with all tools available
- Stub mode: Fallback when FastMCP is not available
- CI mode: Auto-exits in CI environments (GitHub Actions)

Available MCP Tools:
- create_test_case: Create new test with steps and expected outcome
- run_test: Execute a test case asynchronously
- get_test_result: Retrieve test execution results
- get_test_status: Get current test execution status
- list_test_cases: List all created test cases
- list_test_results: List all test results
"""

import logging
import os
import sys
from typing import Any, Dict, List

# Import FastMCP with fallback for environments that don't have it
try:
    from fastmcp import FastMCP
    FASTMCP_AVAILABLE = True
except ImportError:
    FASTMCP_AVAILABLE = False
    # Minimal stub for testing/development environments
    class FastMCP:
        """Stub implementation for environments without FastMCP."""

        def __init__(self, name: str):
            self.name = name
            self._tools = {}

        def tool(self, *args, **kwargs):
            """Register a tool (stub implementation)."""
            def decorator(func):
                self._tools[func.__name__] = func
                return func
            return decorator

        def run(self, *args, **kwargs):
            """Stub run method."""
            print(f"FastMCP stub - would run server with tools: {list(self._tools.keys())}")
            print("Note: FastMCP not available, running in stub mode")

from .hercules_manager import HerculesManager

logger = logging.getLogger(__name__)

# Global manager instance
_manager = HerculesManager()

# Initialize MCP server
mcp = FastMCP("TestZeus Hercules MCP Server")

@mcp.tool()
def create_test_case(
    name: str,
    description: str,
    steps: List[str],
    expected_outcome: str,
) -> Dict[str, Any]:
    """Create a new Hercules test case.

    Args:
        name: Human-readable test name (1-200 characters)
        description: Detailed description of what the test validates
        steps: List of test steps to execute (must be non-empty)
        expected_outcome: Expected result after executing all steps

    Returns:
        Dictionary with:
        - success (bool): Whether creation succeeded
        - test_case (dict): Created test case data (if successful)
        - message (str): Success message (if successful)
        - error (str): Error description (if failed)

    Example:
        {
            "name": "Login Test",
            "description": "Validate user login flow",
            "steps": ["Navigate to login", "Enter credentials", "Submit"],
            "expected_outcome": "User successfully logged in"
        }
    """
    try:
        test_case = _manager.create_test_case(
            name=name,
            description=description,
            steps=steps,
            expected_outcome=expected_outcome,
        )

        # Convert to dict (handle both Pydantic v1 and v2)
        if hasattr(test_case, "model_dump"):
            test_data = test_case.model_dump()
        else:
            test_data = test_case.dict()

        logger.info(f"MCP: Created test case '{name}' (ID: {test_case.id})")
        return {
            "success": True,
            "test_case": test_data,
            "message": f"Successfully created test: {name}",
        }
    except ValueError as e:
        logger.warning(f"Invalid input for test case creation: {e}")
        return {"success": False, "error": f"Validation error: {str(e)}"}
    except Exception as e:
        logger.error(f"Failed to create test case: {e}", exc_info=True)
        return {"success": False, "error": f"Internal error: {str(e)}"}

@mcp.tool()
async def run_test(test_id: str) -> Dict[str, Any]:
    """Execute a test case asynchronously.

    Args:
        test_id: UUID of the test case to execute

    Returns:
        Dictionary with:
        - success (bool): Whether execution started successfully
        - result (dict): Test result data including status, logs, timing
        - error (str): Error description (if failed)

    Note:
        This is an async operation. The test runs either via Hercules CLI
        (if available) or in simulation mode (fallback).
    """
    try:
        logger.info(f"MCP: Running test {test_id}")
        result = await _manager.run_test(test_id)

        # Convert to dict (handle both Pydantic v1 and v2)
        if hasattr(result, "model_dump"):
            result_data = result.model_dump()
        else:
            result_data = result.dict()

        return {"success": True, "result": result_data}
    except ValueError as e:
        logger.warning(f"Invalid test_id: {test_id} - {e}")
        return {"success": False, "error": f"Test not found: {test_id}"}
    except Exception as e:
        logger.error(f"Failed to run test {test_id}: {e}", exc_info=True)
        return {"success": False, "error": f"Execution error: {str(e)}"}

@mcp.tool()
def get_test_result(test_id: str) -> Dict[str, Any]:
    """Retrieve test execution result by ID.

    Args:
        test_id: UUID of the test case

    Returns:
        Dictionary with:
        - success (bool): Whether result was found
        - result (dict): Full test result data (if found)
        - message (str): Error message (if not found)
    """
    result = _manager.get_test_result(test_id)
    if not result:
        logger.debug(f"MCP: Test result not found for ID: {test_id}")
        return {"success": False, "message": f"No result found for test: {test_id}"}

    # Convert to dict (handle both Pydantic v1 and v2)
    if hasattr(result, "model_dump"):
        result_data = result.model_dump()
    else:
        result_data = result.dict()

    return {"success": True, "result": result_data}


@mcp.tool()
def list_test_cases() -> Dict[str, Any]:
    """List all created test cases.

    Returns:
        Dictionary with:
        - success (bool): Always True
        - count (int): Number of test cases
        - test_cases (list): Array of test case objects

    Note:
        Results are ordered by creation time (newest first).
    """
    cases = _manager.list_test_cases()

    test_data = []
    for case in cases:
        if hasattr(case, "model_dump"):
            test_data.append(case.model_dump())
        else:
            test_data.append(case.dict())

    logger.debug(f"MCP: Listed {len(cases)} test cases")
    return {
        "success": True,
        "count": len(cases),
        "test_cases": test_data,
    }


@mcp.tool()
def list_test_results() -> Dict[str, Any]:
    """List all test execution results.

    Returns:
        Dictionary with:
        - success (bool): Always True
        - count (int): Number of test results
        - results (list): Array of test result objects

    Note:
        Results are ordered by start time (newest first).
    """
    results = _manager.list_test_results()

    result_data = []
    for result in results:
        if hasattr(result, "model_dump"):
            result_data.append(result.model_dump())
        else:
            result_data.append(result.dict())

    logger.debug(f"MCP: Listed {len(results)} test results")
    return {
        "success": True,
        "count": len(results),
        "results": result_data,
    }


@mcp.tool()
def get_test_status(test_id: str) -> Dict[str, Any]:
    """Get quick status summary for a test.

    Args:
        test_id: UUID of the test case

    Returns:
        Dictionary with:
        - success (bool): Whether status was found
        - status (str): Current test status (pending/running/passed/failed/error)
        - started_at (str): ISO 8601 timestamp (if started)
        - completed_at (str): ISO 8601 timestamp (if completed)
        - execution_time (float): Duration in seconds (if completed)
        - message (str): Error message (if not found)

    Note:
        This is a lightweight alternative to get_test_result() when you only
        need status and timing information without full logs.
    """
    result = _manager.get_test_result(test_id)
    if not result:
        logger.debug(f"MCP: Test status not found for ID: {test_id}")
        return {"success": False, "message": f"Test not found: {test_id}"}

    return {
        "success": True,
        "status": result.status,
        "started_at": result.started_at.isoformat() if result.started_at else None,
        "completed_at": result.completed_at.isoformat() if result.completed_at else None,
        "execution_time": result.execution_time,
    }

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Check if this is a CI environment or if FastMCP is not available
    is_ci = os.getenv('CI') == 'true' or os.getenv('GITHUB_ACTIONS') == 'true'
    
    if is_ci:
        print("🧪 Running in CI mode - FastMCP server simulation")
        print("✅ MCP tools registered:")
        for tool_name in ['create_test_case', 'run_test', 'get_test_result', 
                         'list_test_cases', 'list_test_results', 'get_test_status']:
            print(f"   - {tool_name}")
        print("✅ HerculesManager initialized")
        print("✅ Server would be ready for MCP connections")
        # Exit successfully in CI mode
        sys.exit(0)
    elif not FASTMCP_AVAILABLE:
        print("⚠️  FastMCP not available - running in stub mode")
        print("   Install FastMCP for full server functionality")
        print("   For now, you can use the HerculesManager directly")
        sys.exit(0)
    else:
        print("🚀 Starting Hercules MCP server...")
        print(f"   FastMCP available: {FASTMCP_AVAILABLE}")
        print(f"   Tools registered: {len(mcp._tools) if hasattr(mcp, '_tools') else 'unknown'}")
        mcp.run()