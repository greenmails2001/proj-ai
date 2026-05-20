<script lang="ts">
	/**
	 * DemoProgress - Test component for Progress components
	 *
	 * Use this to test the progress display without backend integration
	 */

	import { onMount } from 'svelte';
	import ProgressIndicator from './ProgressIndicator.svelte';
	import {
		addProgressEvent,
		clearProgressEvents,
		completeAllActiveTools
	} from '$lib/stores/progressEvents';
	import type { ProgressEvent } from '$lib/stores/progressEvents';

	const messageId = 'demo-message-123';
	let isStreaming = false;

	// Demo: Simulate streaming with progress events
	function simulateToolExecution() {
		clearProgressEvents(messageId);
		isStreaming = true;

		// Tool 1: vanna_generate_sql
		addProgressEvent(messageId, {
			id: 'event-1',
			type: 'tool_start',
			timestamp: Date.now(),
			data: {
				tool_id: 'tool-1',
				tool_name: 'vanna_generate_sql',
				input_preview: 'Show all employees in department 10 with salary > 50000'
			}
		});

		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-2',
				type: 'tool_end',
				timestamp: Date.now(),
				data: {
					tool_id: 'tool-1',
					tool_name: 'vanna_generate_sql',
					output_summary: 'SELECT * FROM employees WHERE dept_id = 10 AND salary > 50000',
					duration_ms: 2300,
					success: true
				}
			});
		}, 2000);

		// Tool 2: oracle_execute_query
		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-3',
				type: 'tool_start',
				timestamp: Date.now(),
				data: {
					tool_id: 'tool-2',
					tool_name: 'oracle_execute_query',
					input_preview: 'SELECT * FROM employees WHERE dept_id = 10 AND salary > 50000'
				}
			});
		}, 2500);

		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-4',
				type: 'tool_end',
				timestamp: Date.now(),
				data: {
					tool_id: 'tool-2',
					tool_name: 'oracle_execute_query',
					output_summary: 'Found 15 employees matching criteria',
					duration_ms: 1850,
					success: true
				}
			});
		}, 4500);

		// Tool 3: ragflow_search (with error)
		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-5',
				type: 'tool_start',
				timestamp: Date.now(),
				data: {
					tool_id: 'tool-3',
					tool_name: 'ragflow_search',
					input_preview: 'Search for employee benefits policy'
				}
			});
		}, 5000);

		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-6',
				type: 'tool_end',
				timestamp: Date.now(),
				data: {
					tool_id: 'tool-3',
					tool_name: 'ragflow_search',
					output_summary: 'Connection timeout to RAGFlow server',
					duration_ms: 3000,
					success: false
				}
			});
		}, 8000);

		// Thinking time
		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-7',
				type: 'thinking',
				timestamp: Date.now(),
				data: {
					total_thinking_ms: 8500,
					formatted: '✻ Cogitated for 8.5s',
					is_active: false
				}
			});

			// End streaming
			isStreaming = false;
			completeAllActiveTools(messageId);
		}, 8500);
	}

	// Demo: Multiple rapid tool calls
	function simulateRapidTools() {
		clearProgressEvents(messageId);
		isStreaming = true;

		const tools = [
			{ name: 'openproject_list_projects', input: 'Get all active projects', duration: 800 },
			{ name: 'openproject_get_work_packages', input: 'Get work packages for project 123', duration: 1200 },
			{ name: 'vanna_generate_sql', input: 'Calculate project budget', duration: 1500 },
			{ name: 'oracle_execute_query', input: 'SELECT SUM(cost) FROM project_costs', duration: 900 },
			{ name: 'chart_advisor_create', input: 'Create budget chart', duration: 1100 }
		];

		let totalDelay = 0;

		tools.forEach((tool, idx) => {
			const toolId = `tool-${idx}`;

			// Tool start
			setTimeout(() => {
				addProgressEvent(messageId, {
					id: `event-${idx * 2}`,
					type: 'tool_start',
					timestamp: Date.now(),
					data: {
						tool_id: toolId,
						tool_name: tool.name,
						input_preview: tool.input
					}
				});
			}, totalDelay);

			// Tool end
			totalDelay += tool.duration;
			setTimeout(() => {
				addProgressEvent(messageId, {
					id: `event-${idx * 2 + 1}`,
					type: 'tool_end',
					timestamp: Date.now(),
					data: {
						tool_id: toolId,
						tool_name: tool.name,
						output_summary: `Completed ${tool.name}`,
						duration_ms: tool.duration,
						success: true
					}
				});
			}, totalDelay);

			totalDelay += 200; // Delay between tools
		});

		// End streaming
		setTimeout(() => {
			addProgressEvent(messageId, {
				id: 'event-thinking',
				type: 'thinking',
				timestamp: Date.now(),
				data: {
					total_thinking_ms: totalDelay,
					formatted: `✻ Cogitated for ${(totalDelay / 1000).toFixed(1)}s`,
					is_active: false
				}
			});

			isStreaming = false;
			completeAllActiveTools(messageId);
		}, totalDelay);
	}

	// Demo: Thinking only (no tools)
	function simulateThinkingOnly() {
		clearProgressEvents(messageId);
		isStreaming = true;

		// Active thinking
		addProgressEvent(messageId, {
			id: 'event-1',
			type: 'thinking',
			timestamp: Date.now(),
			data: {
				total_thinking_ms: 0,
				is_active: true
			}
		});

		// Update thinking over time
		let elapsed = 0;
		const interval = setInterval(() => {
			elapsed += 1000;
			addProgressEvent(messageId, {
				id: `event-${elapsed}`,
				type: 'thinking',
				timestamp: Date.now(),
				data: {
					total_thinking_ms: elapsed,
					formatted: `✻ Cogitated for ${(elapsed / 1000).toFixed(0)}s`,
					is_active: true
				}
			});

			if (elapsed >= 5000) {
				clearInterval(interval);
				addProgressEvent(messageId, {
					id: 'event-final',
					type: 'thinking',
					timestamp: Date.now(),
					data: {
						total_thinking_ms: elapsed,
						formatted: `✻ Cogitated for ${(elapsed / 1000).toFixed(0)}s`,
						is_active: false
					}
				});
				isStreaming = false;
			}
		}, 1000);
	}

	function clearDemo() {
		clearProgressEvents(messageId);
		isStreaming = false;
	}
</script>

<div class="demo-progress p-6 bg-white dark:bg-gray-900 rounded-lg">
	<h2 class="text-xl font-bold mb-4 text-gray-900 dark:text-gray-100">
		Progress Components Demo
	</h2>

	<!-- Demo Controls -->
	<div class="flex gap-2 mb-6 flex-wrap">
		<button
			type="button"
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg
			       disabled:opacity-50 disabled:cursor-not-allowed"
			on:click={simulateToolExecution}
			disabled={isStreaming}
		>
			Simulate Tool Execution
		</button>

		<button
			type="button"
			class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg
			       disabled:opacity-50 disabled:cursor-not-allowed"
			on:click={simulateRapidTools}
			disabled={isStreaming}
		>
			Simulate Rapid Tools
		</button>

		<button
			type="button"
			class="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg
			       disabled:opacity-50 disabled:cursor-not-allowed"
			on:click={simulateThinkingOnly}
			disabled={isStreaming}
		>
			Simulate Thinking Only
		</button>

		<button
			type="button"
			class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg"
			on:click={clearDemo}
		>
			Clear
		</button>
	</div>

	<!-- Progress Display Area -->
	<div class="border border-gray-200 dark:border-gray-700 rounded-lg p-4 bg-gray-50 dark:bg-gray-800/50">
		<h3 class="text-sm font-semibold mb-3 text-gray-700 dark:text-gray-300">
			Progress Display:
		</h3>

		<ProgressIndicator
			{messageId}
			{isStreaming}
			autoCollapse={false}
		/>
	</div>

	<!-- Instructions -->
	<div class="mt-4 text-sm text-gray-600 dark:text-gray-400">
		<p class="mb-2"><strong>Demo Scenarios:</strong></p>
		<ul class="list-disc ml-5 space-y-1">
			<li><strong>Tool Execution:</strong> Shows 3 tools (2 success, 1 error) with thinking time</li>
			<li><strong>Rapid Tools:</strong> Shows 5 tools executing in quick succession</li>
			<li><strong>Thinking Only:</strong> Shows thinking indicator updating over 5 seconds</li>
		</ul>
	</div>
</div>

<style>
	.demo-progress {
		max-width: 800px;
		margin: 2rem auto;
	}
</style>
