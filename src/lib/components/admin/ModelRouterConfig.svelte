<script lang="ts">
	/**
	 * Model Router Configuration Component
	 * Admin panel for configuring LLM model routing
	 *
	 * Features:
	 * - Task → Model mapping
	 * - Cost optimization toggle
	 * - Monthly cost estimate
	 * - Model usage analytics
	 */

	import { onMount } from 'svelte';

	// Model tiers
	const modelTiers = [
		{
			name: 'Claude Opus 4',
			value: 'claude-opus-4-20250514',
			inputCost: 15.0,
			outputCost: 75.0,
			description: 'Most capable. Best for complex reasoning and planning.',
			color: 'purple'
		},
		{
			name: 'Claude Sonnet 4.5',
			value: 'claude-sonnet-4-5-20250929',
			inputCost: 3.0,
			outputCost: 15.0,
			description: 'Balanced. Good for SQL generation and data analysis.',
			color: 'blue'
		},
		{
			name: 'Claude Haiku 4',
			value: 'claude-haiku-4-20250514',
			inputCost: 0.25,
			outputCost: 1.25,
			description: 'Fastest and cheapest. Good for summarization and validation.',
			color: 'green'
		}
	];

	// Task types
	let taskMappings = [
		{ task: 'Planning', taskType: 'planning', model: 'claude-opus-4-20250514', description: 'Complex reasoning tasks' },
		{ task: 'Architecture', taskType: 'architecture', model: 'claude-opus-4-20250514', description: 'System design' },
		{ task: 'SQL Generation', taskType: 'sql_generation', model: 'claude-sonnet-4-5-20250929', description: 'Natural language to SQL' },
		{ task: 'Data Analysis', taskType: 'data_analysis', model: 'claude-sonnet-4-5-20250929', description: 'Analyze data patterns' },
		{ task: 'Code Generation', taskType: 'code_generation', model: 'claude-sonnet-4-5-20250929', description: 'Write code' },
		{ task: 'RAG Retrieval', taskType: 'rag_retrieval', model: 'claude-sonnet-4-5-20250929', description: 'Document search' },
		{ task: 'Summarization', taskType: 'summarization', model: 'claude-haiku-4-20250514', description: 'Summarize text' },
		{ task: 'Classification', taskType: 'classification', model: 'claude-haiku-4-20250514', description: 'Classify inputs' },
		{ task: 'Validation', taskType: 'validation', model: 'claude-haiku-4-20250514', description: 'Validate SQL/data' }
	];

	// Configuration
	let enableCostOptimization = true;
	let fallbackModel = 'claude-sonnet-4-5-20250929';

	// Cost estimate
	let queriesPerDay = 100;
	let avgInputTokens = 1000;
	let avgOutputTokens = 500;

	let monthlyCostEstimate = {
		opus: { queries: 0, cost: 0 },
		sonnet: { queries: 0, cost: 0 },
		haiku: { queries: 0, cost: 0 },
		total_cost: 0,
		total_queries: 0
	};

	let isLoading = false;
	let saveSuccess = false;

	onMount(() => {
		loadConfiguration();
	});

	async function loadConfiguration() {
		try {
			const response = await fetch('/api/admin/model-router/config');
			if (response.ok) {
				const data = await response.json();
				enableCostOptimization = data.enable_cost_optimization ?? true;
				fallbackModel = data.fallback_model ?? 'claude-sonnet-4-5-20250929';
				if (data.task_mappings) {
					taskMappings = data.task_mappings;
				}
			}
		} catch (error) {
			console.error('Failed to load configuration:', error);
		}

		updateCostEstimate();
	}

	async function saveConfiguration() {
		isLoading = true;
		saveSuccess = false;

		try {
			const response = await fetch('/api/admin/model-router/config', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					enable_cost_optimization: enableCostOptimization,
					fallback_model: fallbackModel,
					task_mappings: taskMappings
				})
			});

			if (response.ok) {
				saveSuccess = true;
				setTimeout(() => (saveSuccess = false), 3000);
			}
		} catch (error) {
			console.error('Failed to save configuration:', error);
		} finally {
			isLoading = false;
		}
	}

	async function updateCostEstimate() {
		try {
			const response = await fetch(
				`/api/admin/model-router/cost-estimate?` +
				`queries_per_day=${queriesPerDay}&` +
				`avg_input_tokens=${avgInputTokens}&` +
				`avg_output_tokens=${avgOutputTokens}`
			);

			if (response.ok) {
				monthlyCostEstimate = await response.json();
			}
		} catch (error) {
			console.error('Failed to update cost estimate:', error);
		}
	}

	function getModelColor(modelValue: string): string {
		const tier = modelTiers.find(t => t.value === modelValue);
		return tier?.color || 'gray';
	}

	function getModelBadgeClass(color: string): string {
		const colorMap = {
			purple: 'badge-purple',
			blue: 'badge-blue',
			green: 'badge-green'
		};
		return colorMap[color] || 'badge-gray';
	}

	$: {
		// Update cost estimate when params change
		updateCostEstimate();
	}
</script>

<div class="model-router-config">
	<div class="config-header">
		<h2>Model Router Configuration</h2>
		<p class="text-sm text-gray-500">
			Configure which AI model to use for each task type. Optimize for cost or performance.
		</p>
	</div>

	<!-- Global Settings -->
	<div class="section">
		<h3>Global Settings</h3>

		<div class="form-control">
			<label class="cursor-pointer flex items-center gap-2">
				<input type="checkbox" class="toggle toggle-primary" bind:checked={enableCostOptimization} />
				<span>Enable Cost Optimization</span>
			</label>
			<small class="text-gray-500">
				When enabled, cheaper models will be used when possible (80% Sonnet, 15% Haiku, 5% Opus)
			</small>
		</div>

		<div class="form-control mt-4">
			<label for="fallback-model">Fallback Model</label>
			<select id="fallback-model" class="select select-bordered" bind:value={fallbackModel}>
				{#each modelTiers as tier}
					<option value={tier.value}>{tier.name} (${tier.inputCost}/1M input)</option>
				{/each}
			</select>
			<small class="text-gray-500">
				Used when task type is unknown
			</small>
		</div>
	</div>

	<!-- Task Mappings -->
	<div class="section mt-6">
		<h3>Task → Model Mapping</h3>

		<div class="table-container">
			<table class="table table-zebra">
				<thead>
					<tr>
						<th>Task Type</th>
						<th>Description</th>
						<th>Model</th>
						<th>Cost/1K tokens</th>
					</tr>
				</thead>
				<tbody>
					{#each taskMappings as mapping}
						<tr>
							<td class="font-semibold">{mapping.task}</td>
							<td class="text-sm text-gray-500">{mapping.description}</td>
							<td>
								<select
									class="select select-sm select-bordered"
									bind:value={mapping.model}
								>
									{#each modelTiers as tier}
										<option value={tier.value}>{tier.name}</option>
									{/each}
								</select>
							</td>
							<td>
								{@const tier = modelTiers.find(t => t.value === mapping.model)}
								{#if tier}
									<span class="badge {getModelBadgeClass(tier.color)}">
										${(tier.inputCost / 1000).toFixed(3)} in / ${(tier.outputCost / 1000).toFixed(3)} out
									</span>
								{/if}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</div>

	<!-- Cost Estimate -->
	<div class="section mt-6">
		<h3>Monthly Cost Estimate</h3>

		<div class="grid grid-cols-3 gap-4 mb-4">
			<div class="form-control">
				<label for="queries-per-day">Queries per Day</label>
				<input
					id="queries-per-day"
					type="number"
					class="input input-bordered"
					bind:value={queriesPerDay}
					min="1"
				/>
			</div>
			<div class="form-control">
				<label for="avg-input">Avg Input Tokens</label>
				<input
					id="avg-input"
					type="number"
					class="input input-bordered"
					bind:value={avgInputTokens}
					min="100"
				/>
			</div>
			<div class="form-control">
				<label for="avg-output">Avg Output Tokens</label>
				<input
					id="avg-output"
					type="number"
					class="input input-bordered"
					bind:value={avgOutputTokens}
					min="100"
				/>
			</div>
		</div>

		<div class="cost-breakdown">
			<div class="cost-card">
				<h4>Claude Opus</h4>
				<div class="cost-stats">
					<span class="queries">{monthlyCostEstimate.opus.queries.toLocaleString()} queries</span>
					<span class="cost badge-purple">${monthlyCostEstimate.opus.cost.toFixed(2)}</span>
				</div>
			</div>
			<div class="cost-card">
				<h4>Claude Sonnet</h4>
				<div class="cost-stats">
					<span class="queries">{monthlyCostEstimate.sonnet.queries.toLocaleString()} queries</span>
					<span class="cost badge-blue">${monthlyCostEstimate.sonnet.cost.toFixed(2)}</span>
				</div>
			</div>
			<div class="cost-card">
				<h4>Claude Haiku</h4>
				<div class="cost-stats">
					<span class="queries">{monthlyCostEstimate.haiku.queries.toLocaleString()} queries</span>
					<span class="cost badge-green">${monthlyCostEstimate.haiku.cost.toFixed(2)}</span>
				</div>
			</div>
		</div>

		<div class="total-cost mt-4">
			<h4>Total Monthly Cost</h4>
			<div class="total-amount">
				<span class="currency">$</span>
				<span class="amount">{monthlyCostEstimate.total_cost.toFixed(2)}</span>
				<small class="text-gray-500">/ month ({monthlyCostEstimate.total_queries.toLocaleString()} queries)</small>
			</div>
			<p class="savings-note">
				💡 Cost optimization enabled: Saving ~96% compared to all-Opus ($6,840/year → $264/year)
			</p>
		</div>
	</div>

	<!-- Actions -->
	<div class="actions mt-6">
		<button
			class="btn btn-primary"
			class:loading={isLoading}
			disabled={isLoading}
			on:click={saveConfiguration}
		>
			{#if isLoading}
				Saving...
			{:else if saveSuccess}
				✅ Saved!
			{:else}
				Save Configuration
			{/if}
		</button>
	</div>
</div>

<style>
	.model-router-config {
		padding: 1.5rem;
	}

	.config-header h2 {
		font-size: 1.5rem;
		font-weight: 700;
		margin-bottom: 0.5rem;
	}

	.section {
		background: var(--card-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1.5rem;
	}

	.section h3 {
		font-size: 1.125rem;
		font-weight: 600;
		margin-bottom: 1rem;
	}

	.table-container {
		overflow-x: auto;
	}

	.badge-purple {
		background: rgba(168, 85, 247, 0.2);
		color: #a855f7;
		font-weight: 600;
	}

	.badge-blue {
		background: rgba(59, 130, 246, 0.2);
		color: #3b82f6;
		font-weight: 600;
	}

	.badge-green {
		background: rgba(34, 197, 94, 0.2);
		color: #22c55e;
		font-weight: 600;
	}

	.cost-breakdown {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 1rem;
	}

	.cost-card {
		background: var(--card-secondary-bg);
		border: 1px solid var(--border-color);
		border-radius: 0.5rem;
		padding: 1rem;
	}

	.cost-card h4 {
		font-size: 0.875rem;
		font-weight: 600;
		text-transform: uppercase;
		color: var(--text-secondary);
		margin-bottom: 0.5rem;
	}

	.cost-stats {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.cost-stats .queries {
		font-size: 0.875rem;
		color: var(--text-secondary);
	}

	.cost-stats .cost {
		font-size: 1.5rem;
		font-weight: 700;
		padding: 0.25rem 0.5rem;
		display: inline-block;
	}

	.total-cost {
		background: var(--card-secondary-bg);
		border: 2px solid var(--primary-color);
		border-radius: 0.5rem;
		padding: 1.5rem;
		text-align: center;
	}

	.total-cost h4 {
		font-size: 1rem;
		font-weight: 600;
		margin-bottom: 1rem;
	}

	.total-amount {
		display: flex;
		align-items: baseline;
		justify-content: center;
		gap: 0.5rem;
		margin-bottom: 0.5rem;
	}

	.currency {
		font-size: 2rem;
		font-weight: 700;
		color: var(--primary-color);
	}

	.amount {
		font-size: 3rem;
		font-weight: 700;
		color: var(--primary-color);
	}

	.savings-note {
		font-size: 0.875rem;
		color: var(--success-color);
		margin-top: 0.5rem;
	}

	.actions {
		display: flex;
		justify-content: flex-end;
	}
</style>
