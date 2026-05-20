<script lang="ts">
	/**
	 * AIControlPanel - Frame D (below Chat)
	 *
	 * 3 Tabs:
	 * - Data: BDS Payment sync status, pending items
	 * - Apps: Quick actions for BDS/ERPNext
	 * - Log: Operation history
	 *
	 * Communication with LangGraph via AI-generated commands
	 */

	import { onMount, onDestroy, createEventDispatcher, getContext } from 'svelte';
	import { fade, slide } from 'svelte/transition';

	const dispatch = createEventDispatcher();
	const i18n = getContext('i18n');

	// Props
	export let visible = false;
	export let collapsed = false;

	// State
	type TabId = 'data' | 'apps' | 'log';
	let activeTab: TabId = 'data';
	let syncStats: any = null;
	let pendingItems: any[] = [];
	let operationLogs: any[] = [];
	let isLoading = false;
	let error: string | null = null;
	let pollingInterval: ReturnType<typeof setInterval> | null = null;

	// Gateway API base - proxied through WebUI backend
	// Backend forwards requests to univer-gateway:8300
	const GATEWAY_BASE = '/api/v1/univer';

	// Tabs config
	const tabs: { id: TabId; label: string; icon: string }[] = [
		{ id: 'data', label: 'Data', icon: '📊' },
		{ id: 'apps', label: 'Apps', icon: '⚡' },
		{ id: 'log', label: 'Log', icon: '📝' }
	];

	// Quick actions for Apps tab
	const quickActions = [
		{ id: 'sync_now', label: 'Sync Now', icon: '🔄', description: 'Force sync pending to ERPNext' },
		{ id: 'refresh_data', label: 'Refresh', icon: '🔃', description: 'Refresh sync status' },
		{ id: 'export_excel', label: 'Export', icon: '📥', description: 'Export to Excel' },
		{ id: 'import_excel', label: 'Import', icon: '📤', description: 'Import from Excel' },
		{ id: 'clear_pending', label: 'Clear', icon: '🗑️', description: 'Clear pending items' },
		{ id: 'open_erpnext', label: 'ERPNext', icon: '🔗', description: 'Open ERPNext Payment Entry' }
	];

	onMount(() => {
		if (visible) {
			fetchSyncStats();
			startPolling();
		}
	});

	onDestroy(() => {
		stopPolling();
	});

	// Watch visibility
	$: if (visible && !pollingInterval) {
		fetchSyncStats();
		startPolling();
	} else if (!visible && pollingInterval) {
		stopPolling();
	}

	function startPolling() {
		stopPolling();
		pollingInterval = setInterval(() => {
			fetchSyncStats();
		}, 30000); // 30 seconds
	}

	function stopPolling() {
		if (pollingInterval) {
			clearInterval(pollingInterval);
			pollingInterval = null;
		}
	}

	async function fetchSyncStats() {
		isLoading = true;
		error = null;

		try {
			const response = await fetch(`${GATEWAY_BASE}/bds/sync_stats`, {
				credentials: 'include'
			});

			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}

			const data = await response.json();

			// Parse stats array into summary object for UI
			const summary = { total: 0, synced: 0, pending: 0, error: 0 };
			if (data.stats && Array.isArray(data.stats)) {
				for (const stat of data.stats) {
					summary.total += stat.count || 0;
					if (stat.sync_status === 'synced') {
						summary.synced += stat.count || 0;
					} else if (stat.sync_status === 'pending') {
						summary.pending += stat.count || 0;
					} else if (stat.sync_status === 'error') {
						summary.error += stat.count || 0;
					}
				}
			}
			syncStats = { ...data, summary };

			// Also fetch pending items
			const pendingResponse = await fetch(`${GATEWAY_BASE}/bds/pending_from_erpnext`, {
				credentials: 'include'
			});

			if (pendingResponse.ok) {
				const pendingData = await pendingResponse.json();
				pendingItems = pendingData.rows || [];
			}

			// Add to operation log
			addLog('info', 'Sync stats refreshed');

		} catch (e: any) {
			error = e.message || 'Cannot connect to Gateway';
			addLog('error', `Fetch failed: ${error}`);
		} finally {
			isLoading = false;
		}
	}

	function addLog(level: 'info' | 'warning' | 'error', message: string) {
		operationLogs = [
			{
				timestamp: new Date().toLocaleTimeString('vi-VN'),
				level,
				message
			},
			...operationLogs.slice(0, 49) // Keep last 50 logs
		];
	}

	async function handleQuickAction(actionId: string) {
		addLog('info', `Action: ${actionId}`);

		switch (actionId) {
			case 'sync_now':
				// Dispatch event to trigger sync command via chat
				dispatch('command', { type: 'bds_sync', action: 'sync_now' });
				break;

			case 'refresh_data':
				await fetchSyncStats();
				break;

			case 'export_excel':
				dispatch('command', { type: 'bds_export', format: 'xlsx' });
				break;

			case 'import_excel':
				dispatch('command', { type: 'bds_import' });
				break;

			case 'clear_pending':
				if (confirm('Clear all pending items?')) {
					dispatch('command', { type: 'bds_clear_pending' });
				}
				break;

			case 'open_erpnext':
				window.open('/api/v1/redirect/erpnext/payment-entry', '_blank');
				break;
		}
	}

	function toggleCollapse() {
		collapsed = !collapsed;
		dispatch('toggle', { collapsed });
	}

	// Status badge colors
	function getStatusColor(status: string): string {
		switch (status) {
			case 'synced': return 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400';
			case 'pending': return 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400';
			case 'error': return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400';
			default: return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400';
		}
	}

	function getLogColor(level: string): string {
		switch (level) {
			case 'error': return 'text-red-600 dark:text-red-400';
			case 'warning': return 'text-yellow-600 dark:text-yellow-400';
			default: return 'text-gray-600 dark:text-gray-400';
		}
	}
</script>

{#if visible}
	<div
		class="w-full h-full bg-white dark:bg-gray-850 flex flex-col"
		transition:slide={{ duration: 200 }}
	>
		<!-- Header -->
		<div class="flex items-center justify-between px-4 py-2 border-b border-gray-200 dark:border-gray-700">
			<!-- Tabs -->
			<div class="flex items-center gap-1">
				{#each tabs as tab}
					<button
						class="px-3 py-1.5 text-sm font-medium rounded-lg transition-colors
						       {activeTab === tab.id
							? 'bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300'
							: 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'}"
						on:click={() => activeTab = tab.id}
					>
						<span class="mr-1">{tab.icon}</span>
						{tab.label}
					</button>
				{/each}
			</div>

			<!-- Actions -->
			<div class="flex items-center gap-2">
				{#if isLoading}
					<div class="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-500"></div>
				{/if}

				<!-- Collapse button -->
				<button
					on:click={toggleCollapse}
					class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
					       text-gray-600 dark:text-gray-400 transition-colors"
					title={collapsed ? 'Expand' : 'Collapse'}
				>
					<svg class="w-4 h-4 transition-transform {collapsed ? 'rotate-180' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
					</svg>
				</button>
			</div>
		</div>

		<!-- Content (collapsible) -->
		{#if !collapsed}
			<div class="flex-1 overflow-auto p-4">
				{#if activeTab === 'data'}
					<!-- Data Tab: Sync Status -->
					{#if error}
						<div class="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-600 dark:text-red-400 text-sm">
							{error}
						</div>
					{:else if syncStats}
						<div class="grid grid-cols-4 gap-4">
							<!-- Stats Cards -->
							<div class="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
								<div class="text-2xl font-bold text-gray-900 dark:text-gray-100">
									{syncStats.summary?.total || 0}
								</div>
								<div class="text-xs text-gray-500">Total</div>
							</div>
							<div class="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
								<div class="text-2xl font-bold text-green-600 dark:text-green-400">
									{syncStats.summary?.synced || 0}
								</div>
								<div class="text-xs text-gray-500">Synced</div>
							</div>
							<div class="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
								<div class="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
									{syncStats.summary?.pending || 0}
								</div>
								<div class="text-xs text-gray-500">Pending</div>
							</div>
							<div class="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
								<div class="text-2xl font-bold text-red-600 dark:text-red-400">
									{syncStats.summary?.error || 0}
								</div>
								<div class="text-xs text-gray-500">Errors</div>
							</div>
						</div>

						<!-- Pending Items List -->
						{#if pendingItems.length > 0}
							<div class="mt-4">
								<h4 class="text-sm font-medium text-gray-900 dark:text-gray-100 mb-2">
									Pending from ERPNext ({pendingItems.length})
								</h4>
								<div class="space-y-1 max-h-24 overflow-y-auto">
									{#each pendingItems as item}
										<div class="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded text-sm">
											<span class="font-mono">{item.contract_code}</span>
											<span class="text-gray-500">{item.customer_name}</span>
											<span class="font-medium">{item.amount?.toLocaleString('vi-VN')} VND</span>
											<span class="text-xs {getStatusColor(item.sync_status)} px-2 py-0.5 rounded">
												{item.sync_status}
											</span>
										</div>
									{/each}
								</div>
							</div>
						{/if}
					{:else}
						<div class="text-center text-gray-500 py-8">
							Click refresh to load sync status
						</div>
					{/if}

				{:else if activeTab === 'apps'}
					<!-- Apps Tab: Quick Actions -->
					<div class="grid grid-cols-3 gap-3">
						{#each quickActions as action}
							<button
								class="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700
								       transition-colors text-left group"
								on:click={() => handleQuickAction(action.id)}
							>
								<div class="flex items-center gap-2 mb-1">
									<span class="text-lg">{action.icon}</span>
									<span class="font-medium text-gray-900 dark:text-gray-100 text-sm">
										{action.label}
									</span>
								</div>
								<div class="text-xs text-gray-500 dark:text-gray-400">
									{action.description}
								</div>
							</button>
						{/each}
					</div>

				{:else if activeTab === 'log'}
					<!-- Log Tab: Operation History -->
					<div class="space-y-1 max-h-40 overflow-y-auto font-mono text-xs">
						{#if operationLogs.length === 0}
							<div class="text-center text-gray-500 py-4">
								No operations logged yet
							</div>
						{:else}
							{#each operationLogs as log}
								<div class="flex items-start gap-2 p-1.5 hover:bg-gray-50 dark:hover:bg-gray-800 rounded">
									<span class="text-gray-400 flex-shrink-0">{log.timestamp}</span>
									<span class="{getLogColor(log.level)} flex-shrink-0 uppercase w-12">[{log.level}]</span>
									<span class="text-gray-700 dark:text-gray-300">{log.message}</span>
								</div>
							{/each}
						{/if}
					</div>
				{/if}
			</div>
		{/if}
	</div>
{/if}
