<script lang="ts">
	/**
	 * HBCG Settings - Admin GUI for HBCG LLM Configuration
	 * Following Open WebUI Admin theme standards
	 *
	 * Features:
	 * - Multi-provider LLM selection (OpenAI, Anthropic, Ollama, Groq, Azure)
	 * - Pattern-specific model recommendations
	 * - Priority-based model selection
	 * - API key configuration
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';

	const i18n = getContext('i18n');

	export let saveHandler: Function = () => {};

	// API Base - goes through LangGraph server
	const LANGGRAPH_API = 'https://192.168.1.247:8100';

	// Tabs configuration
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

	// Provider settings
	let providers = {
		openai: {
			enabled: true,
			isDefault: true,
			apiKey: '',
			apiKeySet: false,
			models: ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo']
		},
		anthropic: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			models: ['claude-3-5-sonnet-latest', 'claude-3-5-haiku-latest', 'claude-3-opus-latest']
		},
		ollama: {
			enabled: false,
			isDefault: false,
			baseUrl: 'http://ollama:11434',
			models: ['qwen2.5:14b', 'llama3.1:8b', 'mistral:7b']
		},
		groq: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			models: ['llama-3.3-70b-versatile', 'mixtral-8x7b-32768']
		},
		azure: {
			enabled: false,
			isDefault: false,
			apiKey: '',
			apiKeySet: false,
			endpoint: '',
			deploymentName: '',
			models: ['gpt-4o', 'gpt-4o-mini']
		}
	};

	// Default model selection
	let defaultModel = 'gpt-4o-mini';
	let defaultProvider = 'openai';

	// Pattern-specific models
	let patternModels = {
		'04_reflection': 'gpt-4o',
		'17_reasoning': 'gpt-4o',
		'06_planning': 'gpt-4o-mini',
		'19_evaluation': 'gpt-4o-mini',
		'20_resource_allocation': 'gpt-4o-mini',
		'05_tool_use': 'gpt-4o-mini',
		'default': 'gpt-4o-mini'
	};

	// Priority rules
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

	async function loadSettings() {
		isLoading = true;
		try {
			// Load from localStorage first
			const saved = localStorage.getItem('hbcg_settings');
			if (saved) {
				const parsed = JSON.parse(saved);
				if (parsed.providers) {
					// Merge saved providers with defaults (preserve structure)
					Object.keys(parsed.providers).forEach(key => {
						if (providers[key]) {
							providers[key] = { ...providers[key], ...parsed.providers[key] };
						}
					});
				}
				if (parsed.defaultModel) defaultModel = parsed.defaultModel;
				if (parsed.defaultProvider) defaultProvider = parsed.defaultProvider;
				if (parsed.patternModels) patternModels = { ...patternModels, ...parsed.patternModels };
				if (parsed.priorityRules) priorityRules = { ...priorityRules, ...parsed.priorityRules };
			}

			// Try to load from server
			try {
				const response = await fetch(`${LANGGRAPH_API}/hbcg/settings`, {
					method: 'GET',
					headers: { 'Content-Type': 'application/json' }
				});
				if (response.ok) {
					const serverData = await response.json();
					// Merge server settings if available
					if (serverData.default_model) defaultModel = serverData.default_model;
					if (serverData.default_provider) defaultProvider = serverData.default_provider;
				}
			} catch (e) {
				console.log('Server settings not available, using local');
			}
		} catch (e: any) {
			console.error('Failed to load settings:', e);
		} finally {
			isLoading = false;
		}
	}

	async function saveSettings() {
		isSaving = true;
		try {
			const settings = {
				providers,
				defaultModel,
				defaultProvider,
				patternModels,
				priorityRules,
				updatedAt: new Date().toISOString()
			};

			// Save to localStorage
			localStorage.setItem('hbcg_settings', JSON.stringify(settings));

			// Try to save to server
			try {
				await fetch(`${LANGGRAPH_API}/hbcg/settings`, {
					method: 'POST',
					headers: { 'Content-Type': 'application/json' },
					body: JSON.stringify(settings)
				});
			} catch (e) {
				console.log('Server save not available');
			}

			toast.success($i18n.t('HBCG settings saved successfully!'));
			saveHandler();
		} catch (e: any) {
			toast.error(`Failed to save: ${e.message}`);
		} finally {
			isSaving = false;
		}
	}

	function setDefaultProvider(provider: string) {
		Object.keys(providers).forEach(p => {
			providers[p].isDefault = (p === provider);
		});
		defaultProvider = provider;

		// Set default model from this provider
		if (providers[provider].models.length > 0) {
			defaultModel = providers[provider].models[0];
		}
	}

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
						configurable: {
							thread_id: `test-${Date.now()}`
						}
					}
				})
			});

			if (response.ok) {
				const data = await response.json();
				testResult = data.output?.final_response || JSON.stringify(data, null, 2);
				toast.success('LLM test completed!');
			} else {
				const errorText = await response.text();
				testResult = `Error: ${response.status} - ${errorText}`;
				toast.error('LLM test failed');
			}
		} catch (e: any) {
			testResult = `Connection error: ${e.message}`;
			toast.error('Failed to connect to LangGraph server');
		} finally {
			isTesting = false;
		}
	}

	function getTabIcon(icon: string) {
		switch (icon) {
			case 'cloud': return 'M21.721 12.752a9.711 9.711 0 0 0-.945-5.003...';
			case 'cpu': return 'M8 16.25a.75.75 0 0 1 .75-.75h2.5a.75.75 0...';
			case 'pattern': return 'M3 6a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v12a3...';
			case 'sort': return 'M2.5 3.5a.5.5 0 0 1 .5-.5h4a.5.5 0 0 1 0 1H...';
			case 'flask': return 'M5.25 4.5A2.25 2.25 0 0 1 7.5 2.25h1.5a2...';
			default: return '';
		}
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
			</div>
			<div class="text-xs text-gray-500 dark:text-gray-400">
				Configure LLM providers, models, and pattern-specific settings for HBCG workflow orchestration.
			</div>
		</div>

		<hr class="border-gray-100 dark:border-gray-800" />

		<!-- Layout: Tabs on left, Content on right -->
		<div class="flex flex-row gap-4 min-h-[500px]">
			<!-- Left sidebar tabs -->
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

			<!-- Right content area -->
			<div class="flex-1 overflow-y-auto">
				{#if isLoading}
					<div class="flex items-center justify-center h-40">
						<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
					</div>
				{:else if activeTab === 'providers'}
					<!-- Tab 1: LLM Providers -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Configure LLM Providers</div>

						<!-- OpenAI -->
						<div class="p-4 border rounded-lg dark:border-gray-700 {providers.openai.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
							<div class="flex items-center justify-between mb-3">
								<div class="flex items-center gap-2">
									<input type="checkbox" bind:checked={providers.openai.enabled} class="w-4 h-4" />
									<span class="font-medium">OpenAI</span>
									{#if providers.openai.isDefault}
										<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
									{/if}
								</div>
								<button
									type="button"
									class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
									on:click={() => setDefaultProvider('openai')}
								>
									Set as Default
								</button>
							</div>
							{#if providers.openai.enabled}
								<div class="space-y-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">API Key</label>
										<input
											type="password"
											placeholder="sk-..."
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.openai.apiKey}
										/>
									</div>
									<div class="text-xs text-gray-500">
										Models: {providers.openai.models.join(', ')}
									</div>
								</div>
							{/if}
						</div>

						<!-- Anthropic -->
						<div class="p-4 border rounded-lg dark:border-gray-700 {providers.anthropic.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
							<div class="flex items-center justify-between mb-3">
								<div class="flex items-center gap-2">
									<input type="checkbox" bind:checked={providers.anthropic.enabled} class="w-4 h-4" />
									<span class="font-medium">Anthropic (Claude)</span>
									{#if providers.anthropic.isDefault}
										<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
									{/if}
								</div>
								<button
									type="button"
									class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
									on:click={() => setDefaultProvider('anthropic')}
								>
									Set as Default
								</button>
							</div>
							{#if providers.anthropic.enabled}
								<div class="space-y-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">API Key</label>
										<input
											type="password"
											placeholder="sk-ant-..."
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.anthropic.apiKey}
										/>
									</div>
									<div class="text-xs text-gray-500">
										Models: {providers.anthropic.models.join(', ')}
									</div>
								</div>
							{/if}
						</div>

						<!-- Ollama -->
						<div class="p-4 border rounded-lg dark:border-gray-700 {providers.ollama.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
							<div class="flex items-center justify-between mb-3">
								<div class="flex items-center gap-2">
									<input type="checkbox" bind:checked={providers.ollama.enabled} class="w-4 h-4" />
									<span class="font-medium">Ollama (Local)</span>
									{#if providers.ollama.isDefault}
										<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
									{/if}
								</div>
								<button
									type="button"
									class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
									on:click={() => setDefaultProvider('ollama')}
								>
									Set as Default
								</button>
							</div>
							{#if providers.ollama.enabled}
								<div class="space-y-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">Base URL</label>
										<input
											type="text"
											placeholder="http://ollama:11434"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.ollama.baseUrl}
										/>
									</div>
									<div class="text-xs text-gray-500">
										Models: {providers.ollama.models.join(', ')}
									</div>
								</div>
							{/if}
						</div>

						<!-- Groq -->
						<div class="p-4 border rounded-lg dark:border-gray-700 {providers.groq.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
							<div class="flex items-center justify-between mb-3">
								<div class="flex items-center gap-2">
									<input type="checkbox" bind:checked={providers.groq.enabled} class="w-4 h-4" />
									<span class="font-medium">Groq (Fast Inference)</span>
									{#if providers.groq.isDefault}
										<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
									{/if}
								</div>
								<button
									type="button"
									class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
									on:click={() => setDefaultProvider('groq')}
								>
									Set as Default
								</button>
							</div>
							{#if providers.groq.enabled}
								<div class="space-y-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">API Key</label>
										<input
											type="password"
											placeholder="gsk_..."
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.groq.apiKey}
										/>
									</div>
									<div class="text-xs text-gray-500">
										Models: {providers.groq.models.join(', ')}
									</div>
								</div>
							{/if}
						</div>

						<!-- Azure OpenAI -->
						<div class="p-4 border rounded-lg dark:border-gray-700 {providers.azure.isDefault ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20' : ''}">
							<div class="flex items-center justify-between mb-3">
								<div class="flex items-center gap-2">
									<input type="checkbox" bind:checked={providers.azure.enabled} class="w-4 h-4" />
									<span class="font-medium">Azure OpenAI</span>
									{#if providers.azure.isDefault}
										<span class="px-2 py-0.5 text-xs bg-blue-500 text-white rounded">DEFAULT</span>
									{/if}
								</div>
								<button
									type="button"
									class="px-2 py-1 text-xs bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
									on:click={() => setDefaultProvider('azure')}
								>
									Set as Default
								</button>
							</div>
							{#if providers.azure.enabled}
								<div class="space-y-2">
									<div>
										<label class="block text-xs text-gray-500 mb-1">API Key</label>
										<input
											type="password"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.azure.apiKey}
										/>
									</div>
									<div>
										<label class="block text-xs text-gray-500 mb-1">Endpoint</label>
										<input
											type="text"
											placeholder="https://your-resource.openai.azure.com"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.azure.endpoint}
										/>
									</div>
									<div>
										<label class="block text-xs text-gray-500 mb-1">Deployment Name</label>
										<input
											type="text"
											placeholder="gpt-4o-deployment"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={providers.azure.deploymentName}
										/>
									</div>
								</div>
							{/if}
						</div>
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
									if (p && p.models.length > 0) {
										defaultModel = p.models[0];
									}
								}}
							>
								{#each Object.entries(providers) as [key, provider]}
									{#if provider.enabled}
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
							>
								{#each providers[defaultProvider]?.models || [] as model}
									<option value={model}>{model}</option>
								{/each}
							</select>
						</div>

						<div class="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
							<div class="text-sm font-medium text-blue-700 dark:text-blue-300 mb-2">Current Configuration</div>
							<div class="text-sm">
								<span class="text-gray-600 dark:text-gray-400">Provider:</span>
								<span class="font-mono ml-2">{defaultProvider}</span>
							</div>
							<div class="text-sm">
								<span class="text-gray-600 dark:text-gray-400">Model:</span>
								<span class="font-mono ml-2">{defaultModel}</span>
							</div>
						</div>
					</div>

				{:else if activeTab === 'patterns'}
					<!-- Tab 3: Pattern Configuration -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Pattern-Specific Model Assignment</div>
						<div class="text-xs text-gray-500 mb-4">
							Assign specific models to each agentic pattern for optimal performance.
						</div>

						{#each Object.entries(patternModels) as [pattern, model]}
							<div class="flex items-center gap-4 p-3 border rounded-lg dark:border-gray-700">
								<div class="flex-1">
									<span class="font-mono text-sm">{pattern}</span>
								</div>
								<select
									class="px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm min-w-[200px]"
									bind:value={patternModels[pattern]}
								>
									{#each availableModels as m}
										<option value={m}>{m}</option>
									{/each}
								</select>
							</div>
						{/each}

						<button
							type="button"
							class="px-4 py-2 text-sm text-blue-600 dark:text-blue-400 border border-blue-300 dark:border-blue-700 rounded-lg hover:bg-blue-50 dark:hover:bg-blue-900/20"
							on:click={() => {
								// Reset to defaults
								patternModels = {
									'04_reflection': 'gpt-4o',
									'17_reasoning': 'gpt-4o',
									'06_planning': 'gpt-4o-mini',
									'19_evaluation': 'gpt-4o-mini',
									'20_resource_allocation': 'gpt-4o-mini',
									'05_tool_use': 'gpt-4o-mini',
									'default': 'gpt-4o-mini'
								};
								toast.success('Reset to default pattern models');
							}}
						>
							Reset to Defaults
						</button>
					</div>

				{:else if activeTab === 'priority'}
					<!-- Tab 4: Priority Rules -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Priority-Based Model Selection</div>
						<div class="text-xs text-gray-500 mb-4">
							Configure model selection based on task priority level.
						</div>

						{#each Object.entries(priorityRules) as [priority, config]}
							<div class="p-4 border rounded-lg dark:border-gray-700">
								<div class="flex items-center gap-2 mb-3">
									<span class="w-20 text-sm font-medium capitalize
										{priority === 'critical' ? 'text-red-600' :
										 priority === 'high' ? 'text-orange-600' :
										 priority === 'medium' ? 'text-yellow-600' : 'text-green-600'}">
										{priority}
									</span>
								</div>
								<div class="grid grid-cols-2 gap-4">
									<div>
										<label class="block text-xs text-gray-500 mb-1">Model</label>
										<select
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={priorityRules[priority].model}
										>
											{#each availableModels as m}
												<option value={m}>{m}</option>
											{/each}
										</select>
									</div>
									<div>
										<label class="block text-xs text-gray-500 mb-1">Timeout (seconds)</label>
										<input
											type="number"
											min="10"
											max="300"
											class="w-full px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm"
											bind:value={priorityRules[priority].timeout}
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
									<span class="animate-spin">&#x21bb;</span>
									Testing...
								</span>
							{:else}
								Run Test
							{/if}
						</button>

						{#if testResult}
							<div class="p-4 border rounded-lg dark:border-gray-700 bg-gray-50 dark:bg-gray-800">
								<div class="text-xs text-gray-500 mb-2">Test Result</div>
								<pre class="whitespace-pre-wrap text-sm overflow-auto max-h-[300px]">{testResult}</pre>
							</div>
						{/if}
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- Footer with Save button -->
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
