<script lang="ts">
	/**
	 * MasterDetail - Custom Master-Detail component for AG Grid Community
	 *
	 * Simulates AG Grid Enterprise Master-Detail feature using custom implementation.
	 * Shows expandable rows with nested content (grid, form, or custom component).
	 *
	 * Usage:
	 * <MasterDetail
	 *   gridApi={gridApi}
	 *   rowData={data}
	 *   getDetailData={(row) => row.items}
	 *   detailColumnDefs={detailColumns}
	 *   detailHeight={200}
	 * />
	 */
	import type { GridApi, ColDef, RowNode } from 'ag-grid-community';
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { slide } from 'svelte/transition';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let idField: string = 'id';

	// Detail configuration
	export let getDetailData: ((row: any) => any[]) | null = null;
	export let detailColumnDefs: ColDef[] = [];
	export let detailHeight: number = 200;
	export let detailTemplate: 'grid' | 'list' | 'custom' = 'grid';

	// Custom detail component
	export let detailComponent: any = null;
	export let detailComponentParams: Record<string, any> = {};

	// Appearance
	export let expandIcon: string = '▶';
	export let collapseIcon: string = '▼';
	export let animationDuration: number = 200;
	export let expandMultiple: boolean = true;

	// State
	let expandedRows: Set<string> = new Set();
	let detailDataCache: Map<string, any[]> = new Map();

	// Toggle row expansion
	export function toggleRow(rowId: string) {
		if (expandedRows.has(rowId)) {
			expandedRows.delete(rowId);
			expandedRows = new Set(expandedRows);
			dispatch('rowCollapsed', { rowId });
		} else {
			if (!expandMultiple) {
				expandedRows.clear();
			}
			expandedRows.add(rowId);
			expandedRows = new Set(expandedRows);

			// Load detail data if needed
			loadDetailData(rowId);
			dispatch('rowExpanded', { rowId });
		}
	}

	// Check if row is expanded
	export function isRowExpanded(rowId: string): boolean {
		return expandedRows.has(rowId);
	}

	// Expand all rows
	export function expandAll() {
		if (!gridApi) return;
		gridApi.forEachNode((node: RowNode) => {
			const rowId = String(node.data?.[idField]);
			if (rowId) {
				expandedRows.add(rowId);
				loadDetailData(rowId);
			}
		});
		expandedRows = new Set(expandedRows);
		dispatch('expandAll');
	}

	// Collapse all rows
	export function collapseAll() {
		expandedRows.clear();
		expandedRows = new Set(expandedRows);
		dispatch('collapseAll');
	}

	// Load detail data for a row
	async function loadDetailData(rowId: string) {
		if (!getDetailData || detailDataCache.has(rowId)) return;

		// Find the row data
		let rowData: any = null;
		gridApi?.forEachNode((node: RowNode) => {
			if (String(node.data?.[idField]) === rowId) {
				rowData = node.data;
			}
		});

		if (rowData) {
			const detailData = await getDetailData(rowData);
			detailDataCache.set(rowId, detailData);
			detailDataCache = new Map(detailDataCache);
		}
	}

	// Get detail data for a row
	export function getDetailDataForRow(rowId: string): any[] {
		return detailDataCache.get(rowId) || [];
	}

	// Clear cache
	export function clearCache() {
		detailDataCache.clear();
		detailDataCache = new Map(detailDataCache);
	}

	// Create the expand column definition
	export function createExpandColumnDef(): ColDef {
		return {
			field: '__expand',
			headerName: '',
			width: 40,
			maxWidth: 40,
			minWidth: 40,
			suppressSizeToFit: true,
			suppressMovable: true,
			suppressMenu: true,
			sortable: false,
			filter: false,
			resizable: false,
			cellClass: 'expand-cell',
			cellRenderer: (params: any) => {
				const rowId = String(params.data?.[idField]);
				const isExpanded = expandedRows.has(rowId);
				const icon = isExpanded ? collapseIcon : expandIcon;
				return `<button class="expand-btn ${isExpanded ? 'expanded' : ''}" data-row-id="${rowId}">${icon}</button>`;
			}
		};
	}

	// Handle expand button click
	function handleCellClick(event: any) {
		const target = event.event?.target as HTMLElement;
		if (target?.classList.contains('expand-btn')) {
			const rowId = target.dataset.rowId;
			if (rowId) {
				toggleRow(rowId);
				// Refresh the cell to update icon
				event.api?.refreshCells({ rowNodes: [event.node], force: true });
			}
		}
	}

	// Setup event listeners
	onMount(() => {
		if (gridApi) {
			gridApi.addEventListener('cellClicked', handleCellClick);
		}
	});

	onDestroy(() => {
		if (gridApi) {
			gridApi.removeEventListener('cellClicked', handleCellClick);
		}
	});

	// Watch for grid API changes
	$: if (gridApi) {
		// Re-attach listener when API changes
		gridApi.addEventListener('cellClicked', handleCellClick);
	}
</script>

<!-- This component doesn't render its own UI - it provides the expand column and manages state -->
<!-- The detail panel is rendered by the parent grid component -->

<slot
	expanded={expandedRows}
	toggle={toggleRow}
	isExpanded={isRowExpanded}
	getDetailData={getDetailDataForRow}
	expandAll={expandAll}
	collapseAll={collapseAll}
/>

<style>
	/* Styles for the expand button (injected via cellRenderer) */
	:global(.expand-cell) {
		display: flex !important;
		align-items: center !important;
		justify-content: center !important;
		padding: 0 !important;
	}

	:global(.expand-btn) {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 24px;
		height: 24px;
		padding: 0;
		border: none;
		background: transparent;
		color: #6B7280;
		font-size: 10px;
		cursor: pointer;
		border-radius: 4px;
		transition: all 0.15s ease;
	}

	:global(.expand-btn:hover) {
		background: #F3F4F6;
		color: #374151;
	}

	:global(.expand-btn.expanded) {
		color: #D97706;
	}

	:global(.ag-theme-quartz-dark .expand-btn:hover) {
		background: #374151;
		color: #E5E7EB;
	}
</style>
