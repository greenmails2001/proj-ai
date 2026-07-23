<script lang="ts">
	/**
	 * Parallel Execution Monitor
	 * Monitor concurrent workflow executions and tool calls
	 *
	 * Features:
	 * - Real-time parallel execution visualization
	 * - Gantt chart view of concurrent operations
	 * - Bottleneck detection
	 * - Thread pool utilization
	 */

	import { onMount, onDestroy } from 'svelte';

	// Execution state
	let activeExecutions = [];
	let completedExecutions = [];
	let parallelismStats = {
		max_concurrent: 0,
		current_concurrent: 0,
		avg_concurrent: 0,
		thread_pool_size: 10,
		thread_utilization: 0
	};

	// UI state
	let selectedView = 'realtime'; // realtime | gantt | stats
	let maxHistorySize = 100;

	// WebSocket for real-time updates
	let ws: WebSocket = null;

	onMount(() => {
		connectWebSocket();
	});

	onDestroy(() => {
		if (ws) {
			ws.close();
		}
	});

	function connectWebSocket() {
		const wsUrl = `ws://${window.location.host}/ws/parallel-monitor`;
		ws = new WebSocket(wsUrl);

		ws.onmessage = (event) => {
			const data = JSON.parse(event.data);
			handleExecutionEvent(data);
		};

		ws.onerror = (error) => {
			console.error('WebSocket error:', error);
		};

		ws.onclose = () => {
			setTimeout(connectWebSocket, 5000);
		};
	}

	function handleExecutionEvent(event) {
		switch (event.type) {
			case 'execution_started':
				activeExecutions = [...activeExecutions, event.data];
				updateParallelismStats();
				break;

			case 'execution_completed':
				const execution = activeExecutions.find((e) => e.id === event.data.id);
				if (execution) {
					execution.status = 'completed';
					execution.end_time = event.data.end_time;
					execution.duration_ms = event.data.duration_ms;
					completedExecutions = [execution, ...completedExecutions].slice(0, maxHistorySize);
					activeExecutions = activeExecutions.filter((e) => e.id !== event.data.id);
				}
				updateParallelismStats();
				break;

			case 'execution_failed':
				const failedExecution = activeExecutions.find((e) => e.id === event.data.id);
				if (failedExecution) {
					failedExecution.status = 'failed';
					failedExecution.error = event.data.error;
					completedExecutions = [failedExecution, ...completedExecutions].slice(0, maxHistorySize);
					activeExecutions = activeExecutions.filter((e) => e.id !== event.data.id);
				}
				updateParallelismStats();
				break;

			case 'stats_update':
				parallelismStats = event.data;
				break;
		}
	}

	function updateParallelismStats() {
		const currentConcurrent = activeExecutions.length;
		parallelismStats.current_concurrent = currentConcurrent;
		parallelismStats.max_concurrent = Math.max(
			parallelismStats.max_concurrent,
			currentConcurrent
		);
		parallelismStats.thread_utilization =
			(currentConcurrent / parallelismStats.thread_pool_size) * 100;
	}

	function formatDuration(ms: number) {
		if (ms < 1000) return `${ms.toFixed(0)}ms`;
		return `${(ms / 1000).toFixed(2)}s`;
	}

	function formatTimestamp(timestamp: string) {
		return new Date(timestamp).toLocaleTimeString();
	}

	function getProgressPercentage(execution: any) {
		if (!execution.start_time) return 0;
		const now = Date.now();
		const elapsed = now - new Date(execution.start_time).getTime();
		const estimated = execution.estimated_duration_ms || 5000;
		return Math.min((elapsed / estimated) * 100, 95);
	}

	function getGanttChartData() {
		// Combine active and recent completed executions
		const allExecutions = [...activeExecutions, ...completedExecutions.slice(0, 20)];

		// Find time range
		if (allExecutions.length === 0) return { executions: [], startTime: 0, endTime: 0 };

		const times = allExecutions.map((e) => new Date(e.start_time).getTime());
		const startTime = Math.min(...times);
		const endTime = Math.max(
			...allExecutions.map((e) =>
				e.end_time ? new Date(e.end_time).getTime() : Date.now()
			)
		);

		return {
			executions: allExecutions.map((e) => ({
				...e,
				startOffset: ((new Date(e.start_time).getTime() - startTime) / (endTime - startTime)) * 100,
				width: e.end_time
					? ((new Date(e.end_time).getTime() - new Date(e.start_time).getTime()) /
							(endTime - startTime)) *
						100
					: ((Date.now() - new Date(e.start_time).getTime()) / (endTime - startTime)) * 100
			})),
			startTime,
			endTime
		};
	}

	$: ganttData = getGanttChartData();
</script>

<div class="monitor-panel">
	<div class="panel-header">
		<h2>Parallel Execution Monitor</h2>
		<p class="text-sm text-gray-500">Real-time monitoring of concurrent workflow executions</p>
	</div>

	<!-- Stats Cards -->
	<div class="stats-grid">
		<div class="stat-card">
			<h4>Current Concurrent</h4>
			<div class="stat-value">{parallelismStats.current_concurrent}</div>
			<div class="stat-label">Active executions</div>
		</div>

		<div class="stat-card">
			<h4>Max Concurrent</h4>
			<div class="stat-value">{parallelismStats.max_concurrent}</div>
			<div class="stat-label">Peak parallelism</div>
		</div>

		<div class="stat-card">
			<h4>Thread Utilization</h4>
			<div class="stat-value">{parallelismStats.thread_utilization.toFixed(1)}%</div>
			<div class="progress-bar">
				<div
					class="progress-fill"
					style="width: {parallelismStats.thread_utilization}%"
					class:high-util={parallelismStats.thread_utilization > 80}
				/>
			</div>
			<div class="stat-label">
				{parallelismStats.current_concurrent} / {parallelismStats.thread_pool_size} threads
			</div>
		</div>

		<div class="stat-card">
			<h4>Completed Total</h4>
			<div class="stat-value">{completedExecutions.length}</div>
			<div class="stat-label">This session</div>
		</div>
	</div>

	<!-- View Selector -->
	<div class="view-selector">
		<button
			class="btn btn-sm"
			class:btn-primary={selectedView === 'realtime'}
			on:click={() => (selectedView = 'realtime')}
		>
			Real-time View
		</button>
		<button
			class="btn btn-sm"
			class:btn-primary={selectedView === 'gantt'}
			on:click={() => (selectedView = 'gantt')}
		>
			Gantt Chart
		</button>
		<button
			class="btn btn-sm"
			class:btn-primary={selectedView === 'stats'}
			on:click={() => (selectedView = 'stats')}
		>
			Statistics
		</button>
	</div>

	<!-- Real-time View -->
	{#if selectedView === 'realtime'}
		<div class="section">
			<h3>Active Executions ({activeExecutions.length})</h3>

			<div class="execution-list">
				{#each activeExecutions as execution}
					<div class="execution-card active">
						<div class="execution-header">
							<span class="execution-id">{execution.id.slice(0, 8)}</span>
							<span class="workflow-name">{execution.workflow_name}</span>
							<span class="timestamp">{formatTimestamp(execution.start_time)}</span>
						</div>

						<div class="execution-progress">
							<div class="progress-bar">
								<div class="progress-fill" style="width: {getProgressPercentage(execution)}%"></div>
							</div>
							<span class="progress-text">{getProgressPercentage(execution).toFixed(0)}%</span>
						</div>

						<div class="execution-info">
							<span>User: {execution.user_id}</span>
							<span>Elapsed: {formatDuration(Date.now() - new Date(execution.start_time).getTime())}</span>
						</div>
					</div>
				{/each}

				{#if activeExecutions.length === 0}
					<div class="empty-state">No active executions</div>
				{/if}
			</div>

			<h3 class="mt-6">Recent Completed ({completedExecutions.length})</h3>

			<div class="execution-list">
				{#each completedExecutions.slice(0, 10) as execution}
					<div class="execution-card" class:failed={execution.status === 'failed'}>
						<div class="execution-header">
							<span class="execution-id">{execution.id.slice(0, 8)}</span>
							<span class="workflow-name">{execution.workflow_name}</span>
							<span class="badge badge-{execution.status}">{execution.status}</span>
							<span class="duration">{formatDuration(execution.duration_ms)}</span>
						</div>

						{#if execution.error}
							<div class="error-message">{execution.error}</div>
						{/if}
					</div>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Gantt Chart View -->
	{#if selectedView === 'gantt'}
		<div class="section">
			<h3>Execution Timeline (Gantt Chart)</h3>

			<div class="gantt-chart">
				{#each ganttData.executions as execution}
					<div class="gantt-row">
						<div class="gantt-label">{execution.workflow_name}</div>
						<div class="gantt-timeline">
							<div
								class="gantt-bar"
								class:active={execution.status !== 'completed' && execution.status !== 'failed'}
								class:failed={execution.status === 'failed'}
								style="left: {execution.startOffset}%; width: {execution.width}%"
								title="{execution.workflow_name} - {formatDuration(execution.duration_ms || 0)}"
							/>
						</div>
					</div>
				{/each}

				{#if ganttData.executions.length === 0}
					<div class="empty-state">No execution data available</div>
				{/if}
			</div>
		</div>
	{/if}

	<!-- Statistics View -->
	{#if selectedView === 'stats'}
		<div class="section">
			<h3>Parallelism Statistics</h3>

			<div class="stats-table">
				<table class="table">
					<tbody>
						<tr>
							<td>Current Concurrent Executions</td>
							<td class="value">{parallelismStats.current_concurrent}</td>
						</tr>
						<tr>
							<td>Maximum Concurrent (Peak)</td>
							<td class="value">{parallelismStats.max_concurrent}</td>
						</tr>
						<tr>
							<td>Average Concurrent</td>
							<td class="value">{parallelismStats.avg_concurrent.toFixed(2)}</td>
						</tr>
						<tr>
							<td>Thread Pool Size</td>
							<td class="value">{parallelismStats.thread_pool_size}</td>
						</tr>
						<tr>
							<td>Thread Utilization</td>
							<td class="value">{parallelismStats.thread_utilization.toFixed(1)}%</td>
						</tr>
						<tr>
							<td>Total Completed (Session)</td>
							<td class="value">{completedExecutions.length}</td>
						</tr>
						<tr>
							<td>Failed Executions</td>
							<td class="value failed">
								{completedExecutions.filter((e) => e.status === 'failed').length}
							</td>
						</tr>
						<tr>
							<td>Success Rate</td>
							<td class="value">
								{completedExecutions.length > 0
									? (
											((completedExecutions.length -
												completedExecutions.filter((e) => e.status === 'failed').length) /
												completedExecutions.length) *
											100
										).toFixed(1)
									: 0}%
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
	{/if}
</div>

<style>
	.monitor-panel {
		padding: 1.5rem;
	}

	.panel-header h2 {
		font-size: 1.5rem;
		font-weight: 700;
		margin-bottom: 0.5rem;
	}

	.stats-grid {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 1rem;
		margin-bottom: 1.5rem;
	}

	.stat-card {
		background: var(--card-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1rem;
		text-align: center;
	}

	.stat-card h4 {
		font-size: 0.875rem;
		color: var(--text-secondary);
		margin-bottom: 0.5rem;
	}

	.stat-value {
		font-size: 2rem;
		font-weight: 700;
		color: var(--primary-color);
	}

	.stat-label {
		font-size: 0.75rem;
		color: var(--text-secondary);
		margin-top: 0.25rem;
	}

	.progress-bar {
		height: 8px;
		background: var(--bg-secondary);
		border-radius: 4px;
		overflow: hidden;
		margin: 0.5rem 0;
	}

	.progress-fill {
		height: 100%;
		background: linear-gradient(90deg, #3b82f6, #8b5cf6);
		transition: width 0.3s ease;
	}

	.progress-fill.high-util {
		background: linear-gradient(90deg, #f59e0b, #ef4444);
	}

	.view-selector {
		display: flex;
		gap: 0.5rem;
		margin-bottom: 1.5rem;
	}

	.section {
		background: var(--card-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1.5rem;
		margin-bottom: 1.5rem;
	}

	.section h3 {
		font-size: 1.125rem;
		font-weight: 600;
		margin-bottom: 1rem;
	}

	.execution-list {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.execution-card {
		background: var(--card-secondary-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1rem;
	}

	.execution-card.active {
		border-color: #3b82f6;
		box-shadow: 0 0 0 1px rgba(59, 130, 246, 0.2);
	}

	.execution-card.failed {
		border-color: #ef4444;
	}

	.execution-header {
		display: flex;
		gap: 0.5rem;
		align-items: center;
		margin-bottom: 0.5rem;
	}

	.execution-id {
		font-family: monospace;
		font-size: 0.75rem;
		color: var(--text-secondary);
	}

	.workflow-name {
		font-weight: 600;
	}

	.timestamp {
		color: var(--text-secondary);
		font-size: 0.875rem;
		margin-left: auto;
	}

	.duration {
		color: var(--success-color);
		font-size: 0.875rem;
	}

	.execution-progress {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin: 0.5rem 0;
	}

	.execution-progress .progress-bar {
		flex: 1;
	}

	.progress-text {
		font-size: 0.75rem;
		color: var(--text-secondary);
		min-width: 40px;
	}

	.execution-info {
		display: flex;
		gap: 1rem;
		font-size: 0.875rem;
		color: var(--text-secondary);
	}

	.error-message {
		background: rgba(239, 68, 68, 0.1);
		border: 1px solid rgba(239, 68, 68, 0.3);
		border-radius: 0.25rem;
		padding: 0.5rem;
		margin-top: 0.5rem;
		font-size: 0.875rem;
		color: #ef4444;
	}

	.gantt-chart {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.gantt-row {
		display: flex;
		align-items: center;
		gap: 1rem;
	}

	.gantt-label {
		width: 200px;
		font-size: 0.875rem;
		font-weight: 600;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.gantt-timeline {
		flex: 1;
		height: 30px;
		background: var(--bg-secondary);
		border-radius: 0.25rem;
		position: relative;
	}

	.gantt-bar {
		position: absolute;
		height: 100%;
		background: linear-gradient(90deg, #3b82f6, #8b5cf6);
		border-radius: 0.25rem;
		transition: all 0.3s ease;
	}

	.gantt-bar.active {
		animation: pulse 2s infinite;
	}

	.gantt-bar.failed {
		background: linear-gradient(90deg, #ef4444, #dc2626);
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.7;
		}
	}

	.stats-table {
		overflow-x: auto;
	}

	.stats-table table {
		width: 100%;
	}

	.stats-table td {
		padding: 0.75rem 1rem;
		border-bottom: 1px solid var(--border-color);
	}

	.stats-table td.value {
		text-align: right;
		font-weight: 600;
		font-size: 1.125rem;
		color: var(--primary-color);
	}

	.stats-table td.failed {
		color: #ef4444;
	}

	.empty-state {
		text-align: center;
		padding: 2rem;
		color: var(--text-secondary);
	}

	.badge-completed {
		background: rgba(34, 197, 94, 0.2);
		color: #22c55e;
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		font-weight: 600;
	}

	.badge-failed {
		background: rgba(239, 68, 68, 0.2);
		color: #ef4444;
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		font-weight: 600;
	}
</style>
