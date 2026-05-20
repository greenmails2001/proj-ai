<script lang="ts">
	/**
	 * ContextSelector Component
	 *
	 * Allows users to select data source context before submitting queries.
	 * This helps route queries to the correct backend (Oracle ERP vs OpenProject).
	 *
	 * Data Sources:
	 * - Oracle ERP: Financial data, BOQ, WBS, budgets (via VannaAI SQL)
	 * - OpenProject: Work packages, tasks, Gantt charts (via MCP tools)
	 * - Auto (Both): Let LangGraph auto-detect (may be ambiguous for "dự án")
	 */

	import { getContext } from 'svelte';
	import { dataContext, type DataSourceType } from '$lib/stores/hbcai-commands';
	import Tooltip from '../../common/Tooltip.svelte';

	const i18n = getContext('i18n');

	// Data source options
	const dataSources: Array<{
		id: DataSourceType;
		label: string;
		labelVi: string;
		icon: string;
		description: string;
		descriptionVi: string;
	}> = [
		{
			id: 'oracle_erp',
			label: 'Oracle ERP',
			labelVi: 'Oracle ERP',
			icon: '📊',
			description: 'Financial data, BOQ, WBS, budgets from Oracle database',
			descriptionVi: 'Dữ liệu tài chính, BOQ, WBS, ngân sách từ Oracle'
		},
		{
			id: 'openproject',
			label: 'OpenProject',
			labelVi: 'OpenProject',
			icon: '📋',
			description: 'Work packages, tasks, Gantt charts from PM tool',
			descriptionVi: 'Công việc, nhiệm vụ, biểu đồ Gantt từ công cụ PM'
		},
		{
			id: 'both',
			label: 'Auto',
			labelVi: 'Tự động',
			icon: '🔀',
			description: 'LangGraph auto-detects (may be ambiguous)',
			descriptionVi: 'LangGraph tự phát hiện (có thể không chính xác)'
		}
	];

	// Component state
	let collapsed = false;
	let selectedSource: DataSourceType = 'both';

	// Sync with store
	$: selectedSource = $dataContext.source;

	// Handle source change
	function handleSourceChange(sourceId: DataSourceType) {
		dataContext.update((ctx) => ({
			...ctx,
			source: sourceId
		}));
	}

	// Toggle collapsed state
	function toggleCollapsed() {
		collapsed = !collapsed;
	}

	// Get current source info
	$: currentSource = dataSources.find((s) => s.id === selectedSource) || dataSources[2];
</script>

<div class="context-selector" class:collapsed>
	{#if collapsed}
		<!-- Collapsed state: Single line showing current context -->
		<button
			type="button"
			class="collapsed-bar"
			on:click={toggleCollapsed}
			title="Click to expand context selector"
		>
			<span class="context-icon">{currentSource.icon}</span>
			<span class="context-label">{currentSource.label}</span>
			<svg class="expand-icon" viewBox="0 0 20 20" fill="currentColor">
				<path
					fill-rule="evenodd"
					d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z"
					clip-rule="evenodd"
				/>
			</svg>
		</button>
	{:else}
		<!-- Expanded state: Radio buttons + collapse button -->
		<div class="context-bar">
			<div class="context-header">
				<span class="header-label">Data Source</span>
				<button
					type="button"
					class="collapse-btn"
					on:click={toggleCollapsed}
					title="Collapse context selector"
				>
					<svg class="collapse-icon" viewBox="0 0 20 20" fill="currentColor">
						<path
							fill-rule="evenodd"
							d="M14.707 12.707a1 1 0 01-1.414 0L10 9.414l-3.293 3.293a1 1 0 01-1.414-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 010 1.414z"
							clip-rule="evenodd"
						/>
					</svg>
				</button>
			</div>

			<div class="radio-group">
				{#each dataSources as source}
					<Tooltip content={source.description} placement="top">
						<label
							class="radio-option"
							class:selected={selectedSource === source.id}
						>
							<input
								type="radio"
								name="data-source"
								value={source.id}
								checked={selectedSource === source.id}
								on:change={() => handleSourceChange(source.id)}
							/>
							<span class="radio-icon">{source.icon}</span>
							<span class="radio-label">{source.label}</span>
						</label>
					</Tooltip>
				{/each}
			</div>
		</div>
	{/if}
</div>

<style>
	.context-selector {
		margin-bottom: 0.5rem;
	}

	/* Collapsed state */
	.collapsed-bar {
		display: inline-flex;
		align-items: center;
		gap: 0.375rem;
		padding: 0.375rem 0.75rem;
		background: var(--color-gray-100);
		border: 1px solid var(--color-gray-200);
		border-radius: 1.5rem;
		cursor: pointer;
		transition: all 0.2s ease;
		font-size: 0.75rem;
	}

	:global(.dark) .collapsed-bar {
		background: var(--color-gray-800);
		border-color: var(--color-gray-700);
	}

	.collapsed-bar:hover {
		background: var(--color-gray-200);
	}

	:global(.dark) .collapsed-bar:hover {
		background: var(--color-gray-700);
	}

	.context-icon {
		font-size: 0.875rem;
	}

	.context-label {
		font-weight: 500;
		color: var(--color-gray-700);
	}

	:global(.dark) .context-label {
		color: var(--color-gray-300);
	}

	.expand-icon,
	.collapse-icon {
		width: 1rem;
		height: 1rem;
		color: var(--color-gray-500);
	}

	/* Expanded state */
	.context-bar {
		background: var(--color-gray-50);
		border: 1px solid var(--color-gray-200);
		border-radius: 0.75rem;
		padding: 0.75rem;
	}

	:global(.dark) .context-bar {
		background: var(--color-gray-800);
		border-color: var(--color-gray-700);
	}

	.context-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 0.5rem;
	}

	.header-label {
		font-size: 0.75rem;
		font-weight: 600;
		color: var(--color-gray-500);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	:global(.dark) .header-label {
		color: var(--color-gray-400);
	}

	.collapse-btn {
		padding: 0.25rem;
		background: transparent;
		border: none;
		border-radius: 0.375rem;
		cursor: pointer;
		color: var(--color-gray-500);
		transition: all 0.2s ease;
	}

	.collapse-btn:hover {
		background: var(--color-gray-200);
		color: var(--color-gray-700);
	}

	:global(.dark) .collapse-btn:hover {
		background: var(--color-gray-700);
		color: var(--color-gray-300);
	}

	/* Radio group */
	.radio-group {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
	}

	.radio-option {
		display: inline-flex;
		align-items: center;
		gap: 0.375rem;
		padding: 0.5rem 0.75rem;
		background: white;
		border: 1px solid var(--color-gray-200);
		border-radius: 0.5rem;
		cursor: pointer;
		transition: all 0.2s ease;
		font-size: 0.875rem;
	}

	:global(.dark) .radio-option {
		background: var(--color-gray-900);
		border-color: var(--color-gray-600);
	}

	.radio-option:hover {
		border-color: var(--color-blue-400);
	}

	.radio-option.selected {
		background: var(--color-blue-50);
		border-color: var(--color-blue-500);
	}

	:global(.dark) .radio-option.selected {
		background: var(--color-blue-900);
		border-color: var(--color-blue-500);
	}

	.radio-option input[type='radio'] {
		display: none;
	}

	.radio-icon {
		font-size: 1rem;
	}

	.radio-label {
		font-weight: 500;
		color: var(--color-gray-700);
	}

	:global(.dark) .radio-label {
		color: var(--color-gray-300);
	}

	.radio-option.selected .radio-label {
		color: var(--color-blue-700);
	}

	:global(.dark) .radio-option.selected .radio-label {
		color: var(--color-blue-300);
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.radio-group {
			flex-direction: column;
		}

		.radio-option {
			width: 100%;
			justify-content: flex-start;
		}
	}
</style>
