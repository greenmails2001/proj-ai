<script lang="ts">
	/**
	 * PolicyList Component
	 *
	 * Displays list of BPMN policies with search, filter and actions.
	 */

	import { createEventDispatcher } from 'svelte';
	import { toast } from 'svelte-sonner';

	export let policies: any[] = [];

	const dispatch = createEventDispatcher();
	// API base URL - Use LangGraph server directly
	const API_BASE = 'https://192.168.1.247:8100/api/v1/bpmn';

	// State
	let searchQuery = '';
	let selectedPolicy: any = null;
	let showPolicyDetail = false;
	let policyDetail: any = null;
	let loadingDetail = false;

	// Filtered policies
	$: filteredPolicies = policies.filter(p =>
		p.process_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
		p.process_id?.toLowerCase().includes(searchQuery.toLowerCase())
	);

	// View policy detail
	async function viewPolicy(policy: any) {
		selectedPolicy = policy;
		loadingDetail = true;
		showPolicyDetail = true;

		try {
			const res = await fetch(`${API_BASE}/policy/${policy.process_id}`);
			if (res.ok) {
				const data = await res.json();
				policyDetail = data.policy;
			} else {
				throw new Error('Failed to load policy details');
			}
		} catch (err) {
			console.error('Error loading policy:', err);
			toast.error('Failed to load policy details');
		} finally {
			loadingDetail = false;
		}
	}

	// Close detail modal
	function closeDetail() {
		showPolicyDetail = false;
		selectedPolicy = null;
		policyDetail = null;
	}

	// Format date
	function formatDate(dateStr: string) {
		if (!dateStr) return '-';
		return new Date(dateStr).toLocaleDateString('vi-VN', {
			year: 'numeric',
			month: 'short',
			day: 'numeric',
			hour: '2-digit',
			minute: '2-digit'
		});
	}
</script>

<div class="policy-list">
	<!-- Search Bar -->
	<div class="search-bar">
		<div class="search-input-wrapper">
			<svg xmlns="http://www.w3.org/2000/svg" class="search-icon" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clip-rule="evenodd" />
			</svg>
			<input
				type="text"
				placeholder="Search policies..."
				bind:value={searchQuery}
				class="search-input"
			/>
		</div>
		<span class="result-count">{filteredPolicies.length} policies</span>
	</div>

	<!-- Policy Table -->
	<div class="table-container">
		<table class="policy-table">
			<thead>
				<tr>
					<th>Process Name</th>
					<th>Process ID</th>
					<th>Version</th>
					<th>Source</th>
					<th>Gaps</th>
					<th>Updated</th>
					<th>Actions</th>
				</tr>
			</thead>
			<tbody>
				{#each filteredPolicies as policy}
					<tr>
						<td class="name-cell">
							<span class="policy-name">{policy.process_name}</span>
						</td>
						<td class="id-cell">
							<code>{policy.process_id}</code>
						</td>
						<td>
							<span class="version-badge">v{policy.version}</span>
						</td>
						<td class="source-cell">
							{policy.source_document || '-'}
						</td>
						<td>
							{#if policy.gaps_count > 0}
								<span class="gap-badge">{policy.gaps_count}</span>
							{:else}
								<span class="no-gaps">0</span>
							{/if}
						</td>
						<td class="date-cell">
							{formatDate(policy.extracted_at)}
						</td>
						<td>
							<button class="btn-action" on:click={() => viewPolicy(policy)}>
								<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
									<path d="M10 12a2 2 0 100-4 2 2 0 000 4z" />
									<path fill-rule="evenodd" d="M.458 10C1.732 5.943 5.522 3 10 3s8.268 2.943 9.542 7c-1.274 4.057-5.064 7-9.542 7S1.732 14.057.458 10zM14 10a4 4 0 11-8 0 4 4 0 018 0z" clip-rule="evenodd" />
								</svg>
								View
							</button>
						</td>
					</tr>
				{:else}
					<tr>
						<td colspan="7" class="empty-row">
							{#if searchQuery}
								No policies match "{searchQuery}"
							{:else}
								No policies found
							{/if}
						</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
</div>

<!-- Policy Detail Modal -->
{#if showPolicyDetail}
	<div class="modal-overlay" on:click={closeDetail}>
		<div class="modal-content" on:click|stopPropagation>
			<div class="modal-header">
				<h2>{selectedPolicy?.process_name}</h2>
				<button class="btn-close" on:click={closeDetail}>
					<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
						<path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd" />
					</svg>
				</button>
			</div>

			<div class="modal-body">
				{#if loadingDetail}
					<div class="loading-state">
						<div class="spinner"></div>
						<p>Loading policy details...</p>
					</div>
				{:else if policyDetail}
					<div class="policy-detail">
						<div class="detail-section">
							<h3>Basic Information</h3>
							<div class="detail-grid">
								<div class="detail-item">
									<span class="label">Process ID</span>
									<code class="value">{policyDetail.process_id}</code>
								</div>
								<div class="detail-item">
									<span class="label">Version</span>
									<span class="value">v{policyDetail.version}</span>
								</div>
								<div class="detail-item">
									<span class="label">Source Document</span>
									<span class="value">{policyDetail.source_document || '-'}</span>
								</div>
								<div class="detail-item">
									<span class="label">Default Behavior</span>
									<span class="value behavior-badge">{policyDetail.default_behavior}</span>
								</div>
							</div>
						</div>

						{#if policyDetail.allowed_sequences?.length > 0}
							<div class="detail-section">
								<h3>Allowed Sequences ({policyDetail.allowed_sequences.length})</h3>
								<div class="sequence-list">
									{#each policyDetail.allowed_sequences as seq}
										<div class="sequence-item">
											<span class="from">{seq.from_step}</span>
											<span class="arrow">→</span>
											<span class="to">{seq.to_step}</span>
										</div>
									{/each}
								</div>
							</div>
						{/if}

						{#if policyDetail.gaps?.length > 0}
							<div class="detail-section">
								<h3>Gaps ({policyDetail.gaps.length})</h3>
								<div class="gaps-list">
									{#each policyDetail.gaps as gap}
										<div class="gap-item">
											<span class="gap-type">{gap.gap_type}</span>
											<span class="gap-desc">{gap.description}</span>
										</div>
									{/each}
								</div>
							</div>
						{/if}
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}

<style>
	.policy-list {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}

	.search-bar {
		display: flex;
		align-items: center;
		gap: 1rem;
	}

	.search-input-wrapper {
		position: relative;
		flex: 1;
		max-width: 400px;
	}

	.search-icon {
		position: absolute;
		left: 0.75rem;
		top: 50%;
		transform: translateY(-50%);
		width: 1rem;
		height: 1rem;
		color: var(--color-text-secondary, #888);
	}

	.search-input {
		width: 100%;
		padding: 0.5rem 0.75rem 0.5rem 2.5rem;
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.5rem;
		color: var(--color-text, #e0e0e0);
		font-size: 0.875rem;
	}

	.search-input:focus {
		outline: none;
		border-color: var(--color-primary, #4f46e5);
	}

	.result-count {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
	}

	.table-container {
		overflow-x: auto;
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.policy-table {
		width: 100%;
		border-collapse: collapse;
	}

	.policy-table th,
	.policy-table td {
		padding: 0.75rem 1rem;
		text-align: left;
		border-bottom: 1px solid var(--color-border, #2a2a4a);
	}

	.policy-table th {
		background: var(--color-surface-elevated, #252545);
		font-size: 0.75rem;
		font-weight: 600;
		text-transform: uppercase;
		color: var(--color-text-secondary, #888);
	}

	.policy-table tbody tr:hover {
		background: var(--color-surface-elevated, #252545);
	}

	.policy-name {
		font-weight: 500;
		color: var(--color-text-primary, #fff);
	}

	.id-cell code {
		font-size: 0.75rem;
		background: var(--color-background, #1a1a2e);
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		color: var(--color-text-secondary, #888);
	}

	.version-badge {
		font-size: 0.75rem;
		background: var(--color-primary, #4f46e5);
		color: white;
		padding: 0.125rem 0.5rem;
		border-radius: 0.25rem;
	}

	.gap-badge {
		background: rgba(251, 191, 36, 0.2);
		color: #fbbf24;
		padding: 0.125rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.75rem;
		font-weight: 500;
	}

	.no-gaps {
		color: var(--color-text-secondary, #888);
	}

	.date-cell {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.btn-action {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		padding: 0.25rem 0.5rem;
		background: transparent;
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.25rem;
		color: var(--color-text-secondary, #888);
		font-size: 0.75rem;
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.btn-action:hover {
		background: var(--color-surface-elevated, #252545);
		color: var(--color-text-primary, #fff);
	}

	.btn-action svg {
		width: 0.875rem;
		height: 0.875rem;
	}

	.empty-row {
		text-align: center;
		color: var(--color-text-secondary, #888);
		padding: 2rem !important;
	}

	/* Modal */
	.modal-overlay {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.7);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 1000;
	}

	.modal-content {
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
		width: 90%;
		max-width: 700px;
		max-height: 80vh;
		overflow: hidden;
		display: flex;
		flex-direction: column;
	}

	.modal-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1rem 1.5rem;
		border-bottom: 1px solid var(--color-border, #2a2a4a);
	}

	.modal-header h2 {
		margin: 0;
		font-size: 1.25rem;
		color: var(--color-text-primary, #fff);
	}

	.btn-close {
		background: transparent;
		border: none;
		color: var(--color-text-secondary, #888);
		cursor: pointer;
		padding: 0.25rem;
	}

	.btn-close:hover {
		color: var(--color-text-primary, #fff);
	}

	.btn-close svg {
		width: 1.25rem;
		height: 1.25rem;
	}

	.modal-body {
		padding: 1.5rem;
		overflow-y: auto;
	}

	.loading-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1rem;
		padding: 2rem;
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

	.detail-section {
		margin-bottom: 1.5rem;
	}

	.detail-section h3 {
		font-size: 0.875rem;
		font-weight: 600;
		color: var(--color-text-secondary, #888);
		margin: 0 0 0.75rem;
		text-transform: uppercase;
	}

	.detail-grid {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 1rem;
	}

	.detail-item {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}

	.detail-item .label {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.detail-item .value {
		color: var(--color-text-primary, #fff);
	}

	.behavior-badge {
		display: inline-block;
		background: var(--color-surface-elevated, #252545);
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
		font-size: 0.875rem;
	}

	.sequence-list, .gaps-list {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.sequence-item {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem;
		background: var(--color-surface-elevated, #252545);
		border-radius: 0.25rem;
		font-size: 0.875rem;
	}

	.sequence-item .arrow {
		color: var(--color-text-secondary, #888);
	}

	.gap-item {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		padding: 0.5rem;
		background: rgba(251, 191, 36, 0.1);
		border-radius: 0.25rem;
		border-left: 3px solid #fbbf24;
	}

	.gap-type {
		font-size: 0.75rem;
		font-weight: 500;
		color: #fbbf24;
		text-transform: uppercase;
	}

	.gap-desc {
		font-size: 0.875rem;
		color: var(--color-text, #e0e0e0);
	}
</style>
