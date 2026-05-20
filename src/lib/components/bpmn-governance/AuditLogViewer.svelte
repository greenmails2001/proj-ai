<script lang="ts">
	/**
	 * AuditLogViewer Component
	 *
	 * Displays compliance audit log entries with filtering.
	 */

	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	export let policies: any[] = [];

	// API base URL - Use LangGraph server directly
	const API_BASE = 'https://192.168.1.247:8100/api/v1/bpmn';

	// State
	let selectedProcess: string = 'all';
	let auditEntries: any[] = [];
	let loading = true;
	let totalCount = 0;

	// Status colors
	const statusColors: Record<string, string> = {
		compliant: '#22c55e',
		gap: '#fbbf24',
		violation: '#ef4444',
		escalated: '#f97316',
		error: '#94a3b8'
	};

	// Fetch audit log for selected process
	async function fetchAuditLog() {
		loading = true;
		auditEntries = [];

		try {
			const processesToFetch = selectedProcess === 'all'
				? policies.map(p => p.process_id)
				: [selectedProcess];

			for (const processId of processesToFetch) {
				const res = await fetch(`${API_BASE}/audit/${processId}`);
				if (res.ok) {
					const data = await res.json();
					if (data.entries && data.entries.length > 0) {
						auditEntries = [...auditEntries, ...data.entries];
					}
				}
			}

			// Sort by date descending
			auditEntries.sort((a, b) =>
				new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
			);
			totalCount = auditEntries.length;
		} catch (err) {
			console.error('Error fetching audit log:', err);
			toast.error('Failed to load audit log');
		} finally {
			loading = false;
		}
	}

	// Format date
	function formatDate(dateStr: string) {
		if (!dateStr) return '-';
		return new Date(dateStr).toLocaleString('vi-VN', {
			year: 'numeric',
			month: 'short',
			day: 'numeric',
			hour: '2-digit',
			minute: '2-digit',
			second: '2-digit'
		});
	}

	// Handle process filter change
	function handleFilterChange() {
		fetchAuditLog();
	}

	// Lifecycle
	onMount(() => {
		fetchAuditLog();
	});
</script>

<div class="audit-log-viewer">
	<!-- Filter Bar -->
	<div class="filter-bar">
		<div class="filter-group">
			<label for="process-filter">Process:</label>
			<select
				id="process-filter"
				bind:value={selectedProcess}
				on:change={handleFilterChange}
				class="filter-select"
			>
				<option value="all">All Processes</option>
				{#each policies as policy}
					<option value={policy.process_id}>{policy.process_name}</option>
				{/each}
			</select>
		</div>
		<span class="entry-count">{totalCount} entries</span>
	</div>

	<!-- Audit Log Table -->
	<div class="log-container">
		{#if loading}
			<div class="loading-state">
				<div class="spinner"></div>
				<p>Loading audit log...</p>
			</div>
		{:else if auditEntries.length === 0}
			<div class="empty-state">
				<svg xmlns="http://www.w3.org/2000/svg" class="empty-icon" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z" clip-rule="evenodd" />
				</svg>
				<p>No audit entries found</p>
				<span class="empty-hint">Compliance checks will appear here</span>
			</div>
		{:else}
			<div class="log-entries">
				{#each auditEntries as entry}
					<div class="log-entry">
						<div class="entry-header">
							<div class="entry-status" style="background: {statusColors[entry.compliance_status] || '#888'}">
								{entry.compliance_status}
							</div>
							<span class="entry-action">{entry.action}</span>
							<span class="entry-time">{formatDate(entry.created_at)}</span>
						</div>

						<div class="entry-body">
							<div class="entry-meta">
								<span class="meta-item">
									<span class="meta-label">Process:</span>
									<code>{entry.process_id}</code>
								</span>
								{#if entry.user_role}
									<span class="meta-item">
										<span class="meta-label">Role:</span>
										<span>{entry.user_role}</span>
									</span>
								{/if}
								{#if entry.user_id}
									<span class="meta-item">
										<span class="meta-label">User:</span>
										<span>{entry.user_id}</span>
									</span>
								{/if}
							</div>

							{#if entry.violations && entry.violations.length > 0}
								<div class="violations-section">
									<span class="section-label">Violations:</span>
									<ul class="violations-list">
										{#each entry.violations as violation}
											<li>{violation}</li>
										{/each}
									</ul>
								</div>
							{/if}
						</div>

						<div class="entry-footer">
							<span class="entry-id">ID: {entry.id?.slice(0, 8)}</span>
						</div>
					</div>
				{/each}
			</div>
		{/if}
	</div>
</div>

<style>
	.audit-log-viewer {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.filter-bar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1rem;
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.filter-group {
		display: flex;
		align-items: center;
		gap: 0.75rem;
	}

	.filter-group label {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
	}

	.filter-select {
		padding: 0.5rem 1rem;
		background: var(--color-surface-elevated, #252545);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.5rem;
		color: var(--color-text, #e0e0e0);
		font-size: 0.875rem;
	}

	.filter-select:focus {
		outline: none;
		border-color: var(--color-primary, #4f46e5);
	}

	.entry-count {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
	}

	.log-container {
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
		min-height: 300px;
	}

	.loading-state, .empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 3rem;
		gap: 1rem;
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
		color: var(--color-text-secondary, #888);
	}

	.empty-state p {
		margin: 0;
		color: var(--color-text-primary, #fff);
	}

	.empty-hint {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
	}

	.log-entries {
		display: flex;
		flex-direction: column;
	}

	.log-entry {
		padding: 1rem;
		border-bottom: 1px solid var(--color-border, #2a2a4a);
	}

	.log-entry:last-child {
		border-bottom: none;
	}

	.log-entry:hover {
		background: var(--color-surface-elevated, #252545);
	}

	.entry-header {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		margin-bottom: 0.75rem;
	}

	.entry-status {
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		font-weight: 600;
		text-transform: uppercase;
		color: white;
	}

	.entry-action {
		font-weight: 500;
		color: var(--color-text-primary, #fff);
	}

	.entry-time {
		margin-left: auto;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.entry-body {
		margin-bottom: 0.75rem;
	}

	.entry-meta {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem;
		margin-bottom: 0.5rem;
	}

	.meta-item {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.875rem;
	}

	.meta-label {
		color: var(--color-text-secondary, #888);
	}

	.meta-item code {
		font-size: 0.75rem;
		background: var(--color-background, #1a1a2e);
		padding: 0.125rem 0.375rem;
		border-radius: 0.25rem;
	}

	.violations-section {
		margin-top: 0.5rem;
		padding: 0.5rem;
		background: rgba(239, 68, 68, 0.1);
		border-radius: 0.25rem;
		border-left: 3px solid #ef4444;
	}

	.section-label {
		font-size: 0.75rem;
		font-weight: 600;
		color: #ef4444;
		text-transform: uppercase;
	}

	.violations-list {
		margin: 0.5rem 0 0 1rem;
		padding: 0;
		list-style: disc;
	}

	.violations-list li {
		font-size: 0.875rem;
		color: var(--color-text, #e0e0e0);
		margin-bottom: 0.25rem;
	}

	.entry-footer {
		padding-top: 0.5rem;
		border-top: 1px solid var(--color-border, #2a2a4a);
	}

	.entry-id {
		font-family: monospace;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}
</style>
