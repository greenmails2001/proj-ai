<script lang="ts">
	/**
	 * Streaming Metrics Dashboard - Phase 11E
	 * =========================================
	 *
	 * Admin dashboard for monitoring streaming performance.
	 *
	 * Features:
	 * - Real-time metrics display
	 * - Active streams list
	 * - Recent sessions table
	 * - Hourly statistics chart
	 * - Auto-refresh (30s interval)
	 *
	 * Author: N9 AI Team
	 * Version: 1.0.0
	 * Created: 2026-01-29
	 * Phase: 11E - Streaming Metrics Dashboard
	 */

	import { onMount, onDestroy } from 'svelte';
	import { fade, slide } from 'svelte/transition';

	// Props
	export let langgraphUrl: string = 'https://localhost:8100';
	export let refreshInterval: number = 30000; // 30 seconds
	export let showHourlyChart: boolean = true;

	// Types
	interface StreamingMetrics {
		active_streams: number;
		active_websockets: number;
		sessions_last_hour: number;
		sessions_completed: number;
		sessions_errors: number;
		avg_duration_ms: number;
		avg_events_per_session: number;
		avg_tokens_per_session: number;
		avg_tools_per_session: number;
		events_per_minute: number;
		tokens_per_minute: number;
		error_rate_percent: number;
		sessions_by_pattern: Record<string, number>;
		langfuse_available: boolean;
		persistence_available: boolean;
		last_updated: string;
	}

	interface ActiveStream {
		thread_id: string;
		pattern: string;
		user_id: string | null;
		started_at: string;
		events_sent: number;
		tokens_streamed: number;
		last_event_at: string | null;
	}

	interface SessionSummary {
		thread_id: string;
		pattern: string | null;
		user_id: string | null;
		start_time: string;
		end_time: string | null;
		duration_ms: number;
		total_events: number;
		tokens_streamed: number;
		tools_executed: number;
		status: string;
		error_message: string | null;
	}

	interface HourlyStat {
		hour: string;
		sessions: number;
		completed: number;
		errors: number;
		avg_events: number;
		avg_tokens: number;
		avg_duration_ms: number;
	}

	interface FullSummary {
		metrics: StreamingMetrics;
		active_streams: ActiveStream[];
		recent_sessions: SessionSummary[];
		hourly_stats: HourlyStat[];
	}

	// State
	let loading = true;
	let error: string | null = null;
	let summary: FullSummary | null = null;
	let lastRefresh: Date | null = null;
	let refreshTimer: ReturnType<typeof setInterval> | null = null;

	// Active tab
	let activeTab: 'overview' | 'streams' | 'sessions' | 'hourly' = 'overview';

	// Fetch metrics
	async function fetchMetrics() {
		try {
			const response = await fetch(`${langgraphUrl}/metrics/streaming/full`, {
				headers: { Accept: 'application/json' }
			});

			if (!response.ok) {
				throw new Error(`HTTP ${response.status}: ${response.statusText}`);
			}

			const data = await response.json();
			if (data.success) {
				summary = data.data;
				lastRefresh = new Date();
				error = null;
			} else {
				throw new Error('API returned error');
			}
		} catch (e: any) {
			console.error('Failed to fetch metrics:', e);
			error = e.message;
		} finally {
			loading = false;
		}
	}

	// Format duration
	function formatDuration(ms: number): string {
		if (ms < 1000) return `${ms}ms`;
		if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
		const min = Math.floor(ms / 60000);
		const sec = Math.floor((ms % 60000) / 1000);
		return `${min}m ${sec}s`;
	}

	// Format timestamp
	function formatTime(ts: string): string {
		return new Date(ts).toLocaleTimeString();
	}

	// Format date-time
	function formatDateTime(ts: string): string {
		const d = new Date(ts);
		return `${d.toLocaleDateString()} ${d.toLocaleTimeString()}`;
	}

	// Get status color
	function getStatusColor(status: string): string {
		switch (status) {
			case 'completed':
				return 'text-green-600 dark:text-green-400';
			case 'error':
				return 'text-red-600 dark:text-red-400';
			case 'running':
				return 'text-yellow-600 dark:text-yellow-400';
			default:
				return 'text-gray-600 dark:text-gray-400';
		}
	}

	// Get status badge
	function getStatusBadge(status: string): string {
		switch (status) {
			case 'completed':
				return 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400';
			case 'error':
				return 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400';
			case 'running':
				return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400';
			default:
				return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300';
		}
	}

	// Start auto-refresh
	onMount(() => {
		fetchMetrics();
		if (refreshInterval > 0) {
			refreshTimer = setInterval(fetchMetrics, refreshInterval);
		}
	});

	// Cleanup
	onDestroy(() => {
		if (refreshTimer) {
			clearInterval(refreshTimer);
		}
	});
</script>

<div class="streaming-metrics-dashboard p-4">
	<!-- Header -->
	<div class="flex items-center justify-between mb-6">
		<div>
			<h1 class="text-2xl font-bold text-gray-900 dark:text-gray-100">Streaming Metrics</h1>
			<p class="text-sm text-gray-500 dark:text-gray-400">
				Phase 11E - Real-time streaming performance monitoring
			</p>
		</div>

		<div class="flex items-center gap-3">
			{#if lastRefresh}
				<span class="text-xs text-gray-500 dark:text-gray-400">
					Updated: {formatTime(lastRefresh.toISOString())}
				</span>
			{/if}
			<button
				class="px-3 py-1.5 text-sm font-medium text-white bg-purple-600 hover:bg-purple-700
                       rounded-lg transition-colors disabled:opacity-50"
				on:click={fetchMetrics}
				disabled={loading}
			>
				{#if loading}
					<span class="animate-spin inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full"></span>
				{:else}
					Refresh
				{/if}
			</button>
		</div>
	</div>

	<!-- Error Display -->
	{#if error}
		<div
			class="mb-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg"
			transition:fade
		>
			<p class="text-sm text-red-600 dark:text-red-400">
				<span class="font-medium">Error:</span>
				{error}
			</p>
		</div>
	{/if}

	{#if summary}
		<!-- Quick Stats Cards -->
		<div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
			<!-- Active Streams -->
			<div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
				<div class="flex items-center gap-3">
					<div class="w-10 h-10 rounded-lg bg-green-100 dark:bg-green-900/30 flex items-center justify-center">
						<svg class="w-5 h-5 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
						</svg>
					</div>
					<div>
						<p class="text-2xl font-bold text-gray-900 dark:text-gray-100">{summary.metrics.active_streams}</p>
						<p class="text-xs text-gray-500 dark:text-gray-400">Active Streams</p>
					</div>
				</div>
			</div>

			<!-- Sessions (Last Hour) -->
			<div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
				<div class="flex items-center gap-3">
					<div class="w-10 h-10 rounded-lg bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center">
						<svg class="w-5 h-5 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
						</svg>
					</div>
					<div>
						<p class="text-2xl font-bold text-gray-900 dark:text-gray-100">{summary.metrics.sessions_last_hour}</p>
						<p class="text-xs text-gray-500 dark:text-gray-400">Sessions (1h)</p>
					</div>
				</div>
			</div>

			<!-- Avg Duration -->
			<div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
				<div class="flex items-center gap-3">
					<div class="w-10 h-10 rounded-lg bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
						<svg class="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
						</svg>
					</div>
					<div>
						<p class="text-2xl font-bold text-gray-900 dark:text-gray-100">{formatDuration(summary.metrics.avg_duration_ms)}</p>
						<p class="text-xs text-gray-500 dark:text-gray-400">Avg Duration</p>
					</div>
				</div>
			</div>

			<!-- Error Rate -->
			<div class="stat-card bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
				<div class="flex items-center gap-3">
					<div class="w-10 h-10 rounded-lg {summary.metrics.error_rate_percent > 5 ? 'bg-red-100 dark:bg-red-900/30' : 'bg-gray-100 dark:bg-gray-700'} flex items-center justify-center">
						<svg class="w-5 h-5 {summary.metrics.error_rate_percent > 5 ? 'text-red-600 dark:text-red-400' : 'text-gray-600 dark:text-gray-400'}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
						</svg>
					</div>
					<div>
						<p class="text-2xl font-bold {summary.metrics.error_rate_percent > 5 ? 'text-red-600 dark:text-red-400' : 'text-gray-900 dark:text-gray-100'}">{summary.metrics.error_rate_percent}%</p>
						<p class="text-xs text-gray-500 dark:text-gray-400">Error Rate</p>
					</div>
				</div>
			</div>
		</div>

		<!-- Service Health -->
		<div class="mb-6 flex items-center gap-4">
			<div class="flex items-center gap-2">
				<span class="w-2 h-2 rounded-full {summary.metrics.langfuse_available ? 'bg-green-500' : 'bg-red-500'}"></span>
				<span class="text-sm text-gray-600 dark:text-gray-400">Langfuse</span>
			</div>
			<div class="flex items-center gap-2">
				<span class="w-2 h-2 rounded-full {summary.metrics.persistence_available ? 'bg-green-500' : 'bg-red-500'}"></span>
				<span class="text-sm text-gray-600 dark:text-gray-400">Persistence</span>
			</div>
			<div class="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
				<span>Events/min: <strong>{summary.metrics.events_per_minute}</strong></span>
				<span>|</span>
				<span>Tokens/min: <strong>{summary.metrics.tokens_per_minute}</strong></span>
			</div>
		</div>

		<!-- Tabs -->
		<div class="tab-bar flex border-b border-gray-200 dark:border-gray-700 mb-4">
			<button
				class="tab px-4 py-2 text-sm font-medium transition-colors
                       {activeTab === 'overview' ? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
				on:click={() => (activeTab = 'overview')}
			>
				Overview
			</button>
			<button
				class="tab px-4 py-2 text-sm font-medium transition-colors
                       {activeTab === 'streams' ? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
				on:click={() => (activeTab = 'streams')}
			>
				Active ({summary.active_streams.length})
			</button>
			<button
				class="tab px-4 py-2 text-sm font-medium transition-colors
                       {activeTab === 'sessions' ? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
				on:click={() => (activeTab = 'sessions')}
			>
				Sessions ({summary.recent_sessions.length})
			</button>
			{#if showHourlyChart}
				<button
					class="tab px-4 py-2 text-sm font-medium transition-colors
                           {activeTab === 'hourly' ? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
					on:click={() => (activeTab = 'hourly')}
				>
					Hourly
				</button>
			{/if}
		</div>

		<!-- Tab Content -->
		<div class="tab-content">
			<!-- Overview Tab -->
			{#if activeTab === 'overview'}
				<div class="grid grid-cols-1 md:grid-cols-2 gap-6" transition:fade>
					<!-- Performance Metrics -->
					<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
						<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">Performance (Last Hour)</h3>
						<div class="space-y-3">
							<div class="flex justify-between">
								<span class="text-gray-600 dark:text-gray-400">Avg Events/Session</span>
								<span class="font-medium text-gray-900 dark:text-gray-100">{summary.metrics.avg_events_per_session.toFixed(1)}</span>
							</div>
							<div class="flex justify-between">
								<span class="text-gray-600 dark:text-gray-400">Avg Tokens/Session</span>
								<span class="font-medium text-gray-900 dark:text-gray-100">{summary.metrics.avg_tokens_per_session.toFixed(1)}</span>
							</div>
							<div class="flex justify-between">
								<span class="text-gray-600 dark:text-gray-400">Avg Tools/Session</span>
								<span class="font-medium text-gray-900 dark:text-gray-100">{summary.metrics.avg_tools_per_session.toFixed(1)}</span>
							</div>
							<div class="flex justify-between">
								<span class="text-gray-600 dark:text-gray-400">Completed</span>
								<span class="font-medium text-green-600 dark:text-green-400">{summary.metrics.sessions_completed}</span>
							</div>
							<div class="flex justify-between">
								<span class="text-gray-600 dark:text-gray-400">Errors</span>
								<span class="font-medium text-red-600 dark:text-red-400">{summary.metrics.sessions_errors}</span>
							</div>
						</div>
					</div>

					<!-- Sessions by Pattern -->
					<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4">
						<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">Sessions by Pattern</h3>
						{#if Object.keys(summary.metrics.sessions_by_pattern).length > 0}
							<div class="space-y-2">
								{#each Object.entries(summary.metrics.sessions_by_pattern) as [pattern, count]}
									<div class="flex items-center gap-2">
										<span class="flex-1 text-sm text-gray-600 dark:text-gray-400">{pattern}</span>
										<span class="font-medium text-gray-900 dark:text-gray-100">{count}</span>
										<div class="w-20 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
											<div
												class="h-full bg-purple-500"
												style="width: {Math.min(100, (count / summary.metrics.sessions_last_hour) * 100)}%"
											></div>
										</div>
									</div>
								{/each}
							</div>
						{:else}
							<p class="text-sm text-gray-500 dark:text-gray-400">No pattern data available</p>
						{/if}
					</div>
				</div>
			{/if}

			<!-- Active Streams Tab -->
			{#if activeTab === 'streams'}
				<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden" transition:fade>
					{#if summary.active_streams.length > 0}
						<table class="w-full text-sm">
							<thead class="bg-gray-50 dark:bg-gray-700/50">
								<tr>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Thread ID</th>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Pattern</th>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Started</th>
									<th class="px-4 py-2 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Events</th>
									<th class="px-4 py-2 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Tokens</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each summary.active_streams as stream}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700/50">
										<td class="px-4 py-2 font-mono text-xs text-gray-600 dark:text-gray-400">{stream.thread_id.slice(0, 8)}...</td>
										<td class="px-4 py-2">
											<span class="px-2 py-0.5 text-xs rounded bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400">
												{stream.pattern}
											</span>
										</td>
										<td class="px-4 py-2 text-gray-600 dark:text-gray-400">{formatTime(stream.started_at)}</td>
										<td class="px-4 py-2 text-right font-medium text-gray-900 dark:text-gray-100">{stream.events_sent}</td>
										<td class="px-4 py-2 text-right font-medium text-gray-900 dark:text-gray-100">{stream.tokens_streamed}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					{:else}
						<div class="p-8 text-center text-gray-500 dark:text-gray-400">
							<svg class="w-12 h-12 mx-auto mb-3 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
							</svg>
							<p>No active streams</p>
						</div>
					{/if}
				</div>
			{/if}

			<!-- Sessions Tab -->
			{#if activeTab === 'sessions'}
				<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden" transition:fade>
					{#if summary.recent_sessions.length > 0}
						<table class="w-full text-sm">
							<thead class="bg-gray-50 dark:bg-gray-700/50">
								<tr>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Thread ID</th>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Pattern</th>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Status</th>
									<th class="px-4 py-2 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Duration</th>
									<th class="px-4 py-2 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Events</th>
									<th class="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Time</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each summary.recent_sessions as session}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700/50">
										<td class="px-4 py-2 font-mono text-xs text-gray-600 dark:text-gray-400">{session.thread_id.slice(0, 8)}...</td>
										<td class="px-4 py-2">
											{#if session.pattern}
												<span class="px-2 py-0.5 text-xs rounded bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400">
													{session.pattern}
												</span>
											{:else}
												<span class="text-gray-400">-</span>
											{/if}
										</td>
										<td class="px-4 py-2">
											<span class="px-2 py-0.5 text-xs rounded {getStatusBadge(session.status)}">
												{session.status}
											</span>
										</td>
										<td class="px-4 py-2 text-right font-medium text-gray-900 dark:text-gray-100">{formatDuration(session.duration_ms)}</td>
										<td class="px-4 py-2 text-right text-gray-600 dark:text-gray-400">{session.total_events}</td>
										<td class="px-4 py-2 text-gray-500 dark:text-gray-400 text-xs">{formatDateTime(session.start_time)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					{:else}
						<div class="p-8 text-center text-gray-500 dark:text-gray-400">
							<p>No recent sessions</p>
						</div>
					{/if}
				</div>
			{/if}

			<!-- Hourly Stats Tab -->
			{#if activeTab === 'hourly' && showHourlyChart}
				<div class="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4" transition:fade>
					<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-4">Last 24 Hours</h3>
					{#if summary.hourly_stats.length > 0}
						<div class="space-y-2">
							{#each summary.hourly_stats.slice(0, 12) as stat}
								<div class="flex items-center gap-3">
									<span class="w-20 text-xs text-gray-500 dark:text-gray-400">
										{new Date(stat.hour).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
									</span>
									<div class="flex-1 h-6 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden flex">
										<div
											class="h-full bg-green-500"
											style="width: {(stat.completed / Math.max(stat.sessions, 1)) * 100}%"
											title="Completed: {stat.completed}"
										></div>
										<div
											class="h-full bg-red-500"
											style="width: {(stat.errors / Math.max(stat.sessions, 1)) * 100}%"
											title="Errors: {stat.errors}"
										></div>
									</div>
									<span class="w-16 text-right text-sm font-medium text-gray-900 dark:text-gray-100">{stat.sessions}</span>
								</div>
							{/each}
						</div>
						<div class="mt-4 flex items-center gap-4 text-xs text-gray-500">
							<span class="flex items-center gap-1">
								<span class="w-3 h-3 bg-green-500 rounded"></span> Completed
							</span>
							<span class="flex items-center gap-1">
								<span class="w-3 h-3 bg-red-500 rounded"></span> Errors
							</span>
						</div>
					{:else}
						<p class="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No hourly data available</p>
					{/if}
				</div>
			{/if}
		</div>
	{:else if loading}
		<!-- Loading State -->
		<div class="flex items-center justify-center py-12">
			<div class="text-center">
				<div class="animate-spin w-10 h-10 border-4 border-purple-500/30 border-t-purple-500 rounded-full mx-auto mb-4"></div>
				<p class="text-gray-500 dark:text-gray-400">Loading metrics...</p>
			</div>
		</div>
	{/if}
</div>

<style>
	.streaming-metrics-dashboard {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	.stat-card {
		transition: transform 0.2s, box-shadow 0.2s;
	}

	.stat-card:hover {
		transform: translateY(-2px);
		box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
	}

	/* Scrollbar styling for tables */
	table {
		display: block;
		overflow-x: auto;
	}

	thead,
	tbody,
	tr {
		display: table;
		width: 100%;
		table-layout: fixed;
	}
</style>
