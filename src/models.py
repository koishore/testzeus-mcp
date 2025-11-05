"""Data models for Hercules MCP server.

This module defines the core data models used throughout the MCP server:
- MCPTestCase: Represents a test case with steps and expected outcomes
- MCPTestResult: Represents the result of a test execution

Both models use Pydantic for validation and serialization.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import List, Optional

try:
    from pydantic import BaseModel, Field, ConfigDict, field_validator
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    # Minimal fallback implementation for environments without Pydantic
    class BaseModel:
        """Minimal BaseModel implementation for compatibility."""

        def __init__(self, **kwargs):
            for key, value in kwargs.items():
                setattr(self, key, value)
            if not hasattr(self, 'id'):
                self.id = str(uuid.uuid4())
            if not hasattr(self, 'created_at'):
                self.created_at = datetime.now()

        def dict(self):
            """Convert model to dictionary."""
            result = {}
            for key, value in self.__dict__.items():
                if not key.startswith('_'):
                    if isinstance(value, datetime):
                        result[key] = value.isoformat()
                    else:
                        result[key] = value
            return result

        def model_dump(self):
            """Pydantic v2 compatible serialization."""
            return self.dict()

    def Field(default=None, **kwargs):
        """Fallback Field implementation."""
        if default is ...:
            return None
        return kwargs.get('default_factory', lambda: default)()

    def ConfigDict(**kwargs):
        """Fallback ConfigDict implementation."""
        return kwargs

    def field_validator(*args, **kwargs):
        """Fallback validator decorator."""
        def decorator(func):
            return func
        return decorator


class TestStatus(str, Enum):
    """Test execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"


class MCPTestCase(BaseModel):
    """Represents a test case for Hercules execution.

    This model encapsulates all information needed to create and execute a test,
    including test steps, expected outcomes, and metadata.

    Attributes:
        id: Unique identifier (UUID4) for the test case
        name: Human-readable test name
        description: Detailed description of what the test validates
        steps: Ordered list of test steps to execute
        expected_outcome: Expected result after executing all steps
        created_at: Timestamp when the test was created
        file_path: Path to the generated Python test file (optional)
    """

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique test case identifier"
    )
    name: str = Field(..., min_length=1, max_length=200, description="Test case name")
    description: str = Field(..., min_length=1, description="Test case description")
    steps: List[str] = Field(..., min_length=1, description="Test execution steps")
    expected_outcome: str = Field(..., min_length=1, description="Expected test outcome")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    file_path: Optional[str] = Field(None, description="Generated test file path")

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(
            arbitrary_types_allowed=True,
            json_encoders={datetime: lambda v: v.isoformat()}
        )

    @field_validator('steps')
    @classmethod
    def validate_steps_not_empty(cls, v: List[str]) -> List[str]:
        """Ensure all test steps are non-empty strings."""
        if not all(step.strip() for step in v):
            raise ValueError("All test steps must be non-empty strings")
        return v


class MCPTestResult(BaseModel):
    """Represents the result of a test execution.

    This model captures all information about a test run, including execution
    status, logs, timing, and any errors that occurred.

    Attributes:
        test_id: Reference to the TestCase ID
        test_name: Name of the executed test
        status: Current execution status (pending, running, passed, failed, error)
        logs: Execution logs (line by line)
        screenshots: Paths to captured screenshots (if any)
        error_message: Error details if the test failed
        execution_time: Total execution time in seconds
        started_at: When the test execution started
        completed_at: When the test execution completed
    """

    test_id: str = Field(..., description="Reference to test case ID")
    test_name: str = Field(..., description="Test case name")
    status: str = Field(
        default=TestStatus.PENDING.value,
        description="Execution status (pending, running, passed, failed, error)"
    )
    logs: List[str] = Field(default_factory=list, description="Execution logs")
    screenshots: List[str] = Field(default_factory=list, description="Screenshot paths")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    execution_time: Optional[float] = Field(None, ge=0, description="Execution time in seconds")
    started_at: Optional[datetime] = Field(None, description="Execution start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Execution completion timestamp")

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(
            arbitrary_types_allowed=True,
            json_encoders={datetime: lambda v: v.isoformat()}
        )

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Ensure status is one of the valid values."""
        valid_statuses = {status.value for status in TestStatus}
        if v not in valid_statuses:
            raise ValueError(f"Status must be one of: {', '.join(valid_statuses)}")
        return v


# Export with the expected names for backward compatibility
TestCase = MCPTestCase
TestResult = MCPTestResult

__all__ = ['TestCase', 'TestResult', 'MCPTestCase', 'MCPTestResult', 'TestStatus']