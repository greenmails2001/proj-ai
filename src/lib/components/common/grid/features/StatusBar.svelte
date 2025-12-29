<script lang="ts">
	/**
	 * StatusBar - Status bar component for AG Grid
	 *
	 * Displays row count, selection count, and aggregation summaries.
	 * Simulates AG Grid Enterprise Status Bar feature.
	 *
	 * Usage:
	 * <StatusBar
	 *   gridApi={gridApi}
	 *   showRowCount={true}
	 *   showSelectionCount={true}
	 *   aggregations={['sum', 'avg', 'min', 'max']}
	 * />
	 */
	import type { GridApi, RowNode } from 'ag-grid-community';
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let showRowCount: boolean = true;
	export let showFilteredCount: boolean = true;
	export let showSelectionCount: boolean = true;
	export let showAggregations: boolean = false;
	export let aggregationFields: string[] = [];
	export let aggregationTypes: ('sum' | 'avg' | 'min' | 'max' | 'count')[] = ['sum', 'avg'];
	export let className: string = '';

	// State
	let totalRows: number = 0;
	let filteredRows: number = 0;
	let selectedRows: number = 0;
	let aggregations: Record<string, Record<string, number>> = {};

	// Update stats from grid
	function updateStats() {
		if (!gridApi) return;

		// Row counts
		totalRows = 0;
		filteredRows = 0;
		selectedRows = gridApi.getSelectedRows().length;

		// Count rows
		gridApi.forEachNode((node: RowNode) => {
			totalRows++;
		});

		gridApi.forEachNodeAfterFilter((node: RowNode) => {
			filteredRows++;
		});

		// Calculate aggregations for numeric fields
		if (showAggregations && aggregationFields.length > 0) {
			aggregations = {};

			aggregationFields.forEach((field) => {
				const values: number[] = [];

				gridApi.forEachNodeAfterFilter((node: RowNode) => {
					const val = node.data?.[field];
					if (typeof val === 'number' && !isNaN(val)) {
						values.push(val);
					}
				});

				if (values.length > 0) {
					aggregations[field] = {};

					if (aggregationTypes.includes('sum')) {
						aggregations[field].sum = values.reduce((a, b) => a + b, 0);
					}
					if (aggregationTypes.includes('avg')) {
						aggregations[field].avg = values.reduce((a, b) => a + b, 0) / values.length;
					}
					if (aggregationTypes.includes('min')) {
						aggregations[field].min = Math.min(...values);
					}
					if (aggregationTypes.includes('max')) {
						aggregations[field].max = Math.max(...values);
					}
					if (aggregationTypes.includes('count')) {
						aggregations[field].count = values.length;
					}
				}
			});
		}

		dispatch('update', { totalRows, filteredRows, selectedRows, aggregations });
	}

	// Format number for display
	function formatNumber(value: number, decimals: number = 2): string {
		if (Math.abs(value) >= 1000000) {
			return (value / 1000000).toFixed(1) + 'M';
		}
		if (Math.abs(value) >= 1000) {
			return (value / 1000).toFixed(1) + 'K';
		}
		if (Number.isInteger(value)) {
			return value.toLocaleString();
		}
		return value.toFixed(decimals);
	}

	// Aggregation type labels
	const aggLabels: Record<string, string> = {
		sum: 'Sum',
		avg: 'Avg',
		min: 'Min',
		max: 'Max',
		count: 'Count'
	};

	// Watch for grid API changes
	$: if (gridApi) {
		updateStats();
	}

	// Event listeners
	let listeners: { event: string; handler: () => void }[] = [];

	onMount(() => {
		if (gridApi) {
			const events = ['modelUpdated', 'filterChanged', 'selectionChanged', 'rowDataUpdated'];
			listeners = events.map((event) => ({
				event,
				handler: () => updateStats()
			}));

			listeners.forEach(({ event, handler }) => {
				gridApi.addEventListener(event, handler);
			});

			updateStats();
		}
	});

	onDestroy(() => {
		if (gridApi) {
			listeners.forEach(({ event, handler }) => {
				gridApi.removeEventListener(event, handler);
			});
		}
	});

	// Public API
	export function refresh() {
		updateStats();
	}
</script>

<div class="status-bar {className}">
	<div class="status-left">
		{#if showRowCount}
			<div class="status-item">
				<span class="status-label">Rows:</span>
				<span class="status-value">{totalRows.toLocaleString()}</span>
			</div>
		{/if}

		{#if showFilteredCount && filteredRows !== totalRows}
			<div class="status-item filtered">
				<span class="status-label">Filtered:</span>
				<span class="status-value">{filteredRows.toLocaleString()}</span>
			</div>
		{/if}

		{#if showSelectionCount && selectedRows > 0}
			<div class="status-item selected">
				<span class="status-label">Selected:</span>
				<span class="status-value">{selectedRows.toLocaleString()}</span>
			</div>
		{/if}
	</div>

	{#if showAggregations && Object.keys(aggregations).length > 0}
		<div class="status-right">
			{#each Object.entries(aggregations) as [field, values]}
				<div class="aggregation-group">
					<span class="agg-field">{field}:</span>
					{#each Object.entries(values) as [type, value]}
						<span class="agg-item">
							<span class="agg-type">{aggLabels[type]}</span>
							<span class="agg-value">{formatNumber(value)}</span>
						</span>
					{/each}
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.status-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		padding: 8px 16px;
		background: #F9FAFB;
		border-top: 1px solid #E5E7EB;
		font-size: 12px;
	}

	.status-left,
	.status-right {
		display: flex;
		align-items: center;
		gap: 16px;
	}

	.status-item {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.status-label {
		color: #6B7280;
	}

	.status-value {
		font-weight: 600;
		color: #111827;
	}

	.status-item.filtered .status-value {
		color: #D97706;
	}

	.status-item.selected .status-value {
		color: #2563EB;
	}

	.aggregation-group {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 4px 8px;
		background: #E5E7EB;
		border-radius: 4px;
	}

	.agg-field {
		font-weight: 600;
		color: #374151;
	}

	.agg-item {
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.agg-type {
		color: #6B7280;
		font-size: 11px;
	}

	.agg-value {
		font-weight: 500;
		color: #111827;
	}

	/* Dark mode */
	:global(.dark) .status-bar {
		background: #1F2937;
		border-top-color: #374151;
	}

	:global(.dark) .status-label {
		color: #9CA3AF;
	}

	:global(.dark) .status-value {
		color: #F3F4F6;
	}

	:global(.dark) .aggregation-group {
		background: #374151;
	}

	:global(.dark) .agg-field {
		color: #D1D5DB;
	}

	:global(.dark) .agg-type {
		color: #9CA3AF;
	}

	:global(.dark) .agg-value {
		color: #F3F4F6;
	}
</style>
