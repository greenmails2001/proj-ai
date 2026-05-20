<script lang="ts">
	/**
	 * HBCG Settings - Admin GUI for HBCG LLM Configuration
	 *
	 * Features:
	 * - Multi-provider LLM selection (OpenAI, Anthropic, Ollama, Groq, Azure)
	 * - Pattern-specific model configuration
	 * - Auto-save to database on change (debounced)
	 * - Only verify provider API when Test button clicked
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { getHbcgConfig, setHbcgConfig } from '$lib/apis/configs';

	const i18n = getContext('i18n');

	export let saveHandler: Function = () => {};

	// Get token from context
	let token = '';
	const userStore = getContext('user');
	$: if ($userStore) token = $userStore.token;

	// LangGraph API for testing only
	const LANGGRAPH_API = 'https://192.168.1.247:8100';

	// Tabs
	const tabs = [
		{ id: 'providers', label: '1. LLM Providers', icon: 'cloud' },
		{ id: 'models', label: '2. Model Selection', icon: 'cpu' },
		{ id: 'patterns', label: '3. Pattern Config', icon: 'pattern' },
		{ id: 'priority', label: '4. Priority Rules', icon: 'sort' },
		{ id: 'testing', label: '5. Testing', icon: 'flask' },
	];

	let activeTab = 'providers';
	let isLoading = false;
	let isSaving = false;
	let saveTimeout: ReturnType<typeof setTimeout> | null = null;

	// Provider settings with full model lists
	let providers = {
		openai: {
			enabled: true,
			isDefault: true,
			apiKey: '',
			apiKeySet: false,
			models: [
				'gpt-4o', 'gpt-4o-mini', 'gpt-4o-2024-11-20', 'gpt-4o-audio-preview',
				'gpt-4-turbo', 'gpt-4-turbo-preview', 'gpt-4', 'gpt-4-0125-preview',
				'o1', 'o1-mini', 'o1-preview', 'o3-mini',
				'gpt-3.5-turbo', 'gpt-3.5-turbo-0125'
			]
		},
		anthropic: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			models: [
				'claude-3-5-sonnet-latest', 'claude-3-5-sonnet-20241022',
				'claude-3-5-haiku-latest', 'claude-3-5-haiku-20241022',
				'claude-3-opus-latest', 'claude-3-opus-20240229',
				'claude-3-sonnet-20240229', 'claude-3-haiku-20240307'
			]
		},
		ollama: {
			enabled: false,
			isDefault: false,
			baseUrl: 'http://ollama:11434',
			models: [
				'qwen2.5:72b', 'qwen2.5:32b', 'qwen2.5:14b', 'qwen2.5:7b',
				'qwen2.5-coder:32b', 'qwen2.5-coder:14b',
				'llama3.3:70b', 'llama3.2:90b', 'llama3.1:70b', 'llama3.1:8b',
				'deepseek-r1:70b', 'deepseek-r1:32b', 'deepseek-r1:14b', 'deepseek-coder-v2:16b',
				'mistral:7b', 'mixtral:8x7b', 'codellama:34b', 'phi3:14b'
			]
		},
		groq: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			models: [
				'llama-3.3-70b-versatile', 'llama-3.1-70b-versatile',
				'llama-3.1-8b-instant', 'mixtral-8x7b-32768',
				'gemma2-9b-it', 'llama-guard-3-8b'
			]
		},
		azure: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			endpoint: '',
			deploymentName: '',
			models: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-4', 'gpt-35-turbo']
		}
	};

	let defaultModel = 'gpt-4o-mini';
	let defaultProvider = 'openai';

	let patternModels = {
		'04_reflection': 'gpt-4o',
		'17_reasoning': 'gpt-4o',
		'06_planning': 'gpt-4o-mini',
		'19_evaluation': 'gpt-4o-mini',
		'20_resource_allocation': 'gpt-4o-mini',
		'05_tool_use': 'gpt-4o-mini',
		'default': 'gpt-4o-mini'
	};

	let priorityRules = {
		critical: { model: 'gpt-4o', timeout: 60 },
		high: { model: 'gpt-4o-mini', timeout: 45 },
		medium: { model: 'gpt-4o-mini', timeout: 30 },
		low: { model: 'gpt-4o-mini', timeout: 20 }
	};

	// Testing state
	let testQuery = 'Explain the concept of recursion in programming';
	let testResult = '';
	let isTesting = false;

	// Available models for dropdowns
	$: availableModels = getAvailableModels();

	function getAvailableModels(): string[] {
		let models: string[] = [];
		if (providers.openai.enabled) models = [...models, ...providers.openai.models];
		if (providers.anthropic.enabled) models = [...models, ...providers.anthropic.models];
		if (providers.ollama.enabled) models = [...models, ...providers.ollama.models];
		if (providers.groq.enabled) models = [...models, ...providers.groq.models];
		if (providers.azure.enabled) models = [...models, ...providers.azure.models];
		return models;
	}

	onMount(async () => {
		await loadSettings();
	});

	// Load settings from database
	async function loadSettings() {
		if (!token) return;
		isLoading = true;
		try {
			const config = await getHbcgConfig(token);
			if (config) {
				if (config.providers) {
					Object.keys(config.providers).forEach(key => {
						if (providers[key]) {
							// Preserve default models list, merge other settings
							const defaultModels = providers[key].models;
							providers[key] = { ...providers[key], ...config.providers[key] };
							// Restore models list if empty
							if (!config.providers[key].models || config.providers[key].models.length === 0) {
								providers[key].models = defaultModels;
							}
							// Restore apiKey if saved
							if (config.providers[key].apiKey) {
								providers[key].apiKey = config.providers[key].apiKey;
							}
						}
					});
				}
				if (config.defaultModel) defaultModel = config.defaultModel;
				if (config.defaultProvider) defaultProvider = config.defaultProvider;
				if (config.patternModels) patternModels = { ...patternModels, ...config.patternModels };
				if (config.priorityRules) priorityRules = { ...priorityRules, ...config.priorityRules };
			}
		} catch (e: any) {
			console.error('Failed to load HBCG settings:', e);
		} finally {
			isLoading = false;
		}
	}

	// Auto-save to database (debounced 500ms)
	function autoSave() {
		if (saveTimeout) clearTimeout(saveTimeout);
		saveTimeout = setTimeout(async () => {
			await saveToDatabase();
		}, 500);
	}

	// Save to database only (no API verification)
	async function saveToDatabase() {
		if (!token) return;
		isSaving = true;
		try {
			const config = {
				providers: Object.fromEntries(
					Object.entries(providers).map(([k, v]) => [k, {
						enabled: v.enabled,
						isDefault: v.isDefault,
						apiKey: v.apiKey || '',  // Save API key to DB
						baseUrl: v.baseUrl,
						endpoint: v.endpoint,
						deploymentName: v.deploymentName
					}])
				),
				defaultModel,
				defaultProvider,
				patternModels,
				priorityRules
			};
			await setHbcgConfig(token, config);
			toast.success('Settings saved', { duration: 1500 });
		} catch (e: any) {
			toast.error(`Save failed: ${e}`);
		} finally {
			isSaving = false;
		}
	}

	// Manual save with full settings
	async function saveSettings() {
		await saveToDatabase();
		saveHandler();
	}

	function setDefaultProvider(provider: string) {
		Object.keys(providers).forEach(p => {
			providers[p].isDefault = (p === provider);
		});
		defaultProvider = provider;
		if (providers[provider].models.length > 0) {
			defaultModel = providers[provider].models[0];
		}
		autoSave();
	}

	// Test LLM - only called when user clicks Test button (Tab 5)
	async function testLLM() {
		isTesting = true;
		testResult = '';
		try {
			const response = await fetch(`${LANGGRAPH_API}/runs/invoke`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					input: {
						query: testQuery,
						pattern: 'hbcg',
						user_id: 'admin-test'
					},
					config: {
						configurable: { thread_id: `test-${Date.now()}` }
					}
				})
			});
			if (response.ok) {
				const data = await response.json();
				testResult = data.output?.final_response || JSON.stringify(data, null, 2);
				toast.success('LLM test completed!');
			} else {
				testResult = `Error: ${response.status} - ${await response.text()}`;
				toast.error('LLM test failed');
			}
		} catch (e: any) {
			testResult = `Connection error: ${e.message}`;
			toast.error('Failed to connect to LangGraph server');
		} finally {
			isTesting = false;
		}
	}

	// Reactive auto-save when values change
	$: if (defaultModel && defaultProvider && !isLoading) {
		// Trigger save only after initial load
	}
</script>

<form
	class="flex flex-col h-full justify-between space-y-3 text-sm"
	on:submit|preventDefault={saveSettings}
>
	<div class="space-y-3 overflow-y-scroll scrollbar-hidden h-full">
		<!-- Header -->
		<div>
			<div class="mb-2 text-sm font-medium flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="w-5 h-5 text-blue-500">
					<path fill-rule="evenodd" d="M14.615 1.595a.75.75 0 0 1 .359.852L12.982 9.75h7.268a.75.75 0 0 1 .548 1.262l-10.5 11.25a.75.75 0 0 1-1.272-.71l1.992-7.302H3.75a.75.75 0 0 1-.548-1.262l10.5-11.25a.75.75 0 0 1 .913-.143Z" clip-rule="evenodd" />
				</svg>
				HBCG Settings
				{#if isSaving}
					<span class="text-xs text-gray-400 animate-pulse">Saving...</span>
				{/if}
			</div>
			<div class="text-xs text-gray-500 dark:text-gray-400">
				Configure LLM providers and pattern-specific models. Changes auto-save to database.
			</div>
		</div>

		<hr class="border-gray-100 dark:border-gray-800" />

		<!-- Layout -->
		<div class="flex flex-row gap-4 min-h-[500px]">
			<!-- Tabs -->
			<div class="flex flex-col gap-1 min-w-[180px] border-r border-gray-200 dark:border-gray-700 pr-4">
				{#each tabs as tab}
					<button
						type="button"
						class="px-3 py-2 text-left rounded-lg transition-colors flex items-center gap-2
							{activeTab === tab.id
								? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 font-medium'
								: 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'}"
						on:click={() => activeTab = tab.id}
					>
						<span class="text-lg">{tab.label.split('.')[0]}.</span>
						<span class="text-sm">{tab.label.split('. ')[1]}</span>
					</button>
				{/each}
			</div>

			<!-- Content -->
			<div class="flex-1 overflow-y-auto">
				{#if isLoading}
					<div class="flex items-center justify-center h-40">
						<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
					</div>
				{:else if activeTab === 'providers'}
					<!-- Tab 1: Providers -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Configure LLM Providers</div>

						{#each Object.entries(providers) as [key, provider]}
							<div class="p-4 border rounded-lg dark:border-gray-700 {provider.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
								<div class="flex items-center justify-between mb-3">
									<div class="flex items-center gap-2">
										<input
											type="checkbox"
											bind:checked={providers[key].enabled}
											on:change={autoSave}
											class="w-4 h-4"
										/>
										<span class="font-medium capitalize">{key === 'openai' ? 'OpenAI' : key === 'anthropic' ? 'Anthropic (Claude)' : key === 'ollama' ? 'Ollama (Local)' : key === 'groq' ? 'Groq (Fast)' : 'Azure OpenAI'}</span>
										{#if provider.isDefault}
											<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
										{/if}
									</div>
									<button
										type="button"
										class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300"
										on:click={() => setDefaultProvider(key)}
									>
										Set as Default
									</button>
								</div>
								{#if provider.enabled}
									<div class="space-y-2">
										{#if key !== 'ollama'}
											<div>
												<label class="block text-xs text-gray-500 mb-1">API Key</label>
												<input
													type="password"
													placeholder={key === 'openai' ? 'sk-...' : key === 'anthropic' ? 'sk-ant-...' : key === 'groq' ? 'gsk_...' : ''}
													class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
													bind:value={providers[key].apiKey}
												/>
											</div>
										{/if}
										{#if key === 'ollama'}
											<div>
												<label class="block text-xs text-gray-500 mb-1">Base URL</label>
												<input
													type="text"
													class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
													bind:value={providers[key].baseUrl}
													on:change={autoSave}
												/>
											</div>
										{/if}
										{#if key === 'azure'}
											<div>
												<label class="block text-xs text-gray-500 mb-1">Endpoint</label>
												<input
													type="text"
													placeholder="https://your-resource.openai.azure.com"
													class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
													bind:value={providers[key].endpoint}
													on:change={autoSave}
												/>
											</div>
											<div>
												<label class="block text-xs text-gray-500 mb-1">Deployment Name</label>
												<input
													type="text"
													class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
													bind:value={providers[key].deploymentName}
													on:change={autoSave}
												/>
											</div>
										{/if}
										<div class="text-xs text-gray-500">
											Models: {provider.models.slice(0, 5).join(', ')}{provider.models.length > 5 ? ` (+${provider.models.length - 5} more)` : ''}
										</div>
									</div>
								{/if}
							</div>
						{/each}
					</div>

				{:else if activeTab === 'models'}
					<!-- Tab 2: Model Selection -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Default Model Configuration</div>

						<div class="p-4 border rounded-lg dark:border-gray-700">
							<label class="block text-xs text-gray-500 mb-2">Default Provider</label>
							<select
								class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
								bind:value={defaultProvider}
								on:change={() => {
									const p = providers[defaultProvider];
									if (p?.models.length > 0) defaultModel = p.models[0];
									autoSave();
								}}
							>
								{#each Object.entries(providers) as [key, p]}
									{#if p.enabled}
										<option value={key}>{key.charAt(0).toUpperCase() + key.slice(1)}</option>
									{/if}
								{/each}
							</select>
						</div>

						<div class="p-4 border rounded-lg dark:border-gray-700">
							<label class="block text-xs text-gray-500 mb-2">Default Model</label>
							<select
								class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
								bind:value={defaultModel}
								on:change={autoSave}
							>
								{#each providers[defaultProvider]?.models || [] as model}
									<option value={model}>{model}</option>
								{/each}
							</select>
						</div>

						<div class="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
							<div class="text-sm font-medium text-blue-700 dark:text-blue-300 mb-2">Current</div>
							<div class="text-sm font-mono">{defaultProvider} / {defaultModel}</div>
						</div>
					</div>

				{:else if activeTab === 'patterns'}
					<!-- Tab 3: Pattern Config -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Pattern-Specific Models</div>

						{#each Object.entries(patternModels) as [pattern, model]}
							<div class="flex items-center gap-4 p-3 border rounded-lg dark:border-gray-700">
								<div class="flex-1 font-mono text-sm">{pattern}</div>
								<select
									class="px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm min-w-[200px]"
									bind:value={patternModels[pattern]}
									on:change={autoSave}
								>
									{#each availableModels as m}
										<option value={m}>{m}</option>
									{/each}
								</select>
							</div>
						{/each}

						<button
							type="button"
							class="px-4 py-2 text-sm text-blue-600 border border-blue-300 rounded-lg hover:bg-blue-50"
							on:click={() => {
								patternModels = {
									'04_reflection': 'gpt-4o',
									'17_reasoning': 'gpt-4o',
									'06_planning': 'gpt-4o-mini',
									'19_evaluation': 'gpt-4o-mini',
									'20_resource_allocation': 'gpt-4o-mini',
									'05_tool_use': 'gpt-4o-mini',
									'default': 'gpt-4o-mini'
								};
								autoSave();
								toast.success('Reset to defaults');
							}}
						>
							Reset to Defaults
						</button>
					</div>

				{:else if activeTab === 'priority'}
					<!-- Tab 4: Priority Rules -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Priority-Based Model Selection</div>

						{#each Object.entries(priorityRules) as [priority, config]}
							<div class="p-4 border rounded-lg dark:border-gray-700">
								<span class="w-20 text-sm font-medium capitalize
									{priority === 'critical' ? 'text-red-600' :
									 priority === 'high' ? 'text-orange-600' :
									 priority === 'medium' ? 'text-yellow-600' : 'text-green-600'}">
									{priority}
								</span>
								<div class="grid grid-cols-2 gap-4 mt-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">Model</label>
										<select
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={priorityRules[priority].model}
											on:change={autoSave}
										>
											{#each availableModels as m}
												<option value={m}>{m}</option>
											{/each}
										</select>
									</div>
									<div>
										<label class="block text-xs text-gray-500 mb-1">Timeout (s)</label>
										<input
											type="number"
											min="10"
											max="300"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={priorityRules[priority].timeout}
											on:change={autoSave}
										/>
									</div>
								</div>
							</div>
						{/each}
					</div>

				{:else if activeTab === 'testing'}
					<!-- Tab 5: Testing -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Test LLM Configuration</div>
						<div class="text-xs text-gray-500 mb-2">
							This will call the LangGraph API to verify your configuration works.
						</div>

						<div class="p-4 border rounded-lg dark:border-gray-700">
							<label class="block text-xs text-gray-500 mb-2">Test Query</label>
							<textarea
								class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
								rows="3"
								bind:value={testQuery}
							></textarea>
						</div>

						<button
							type="button"
							class="px-4 py-2 text-sm bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
							disabled={isTesting}
							on:click={testLLM}
						>
							{#if isTesting}
								<span class="flex items-center gap-2">
									<span class="animate-spin">&#x21bb;</span> Testing...
								</span>
							{:else}
								Run Test
							{/if}
						</button>

						{#if testResult}
							<div class="p-4 border rounded-lg dark:border-gray-700 bg-gray-50 dark:bg-gray-800">
								<div class="text-xs text-gray-500 mb-2">Result</div>
								<pre class="whitespace-pre-wrap text-sm overflow-auto max-h-[300px]">{testResult}</pre>
							</div>
						{/if}
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- Footer -->
	<div class="flex justify-end pt-3 border-t dark:border-gray-800">
		<button
			type="submit"
			class="px-4 py-2 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
			disabled={isSaving}
		>
			{#if isSaving}
				<span class="animate-spin">&#x21bb;</span>
			{/if}
			{$i18n.t('Save Settings')}
		</button>
	</div>
</form>
