/**
 * MCP Client for Open WebUI Frontend
 *
 * TypeScript wrapper that calls backend MCP API endpoints.
 * Used by Settings → Integrations components (RAGFlowMCPManager, PlanMCPManager)
 */

// ============================================================================
// Types
// ============================================================================

export interface MCPToolSchema {
	name: string;
	description: string;
	inputSchema: {
		type: string;
		properties: Record<string, any>;
		required?: string[];
	};
}

export interface MCPHealthResponse {
	status: 'healthy' | 'unhealthy';
	server: string;
	message: string;
}

export interface MCPToolsResponse {
	success: boolean;
	server: string;
	tools: MCPToolSchema[];
	total: number;
}

export interface MCPExecuteResponse {
	success: boolean;
	tool: string;
	server: string;
	result: any;
}

export interface MCPServerInfo {
	name: string;
	display_name: string;
	description: string;
	url: string;
	api_key_set: boolean;
}

export interface MCPServersResponse {
	success: boolean;
	servers: MCPServerInfo[];
}

// ============================================================================
// MCP Client Class
// ============================================================================

export class MCPClient {
	private baseUrl: string;

	constructor(baseUrl: string = '') {
		this.baseUrl = baseUrl || window.location.origin;
	}

	/**
	 * Test MCP server connection
	 *
	 * @param serverType - Server type ('ragflow' or 'plan')
	 * @returns Health status response
	 */
	async testConnection(serverType: string): Promise<MCPHealthResponse> {
		const response = await fetch(`${this.baseUrl}/api/v1/mcp/servers/${serverType}/test`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			const error = await response.json();
			throw new Error(error.detail || 'Connection test failed');
		}

		return await response.json();
	}

	/**
	 * List available MCP tools from server
	 *
	 * @param serverType - Server type ('ragflow' or 'plan')
	 * @returns List of tools with schemas
	 */
	async listTools(serverType: string): Promise<MCPToolsResponse> {
		const response = await fetch(`${this.baseUrl}/api/v1/mcp/servers/${serverType}/tools`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			const error = await response.json();
			throw new Error(error.detail || 'Failed to list tools');
		}

		return await response.json();
	}

	/**
	 * Execute MCP tool
	 *
	 * @param serverType - Server type ('ragflow' or 'plan')
	 * @param toolName - Name of tool to execute
	 * @param arguments_ - Tool arguments
	 * @returns Execution result
	 */
	async executeTool(
		serverType: string,
		toolName: string,
		arguments_: Record<string, any> = {}
	): Promise<MCPExecuteResponse> {
		const response = await fetch(`${this.baseUrl}/api/v1/mcp/servers/${serverType}/execute`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include',
			body: JSON.stringify({
				tool_name: toolName,
				arguments: arguments_
			})
		});

		if (!response.ok) {
			const error = await response.json();
			throw new Error(error.detail || 'Tool execution failed');
		}

		return await response.json();
	}

	/**
	 * List all available MCP servers
	 *
	 * @returns List of server configurations
	 */
	async listServers(): Promise<MCPServersResponse> {
		const response = await fetch(`${this.baseUrl}/api/v1/mcp/servers`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			const error = await response.json();
			throw new Error(error.detail || 'Failed to list servers');
		}

		return await response.json();
	}

	/**
	 * Check MCP health endpoint
	 *
	 * @returns Health status and available endpoints
	 */
	async healthCheck(): Promise<any> {
		const response = await fetch(`${this.baseUrl}/api/v1/mcp/health`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			throw new Error('Health check failed');
		}

		return await response.json();
	}
}

// ============================================================================
// Helper Functions
// ============================================================================

/**
 * Format MCP tool schema for display
 *
 * @param schema - Input schema from tool
 * @returns Formatted field definitions
 */
export function formatToolSchema(schema: MCPToolSchema): Array<{
	name: string;
	type: string;
	required: boolean;
	description?: string;
}> {
	const properties = schema.inputSchema.properties || {};
	const required = schema.inputSchema.required || [];

	return Object.entries(properties).map(([name, prop]: [string, any]) => ({
		name,
		type: prop.type || 'string',
		required: required.includes(name),
		description: prop.description
	}));
}

/**
 * Validate tool arguments against schema
 *
 * @param schema - Tool schema
 * @param arguments_ - Arguments to validate
 * @returns Validation errors (empty array if valid)
 */
export function validateToolArguments(
	schema: MCPToolSchema,
	arguments_: Record<string, any>
): string[] {
	const errors: string[] = [];
	const required = schema.inputSchema.required || [];
	const properties = schema.inputSchema.properties || {};

	// Check required fields
	for (const field of required) {
		if (!(field in arguments_) || arguments_[field] === undefined || arguments_[field] === '') {
			errors.push(`Required field '${field}' is missing`);
		}
	}

	// Check field types
	for (const [field, value] of Object.entries(arguments_)) {
		if (value === undefined || value === '') continue;

		const prop = properties[field];
		if (!prop) continue;

		const expectedType = prop.type;
		const actualType = typeof value;

		// Basic type checking
		if (expectedType === 'number' && actualType !== 'number') {
			errors.push(`Field '${field}' must be a number`);
		} else if (expectedType === 'integer' && !Number.isInteger(value)) {
			errors.push(`Field '${field}' must be an integer`);
		} else if (expectedType === 'boolean' && actualType !== 'boolean') {
			errors.push(`Field '${field}' must be a boolean`);
		} else if (expectedType === 'array' && !Array.isArray(value)) {
			errors.push(`Field '${field}' must be an array`);
		}
	}

	return errors;
}

/**
 * Format tool execution result for display
 *
 * @param result - Raw result from MCP
 * @returns Formatted result string
 */
export function formatToolResult(result: any): string {
	if (typeof result === 'string') {
		return result;
	}

	if (typeof result === 'object' && result !== null) {
		return JSON.stringify(result, null, 2);
	}

	return String(result);
}

// ============================================================================
// Export Default Instance
// ============================================================================

export default new MCPClient();
