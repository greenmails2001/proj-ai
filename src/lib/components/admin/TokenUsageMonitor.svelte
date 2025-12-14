<script lang="ts">
	/**
	 * Token Usage Monitor Component
	 * Displays real-time token usage like Claude Code
	 *
	 * Features:
	 * - Real-time token counter
	 * - Usage percentage bar
	 * - Budget alerts (80% threshold)
	 * - Cost estimation
	 */

	import { onMount, onDestroy } from 'svelte';

	export let sessionId: string = '';
	export let userId: string = '';
	export let maxTokens: number = 200_000;
	export let refreshInterval: number = 5000; // 5 seconds

	// Token usage state
	let totalTokens = 0;
	let inputTokens = 0;
	let outputTokens = 0;
	let remainingTokens = maxTokens;
	let usagePercentage = 0;
	let totalCost = 0;
	let queryCount = 0;
	let shouldSummarize = false;

	// Display state
	let displayString = 'Token usage: 0/200000; 200000 remaining';
	let alertLevel: 'safe' | 'warning' | 'danger' = 'safe';

	// Polling
	let pollInterval: number;

	onMount(() => {
		fetchTokenUsage();
		pollInterval = setInterval(fetchTokenUsage, refreshInterval);
	});

	onDestroy(() => {
		if (pollInterval) {
			clearInterval(pollInterval);
		}
	});

	async function fetchTokenUsage() {
		if (!sessionId) return;

		try {
			const response = await fetch(`/api/admin/token-usage/${sessionId}`);
			if (response.ok) {
				const data = await response.json();
				updateTokenUsage(data);
			}
		} catch (error) {
			console.error('Failed to fetch token usage:', error);
		}
	}

	function updateTokenUsage(data: any) {
		totalTokens = data.total_tokens || 0;
		inputTokens = data.total_input_tokens || 0;
		outputTokens = data.total_output_tokens || 0;
		remainingTokens = data.remaining_tokens || maxTokens;
		usagePercentage = data.usage_percentage || 0;
		totalCost = data.total_cost_usd || 0;
		queryCount = data.query_count || 0;
		shouldSummarize = data.should_summarize || false;

		// Update display string (Claude Code style)
		displayString = `Token usage: ${totalTokens}/${maxTokens}; ${remainingTokens} remaining`;

		// Update alert level
		if (usagePercentage >= 90) {
			alertLevel = 'danger';
		} else if (usagePercentage >= 80) {
			alertLevel = 'warning';
		} else {
			alertLevel = 'safe';
		}
	}

	function getProgressBarColor(): string {
		switch (alertLevel) {
			case 'danger':
				return 'bg-red-500';
			case 'warning':
				return 'bg-yellow-500';
			default:
				return 'bg-green-500';
		}
	}

	function formatCost(cost: number): string {
		return `$${cost.toFixed(4)}`;
	}
</script>

<div class="token-usage-monitor">
	<!-- Claude Code style display -->
	<div class="display-string">
		<code class="text-sm font-mono">{displayString}</code>
	</div>

	<!-- Progress bar -->
	<div class="progress-bar-container mt-2">
		<div class="progress-bar-bg">
			<div
				class="progress-bar-fill {getProgressBarColor()}"
				style="width: {usagePercentage}%"
			/>
		</div>
		<span class="progress-label text-xs">{usagePercentage.toFixed(1)}%</span>
	</div>

	<!-- Stats grid -->
	<div class="stats-grid mt-3">
		<div class="stat-item">
			<span class="stat-label">Input</span>
			<span class="stat-value">{inputTokens.toLocaleString()}</span>
		</div>
		<div class="stat-item">
			<span class="stat-label">Output</span>
			<span class="stat-value">{outputTokens.toLocaleString()}</span>
		</div>
		<div class="stat-item">
			<span class="stat-label">Queries</span>
			<span class="stat-value">{queryCount}</span>
		</div>
		<div class="stat-item">
			<span class="stat-label">Cost</span>
			<span class="stat-value">{formatCost(totalCost)}</span>
		</div>
	</div>

	<!-- Alerts -->
	{#if shouldSummarize}
		<div class="alert alert-warning mt-3">
			<svg xmlns="http://www.w3.org/2000/svg" class="stroke-current shrink-0 h-6 w-6" fill="none" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
			</svg>
			<span>
				<strong>⚠️ Auto-summarize recommended</strong>
				<br>
				<small>Context usage at {usagePercentage.toFixed(1)}%. Consider summarizing conversation history.</small>
			</span>
		</div>
	{/if}

	{#if alertLevel === 'danger'}
		<div class="alert alert-error mt-3">
			<svg xmlns="http://www.w3.org/2000/svg" class="stroke-current shrink-0 h-6 w-6" fill="none" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
			</svg>
			<span>
				<strong>🚨 Critical token usage</strong>
				<br>
				<small>Context usage at {usagePercentage.toFixed(1)}%. Auto-summarization will trigger soon.</small>
			</span>
		</div>
	{/if}
</div>

<style>
	.token-usage-monitor {
		padding: 1rem;
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		background: var(--card-bg);
	}

	.display-string code {
		color: var(--text-primary);
	}

	.progress-bar-container {
		position: relative;
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	.progress-bar-bg {
		flex: 1;
		height: 1.5rem;
		background: var(--progress-bg);
		border-radius: 0.25rem;
		overflow: hidden;
	}

	.progress-bar-fill {
		height: 100%;
		transition: width 0.3s ease-in-out;
	}

	.progress-label {
		min-width: 3rem;
		text-align: right;
		font-weight: 600;
	}

	.stats-grid {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 0.75rem;
	}

	.stat-item {
		display: flex;
		flex-direction: column;
		align-items: center;
		text-align: center;
	}

	.stat-label {
		font-size: 0.75rem;
		color: var(--text-secondary);
		text-transform: uppercase;
	}

	.stat-value {
		font-size: 1rem;
		font-weight: 600;
		color: var(--text-primary);
	}

	.alert {
		display: flex;
		align-items: start;
		gap: 0.75rem;
		padding: 1rem;
		border-radius: 0.5rem;
	}

	.alert-warning {
		background: rgba(250, 204, 21, 0.1);
		border: 1px solid rgba(250, 204, 21, 0.5);
		color: #ca8a04;
	}

	.alert-error {
		background: rgba(239, 68, 68, 0.1);
		border: 1px solid rgba(239, 68, 68, 0.5);
		color: #dc2626;
	}

	.alert svg {
		flex-shrink: 0;
	}

	.alert small {
		opacity: 0.8;
	}
</style>
