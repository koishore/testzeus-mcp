/**
 * MCP Client for communicating with TestZeus Hercules MCP Server
 *
 * This client provides a typed interface for all MCP server operations,
 * with proper error handling and validation.
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import {
    TestCase,
    TestResult,
    CreateTestCaseResponse,
    RunTestResponse,
    GetTestResultResponse,
    ListTestCasesResponse,
    ListTestResultsResponse,
    GetTestStatusResponse
} from './types';

/**
 * Client for interacting with the MCP server via HTTP
 */
export class MCPClient {
    private client: AxiosInstance;

    /**
     * Create a new MCP client
     *
     * @param serverUrl - Base URL of the MCP server (e.g., http://localhost:8000)
     */
    constructor(private serverUrl: string) {
        this.client = axios.create({
            baseURL: serverUrl,
            timeout: 30000,
            headers: {
                'Content-Type': 'application/json'
            },
            validateStatus: (status) => status < 500 // Don't throw on 4xx errors
        });
    }

    /**
     * Handle axios errors and convert to user-friendly messages
     */
    private handleError(error: unknown, operation: string): { success: false; error: string } {
        if (axios.isAxiosError(error)) {
            const axiosError = error as AxiosError;
            if (axiosError.code === 'ECONNREFUSED') {
                return {
                    success: false,
                    error: `Cannot connect to MCP server at ${this.serverUrl}. Is the server running?`
                };
            } else if (axiosError.code === 'ETIMEDOUT') {
                return {
                    success: false,
                    error: `Request timeout while ${operation}. Server may be overloaded.`
                };
            } else if (axiosError.response) {
                return {
                    success: false,
                    error: `Server error (${axiosError.response.status}): ${axiosError.response.statusText}`
                };
            }
        }

        if (error instanceof Error) {
            return {
                success: false,
                error: `${operation} failed: ${error.message}`
            };
        }

        return {
            success: false,
            error: `${operation} failed with unknown error`
        };
    }

    /**
     * Create a new test case
     *
     * @param name - Test name (1-200 characters)
     * @param description - Test description
     * @param steps - Array of test steps (non-empty)
     * @param expectedOutcome - Expected test outcome
     * @returns Response with created test case or error
     */
    async createTestCase(
        name: string,
        description: string,
        steps: string[],
        expectedOutcome: string
    ): Promise<CreateTestCaseResponse> {
        try {
            // Validate inputs
            if (!name || name.trim().length === 0) {
                return { success: false, error: 'Test name cannot be empty' };
            }
            if (!steps || steps.length === 0) {
                return { success: false, error: 'Test must have at least one step' };
            }

            const response = await this.client.post('/tools/create_test_case', {
                arguments: {
                    name: name.trim(),
                    description: description.trim(),
                    steps: steps.map(s => s.trim()).filter(s => s.length > 0),
                    expected_outcome: expectedOutcome.trim()
                }
            });
            return response.data as CreateTestCaseResponse;
        } catch (error) {
            return this.handleError(error, 'creating test case');
        }
    }

    /**
     * Run a test case
     *
     * @param testId - UUID of the test to run
     * @returns Response with test result or error
     */
    async runTest(testId: string): Promise<RunTestResponse> {
        try {
            if (!testId || testId.trim().length === 0) {
                return { success: false, error: 'Test ID cannot be empty' };
            }

            const response = await this.client.post('/tools/run_test', {
                arguments: { test_id: testId.trim() }
            });
            return response.data as RunTestResponse;
        } catch (error) {
            return this.handleError(error, 'running test');
        }
    }

    /**
     * Get test execution result
     *
     * @param testId - UUID of the test
     * @returns Response with test result or error
     */
    async getTestResult(testId: string): Promise<GetTestResultResponse> {
        try {
            if (!testId || testId.trim().length === 0) {
                return { success: false, error: 'Test ID cannot be empty' };
            }

            const response = await this.client.post('/tools/get_test_result', {
                arguments: { test_id: testId.trim() }
            });
            return response.data as GetTestResultResponse;
        } catch (error) {
            return this.handleError(error, 'getting test result');
        }
    }

    /**
     * List all test cases
     *
     * @returns Response with array of test cases or error
     */
    async listTestCases(): Promise<ListTestCasesResponse> {
        try {
            const response = await this.client.post('/tools/list_test_cases', {
                arguments: {}
            });
            return response.data as ListTestCasesResponse;
        } catch (error) {
            const err = this.handleError(error, 'listing test cases');
            return {
                ...err,
                test_cases: [],
                count: 0
            };
        }
    }

    /**
     * List all test results
     *
     * @returns Response with array of test results or error
     */
    async listTestResults(): Promise<ListTestResultsResponse> {
        try {
            const response = await this.client.post('/tools/list_test_results', {
                arguments: {}
            });
            return response.data as ListTestResultsResponse;
        } catch (error) {
            const err = this.handleError(error, 'listing test results');
            return {
                ...err,
                results: [],
                count: 0
            };
        }
    }

    /**
     * Get test status (lightweight alternative to getTestResult)
     *
     * @param testId - UUID of the test
     * @returns Response with status and timing info or error
     */
    async getTestStatus(testId: string): Promise<GetTestStatusResponse> {
        try {
            if (!testId || testId.trim().length === 0) {
                return { success: false, error: 'Test ID cannot be empty' };
            }

            const response = await this.client.post('/tools/get_test_status', {
                arguments: { test_id: testId.trim() }
            });
            return response.data as GetTestStatusResponse;
        } catch (error) {
            return this.handleError(error, 'getting test status');
        }
    }
}