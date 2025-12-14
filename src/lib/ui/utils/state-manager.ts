/**
 * WebUI Shared Library - State Manager
 *
 * Centralized state management for grid components with localStorage persistence.
 * Handles scroll position, selection, expansion, sort, and filter state.
 *
 * @version 1.0.0
 */

import type { GridState, SortModelItem, FocusedCellState } from '../core/types';
import type { GridApi } from 'ag-grid-community';

// ==================== Storage Keys ====================

const STORAGE_PREFIX = 'webui-grid-state-';
const TREE_STORAGE_PREFIX = 'webui-tree-state-';

// ==================== Default State ====================

export function createDefaultGridState(): GridState {
	return {
		scrollTop: 0,
		scrollLeft: 0,
		expandedNodes: [],
		selectedNodes: [],
		sortModel: [],
		filterModel: {},
		focusedCell: null
	};
}

// ==================== Storage Operations ====================

/**
 * Get storage key for a grid
 *
 * @param gridId - Unique grid identifier
 * @param isTree - Whether this is a tree grid
 * @returns Storage key string
 */
export function getStorageKey(gridId: string, isTree: boolean = false): string {
	const prefix = isTree ? TREE_STORAGE_PREFIX : STORAGE_PREFIX;
	return `${prefix}${gridId}`;
}

/**
 * Save state to localStorage
 *
 * @param gridId - Unique grid identifier
 * @param state - Grid state to save
 * @param isTree - Whether this is a tree grid
 * @returns Success boolean
 */
export function saveStateToStorage(
	gridId: string,
	state: GridState,
	isTree: boolean = false
): boolean {
	try {
		const key = getStorageKey(gridId, isTree);
		localStorage.setItem(key, JSON.stringify(state));
		return true;
	} catch (e) {
		console.warn(`WebUI StateManager: Failed to save state for ${gridId}`, e);
		return false;
	}
}

/**
 * Load state from localStorage
 *
 * @param gridId - Unique grid identifier
 * @param isTree - Whether this is a tree grid
 * @returns Loaded state or null
 */
export function loadStateFromStorage(
	gridId: string,
	isTree: boolean = false
): GridState | null {
	try {
		const key = getStorageKey(gridId, isTree);
		const stored = localStorage.getItem(key);
		if (stored) {
			return JSON.parse(stored) as GridState;
		}
	} catch (e) {
		console.warn(`WebUI StateManager: Failed to load state for ${gridId}`, e);
	}
	return null;
}

/**
 * Clear state from localStorage
 *
 * @param gridId - Unique grid identifier
 * @param isTree - Whether this is a tree grid
 */
export function clearStateFromStorage(
	gridId: string,
	isTree: boolean = false
): void {
	try {
		const key = getStorageKey(gridId, isTree);
		localStorage.removeItem(key);
	} catch (e) {
		console.warn(`WebUI StateManager: Failed to clear state for ${gridId}`, e);
	}
}

/**
 * Clear all grid states from localStorage
 */
export function clearAllStates(): void {
	try {
		const keys = Object.keys(localStorage);
		for (const key of keys) {
			if (key.startsWith(STORAGE_PREFIX) || key.startsWith(TREE_STORAGE_PREFIX)) {
				localStorage.removeItem(key);
			}
		}
	} catch (e) {
		console.warn('WebUI StateManager: Failed to clear all states', e);
	}
}

// ==================== State Capture ====================

/**
 * Capture current state from AG Grid API
 *
 * @param gridApi - AG Grid API instance
 * @param gridContainer - Grid container element
 * @param nodeIdField - Field name for node ID
 * @param isTreeData - Whether tree data mode is enabled
 * @returns Captured grid state
 */
export function captureGridState(
	gridApi: GridApi,
	gridContainer: HTMLElement | null,
	nodeIdField: string = 'id',
	isTreeData: boolean = false
): GridState {
	const state = createDefaultGridState();

	// Capture scroll position
	const verticalRange = gridApi.getVerticalPixelRange();
	state.scrollTop = verticalRange?.top || 0;

	// Capture horizontal scroll via DOM
	const viewport = gridContainer?.querySelector('.ag-body-viewport');
	state.scrollLeft = (viewport as HTMLElement)?.scrollLeft || 0;

	// Capture expanded nodes (for tree data)
	if (isTreeData) {
		gridApi.forEachNode((node) => {
			if (node.expanded && node.data?.[nodeIdField]) {
				state.expandedNodes.push(String(node.data[nodeIdField]));
			}
		});
	}

	// Capture selected nodes
	const selectedNodes = gridApi.getSelectedNodes();
	state.selectedNodes = selectedNodes
		.filter((n) => n.data?.[nodeIdField])
		.map((n) => String(n.data[nodeIdField]));

	// Capture sort model
	const columnState = gridApi.getColumnState();
	state.sortModel = columnState
		?.filter((c) => c.sort)
		.map((c) => ({
			colId: c.colId,
			sort: c.sort as 'asc' | 'desc' | null,
			sortIndex: c.sortIndex
		})) || [];

	// Capture filter model
	state.filterModel = gridApi.getFilterModel() || {};

	// Capture focused cell
	const focusedCell = gridApi.getFocusedCell();
	state.focusedCell = focusedCell
		? {
				rowIndex: focusedCell.rowIndex,
				colId: focusedCell.column.getColId()
		  }
		: null;

	return state;
}

// ==================== State Restoration ====================

/**
 * Restore state to AG Grid
 *
 * @param gridApi - AG Grid API instance
 * @param gridContainer - Grid container element
 * @param state - State to restore
 * @param nodeIdField - Field name for node ID
 * @param isTreeData - Whether tree data mode is enabled
 * @param rowHeight - Row height for scroll calculation
 */
export function restoreGridState(
	gridApi: GridApi,
	gridContainer: HTMLElement | null,
	state: GridState,
	nodeIdField: string = 'id',
	isTreeData: boolean = false,
	rowHeight: number = 36
): void {
	// Restore expanded nodes (for tree data)
	if (isTreeData && state.expandedNodes.length > 0) {
		gridApi.forEachNode((node) => {
			if (node.data?.[nodeIdField]) {
				const nodeId = String(node.data[nodeIdField]);
				const shouldExpand = state.expandedNodes.includes(nodeId);
				if (node.expanded !== shouldExpand) {
					node.setExpanded(shouldExpand);
				}
			}
		});
	}

	// Restore selection
	if (state.selectedNodes.length > 0) {
		gridApi.forEachNode((node) => {
			if (node.data?.[nodeIdField]) {
				const nodeId = String(node.data[nodeIdField]);
				if (state.selectedNodes.includes(nodeId)) {
					node.setSelected(true, false, 'api');
				}
			}
		});
	}

	// Restore sort (via column state)
	if (state.sortModel.length > 0) {
		const currentState = gridApi.getColumnState() || [];
		const newState = currentState.map((col) => {
			const sortInfo = state.sortModel.find((s) => s.colId === col.colId);
			return {
				...col,
				sort: sortInfo?.sort || null,
				sortIndex: sortInfo?.sortIndex ?? null
			};
		});
		gridApi.applyColumnState({ state: newState, applyOrder: false });
	}

	// Restore filter
	if (Object.keys(state.filterModel).length > 0) {
		gridApi.setFilterModel(state.filterModel);
	}

	// Restore scroll position (with delay for rendering)
	setTimeout(() => {
		if (state.scrollTop > 0) {
			// Use ensureIndexVisible to get close to position
			const approxRow = Math.floor(state.scrollTop / rowHeight);
			const firstDisplayed = gridApi.getFirstDisplayedRowIndex();
			const lastDisplayed = gridApi.getLastDisplayedRowIndex();

			if (approxRow < firstDisplayed || approxRow > lastDisplayed) {
				gridApi.ensureIndexVisible(approxRow, 'top');
			}

			// Fine-tune with exact pixel position
			const viewport = gridContainer?.querySelector('.ag-body-viewport');
			if (viewport) {
				(viewport as HTMLElement).scrollTop = state.scrollTop;
				(viewport as HTMLElement).scrollLeft = state.scrollLeft;
			}
		}

		// Restore focused cell
		if (state.focusedCell) {
			gridApi.setFocusedCell(state.focusedCell.rowIndex, state.focusedCell.colId);
		}
	}, 50);
}

// ==================== Tree-Specific State ====================

export interface TreeState {
	expandedIds: string[];
	selectedId: string | null;
	scrollPosition: number;
	searchQuery: string;
}

export function createDefaultTreeState(): TreeState {
	return {
		expandedIds: [],
		selectedId: null,
		scrollPosition: 0,
		searchQuery: ''
	};
}

/**
 * Save tree-specific state
 *
 * @param gridId - Unique grid identifier
 * @param state - Tree state to save
 */
export function saveTreeState(gridId: string, state: TreeState): boolean {
	try {
		const key = getStorageKey(gridId, true);
		localStorage.setItem(key, JSON.stringify(state));
		return true;
	} catch (e) {
		console.warn(`WebUI StateManager: Failed to save tree state for ${gridId}`, e);
		return false;
	}
}

/**
 * Load tree-specific state
 *
 * @param gridId - Unique grid identifier
 * @returns Loaded tree state or null
 */
export function loadTreeState(gridId: string): TreeState | null {
	try {
		const key = getStorageKey(gridId, true);
		const stored = localStorage.getItem(key);
		if (stored) {
			return JSON.parse(stored) as TreeState;
		}
	} catch (e) {
		console.warn(`WebUI StateManager: Failed to load tree state for ${gridId}`, e);
	}
	return null;
}

// ==================== Debounced State Save ====================

type DebouncedFunction = (...args: any[]) => void;

const debounceTimers = new Map<string, ReturnType<typeof setTimeout>>();

/**
 * Create a debounced state save function
 *
 * @param gridId - Unique grid identifier
 * @param delay - Debounce delay in ms
 * @param isTree - Whether this is a tree grid
 * @returns Debounced save function
 */
export function createDebouncedSave(
	gridId: string,
	delay: number = 100,
	isTree: boolean = false
): (state: GridState | TreeState) => void {
	return (state: GridState | TreeState) => {
		const existingTimer = debounceTimers.get(gridId);
		if (existingTimer) {
			clearTimeout(existingTimer);
		}

		const timer = setTimeout(() => {
			if (isTree) {
				saveTreeState(gridId, state as TreeState);
			} else {
				saveStateToStorage(gridId, state as GridState, false);
			}
			debounceTimers.delete(gridId);
		}, delay);

		debounceTimers.set(gridId, timer);
	};
}

/**
 * Clear debounce timer for a grid
 *
 * @param gridId - Unique grid identifier
 */
export function clearDebounceTimer(gridId: string): void {
	const timer = debounceTimers.get(gridId);
	if (timer) {
		clearTimeout(timer);
		debounceTimers.delete(gridId);
	}
}

// ==================== State Merge Utilities ====================

/**
 * Merge two grid states, preferring values from the second
 *
 * @param base - Base state
 * @param override - Override state (values take precedence)
 * @returns Merged state
 */
export function mergeGridStates(
	base: GridState,
	override: Partial<GridState>
): GridState {
	return {
		scrollTop: override.scrollTop ?? base.scrollTop,
		scrollLeft: override.scrollLeft ?? base.scrollLeft,
		expandedNodes: override.expandedNodes ?? base.expandedNodes,
		selectedNodes: override.selectedNodes ?? base.selectedNodes,
		sortModel: override.sortModel ?? base.sortModel,
		filterModel: override.filterModel ?? base.filterModel,
		focusedCell: override.focusedCell ?? base.focusedCell
	};
}

/**
 * Check if two states are equal
 *
 * @param state1 - First state
 * @param state2 - Second state
 * @returns Whether states are equal
 */
export function areStatesEqual(state1: GridState, state2: GridState): boolean {
	return JSON.stringify(state1) === JSON.stringify(state2);
}

// ==================== Scroll Preservation Utilities ====================

/**
 * Capture scroll position from a scrollable container
 *
 * @param container - Scrollable HTML element
 * @returns Scroll position { top, left }
 */
export function captureScrollPosition(container: HTMLElement | null): { top: number; left: number } {
	if (!container) {
		return { top: 0, left: 0 };
	}
	return {
		top: container.scrollTop,
		left: container.scrollLeft
	};
}

/**
 * Restore scroll position to a container
 *
 * @param container - Scrollable HTML element
 * @param position - Scroll position to restore
 * @param smooth - Whether to use smooth scrolling
 */
export function restoreScrollPosition(
	container: HTMLElement | null,
	position: { top: number; left: number },
	smooth: boolean = false
): void {
	if (!container) return;

	if (smooth) {
		container.scrollTo({
			top: position.top,
			left: position.left,
			behavior: 'smooth'
		});
	} else {
		container.scrollTop = position.top;
		container.scrollLeft = position.left;
	}
}

/**
 * Execute a function while preserving scroll position
 * Use this when updating tree data that causes re-render
 *
 * @param container - Scrollable HTML element
 * @param fn - Function to execute (can be async)
 * @param delayMs - Delay before restoring scroll (for rendering)
 * @returns Result of fn
 *
 * @example
 * ```ts
 * // When toggling tree expansion:
 * await withScrollPreservation(treeContainer, () => {
 *   expandedIds = toggleNodeExpansion(expandedIds, nodeId);
 *   flatNodes = flattenTree(tree, expandedIds);
 * });
 * ```
 */
export async function withScrollPreservation<T>(
	container: HTMLElement | null,
	fn: () => T | Promise<T>,
	delayMs: number = 0
): Promise<T> {
	const scrollPos = captureScrollPosition(container);

	const result = await fn();

	if (delayMs > 0) {
		setTimeout(() => {
			restoreScrollPosition(container, scrollPos);
		}, delayMs);
	} else {
		// Use requestAnimationFrame for immediate restore after render
		requestAnimationFrame(() => {
			restoreScrollPosition(container, scrollPos);
		});
	}

	return result;
}

/**
 * Create a scroll-preserving wrapper for tree operations
 * Returns functions that automatically preserve scroll
 *
 * @param getContainer - Function that returns the scrollable container
 * @returns Object with wrapped utility functions
 *
 * @example
 * ```svelte
 * <script>
 *   let treeContainer: HTMLElement;
 *   const scrollPreserving = createScrollPreservingOps(() => treeContainer);
 *
 *   function handleToggle(nodeId: string) {
 *     scrollPreserving.toggle(() => {
 *       expandedIds = toggleNodeExpansion(expandedIds, nodeId);
 *       flatNodes = flattenTree(tree, expandedIds);
 *     });
 *   }
 * </script>
 * ```
 */
export function createScrollPreservingOps(getContainer: () => HTMLElement | null) {
	return {
		/**
		 * Execute operation while preserving scroll
		 */
		execute: async <T>(fn: () => T | Promise<T>): Promise<T> => {
			return withScrollPreservation(getContainer(), fn);
		},

		/**
		 * Toggle operation (expand/collapse) with scroll preservation
		 */
		toggle: (fn: () => void): void => {
			const container = getContainer();
			const scrollPos = captureScrollPosition(container);
			fn();
			requestAnimationFrame(() => {
				restoreScrollPosition(container, scrollPos);
			});
		},

		/**
		 * Expand all with scroll preservation
		 */
		expandAll: (fn: () => void): void => {
			const container = getContainer();
			const scrollPos = captureScrollPosition(container);
			fn();
			requestAnimationFrame(() => {
				restoreScrollPosition(container, scrollPos);
			});
		},

		/**
		 * Collapse all with scroll preservation
		 */
		collapseAll: (fn: () => void): void => {
			const container = getContainer();
			// When collapsing all, we might want to scroll to top
			fn();
			requestAnimationFrame(() => {
				if (container) {
					container.scrollTop = 0;
				}
			});
		},

		/**
		 * Search with scroll preservation (scroll to first result)
		 */
		search: (fn: () => number): number => {
			const container = getContainer();
			const resultIndex = fn();
			// After search, scroll to show results (handled separately)
			return resultIndex;
		}
	};
}

/**
 * Scroll to make a specific row visible in a virtual list
 *
 * @param container - Scrollable container
 * @param rowIndex - Index of row to scroll to
 * @param rowHeight - Height of each row in pixels
 * @param position - Where to position the row ('top' | 'center' | 'bottom')
 */
export function scrollToRow(
	container: HTMLElement | null,
	rowIndex: number,
	rowHeight: number,
	position: 'top' | 'center' | 'bottom' = 'center'
): void {
	if (!container) return;

	const containerHeight = container.clientHeight;
	let scrollTop: number;

	switch (position) {
		case 'top':
			scrollTop = rowIndex * rowHeight;
			break;
		case 'bottom':
			scrollTop = (rowIndex + 1) * rowHeight - containerHeight;
			break;
		case 'center':
		default:
			scrollTop = rowIndex * rowHeight - containerHeight / 2 + rowHeight / 2;
			break;
	}

	container.scrollTop = Math.max(0, scrollTop);
}

/**
 * Check if a row is visible in the viewport
 *
 * @param container - Scrollable container
 * @param rowIndex - Index of row to check
 * @param rowHeight - Height of each row
 * @returns Whether the row is fully visible
 */
export function isRowVisible(
	container: HTMLElement | null,
	rowIndex: number,
	rowHeight: number
): boolean {
	if (!container) return false;

	const scrollTop = container.scrollTop;
	const containerHeight = container.clientHeight;
	const rowTop = rowIndex * rowHeight;
	const rowBottom = rowTop + rowHeight;

	return rowTop >= scrollTop && rowBottom <= scrollTop + containerHeight;
}

/**
 * Ensure a row is visible, scrolling only if necessary
 *
 * @param container - Scrollable container
 * @param rowIndex - Index of row to ensure visible
 * @param rowHeight - Height of each row
 * @param padding - Extra padding in pixels
 */
export function ensureRowVisible(
	container: HTMLElement | null,
	rowIndex: number,
	rowHeight: number,
	padding: number = 0
): void {
	if (!container) return;

	const scrollTop = container.scrollTop;
	const containerHeight = container.clientHeight;
	const rowTop = rowIndex * rowHeight;
	const rowBottom = rowTop + rowHeight;

	if (rowTop < scrollTop + padding) {
		// Row is above viewport
		container.scrollTop = rowTop - padding;
	} else if (rowBottom > scrollTop + containerHeight - padding) {
		// Row is below viewport
		container.scrollTop = rowBottom - containerHeight + padding;
	}
	// Otherwise row is already visible, don't scroll
}
