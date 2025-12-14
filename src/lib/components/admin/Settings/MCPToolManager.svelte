<script lang="ts">
	import { onMount } from 'svelte';
  import { BilingualText } from '$lib/i18n/vi-settings';
	import { toast } from 'svelte-sonner';
	import MCPToolCard from './MCPToolCard.svelte';
	import MCPToolForm from './MCPToolForm.svelte';

	interface MCPToolConfig {
		id: string;
		name: string;
		type: 'n8n' | 'ragflow' | 'custom';
		command: string;
		args: string[];
		env: Record<string, string>;
		active: boolean;
	}

	// State
	let tools: MCPToolConfig[] = [];
	let showForm = false;
	let editingTool: MCPToolConfig | null = null;
	let isLoading = false;

	// Filter state
	let filterType: 'all' | 'n8n' | 'ragflow' | 'custom' = 'all';
	let filterActive: 'all' | 'active' | 'inactive' = 'all';

	// LocalStorage key
	const STORAGE_KEY = 'mcp_tools';

	// Computed filtered tools
	$: filteredTools = tools.filter((tool) => {
		if (filterType !== 'all' && tool.type !== filterType) return false;
		if (filterActive === 'active' && !tool.active) return false;
		if (filterActive === 'inactive' && tool.active) return false;
		return true;
	});

	onMount(() => {
		loadTools();
	});

	function loadTools() {
		try {
			const saved = localStorage.getItem(STORAGE_KEY);
			if (saved) {
				tools = JSON.parse(saved);
				console.log('Loaded MCP tools from localStorage:', tools);
			} else {
				// Initialize with default tools
				tools = getDefaultTools();
				saveTools();
			}
		} catch (error) {
			console.error('Failed to load MCP tools:', error);
			toast.error('Failed to load MCP tools');
			tools = getDefaultTools();
		}
	}

	function saveTools() {
		try {
			localStorage.setItem(STORAGE_KEY, JSON.stringify(tools));
			console.log('Saved MCP tools to localStorage:', tools);
		} catch (error) {
			console.error('Failed to save MCP tools:', error);
			toast.error('Failed to save MCP tools');
		}
	}

	function getDefaultTools(): MCPToolConfig[] {
		return [
			{
				id: 'ragflow-mcp-default',
				name: 'RAGFlow MCP',
				type: 'ragflow',
				command: 'python3',
				args: ['/u01/apps/n9/mcp-servers/ragflow-mcp/server.py'],
				env: {
					RAGFLOW_API_URL: 'http://192.168.1.245:19080',
					RAGFLOW_API_KEY: 'ragflow-k0ZTg2YTQ0MjRhOTExZjBiZTIwMDI0Mm'
				},
				active: true
			}
		];
	}

	function handleAddTool() {
		editingTool = null;
		showForm = true;
	}

	function handleEditTool(event: CustomEvent<MCPToolConfig>) {
		editingTool = event.detail;
		showForm = true;
	}

	function handleDeleteTool(event: CustomEvent<string>) {
		const toolId = event.detail;
		tools = tools.filter((t) => t.id !== toolId);
		saveTools();
		toast.success('MCP tool deleted successfully');
	}

	function handleUpdateTool(event: CustomEvent<MCPToolConfig>) {
		const updatedTool = event.detail;
		tools = tools.map((t) => (t.id === updatedTool.id ? updatedTool : t));
		saveTools();
	}

	function handleSubmitForm(event: CustomEvent<MCPToolConfig>) {
		const toolConfig = event.detail;

		if (editingTool) {
			// Update existing tool
			tools = tools.map((t) => (t.id === toolConfig.id ? toolConfig : t));
			toast.success('MCP tool updated successfully');
		} else {
			// Add new tool
			tools = [...tools, toolConfig];
			toast.success('MCP tool added successfully');
		}

		saveTools();
		showForm = false;
		editingTool = null;
	}

	function handleCancelForm() {
		showForm = false;
		editingTool = null;
	}

	function exportTools() {
		const data = JSON.stringify(tools, null, 2);
		const blob = new Blob([data], { type: 'application/json' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `mcp_tools_${Date.now()}.json`;
		a.click();
		URL.revokeObjectURL(url);
		toast.success('MCP tools exported successfully');
	}

	async function importTools(event: Event) {
		const input = event.target as HTMLInputElement;
		const file = input.files?.[0];
		if (!file) return;

		try {
			const text = await file.text();
			const imported = JSON.parse(text);

			if (!Array.isArray(imported)) {
				throw new Error('Invalid file format');
			}

			// Merge with existing tools (avoid duplicates by ID)
			const existingIds = new Set(tools.map((t) => t.id));
			const newTools = imported.filter((t: MCPToolConfig) => !existingIds.has(t.id));

			tools = [...tools, ...newTools];
			saveTools();
			toast.success(`Imported ${newTools.length} new MCP tools`);
		} catch (error) {
			console.error('Failed to import MCP tools:', error);
			toast.error('Failed to import MCP tools. Invalid file format.');
		} finally {
			input.value = '';
		}
	}

	function clearAllTools() {
		if (
			confirm(
				'Are you sure you want to delete ALL MCP tools? This action cannot be undone.'
			)
		) {
			tools = [];
			saveTools();
			toast.success('All MCP tools deleted');
		}
	}
</script>

<div class="flex flex-col h-full">
	<!-- Header -->
	<div class="mb-4">
		<div class="flex items-center justify-between mb-3">
			<div>
				<h2 class="text-xl font-semibold text-gray-900 dark:text-gray-100">
					MCP Tool Manager
				</h2>
				<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">
					Manage Model Context Protocol (MCP) tool servers for enhanced AI capabilities
				</p>
			</div>

			{#if !showForm}
				<button
					on:click={handleAddTool}
					class="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg
						   flex items-center gap-2 transition-colors"
				>
					<span class="text-lg">+</span>
					Add Tool
				</button>
			{/if}
		</div>

		<!-- Filters and Actions -->
		{#if !showForm}
			<div class="flex flex-wrap gap-2 items-center justify-between">
				<div class="flex gap-2">
					<!-- Type Filter -->
					<select
						bind:value={filterType}
						class="px-3 py-1.5 text-sm bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-700
							   rounded-lg focus:ring-2 focus:ring-blue-500"
					>
						<option value="all">All Types</option>
						<option value="n8n">n8n</option>
						<option value="ragflow">RAGFlow</option>
						<option value="custom">Custom</option>
					</select>

					<!-- Active Filter -->
					<select
						bind:value={filterActive}
						class="px-3 py-1.5 text-sm bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-700
							   rounded-lg focus:ring-2 focus:ring-blue-500"
					>
						<option value="all">All Status</option>
						<option value="active">Active Only</option>
						<option value="inactive">Inactive Only</option>
					</select>
				</div>

				<div class="flex gap-2">
					<!-- Export Button -->
					<button
						on:click={exportTools}
						disabled={tools.length === 0}
						class="px-3 py-1.5 text-sm font-medium text-blue-600 dark:text-blue-400
							   hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded-lg transition-colors
							   disabled:opacity-50 disabled:cursor-not-allowed"
					>
						💾 Export
					</button>

					<!-- Import Button -->
					<label
						class="px-3 py-1.5 text-sm font-medium text-green-600 dark:text-green-400
							   hover:bg-green-50 dark:hover:bg-green-900/20 rounded-lg transition-colors cursor-pointer"
					>
						📥 Import
						<input
							type="file"
							accept=".json"
							on:change={importTools}
							class="hidden"
						/>
					</label>

					<!-- Clear All Button -->
					<button
						on:click={clearAllTools}
						disabled={tools.length === 0}
						class="px-3 py-1.5 text-sm font-medium text-red-600 dark:text-red-400
							   hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors
							   disabled:opacity-50 disabled:cursor-not-allowed"
					>
						🗑️ Clear All
					</button>
				</div>
			</div>
		{/if}
	</div>

	<!-- Form -->
	{#if showForm}
		<MCPToolForm
			tool={editingTool}
			isEdit={editingTool !== null}
			on:submit={handleSubmitForm}
			on:cancel={handleCancelForm}
		/>
	{:else}
		<!-- Tools Grid -->
		<div class="flex-1 overflow-y-auto">
			{#if filteredTools.length === 0}
				<div
					class="flex flex-col items-center justify-center h-64 text-center bg-gray-50 dark:bg-gray-850 rounded-lg border-2 border-dashed border-gray-300 dark:border-gray-700"
				>
					<div class="text-6xl mb-4">🛠️</div>
					<h3 class="text-lg font-semibold text-gray-700 dark:text-gray-300 mb-2">
						No MCP Tools Found
					</h3>
					<p class="text-sm text-gray-500 dark:text-gray-400 mb-4">
						{tools.length === 0
							? 'Add your first MCP tool to get started'
							: 'No tools match your current filters'}
					</p>
					{#if tools.length === 0}
						<button
							on:click={handleAddTool}
							class="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg"
						>
							+ Add Your First Tool
						</button>
					{/if}
				</div>
			{:else}
				<div class="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
					{#each filteredTools as tool (tool.id)}
						<MCPToolCard
							{tool}
							on:edit={handleEditTool}
							on:delete={handleDeleteTool}
							on:update={handleUpdateTool}
						/>
					{/each}
				</div>

				<!-- Stats Footer -->
				<div class="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
					<div class="flex gap-6 text-sm text-gray-600 dark:text-gray-400">
						<div>
							Total Tools: <span class="font-semibold text-gray-900 dark:text-gray-100"
								>{tools.length}</span
							>
						</div>
						<div>
							Active: <span class="font-semibold text-green-600 dark:text-green-400"
								>{tools.filter((t) => t.active).length}</span
							>
						</div>
						<div>
							Inactive: <span class="font-semibold text-red-600 dark:text-red-400"
								>{tools.filter((t) => !t.active).length}</span
							>
						</div>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</div>
