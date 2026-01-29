<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';

	interface Tool {
		id: string;
		code: string;
		name: string;
		name_vi: string;
		category_id: string;
		description: string;
		source: string;
		status: string;
		is_public: boolean;
		created_at: string;
		updated_at: string;
	}

	const getAuthToken = (): string => typeof localStorage !== 'undefined' ? localStorage.getItem('token') || '' : '';
	const getAuthHeaders = (): HeadersInit => ({
		Accept: 'application/json',
		'Content-Type': 'application/json',
		Authorization: `Bearer ${getAuthToken()}`
	});

	let tools: Tool[] = [];
	let loading = false;
	let searchQuery = '';
	let filterSource = '';
	let filterStatus = '';

	let showModal = false;
	let modalMode: 'create' | 'edit' = 'create';
	let selectedTool: Tool | null = null;

	let formData = {
		id: '',
		code: '',
		name: '',
		name_vi: '',
		category_id: '',
		description: '',
		source: 'mcp',
		status: 'active',
		is_public: false
	};

	$: filteredTools = tools.filter(t => {
		const matchSearch = !searchQuery ||
			t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
			t.code.toLowerCase().includes(searchQuery.toLowerCase());
		const matchSource = !filterSource || t.source === filterSource;
		const matchStatus = !filterStatus || t.status === filterStatus;
		return matchSearch && matchSource && matchStatus;
	});

	async function loadTools() {
		loading = true;
		try {
			// Load all tools - use limit param to bypass pagination
			const response = await fetch('/api/v1/aiaccess/tools?limit=1000', { headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to load tools: ${response.statusText}`);
			tools = await response.json();
		} catch (error) {
			console.error('Error loading tools:', error);
			toast.error('Failed to load AI tools');
		} finally {
			loading = false;
		}
	}

	async function saveTool() {
		try {
			const url = modalMode === 'create' ? '/api/v1/aiaccess/tools' : `/api/v1/aiaccess/tools/${selectedTool?.id}`;
			const method = modalMode === 'create' ? 'POST' : 'PUT';
			const response = await fetch(url, {
				method,
				headers: getAuthHeaders(),
				body: JSON.stringify(formData)
			});
			if (!response.ok) throw new Error(`Failed to save tool: ${response.statusText}`);
			toast.success(`Tool ${modalMode === 'create' ? 'created' : 'updated'} successfully`);
			showModal = false;
			await loadTools();
		} catch (error) {
			console.error('Error saving tool:', error);
			toast.error('Failed to save tool');
		}
	}

	async function deleteTool(id: string) {
		if (!confirm('Are you sure you want to delete this tool?')) return;
		try {
			const response = await fetch(`/api/v1/aiaccess/tools/${id}`, {
				method: 'DELETE',
				headers: getAuthHeaders()
			});
			if (!response.ok) throw new Error(`Failed to delete tool: ${response.statusText}`);
			toast.success('Tool deleted successfully');
			await loadTools();
		} catch (error) {
			console.error('Error deleting tool:', error);
			toast.error('Failed to delete tool');
		}
	}

	async function syncFromTree() {
		try {
			const response = await fetch('/api/v1/aiaccess/tools/sync', {
				method: 'POST',
				headers: getAuthHeaders()
			});
			if (!response.ok) throw new Error(`Failed to sync tools: ${response.statusText}`);
			const result = await response.json();
			toast.success(`Synced ${result.created} created, ${result.updated} updated tools from COMMAND_TREE`);
			await loadTools();
		} catch (error) {
			console.error('Error syncing tools:', error);
			toast.error('Failed to sync tools');
		}
	}

	function openCreateModal() {
		modalMode = 'create';
		selectedTool = null;
		formData = { id: '', code: '', name: '', name_vi: '', category_id: '', description: '', source: 'mcp', status: 'active', is_public: false };
		showModal = true;
	}

	function openEditModal(tool: Tool) {
		modalMode = 'edit';
		selectedTool = tool;
		formData = { ...tool };
		showModal = true;
	}

	onMount(() => loadTools());
</script>

<div class="flex flex-col gap-4 py-4">
	<!-- Header -->
	<div class="flex justify-between items-center flex-wrap gap-2">
		<div>
			<h2 class="text-2xl font-bold text-gray-900 dark:text-white">AI Tools Management</h2>
			<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">Manage {tools.length} AI tools</p>
		</div>
		<div class="flex gap-2">
			<button on:click={syncFromTree} class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M13.836 2.477a.75.75 0 0 1 .75.75v3.182a.75.75 0 0 1-.75.75h-3.182a.75.75 0 0 1 0-1.5h1.37l-.84-.841a4.5 4.5 0 0 0-7.08.932.75.75 0 0 1-1.3-.75 6 6 0 0 1 9.44-1.242l.842.84V3.227a.75.75 0 0 1 .75-.75Zm-.911 7.5A.75.75 0 0 1 13.199 11a6 6 0 0 1-9.44 1.241l-.84-.84v1.371a.75.75 0 0 1-1.5 0V9.591a.75.75 0 0 1 .75-.75H5.35a.75.75 0 0 1 0 1.5H3.98l.841.841a4.5 4.5 0 0 0 7.08-.932.75.75 0 0 1 1.025-.273Z" clip-rule="evenodd"/>
				</svg>
				Sync from Tree
			</button>
			<button on:click={openCreateModal} class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path d="M8.75 3.75a.75.75 0 0 0-1.5 0v3.5h-3.5a.75.75 0 0 0 0 1.5h3.5v3.5a.75.75 0 0 0 1.5 0v-3.5h3.5a.75.75 0 0 0 0-1.5h-3.5v-3.5Z"/>
				</svg>
				Add Tool
			</button>
		</div>
	</div>

	<!-- Filters -->
	<div class="flex gap-4 flex-wrap">
		<input type="text" bind:value={searchQuery} placeholder="Search tools..." class="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white w-64"/>
		<div class="relative">
			<select bind:value={filterSource} class="appearance-none pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
				<option value="">All Sources</option>
				<option value="mcp">MCP</option>
				<option value="langchain">LangChain</option>
				<option value="custom">Custom</option>
				<option value="n8n">n8n</option>
			</select>
			<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
			</svg>
		</div>
		<div class="relative">
			<select bind:value={filterStatus} class="appearance-none pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
				<option value="">All Status</option>
				<option value="active">Active</option>
				<option value="disabled">Disabled</option>
				<option value="deprecated">Deprecated</option>
			</select>
			<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
			</svg>
		</div>
	</div>

	<!-- Loading -->
	{#if loading}
		<div class="flex justify-center items-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else}
		<!-- Status Bar -->
		<div class="flex items-center gap-4 px-4 py-2 bg-gray-50 dark:bg-gray-800 rounded-lg text-sm">
			<span class="text-gray-500">Total: <span class="font-semibold text-blue-600">{tools.length}</span></span>
			<span class="text-gray-300 dark:text-gray-600">|</span>
			<span class="text-gray-500">Visible: <span class="font-semibold text-blue-600">{filteredTools.length}</span></span>
			<span class="text-gray-300 dark:text-gray-600">|</span>
			<span class="text-gray-500">Active: <span class="font-semibold text-green-600">{tools.filter(t => t.status === 'active').length}</span></span>
		</div>

		<!-- Table -->
		<div class="overflow-x-auto">
			<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
				<thead class="bg-gray-50 dark:bg-gray-800">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Code</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Name</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider w-1/3">Description / AI Benefit</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Source</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">Actions</th>
					</tr>
				</thead>
				<tbody class="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
					{#each filteredTools as tool}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-800">
							<td class="px-4 py-3 whitespace-nowrap text-sm font-mono text-gray-500 dark:text-gray-400">{tool.code}</td>
							<td class="px-4 py-3">
								<div class="text-sm font-medium text-gray-900 dark:text-white">{tool.name}</div>
								{#if tool.name_vi}<div class="text-xs text-gray-500 dark:text-gray-400">{tool.name_vi}</div>{/if}
							</td>
							<td class="px-4 py-3">
								{#if tool.description}
									{@const maxLen = 60}
									{@const needsTooltip = tool.description.length > maxLen}
									{#if needsTooltip}
										<span class="text-sm text-gray-600 dark:text-gray-400 cursor-help" title={tool.description}>
											{tool.description.substring(0, maxLen)}...
										</span>
									{:else}
										<span class="text-sm text-gray-600 dark:text-gray-400">{tool.description}</span>
									{/if}
								{:else}
									<span class="text-gray-400">-</span>
								{/if}
							</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<span class="px-2 py-1 text-xs rounded bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400">{tool.source}</span>
							</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<span class="px-2 py-1 text-xs rounded {tool.status === 'active' ? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400' : 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400'}">{tool.status}</span>
							</td>
							<td class="px-4 py-3 whitespace-nowrap">
								<div class="flex gap-2">
									<button on:click={() => openEditModal(tool)} class="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700">Edit</button>
									<button on:click={() => deleteTool(tool.id)} class="px-2 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700">Delete</button>
								</div>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>

<!-- Modal -->
{#if showModal}
	<Modal bind:show={showModal}>
		<div class="p-6 max-w-lg">
			<h3 class="text-xl font-bold text-gray-900 dark:text-white mb-4">{modalMode === 'create' ? 'Create New Tool' : 'Edit Tool'}</h3>
			<form on:submit|preventDefault={saveTool} class="space-y-4">
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tool ID</label>
						<input type="text" bind:value={formData.id} required disabled={modalMode === 'edit'} class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white disabled:opacity-50"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Code</label>
						<input type="text" bind:value={formData.code} required placeholder="01.1.1" class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"/>
					</div>
				</div>
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (EN)</label>
						<input type="text" bind:value={formData.name} required class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (VI)</label>
						<input type="text" bind:value={formData.name_vi} class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"/>
					</div>
				</div>
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Description</label>
					<textarea bind:value={formData.description} rows="2" class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"></textarea>
				</div>
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Source</label>
						<div class="relative">
							<select bind:value={formData.source} class="appearance-none w-full pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
								<option value="mcp">MCP</option>
								<option value="langchain">LangChain</option>
								<option value="custom">Custom</option>
								<option value="n8n">n8n</option>
							</select>
							<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
								<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
							</svg>
						</div>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Status</label>
						<div class="relative">
							<select bind:value={formData.status} class="appearance-none w-full pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
								<option value="active">Active</option>
								<option value="disabled">Disabled</option>
								<option value="deprecated">Deprecated</option>
							</select>
							<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
								<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
							</svg>
						</div>
					</div>
				</div>
				<div class="flex items-center gap-2">
					<input type="checkbox" bind:checked={formData.is_public} id="is_public" class="w-4 h-4 text-blue-600 border-gray-300 rounded"/>
					<label for="is_public" class="text-sm font-medium text-gray-700 dark:text-gray-300">Public (available to all users)</label>
				</div>
				<div class="flex justify-end gap-2 pt-4">
					<button type="button" on:click={() => showModal = false} class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800">Cancel</button>
					<button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">{modalMode === 'create' ? 'Create' : 'Save'}</button>
				</div>
			</form>
		</div>
	</Modal>
{/if}
