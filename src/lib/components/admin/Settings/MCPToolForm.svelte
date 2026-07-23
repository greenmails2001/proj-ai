<script lang="ts">
	import { createEventDispatcher } from 'svelte';
  import type { BilingualText } from '$lib/i18n/vi-settings';
	import { toast } from 'svelte-sonner';

	export let tool: MCPToolConfig | null = null;
	export let isEdit = false;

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

	// Form state
	let formData = {
		name: tool?.name || '',
		type: tool?.type || 'custom',
		command: tool?.command || 'python3',
		args: tool?.args || [],
		env: tool?.env || {},
		active: tool?.active !== undefined ? tool.active : true
	};

	// Args input
	let currentArg = '';
	let editingArgIndex: number | null = null;

	// Env input
	let envKey = '';
	let envValue = '';
	let editingEnvKey: string | null = null;

	// Validation errors
	let errors: Record<string, string> = {};

	function validateForm(): boolean {
		errors = {};

		if (!formData.name.trim()) {
			errors.name = 'Tool name is required';
		}

		if (!formData.command.trim()) {
			errors.command = 'Command is required';
		}

		return Object.keys(errors).length === 0;
	}

	function addArg() {
		if (!currentArg.trim()) {
			toast.error('Argument cannot be empty');
			return;
		}

		if (editingArgIndex !== null) {
			formData.args[editingArgIndex] = currentArg.trim();
			editingArgIndex = null;
		} else {
			formData.args = [...formData.args, currentArg.trim()];
		}

		currentArg = '';
	}

	function editArg(index: number) {
		currentArg = formData.args[index];
		editingArgIndex = index;
	}

	function deleteArg(index: number) {
		formData.args = formData.args.filter((_, i) => i !== index);
	}

	function addEnvVar() {
		if (!envKey.trim()) {
			toast.error('Environment variable key cannot be empty');
			return;
		}

		if (!envValue.trim()) {
			toast.error('Environment variable value cannot be empty');
			return;
		}

		if (editingEnvKey !== null) {
			// Delete old key if editing
			delete formData.env[editingEnvKey];
			editingEnvKey = null;
		}

		formData.env = { ...formData.env, [envKey.trim()]: envValue.trim() };
		envKey = '';
		envValue = '';
	}

	function editEnvVar(key: string) {
		envKey = key;
		envValue = formData.env[key];
		editingEnvKey = key;
	}

	function deleteEnvVar(key: string) {
		const newEnv = { ...formData.env };
		delete newEnv[key];
		formData.env = newEnv;
	}

	function handleSubmit() {
		if (!validateForm()) {
			toast.error('Please fix validation errors');
			return;
		}

		const toolConfig: MCPToolConfig = {
			id: tool?.id || `mcp_${Date.now()}`,
			name: formData.name.trim(),
			type: formData.type as 'n8n' | 'ragflow' | 'custom',
			command: formData.command.trim(),
			args: formData.args,
			env: formData.env,
			active: formData.active
		};

		dispatch('submit', toolConfig);
	}

	function handleCancel() {
		dispatch('cancel');
	}

	// Load common templates
	function loadTemplate(type: 'n8n' | 'ragflow') {
		if (type === 'n8n') {
			formData.name = 'n8n-MCP';
			formData.type = 'n8n';
			formData.command = 'python3';
			formData.args = ['/u01/apps/n9/mcp-servers/n8n-mcp/server.py'];
			formData.env = {
				N8N_API_URL: 'https://webflow.hbcg.vn:7443',
				N8N_API_KEY: ''
			};
		} else if (type === 'ragflow') {
			formData.name = 'RAGFlow-MCP';
			formData.type = 'ragflow';
			formData.command = 'python3';
			formData.args = ['/u01/apps/n9/mcp-servers/ragflow-mcp/server.py'];
			formData.env = {
				RAGFLOW_API_URL: 'http://192.168.1.245:19080',
				RAGFLOW_API_KEY: ''
			};
		}
	}
</script>

<div class="bg-white dark:bg-gray-900 rounded-lg border border-gray-300 dark:border-gray-700 p-6">
	<div class="mb-4 flex items-center justify-between">
		<h2 class="text-xl font-semibold text-gray-900 dark:text-gray-100">
			{isEdit ? 'Edit' : 'Add'} MCP Tool
		</h2>

		{#if !isEdit}
			<div class="flex gap-2">
				<button
					type="button"
					on:click={() => loadTemplate('n8n')}
					class="px-2 py-1 text-xs bg-blue-100 dark:bg-blue-900/20 text-blue-800 dark:text-blue-400 rounded hover:bg-blue-200 dark:hover:bg-blue-900/40"
				>
					🔄 n8n Template
				</button>
				<button
					type="button"
					on:click={() => loadTemplate('ragflow')}
					class="px-2 py-1 text-xs bg-purple-100 dark:bg-purple-900/20 text-purple-800 dark:text-purple-400 rounded hover:bg-purple-200 dark:hover:bg-purple-900/40"
				>
					🤖 RAGFlow Template
				</button>
			</div>
		{/if}
	</div>

	<form on:submit|preventDefault={handleSubmit} class="space-y-4">
		<!-- Tool Name -->
		<div>
			<label class="block mb-1">
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
					Tool Name <span class="text-red-500">*</span>
				</span>
			</label>
			<input
				type="text"
				bind:value={formData.name}
				placeholder="Enter tool name..."
				class="w-full rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
					   border {errors.name
					? 'border-red-500'
					: 'border-gray-300 dark:border-gray-700'}
					   focus:ring-2 focus:ring-blue-500 focus:border-transparent"
			/>
			{#if errors.name}
				<p class="text-xs text-red-600 dark:text-red-400 mt-1">✗ {errors.name}</p>
			{/if}
		</div>

		<!-- Server Type -->
		<div>
			<label class="block mb-1">
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">Server Type</span>
			</label>
			<select
				bind:value={formData.type}
				class="w-full rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
					   border border-gray-300 dark:border-gray-700
					   focus:ring-2 focus:ring-blue-500 focus:border-transparent
					   cursor-pointer"
			>
				<option value="custom">Custom</option>
				<option value="n8n">n8n</option>
				<option value="ragflow">RAGFlow</option>
			</select>
		</div>

		<!-- Command -->
		<div>
			<label class="block mb-1">
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
					Command <span class="text-red-500">*</span>
				</span>
			</label>
			<input
				type="text"
				bind:value={formData.command}
				placeholder="e.g., python3, node, /usr/bin/python"
				class="w-full rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
					   border {errors.command
					? 'border-red-500'
					: 'border-gray-300 dark:border-gray-700'}
					   focus:ring-2 focus:ring-blue-500 focus:border-transparent"
			/>
			{#if errors.command}
				<p class="text-xs text-red-600 dark:text-red-400 mt-1">✗ {errors.command}</p>
			{/if}
		</div>

		<!-- Arguments -->
		<div>
			<label class="block mb-1">
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">Arguments</span>
			</label>

			<div class="flex gap-2 mb-2">
				<input
					type="text"
					bind:value={currentArg}
					placeholder="Enter argument path..."
					on:keydown={(e) => e.key === 'Enter' && (e.preventDefault(), addArg())}
					class="flex-1 rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
						   border border-gray-300 dark:border-gray-700
						   focus:ring-2 focus:ring-blue-500 focus:border-transparent"
				/>
				<button
					type="button"
					on:click={addArg}
					class="px-4 py-2 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg"
				>
					{editingArgIndex !== null ? '✓ Update' : '+ Add'}
				</button>
			</div>

			{#if formData.args.length > 0}
				<div class="space-y-1">
					{#each formData.args as arg, index}
						<div
							class="flex items-center gap-2 p-2 bg-gray-50 dark:bg-gray-850 rounded border border-gray-200 dark:border-gray-700"
						>
							<code class="flex-1 text-xs text-gray-800 dark:text-gray-200 break-all">
								{arg}
							</code>
							<button
								type="button"
								on:click={() => editArg(index)}
								class="px-2 py-1 text-xs text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded"
							>
								✏️
							</button>
							<button
								type="button"
								on:click={() => deleteArg(index)}
								class="px-2 py-1 text-xs text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 rounded"
							>
								🗑️
							</button>
						</div>
					{/each}
				</div>
			{/if}
		</div>

		<!-- Environment Variables -->
		<div>
			<label class="block mb-1">
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
					Environment Variables
				</span>
			</label>

			<div class="grid grid-cols-2 gap-2 mb-2">
				<input
					type="text"
					bind:value={envKey}
					placeholder="Variable name (e.g., API_KEY)"
					on:keydown={(e) => e.key === 'Enter' && (e.preventDefault(), addEnvVar())}
					class="rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
						   border border-gray-300 dark:border-gray-700
						   focus:ring-2 focus:ring-blue-500 focus:border-transparent"
				/>
				<div class="flex gap-2">
					<input
						type="text"
						bind:value={envValue}
						placeholder="Value"
						on:keydown={(e) => e.key === 'Enter' && (e.preventDefault(), addEnvVar())}
						class="flex-1 rounded-lg px-4 py-2 text-sm bg-gray-50 dark:bg-gray-900
							   border border-gray-300 dark:border-gray-700
							   focus:ring-2 focus:ring-blue-500 focus:border-transparent"
					/>
					<button
						type="button"
						on:click={addEnvVar}
						class="px-4 py-2 text-sm font-medium text-white bg-green-600 hover:bg-green-700 rounded-lg"
					>
						{editingEnvKey !== null ? '✓' : '+'}
					</button>
				</div>
			</div>

			{#if Object.keys(formData.env).length > 0}
				<div class="space-y-1">
					{#each Object.entries(formData.env) as [key, value]}
						<div
							class="flex items-center gap-2 p-2 bg-gray-50 dark:bg-gray-850 rounded border border-gray-200 dark:border-gray-700"
						>
							<div class="flex-1">
								<div class="text-xs font-medium text-gray-700 dark:text-gray-300">
									{key}
								</div>
								<code
									class="text-xs text-gray-600 dark:text-gray-400 break-all"
									title={value}
								>
									{value.length > 50 ? value.substring(0, 50) + '...' : value}
								</code>
							</div>
							<button
								type="button"
								on:click={() => editEnvVar(key)}
								class="px-2 py-1 text-xs text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded"
							>
								✏️
							</button>
							<button
								type="button"
								on:click={() => deleteEnvVar(key)}
								class="px-2 py-1 text-xs text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 rounded"
							>
								🗑️
							</button>
						</div>
					{/each}
				</div>
			{/if}
		</div>

		<!-- Active Toggle -->
		<div>
			<label class="flex items-center gap-2 cursor-pointer">
				<input
					type="checkbox"
					bind:checked={formData.active}
					class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-2 focus:ring-blue-500"
				/>
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
					Activate tool immediately
				</span>
			</label>
		</div>

		<!-- Actions -->
		<div class="flex gap-2 justify-end pt-4 border-t border-gray-200 dark:border-gray-700">
			<button
				type="button"
				on:click={handleCancel}
				class="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300
					   bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700
					   rounded-lg transition-colors"
			>
				Cancel
			</button>
			<button
				type="submit"
				class="px-4 py-2 text-sm font-medium text-white
					   bg-blue-600 hover:bg-blue-700 active:bg-blue-800
					   rounded-lg transition-colors
					   focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
			>
				{isEdit ? '💾 Save Changes' : '+ Add Tool'}
			</button>
		</div>
	</form>
</div>
