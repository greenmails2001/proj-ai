/**
 * WebUI Shared Library - Core Type Definitions
 *
 * Centralized TypeScript types for Grid, TreeGrid, and related components.
 * @version 1.0.0
 */

import type { ColDef, GridApi, GridOptions, RowClickedEvent, CellClickedEvent } from 'ag-grid-community';

// ==================== Grid State Types ====================

export interface GridState {
	scrollTop: number;
	scrollLeft: number;
	expandedNodes: string[];
	selectedNodes: string[];
	sortModel: SortModelItem[];
	filterModel: Record<string, any>;
	focusedCell: FocusedCellState | null;
}

export interface SortModelItem {
	colId: string;
	sort: 'asc' | 'desc' | null;
	sortIndex?: number;
}

export interface FocusedCellState {
	rowIndex: number;
	colId: string;
}

// ==================== Tree Data Types ====================

export interface TreeNode<T = any> {
	id: string;
	parentId: string | null;
	data: T;
	children: TreeNode<T>[];
	level: number;
	expanded: boolean;
	visible: boolean;
	hasChildren: boolean;
	isLeaf: boolean;
	path: string[];
}

export interface FlattenedTreeNode<T = any> extends TreeNode<T> {
	flatIndex: number;
	displayIndex: number;
}

export interface TreeBuildOptions {
	nodeIdField: string;
	parentIdField: string;
	labelField: string;
	sortField?: string;
	sortDirection?: 'asc' | 'desc';
	defaultExpanded?: boolean;
	maxDepth?: number;
}

// ==================== Theme Types ====================

export interface ThemeColors {
	// Background colors
	background: string;
	backgroundAlt: string;
	backgroundHover: string;
	backgroundSelected: string;

	// Header colors
	headerBackground: string;
	headerForeground: string;
	headerBorder: string;

	// Text colors
	foreground: string;
	foregroundSecondary: string;
	foregroundMuted: string;

	// Border colors
	border: string;
	borderLight: string;

	// Accent colors
	primary: string;
	primaryLight: string;
	primaryDark: string;

	// Status colors
	success: string;
	warning: string;
	error: string;
	info: string;

	// Tree-specific
	treeLine: string;
	treeIcon: string;
	treeIconHover: string;
}

export interface ThemeSpacing {
	gridSize: number;
	rowHeight: number;
	headerHeight: number;
	cellPadding: number;
	iconSize: number;
	indentSize: number;
}

export interface ThemeTypography {
	fontFamily: string;
	fontSize: number;
	fontSizeSmall: number;
	fontSizeLarge: number;
	fontWeight: number;
	fontWeightBold: number;
	lineHeight: number;
}

export interface ThemePreset {
	name: string;
	displayName: string;
	isDark: boolean;
	colors: ThemeColors;
	spacing: ThemeSpacing;
	typography: ThemeTypography;
}

// ==================== Component Props Types ====================

export interface BaseGridProps {
	gridId: string;
	columnDefs: ColDef[];
	rowData: any[];
	rowHeight?: number;
	headerHeight?: number;
	height?: string;
	loading?: boolean;
	preserveState?: boolean;
	persistState?: boolean;
	gridOptions?: Partial<GridOptions>;
}

export interface TreeGridProps extends BaseGridProps {
	nodeIdField?: string;
	parentIdField?: string;
	labelField?: string;
	defaultExpandLevel?: number;
	showIcons?: boolean;
	enableSearch?: boolean;
	enableKeyboardNav?: boolean;
	ariaLabel?: string;
}

export interface MasterDetailProps {
	masterGridId: string;
	detailGridId: string;
	masterColumnDefs: ColDef[];
	detailColumnDefs: ColDef[];
	masterData: any[];
	detailDataFn: (masterRow: any) => any[] | Promise<any[]>;
	masterHeight?: string;
	detailHeight?: string;
	linkField: string;
}

// ==================== Event Types ====================

export interface GridSelectionEvent {
	selectedRows: any[];
	selectedNodes: any[];
}

export interface TreeNodeSelectEvent<T = any> {
	node: TreeNode<T>;
	path: string[];
	selected: boolean;
}

export interface TreeNodeExpandEvent<T = any> {
	node: TreeNode<T>;
	expanded: boolean;
	expandedIds: string[];
}

export interface MasterDetailSelectEvent {
	masterRow: any;
	detailRows: any[];
}

// ==================== Utility Types ====================

export interface SearchOptions {
	caseSensitive?: boolean;
	matchFromStart?: boolean;
	debounceMs?: number;
}

export interface ExportOptions {
	fileName?: string;
	format?: 'csv' | 'json' | 'excel';
	includeHeaders?: boolean;
	selectedOnly?: boolean;
	columns?: string[];
}

export interface PaginationOptions {
	pageSize: number;
	currentPage: number;
	totalRows: number;
	showPageInfo?: boolean;
}

// ==================== API Types ====================

export interface GridApiExtended extends GridApi {
	// Extended methods for our wrapper
	captureState: () => void;
	restoreState: () => void;
	clearState: () => void;
	exportData: (options?: ExportOptions) => void;
}

export interface TreeGridApi extends GridApiExtended {
	expandAll: () => void;
	collapseAll: () => void;
	expandToLevel: (level: number) => void;
	expandToNode: (nodeId: string) => void;
	selectNode: (nodeId: string) => void;
	getNodeById: (nodeId: string) => TreeNode | null;
	getSelectedNode: () => TreeNode | null;
	getExpandedIds: () => string[];
	setExpandedIds: (ids: string[]) => void;
	search: (query: string) => TreeNode[];
}
