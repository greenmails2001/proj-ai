<script lang="ts">
	/**
	 * VannaModelSelector Component
	 * Allows users to select training model and see real-time cost estimates
	 */

	import { createEventDispatcher } from 'svelte';

	interface ModelOption {
		id: string;
		name: string;
		provider: 'openai' | 'anthropic' | 'ollama';
		costPerMillionInput: number;
		costPerMillionOutput: number;
		speed: 'fast' | 'medium' | 'slow';
		quality: 'high' | 'medium';
		recommended: boolean;
		description: string;
	}

	const models: ModelOption[] = [
		{
			id: 'gpt-4o-mini',
			name: 'GPT-4o Mini',
			provider: 'openai',
			costPerMillionInput: 0.15,
			costPerMillionOutput: 0.6,
			speed: 'fast',
			quality: 'high',
			recommended: true,
			description: 'Fast, affordable, excellent SQL generation'
		},
		{
			id: 'claude-3-5-sonnet-20241022',
			name: 'Claude 3.5 Sonnet',
			provider: 'anthropic',
			costPerMillionInput: 3.0,
			costPerMillionOutput: 15.0,
			speed: 'medium',
			quality: 'high',
			recommended: false,
			description: 'High quality, slower, more expensive'
		},
		{
			id: 'mistral:7b',
			name: 'Mistral 7B (Ollama)',
			provider: 'ollama',
			costPerMillionInput: 0.0,
			costPerMillionOutput: 0.0,
			speed: 'slow',
			quality: 'medium',
			recommended: false,
			description: 'Free, self-hosted, requires GPU'
		}
	];

	export let selectedModel: string = 'gpt-4o-mini';
	export let estimatedTokens: number = 368000;
	export let schemaCount: number = 1;

	const dispatch = createEventDispatcher();

	$: selectedModelData = models.find((m) => m.id === selectedModel);
	$: estimatedCost = calculateCost(estimatedTokens, selectedModelData);

	interface CostEstimate {
		inputTokens: number;
		outputTokens: number;
		inputCost: number;
		outputCost: number;
		total: number;
		vnd: number;
		duration: string;
	}

	function calculateCost(tokens: number, model: ModelOption | undefined): CostEstimate {
		if (!model) {
			return {
				inputTokens: 0,
				outputTokens: 0,
				inputCost: 0,
				outputCost: 0,
				total: 0,
				vnd: 0,
				duration: '0 min'
			};
		}

		const inputTokens = Math.round(tokens * 0.95);
		const outputTokens = Math.round(tokens * 0.05);

		const inputCost = (inputTokens / 1_000_000) * model.costPerMillionInput;
		const outputCost = (outputTokens / 1_000_000) * model.costPerMillionOutput;

		// Duration estimates based on model
		let duration = '5-7 min';
		if (model.speed === 'medium') duration = '8-12 min';
		if (model.speed === 'slow') duration = '20-30 min';

		return {
			inputTokens,
			outputTokens,
			inputCost,
			outputCost,
			total: inputCost + outputCost,
			vnd: (inputCost + outputCost) * 23500, // USD to VND
			duration
		};
	}

	function handleModelSelect(modelId: string) {
		selectedModel = modelId;
		dispatch('modelChange', { model: modelId });
	}

	function getSpeedColor(speed: string): string {
		if (speed === 'fast') return 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300';
		if (speed === 'medium')
			return 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300';
		return 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300';
	}

	function getSpeedIcon(speed: string): string {
		if (speed === 'fast') return '⚡';
		if (speed === 'medium') return '⏱️';
		return '🐢';
	}
</script>

<div
	class="model-selector bg-white dark:bg-gray-800 rounded-lg p-6 border border-gray-200 dark:border-gray-700 shadow-sm"
>
	<h3 class="text-lg font-semibold mb-4 text-gray-900 dark:text-white flex items-center gap-2">
		<span>🤖</span>
		Select Training Model
	</h3>

	<!-- Model Cards Grid -->
	<div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
		{#each models as model}
			<button
				on:click={() => handleModelSelect(model.id)}
				class="model-card p-4 rounded-lg border-2 transition-all text-left {selectedModel === model.id
					? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20 ring-2 ring-blue-300'
					: 'border-gray-200 dark:border-gray-700 hover:border-blue-300 hover:shadow-md'}"
			>
				<!-- Header -->
				<div class="flex items-start justify-between mb-2">
					<div>
						<h4 class="font-semibold text-gray-900 dark:text-white">{model.name}</h4>
						<p class="text-sm text-gray-500 dark:text-gray-400 capitalize">{model.provider}</p>
					</div>
					{#if model.recommended}
						<span
							class="px-2 py-1 text-xs bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300 rounded font-medium"
						>
							✅ Recommended
						</span>
					{/if}
				</div>

				<!-- Description -->
				<p class="text-sm text-gray-600 dark:text-gray-400 mb-3">{model.description}</p>

				<!-- Speed & Quality Indicators -->
				<div class="flex gap-2 mb-3">
					<span class="px-2 py-1 text-xs rounded {getSpeedColor(model.speed)}">
						{getSpeedIcon(model.speed)}
						{model.speed.charAt(0).toUpperCase() + model.speed.slice(1)}
					</span>
					<span
						class="px-2 py-1 text-xs rounded {model.quality === 'high'
							? 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300'
							: 'bg-gray-100 text-gray-700 dark:bg-gray-900 dark:text-gray-300'}"
					>
						{model.quality === 'high' ? '⭐ High' : '👍 Good'}
					</span>
				</div>

				<!-- Cost Display -->
				<div class="text-sm border-t border-gray-200 dark:border-gray-700 pt-3">
					{#if model.costPerMillionInput === 0}
						<p class="text-green-600 dark:text-green-400 font-semibold">
							💰 Free (Self-hosted)
						</p>
					{:else}
						<p class="text-gray-700 dark:text-gray-300 text-xs">
							<span class="font-semibold">${model.costPerMillionInput}</span> / 1M input
						</p>
						<p class="text-gray-700 dark:text-gray-300 text-xs">
							<span class="font-semibold">${model.costPerMillionOutput}</span> / 1M output
						</p>
					{/if}
				</div>
			</button>
		{/each}
	</div>

	<!-- Cost Estimate Panel -->
	{#if selectedModelData}
		<div
			class="cost-estimate bg-gradient-to-r from-blue-50 to-purple-50 dark:from-blue-900/20 dark:to-purple-900/20 rounded-lg p-4 border border-blue-200 dark:border-blue-800"
		>
			<h4 class="font-semibold text-gray-900 dark:text-white mb-3 flex items-center gap-2">
				<span>💰</span>
				Estimated Cost for Training
			</h4>

			<!-- Main Cost Display -->
			<div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
				<div class="stat-box">
					<p class="text-xs text-gray-500 dark:text-gray-400">Input Tokens</p>
					<p class="text-lg font-semibold text-gray-900 dark:text-white">
						{estimatedCost.inputTokens.toLocaleString()}
					</p>
					<p class="text-xs text-gray-500 dark:text-gray-400">~95%</p>
				</div>
				<div class="stat-box">
					<p class="text-xs text-gray-500 dark:text-gray-400">Output Tokens</p>
					<p class="text-lg font-semibold text-gray-900 dark:text-white">
						{estimatedCost.outputTokens.toLocaleString()}
					</p>
					<p class="text-xs text-gray-500 dark:text-gray-400">~5%</p>
				</div>
				<div class="stat-box">
					<p class="text-xs text-gray-500 dark:text-gray-400">Cost (USD)</p>
					<p class="text-lg font-semibold text-blue-600 dark:text-blue-400">
						${estimatedCost.total.toFixed(3)}
					</p>
					<p class="text-xs text-gray-500 dark:text-gray-400">{estimatedCost.duration}</p>
				</div>
				<div class="stat-box">
					<p class="text-xs text-gray-500 dark:text-gray-400">Cost (VND)</p>
					<p class="text-lg font-semibold text-purple-600 dark:text-purple-400">
						{Math.round(estimatedCost.vnd).toLocaleString()} đ
					</p>
					<p class="text-xs text-gray-500 dark:text-gray-400">~23,500 rate</p>
				</div>
			</div>

			<!-- Cost Breakdown -->
			<div class="flex gap-4 text-sm text-gray-600 dark:text-gray-400 mb-4">
				<div>
					Input:
					<span class="font-semibold text-gray-900 dark:text-white"
						>${estimatedCost.inputCost.toFixed(3)}</span
					>
				</div>
				<div>
					Output:
					<span class="font-semibold text-gray-900 dark:text-white"
						>${estimatedCost.outputCost.toFixed(3)}</span
					>
				</div>
			</div>

			<!-- Monthly Estimate -->
			<div class="border-t border-blue-200 dark:border-blue-800 pt-4">
				<p class="text-sm text-gray-600 dark:text-gray-400">
					<span class="font-semibold">Monthly estimate (train 30x):</span>
					<span class="text-blue-600 dark:text-blue-400 font-semibold"
						>${(estimatedCost.total * 30).toFixed(2)}</span
					>
					(~{Math.round(estimatedCost.vnd * 30).toLocaleString()} đ)
				</p>
			</div>

			<!-- Important Note -->
			{#if selectedModelData.id === 'gpt-4o-mini'}
				<div
					class="mt-4 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg"
				>
					<p class="text-sm text-green-700 dark:text-green-300">
						<span class="font-semibold">💡 Best Value:</span>
						GPT-4o-mini is 20x cheaper than Claude while maintaining 85%+ SQL accuracy. After training,
						queries are FREE (uses cached embeddings).
					</p>
				</div>
			{:else if selectedModelData.provider === 'ollama'}
				<div
					class="mt-4 p-3 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg"
				>
					<p class="text-sm text-yellow-700 dark:text-yellow-300">
						<span class="font-semibold">⚠️ Note:</span>
						Ollama is free but requires GPU for reasonable speed. CPU-only will be very slow (30+ min).
					</p>
				</div>
			{/if}
		</div>
	{/if}
</div>

<style>
	.model-card {
		cursor: pointer;
		text-align: left;
	}

	.model-card:hover {
		transform: translateY(-2px);
	}

	.cost-estimate {
		animation: slideIn 0.3s ease-out;
	}

	.stat-box {
		text-align: center;
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateY(-10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@media (max-width: 768px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
</style>
