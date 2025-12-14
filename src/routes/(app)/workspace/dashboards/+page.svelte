<script lang="ts">
	/**
	 * HbcAI Enterprise Dashboards - Main Page
	 *
	 * Dashboard hub with tabs for different business domains:
	 * - PMO: Project Management Office
	 * - FIN: Finance & Budget
	 * - PROC: Procurement
	 * - HRP: Human Resources & Productivity
	 */
	import { onMount, getContext } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { user } from '$lib/stores';

	import PMODashboard from '$lib/components/dashboards/PMODashboard.svelte';
	import FINDashboard from '$lib/components/dashboards/FINDashboard.svelte';
	import PROCDashboard from '$lib/components/dashboards/PROCDashboard.svelte';
	import HRPDashboard from '$lib/components/dashboards/HRPDashboard.svelte';

	const i18n = getContext('i18n');

	type DashboardTab = 'pmo' | 'fin' | 'proc' | 'hrp';

	let activeTab: DashboardTab = 'pmo';
	let loaded = false;

	// Tab definitions
	const tabs: { id: DashboardTab; name: string; nameVi: string; icon: string; description: string }[] = [
		{
			id: 'pmo',
			name: 'PMO Dashboard',
			nameVi: 'Quản lý Dự án',
			icon: '📊',
			description: 'Project Management Office - EVM, Risks, Progress'
		},
		{
			id: 'fin',
			name: 'Finance Dashboard',
			nameVi: 'Tài chính',
			icon: '💰',
			description: 'Budget tracking, Cost analysis, Cash flow'
		},
		{
			id: 'proc',
			name: 'Procurement Dashboard',
			nameVi: 'Mua sắm',
			icon: '📦',
			description: 'Purchase orders, Vendors, Contracts'
		},
		{
			id: 'hrp',
			name: 'HR & Productivity',
			nameVi: 'Nhân sự',
			icon: '👷',
			description: 'Workforce, Attendance, Productivity metrics'
		}
	];

	// Handle query dispatch from dashboard
	function handleQuery(event: CustomEvent<{ query: string }>) {
		// Navigate to chat with the query
		const query = encodeURIComponent(event.detail.query);
		goto(`/?q=${query}`);
	}

	onMount(() => {
		// Check URL hash for tab
		const hash = $page.url.hash.replace('#', '');
		if (hash && tabs.find(t => t.id === hash)) {
			activeTab = hash as DashboardTab;
		}
		loaded = true;
	});
</script>

{#if loaded}
	<div class="w-full h-full flex flex-col">
		<!-- Dashboard Header -->
		<div class="flex items-center justify-between mb-4">
			<div>
				<h1 class="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
					🏗️ HbcAI Enterprise Dashboards
				</h1>
				<p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
					Real-time analytics & AI-powered insights
				</p>
			</div>
		</div>

		<!-- Tab Navigation -->
		<div class="flex gap-1 mb-4 border-b border-gray-200 dark:border-gray-700">
			{#each tabs as tab}
				<button
					type="button"
					class="flex items-center gap-2 px-4 py-2.5 text-sm font-medium transition-colors
						{activeTab === tab.id
							? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-600 dark:border-blue-400 -mb-px'
							: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
					on:click={() => {
						activeTab = tab.id;
						goto(`#${tab.id}`, { replaceState: true });
					}}
				>
					<span class="text-lg">{tab.icon}</span>
					<span class="hidden sm:inline">{tab.nameVi}</span>
				</button>
			{/each}
		</div>

		<!-- Dashboard Content -->
		<div class="flex-1 overflow-y-auto">
			{#if activeTab === 'pmo'}
				<PMODashboard on:query={handleQuery} />
			{:else if activeTab === 'fin'}
				<FINDashboard on:query={handleQuery} />
			{:else if activeTab === 'proc'}
				<PROCDashboard on:query={handleQuery} />
			{:else if activeTab === 'hrp'}
				<HRPDashboard on:query={handleQuery} />
			{/if}
		</div>
	</div>
{/if}
