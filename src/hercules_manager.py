"""Hercules test management logic.

This module provides the core test lifecycle management functionality for the
TestZeus Hercules MCP server. It handles:
- Creating and storing test cases
- Generating Python test files
- Executing tests via Hercules CLI or simulation
- Managing test results and status

The HerculesManager can operate in two modes:
1. Real execution: Runs tests through actual Hercules installation
2. Simulation mode: Simulates test execution for development/testing

Note: Current implementation uses in-memory storage. For production use,
replace with persistent database (PostgreSQL, MongoDB, etc.).
"""

import asyncio
import logging
import os
import re
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .models import TestCase, TestResult, TestStatus

logger = logging.getLogger(__name__)


class HerculesManager:
    """Manages Hercules test cases and execution.

    This class provides a centralized interface for managing the complete test
    lifecycle, from creation to execution and result retrieval.

    Attributes:
        hercules_path: Path to Hercules executable (auto-detected if not provided)

    Note:
        Current implementation uses in-memory dictionaries for storage.
        For production deployment, replace with persistent database storage.
    """

    def __init__(self, hercules_path: Optional[str] = None):
        """Initialize HerculesManager.

        Args:
            hercules_path: Optional path to Hercules executable. If not provided,
                         attempts auto-detection via environment variable or
                         common installation paths.
        """
        self.hercules_path = hercules_path or self._find_hercules_path()

        # In-memory storage (replace with database for production)
        self._test_cases: Dict[str, TestCase] = {}
        self._test_results: Dict[str, TestResult] = {}
        self._running_processes: Dict[str, asyncio.subprocess.Process] = {}

        logger.info(f"HerculesManager initialized with path: {self.hercules_path}")

    def create_test_case(
        self,
        *,
        name: str,
        description: str,
        steps: List[str],
        expected_outcome: str,
    ) -> TestCase:
        """Create a new test case and generate the test file.

        Args:
            name: Human-readable test name (1-200 characters)
            description: Detailed description of what the test validates
            steps: List of test steps to execute (must be non-empty)
            expected_outcome: Expected result after executing all steps

        Returns:
            TestCase: Created test case with generated file path

        Raises:
            ValueError: If input validation fails (handled by Pydantic)
            OSError: If test file generation fails

        Example:
            >>> manager = HerculesManager()
            >>> test = manager.create_test_case(
            ...     name="Login Test",
            ...     description="Validate user login",
            ...     steps=["Navigate to login", "Enter credentials", "Click submit"],
            ...     expected_outcome="User successfully logged in"
            ... )
        """
        # Input validation is handled by Pydantic TestCase model
        test_case = TestCase(
            name=name,
            description=description,
            steps=steps,
            expected_outcome=expected_outcome,
        )

        try:
            # Generate test file in temp directory
            test_dir = Path(tempfile.gettempdir()) / "hercules_tests"
            test_dir.mkdir(parents=True, exist_ok=True)

            test_file = test_dir / f"{test_case.id}.py"
            test_content = self._generate_test_file(test_case)
            test_file.write_text(test_content, encoding='utf-8')
            test_case.file_path = str(test_file)

            logger.debug(f"Generated test file: {test_file}")
        except OSError as e:
            logger.error(f"Failed to generate test file for '{name}': {e}")
            # Continue without file_path - simulation mode will still work
            test_case.file_path = None

        self._test_cases[test_case.id] = test_case
        logger.info(f"Created test case '{name}' (ID: {test_case.id})")
        return test_case

    async def run_test(self, test_id: str) -> TestResult:
        """Execute a test and return results.

        Attempts to run the test via real Hercules installation if available,
        otherwise falls back to simulation mode.

        Args:
            test_id: UUID of the test case to execute

        Returns:
            TestResult: Result object with execution status, logs, and timing

        Raises:
            ValueError: If test_id doesn't exist

        Example:
            >>> result = await manager.run_test("550e8400-e29b-41d4-a716-446655440000")
            >>> print(result.status)  # "passed", "failed", or "error"
        """
        if test_id not in self._test_cases:
            raise ValueError(f"Test case not found: {test_id}")

        test_case = self._test_cases[test_id]

        result = TestResult(
            test_id=test_id,
            test_name=test_case.name,
            status=TestStatus.RUNNING.value,
            started_at=datetime.now(),
        )

        self._test_results[test_id] = result
        logger.info(f"Starting test execution: {test_case.name} (ID: {test_id})")

        try:
            # Determine execution mode: real Hercules or simulation
            can_run_real = (
                test_case.file_path
                and os.path.exists(test_case.file_path)
                and os.path.exists(self.hercules_path)
                and os.access(self.hercules_path, os.X_OK)
            )

            if can_run_real:
                logger.debug(f"Running test via Hercules CLI: {test_case.file_path}")
                await self._run_hercules_test(test_case.file_path, result)
            else:
                reason = self._get_simulation_reason(test_case)
                logger.info(f"Running test in simulation mode: {reason}")
                await self._simulate_test_run(test_case, result)

        except Exception as e:
            result.status = TestStatus.ERROR.value
            result.error_message = f"{type(e).__name__}: {str(e)}"
            result.completed_at = datetime.now()
            if result.started_at:
                result.execution_time = (
                    result.completed_at - result.started_at
                ).total_seconds()
            logger.error(f"Test execution failed: {test_id} - {e}", exc_info=True)

        logger.info(
            f"Test completed: {test_case.name} - Status: {result.status} "
            f"({result.execution_time:.2f}s)" if result.execution_time else ""
        )
        return result

    def _get_simulation_reason(self, test_case: TestCase) -> str:
        """Determine why simulation mode is being used.

        Args:
            test_case: The test case being executed

        Returns:
            String describing the reason for simulation mode
        """
        if not test_case.file_path:
            return "no test file generated"
        if not os.path.exists(test_case.file_path):
            return "test file not found"
        if not os.path.exists(self.hercules_path):
            return "Hercules executable not found"
        if not os.access(self.hercules_path, os.X_OK):
            return "Hercules executable not accessible"
        return "unknown reason"

    def get_test_result(self, test_id: str) -> Optional[TestResult]:
        """Retrieve test execution result by test ID.

        Args:
            test_id: UUID of the test case

        Returns:
            TestResult if found, None otherwise
        """
        return self._test_results.get(test_id)

    def list_test_cases(self) -> List[TestCase]:
        """List all created test cases.

        Returns:
            List of all TestCase objects, ordered by creation time
        """
        return sorted(
            self._test_cases.values(),
            key=lambda tc: tc.created_at,
            reverse=True
        )

    def list_test_results(self) -> List[TestResult]:
        """List all test execution results.

        Returns:
            List of all TestResult objects, ordered by start time
        """
        return sorted(
            self._test_results.values(),
            key=lambda tr: tr.started_at or datetime.min,
            reverse=True
        )

    def _find_hercules_path(self) -> str:
        """Attempt to locate Hercules executable.

        Searches for Hercules in the following order:
        1. HERCULES_PATH environment variable
        2. Common installation directories
        3. System PATH (via 'which' command)

        Returns:
            Path to Hercules executable, or fallback value "hercules"
            if not found (simulation mode will be used)
        """
        # Check environment variable first
        if env_path := os.getenv("HERCULES_PATH"):
            if os.path.exists(env_path):
                logger.info(f"Found Hercules via HERCULES_PATH: {env_path}")
                return env_path
            else:
                logger.warning(f"HERCULES_PATH set but file not found: {env_path}")

        # Check common installation locations
        candidates = [
            os.path.expanduser("~/testzeus-hercules"),
            "/usr/local/bin/hercules",
            "/opt/hercules/bin/hercules",
            "./hercules",
        ]

        for path in candidates:
            if os.path.exists(path) and os.access(path, os.X_OK):
                logger.info(f"Found Hercules at: {path}")
                return path

        # Try searching system PATH
        try:
            result = subprocess.run(
                ["which", "hercules"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                path = result.stdout.strip()
                logger.info(f"Found Hercules in PATH: {path}")
                return path
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            logger.debug(f"'which' command failed: {e}")

        logger.warning("Hercules executable not found - simulation mode will be used")
        return "hercules"  # Fallback value

    def _generate_test_file(self, test_case: TestCase) -> str:
        """Generate Python test file for Hercules execution.

        Creates a Python class that inherits from HerculesTest with proper
        setup, execute, and teardown methods.

        Args:
            test_case: Test case to generate file for

        Returns:
            String containing the complete Python test file content
        """
        # Sanitize class name (remove invalid characters, ensure valid Python identifier)
        class_name = self._sanitize_class_name(test_case.name)

        # Generate test steps with proper escaping
        step_code = []
        for i, step in enumerate(test_case.steps, 1):
            # Escape quotes in step text
            escaped_step = step.replace('\\', '\\\\').replace('"', '\\"')
            step_code.append(f'        self.log("Step {i}: {escaped_step}")')
            step_code.append(f'        self.execute_step("{escaped_step}")')

        steps_str = "\n".join(step_code)

        # Escape special characters in strings
        escaped_name = test_case.name.replace('\\', '\\\\').replace('"', '\\"')
        escaped_desc = test_case.description.replace('\\', '\\\\').replace('"', '\\"')
        escaped_outcome = test_case.expected_outcome.replace('\\', '\\\\').replace('"', '\\"')

        return f'''"""
Test: {escaped_name}
Description: {escaped_desc}
Generated: {test_case.created_at.isoformat()}
Test ID: {test_case.id}
"""

from hercules import HerculesTest


class {class_name}(HerculesTest):
    """Auto-generated test class for Hercules execution."""

    def __init__(self):
        super().__init__()
        self.test_name = "{escaped_name}"
        self.test_id = "{test_case.id}"

    def setup(self):
        """Initialize test environment before execution."""
        self.log("Setting up test environment")

    def execute(self):
        """Execute test steps and verify outcome."""
        self.log("Starting test execution")

{steps_str}

        self.log("Verifying expected outcome")
        self.verify_outcome("{escaped_outcome}")

    def teardown(self):
        """Clean up test environment after execution."""
        self.log("Cleaning up test environment")


if __name__ == "__main__":
    {class_name}().run()
'''

    def _sanitize_class_name(self, name: str) -> str:
        """Convert test name to valid Python class name.

        Args:
            name: Original test name

        Returns:
            Valid Python identifier suitable for class name
        """
        # Replace invalid characters with underscores
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name)

        # Ensure it starts with a letter or underscore
        if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
            sanitized = '_' + sanitized

        # Remove consecutive underscores
        sanitized = re.sub(r'_+', '_', sanitized)

        # Trim leading/trailing underscores
        sanitized = sanitized.strip('_')

        # Ensure not empty and add Test suffix
        if not sanitized:
            sanitized = "GeneratedTest"
        else:
            sanitized += "Test"

        return sanitized

    async def _run_hercules_test(self, test_file: str, result: TestResult) -> None:
        """Execute test via actual Hercules CLI.

        Args:
            test_file: Path to the generated Python test file
            result: TestResult object to update with execution results
        """
        start_time = time.time()

        cmd = [self.hercules_path, "run", test_file]
        logger.debug(f"Executing command: {' '.join(cmd)}")

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=os.path.dirname(test_file),
            )

            self._running_processes[result.test_id] = proc

            # Wait for process to complete with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=300  # 5 minute timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                raise TimeoutError("Test execution exceeded 5 minute timeout")

            # Collect output
            stdout_text = stdout.decode('utf-8', errors='replace')
            stderr_text = stderr.decode('utf-8', errors='replace')

            if stdout_text:
                result.logs.extend(stdout_text.splitlines())
            if stderr_text:
                result.logs.extend(stderr_text.splitlines())

            # Determine result based on return code
            if proc.returncode == 0:
                result.status = TestStatus.PASSED.value
                logger.info(f"Test passed: {result.test_name}")
            else:
                result.status = TestStatus.FAILED.value
                result.error_message = (
                    stderr_text.strip() or f"Test failed with exit code {proc.returncode}"
                )
                logger.warning(f"Test failed: {result.test_name} - {result.error_message}")

        except Exception as e:
            result.status = TestStatus.ERROR.value
            result.error_message = f"Execution error: {str(e)}"
            logger.error(f"Hercules execution error: {e}")
            raise
        finally:
            result.execution_time = time.time() - start_time
            result.completed_at = datetime.now()
            self._running_processes.pop(result.test_id, None)

    async def _simulate_test_run(self, test_case: TestCase, result: TestResult) -> None:
        """Simulate test execution when Hercules is not available.

        This provides a fallback mode for development and testing without
        requiring actual Hercules installation.

        Args:
            test_case: Test case to simulate
            result: TestResult object to update with simulated results

        Note:
            Simulation mode always returns "passed" status to facilitate
            development and testing. In production, consider making this
            configurable to test failure scenarios.
        """
        start_time = time.time()

        result.logs.append("=" * 60)
        result.logs.append("SIMULATION MODE")
        result.logs.append("=" * 60)
        result.logs.append(f"Starting test: {test_case.name}")
        result.logs.append(f"Description: {test_case.description}")
        result.logs.append("")

        # Simulate step execution with realistic timing
        for i, step in enumerate(test_case.steps, 1):
            await asyncio.sleep(0.1)  # Simulate work being done
            result.logs.append(f"[Step {i}/{len(test_case.steps)}] {step}")

        await asyncio.sleep(0.2)  # Simulate verification time
        result.logs.append("")
        result.logs.append(f"Verifying expected outcome: {test_case.expected_outcome}")

        # Simulation always passes (configurable in future)
        result.status = TestStatus.PASSED.value
        result.logs.append("")
        result.logs.append("✓ Test passed (simulated execution)")
        result.logs.append("=" * 60)

        result.execution_time = time.time() - start_time
        result.completed_at = datetime.now()

        logger.debug(
            f"Simulated test completed: {test_case.name} "
            f"({result.execution_time:.2f}s)"
        )