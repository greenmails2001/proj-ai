<script lang="ts">
	/**
	 * GapTracker Component
	 *
	 * Displays and manages BPMN policy gaps with filtering by status.
	 */

	import { createEventDispatcher, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	export let policies: any[] = [];

	const dispatch = createEventDispatcher();
	// API base URL - Use LangGraph server directly
	const API_BASE = 'https://192.168.1.247:8100/api/v1/bpmn';

	// State
	let selectedStatus: string = 'all';
	let allGaps: any[] = [];
	let loading = true;

	// Status options
	const statusOptions = [
		{ value: 'all', label: 'All Gaps' },
		{ value: 'pending', label: 'Pending' },
		{ value: 'in_review', label: 'In Review' },
		{ value: 'resolved', label: 'Resolved' }
	];

	// Severity colors
	const severityColors: Record<string, string> = {
		critical: '#ef4444',
		high: '#f97316',
		medium: '#fbbf24',
		low: '#22c55e'
	};

	// Fetch gaps for all policies
	async function fetchAllGaps() {
		loading = true;
		allGaps = [];

		try {
			for (const policy of policies) {
				const res = await fetch(`${API_BASE}/policy/${policy.process_id}/gaps`);
				if (res.ok) {
					const data = await res.json();
					if (data.gaps && data.gaps.length > 0) {
						allGaps = [...allGaps, ...data.gaps.map((g: any) => ({
							...g,
							process_id: policy.process_id,
							process_name: policy.process_name
						}))];
					}
				}
			}
		} catch (err) {
			console.error('Error fetching gaps:', err);
			toast.error('Failed to load gaps');
		} finally {
			loading = false;
		}
	}

	// Filtered gaps
	$: filteredGaps = selectedStatus === 'all'
		? allGaps
		: allGaps.filter(g => g.status === selectedStatus);

	// Stats
	$: stats = {
		total: allGaps.length,
		pending: allGaps.filter(g => g.status === 'pending').length,
		inReview: allGaps.filter(g => g.status === 'in_review').length,
		resolved: allGaps.filter(g => g.status === 'resolved').length,
		critical: allGaps.filter(g => g.severity === 'critical').length
	};

	// Format date
	function formatDate(dateStr: string) {
		if (!dateStr) return '-';
		return new Date(dateStr).toLocaleDateString('vi-VN', {
			month: 'short',
			day: 'numeric',
			hour: '2-digit',
			minute: '2-digit'
		});
	}

	// Lifecycle
	onMount(() => {
		fetchAllGaps();
	});
</script>

<div class="gap-tracker">
	<!-- Stats Bar -->
	<div class="stats-bar">
		<div class="stat-item">
			<span class="stat-value">{stats.total}</span>
			<span class="stat-label">Total</span>
		</div>
		<div class="stat-item pending">
			<span class="stat-value">{stats.pending}</span>
			<span class="stat-label">Pending</span>
		</div>
		<div class="stat-item review">
			<span class="stat-value">{stats.inReview}</span>
			<span class="stat-label">In Review</span>
		</div>
		<div class="stat-item resolved">
			<span class="stat-value">{stats.resolved}</span>
			<span class="stat-label">Resolved</span>
		</div>
		{#if stats.critical > 0}
			<div class="stat-item critical">
				<span class="stat-value">{stats.critical}</span>
				<span class="stat-label">Critical</span>
			</div>
		{/if}
	</div>

	<!-- Filter Tabs -->
	<div class="filter-tabs">
		{#each statusOptions as option}
			<button
				class="filter-tab"
				class:active={selectedStatus === option.value}
				on:click={() => selectedStatus = option.value}
			>
				{option.label}
				{#if option.value !== 'all'}
					<span class="count">
						{option.value === 'pending' ? stats.pending :
						 option.value === 'in_review' ? stats.inReview :
						 stats.resolved}
					</span>
				{/if}
			</button>
		{/each}
	</div>

	<!-- Gap List -->
	<div class="gap-list">
		{#if loading}
			<div class="loading-state">
				<div class="spinner"></div>
				<p>Loading gaps...</p>
			</div>
		{:else if filteredGaps.length === 0}
			<div class="empty-state">
				<svg xmlns="http://www.w3.org/2000/svg" class="empty-icon" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
				</svg>
				<p>No gaps found</p>
				<span class="empty-hint">
					{#if selectedStatus !== 'all'}
						Try selecting a different status filter
					{:else}
						All policies are fully covered
					{/if}
				</span>
			</div>
		{:else}
			{#each filteredGaps as gap}
				<div class="gap-card">
					<div class="gap-header">
						<div class="gap-meta">
							<span class="gap-type" style="background: {severityColors[gap.severity] || '#888'}20; color: {severityColors[gap.severity] || '#888'}">
								{gap.gap_type}
							</span>
							<span class="severity-badge" style="background: {severityColors[gap.severity] || '#888'}">
								{gap.severity}
							</span>
							<span class="status-badge" class:pending={gap.status === 'pending'} class:review={gap.status === 'in_review'} class:resolved={gap.status === 'resolved'}>
								{gap.status?.replace('_', ' ')}
							</span>
						</div>
						<span class="gap-date">{formatDate(gap.detected_at)}</span>
					</div>

					<div class="gap-body">
						<p class="gap-description">{gap.description}</p>
						<div class="gap-process">
							<span class="process-label">Process:</span>
							<span class="process-name">{gap.process_name}</span>
							<code class="process-id">{gap.process_id}</code>
						</div>
					</div>

					<div class="gap-footer">
						<span class="gap-id">ID: {gap.gap_id?.slice(0, 8)}</span>
						{#if gap.assigned_to}
							<span class="assignee">Assigned: {gap.assigned_to}</span>
						{/if}
					</div>
				</div>
			{/each}
		{/if}
	</div>
</div>

<style>
	.gap-tracker {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.stats-bar {
		display: flex;
		gap: 1.5rem;
		padding: 1rem;
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.stat-item {
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	.stat-value {
		font-size: 1.5rem;
		font-weight: 600;
		color: var(--color-text-primary, #fff);
	}

	.stat-label {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
		text-transform: uppercase;
	}

	.stat-item.pending .stat-value { color: #fbbf24; }
	.stat-item.review .stat-value { color: #60a5fa; }
	.stat-item.resolved .stat-value { color: #22c55e; }
	.stat-item.critical .stat-value { color: #ef4444; }

	.filter-tabs {
		display: flex;
		gap: 0.5rem;
		flex-wrap: wrap;
	}

	.filter-tab {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.5rem;
		color: var(--color-text-secondary, #888);
		font-size: 0.875rem;
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.filter-tab:hover {
		border-color: var(--color-primary, #4f46e5);
	}

	.filter-tab.active {
		background: var(--color-primary, #4f46e5);
		border-color: var(--color-primary, #4f46e5);
		color: white;
	}

	.filter-tab .count {
		background: rgba(255, 255, 255, 0.2);
		padding: 0.125rem 0.375rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
	}

	.gap-list {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.gap-card {
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.75rem;
		padding: 1rem;
		transition: border-color 0.2s ease;
	}

	.gap-card:hover {
		border-color: var(--color-primary, #4f46e5);
	}

	.gap-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 0.75rem;
	}

	.gap-meta {
		display: flex;
		gap: 0.5rem;
		align-items: center;
	}

	.gap-type {
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		font-weight: 500;
		text-transform: uppercase;
	}

	.severity-badge {
		padding: 0.125rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.625rem;
		font-weight: 600;
		text-transform: uppercase;
		color: white;
	}

	.status-badge {
		padding: 0.125rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		text-transform: capitalize;
		background: var(--color-surface-elevated, #252545);
		color: var(--color-text-secondary, #888);
	}

	.status-badge.pending { background: rgba(251, 191, 36, 0.2); color: #fbbf24; }
	.status-badge.review { background: rgba(96, 165, 250, 0.2); color: #60a5fa; }
	.status-badge.resolved { background: rgba(34, 197, 94, 0.2); color: #22c55e; }

	.gap-date {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.gap-body {
		margin-bottom: 0.75rem;
	}

	.gap-description {
		margin: 0 0 0.5rem;
		color: var(--color-text, #e0e0e0);
		line-height: 1.5;
	}

	.gap-process {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.875rem;
	}

	.process-label {
		color: var(--color-text-secondary, #888);
	}

	.process-name {
		color: var(--color-text-primary, #fff);
		font-weight: 500;
	}

	.process-id {
		font-size: 0.75rem;
		background: var(--color-background, #1a1a2e);
		padding: 0.125rem 0.375rem;
		border-radius: 0.25rem;
		color: var(--color-text-secondary, #888);
	}

	.gap-footer {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding-top: 0.75rem;
		border-top: 1px solid var(--color-border, #2a2a4a);
	}

	.gap-id {
		font-family: monospace;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.assignee {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	/* Loading & Empty States */
	.loading-state, .empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 3rem;
		gap: 1rem;
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.spinner {
		width: 2rem;
		height: 2rem;
		border: 2px solid var(--color-border, #2a2a4a);
		border-top-color: var(--color-primary, #4f46e5);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to { transform: rotate(360deg); }
	}

	.empty-icon {
		width: 3rem;
		height: 3rem;
		color: #22c55e;
	}

	.empty-state p {
		font-size: 1rem;
		color: var(--color-text-primary, #fff);
		margin: 0;
	}

	.empty-hint {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
	}
</style>
