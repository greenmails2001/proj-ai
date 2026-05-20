<script lang="ts">
	/**
	 * AgenticLoopDisplay - Claude Code-style Agentic Loop Progress Display
	 * ======================================================================
	 *
	 * Displays the ReAct loop (think → act → observe → correct) with:
	 * - ✽ Spinner with rotating verb (when thinking)
	 * - ● Tool executions with icons
	 * - └─ ⎿ Tool results with duration
	 * - 💭 Thought previews (optional)
	 * - ✻ Total cogitation time
	 * - Grouped by iteration number
	 *
	 * Event Types Handled:
	 * - thinking / thought (churning status)
	 * - tool_start (tool execution begins)
	 * - tool_end (tool execution completes)
	 * - step_start / step_end (workflow step progress)
	 * - llm_token (real-time token streaming)
	 * - stream_end (final summary)
	 *
	 * Author: N9 AI Team
	 * Version: 1.1.0
	 * Created: 2026-02-05
	 * Updated: 2026-02-07 - Added 150+ tool icons, fuzzy icon lookup, noisy event filter
	 * Reference: .claude/agents/context/architecture/agentic-loop-gap-analysis.md
	 */

	import { fade, slide } from 'svelte/transition';
	import { onMount } from 'svelte';
	import SpinnerVerb from './SpinnerVerb.svelte';

	// Props
	export let events: Array<{
		type: string;
		data: any;
		timestamp?: number;
		duration_ms?: number;
	}> = [];
	export let showThinking: boolean = true;

	// Debug: Log when component mounts and receives events
	onMount(() => {
		console.log('[AgenticLoopDisplay] Component mounted with', events.length, 'events');
	});

	$: if (events.length > 0) {
		console.log('[AgenticLoopDisplay] Received', events.length, 'events, showThinking=', showThinking);
	}

	// State
	let isThinking = false;

	// Tool icon mapping (Claude Code style + N9 tools)
	const TOOL_ICONS: Record<string, string> = {
		// Code tools
		bash: '⌘',
		read: '📄',
		search: '🔍',
		grep: '🔍',
		edit: '✏️',
		write: '📝',
		glob: '📁',
		execute_python_code: '🐍',
		execute_pandas_query: '🐍',

		// Web tools
		webfetch: '🌐',
		websearch: '🔎',
		web_search: '🔎',
		start_crawl: '🕷️',
		check_crawl_status: '🕷️',

		// Data tools - SQL & Oracle
		sql_query: '🗄️',
		execute_query: '🗄️',
		execute_oracle_query: '🗄️',
		execute_analysis_query: '🗄️',
		oracle_query: '🗄️',
		run_sql: '🗄️',
		sql_execute: '🗄️',
		smart_erp_query: '🗄️',
		smart_sql_generate: '🗄️',
		introspect_schema: '🗄️',
		validate_sql: '✅',

		// Data tools - VannaAI
		vanna_generate_sql: '🧠',
		vanna_query_oracle: '🧠',
		vanna_train: '📖',
		vanna_train_ddl_from_oracle: '📖',
		vanna_train_qa_pair: '📖',
		vanna_train_qa_batch: '📖',
		vanna_verify_training: '📖',
		vanna_get_training_stats: '📖',
		vanna_start_full_training: '📖',
		generate_sql: '🧠',
		generate_analysis_sql: '🧠',
		finetuned_generate_sql: '🧠',
		explain_sql: '💡',

		// Data tools - RAGFlow
		ragflow_search: '📚',
		ragflow_multi_source_search: '📚',
		ragflow_get_dataset_info: '📚',
		rag_search: '📚',
		search_knowledge: '📚',
		retrieve_context: '📚',
		mcp_ragflow_search: '📚',
		mcp_ragflow_search_erp: '📚',

		// Data analysis & stats
		calculate_statistics: '📊',
		summarize_data: '📊',
		check_data_quality: '📊',
		generate_summary_stats: '📊',
		analyze_chart_data: '📊',
		map_business_terms: '📊',

		// Chart & visualization
		generate_chart: '📈',
		create_smart_chart: '📈',
		create_bar_chart: '📈',
		create_line_chart: '📈',
		create_pie_chart: '📈',
		create_progress_chart: '📈',
		get_chart_suggestions: '📈',
		create_chart_from_data: '📈',
		create_chart_dashboard: '📈',

		// Document generation
		generate_html_report: '📄',
		generate_markdown_report: '📄',
		generate_markdown_doc: '📄',
		generate_pdf_report: '📄',
		generate_excel_export: '📄',
		generate_document: '📄',
		generate_mermaid_diagram: '📐',
		generate_drawio_diagram: '📐',
		generate_data_table: '📄',
		publish_to_ghost: '📰',
		analyze_article: '📰',

		// File parsing
		parse_csv: '📑',
		parse_excel: '📑',
		parse_json: '📑',
		detect_file_format: '📑',
		pdf_remove_watermark: '📑',

		// BPMN tools
		bpmn_generator: '🔄',
		bpmn_process_analyzer: '🔄',
		bpmn_status_update: '🔄',
		bpmn_diff: '🔄',
		bpmn_to_xml: '🔄',
		schema_scan: '🔄',
		oracle_status_query: '🔄',

		// OpenProject tools
		openproject_create_work_package: '📋',
		openproject_update_work_package: '📋',
		openproject_list_work_packages: '📋',
		openproject_list_projects: '📁',
		openproject_get_project: '📁',
		openproject_create_project: '📁',
		mcp_create_work_package: '📋',
		mcp_list_work_packages: '📋',
		mcp_list_projects: '📁',

		// n8n tools
		n8n_trigger: '⚡',
		n8n_trigger_webhook_workflow: '⚡',
		n8n_execute_workflow: '⚡',
		n8n_create_workflow: '⚡',
		n8n_list_workflows: '⚡',
		n8n_search_nodes: '⚡',

		// Audio / transcription
		transcribe_audio_mcp: '🎤',
		transcribe_audio_async_mcp: '🎤',

		// System tools
		task: '🤖',
		agent: '👤',
		memory: '🧠',
		calculator: '🔢',

		// Default
		unknown: '●'
	};

	// Fuzzy icon lookup: match by prefix/substring for tools not in exact map
	function getToolIconFuzzy(toolName: string): string {
		const lower = toolName?.toLowerCase() || '';
		// Exact match first
		if (TOOL_ICONS[lower]) return TOOL_ICONS[lower];
		// Prefix match
		if (lower.startsWith('openproject_')) return '📋';
		if (lower.startsWith('mcp_')) return '🔌';
		if (lower.startsWith('n8n_')) return '⚡';
		if (lower.startsWith('vanna_')) return '🧠';
		if (lower.startsWith('bpmn_') || lower.startsWith('bpmn')) return '🔄';
		if (lower.startsWith('ragflow_')) return '📚';
		if (lower.startsWith('generate_')) return '📄';
		if (lower.startsWith('create_')) return '📊';
		if (lower.startsWith('flowise_')) return '🤖';
		if (lower.startsWith('bds_')) return '🏢';
		if (lower.includes('sql') || lower.includes('query') || lower.includes('oracle')) return '🗄️';
		if (lower.includes('chart')) return '📈';
		if (lower.includes('search')) return '🔍';
		return '●';
	}

	// Iteration type definition
	interface Iteration {
		number: number;
		events: any[];
		tools: Array<{
			name: string;
			status: 'running' | 'success' | 'error';
			startTime: number;
			endTime?: number;
			duration?: number;
			output?: string;
			input?: string;
		}>;
		thinking?: {
			status: string;
			thought?: string;
		};
	}

	/**
	 * Filter noisy internal events from LangGraph astream_events.
	 * Backend emits nested on_chain_start/end for every internal RunnableSequence,
	 * creating many step_start/step_end pairs with 0-1ms duration.
	 * We keep only: tool events, meaningful step events, thinking events, done.
	 */
	function filterNoisyEvents(events: any[]): any[] {
		// Build a map of step_end by run_id to check duration
		const stepEndDurations = new Map<string, number>();
		for (const e of events) {
			if (e.type === 'step_end' && e.data?.run_id) {
				stepEndDurations.set(e.data.run_id, e.duration_ms ?? 0);
			}
		}

		// Track which run_ids had matching step_end with 0ms (noise)
		const noisyRunIds = new Set<string>();
		for (const [runId, duration] of stepEndDurations) {
			if (duration !== undefined && duration <= 5) {
				noisyRunIds.add(runId);
			}
		}

		return events.filter((e) => {
			// Always keep tool, thinking, done, stream_end events
			if (
				e.type === 'tool_start' ||
				e.type === 'tool_end' ||
				e.type === 'thinking' ||
				e.type === 'thought' ||
				e.type === 'done' ||
				e.type === 'stream_end'
			) {
				return true;
			}

			// For step events, filter out 0ms noise
			if (e.type === 'step_start' || e.type === 'step_end') {
				const runId = e.data?.run_id;
				if (runId && noisyRunIds.has(runId)) {
					return false; // Skip noisy internal chain events
				}
				return true;
			}

			return true;
		});
	}

	// Group events by iteration
	function groupByIteration(events: any[]): Iteration[] {
		const groups = new Map<number, Iteration>();
		let currentIter = 1;

		// Filter out noise before grouping
		const filtered = filterNoisyEvents(events);

		for (const event of filtered) {
			const iter = event.data?.iteration || currentIter;

			if (!groups.has(iter)) {
				groups.set(iter, {
					number: iter,
					events: [],
					tools: []
				});
			}

			const group = groups.get(iter)!;
			group.events.push(event);

			// Handle tool events (using underscore format from backend)
			if (event.type === 'tool_start') {
				group.tools.push({
					name: event.data?.tool_name || 'unknown',
					status: 'running',
					startTime: event.timestamp || Date.now(),
					input: event.data?.input_preview || event.data?.input || ''
				});
			} else if (event.type === 'tool_end') {
				const toolName = event.data?.tool_name;
				const tool = group.tools.find((t) => t.name === toolName && t.status === 'running');
				if (tool) {
					tool.status = event.data?.success !== false ? 'success' : 'error';
					tool.endTime = event.timestamp || Date.now();
					tool.duration = event.duration_ms || (tool.endTime - tool.startTime);
					tool.output = event.data?.output_summary || event.data?.output || '';
				}
			}

			// Handle thinking events (underscore format)
			if (event.type === 'thinking' || event.type === 'thought') {
				group.thinking = {
					status: event.data?.status || 'churning',
					thought: event.data?.thought || event.data?.content || ''
				};
			}

			// Handle step events for progress display
			if (event.type === 'step_start') {
				group.thinking = {
					status: 'running',
					thought: event.data?.step_name || event.data?.node_name || ''
				};
			} else if (event.type === 'step_end') {
				// Clear thinking status when step ends
				if (group.thinking) {
					group.thinking.status = 'completed';
				}
			}

			// Update current iteration
			if (event.data?.iteration) {
				currentIter = event.data.iteration;
			}
		}

		return Array.from(groups.values()).sort((a, b) => a.number - b.number);
	}

	// Calculate total duration
	function calculateTotalDuration(events: any[]): number {
		if (events.length < 2) return 0;

		const timestamps = events
			.filter((e) => e.timestamp)
			.map((e) => e.timestamp)
			.sort((a, b) => a - b);

		if (timestamps.length < 2) return 0;

		return timestamps[timestamps.length - 1] - timestamps[0];
	}

	// Format duration
	function formatDuration(ms: number): string {
		if (ms < 1000) return `${ms}ms`;
		if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
		const mins = Math.floor(ms / 60000);
		const secs = ((ms % 60000) / 1000).toFixed(0);
		return `${mins}m ${secs}s`;
	}

	// Get tool icon (exact match → fuzzy prefix match → default)
	function getToolIcon(toolName: string): string {
		return getToolIconFuzzy(toolName);
	}

	// Truncate text
	function truncate(text: string, maxLength: number = 100): string {
		if (!text) return '';
		if (text.length <= maxLength) return text;
		return text.slice(0, maxLength) + '...';
	}

	// Reactive variables
	$: iterations = groupByIteration(events);
	$: currentIteration = Math.max(...iterations.map((i) => i.number), 0);

	// Check if currently thinking/working
	// Show spinner if:
	// 1. Last meaningful step event is step_start (not a noisy 0ms internal event)
	// 2. OR any tool is currently running (no tool_end yet)
	// 3. AND stream has not ended (no done/stream_end event)
	$: {
		// Check if stream has ended
		const streamEnded = events.some((e) => e.type === 'stream_end' || e.type === 'done');

		if (streamEnded) {
			isThinking = false;
		} else {
			// Use filtered events (same filter as groupByIteration) to avoid noise
			const filtered = filterNoisyEvents(events);

			// Check step events from filtered set
			const stepEvents = filtered.filter(
				(e) => e.type === 'step_start' || e.type === 'step_end' ||
				       e.type === 'thinking' || e.type === 'thought'
			);
			const lastStepEvent = stepEvents[stepEvents.length - 1];

			// Determine if step is running
			let stepIsRunning = false;
			if (lastStepEvent) {
				if (lastStepEvent.type === 'step_start') {
					stepIsRunning = true;
				} else if (lastStepEvent.type === 'thinking' || lastStepEvent.type === 'thought') {
					const status = lastStepEvent.data?.status;
					stepIsRunning = !status || status === 'churning' || status === 'running';
				}
			}

			// Check if any tool is currently running
			const hasRunningTool = iterations.some((iter) =>
				iter.tools.some((tool) => tool.status === 'running')
			);

			// Also show spinner if we have events but no tool completed yet (initial processing)
			const hasAnyEvents = filtered.length > 0;
			const hasAnyCompletedTool = iterations.some((iter) =>
				iter.tools.some((tool) => tool.status !== 'running')
			);
			const isInitialProcessing = hasAnyEvents && !hasAnyCompletedTool && filtered.length < 3;

			isThinking = stepIsRunning || hasRunningTool || isInitialProcessing;
		}
	}

	$: totalDuration = calculateTotalDuration(events);
	$: hasReflection = events.some((e) => e.type === 'stream_end' || e.type === 'done');
</script>

<div class="agentic-loop">
	<!-- Current Thinking Status (Spinner) -->
	{#if isThinking}
		<div class="churning" transition:fade={{ duration: 200 }}>
			<SpinnerVerb isActive={true} />
		</div>
	{/if}

	<!-- Iterations -->
	{#each iterations as iteration (iteration.number)}
		<div class="iteration" transition:slide={{ duration: 200 }}>
			<!-- Iteration Header -->
			{#if iterations.length > 1}
				<div class="iteration-header">
					<span class="iteration-badge">#{iteration.number}</span>
				</div>
			{/if}

			<!-- Tools in this iteration -->
			{#each iteration.tools as tool}
				<div
					class="tool-item"
					class:success={tool.status === 'success'}
					class:error={tool.status === 'error'}
					class:running={tool.status === 'running'}
				>
					<!-- Tool Start -->
					<div class="tool-start">
						<span class="icon">{getToolIcon(tool.name)}</span>
						<span class="name">{tool.name}</span>
						{#if tool.status === 'running'}
							<span class="running-indicator">...</span>
						{/if}
						{#if tool.input && tool.input.length > 0}
							<span class="input">{truncate(tool.input, 60)}</span>
						{/if}
					</div>

					<!-- Tool End -->
					{#if tool.status !== 'running'}
						<div class="tool-end">
							<span class="end-marker">└─ ⎿</span>
							{#if tool.output}
								<span class="output">{truncate(tool.output, 150)}</span>
							{/if}
							{#if tool.duration !== undefined}
								<span class="duration">in {formatDuration(tool.duration)}</span>
							{/if}
						</div>
					{/if}
				</div>
			{/each}

			<!-- Thinking Display (Optional) -->
			{#if showThinking && iteration.thinking?.thought}
				<div class="thought" transition:fade={{ duration: 150 }}>
					<span class="thought-icon">💭</span>
					<span class="thought-text">{truncate(iteration.thinking.thought, 200)}</span>
				</div>
			{/if}
		</div>
	{/each}

	<!-- Cogitation Summary (Final) -->
	{#if totalDuration > 0 && !isThinking && (hasReflection || iterations.length > 0)}
		<div class="cogitation" transition:fade={{ duration: 200 }}>
			<span class="cogitation-icon">✻</span>
			<span class="cogitation-text">Cogitated for {formatDuration(totalDuration)}</span>
		</div>
	{/if}
</div>

<style>
	.agentic-loop {
		font-family: var(--hbc-font-mono, ui-monospace, monospace);
		font-size: var(--hbc-font-size-sm, 0.875rem);
		padding: 0.5rem;
		line-height: 1.6;
	}

	/* Churning/Thinking State */
	.churning {
		padding: 0.25rem 0;
		margin-bottom: 0.5rem;
	}

	/* Iteration Container */
	.iteration {
		margin: 0.5rem 0;
		padding-left: 0.75rem;
		border-left: 2px solid var(--hbc-border-default, #374151);
	}

	.iteration-header {
		margin-bottom: 0.5rem;
	}

	.iteration-badge {
		display: inline-block;
		font-size: var(--hbc-font-size-xs, 0.75rem);
		color: var(--hbc-text-secondary, #9ca3af);
		background: var(--hbc-bg-secondary, #1f2937);
		padding: 0.15rem 0.5rem;
		border-radius: 4px;
		font-weight: 600;
	}

	/* Tool Items */
	.tool-item {
		margin: 0.5rem 0;
	}

	.tool-start {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		color: var(--hbc-accent, #3b82f6);
		font-weight: 500;
		flex-wrap: wrap;
	}

	.tool-start .icon {
		width: 1.2rem;
		text-align: center;
		font-size: 1rem;
		flex-shrink: 0;
	}

	.tool-start .name {
		font-weight: 600;
	}

	.tool-start .input {
		color: var(--hbc-text-secondary, #9ca3af);
		font-size: var(--hbc-font-size-xs, 0.75rem);
		font-style: italic;
		flex: 1;
		min-width: 0;
	}

	.tool-start .running-indicator {
		animation: blink 1s step-end infinite;
		color: var(--hbc-warning, #f59e0b);
		font-weight: bold;
	}

	@keyframes blink {
		50% {
			opacity: 0;
		}
	}

	/* Tool End Result */
	.tool-end {
		margin-left: 1.7rem;
		margin-top: 0.25rem;
		display: flex;
		align-items: baseline;
		gap: 0.5rem;
		flex-wrap: wrap;
		font-size: var(--hbc-font-size-xs, 0.75rem);
	}

	.tool-item.success .tool-end {
		color: var(--hbc-success-text, #10b981);
	}

	.tool-item.error .tool-end {
		color: var(--hbc-error-text, #ef4444);
	}

	.tool-end .end-marker {
		flex-shrink: 0;
	}

	.tool-end .output {
		color: var(--hbc-text-primary, #e5e5e5);
		flex: 1;
		min-width: 0;
	}

	.tool-end .duration {
		color: var(--hbc-text-tertiary, #6b6b6b);
		flex-shrink: 0;
	}

	/* Thinking Display */
	.thought {
		margin: 0.5rem 0;
		padding: 0.5rem;
		background: var(--hbc-bg-tertiary, #111827);
		border-radius: 6px;
		display: flex;
		align-items: start;
		gap: 0.5rem;
		border-left: 3px solid var(--hbc-info-border, #06b6d4);
	}

	.thought-icon {
		flex-shrink: 0;
		font-size: 1rem;
	}

	.thought-text {
		color: var(--hbc-text-secondary, #d1d5db);
		font-size: var(--hbc-font-size-xs, 0.75rem);
		font-style: italic;
		line-height: 1.5;
	}

	/* Cogitation Summary */
	.cogitation {
		margin-top: 0.75rem;
		padding: 0.5rem 0;
		display: flex;
		align-items: center;
		gap: 0.5rem;
		color: var(--hbc-info-text, #06b6d4);
		font-style: italic;
		font-weight: 500;
		border-top: 1px solid var(--hbc-border-light, #374151);
		padding-top: 0.75rem;
	}

	.cogitation-icon {
		font-size: 1.1em;
		animation: rotate 2s ease-in-out;
	}

	@keyframes rotate {
		from {
			transform: rotate(0deg);
		}
		to {
			transform: rotate(360deg);
		}
	}

	/* Reduced motion support */
	@media (prefers-reduced-motion: reduce) {
		.tool-start .running-indicator,
		.cogitation-icon {
			animation: none;
		}
	}
</style>
