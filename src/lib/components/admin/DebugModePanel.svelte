<script lang="ts">
	/**
	 * Debug Mode Panel
	 * Admin panel for debugging LangGraph workflows
	 *
	 * Features:
	 * - Real-time workflow execution tracing
	 * - Tool call inspection
	 * - State visualization
	 * - Error stack traces
	 * - Performance metrics
	 */

	import { onMount, onDestroy } from 'svelte';

	// Debug configuration
	let debugEnabled = false;
	let verboseLogging = false;
	let captureToolCalls = true;
	let captureStateChanges = true;
	let maxLogSize = 1000; // Max log entries

	// Debug data
	let workflowTraces = [];
	let toolCalls = [];
	let stateSnapshots = [];
	let errors = [];
	let performanceMetrics = {};

	// UI state
	let selectedTrace = null;
	let selectedTab = 'traces'; // traces | tools | state | errors | perf
	let autoScroll = true;
	let filterText = '';

	// WebSocket connection for real-time updates
	let ws: WebSocket = null;

	onMount(() => {
		loadDebugConfig();
		connectWebSocket();
	});

	onDestroy(() => {
		if (ws) {
			ws.close();
		}
	});

	async function loadDebugConfig() {
		try {
			const response = await fetch('/api/admin/debug/config');
			if (response.ok) {
				const config = await response.json();
				debugEnabled = config.debug_enabled ?? false;
				verboseLogging = config.verbose_logging ?? false;
				captureToolCalls = config.capture_tool_calls ?? true;
				captureStateChanges = config.capture_state_changes ?? true;
				maxLogSize = config.max_log_size ?? 1000;
			}
		} catch (error) {
			console.error('Failed to load debug config:', error);
		}
	}

	async function saveDebugConfig() {
		try {
			const response = await fetch('/api/admin/debug/config', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					debug_enabled: debugEnabled,
					verbose_logging: verboseLogging,
					capture_tool_calls: captureToolCalls,
					capture_state_changes: captureStateChanges,
					max_log_size: maxLogSize
				})
			});

			if (response.ok) {
				alert('Debug configuration saved!');
			}
		} catch (error) {
			console.error('Failed to save debug config:', error);
		}
	}

	function connectWebSocket() {
		if (!debugEnabled) return;

		const wsUrl = `ws://${window.location.host}/ws/debug`;
		ws = new WebSocket(wsUrl);

		ws.onmessage = (event) => {
			const data = JSON.parse(event.data);
			handleDebugEvent(data);
		};

		ws.onerror = (error) => {
			console.error('WebSocket error:', error);
		};

		ws.onclose = () => {
			// Reconnect after 5 seconds
			setTimeout(connectWebSocket, 5000);
		};
	}

	function handleDebugEvent(event) {
		switch (event.type) {
			case 'workflow_trace':
				workflowTraces = [event.data, ...workflowTraces].slice(0, maxLogSize);
				break;

			case 'tool_call':
				toolCalls = [event.data, ...toolCalls].slice(0, maxLogSize);
				break;

			case 'state_change':
				stateSnapshots = [event.data, ...stateSnapshots].slice(0, maxLogSize);
				break;

			case 'error':
				errors = [event.data, ...errors].slice(0, maxLogSize);
				break;

			case 'performance':
				performanceMetrics = event.data;
				break;
		}

		// Auto-scroll if enabled
		if (autoScroll) {
			scrollToBottom();
		}
	}

	function scrollToBottom() {
		const container = document.getElementById('debug-content');
		if (container) {
			container.scrollTop = container.scrollHeight;
		}
	}

	function clearLogs() {
		workflowTraces = [];
		toolCalls = [];
		stateSnapshots = [];
		errors = [];
	}

	function exportLogs() {
		const logs = {
			workflow_traces: workflowTraces,
			tool_calls: toolCalls,
			state_snapshots: stateSnapshots,
			errors: errors,
			performance_metrics: performanceMetrics,
			exported_at: new Date().toISOString()
		};

		const blob = new Blob([JSON.stringify(logs, null, 2)], { type: 'application/json' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `debug-logs-${Date.now()}.json`;
		a.click();
	}

	function getFilteredTraces() {
		if (!filterText) return workflowTraces;
		return workflowTraces.filter((trace) =>
			JSON.stringify(trace).toLowerCase().includes(filterText.toLowerCase())
		);
	}

	function formatTimestamp(timestamp: string) {
		return new Date(timestamp).toLocaleTimeString();
	}

	function formatDuration(ms: number) {
		if (ms < 1000) return `${ms.toFixed(0)}ms`;
		return `${(ms / 1000).toFixed(2)}s`;
	}
</script>

<div class="debug-panel">
	<div class="panel-header">
		<h2>Debug Mode</h2>
		<p class="text-sm text-gray-500">Real-time workflow debugging and tracing</p>
	</div>

	<!-- Configuration Section -->
	<div class="section">
		<h3>Configuration</h3>

		<div class="config-grid">
			<div class="form-control">
				<label class="cursor-pointer flex items-center gap-2">
					<input type="checkbox" class="toggle toggle-primary" bind:checked={debugEnabled} />
					<span>Enable Debug Mode</span>
				</label>
				<small class="text-gray-500">Capture all workflow execution details</small>
			</div>

			<div class="form-control">
				<label class="cursor-pointer flex items-center gap-2">
					<input
						type="checkbox"
						class="toggle toggle-primary"
						bind:checked={verboseLogging}
						disabled={!debugEnabled}
					/>
					<span>Verbose Logging</span>
				</label>
				<small class="text-gray-500">Include detailed internal logs</small>
			</div>

			<div class="form-control">
				<label class="cursor-pointer flex items-center gap-2">
					<input
						type="checkbox"
						class="toggle toggle-primary"
						bind:checked={captureToolCalls}
						disabled={!debugEnabled}
					/>
					<span>Capture Tool Calls</span>
				</label>
				<small class="text-gray-500">Log all tool invocations</small>
			</div>

			<div class="form-control">
				<label class="cursor-pointer flex items-center gap-2">
					<input
						type="checkbox"
						class="toggle toggle-primary"
						bind:checked={captureStateChanges}
						disabled={!debugEnabled}
					/>
					<span>Capture State Changes</span>
				</label>
				<small class="text-gray-500">Log workflow state snapshots</small>
			</div>
		</div>

		<div class="actions mt-4">
			<button class="btn btn-primary" on:click={saveDebugConfig}>Save Configuration</button>
		</div>
	</div>

	<!-- Debug Console -->
	<div class="section mt-6">
		<div class="console-header">
			<h3>Debug Console</h3>

			<div class="console-actions">
				<input
					type="text"
					placeholder="Filter logs..."
					class="input input-sm input-bordered"
					bind:value={filterText}
				/>

				<label class="cursor-pointer flex items-center gap-2">
					<input type="checkbox" class="checkbox checkbox-sm" bind:checked={autoScroll} />
					<span class="text-sm">Auto-scroll</span>
				</label>

				<button class="btn btn-sm btn-secondary" on:click={clearLogs}>Clear</button>
				<button class="btn btn-sm btn-secondary" on:click={exportLogs}>Export</button>
			</div>
		</div>

		<!-- Tabs -->
		<div class="tabs tabs-boxed">
			<button
				class="tab"
				class:tab-active={selectedTab === 'traces'}
				on:click={() => (selectedTab = 'traces')}
			>
				Traces ({workflowTraces.length})
			</button>
			<button
				class="tab"
				class:tab-active={selectedTab === 'tools'}
				on:click={() => (selectedTab = 'tools')}
			>
				Tool Calls ({toolCalls.length})
			</button>
			<button
				class="tab"
				class:tab-active={selectedTab === 'state'}
				on:click={() => (selectedTab = 'state')}
			>
				State ({stateSnapshots.length})
			</button>
			<button
				class="tab"
				class:tab-active={selectedTab === 'errors'}
				on:click={() => (selectedTab = 'errors')}
			>
				Errors ({errors.length})
			</button>
			<button
				class="tab"
				class:tab-active={selectedTab === 'perf'}
				on:click={() => (selectedTab = 'perf')}
			>
				Performance
			</button>
		</div>

		<!-- Content -->
		<div id="debug-content" class="debug-content">
			{#if selectedTab === 'traces'}
				<div class="trace-list">
					{#each getFilteredTraces() as trace}
						<div class="trace-item" class:selected={selectedTrace === trace}>
							<div class="trace-header">
								<span class="timestamp">{formatTimestamp(trace.timestamp)}</span>
								<span class="badge badge-{trace.status}">{trace.status}</span>
								<span class="duration">{formatDuration(trace.duration_ms)}</span>
							</div>
							<div class="trace-body">
								<strong>{trace.workflow_name}</strong>
								<pre>{JSON.stringify(trace.input, null, 2)}</pre>
							</div>
						</div>
					{/each}
				</div>
			{/if}

			{#if selectedTab === 'tools'}
				<div class="tool-list">
					{#each toolCalls as tool}
						<div class="tool-item">
							<div class="tool-header">
								<span class="timestamp">{formatTimestamp(tool.timestamp)}</span>
								<span class="tool-name">{tool.tool_name}</span>
								<span class="duration">{formatDuration(tool.duration_ms)}</span>
							</div>
							<div class="tool-body">
								<div class="tool-section">
									<strong>Input:</strong>
									<pre>{JSON.stringify(tool.input, null, 2)}</pre>
								</div>
								<div class="tool-section">
									<strong>Output:</strong>
									<pre>{JSON.stringify(tool.output, null, 2)}</pre>
								</div>
							</div>
						</div>
					{/each}
				</div>
			{/if}

			{#if selectedTab === 'state'}
				<div class="state-list">
					{#each stateSnapshots as snapshot}
						<div class="state-item">
							<div class="state-header">
								<span class="timestamp">{formatTimestamp(snapshot.timestamp)}</span>
								<span class="node">{snapshot.node_name}</span>
							</div>
							<div class="state-body">
								<pre>{JSON.stringify(snapshot.state, null, 2)}</pre>
							</div>
						</div>
					{/each}
				</div>
			{/if}

			{#if selectedTab === 'errors'}
				<div class="error-list">
					{#each errors as error}
						<div class="error-item">
							<div class="error-header">
								<span class="timestamp">{formatTimestamp(error.timestamp)}</span>
								<span class="error-type">{error.error_type}</span>
							</div>
							<div class="error-body">
								<strong>{error.message}</strong>
								<pre class="stack-trace">{error.stack_trace}</pre>
							</div>
						</div>
					{/each}
				</div>
			{/if}

			{#if selectedTab === 'perf'}
				<div class="perf-metrics">
					<div class="metric-card">
						<h4>Average Response Time</h4>
						<div class="metric-value">{formatDuration(performanceMetrics.avg_response_time || 0)}</div>
					</div>

					<div class="metric-card">
						<h4>Total Requests</h4>
						<div class="metric-value">{performanceMetrics.total_requests || 0}</div>
					</div>

					<div class="metric-card">
						<h4>Error Rate</h4>
						<div class="metric-value">{((performanceMetrics.error_rate || 0) * 100).toFixed(1)}%</div>
					</div>

					<div class="metric-card">
						<h4>Active Workflows</h4>
						<div class="metric-value">{performanceMetrics.active_workflows || 0}</div>
					</div>
				</div>
			{/if}
		</div>
	</div>
</div>

<style>
	.debug-panel {
		padding: 1.5rem;
	}

	.panel-header h2 {
		font-size: 1.5rem;
		font-weight: 700;
		margin-bottom: 0.5rem;
	}

	.section {
		background: var(--card-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1.5rem;
	}

	.section h3 {
		font-size: 1.125rem;
		font-weight: 600;
		margin-bottom: 1rem;
	}

	.config-grid {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 1rem;
	}

	.console-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 1rem;
	}

	.console-actions {
		display: flex;
		gap: 0.5rem;
		align-items: center;
	}

	.debug-content {
		background: #1e1e1e;
		border-radius: 0.5rem;
		padding: 1rem;
		max-height: 600px;
		overflow-y: auto;
		font-family: 'Courier New', monospace;
		font-size: 0.875rem;
		color: #d4d4d4;
	}

	.trace-item,
	.tool-item,
	.state-item,
	.error-item {
		background: #2d2d2d;
		border: 1px solid #404040;
		border-radius: 0.25rem;
		padding: 0.75rem;
		margin-bottom: 0.5rem;
	}

	.trace-header,
	.tool-header,
	.state-header,
	.error-header {
		display: flex;
		gap: 0.5rem;
		align-items: center;
		margin-bottom: 0.5rem;
		font-size: 0.75rem;
	}

	.timestamp {
		color: #858585;
	}

	.duration {
		color: #4ec9b0;
		margin-left: auto;
	}

	.tool-name,
	.node {
		color: #dcdcaa;
		font-weight: 600;
	}

	.error-type {
		color: #f48771;
		font-weight: 600;
	}

	pre {
		background: #1e1e1e;
		padding: 0.5rem;
		border-radius: 0.25rem;
		overflow-x: auto;
		font-size: 0.8rem;
		color: #d4d4d4;
	}

	.stack-trace {
		color: #f48771;
		max-height: 200px;
		overflow-y: auto;
	}

	.perf-metrics {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 1rem;
	}

	.metric-card {
		background: #2d2d2d;
		border: 1px solid #404040;
		border-radius: 0.5rem;
		padding: 1rem;
		text-align: center;
	}

	.metric-card h4 {
		font-size: 0.875rem;
		color: #858585;
		margin-bottom: 0.5rem;
	}

	.metric-value {
		font-size: 1.5rem;
		font-weight: 700;
		color: #4ec9b0;
	}

	.badge-success {
		background: rgba(34, 197, 94, 0.2);
		color: #22c55e;
	}

	.badge-error {
		background: rgba(244, 135, 113, 0.2);
		color: #f48771;
	}

	.badge-pending {
		background: rgba(251, 191, 36, 0.2);
		color: #fbbf24;
	}

	.actions {
		display: flex;
		justify-content: flex-end;
	}
</style>
