<script lang="ts">
	/**
	 * MasterDetailGrid - Complete Master-Detail Grid with Expandable Panels
	 *
	 * A full implementation of master-detail pattern for AG Grid Community.
	 * Provides visual detail panels that expand below each master row.
	 *
	 * @version 2.0.0 (Phase 3)
	 * @author HBC AI Team
	 */
	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import {
		ModuleRegistry,
		AllCommunityModule,
		createGrid,
		type GridApi,
		type GridOptions,
		type ColDef,
		type RowClickedEvent,
		type CellClickedEvent
	} from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';

	// Register AG Grid modules
	ModuleRegistry.registerModules([AllCommunityModule]);

	const dispatch = createEventDispatcher();

	// ==================== Props ====================

	/** Unique ID for state persistence */
	export let gridId: string = 'master-detail-grid';

	/** Master grid column definitions */
	export let masterColumnDefs: ColDef[] = [];

	/** Master grid data */
	export let masterData: any[] = [];

	/** Master grid height */
	export let masterHeight: string = '400px';

	/** Row height for master grid */
	export let rowHeight: number = 36;

	/** ID field for row identification */
	export let idField: string = 'id';

	// ==================== Detail Configuration ====================

	/** Function to get detail data for a master row */
	export let detailDataFn: ((masterRow: any) => any[] | Promise<any[]>) | null = null;

	/** Detail panel type */
	export let detailType: 'grid' | 'form' | 'custom' = 'grid';

	/** Detail grid column definitions (for type='grid') */
	export let detailColumnDefs: ColDef[] = [];

	/** Detail panel height */
	export let detailHeight: number = 200;

	/** Custom detail renderer function (for type='custom') */
	export let detailRenderer: ((masterRow: any) => string) | null = null;

	/** Allow multiple rows to be expanded simultaneously */
	export let singleExpand: boolean = false;

	/** Auto-expand first row on load */
	export let autoExpandFirst: boolean = false;

	// ==================== Appearance ====================

	/** Expand icon */
	export let expandIcon: string = '▶';

	/** Collapse icon */
	export let collapseIcon: string = '▼';

	/** Animation duration (ms) */
	export let animationDuration: number = 200;

	/** Show expand/collapse all buttons */
	export let showExpandButtons: boolean = true;

	// ==================== Internal State ====================

	let masterContainer: HTMLElement;
	let masterApi: GridApi | null = null;
	let isDarkMode = false;

	let expandedRows: Map<string, {
		data: any[];
		gridApi: GridApi | null;
		loading: boolean;
	}> = new Map();

	let detailPanelRefs: Map<string, HTMLElement> = new Map();

	// ==================== Dark Mode Detection ====================

	$: {
		if (typeof document !== 'undefined') {
			isDarkMode = document.documentElement.classList.contains('dark');
		}
	}

	// ==================== Master Grid Configuration ====================

	function buildMasterColumnDefs(): ColDef[] {
		// Add expand column as first column
		const expandColumn: ColDef = {
			field: '__expand',
			headerName: '',
			width: 50,
			maxWidth: 50,
			minWidth: 50,
			suppressSizeToFit: true,
			suppressMovable: true,
			suppressMenu: true,
			sortable: false,
			filter: false,
			resizable: false,
			cellClass: 'expand-cell',
			cellRenderer: (params: any) => {
				if (!params.data) return '';
				const rowId = String(params.data[idField]);
				const isExpanded = expandedRows.has(rowId);
				const icon = isExpanded ? collapseIcon : expandIcon;
				return `<button
					class="expand-btn ${isExpanded ? 'expanded' : ''}"
					data-row-id="${rowId}"
					aria-expanded="${isExpanded}"
					aria-label="${isExpanded ? 'Collapse' : 'Expand'} details"
				>${icon}</button>`;
			}
		};

		return [expandColumn, ...masterColumnDefs];
	}

	function buildMasterGridOptions(): GridOptions {
		return {
			theme: 'legacy',  // Use legacy CSS themes
			columnDefs: buildMasterColumnDefs(),
			rowData: masterData,
			rowHeight,
			headerHeight: 40,
			rowSelection: 'single',
			suppressRowClickSelection: false,
			animateRows: true,
			enableCellTextSelection: true,

			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				minWidth: 50
			},

			onGridReady: (params) => {
				masterApi = params.api;

				// Auto-expand first row if enabled
				if (autoExpandFirst && masterData.length > 0) {
					const firstRowId = String(masterData[0][idField]);
					setTimeout(() => expandRow(firstRowId), 100);
				}

				dispatch('gridReady', params);
			},

			onCellClicked: handleCellClicked,
			onRowClicked: handleRowClicked
		};
	}

	// ==================== Event Handlers ====================

	function handleCellClicked(event: CellClickedEvent): void {
		const target = event.event?.target as HTMLElement;

		// Check if clicked on expand button
		if (target?.classList.contains('expand-btn')) {
			const rowId = target.dataset.rowId;
			if (rowId) {
				toggleRow(rowId);
				// Refresh cell to update icon
				event.api.refreshCells({ rowNodes: [event.node], force: true });
			}
			return;
		}

		dispatch('cellClicked', event);
	}

	function handleRowClicked(event: RowClickedEvent): void {
		dispatch('rowClicked', event);
	}

	// ==================== Row Expansion Logic ====================

	async function toggleRow(rowId: string): Promise<void> {
		if (expandedRows.has(rowId)) {
			collapseRow(rowId);
		} else {
			await expandRow(rowId);
		}
	}

	async function expandRow(rowId: string): Promise<void> {
		// If single expand mode, collapse others
		if (singleExpand) {
			for (const [id] of expandedRows) {
				if (id !== rowId) {
					collapseRow(id);
				}
			}
		}

		// Find the master row data
		let masterRow: any = null;
		masterApi?.forEachNode((node) => {
			if (String(node.data?.[idField]) === rowId) {
				masterRow = node.data;
			}
		});

		if (!masterRow) return;

		// Set loading state
		expandedRows.set(rowId, {
			data: [],
			gridApi: null,
			loading: true
		});
		expandedRows = new Map(expandedRows);

		// Load detail data
		try {
			if (detailDataFn) {
				const result = detailDataFn(masterRow);
				const detailData = result instanceof Promise ? await result : result;

				expandedRows.set(rowId, {
					data: detailData,
					gridApi: null,
					loading: false
				});
				expandedRows = new Map(expandedRows);

				// Create detail grid if type is 'grid'
				if (detailType === 'grid' && detailColumnDefs.length > 0) {
					setTimeout(() => {
						const container = detailPanelRefs.get(rowId);
						if (container) {
							const detailGridApi = createDetailGrid(container, detailData);
							const state = expandedRows.get(rowId);
							if (state) {
								state.gridApi = detailGridApi;
								expandedRows = new Map(expandedRows);
							}
						}
					}, animationDuration + 50);
				}
			}

			dispatch('rowExpanded', { rowId, masterRow });
		} catch (error) {
			console.error('MasterDetailGrid: Failed to load detail data', error);
			expandedRows.delete(rowId);
			expandedRows = new Map(expandedRows);
			dispatch('detailError', { rowId, error });
		}
	}

	function collapseRow(rowId: string): void {
		const state = expandedRows.get(rowId);
		if (state?.gridApi) {
			state.gridApi.destroy();
		}

		expandedRows.delete(rowId);
		expandedRows = new Map(expandedRows);
		detailPanelRefs.delete(rowId);

		dispatch('rowCollapsed', { rowId });
	}

	// ==================== Detail Grid Creation ====================

	function createDetailGrid(container: HTMLElement, data: any[]): GridApi {
		const gridOptions: GridOptions = {
			theme: 'legacy',  // Use legacy CSS themes
			columnDefs: detailColumnDefs,
			rowData: data,
			rowHeight: 32,
			headerHeight: 36,
			animateRows: false,
			enableCellTextSelection: true,

			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				minWidth: 50
			}
		};

		return createGrid(container, gridOptions);
	}

	// ==================== Public API ====================

	/** Get master grid API */
	export function getMasterApi(): GridApi | null {
		return masterApi;
	}

	/** Get detail grid API for a specific row */
	export function getDetailApi(rowId: string): GridApi | null {
		return expandedRows.get(rowId)?.gridApi || null;
	}

	/** Expand all rows */
	export function expandAll(): void {
		if (!masterApi) return;

		masterApi.forEachNode((node) => {
			const rowId = String(node.data?.[idField]);
			if (rowId && !expandedRows.has(rowId)) {
				expandRow(rowId);
			}
		});

		// Refresh to update expand icons
		masterApi.refreshCells({ force: true });
	}

	/** Collapse all rows */
	export function collapseAll(): void {
		for (const [rowId] of expandedRows) {
			collapseRow(rowId);
		}

		// Refresh to update expand icons
		masterApi?.refreshCells({ force: true });
	}

	/** Get list of expanded row IDs */
	export function getExpandedRows(): string[] {
		return Array.from(expandedRows.keys());
	}

	/** Refresh master data */
	export function refreshMasterData(data: any[]): void {
		if (masterApi) {
			masterApi.setGridOption('rowData', data);
		}
	}

	/** Refresh detail data for a specific row */
	export async function refreshDetailData(rowId: string): Promise<void> {
		if (!expandedRows.has(rowId)) return;

		// Re-load the detail data
		collapseRow(rowId);
		await expandRow(rowId);
	}

	/** Export master grid to CSV */
	export function exportToCsv(fileName?: string): void {
		masterApi?.exportDataAsCsv({
			fileName: fileName || `${gridId}-export.csv`
		});
	}

	// ==================== Reactive Updates ====================

	$: if (masterApi && masterData) {
		masterApi.setGridOption('rowData', masterData);
	}

	$: if (masterApi && masterColumnDefs) {
		masterApi.setGridOption('columnDefs', buildMasterColumnDefs());
	}

	// ==================== Lifecycle ====================

	onMount(() => {
		if (masterContainer) {
			createGrid(masterContainer, buildMasterGridOptions());
		}
	});

	onDestroy(() => {
		// Destroy all detail grids
		for (const [, state] of expandedRows) {
			state.gridApi?.destroy();
		}

		// Destroy master grid
		masterApi?.destroy();
		masterApi = null;
	});
</script>

<div class="master-detail-grid" class:dark={isDarkMode}>
	<!-- Toolbar -->
	{#if showExpandButtons}
		<div class="toolbar">
			<slot name="toolbar-left" />
			<div class="expand-controls">
				<button class="btn-expand" on:click={expandAll} aria-label="Expand all rows">
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
						<path d="M9 18l6-6-6-6" />
					</svg>
					Expand All
				</button>
				<button class="btn-collapse" on:click={collapseAll} aria-label="Collapse all rows">
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
						<path d="M19 9l-7 7-7-7" />
					</svg>
					Collapse All
				</button>
			</div>
			<slot name="toolbar-right" />
		</div>
	{/if}

	<!-- Master Grid -->
	<div class="master-grid-wrapper" style="height: {masterHeight};">
		<div
			bind:this={masterContainer}
			class="ag-theme-quartz {isDarkMode ? 'ag-theme-quartz-dark' : ''}"
			style="width: 100%; height: 100%;"
		></div>
	</div>

	<!-- Detail Panels (rendered outside grid for flexibility) -->
	<div class="detail-panels">
		{#each Array.from(expandedRows.entries()) as [rowId, state] (rowId)}
			<div
				class="detail-panel"
				transition:slide={{ duration: animationDuration }}
			>
				{#if state.loading}
					<div class="detail-loading">
						<div class="loading-spinner"></div>
						<span>Loading details...</span>
					</div>
				{:else if detailType === 'grid'}
					<div
						class="detail-grid ag-theme-quartz {isDarkMode ? 'ag-theme-quartz-dark' : ''}"
						style="height: {detailHeight}px;"
						use:registerDetailPanel={rowId}
					></div>
				{:else if detailType === 'form'}
					<div class="detail-form" style="height: {detailHeight}px;">
						{#each Object.entries(state.data[0] || {}) as [key, value]}
							<div class="form-row">
								<label>{key}</label>
								<span>{value}</span>
							</div>
						{/each}
					</div>
				{:else if detailType === 'custom' && detailRenderer}
					<div class="detail-custom" style="height: {detailHeight}px;">
						{@html detailRenderer(state.data)}
					</div>
				{/if}
			</div>
		{/each}
	</div>
</div>

<style>
	.master-detail-grid {
		display: flex;
		flex-direction: column;
		gap: 16px;
		width: 100%;
	}

	/* Toolbar */
	.toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 8px 12px;
		background: #f9fafb;
		border: 1px solid #e5e7eb;
		border-radius: 8px;
	}

	.dark .toolbar {
		background: #1f2937;
		border-color: #374151;
	}

	.expand-controls {
		display: flex;
		gap: 8px;
	}

	.btn-expand,
	.btn-collapse {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 6px 12px;
		font-size: 13px;
		font-weight: 500;
		color: #374151;
		background: white;
		border: 1px solid #d1d5db;
		border-radius: 6px;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.dark .btn-expand,
	.dark .btn-collapse {
		color: #e5e7eb;
		background: #374151;
		border-color: #4b5563;
	}

	.btn-expand:hover,
	.btn-collapse:hover {
		background: #f3f4f6;
		border-color: #9ca3af;
	}

	.dark .btn-expand:hover,
	.dark .btn-collapse:hover {
		background: #4b5563;
		border-color: #6b7280;
	}

	/* Master Grid */
	.master-grid-wrapper {
		width: 100%;
		border: 1px solid #e5e7eb;
		border-radius: 8px;
		overflow: hidden;
	}

	.dark .master-grid-wrapper {
		border-color: #374151;
	}

	/* Detail Panels */
	.detail-panels {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	.detail-panel {
		border: 1px solid #e5e7eb;
		border-radius: 8px;
		overflow: hidden;
		background: white;
	}

	.dark .detail-panel {
		border-color: #374151;
		background: #1f2937;
	}

	.detail-loading {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		padding: 24px;
		color: #6b7280;
	}

	.dark .detail-loading {
		color: #9ca3af;
	}

	.loading-spinner {
		width: 20px;
		height: 20px;
		border: 2px solid #e5e7eb;
		border-top-color: #3b82f6;
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.detail-grid {
		width: 100%;
	}

	/* Detail Form */
	.detail-form {
		display: flex;
		flex-direction: column;
		gap: 12px;
		padding: 16px;
		overflow-y: auto;
	}

	.form-row {
		display: grid;
		grid-template-columns: 150px 1fr;
		gap: 12px;
		align-items: center;
	}

	.form-row label {
		font-size: 13px;
		font-weight: 600;
		color: #374151;
	}

	.dark .form-row label {
		color: #e5e7eb;
	}

	.form-row span {
		font-size: 13px;
		color: #6b7280;
	}

	.dark .form-row span {
		color: #9ca3af;
	}

	/* Detail Custom */
	.detail-custom {
		padding: 16px;
		overflow-y: auto;
	}

	/* Expand Button (injected via cellRenderer) */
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
		width: 28px;
		height: 28px;
		padding: 0;
		border: none;
		background: transparent;
		color: #6b7280;
		font-size: 11px;
		cursor: pointer;
		border-radius: 4px;
		transition: all 0.15s ease;
	}

	:global(.expand-btn:hover) {
		background: #f3f4f6;
		color: #374151;
	}

	:global(.expand-btn.expanded) {
		color: #3b82f6;
		transform: rotate(90deg);
	}

	:global(.ag-theme-quartz-dark .expand-btn:hover) {
		background: #374151;
		color: #e5e7eb;
	}

	/* AG Grid Theme Overrides */
	:global(.master-detail-grid .ag-theme-quartz) {
		--ag-header-background-color: #f3f4f6;
		--ag-odd-row-background-color: #fafafa;
		--ag-row-hover-color: #e5e7eb;
		--ag-selected-row-background-color: #dbeafe;
		--ag-font-size: 13px;
	}

	:global(.master-detail-grid .ag-theme-quartz-dark) {
		--ag-background-color: #1f2937;
		--ag-header-background-color: #374151;
		--ag-odd-row-background-color: #111827;
		--ag-row-hover-color: #4b5563;
		--ag-selected-row-background-color: #1e3a5f;
		--ag-foreground-color: #e5e7eb;
	}

	:global(.master-detail-grid .ag-row) {
		transition: background-color 0.15s ease;
	}

	:global(.master-detail-grid .ag-cell-focus) {
		outline: 2px solid #3b82f6 !important;
		outline-offset: -2px;
	}
</style>

<script context="module">
	// Action to register detail panel ref
	function registerDetailPanel(node: HTMLElement, rowId: string) {
		detailPanelRefs.set(rowId, node);

		return {
			destroy() {
				detailPanelRefs.delete(rowId);
			}
		};
	}
</script>
