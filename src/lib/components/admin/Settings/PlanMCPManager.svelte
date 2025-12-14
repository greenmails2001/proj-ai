<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import mcpClient from '$lib/utils/mcp_client';
	import type { MCPToolSchema } from '$lib/utils/mcp_client';

	// Connection state
	let connectionStatus: 'healthy' | 'unhealthy' | 'testing' | null = null;
	let connectionMessage = '';

	// Tools state
	let tools: MCPToolSchema[] = [];
	let loadingTools = false;

	// Selected tool for execution
	let selectedTool: MCPToolSchema | null = null;
	let toolParams: Record<string, any> = {};
	let toolResult: any = null;
	let executing = false;

	// Test connection
	async function testConnection() {
		connectionStatus = 'testing';
		connectionMessage = 'Testing connection...';

		try {
			const result = await mcpClient.testConnection('plan');
			connectionStatus = result.status;
			connectionMessage = result.message;

			if (result.status === 'healthy') {
				toast.success('✅ Plan-HBC MCP connected');
				await loadTools();
			} else {
				toast.error(`❌ ${result.message}`);
			}
		} catch (error: any) {
			connectionStatus = 'unhealthy';
			connectionMessage = error.message || 'Connection failed';
			toast.error(`❌ ${error.message}`);
		}
	}

	// Load tools
	async function loadTools() {
		loadingTools = true;
		try {
			const response = await mcpClient.listTools('plan');
			tools = response.tools;
			toast.success(`📋 Loaded ${tools.length} Plan tools`);
		} catch (error: any) {
			toast.error(`❌ Failed to load Plan tools: ${error.message}`);
			tools = [];
		} finally {
			loadingTools = false;
		}
	}

	// Execute tool
	async function executeTool() {
		if (!selectedTool) return;

		executing = true;
		toolResult = null;

		try {
			const result = await mcpClient.executeTool('plan', selectedTool.name, toolParams);
			toolResult = result.result;
			toast.success(`✅ Executed ${selectedTool.name}`);
		} catch (error: any) {
			toast.error(`❌ ${error.message}`);
			toolResult = { error: error.message };
		} finally {
			executing = false;
		}
	}

	// Select tool
	function selectTool(tool: MCPToolSchema) {
		selectedTool = tool;
		toolParams = {};
		toolResult = null;
	}

	// Clear selection
	function clearSelection() {
		selectedTool = null;
		toolParams = {};
		toolResult = null;
	}

	// Auto-test on mount
	onMount(() => {
		testConnection();
	});
</script>

<div class="space-y-4">
	<!-- Connection Status Banner -->
	<div
		class="p-3 rounded-lg border {connectionStatus === 'healthy'
			? 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
			: connectionStatus === 'testing'
				? 'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800'
				: 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'}"
	>
		<div class="flex items-center justify-between">
			<div class="flex items-center gap-2">
				{#if connectionStatus === 'testing'}
					<div
						class="animate-spin rounded-full h-4 w-4 border-2 border-blue-600 border-t-transparent"
					/>
					<span class="text-sm text-blue-800 dark:text-blue-300">Testing connection...</span>
				{:else if connectionStatus === 'healthy'}
					<span class="text-lg">✅</span>
					<span class="text-sm font-medium text-green-800 dark:text-green-300"
						>Plan-HBC MCP Connected</span
					>
				{:else}
					<span class="text-lg">❌</span>
					<span class="text-sm font-medium text-red-800 dark:text-red-300">Not Connected</span>
				{/if}
			</div>

			<button
				on:click={testConnection}
				disabled={connectionStatus === 'testing'}
				class="px-3 py-1 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded disabled:opacity-50 disabled:cursor-not-allowed"
			>
				🔄 Re-test
			</button>
		</div>

		{#if connectionMessage}
			<p class="text-xs mt-2 {connectionStatus === 'healthy' ? 'text-green-700 dark:text-green-400' : 'text-red-700 dark:text-red-400'}">
				{connectionMessage}
			</p>
		{/if}
	</div>

	<!-- Tools Grid -->
	{#if loadingTools}
		<div class="flex items-center justify-center p-8">
			<div
				class="animate-spin rounded-full h-8 w-8 border-2 border-gray-500 border-t-transparent"
			/>
			<span class="ml-3 text-sm">Loading tools...</span>
		</div>
	{:else if tools.length > 0}
		<div>
			<h3 class="text-sm font-medium mb-3">Available Tools ({tools.length})</h3>

			<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
				{#each tools as tool}
					<button
						on:click={() => selectTool(tool)}
						class="p-3 border rounded-lg text-left hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors {selectedTool?.name ===
						tool.name
							? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
							: 'border-gray-300 dark:border-gray-700'}"
					>
						<h4 class="font-medium text-sm mb-1">{tool.name}</h4>
						<p class="text-xs text-gray-500 dark:text-gray-400 line-clamp-2">
							{tool.description}
						</p>
					</button>
				{/each}
			</div>
		</div>
	{:else if connectionStatus === 'healthy'}
		<div class="p-8 text-center bg-gray-50 dark:bg-gray-850 rounded-lg">
			<p class="text-sm text-gray-500 mb-2">No tools available.</p>
			<button on:click={loadTools} class="text-xs text-blue-600 hover:text-blue-700">
				Click here to reload tools
			</button>
		</div>
	{/if}

	<!-- Tool Execution Form -->
	{#if selectedTool}
		<div class="p-4 border rounded-lg bg-gray-50 dark:bg-gray-850">
			<div class="flex items-center justify-between mb-3">
				<h3 class="font-medium text-sm">Execute: {selectedTool.name}</h3>
				<button
					on:click={clearSelection}
					class="text-xs text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
				>
					✕ Clear
				</button>
			</div>

			<p class="text-xs text-gray-600 dark:text-gray-400 mb-4">{selectedTool.description}</p>

			<!-- Dynamic form fields based on schema -->
			{#if selectedTool.inputSchema.properties && Object.keys(selectedTool.inputSchema.properties).length > 0}
				<div class="space-y-3 mb-4">
					{#each Object.entries(selectedTool.inputSchema.properties || {}) as [key, prop]}
						<div>
							<label class="block text-xs font-medium mb-1">
								{key}
								{#if selectedTool.inputSchema.required?.includes(key)}
									<span class="text-red-500">*</span>
								{/if}
							</label>

							{#if prop.type === 'boolean'}
								<label class="flex items-center gap-2">
									<input
										type="checkbox"
										bind:checked={toolParams[key]}
										class="w-4 h-4 rounded border-gray-300"
									/>
									<span class="text-xs text-gray-500">{prop.description || ''}</span>
								</label>
							{:else if prop.type === 'number' || prop.type === 'integer'}
								<input
									type="number"
									bind:value={toolParams[key]}
									placeholder={prop.description || ''}
									class="w-full rounded px-3 py-2 text-sm border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-800"
								/>
							{:else}
								<input
									type="text"
									bind:value={toolParams[key]}
									placeholder={prop.description || ''}
									class="w-full rounded px-3 py-2 text-sm border border-gray-300 dark:border-gray-700 bg-white dark:bg-gray-800"
								/>
							{/if}

							{#if prop.description}
								<p class="text-xs text-gray-500 mt-1">{prop.description}</p>
							{/if}
						</div>
					{/each}
				</div>
			{:else}
				<p class="text-xs text-gray-500 mb-4">No parameters required.</p>
			{/if}

			<!-- Execute button -->
			<button
				on:click={executeTool}
				disabled={executing}
				class="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded disabled:opacity-50 disabled:cursor-not-allowed"
			>
				{executing ? '⏳ Executing...' : '▶️ Execute'}
			</button>

			<!-- Result Display -->
			{#if toolResult !== null}
				<div class="mt-4">
					<h4 class="text-xs font-medium mb-2">Result:</h4>
					<div class="p-3 bg-white dark:bg-gray-900 rounded border border-gray-300 dark:border-gray-700">
						<pre
							class="text-xs overflow-auto max-h-64">{JSON.stringify(toolResult, null, 2)}</pre>
					</div>
				</div>
			{/if}
		</div>
	{/if}
</div>
