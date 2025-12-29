/**
 * WebUI Shared Library - Main Entry Point
 *
 * Centralized exports for all UI components, utilities, themes, and patterns.
 * Import from this file for a clean API.
 *
 * @version 1.0.0
 *
 * @example
 * ```ts
 * // Import everything
 * import * as WebUI from '$lib/ui';
 *
 * // Import specific items
 * import { buildTree, flattenTree, getTheme } from '$lib/ui';
 * import MasterDetail from '$lib/ui/patterns/MasterDetail.svelte';
 * ```
 */

// ==================== Core Types ====================

export type {
	// Grid types
	GridState,
	SortModelItem,
	FocusedCellState,
	BaseGridProps,
	GridSelectionEvent,

	// Tree types
	TreeNode,
	FlattenedTreeNode,
	TreeBuildOptions,
	TreeGridProps,
	TreeNodeSelectEvent,
	TreeNodeExpandEvent,

	// Theme types
	ThemeColors,
	ThemeSpacing,
	ThemeTypography,
	ThemePreset,

	// Pattern types
	MasterDetailProps,
	MasterDetailSelectEvent,

	// Utility types
	SearchOptions,
	ExportOptions,
	PaginationOptions,
	GridApiExtended,
	TreeGridApi
} from './core/types';

// ==================== Tree Processor Utilities ====================

export {
	// Tree building
	buildTree,

	// Tree flattening
	flattenTree,
	rebuildFlattenedData,

	// Tree navigation
	findNodeById,
	getAncestorIds,
	getDescendantIds,
	getExpandPathIds,

	// Tree search
	searchTree,
	findTypeAheadMatch,

	// Tree manipulation
	toggleNodeExpansion,
	expandToLevel,
	getAllExpandableIds,

	// Tree statistics
	countNodes,
	getTreeDepth,
	getTreeStats
} from './utils/tree-processor';

// ==================== State Manager Utilities ====================

export {
	// Default state
	createDefaultGridState,

	// Storage operations
	getStorageKey,
	saveStateToStorage,
	loadStateFromStorage,
	clearStateFromStorage,
	clearAllStates,

	// State capture/restore
	captureGridState,
	restoreGridState,

	// Tree state
	createDefaultTreeState,
	saveTreeState,
	loadTreeState,

	// Debounced operations
	createDebouncedSave,
	clearDebounceTimer,

	// State utilities
	mergeGridStates,
	areStatesEqual,

	// Scroll preservation (NEW - fixes tree expand/collapse scroll reset)
	captureScrollPosition,
	restoreScrollPosition,
	withScrollPreservation,
	createScrollPreservingOps,
	scrollToRow,
	isRowVisible,
	ensureRowVisible
} from './utils/state-manager';

export type { TreeState } from './utils/state-manager';

// ==================== Theme System ====================

export {
	// Spacing presets
	defaultSpacing,
	compactSpacing,
	comfortableSpacing,

	// Typography
	defaultTypography,

	// Color palettes
	lightColors,
	darkColors,
	blueColors,
	blueDarkColors,
	greenColors,
	greenDarkColors,
	purpleColors,
	purpleDarkColors,

	// Theme presets
	themes,

	// Theme utilities
	getTheme,
	getThemeNames,
	getLightThemes,
	getDarkThemes,
	getAutoTheme,
	createCustomTheme
} from './themes/presets';

// ==================== CSS Generation ====================

export {
	// Variable generation
	generateColorVariables,
	generateSpacingVariables,
	generateTypographyVariables,
	generateThemeVariables,
	generateAgGridVariables,

	// Style injection
	injectThemeVariables,
	removeThemeVariables,

	// Inline styles
	getContainerStyles,
	getThemeClasses,

	// Scoped CSS
	generateScopedCSS
} from './themes/css-generator';

// ==================== Config Loader (Database Integration) ====================

export {
	// API functions
	fetchAllConfigs,
	fetchConfigById,
	fetchConfigByType,
	clearConfigCache,
	invalidateConfig,

	// Prop merging
	mergeGridProps,
	mergeTreeGridProps,
	DEFAULT_GRID_PROPS,
	DEFAULT_TREEGRID_PROPS,

	// Reactive loader
	createConfigLoader,

	// Store
	configStore,

	// Config update broadcast (for Admin UI → Components communication)
	onConfigUpdate,
	notifyConfigUpdate,
	refreshAndNotify
} from './services/config-loader';

export type { UIComponentConfig, ConfigLoaderState, ConfigUpdateEvent } from './services/config-loader';

// ==================== Component Re-exports ====================

// Note: Svelte components should be imported directly
// import MasterDetail from '$lib/ui/patterns/MasterDetail.svelte';
// import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
// import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
