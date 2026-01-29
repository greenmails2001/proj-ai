<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	interface AuditLog {
		id: number;
		event_type: string;
		event_category: string;
		actor_id: string;
		actor_name: string;
		resource_type: string;
		resource_id: string;
		resource_name: string;
		action: string;
		old_value: any;
		new_value: any;
		change_summary: string;
		was_successful: boolean;
		error_message: string | null;
		created_at: string;
	}

	const getAuthToken = (): string => typeof localStorage !== 'undefined' ? localStorage.getItem('token') || '' : '';
	const getAuthHeaders = (): HeadersInit => ({
		Accept: 'application/json',
		'Content-Type': 'application/json',
		Authorization: `Bearer ${getAuthToken()}`
	});

	let logs: AuditLog[] = [];
	let loading = false;
	let page = 1;
	let pageSize = 50;
	let totalCount = 0;

	// Filters
	let filterEventType = '';
	let filterCategory = '';
	let filterActor = '';
	let filterDateFrom = '';
	let filterDateTo = '';

	let selectedLog: AuditLog | null = null;

	$: filteredLogs = logs.filter(log => {
		if (filterEventType && !log.event_type.includes(filterEventType)) return false;
		if (filterCategory && log.event_category !== filterCategory) return false;
		if (filterActor && !log.actor_name?.toLowerCase().includes(filterActor.toLowerCase())) return false;
		return true;
	});

	async function loadLogs() {
		loading = true;
		try {
			const params = new URLSearchParams({
				page: page.toString(),
				page_size: pageSize.toString()
			});
			if (filterDateFrom) params.set('date_from', filterDateFrom);
			if (filterDateTo) params.set('date_to', filterDateTo);

			const response = await fetch(`/api/v1/aiaccess/audit?${params}`, { headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to load audit logs: ${response.statusText}`);
			const data = await response.json();
			logs = data.items || data;
			totalCount = data.total || logs.length;
		} catch (error) {
			console.error('Error loading audit logs:', error);
			toast.error('Failed to load audit logs');
		} finally {
			loading = false;
		}
	}

	function formatDate(dateStr: string): string {
		return new Date(dateStr).toLocaleString('vi-VN');
	}

	function getActionColor(action: string): string {
		switch (action) {
			case 'create': case 'insert': return 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400';
			case 'update': return 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400';
			case 'delete': return 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400';
			default: return 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400';
		}
	}

	function viewDetails(log: AuditLog) {
		selectedLog = log;
	}

	function closeDetails() {
		selectedLog = null;
	}

	onMount(() => loadLogs());
</script>

<div class="flex flex-col gap-4 py-4">
	<div class="flex justify-between items-center">
		<div>
			<h2 class="text-2xl font-bold text-gray-900 dark:text-white">Audit Log</h2>
			<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">Track all AI access control changes</p>
		</div>
		<button on:click={loadLogs} class="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center gap-2">
			<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
				<path fill-rule="evenodd" d="M13.836 2.477a.75.75 0 0 1 .75.75v3.182a.75.75 0 0 1-.75.75h-3.182a.75.75 0 0 1 0-1.5h1.37l-.84-.841a4.5 4.5 0 0 0-7.08.932.75.75 0 0 1-1.3-.75 6 6 0 0 1 9.44-1.242l.842.84V3.227a.75.75 0 0 1 .75-.75Z" clip-rule="evenodd"/>
			</svg>
			Refresh
		</button>
	</div>

	<!-- Filters -->
	<div class="flex gap-4 flex-wrap bg-gray-50 dark:bg-gray-800 p-4 rounded-lg">
		<input type="text" bind:value={filterEventType} placeholder="Event type..." on:input={loadLogs} class="px-3 py-2 border rounded-lg bg-white dark:bg-gray-900 w-40"/>
		<div class="relative">
			<select bind:value={filterCategory} on:change={loadLogs} class="appearance-none pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-900 text-gray-900 dark:text-white cursor-pointer">
				<option value="">All Categories</option>
				<option value="tool">Tool</option>
				<option value="usecase">UseCase</option>
				<option value="role">Role</option>
				<option value="permission">Permission</option>
				<option value="access">Access</option>
			</select>
			<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
			</svg>
		</div>
		<input type="text" bind:value={filterActor} placeholder="Actor name..." on:input={loadLogs} class="px-3 py-2 border rounded-lg bg-white dark:bg-gray-900 w-40"/>
		<input type="date" bind:value={filterDateFrom} on:change={loadLogs} class="px-3 py-2 border rounded-lg bg-white dark:bg-gray-900"/>
		<input type="date" bind:value={filterDateTo} on:change={loadLogs} class="px-3 py-2 border rounded-lg bg-white dark:bg-gray-900"/>
	</div>

	{#if loading}
		<div class="flex justify-center items-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else}
		<div class="overflow-x-auto">
			<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
				<thead class="bg-gray-50 dark:bg-gray-800">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Time</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Event</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Category</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Action</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Resource</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actor</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
					</tr>
				</thead>
				<tbody class="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
					{#each filteredLogs as log}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-800">
							<td class="px-4 py-3 whitespace-nowrap text-sm text-gray-500">{formatDate(log.created_at)}</td>
							<td class="px-4 py-3 whitespace-nowrap text-sm font-mono text-gray-900 dark:text-white">{log.event_type}</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<span class="px-2 py-1 text-xs rounded bg-purple-100 text-purple-800 dark:bg-purple-900/20 dark:text-purple-400">{log.event_category}</span>
							</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<span class="px-2 py-1 text-xs rounded {getActionColor(log.action)}">{log.action}</span>
							</td>
							<td class="px-4 py-3 text-sm">
								<div class="text-gray-900 dark:text-white">{log.resource_name || log.resource_id || '-'}</div>
								<div class="text-xs text-gray-500">{log.resource_type}</div>
							</td>
							<td class="px-4 py-3 text-sm text-gray-500">{log.actor_name || log.actor_id || 'System'}</td>
							<td class="px-4 py-3 whitespace-nowrap">
								{#if log.was_successful}
									<span class="text-green-500">✓</span>
								{:else}
									<span class="text-red-500" title={log.error_message}>✗</span>
								{/if}
							</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<button on:click={() => viewDetails(log)} class="text-blue-600 hover:text-blue-800 text-sm">View</button>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>

		<!-- Pagination -->
		<div class="flex justify-between items-center">
			<div class="text-sm text-gray-500">
				Showing {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, totalCount)} of {totalCount}
			</div>
			<div class="flex gap-2">
				<button on:click={() => { page = Math.max(1, page - 1); loadLogs(); }} disabled={page === 1} class="px-3 py-1 border rounded disabled:opacity-50">Prev</button>
				<button on:click={() => { page++; loadLogs(); }} disabled={page * pageSize >= totalCount} class="px-3 py-1 border rounded disabled:opacity-50">Next</button>
			</div>
		</div>
	{/if}
</div>

<!-- Detail Modal -->
{#if selectedLog}
	<div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" on:click={closeDetails}>
		<div class="bg-white dark:bg-gray-800 rounded-lg max-w-2xl w-full max-h-[80vh] overflow-auto m-4" on:click|stopPropagation>
			<div class="p-4 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
				<h3 class="text-lg font-bold text-gray-900 dark:text-white">Audit Log Details</h3>
				<button on:click={closeDetails} class="text-gray-500 hover:text-gray-700">✕</button>
			</div>
			<div class="p-4 space-y-4">
				<div class="grid grid-cols-2 gap-4">
					<div>
						<div class="text-sm font-medium text-gray-500">Event Type</div>
						<div class="text-gray-900 dark:text-white">{selectedLog.event_type}</div>
					</div>
					<div>
						<div class="text-sm font-medium text-gray-500">Time</div>
						<div class="text-gray-900 dark:text-white">{formatDate(selectedLog.created_at)}</div>
					</div>
					<div>
						<div class="text-sm font-medium text-gray-500">Actor</div>
						<div class="text-gray-900 dark:text-white">{selectedLog.actor_name || selectedLog.actor_id || 'System'}</div>
					</div>
					<div>
						<div class="text-sm font-medium text-gray-500">Resource</div>
						<div class="text-gray-900 dark:text-white">{selectedLog.resource_type}: {selectedLog.resource_id}</div>
					</div>
				</div>

				{#if selectedLog.old_value}
					<div>
						<div class="text-sm font-medium text-gray-500 mb-1">Old Value</div>
						<pre class="bg-gray-100 dark:bg-gray-900 p-2 rounded text-xs overflow-auto max-h-40">{JSON.stringify(selectedLog.old_value, null, 2)}</pre>
					</div>
				{/if}

				{#if selectedLog.new_value}
					<div>
						<div class="text-sm font-medium text-gray-500 mb-1">New Value</div>
						<pre class="bg-gray-100 dark:bg-gray-900 p-2 rounded text-xs overflow-auto max-h-40">{JSON.stringify(selectedLog.new_value, null, 2)}</pre>
					</div>
				{/if}

				{#if selectedLog.error_message}
					<div>
						<div class="text-sm font-medium text-red-500 mb-1">Error</div>
						<div class="text-red-600 dark:text-red-400">{selectedLog.error_message}</div>
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}
