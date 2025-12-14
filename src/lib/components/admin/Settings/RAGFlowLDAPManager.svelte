<script lang="ts">
	/**
	 * RAGFlowLDAPManager - LDAP to RAGFlow Integration Manager
	 *
	 * Uses WebUITreeGrid and WebUIGrid for enhanced UX:
	 * - State preservation (scroll position, expanded nodes)
	 * - Smooth expand/collapse without losing position
	 * - Dark mode support
	 *
	 * @author HBC AI Team
	 * @version 2.0.0
	 */
	import { onMount } from 'svelte';
	import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
	import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';

	// Props
	export let token: string = '';

	// State
	let loading = false;
	let syncing = false;
	let error: string | null = null;
	let successMessage: string | null = null;

	// Data
	let ldapStatus: any = null;
	let treeData: any[] = [];
	let users: any[] = [];
	let syncHistory: any[] = [];
	let selectedOU: string | null = null;

	// Grid references
	let treeGrid: WebUITreeGrid;
	let userGrid: WebUIGrid;

	// ==================== Tree Grid Column Definitions ====================

	const treeColumnDefs = [
		{
			field: 'name',
			headerName: 'Name',
			flex: 1,
			filter: true
		},
		{
			field: 'ou_type',
			headerName: 'Category',
			width: 100,
			sortable: true,
			cellRenderer: (params: any) => {
				const type = params.value;
				const typeStyles: Record<string, { color: string; bg: string; text: string }> = {
					department: { color: '#1d4ed8', bg: '#dbeafe', text: 'Dept' },
					project: { color: '#7c3aed', bg: '#ede9fe', text: 'Project' },
					company: { color: '#059669', bg: '#d1fae5', text: 'Company' }
				};
				const style = typeStyles[type] || { color: '#6b7280', bg: '#f3f4f6', text: type || '-' };
				return `<span style="color:${style.color};background:${style.bg};padding:2px 6px;border-radius:4px;font-size:11px;">${style.text}</span>`;
			}
		},
		{
			field: 'sync_status',
			headerName: 'Sync',
			width: 70,
			cellRenderer: (params: any) => {
				const status = params.value;
				if (status === 'synced') {
					return '<span style="color:#22c55e;">✓</span>';
				} else if (status === 'pending') {
					return '<span style="color:#eab308;">⏳</span>';
				}
				return '<span style="color:#ef4444;">✗</span>';
			}
		},
		{
			field: 'ragflow_dataset_id',
			headerName: 'RAGFlow',
			width: 100,
			cellRenderer: (params: any) => {
				if (params.value) {
					return `<span style="color:#22c55e;font-size:11px;">✓ Linked</span>`;
				}
				return '<span style="color:#9ca3af;font-size:11px;">-</span>';
			}
		}
	];

	// ==================== User Grid Column Definitions ====================

	const userColumnDefs = [
		{
			field: 'sam_account_name',
			headerName: 'Username',
			width: 120,
			sortable: true,
			filter: true
		},
		{
			field: 'webui_account_status',
			headerName: 'WebUI Account',
			width: 110,
			sortable: true,
			cellRenderer: (params: any) => {
				const status = params.value;
				const statusMap: Record<string, { color: string; text: string; bg: string }> = {
					admin: { color: '#7c3aed', bg: '#ede9fe', text: 'Admin' },
					user: { color: '#22c55e', bg: '#dcfce7', text: 'User' },
					pending: { color: '#eab308', bg: '#fef9c3', text: 'Pending' },
					none: { color: '#9ca3af', bg: 'transparent', text: 'None' }
				};
				const s = statusMap[status] || statusMap.none;
				return `<span style="color:${s.color};background:${s.bg};padding:2px 6px;border-radius:4px;font-size:11px;">${s.text}</span>`;
			}
		},
		{
			field: 'display_name',
			headerName: 'Display Name',
			flex: 1,
			sortable: true,
			filter: true
		},
		{
			field: 'email',
			headerName: 'Email',
			flex: 1,
			sortable: true,
			filter: true
		},
		{
			field: 'ou_name',
			headerName: 'Department',
			width: 120,
			sortable: true
		},
		{
			field: 'sync_status',
			headerName: 'LDAP Sync',
			width: 90,
			cellRenderer: (params: any) => {
				const status = params.value;
				if (status === 'synced') {
					return '<span style="color:#22c55e;">✓ Synced</span>';
				}
				return '<span style="color:#eab308;">⏳ Pending</span>';
			}
		},
		{
			field: 'ragflow_user_status',
			headerName: 'RAGFlow',
			width: 100,
			cellRenderer: (params: any) => {
				const status = params.value;
				const statusMap: Record<string, { color: string; text: string }> = {
					active: { color: '#22c55e', text: '✓ Active' },
					pending: { color: '#eab308', text: '⏳ Pending' },
					error: { color: '#ef4444', text: '✗ Error' },
					none: { color: '#9ca3af', text: '- None' }
				};
				const s = statusMap[status] || statusMap.none;
				return `<span style="color:${s.color};">${s.text}</span>`;
			}
		},
		{
			field: 'dataset_count',
			headerName: 'Datasets',
			width: 80,
			cellRenderer: (params: any) => {
				const count = params.value || 0;
				return `<span style="color:#3b82f6;">${count}</span>`;
			}
		}
	];

	// ==================== API Functions ====================

	function getAuthHeaders() {
		return {
			Authorization: `Bearer ${token || localStorage.getItem('token')}`,
			'Content-Type': 'application/json'
		};
	}

	async function loadLDAPStatus() {
		try {
			const response = await fetch('/api/v1/ragflow/ldap/status', {
				headers: getAuthHeaders()
			});
			if (response.ok) {
				ldapStatus = await response.json();
			}
		} catch (err) {
			console.error('Failed to load LDAP status:', err);
		}
	}

	async function loadTreeData() {
		loading = true;
		error = null;
		try {
			const response = await fetch('/api/v1/ragflow/ldap/tree', {
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			const data = await response.json();

			// Filter only OUs and transform for WebUITreeGrid
			const ous = (data.tree || []).filter((item: any) => item.node_type === 'ou');
			treeData = ous.map((ou: any) => ({
				...ou,
				id: ou.dn, // Use DN as unique ID
				parent_id: ou.parent_dn // Parent reference
			}));

		} catch (err: any) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	async function loadUsersForOU(ouDn: string) {
		loading = true;
		try {
			const response = await fetch(
				`/api/v1/ragflow/ldap/users-with-ragflow?ou_dn=${encodeURIComponent(ouDn)}&limit=100`,
				{ headers: getAuthHeaders() }
			);
			if (response.ok) {
				const data = await response.json();
				users = data.users || [];
			}
		} catch (err) {
			console.error('Failed to load users:', err);
		} finally {
			loading = false;
		}
	}

	async function loadAllUsers() {
		loading = true;
		selectedOU = null;
		try {
			const response = await fetch('/api/v1/ragflow/ldap/users-with-ragflow?limit=500', {
				headers: getAuthHeaders()
			});
			if (response.ok) {
				const data = await response.json();
				users = data.users || [];
			}
		} catch (err) {
			console.error('Failed to load users:', err);
		} finally {
			loading = false;
		}
	}

	async function loadSyncHistory() {
		try {
			const response = await fetch('/api/v1/ragflow/ldap/sync-history?limit=5', {
				headers: getAuthHeaders()
			});
			if (response.ok) {
				const data = await response.json();
				syncHistory = data.history || [];
			}
		} catch (err) {
			console.error('Failed to load sync history:', err);
		}
	}

	async function syncLDAP(syncType: string = 'full') {
		syncing = true;
		error = null;
		successMessage = null;
		try {
			const response = await fetch('/api/v1/ragflow/ldap/sync', {
				method: 'POST',
				headers: getAuthHeaders(),
				body: JSON.stringify({ sync_type: syncType })
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			const data = await response.json();
			successMessage = `Sync complete: ${data.stats.ous_synced} OUs, ${data.stats.users_synced} users`;

			// Reload all data after sync (WebUITreeGrid will preserve state)
			await new Promise((resolve) => setTimeout(resolve, 500));
			await Promise.all([loadTreeData(), loadSyncHistory(), loadAllUsers()]);
		} catch (err: any) {
			error = `Sync failed: ${err.message}`;
		} finally {
			syncing = false;
		}
	}

	async function testLDAPConnection() {
		loading = true;
		error = null;
		try {
			const response = await fetch('/api/v1/ragflow/ldap/test', {
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			const data = await response.json();
			if (data.overall_status === 'pass') {
				successMessage = `LDAP connection test passed (${data.tests.length} tests)`;
			} else {
				const failed = data.tests.filter((t: any) => t.status !== 'pass');
				error = `LDAP test failed: ${failed.map((t: any) => t.name).join(', ')}`;
			}
		} catch (err: any) {
			error = `Test failed: ${err.message}`;
		} finally {
			loading = false;
		}
	}

	// ==================== Event Handlers ====================

	function handleTreeRowClicked(event: CustomEvent) {
		const data = event.detail?.data;
		if (data?.dn) {
			selectedOU = data.dn;
			loadUsersForOU(data.dn);
		}
	}

	function handleTreeNodeToggled(event: CustomEvent) {
		// Tree grid handles state internally, nothing extra needed
		console.log('Node toggled:', event.detail);
	}

	// ==================== Lifecycle ====================

	onMount(async () => {
		// Load all data
		await Promise.all([loadLDAPStatus(), loadTreeData(), loadSyncHistory(), loadAllUsers()]);
	});
</script>

<div class="ragflow-ldap-manager">
	<!-- LDAP Status Banner -->
	{#if ldapStatus}
		<div
			class="mb-4 p-3 rounded flex items-center justify-between {ldapStatus.connection_status ===
			'connected'
				? 'bg-green-100 dark:bg-green-900/30 border border-green-300 dark:border-green-700'
				: 'bg-red-100 dark:bg-red-900/30 border border-red-300 dark:border-red-700'}"
		>
			<div class="flex items-center gap-2">
				<span
					class="w-2 h-2 rounded-full {ldapStatus.connection_status === 'connected'
						? 'bg-green-500'
						: 'bg-red-500'}"
				></span>
				<span class="text-sm dark:text-gray-200">
					LDAP: {ldapStatus.server_host}:{ldapStatus.server_port}
					({ldapStatus.connection_status})
				</span>
			</div>
			<div class="flex gap-2">
				<button
					class="px-2 py-1 text-xs bg-gray-500 hover:bg-gray-600 text-white rounded"
					on:click={testLDAPConnection}
					disabled={loading}
				>
					Test Connection
				</button>
			</div>
		</div>
	{/if}

	<!-- Messages -->
	{#if error}
		<div
			class="mb-4 p-3 bg-red-100 dark:bg-red-900/30 border border-red-300 dark:border-red-700 rounded text-red-700 dark:text-red-300 text-sm"
		>
			{error}
		</div>
	{/if}
	{#if successMessage}
		<div
			class="mb-4 p-3 bg-green-100 dark:bg-green-900/30 border border-green-300 dark:border-green-700 rounded text-green-700 dark:text-green-300 text-sm"
		>
			{successMessage}
		</div>
	{/if}

	<!-- Sync Controls -->
	<div class="mb-4 flex items-center justify-between">
		<h3 class="text-lg font-semibold dark:text-white">LDAP-RAGFlow Integration</h3>
		<div class="flex gap-2">
			<button
				class="px-3 py-1.5 text-sm bg-blue-500 hover:bg-blue-600 text-white rounded disabled:opacity-50"
				on:click={() => syncLDAP('full')}
				disabled={syncing}
			>
				{syncing ? 'Syncing...' : 'Full Sync'}
			</button>
			<button
				class="px-3 py-1.5 text-sm bg-gray-500 hover:bg-gray-600 text-white rounded disabled:opacity-50"
				on:click={() => syncLDAP('ou_only')}
				disabled={syncing}
			>
				Sync OUs Only
			</button>
			<button
				class="px-3 py-1.5 text-sm bg-gray-500 hover:bg-gray-600 text-white rounded disabled:opacity-50"
				on:click={() => syncLDAP('user_only')}
				disabled={syncing}
			>
				Sync Users Only
			</button>
		</div>
	</div>

	<!-- Two-Panel Layout -->
	<div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
		<!-- Left: Tree View (WebUITreeGrid) -->
		<div class="border dark:border-gray-700 rounded p-3">
			<div class="flex items-center justify-between mb-2">
				<h4 class="font-medium dark:text-white">Organizational Units</h4>
				<div class="flex items-center gap-2">
					<span class="text-xs text-gray-500">{treeData.length} OUs</span>
					<button
						class="text-xs text-blue-500 hover:underline"
						on:click={() => treeGrid?.expandAll()}
					>
						Expand All
					</button>
					<button
						class="text-xs text-blue-500 hover:underline"
						on:click={() => treeGrid?.collapseAll()}
					>
						Collapse All
					</button>
				</div>
			</div>

			<WebUITreeGrid
				bind:this={treeGrid}
				gridId="ldap-tree-grid"
				ariaLabel="LDAP Organizational Units tree"
				columnDefs={treeColumnDefs}
				rowData={treeData}
				nodeIdField="id"
				parentIdField="parent_id"
				labelField="name"
				height="400px"
				defaultExpandLevel={2}
				persistState={true}
				useSvgIcons={true}
				showBreadcrumb={true}
				enableTypeAhead={true}
				accentColor="#3b82f6"
				{loading}
				on:rowClicked={handleTreeRowClicked}
				on:nodeToggled={handleTreeNodeToggled}
				on:nodeSelected={(e) => console.log('Node selected:', e.detail.path)}
			/>

			<div class="mt-2 text-xs text-gray-500 dark:text-gray-400">
				Click an OU to view users. Keys: Arrow ←→ expand/collapse, Home/End to jump, type to search.
			</div>
		</div>

		<!-- Right: User Grid (WebUIGrid) -->
		<div class="border dark:border-gray-700 rounded p-3">
			<div class="flex items-center justify-between mb-2">
				<h4 class="font-medium dark:text-white">
					{selectedOU ? `Users in ${selectedOU.split(',')[0]}` : 'All Users'}
				</h4>
				<div class="flex gap-2">
					<span class="text-xs text-gray-500">{users.length} users</span>
					{#if selectedOU}
						<button class="text-xs text-blue-500 hover:underline" on:click={loadAllUsers}>
							Show All
						</button>
					{/if}
				</div>
			</div>

			<WebUIGrid
				bind:this={userGrid}
				gridId="ldap-user-grid"
				columnDefs={userColumnDefs}
				rowData={users}
				height="400px"
				rowSelection="single"
				persistState={true}
				{loading}
			/>
		</div>
	</div>

	<!-- Sync History -->
	{#if syncHistory.length > 0}
		<div class="mt-4 border dark:border-gray-700 rounded p-3">
			<h4 class="font-medium dark:text-white mb-2">Recent Sync History</h4>
			<div class="overflow-x-auto">
				<table class="w-full text-sm">
					<thead>
						<tr class="text-left text-gray-500 dark:text-gray-400">
							<th class="p-2">Type</th>
							<th class="p-2">Status</th>
							<th class="p-2">OUs</th>
							<th class="p-2">Users</th>
							<th class="p-2">Errors</th>
							<th class="p-2">Started</th>
						</tr>
					</thead>
					<tbody>
						{#each syncHistory as sync}
							<tr class="border-t dark:border-gray-700">
								<td class="p-2 dark:text-gray-300">{sync.sync_type}</td>
								<td class="p-2">
									<span
										class={sync.status === 'success'
											? 'text-green-500'
											: sync.status === 'partial'
												? 'text-yellow-500'
												: 'text-red-500'}
									>
										{sync.status}
									</span>
								</td>
								<td class="p-2 dark:text-gray-300">{sync.ous_synced}</td>
								<td class="p-2 dark:text-gray-300">{sync.users_synced}</td>
								<td class="p-2 dark:text-gray-300">{sync.errors_count}</td>
								<td class="p-2 text-gray-500 text-xs">
									{sync.started_at ? new Date(sync.started_at).toLocaleString() : '-'}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</div>
	{/if}
</div>

<style>
	.ragflow-ldap-manager {
		padding: 1rem;
	}
</style>
