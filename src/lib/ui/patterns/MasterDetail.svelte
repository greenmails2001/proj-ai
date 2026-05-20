<script lang="ts">
	/**
	 * WebUI Shared Library - Master-Detail Pattern Component
	 *
	 * A reusable master-detail layout with two AG Grid instances.
	 * Master grid selection controls detail grid data.
	 *
	 * @version 1.0.0
	 */
	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import {
		ModuleRegistry,
		AllCommunityModule,
		createGrid,
		type GridApi,
		type GridOptions,
		type ColDef,
		type RowClickedEvent,
		type SelectionChangedEvent
	} from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';

	import type { MasterDetailProps, MasterDetailSelectEvent } from '../core/types';
	import { getTheme, type ThemePreset } from '../themes/presets';
	import {
		saveStateToStorage,
		loadStateFromStorage,
		captureGridState,
		restoreGridState,
		createDefaultGridState
	} from '../utils/state-manager';

	// Register AG Grid modules
	ModuleRegistry.registerModules([AllCommunityModule]);

	const dispatch = createEventDispatcher();

	// ==================== Props ====================

	/** Unique ID for master grid state persistence */
	export let masterGridId: string = 'master-grid';

	/** Unique ID for detail grid state persistence */
	export let detailGridId: string = 'detail-grid';

	/** Column definitions for master grid */
	export let masterColumnDefs: ColDef[] = [];

	/** Column definitions for detail grid */
	export let detailColumnDefs: ColDef[] = [];

	/** Data for master grid */
	export let masterData: any[] = [];

	/** Function to get detail data based on master row */
	export let detailDataFn: (masterRow: any) => any[] | Promise<any[]>;

	/** Height of master grid */
	export let masterHeight: string = '300px';

	/** Height of detail grid */
	export let detailHeight: string = '300px';

	/** Field to link master and detail */
	export let linkField: string = 'id';

	/** Master grid title */
	export let masterTitle: string = '';

	/** Detail grid title */
	export let detailTitle: string = '';

	/** Theme name or preset */
	export let theme: string | ThemePreset = 'light';

	/** Row height for both grids */
	export let rowHeight: number = 36;

	/** Enable state persistence */
	export let persistState: boolean = true;

	/** Loading state for master grid */
	export let masterLoading: boolean = false;

	/** Show detail grid placeholder when no master row selected */
	export let showDetailPlaceholder: boolean = true;

	/** Detail placeholder message */
	export let detailPlaceholderText: string = 'Select a row above to view details';

	// ==================== Internal State ====================

	let masterContainer: HTMLElement;
	let detailContainer: HTMLElement;
	let masterApi: GridApi | null = null;
	let detailApi: GridApi | null = null;

	let selectedMasterRow: any = null;
	let detailData: any[] = [];
	let detailLoading: boolean = false;
	let isDarkMode: boolean = false;

	// Get theme object
	$: themePreset = typeof theme === 'string' ? getTheme(theme) : theme;
	$: isDarkMode = themePreset.isDark || (typeof document !== 'undefined' && document.documentElement.classList.contains('dark'));

	// ==================== Master Grid ====================

	function buildMasterGridOptions(): GridOptions {
		return {
			theme: 'legacy',  // Use legacy CSS themes
			columnDefs: masterColumnDefs,
			rowData: masterData,
			rowHeight,
			headerHeight: 40,
			rowSelection: 'single',
			suppressRowClickSelection: false,
			animateRows: true,

			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				minWidth: 50
			},

			onGridReady: (params) => {
				masterApi = params.api;

				// Restore state if available
				if (persistState) {
					const savedState = loadStateFromStorage(masterGridId);
					if (savedState) {
						restoreGridState(
							masterApi,
							masterContainer,
							savedState,
							linkField,
							false,
							rowHeight
						);
					}
				}

				dispatch('masterGridReady', params);
			},

			onSelectionChanged: handleMasterSelectionChanged,
			onRowClicked: handleMasterRowClicked
		};
	}

	async function handleMasterSelectionChanged(event: SelectionChangedEvent) {
		if (!masterApi) return;

		const selectedRows = masterApi.getSelectedRows();
		if (selectedRows.length > 0) {
			selectedMasterRow = selectedRows[0];
			await loadDetailData(selectedMasterRow);
		} else {
			selectedMasterRow = null;
			detailData = [];
		}

		// Save state
		if (persistState) {
			const state = captureGridState(masterApi, masterContainer, linkField);
			saveStateToStorage(masterGridId, state);
		}

		dispatch('masterSelectionChanged', {
			selectedRow: selectedMasterRow,
			detailData
		});
	}

	function handleMasterRowClicked(event: RowClickedEvent) {
		dispatch('masterRowClicked', event);
	}

	// ==================== Detail Grid ====================

	function buildDetailGridOptions(): GridOptions {
		return {
			theme: 'legacy',  // Use legacy CSS themes
			columnDefs: detailColumnDefs,
			rowData: detailData,
			rowHeight,
			headerHeight: 40,
			rowSelection: 'multiple',
			animateRows: true,

			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				minWidth: 50
			},

			onGridReady: (params) => {
				detailApi = params.api;

				// Restore state if available
				if (persistState) {
					const savedState = loadStateFromStorage(detailGridId);
					if (savedState) {
						restoreGridState(
							detailApi,
							detailContainer,
							savedState,
							linkField,
							false,
							rowHeight
						);
					}
				}

				dispatch('detailGridReady', params);
			},

			onSelectionChanged: handleDetailSelectionChanged
		};
	}

	async function loadDetailData(masterRow: any) {
		if (!masterRow) {
			detailData = [];
			return;
		}

		detailLoading = true;

		try {
			const result = detailDataFn(masterRow);
			detailData = result instanceof Promise ? await result : result;

			// Update detail grid
			if (detailApi) {
				detailApi.setGridOption('rowData', detailData);
			}
		} catch (error) {
			console.error('MasterDetail: Failed to load detail data', error);
			detailData = [];
			dispatch('detailError', { error, masterRow });
		} finally {
			detailLoading = false;
		}
	}

	function handleDetailSelectionChanged(event: SelectionChangedEvent) {
		if (!detailApi) return;

		const selectedRows = detailApi.getSelectedRows();

		// Save state
		if (persistState) {
			const state = captureGridState(detailApi, detailContainer, linkField);
			saveStateToStorage(detailGridId, state);
		}

		dispatch('detailSelectionChanged', {
			masterRow: selectedMasterRow,
			selectedDetailRows: selectedRows
		} as MasterDetailSelectEvent);
	}

	// ==================== Public API ====================

	/** Get master grid API */
	export function getMasterApi(): GridApi | null {
		return masterApi;
	}

	/** Get detail grid API */
	export function getDetailApi(): GridApi | null {
		return detailApi;
	}

	/** Get selected master row */
	export function getSelectedMasterRow(): any {
		return selectedMasterRow;
	}

	/** Get detail data */
	export function getDetailData(): any[] {
		return detailData;
	}

	/** Refresh master data */
	export function refreshMasterData(data: any[]): void {
		if (masterApi) {
			masterApi.setGridOption('rowData', data);
		}
	}

	/** Refresh detail data */
	export async function refreshDetailData(): Promise<void> {
		if (selectedMasterRow) {
			await loadDetailData(selectedMasterRow);
		}
	}

	/** Select master row by ID */
	export function selectMasterRow(id: any): void {
		if (!masterApi) return;

		masterApi.forEachNode((node) => {
			if (node.data?.[linkField] === id) {
				node.setSelected(true, true);
			}
		});
	}

	/** Clear all selections */
	export function clearSelections(): void {
		masterApi?.deselectAll();
		detailApi?.deselectAll();
		selectedMasterRow = null;
		detailData = [];
	}

	/** Export master data to CSV */
	export function exportMasterToCsv(fileName?: string): void {
		masterApi?.exportDataAsCsv({
			fileName: fileName || `${masterGridId}-export.csv`
		});
	}

	/** Export detail data to CSV */
	export function exportDetailToCsv(fileName?: string): void {
		detailApi?.exportDataAsCsv({
			fileName: fileName || `${detailGridId}-export.csv`
		});
	}

	// ==================== Reactive Updates ====================

	$: if (masterApi && masterData) {
		masterApi.setGridOption('rowData', masterData);
	}

	$: if (masterApi && masterColumnDefs) {
		masterApi.setGridOption('columnDefs', masterColumnDefs);
	}

	$: if (detailApi && detailColumnDefs) {
		detailApi.setGridOption('columnDefs', detailColumnDefs);
	}

	// ==================== Lifecycle ====================

	onMount(() => {
		if (masterContainer) {
			createGrid(masterContainer, buildMasterGridOptions());
		}
		if (detailContainer) {
			createGrid(detailContainer, buildDetailGridOptions());
		}
	});

	onDestroy(() => {
		// Save states before destroy
		if (masterApi && persistState) {
			const state = captureGridState(masterApi, masterContainer, linkField);
			saveStateToStorage(masterGridId, state);
		}
		if (detailApi && persistState) {
			const state = captureGridState(detailApi, detailContainer, linkField);
			saveStateToStorage(detailGridId, state);
		}

		// Destroy grids
		masterApi?.destroy();
		detailApi?.destroy();
		masterApi = null;
		detailApi = null;
	});
</script>

<div class="master-detail-container" class:dark={isDarkMode}>
	<!-- Master Grid Section -->
	<div class="master-section">
		{#if masterTitle}
			<div class="section-header">
				<h3 class="section-title">{masterTitle}</h3>
				<slot name="master-actions" />
			</div>
		{/if}

		<div class="grid-wrapper" style="height: {masterHeight};">
			{#if masterLoading}
				<div class="loading-overlay">
					<div class="loading-spinner"></div>
					<span>Loading...</span>
				</div>
			{/if}

			<div
				bind:this={masterContainer}
				class="ag-theme-quartz {isDarkMode ? 'ag-theme-quartz-dark' : ''} grid-instance"
			></div>
		</div>
	</div>

	<!-- Divider -->
	<div class="section-divider"></div>

	<!-- Detail Grid Section -->
	<div class="detail-section">
		{#if detailTitle}
			<div class="section-header">
				<h3 class="section-title">
					{detailTitle}
					{#if selectedMasterRow}
						<span class="detail-context">
							({selectedMasterRow[linkField]})
						</span>
					{/if}
				</h3>
				<slot name="detail-actions" />
			</div>
		{/if}

		<div class="grid-wrapper" style="height: {detailHeight};">
			{#if detailLoading}
				<div class="loading-overlay">
					<div class="loading-spinner"></div>
					<span>Loading details...</span>
				</div>
			{:else if !selectedMasterRow && showDetailPlaceholder}
				<div class="placeholder">
					<svg class="placeholder-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
							d="M4 6h16M4 12h16M4 18h7" />
					</svg>
					<span>{detailPlaceholderText}</span>
				</div>
			{:else}
				<div
					bind:this={detailContainer}
					class="ag-theme-quartz {isDarkMode ? 'ag-theme-quartz-dark' : ''} grid-instance"
				></div>
			{/if}
		</div>
	</div>
</div>

<style>
	.master-detail-container {
		display: flex;
		flex-direction: column;
		gap: 16px;
		width: 100%;
	}

	.section-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 8px;
	}

	.section-title {
		margin: 0;
		font-size: 14px;
		font-weight: 600;
		color: #111827;
	}

	.dark .section-title {
		color: #f9fafb;
	}

	.detail-context {
		font-weight: 400;
		color: #6b7280;
	}

	.dark .detail-context {
		color: #9ca3af;
	}

	.grid-wrapper {
		position: relative;
		width: 100%;
		border: 1px solid #e5e7eb;
		border-radius: 8px;
		overflow: hidden;
	}

	.dark .grid-wrapper {
		border-color: #374151;
	}

	.grid-instance {
		width: 100%;
		height: 100%;
	}

	.section-divider {
		height: 1px;
		background: #e5e7eb;
		margin: 8px 0;
	}

	.dark .section-divider {
		background: #374151;
	}

	.loading-overlay {
		position: absolute;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		background: rgba(255, 255, 255, 0.9);
		z-index: 10;
		font-size: 14px;
		color: #6b7280;
	}

	.dark .loading-overlay {
		background: rgba(31, 41, 55, 0.9);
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

	.placeholder {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		height: 100%;
		color: #9ca3af;
		gap: 8px;
	}

	.placeholder-icon {
		width: 48px;
		height: 48px;
		opacity: 0.5;
	}

	/* AG Grid Theme Overrides */
	:global(.master-detail-container .ag-theme-quartz) {
		--ag-header-background-color: #f3f4f6;
		--ag-odd-row-background-color: #fafafa;
		--ag-row-hover-color: #e5e7eb;
		--ag-selected-row-background-color: #dbeafe;
		--ag-font-size: 13px;
	}

	:global(.master-detail-container .ag-theme-quartz-dark) {
		--ag-background-color: #1f2937;
		--ag-header-background-color: #374151;
		--ag-odd-row-background-color: #111827;
		--ag-row-hover-color: #4b5563;
		--ag-selected-row-background-color: #1e3a5f;
		--ag-foreground-color: #e5e7eb;
	}

	:global(.master-detail-container .ag-row) {
		transition: background-color 0.15s ease;
	}

	:global(.master-detail-container .ag-cell-focus) {
		outline: 2px solid #3b82f6 !important;
		outline-offset: -2px;
	}
</style>
