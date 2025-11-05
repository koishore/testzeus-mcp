/**
 * Type definitions for TestZeus Hercules MCP VSCode Extension
 *
 * This module defines TypeScript interfaces for all data structures used in
 * communication with the MCP server and VSCode UI components.
 */

import * as vscode from 'vscode';

/**
 * Test status enumeration
 */
export type TestStatus = 'pending' | 'running' | 'passed' | 'failed' | 'error';

/**
 * Test case model matching server-side MCPTestCase
 */
export interface TestCase {
    /** Unique identifier (UUID) */
    id: string;
    /** Human-readable test name */
    name: string;
    /** Detailed test description */
    description: string;
    /** Ordered list of test steps */
    steps: string[];
    /** Expected outcome after execution */
    expected_outcome: string;
    /** ISO 8601 creation timestamp */
    created_at: string;
    /** Path to generated test file (optional) */
    file_path?: string;
}

/**
 * Test result model matching server-side MCPTestResult
 */
export interface TestResult {
    /** Reference to test case ID */
    test_id: string;
    /** Test case name */
    test_name: string;
    /** Current execution status */
    status: TestStatus;
    /** Execution logs (line by line) */
    logs: string[];
    /** Screenshot file paths */
    screenshots: string[];
    /** Error message if failed */
    error_message?: string;
    /** Execution duration in seconds */
    execution_time?: number;
    /** ISO 8601 start timestamp */
    started_at?: string;
    /** ISO 8601 completion timestamp */
    completed_at?: string;
}

/**
 * Generic MCP server response wrapper
 *
 * @template T - Type of the response data
 */
export interface MCPResponse<T = unknown> {
    /** Whether the operation succeeded */
    success: boolean;
    /** Error message if failed */
    error?: string;
    /** Success message if applicable */
    message?: string;
    /** Additional response fields */
    [key: string]: unknown;
}

/**
 * Response for create_test_case tool
 */
export interface CreateTestCaseResponse extends MCPResponse {
    test_case?: TestCase;
}

/**
 * Response for run_test tool
 */
export interface RunTestResponse extends MCPResponse {
    result?: TestResult;
}

/**
 * Response for get_test_result tool
 */
export interface GetTestResultResponse extends MCPResponse {
    result?: TestResult;
}

/**
 * Response for list_test_cases tool
 */
export interface ListTestCasesResponse extends MCPResponse {
    test_cases: TestCase[];
    count: number;
}

/**
 * Response for list_test_results tool
 */
export interface ListTestResultsResponse extends MCPResponse {
    results: TestResult[];
    count: number;
}

/**
 * Response for get_test_status tool
 */
export interface GetTestStatusResponse extends MCPResponse {
    status?: TestStatus;
    started_at?: string;
    completed_at?: string;
    execution_time?: number;
}

/**
 * Tree item for displaying test cases in VSCode tree view
 */
export interface TestCaseItem extends vscode.TreeItem {
    testCase: TestCase;
}

/**
 * Tree item for displaying test results in VSCode tree view
 */
export interface TestResultItem extends vscode.TreeItem {
    testResult: TestResult;
}