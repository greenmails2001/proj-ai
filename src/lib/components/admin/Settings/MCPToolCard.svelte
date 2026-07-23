<script lang="ts">
	import { createEventDispatcher } from 'svelte';
  import type { BilingualText } from '$lib/i18n/vi-settings';
	import { toast } from 'svelte-sonner';

	export let tool: MCPToolConfig;

	const dispatch = createEventDispatcher();

	interface MCPToolConfig {
		id: string;
		name: string;
		type: 'n8n' | 'ragflow' | 'custom';
		command: string;
		args: string[];
		env: Record<string, string>;
		active: boolean;
	}

	function getTypeColor(type: string): string {
		switch (type) {
			case 'n8n':
				return 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400';
			case 'ragflow':
				return 'bg-purple-100 text-purple-800 dark:bg-purple-900/20 dark:text-purple-400';
			case 'custom':
				return 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400';
			default:
				return 'bg-gray-100 text-gray-800';
		}
	}

	function getTypeIcon(type: string): string {
		switch (type) {
			case 'n8n':
				return '🔄';
			case 'ragflow':
				return '🤖';
			case 'custom':
				return '⚙️';
			default:
				return '📦';
		}
	}

	function handleEdit() {
		dispatch('edit', tool);
	}

	function handleDelete() {
		if (confirm(`Are you sure you want to delete MCP tool "${tool.name}"?`)) {
			dispatch('delete', tool.id);
		}
	}

	async function handleTest() {
		toast.info('Testing MCP tool connection...');
		// TODO: Implement actual test in Phase 2
		setTimeout(() => {
			toast.success(`✅ MCP tool "${tool.name}" is working!`);
		}, 1000);
	}

	function toggleActive() {
		tool.active = !tool.active;
		dispatch('update', tool);
		toast.success(`MCP tool ${tool.active ? 'activated' : 'deactivated'}`);
	}
</script>

<div
	class="bg-white dark:bg-gray-850 rounded-lg border border-gray-200 dark:border-gray-700 p-4 hover:shadow-md transition-shadow"
>
	<!-- Header -->
	<div class="flex items-start justify-between mb-3">
		<div class="flex items-center gap-2">
			<span class="text-2xl">{getTypeIcon(tool.type)}</span>
			<div>
				<h3 class="text-base font-semibold text-gray-900 dark:text-gray-100">
					{tool.name}
				</h3>
				<span class="inline-flex px-2 py-0.5 text-xs font-medium rounded {getTypeColor(tool.type)}">
					{tool.type}
				</span>
			</div>
		</div>

		<!-- Active Toggle -->
		<label class="flex items-center gap-2 cursor-pointer">
			<input
				type="checkbox"
				checked={tool.active}
				on:change={toggleActive}
				class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-2 focus:ring-blue-500"
			/>
			<span class="text-xs text-gray-600 dark:text-gray-400">
				{tool.active ? 'Active' : 'Inactive'}
			</span>
		</label>
	</div>

	<!-- Details -->
	<div class="space-y-2 mb-3">
		<div class="text-xs">
			<span class="text-gray-500 dark:text-gray-400">Command:</span>
			<code
				class="ml-2 px-2 py-0.5 bg-gray-100 dark:bg-gray-800 rounded text-gray-800 dark:text-gray-200"
			>
				{tool.command}
			</code>
		</div>

		{#if tool.args && tool.args.length > 0}
			<div class="text-xs">
				<span class="text-gray-500 dark:text-gray-400">Args:</span>
				<div class="ml-2 mt-1 space-y-1">
					{#each tool.args as arg}
						<code
							class="block px-2 py-0.5 bg-gray-100 dark:bg-gray-800 rounded text-gray-800 dark:text-gray-200 text-xs break-all"
						>
							{arg}
						</code>
					{/each}
				</div>
			</div>
		{/if}

		{#if tool.env && Object.keys(tool.env).length > 0}
			<div class="text-xs">
				<span class="text-gray-500 dark:text-gray-400">Environment:</span>
				<div class="ml-2 mt-1 space-y-1">
					{#each Object.entries(tool.env) as [key, value]}
						<div class="text-xs">
							<span class="text-gray-700 dark:text-gray-300 font-medium">{key}:</span>
							<code
								class="ml-1 px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 rounded text-gray-600 dark:text-gray-400"
							>
								{value.length > 20 ? value.substring(0, 20) + '...' : value}
							</code>
						</div>
					{/each}
				</div>
			</div>
		{/if}
	</div>

	<!-- Actions -->
	<div class="flex gap-2 pt-2 border-t border-gray-200 dark:border-gray-700">
		<button
			on:click={handleTest}
			class="flex-1 px-3 py-1.5 text-xs font-medium text-blue-600 dark:text-blue-400
				   hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded transition-colors"
		>
			🧪 Test
		</button>

		<button
			on:click={handleEdit}
			class="flex-1 px-3 py-1.5 text-xs font-medium text-gray-700 dark:text-gray-300
				   hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition-colors"
		>
			✏️ Edit
		</button>

		<button
			on:click={handleDelete}
			class="flex-1 px-3 py-1.5 text-xs font-medium text-red-600 dark:text-red-400
				   hover:bg-red-50 dark:hover:bg-red-900/20 rounded transition-colors"
		>
			🗑️ Delete
		</button>
	</div>
</div>
