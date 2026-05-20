<script lang="ts">
	/**
	 * BPMN Governance Dashboard Component
	 *
	 * Main dashboard for BPMN governance and compliance management.
	 * Provides views for:
	 * - Policy management (list, view, edit)
	 * - Gap tracking (pending, in-review, resolved)
	 * - Audit log viewer
	 * - Compliance statistics
	 */

	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import PolicyList from './PolicyList.svelte';
	import GapTracker from './GapTracker.svelte';
	import AuditLogViewer from './AuditLogViewer.svelte';
	import ComplianceStats from './ComplianceStats.svelte';

	// API base URL - Use LangGraph server directly (not proxied through Open WebUI)
	const API_BASE = 'https://192.168.1.247:8100/api/v1/bpmn';

	// Tab type
	type TabType = 'overview' | 'policies' | 'gaps' | 'audit';

	// State
	let activeTab: TabType = 'overview';
	let loading = true;
	let error: string | null = null;

	// Dashboard stats
	let stats = {
		totalPolicies: 0,
		activePolicies: 0,
		totalGaps: 0,
		pendingGaps: 0,
		criticalGaps: 0,
		recentAudits: 0,
		complianceRate: 0
	};

	// Data
	let policies: any[] = [];
	let gaps: any[] = [];
	let auditEntries: any[] = [];

	// Fetch dashboard data
	async function fetchDashboardData() {
		loading = true;
		error = null;

		try {
			// Fetch policies
			const policiesRes = await fetch(`${API_BASE}/policies`);
			if (policiesRes.ok) {
				const data = await policiesRes.json();
				policies = data.policies || [];
				stats.totalPolicies = data.total_count || policies.length;
				stats.activePolicies = policies.length;
			}

			// Fetch gaps for all policies
			gaps = [];
			for (const policy of policies) {
				try {
					const gapsRes = await fetch(`${API_BASE}/policy/${policy.process_id}/gaps`);
					if (gapsRes.ok) {
						const gapsData = await gapsRes.json();
						if (gapsData.gaps && gapsData.gaps.length > 0) {
							gaps = [...gaps, ...gapsData.gaps.map((g: any) => ({
								...g,
								process_id: policy.process_id,
								process_name: policy.process_name
							}))];
						}
					}
				} catch (e) {
					console.warn(`Failed to fetch gaps for ${policy.process_id}:`, e);
				}
			}

			// Fetch audit entries for all policies
			auditEntries = [];
			for (const policy of policies) {
				try {
					const auditRes = await fetch(`${API_BASE}/audit/${policy.process_id}`);
					if (auditRes.ok) {
						const auditData = await auditRes.json();
						if (auditData.entries && auditData.entries.length > 0) {
							auditEntries = [...auditEntries, ...auditData.entries];
						}
					}
				} catch (e) {
					console.warn(`Failed to fetch audit for ${policy.process_id}:`, e);
				}
			}

			// Calculate gap stats
			stats.totalGaps = gaps.length;
			stats.pendingGaps = gaps.filter(g => g.status === 'pending').length;
			stats.criticalGaps = gaps.filter(g => g.severity === 'critical').length;

			// Calculate compliance rate from audit entries
			const compliantAudits = auditEntries.filter(a => a.compliance_status === 'compliant').length;
			stats.complianceRate = auditEntries.length > 0
				? Math.round((compliantAudits / auditEntries.length) * 100)
				: 100;

		} catch (err) {
			console.error('Failed to fetch dashboard data:', err);
			error = err instanceof Error ? err.message : 'Failed to load dashboard data';
			toast.error('Failed to load dashboard data');
		} finally {
			loading = false;
		}
	}

	// Lifecycle
	onMount(() => {
		fetchDashboardData();
	});

	// Tab change handler
	function handleTabChange(tab: TabType) {
		activeTab = tab;
	}
</script>

<div class="bpmn-governance-dashboard">
	<!-- Header -->
	<div class="dashboard-header">
		<div class="header-left">
			<h1 class="title">BPMN Governance</h1>
			<p class="subtitle">Policy Management & Compliance Tracking</p>
		</div>
		<div class="header-right">
			<button class="btn btn-primary" on:click={fetchDashboardData}>
				<svg xmlns="http://www.w3.org/2000/svg" class="icon" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M4 2a1 1 0 011 1v2.101a7.002 7.002 0 0111.601 2.566 1 1 0 11-1.885.666A5.002 5.002 0 005.999 7H9a1 1 0 010 2H4a1 1 0 01-1-1V3a1 1 0 011-1zm.008 9.057a1 1 0 011.276.61A5.002 5.002 0 0014.001 13H11a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0v-2.101a7.002 7.002 0 01-11.601-2.566 1 1 0 01.61-1.276z" clip-rule="evenodd" />
				</svg>
				Refresh
			</button>
		</div>
	</div>

	<!-- Tabs -->
	<div class="tabs">
		<button
			class="tab"
			class:active={activeTab === 'overview'}
			on:click={() => handleTabChange('overview')}
		>
			Overview
		</button>
		<button
			class="tab"
			class:active={activeTab === 'policies'}
			on:click={() => handleTabChange('policies')}
		>
			Policies ({stats.totalPolicies})
		</button>
		<button
			class="tab"
			class:active={activeTab === 'gaps'}
			on:click={() => handleTabChange('gaps')}
		>
			Gaps ({stats.totalGaps})
		</button>
		<button
			class="tab"
			class:active={activeTab === 'audit'}
			on:click={() => handleTabChange('audit')}
		>
			Audit Log
		</button>
	</div>

	<!-- Content -->
	<div class="dashboard-content">
		{#if loading}
			<div class="loading-state">
				<div class="spinner"></div>
				<p>Loading dashboard data...</p>
			</div>
		{:else if error}
			<div class="error-state">
				<p class="error-message">{error}</p>
				<button class="btn btn-secondary" on:click={fetchDashboardData}>
					Retry
				</button>
			</div>
		{:else}
			{#if activeTab === 'overview'}
				<ComplianceStats {policies} {gaps} {auditEntries} />
			{:else if activeTab === 'policies'}
				<PolicyList {policies} on:refresh={fetchDashboardData} />
			{:else if activeTab === 'gaps'}
				<GapTracker {policies} on:refresh={fetchDashboardData} />
			{:else if activeTab === 'audit'}
				<AuditLogViewer {policies} />
			{/if}
		{/if}
	</div>
</div>

<style>
	.bpmn-governance-dashboard {
		display: flex;
		flex-direction: column;
		height: 100%;
		background: var(--color-background, #1a1a2e);
		color: var(--color-text, #e0e0e0);
	}

	.dashboard-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1.5rem 2rem;
		background: var(--color-surface, #16213e);
		border-bottom: 1px solid var(--color-border, #2a2a4a);
	}

	.header-left .title {
		font-size: 1.5rem;
		font-weight: 600;
		margin: 0;
		color: var(--color-text-primary, #ffffff);
	}

	.header-left .subtitle {
		font-size: 0.875rem;
		color: var(--color-text-secondary, #888);
		margin: 0.25rem 0 0;
	}

	.tabs {
		display: flex;
		gap: 0.5rem;
		padding: 0 2rem;
		background: var(--color-surface, #16213e);
		border-bottom: 1px solid var(--color-border, #2a2a4a);
	}

	.tab {
		padding: 0.75rem 1.5rem;
		background: transparent;
		border: none;
		color: var(--color-text-secondary, #888);
		cursor: pointer;
		font-size: 0.875rem;
		font-weight: 500;
		border-bottom: 2px solid transparent;
		transition: all 0.2s ease;
	}

	.tab:hover {
		color: var(--color-text-primary, #fff);
	}

	.tab.active {
		color: var(--color-primary, #4f46e5);
		border-bottom-color: var(--color-primary, #4f46e5);
	}

	.dashboard-content {
		flex: 1;
		overflow-y: auto;
		padding: 1.5rem 2rem;
	}

	.btn {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		border-radius: 0.5rem;
		font-size: 0.875rem;
		font-weight: 500;
		cursor: pointer;
		transition: all 0.2s ease;
		border: none;
	}

	.btn-primary {
		background: var(--color-primary, #4f46e5);
		color: white;
	}

	.btn-primary:hover {
		background: var(--color-primary-hover, #4338ca);
	}

	.btn-secondary {
		background: var(--color-surface-elevated, #252545);
		color: var(--color-text, #e0e0e0);
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.btn .icon {
		width: 1rem;
		height: 1rem;
	}

	/* Stats Grid */
	.overview-grid {
		display: flex;
		flex-direction: column;
		gap: 1.5rem;
	}

	.stats-row {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
		gap: 1rem;
	}

	.stat-card {
		display: flex;
		align-items: center;
		gap: 1rem;
		padding: 1.25rem;
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
	}

	.stat-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 3rem;
		height: 3rem;
		border-radius: 0.5rem;
		background: var(--color-surface-elevated, #252545);
	}

	.stat-icon svg {
		width: 1.5rem;
		height: 1.5rem;
		color: var(--color-text-secondary, #888);
	}

	.stat-icon.policies svg { color: #60a5fa; }
	.stat-icon.gaps svg { color: #fbbf24; }
	.stat-icon.gaps.warning svg { color: #f59e0b; }
	.stat-icon.critical svg { color: #94a3b8; }
	.stat-icon.critical.danger svg { color: #ef4444; }
	.stat-icon.compliance svg { color: #94a3b8; }
	.stat-icon.compliance.success svg { color: #22c55e; }

	.stat-content {
		display: flex;
		flex-direction: column;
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
		letter-spacing: 0.05em;
	}

	/* Recent Section */
	.recent-section {
		background: var(--color-surface, #16213e);
		border-radius: 0.75rem;
		border: 1px solid var(--color-border, #2a2a4a);
		padding: 1.25rem;
	}

	.recent-section h3 {
		font-size: 1rem;
		font-weight: 600;
		margin: 0 0 1rem;
		color: var(--color-text-primary, #fff);
	}

	.recent-list {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.recent-item {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 0.75rem;
		background: var(--color-surface-elevated, #252545);
		border-radius: 0.5rem;
	}

	.item-info {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}

	.item-name {
		font-weight: 500;
		color: var(--color-text-primary, #fff);
	}

	.item-id {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
		font-family: monospace;
	}

	.item-meta {
		display: flex;
		gap: 0.75rem;
		align-items: center;
	}

	.item-version {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
		background: var(--color-background, #1a1a2e);
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
	}

	.item-gaps {
		font-size: 0.75rem;
		color: #fbbf24;
		background: rgba(251, 191, 36, 0.1);
		padding: 0.25rem 0.5rem;
		border-radius: 0.25rem;
	}

	/* Loading & Error States */
	.loading-state, .error-state {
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

	.error-message {
		color: #ef4444;
	}

	.empty-state {
		color: var(--color-text-secondary, #888);
		text-align: center;
		padding: 2rem;
	}
</style>
