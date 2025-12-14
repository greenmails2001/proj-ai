/**
 * LangGraph API Client
 *
 * Direct connection to LangGraph OSS Server
 * Endpoint: https://192.168.1.247:8100
 *
 * Used for:
 * - OpenProject integrations
 * - HbcAI Enterprise Command Center
 * - Tool-based operations
 */

import { browser } from '$app/environment';

// LangGraph OSS Server URL
// Uses environment or defaults to external address
export const LANGGRAPH_API_BASE_URL = browser
	? (import.meta.env.VITE_LANGGRAPH_API_URL || 'https://192.168.1.247:8100')
	: 'http://langgraph-oss:8000';

export interface LangGraphProject {
	id: number;
	name: string;
	identifier: string;
	description?: string;
	status?: string;
	public?: boolean;
	active?: boolean;
	createdAt?: string;
	updatedAt?: string;
}

export interface LangGraphChatResponse {
	id: string;
	object: string;
	created: number;
	model: string;
	choices: Array<{
		index: number;
		message: {
			role: string;
			content: string;
		};
		finish_reason: string;
	}>;
	usage?: {
		prompt_tokens: number;
		completion_tokens: number;
		total_tokens: number;
	};
}

/**
 * Send a chat message to LangGraph and get response
 * Uses OpenAI-compatible /v1/chat/completions endpoint
 */
export async function sendChatMessage(
	message: string,
	model: string = 'hbcg',
	token?: string
): Promise<LangGraphChatResponse> {
	const res = await fetch(`${LANGGRAPH_API_BASE_URL}/v1/chat/completions`, {
		method: 'POST',
		headers: {
			'Content-Type': 'application/json',
			...(token && { Authorization: `Bearer ${token}` })
		},
		body: JSON.stringify({
			model,
			messages: [
				{
					role: 'user',
					content: message
				}
			],
			stream: false
		})
	});

	if (!res.ok) {
		const error = await res.json().catch(() => ({ detail: 'Unknown error' }));
		throw new Error(error.detail || 'LangGraph request failed');
	}

	return res.json();
}

/**
 * Get list of projects from OpenProject via LangGraph
 *
 * This calls the openproject_list_projects tool through LangGraph
 * Returns parsed project list
 */
export async function getProjects(token?: string): Promise<LangGraphProject[]> {
	try {
		// Direct API call to LangGraph tool endpoint
		// Using /runs/invoke for direct tool execution
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/invoke`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			},
			body: JSON.stringify({
				input: {
					query: 'List all active OpenProject projects with their IDs and names',
					pattern: 'projects'
				},
				config: {
					configurable: {
						thread_id: `projects-${Date.now()}`
					}
				}
			})
		});

		if (!res.ok) {
			throw new Error(`Failed to fetch projects: ${res.statusText}`);
		}

		const result = await res.json();

		// Parse projects from result
		// Result structure: { output: { data_results: { ... } } }
		const output = result.output || result;
		const dataResults = output.data_results || output.projects || output;

		// Extract projects array
		let projects: LangGraphProject[] = [];

		if (Array.isArray(dataResults)) {
			projects = dataResults;
		} else if (dataResults.data && Array.isArray(dataResults.data)) {
			projects = dataResults.data;
		} else if (dataResults._embedded?.elements) {
			projects = dataResults._embedded.elements;
		}

		// Normalize project structure
		return projects.map((p: any) => ({
			id: p.id,
			name: p.name,
			identifier: p.identifier || p.name?.toLowerCase().replace(/\s+/g, '-'),
			description: p.description?.raw || p.description || '',
			status: p.status?.name || p.statusExplanation || 'Active',
			public: p.public ?? true,
			active: p.active ?? true,
			createdAt: p.createdAt,
			updatedAt: p.updatedAt
		}));
	} catch (error) {
		console.error('Failed to fetch projects:', error);

		// Fallback: Return mock data for development
		// Remove this in production
		return [
			{
				id: 1,
				name: 'Dự án Nhà máy Thái Bình 2',
				identifier: 'thai-binh-2',
				description: 'Dự án xây dựng nhà máy điện Thái Bình 2',
				status: 'Active',
				active: true
			},
			{
				id: 2,
				name: 'Dự án Cầu Nhật Tân',
				identifier: 'nhat-tan',
				description: 'Dự án xây dựng cầu Nhật Tân',
				status: 'Active',
				active: true
			},
			{
				id: 3,
				name: 'Dự án Metro Line 3',
				identifier: 'metro-3',
				description: 'Dự án tuyến metro số 3',
				status: 'Active',
				active: true
			}
		];
	}
}

/**
 * Get project by ID
 */
export async function getProjectById(
	projectId: number,
	token?: string
): Promise<LangGraphProject | null> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/invoke`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			},
			body: JSON.stringify({
				input: {
					query: `Get OpenProject project with ID ${projectId}`,
					pattern: 'projects'
				},
				config: {
					configurable: {
						thread_id: `project-${projectId}-${Date.now()}`
					}
				}
			})
		});

		if (!res.ok) {
			throw new Error(`Failed to fetch project: ${res.statusText}`);
		}

		const result = await res.json();
		const output = result.output || result;

		return {
			id: output.id || projectId,
			name: output.name || '',
			identifier: output.identifier || '',
			description: output.description?.raw || output.description || '',
			status: output.status?.name || 'Active',
			active: output.active ?? true
		};
	} catch (error) {
		console.error(`Failed to fetch project ${projectId}:`, error);
		return null;
	}
}

/**
 * Execute a HbcAI command through LangGraph
 *
 * @param command - The command to execute (e.g., "/boq", "/evm")
 * @param query - The full query text
 * @param projectId - Optional project ID for context
 * @param token - Optional auth token
 */
export async function executeHbcAICommand(
	command: string,
	query: string,
	projectId?: number,
	token?: string
): Promise<LangGraphChatResponse> {
	// Build query with project context
	let fullQuery = query;
	if (projectId) {
		fullQuery = `[Project ID: ${projectId}] ${query}`;
	}

	return sendChatMessage(fullQuery, 'hbcg', token);
}

/**
 * Check LangGraph server health
 */
export async function checkHealth(): Promise<boolean> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/health`);
		return res.ok;
	} catch {
		return false;
	}
}

/**
 * HITL (Human-in-the-Loop) Response Interface
 */
export interface HITLResumeResponse {
	success: boolean;
	status?: string;
	error?: string;
	output?: any;
}

/**
 * Resume a HITL-interrupted workflow
 *
 * When a LangGraph workflow uses interrupt() for HITL,
 * this function sends the user's response to resume the workflow.
 *
 * @param threadId - The thread ID of the interrupted workflow
 * @param runId - The run ID of the interrupted workflow (optional, uses latest if not provided)
 * @param userResponse - The user's response (approve/reject/edit with optional feedback)
 * @param token - Optional auth token
 *
 * @example
 * // User approves the draft
 * await resumeHITLWorkflow(threadId, runId, { action: 'approve' });
 *
 * // User rejects with feedback
 * await resumeHITLWorkflow(threadId, runId, { action: 'reject', feedback: 'Not accurate' });
 *
 * // User requests edits
 * await resumeHITLWorkflow(threadId, runId, { action: 'edit', feedback: 'Please add more details' });
 */
export async function resumeHITLWorkflow(
	threadId: string,
	runId: string | null,
	userResponse: {
		action: 'approve' | 'reject' | 'edit';
		feedback?: string;
	},
	token?: string
): Promise<HITLResumeResponse> {
	try {
		// LangGraph resume endpoint
		// If runId is not provided, we need to get the latest run for this thread
		let targetRunId = runId;

		if (!targetRunId) {
			// Get latest run for thread
			const runsRes = await fetch(`${LANGGRAPH_API_BASE_URL}/threads/${threadId}/runs`, {
				method: 'GET',
				headers: {
					'Content-Type': 'application/json',
					...(token && { Authorization: `Bearer ${token}` })
				}
			});

			if (runsRes.ok) {
				const runs = await runsRes.json();
				// Get the most recent interrupted run
				const interruptedRun = runs.find((r: any) => r.status === 'interrupted');
				if (interruptedRun) {
					targetRunId = interruptedRun.run_id;
				}
			}
		}

		if (!targetRunId) {
			throw new Error('No interrupted run found for this thread');
		}

		// Resume the workflow with user's response
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/threads/${threadId}/runs/${targetRunId}/resume`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			},
			body: JSON.stringify({
				// The input to the interrupt() call - this is what human_review_node receives
				input: userResponse
			})
		});

		if (!res.ok) {
			const error = await res.json().catch(() => ({ detail: 'Resume failed' }));
			throw new Error(error.detail || error.message || 'Failed to resume workflow');
		}

		const result = await res.json();

		return {
			success: true,
			status: result.status || 'resumed',
			output: result.output || result
		};
	} catch (error) {
		console.error('Failed to resume HITL workflow:', error);
		return {
			success: false,
			error: error instanceof Error ? error.message : 'Unknown error'
		};
	}
}

/**
 * Get interrupted runs for a thread
 *
 * Returns a list of runs that are currently in 'interrupted' status,
 * waiting for human input.
 */
export async function getInterruptedRuns(
	threadId: string,
	token?: string
): Promise<Array<{ run_id: string; status: string; interrupt_data?: any }>> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/threads/${threadId}/runs`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			}
		});

		if (!res.ok) {
			throw new Error(`Failed to get runs: ${res.statusText}`);
		}

		const runs = await res.json();
		return runs.filter((r: any) => r.status === 'interrupted');
	} catch (error) {
		console.error('Failed to get interrupted runs:', error);
		return [];
	}
}


// ==================== Workflow Interrupt/Resume API ====================
// Claude Code-style interrupt/resume functionality

/**
 * Interrupt Response Interface
 */
export interface InterruptResponse {
	success: boolean;
	thread_id: string;
	checkpoint_id?: string;
	message: string;
	last_node?: string;
	can_resume: boolean;
}

/**
 * Resume Response Interface
 */
export interface WorkflowResumeResponse {
	success: boolean;
	thread_id: string;
	status: string;
	output?: any;
	error?: string;
}

/**
 * Workflow Status Interface
 */
export interface WorkflowStatus {
	thread_id: string;
	status: 'running' | 'completed' | 'interrupted' | 'unknown';
	can_resume?: boolean;
	reason?: string;
	last_node?: string;
	checkpoint_id?: string;
	has_checkpoint?: boolean;
}

/**
 * Interrupt a running workflow
 *
 * Called when user presses ESC or clicks stop button.
 * Saves checkpoint for later resume.
 *
 * @param threadId - The thread ID of the running workflow
 * @param reason - Reason for interruption (default: "User cancelled")
 * @param saveCheckpoint - Whether to save checkpoint for resume (default: true)
 * @param token - Optional auth token
 */
export async function interruptWorkflow(
	threadId: string,
	reason: string = 'User cancelled',
	saveCheckpoint: boolean = true,
	token?: string
): Promise<InterruptResponse> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/interrupt`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			},
			body: JSON.stringify({
				thread_id: threadId,
				reason: reason,
				save_checkpoint: saveCheckpoint
			})
		});

		if (!res.ok) {
			const error = await res.json().catch(() => ({ detail: 'Interrupt failed' }));
			throw new Error(error.detail || 'Failed to interrupt workflow');
		}

		return await res.json();
	} catch (error) {
		console.error('Failed to interrupt workflow:', error);
		return {
			success: false,
			thread_id: threadId,
			message: `Interrupt failed: ${error instanceof Error ? error.message : 'Unknown error'}`,
			can_resume: false
		};
	}
}

/**
 * Resume an interrupted workflow
 *
 * Called when user types "tiếp tục", "continue", or similar.
 * Resumes from the last checkpoint.
 *
 * @param threadId - The thread ID of the interrupted workflow
 * @param continuationInput - Optional input for continuation (e.g., "tiếp tục")
 * @param checkpointId - Optional specific checkpoint to resume from
 * @param token - Optional auth token
 */
export async function resumeInterruptedWorkflow(
	threadId: string,
	continuationInput?: string,
	checkpointId?: string,
	token?: string
): Promise<WorkflowResumeResponse> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/resume`, {
			method: 'POST',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			},
			body: JSON.stringify({
				thread_id: threadId,
				continuation_input: continuationInput,
				checkpoint_id: checkpointId
			})
		});

		if (!res.ok) {
			const error = await res.json().catch(() => ({ detail: 'Resume failed' }));
			throw new Error(error.detail || 'Failed to resume workflow');
		}

		return await res.json();
	} catch (error) {
		console.error('Failed to resume workflow:', error);
		return {
			success: false,
			thread_id: threadId,
			status: 'error',
			error: error instanceof Error ? error.message : 'Unknown error'
		};
	}
}

/**
 * Get workflow status
 *
 * Check if a workflow is running, completed, or interrupted.
 *
 * @param threadId - The thread ID to check
 * @param token - Optional auth token
 */
export async function getWorkflowStatus(
	threadId: string,
	token?: string
): Promise<WorkflowStatus> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/${threadId}/status`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			}
		});

		if (!res.ok) {
			throw new Error(`Failed to get status: ${res.statusText}`);
		}

		return await res.json();
	} catch (error) {
		console.error('Failed to get workflow status:', error);
		return {
			thread_id: threadId,
			status: 'unknown'
		};
	}
}

/**
 * List all interrupted workflows that can be resumed
 *
 * @param token - Optional auth token
 */
export async function listInterruptedWorkflows(
	token?: string
): Promise<{ count: number; interrupted_workflows: Array<{
	thread_id: string;
	checkpoint_id?: string;
	reason?: string;
	interrupted_at?: number;
	last_node?: string;
}> }> {
	try {
		const res = await fetch(`${LANGGRAPH_API_BASE_URL}/runs/interrupted`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json',
				...(token && { Authorization: `Bearer ${token}` })
			}
		});

		if (!res.ok) {
			throw new Error(`Failed to list interrupted workflows: ${res.statusText}`);
		}

		return await res.json();
	} catch (error) {
		console.error('Failed to list interrupted workflows:', error);
		return { count: 0, interrupted_workflows: [] };
	}
}

/**
 * Check if user input is a resume command
 *
 * Detects Vietnamese and English resume commands like:
 * - "tiếp tục"
 * - "continue"
 * - "resume"
 * - "go on"
 *
 * @param input - User input to check
 */
export function isResumeCommand(input: string): boolean {
	const resumePatterns = [
		/^tiếp\s*tục$/i,
		/^continue$/i,
		/^resume$/i,
		/^go\s*on$/i,
		/^keep\s*going$/i,
		/^proceed$/i,
		/^tiếp$/i,
		/^tt$/i  // Shorthand for "tiếp tục"
	];

	const normalizedInput = input.trim().toLowerCase();
	return resumePatterns.some(pattern => pattern.test(normalizedInput));
}
