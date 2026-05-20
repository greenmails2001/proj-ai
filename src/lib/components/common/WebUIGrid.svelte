<script lang="ts">
	/**
	 * WebUIGrid - Enhanced AG Grid wrapper for Open WebUI
	 *
	 * Features (mimicking AG Grid Enterprise):
	 * - State preservation (scroll position, expanded rows, selection, sort, filter)
	 * - Tree data with expand/collapse
	 * - Auto-restore state on data refresh
	 * - Dark mode support
	 * - Virtual scrolling optimization
	 * - Database-driven configuration (NEW in v1.1.0)
	 *
	 * @author HBC AI Team
	 * @version 1.1.0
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
		type CellClickedEvent,
		type SelectionChangedEvent,
		type SortChangedEvent,
		type FilterChangedEvent,
		type FirstDataRenderedEvent
	} from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';
	import {
		fetchConfigByType,
		mergeGridProps,
		DEFAULT_GRID_PROPS,
		onConfigUpdate,
		type UIComponentConfig
	} from '$lib/ui';

	// Register AG Grid modules
	ModuleRegistry.registerModules([AllCommunityModule]);

	const dispatch = createEventDispatcher();

	// ==================== Database Config ====================

	/** Load default props from database (Admin UI Components settings) */
	export let useDbConfig: boolean = false;

	/** Database config (loaded internally or passed from parent) */
	let dbConfig: UIComponentConfig | null = null;

	/** Config loading state */
	let configLoading = false;

	// ==================== Props ====================

	/** Unique ID for state persistence (localStorage key) */
	export let gridId: string = 'webui-grid-default';

	/** Column definitions */
	export let columnDefs: ColDef[] = [];

	/** Row data */
	export let rowData: any[] = [];

	/** Row height in pixels */
	export let rowHeight: number = 36;

	/** Header height in pixels */
	export let headerHeight: number = 40;

	/** Grid height (CSS value) */
	export let height: string = '400px';

	/** Enable row selection */
	export let rowSelection: 'single' | 'multiple' | null = 'single';

	/** Enable tree data mode */
	export let treeData: boolean = false;

	/** Field name for tree hierarchy (children array) - used by tree data mode */
	// eslint-disable-next-line @typescript-eslint/no-unused-vars
	const _treeChildrenField: string = 'children'; // Reserved for future use

	/** Field name for node ID (for state persistence) */
	export let nodeIdField: string = 'id';

	/** Auto-expand tree levels (0 = all collapsed, -1 = all expanded) */
	export let defaultExpandLevel: number = 2;

	/** Preserve state on data refresh */
	export let preserveState: boolean = true;

	/** Persist state to localStorage */
	export let persistState: boolean = true;

	/** Debounce scroll events (ms) */
	export let scrollDebounce: number = 100;

	/** Custom grid options (merged with defaults) */
	export let gridOptions: Partial<GridOptions> = {};

	/** Loading state */
	export let loading: boolean = false;

	// ==================== Internal State ====================

	let gridContainer: HTMLElement;
	let gridApi: GridApi | null = null;
	let isDarkMode = false;

	// State preservation
	interface GridState {
		scrollTop: number;
		scrollLeft: number;
		expandedNodes: string[];
		selectedNodes: string[];
		sortModel: any[];
		filterModel: any;
		focusedCell: { rowIndex: number; colId: string } | null;
	}

	let savedState: GridState = {
		scrollTop: 0,
		scrollLeft: 0,
		expandedNodes: [],
		selectedNodes: [],
		sortModel: [],
		filterModel: {},
		focusedCell: null
	};

	let isRestoringState = false;
	let scrollDebounceTimer: ReturnType<typeof setTimeout> | null = null;

	// ==================== Dark Mode Detection ====================

	$: {
		if (typeof document !== 'undefined') {
			isDarkMode = document.documentElement.classList.contains('dark');
		}
	}

	// ==================== State Management ====================

	function getStorageKey(): string {
		return `webui-grid-state-${gridId}`;
	}

	function saveStateToStorage(): void {
		if (!persistState) return;
		try {
			localStorage.setItem(getStorageKey(), JSON.stringify(savedState));
		} catch (e) {
			console.warn('WebUIGrid: Failed to save state to localStorage', e);
		}
	}

	function loadStateFromStorage(): GridState | null {
		if (!persistState) return null;
		try {
			const stored = localStorage.getItem(getStorageKey());
			if (stored) {
				return JSON.parse(stored);
			}
		} catch (e) {
			console.warn('WebUIGrid: Failed to load state from localStorage', e);
		}
		return null;
	}

	function captureCurrentState(): void {
		if (!gridApi || isRestoringState) return;

		// Capture scroll position
		const verticalRange = gridApi.getVerticalPixelRange();
		savedState.scrollTop = verticalRange?.top || 0;

		// Capture horizontal scroll (via DOM)
		const viewport = gridContainer?.querySelector('.ag-body-viewport');
		savedState.scrollLeft = viewport?.scrollLeft || 0;

		// Capture expanded nodes (for tree data)
		if (treeData) {
			savedState.expandedNodes = [];
			gridApi.forEachNode((node) => {
				if (node.expanded && node.data?.[nodeIdField]) {
					savedState.expandedNodes.push(String(node.data[nodeIdField]));
				}
			});
		}

		// Capture selected nodes
		const selectedNodes = gridApi.getSelectedNodes();
		savedState.selectedNodes = selectedNodes
			.filter((n) => n.data?.[nodeIdField])
			.map((n) => String(n.data[nodeIdField]));

		// Capture sort model
		savedState.sortModel = gridApi.getColumnState()
			?.filter((c) => c.sort)
			.map((c) => ({ colId: c.colId, sort: c.sort, sortIndex: c.sortIndex })) || [];

		// Capture filter model
		savedState.filterModel = gridApi.getFilterModel() || {};

		// Capture focused cell
		const focusedCell = gridApi.getFocusedCell();
		savedState.focusedCell = focusedCell
			? { rowIndex: focusedCell.rowIndex, colId: focusedCell.column.getColId() }
			: null;

		// Persist to storage
		saveStateToStorage();
	}

	function restoreState(): void {
		if (!gridApi || !preserveState) return;

		isRestoringState = true;

		try {
			// Restore expanded nodes (for tree data)
			if (treeData && savedState.expandedNodes.length > 0) {
				gridApi.forEachNode((node) => {
					if (node.data?.[nodeIdField]) {
						const nodeId = String(node.data[nodeIdField]);
						const shouldExpand = savedState.expandedNodes.includes(nodeId);
						if (node.expanded !== shouldExpand) {
							node.setExpanded(shouldExpand);
						}
					}
				});
			}

			// Restore selection
			if (savedState.selectedNodes.length > 0) {
				gridApi.forEachNode((node) => {
					if (node.data?.[nodeIdField]) {
						const nodeId = String(node.data[nodeIdField]);
						if (savedState.selectedNodes.includes(nodeId)) {
							node.setSelected(true, false, 'api');
						}
					}
				});
			}

			// Restore sort (via column state)
			if (savedState.sortModel.length > 0) {
				const currentState = gridApi.getColumnState() || [];
				const newState = currentState.map((col) => {
					const sortInfo = savedState.sortModel.find((s) => s.colId === col.colId);
					return {
						...col,
						sort: sortInfo?.sort || null,
						sortIndex: sortInfo?.sortIndex ?? null
					};
				});
				gridApi.applyColumnState({ state: newState, applyOrder: false });
			}

			// Restore filter
			if (Object.keys(savedState.filterModel).length > 0) {
				gridApi.setFilterModel(savedState.filterModel);
			}

			// Restore scroll position (with delay to ensure rows are rendered)
			setTimeout(() => {
				if (gridApi && savedState.scrollTop > 0) {
					// Use ensureIndexVisible to get close to position
					const approxRow = Math.floor(savedState.scrollTop / rowHeight);
					const firstDisplayed = gridApi.getFirstDisplayedRowIndex();
					const lastDisplayed = gridApi.getLastDisplayedRowIndex();

					if (approxRow < firstDisplayed || approxRow > lastDisplayed) {
						gridApi.ensureIndexVisible(approxRow, 'top');
					}

					// Fine-tune with exact pixel position
					const viewport = gridContainer?.querySelector('.ag-body-viewport');
					if (viewport) {
						viewport.scrollTop = savedState.scrollTop;
						viewport.scrollLeft = savedState.scrollLeft;
					}
				}

				// Restore focused cell
				if (savedState.focusedCell) {
					gridApi?.setFocusedCell(
						savedState.focusedCell.rowIndex,
						savedState.focusedCell.colId
					);
				}

				isRestoringState = false;
			}, 50);
		} catch (e) {
			console.warn('WebUIGrid: Failed to restore state', e);
			isRestoringState = false;
		}
	}

	// ==================== Event Handlers ====================

	function handleScroll(): void {
		if (scrollDebounceTimer) {
			clearTimeout(scrollDebounceTimer);
		}
		scrollDebounceTimer = setTimeout(() => {
			captureCurrentState();
		}, scrollDebounce);
	}

	function handleRowClicked(event: RowClickedEvent): void {
		dispatch('rowClicked', event);
	}

	function handleCellClicked(event: CellClickedEvent): void {
		dispatch('cellClicked', event);
		captureCurrentState();
	}

	function handleSelectionChanged(event: SelectionChangedEvent): void {
		captureCurrentState();
		dispatch('selectionChanged', {
			selectedRows: gridApi?.getSelectedRows() || [],
			selectedNodes: gridApi?.getSelectedNodes() || []
		});
	}

	function handleSortChanged(event: SortChangedEvent): void {
		captureCurrentState();
		dispatch('sortChanged', event);
	}

	function handleFilterChanged(event: FilterChangedEvent): void {
		captureCurrentState();
		dispatch('filterChanged', event);
	}

	function handleFirstDataRendered(event: FirstDataRenderedEvent): void {
		// Restore state after first data render
		restoreState();
		dispatch('firstDataRendered', event);
	}

	function handleRowGroupOpened(event: any): void {
		captureCurrentState();
		dispatch('rowGroupOpened', event);
	}

	// ==================== Grid Configuration ====================

	function buildGridOptions(): GridOptions {
		const baseOptions: GridOptions = {
			theme: 'legacy',  // Use legacy CSS themes (ag-grid.css) instead of Theming API
			columnDefs,
			rowData,
			rowHeight,
			headerHeight,
			rowSelection: rowSelection || undefined,
			suppressRowClickSelection: false,
			suppressCellFocus: false,
			animateRows: true,
			enableCellTextSelection: true,
			ensureDomOrder: true,

			// Default column options
			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				suppressMovable: false,
				minWidth: 50
			},

			// Tree data configuration
			...(treeData && {
				treeData: false, // We handle tree manually since Enterprise is needed
				groupDefaultExpanded: defaultExpandLevel
			}),

			// Events
			onGridReady: (params) => {
				gridApi = params.api;

				// Load persisted state
				const storedState = loadStateFromStorage();
				if (storedState) {
					savedState = storedState;
				}

				// Setup scroll listener
				const viewport = gridContainer?.querySelector('.ag-body-viewport');
				if (viewport) {
					viewport.addEventListener('scroll', handleScroll, { passive: true });
				}

				dispatch('gridReady', params);
			},

			onFirstDataRendered: handleFirstDataRendered,
			onRowClicked: handleRowClicked,
			onCellClicked: handleCellClicked,
			onSelectionChanged: handleSelectionChanged,
			onSortChanged: handleSortChanged,
			onFilterChanged: handleFilterChanged,
			onRowGroupOpened: handleRowGroupOpened,

			// Loading overlay
			...(loading && {
				overlayLoadingTemplate: '<span class="ag-overlay-loading-center">Loading...</span>'
			})
		};

		// Merge with custom options
		return { ...baseOptions, ...gridOptions };
	}

	// ==================== Public API ====================

	/** Get the AG Grid API instance */
	export function getApi(): GridApi | null {
		return gridApi;
	}

	/** Refresh data while preserving state */
	export function refreshData(newData: any[]): void {
		if (!gridApi) return;

		// Capture current state before refresh
		captureCurrentState();

		// Update data
		gridApi.setGridOption('rowData', newData);

		// State will be restored in onFirstDataRendered
	}

	/** Force capture current state */
	export function captureState(): void {
		captureCurrentState();
	}

	/** Clear all saved state */
	export function clearState(): void {
		savedState = {
			scrollTop: 0,
			scrollLeft: 0,
			expandedNodes: [],
			selectedNodes: [],
			sortModel: [],
			filterModel: {},
			focusedCell: null
		};
		if (persistState) {
			localStorage.removeItem(getStorageKey());
		}
	}

	/** Expand all tree nodes */
	export function expandAll(): void {
		gridApi?.expandAll();
		captureCurrentState();
	}

	/** Collapse all tree nodes */
	export function collapseAll(): void {
		gridApi?.collapseAll();
		captureCurrentState();
	}

	/** Ensure a row is visible */
	export function ensureRowVisible(nodeId: string, position: 'top' | 'middle' | 'bottom' = 'middle'): void {
		if (!gridApi) return;
		gridApi.forEachNode((node) => {
			if (node.data?.[nodeIdField] === nodeId) {
				gridApi?.ensureNodeVisible(node, position);
			}
		});
	}

	/** Get selected rows */
	export function getSelectedRows(): any[] {
		return gridApi?.getSelectedRows() || [];
	}

	/** Select rows by ID */
	export function selectRows(nodeIds: string[]): void {
		if (!gridApi) return;
		gridApi.deselectAll();
		gridApi.forEachNode((node) => {
			if (node.data?.[nodeIdField] && nodeIds.includes(String(node.data[nodeIdField]))) {
				node.setSelected(true);
			}
		});
	}

	/** Export to CSV */
	export function exportToCsv(fileName?: string): void {
		gridApi?.exportDataAsCsv({
			fileName: fileName || `${gridId}-export.csv`
		});
	}

	/** Export to Excel with styling */
	export async function exportToExcel(options?: import('./grid/utils').ExcelExportOptions): Promise<void> {
		if (!gridApi) return;

		const { exportToExcel: exportToExcelUtil } = await import('./grid/utils');
		await exportToExcelUtil(gridApi, {
			fileName: `${gridId}-export.xlsx`,
			...options
		});
	}

	/** Get current database config (if useDbConfig is enabled) */
	export function getDbConfig(): UIComponentConfig | null {
		return dbConfig;
	}

	/** Refresh config from database */
	export async function refreshDbConfig(): Promise<void> {
		await loadDbConfig();
		// Re-create grid with new settings if needed
		if (gridApi && dbConfig) {
			// Apply theme config if available
			const themeConfig = dbConfig.theme_config || {};
			if (themeConfig.accentColor) {
				gridContainer?.style.setProperty('--webui-grid-accent', themeConfig.accentColor);
			}
		}
	}

	// ==================== Reactive Updates ====================

	$: if (gridApi && rowData) {
		// Capture state before data change
		if (preserveState && !isRestoringState) {
			captureCurrentState();
		}
		gridApi.setGridOption('rowData', rowData);
	}

	$: if (gridApi && columnDefs) {
		gridApi.setGridOption('columnDefs', columnDefs);
	}

	// ==================== Database Config Loading ====================

	async function loadDbConfig(): Promise<void> {
		if (!useDbConfig) return;

		configLoading = true;
		try {
			dbConfig = await fetchConfigByType('grid');
			if (dbConfig) {
				// Apply database defaults to props that weren't explicitly set
				const merged = mergeGridProps(dbConfig, {
					gridId,
					columnDefs,
					rowData,
					rowHeight,
					headerHeight,
					height,
					rowSelection,
					treeData,
					nodeIdField,
					defaultExpandLevel,
					preserveState,
					persistState,
					scrollDebounce,
					gridOptions,
					loading
				});

				// Update local props from merged config
				// Only update if the prop wasn't explicitly set (still has default value)
				if (rowHeight === 36 && merged.rowHeight !== 36) rowHeight = merged.rowHeight;
				if (headerHeight === 40 && merged.headerHeight !== 40) headerHeight = merged.headerHeight;
				if (height === '400px' && merged.height !== '400px') height = merged.height;
				if (scrollDebounce === 100 && merged.scrollDebounce !== 100)
					scrollDebounce = merged.scrollDebounce;

				dispatch('configLoaded', { config: dbConfig });
			}
		} catch (e) {
			console.warn('WebUIGrid: Failed to load config from database', e);
		} finally {
			configLoading = false;
		}
	}

	// ==================== Lifecycle ====================

	// Subscription to config updates from Admin UI
	let configUpdateUnsubscribe: (() => void) | null = null;

	onMount(async () => {
		// Load database config first if enabled
		if (useDbConfig) {
			await loadDbConfig();

			// Subscribe to config updates from Admin UI
			configUpdateUnsubscribe = onConfigUpdate.subscribe((event) => {
				if (event && event.componentType === 'grid') {
					// Config was updated by Admin, refresh this component
					loadDbConfig().then(() => {
						dispatch('configReloaded', { config: dbConfig, trigger: 'adminUpdate' });
					});
				}
			});
		}

		if (gridContainer) {
			createGrid(gridContainer, buildGridOptions());
		}
	});

	onDestroy(() => {
		// Cleanup config update subscription
		if (configUpdateUnsubscribe) {
			configUpdateUnsubscribe();
		}

		// Save state before destroy
		captureCurrentState();

		// Cleanup scroll listener
		const viewport = gridContainer?.querySelector('.ag-body-viewport');
		if (viewport) {
			viewport.removeEventListener('scroll', handleScroll);
		}

		// Cleanup debounce timer
		if (scrollDebounceTimer) {
			clearTimeout(scrollDebounceTimer);
		}

		// Destroy grid
		if (gridApi) {
			gridApi.destroy();
			gridApi = null;
		}
	});
</script>

<div class="webui-grid-wrapper" style="height: {height};">
	{#if loading}
		<div class="webui-grid-loading">
			<div class="loading-spinner"></div>
			<span>Loading...</span>
		</div>
	{/if}

	<div
		bind:this={gridContainer}
		class="ag-theme-quartz webui-grid {isDarkMode ? 'ag-theme-quartz-dark' : ''}"
		style="width: 100%; height: 100%;"
	></div>
</div>

<style>
	.webui-grid-wrapper {
		position: relative;
		width: 100%;
	}

	.webui-grid-loading {
		position: absolute;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		background: rgba(255, 255, 255, 0.8);
		z-index: 10;
		font-size: 14px;
		color: #6b7280;
	}

	:global(.dark) .webui-grid-loading {
		background: rgba(31, 41, 55, 0.8);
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

	/* AG Grid Theme Overrides */
	:global(.webui-grid.ag-theme-quartz) {
		--ag-header-background-color: #f3f4f6;
		--ag-odd-row-background-color: #fafafa;
		--ag-row-hover-color: #e5e7eb;
		--ag-selected-row-background-color: #dbeafe;
		--ag-font-size: 13px;
		--ag-grid-size: 4px;
		--ag-list-item-height: 28px;
	}

	:global(.webui-grid.ag-theme-quartz-dark) {
		--ag-background-color: #1f2937;
		--ag-header-background-color: #374151;
		--ag-odd-row-background-color: #111827;
		--ag-row-hover-color: #4b5563;
		--ag-selected-row-background-color: #1e3a5f;
		--ag-foreground-color: #e5e7eb;
		--ag-secondary-foreground-color: #9ca3af;
		--ag-font-size: 13px;
	}

	/* Smooth scrolling */
	:global(.webui-grid .ag-body-viewport) {
		scroll-behavior: auto; /* Don't use smooth - causes issues with position restore */
	}

	/* Row transitions */
	:global(.webui-grid .ag-row) {
		transition: background-color 0.15s ease;
	}

	/* Cell focus indicator */
	:global(.webui-grid .ag-cell-focus) {
		outline: 2px solid #3b82f6 !important;
		outline-offset: -2px;
	}

	/* Header styling */
	:global(.webui-grid .ag-header-cell) {
		font-weight: 500;
	}

	/* Sort indicator */
	:global(.webui-grid .ag-sort-indicator-icon) {
		color: #3b82f6;
	}

	/* Filter icon */
	:global(.webui-grid .ag-icon-filter) {
		color: #6b7280;
	}

	:global(.webui-grid .ag-header-cell-filtered .ag-icon-filter) {
		color: #3b82f6;
	}

	/* Resize handle */
	:global(.webui-grid .ag-header-cell-resize) {
		cursor: col-resize;
	}

	/* Loading overlay */
	:global(.webui-grid .ag-overlay-loading-center) {
		padding: 16px 24px;
		background: white;
		border-radius: 8px;
		box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
	}

	:global(.dark .webui-grid .ag-overlay-loading-center) {
		background: #374151;
		color: #e5e7eb;
	}

	/* No rows overlay */
	:global(.webui-grid .ag-overlay-no-rows-center) {
		color: #9ca3af;
	}
</style>
