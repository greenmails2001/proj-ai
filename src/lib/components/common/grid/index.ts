/**
 * WebUI Grid Library
 *
 * A comprehensive grid component library built on AG Grid Community Edition,
 * providing Enterprise-like features through custom implementations.
 *
 * Features:
 * - 10+ Custom Cell Renderers (Avatar, Badge, Button, Progress, etc.)
 * - Quick Filter, Pagination, Status Bar
 * - Custom Master-Detail (simulates Enterprise feature)
 * - Column Panel with visibility/pinning controls
 * - Context Menu with nested submenus
 * - Custom theme matching AG Grid Enterprise style with Claude colors
 *
 * Usage:
 * ```ts
 * import {
 *   // Renderers
 *   AvatarRenderer,
 *   BadgeRenderer,
 *   ButtonRenderer,
 *
 *   // Features
 *   QuickFilter,
 *   Pagination,
 *   StatusBar,
 *   MasterDetail,
 *   ColumnsPanel,
 *   ContextMenu,
 *
 *   // Theme
 *   WEBUI_GRID_THEME
 * } from '$lib/components/common/grid';
 * ```
 */

// ==================== Cell Renderers (JS functions for AG Grid Community) ====================
export {
	// Function-based renderers (compatible with AG Grid Community)
	AvatarRenderer,
	BadgeRenderer,
	ProgressRenderer,
	RatingRenderer,
	CurrencyRenderer,
	DateRenderer,
	CheckboxRenderer,
	LinkRenderer,
	IconRenderer,
	ActionsRenderer,
	// Column utilities
	createRowNumberColumn as createRowNumberColumnJS,
	createCheckboxColumn as createCheckboxColumnJS,
	createActionsColumn as createActionsColumnJS,
	// Types
	type AvatarRendererParams,
	type BadgeRendererParams,
	type ProgressRendererParams,
	type RatingRendererParams,
	type CurrencyRendererParams,
	type DateRendererParams,
	type LinkRendererParams,
	type IconRendererParams,
	type ActionsRendererParams,
	type ActionButton
} from './renderers/cellRenderers';

// Legacy Svelte component exports (for reference, not for AG Grid cellRenderer)
export {
	ButtonRenderer,
	registerRenderers,
	type RendererName
} from './renderers';

// Alias for backward compatibility
import { ButtonRenderer as ButtonRendererComponent } from './renderers';

// ==================== Feature Components ====================
export {
	QuickFilter,
	Pagination,
	StatusBar,
	MasterDetail,
	ColumnsPanel,
	ContextMenu,
	type ContextMenuItem,
	type MenuParams
} from './features';

// ==================== Filters ====================
export {
	SetFilter,
	type SetFilterParams
} from './filters';

// ==================== Utilities ====================
export {
	exportToExcel,
	exportMultipleSheets,
	getExcelData,
	type ExcelExportOptions,
	type ExcelStyle
} from './utils';

// ==================== Theme ====================
/**
 * Theme class name for light mode
 * Use: class="ag-theme-webui"
 */
export const WEBUI_GRID_THEME = 'ag-theme-webui';

/**
 * Theme class name for dark mode
 * Use: class="ag-theme-webui-dark"
 */
export const WEBUI_GRID_THEME_DARK = 'ag-theme-webui-dark';

/**
 * Get theme class based on dark mode state
 */
export function getGridTheme(isDarkMode: boolean): string {
	return isDarkMode ? WEBUI_GRID_THEME_DARK : WEBUI_GRID_THEME;
}

// ==================== Utilities ====================

/**
 * Default column definitions with common settings
 */
export const DEFAULT_COL_DEF = {
	resizable: true,
	sortable: true,
	filter: true,
	suppressMovable: false,
	minWidth: 50
};

/**
 * Create a row number column definition
 */
export function createRowNumberColumn(options?: {
	width?: number;
	headerName?: string;
	pinned?: 'left' | 'right';
}): object {
	return {
		headerName: options?.headerName ?? '#',
		width: options?.width ?? 60,
		maxWidth: 80,
		minWidth: 40,
		pinned: options?.pinned ?? 'left',
		valueGetter: 'node.rowIndex + 1',
		sortable: false,
		filter: false,
		suppressMenu: true,
		cellClass: 'ag-row-number'
	};
}

/**
 * Create a checkbox selection column definition
 */
export function createCheckboxColumn(options?: {
	width?: number;
	headerName?: string;
	pinned?: 'left' | 'right';
	headerCheckboxSelection?: boolean;
}): object {
	return {
		headerName: options?.headerName ?? '',
		width: options?.width ?? 50,
		maxWidth: 50,
		minWidth: 50,
		pinned: options?.pinned ?? 'left',
		checkboxSelection: true,
		headerCheckboxSelection: options?.headerCheckboxSelection ?? true,
		sortable: false,
		filter: false,
		suppressMenu: true,
		cellClass: 'ag-checkbox-cell'
	};
}

/**
 * Create an actions column definition with buttons
 */
export function createActionsColumn(config: {
	buttons: Array<{
		icon: string;
		label?: string;
		tooltip?: string;
		variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
		disabled?: boolean | ((data: any) => boolean);
		hidden?: boolean | ((data: any) => boolean);
		confirm?: boolean;
		confirmMessage?: string;
		onClick: (data: any, rowIndex: number, event: MouseEvent) => void;
	}>;
	width?: number;
	headerName?: string;
	pinned?: 'left' | 'right';
	gap?: number;
	align?: 'left' | 'center' | 'right';
}): object {
	return {
		headerName: config.headerName ?? 'Actions',
		width: config.width ?? 100,
		pinned: config.pinned ?? 'right',
		cellRenderer: ButtonRendererComponent,
		cellRendererParams: {
			buttons: config.buttons,
			gap: config.gap ?? 4,
			align: config.align ?? 'center'
		},
		sortable: false,
		filter: false,
		suppressMenu: true
	};
}

// ==================== Type Helpers ====================

/**
 * Color type for badges
 */
export type BadgeColor = 'success' | 'warning' | 'error' | 'info' | 'neutral' | 'primary';

/**
 * Badge color map type
 */
export type BadgeColorMap = Record<string, BadgeColor>;

/**
 * Progress color threshold
 */
export interface ProgressThreshold {
	value: number;
	color: string;
}
