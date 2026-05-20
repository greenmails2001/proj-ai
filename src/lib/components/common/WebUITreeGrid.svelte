<script lang="ts">
	/**
	 * WebUITreeGrid - Enhanced Tree/Hierarchical Grid for Open WebUI
	 *
	 * Features:
	 * - Visual tree hierarchy (since AG Grid Enterprise Tree is $1,500+)
	 * - State preservation (expanded nodes, scroll position, selection)
	 * - Smooth expand/collapse with animation
	 * - Full dark mode support with theme consistency
	 * - WCAG 2.1 AA Accessible (ARIA roles, keyboard navigation)
	 * - Path navigation (breadcrumb, find by path)
	 * - Custom theming with CSS variables
	 * - Type-ahead search
	 * - Database-driven configuration (NEW in v2.1.0)
	 *
	 * @see https://www.ag-grid.com/javascript-data-grid/tree-data/
	 * @see https://www.w3.org/WAI/ARIA/apg/patterns/treeview/
	 * @author HBC AI Team
	 * @version 2.1.0
	 */
	import { onMount, onDestroy, createEventDispatcher, tick } from 'svelte';
	import {
		ModuleRegistry,
		AllCommunityModule,
		createGrid,
		type GridApi,
		type GridOptions,
		type ColDef,
		type CellClickedEvent
	} from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';
	import {
		fetchConfigByType,
		mergeTreeGridProps,
		DEFAULT_TREEGRID_PROPS,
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

	/** Unique ID for state persistence and ARIA labelling */
	export let gridId: string = 'webui-tree-grid';

	/** Accessible label for the tree */
	export let ariaLabel: string = 'Tree view';

	/** Column definitions (first column will have tree indent) */
	export let columnDefs: ColDef[] = [];

	/** Flat data with parent reference */
	export let rowData: any[] = [];

	/** Field name for unique node ID */
	export let nodeIdField: string = 'id';

	/** Field name for parent node ID (null = root) */
	export let parentIdField: string = 'parent_id';

	/** Field name for display in tree column */
	export let labelField: string = 'name';

	/** Row height in pixels */
	export let rowHeight: number = 36;

	/** Header height in pixels */
	export let headerHeight: number = 40;

	/** Grid height (CSS value) */
	export let height: string = '400px';

	/** Indentation per level (pixels) */
	export let indentSize: number = 24;

	/** Default expand level (0=all collapsed, -1=all expanded) */
	export let defaultExpandLevel: number = 2;

	/** Show folder/file icons */
	export let showIcons: boolean = true;

	/** Icon set - can be customized */
	export let icons = {
		expanded: '📂',
		collapsed: '📁',
		leaf: '📄',
		expandArrow: '▼',
		collapseArrow: '▶'
	};

	/** Use SVG icons instead of emoji (more professional) */
	export let useSvgIcons: boolean = false;

	/** Persist state to localStorage */
	export let persistState: boolean = true;

	/** Enable row selection */
	export let rowSelection: 'single' | 'multiple' | null = 'single';

	/** Loading state */
	export let loading: boolean = false;

	/** Enable type-ahead search */
	export let enableTypeAhead: boolean = true;

	/** Type-ahead search delay (ms) */
	export let typeAheadDelay: number = 300;

	/** Show breadcrumb path on hover/focus */
	export let showBreadcrumb: boolean = true;

	/** Theme accent color (CSS color value) */
	export let accentColor: string = '#3b82f6';

	// ==================== Child Count & Statistics Features ====================

	/** Show total row count in status bar */
	export let showTotalRows: boolean = true;

	/** Show child count badge for parent nodes */
	export let showChildCount: boolean = true;

	/** Maximum text length before showing tooltip (0 = always show tooltip) */
	export let tooltipMaxLength: number = 50;

	/** Auto-add tooltip for long text in all columns */
	export let autoTooltipForLongText: boolean = true;

	// ==================== Phase 2 Features ====================

	/** Enable lazy loading of children */
	export let lazyLoad: boolean = false;

	/** Function to load children dynamically */
	export let loadChildren: ((parentId: string) => Promise<any[]>) | null = null;

	/** Enable drag and drop reordering */
	export let enableDragDrop: boolean = false;

	/** Callback when node order changed */
	export let onOrderChanged: ((newOrder: any[]) => void) | null = null;

	/** Custom theme overrides */
	export let themeOverrides: {
		backgroundColor?: string;
		headerBackgroundColor?: string;
		oddRowBackgroundColor?: string;
		hoverColor?: string;
		selectedColor?: string;
		textColor?: string;
		borderColor?: string;
	} = {};

	// ==================== Internal State ====================

	let gridContainer: HTMLElement;
	let gridApi: GridApi | null = null;
	let isDarkMode = false;
	let resizeObserver: ResizeObserver | null = null;
	let breadcrumbPath: string = '';
	let typeAheadBuffer: string = '';
	let typeAheadTimer: ReturnType<typeof setTimeout> | null = null;

	// Tree state
	let expandedNodes: Set<string> = new Set();
	let collapsedNodes: Set<string> = new Set();
	let selectedNodeId: string | null = null;
	let loadingNodes: Set<string> = new Set(); // Nodes currently loading children
	let lazyLoadedNodes: Set<string> = new Set(); // Nodes that have loaded children

	// Drag and drop state
	let draggedNodeId: string | null = null;
	let dropTargetNodeId: string | null = null;
	let dropPosition: 'before' | 'after' | 'inside' | null = null;
	let focusedNodeId: string | null = null;
	let flattenedData: any[] = [];

	// Node statistics
	let totalNodes: number = 0;
	let visibleNodes: number = 0;
	let expandedCount: number = 0;

	// State preservation
	interface TreeGridState {
		scrollTop: number;
		scrollLeft: number;
		expandedNodes: string[];
		collapsedNodes: string[];
		selectedNodeId: string | null;
		sortModel: any[];
		filterModel: any;
	}

	let savedState: TreeGridState = {
		scrollTop: 0,
		scrollLeft: 0,
		expandedNodes: [],
		collapsedNodes: [],
		selectedNodeId: null,
		sortModel: [],
		filterModel: {}
	};

	let isRestoringState = false;
	let scrollDebounceTimer: ReturnType<typeof setTimeout> | null = null;

	// ==================== Dark Mode Detection ====================

	function detectDarkMode(): void {
		if (typeof document !== 'undefined') {
			isDarkMode = document.documentElement.classList.contains('dark');
		}
	}

	$: {
		detectDarkMode();
	}

	// Watch for dark mode changes
	let darkModeObserver: MutationObserver | null = null;

	function setupDarkModeObserver(): void {
		if (typeof MutationObserver !== 'undefined' && typeof document !== 'undefined') {
			darkModeObserver = new MutationObserver((mutations) => {
				mutations.forEach((mutation) => {
					if (mutation.attributeName === 'class') {
						detectDarkMode();
					}
				});
			});
			darkModeObserver.observe(document.documentElement, { attributes: true });
		}
	}

	// ==================== Theme CSS Variables ====================

	$: themeStyles = buildThemeStyles();

	function buildThemeStyles(): string {
		const lightDefaults = {
			backgroundColor: '#ffffff',
			headerBackgroundColor: '#f3f4f6',
			oddRowBackgroundColor: '#fafafa',
			hoverColor: '#e5e7eb',
			selectedColor: '#dbeafe',
			textColor: '#1f2937',
			borderColor: '#e5e7eb'
		};

		const darkDefaults = {
			backgroundColor: '#1f2937',
			headerBackgroundColor: '#374151',
			oddRowBackgroundColor: '#111827',
			hoverColor: '#4b5563',
			selectedColor: '#1e3a5f',
			textColor: '#e5e7eb',
			borderColor: '#4b5563'
		};

		const defaults = isDarkMode ? darkDefaults : lightDefaults;
		const merged = { ...defaults, ...themeOverrides };

		return `
			--webui-tree-bg: ${merged.backgroundColor};
			--webui-tree-header-bg: ${merged.headerBackgroundColor};
			--webui-tree-odd-row-bg: ${merged.oddRowBackgroundColor};
			--webui-tree-hover: ${merged.hoverColor};
			--webui-tree-selected: ${merged.selectedColor};
			--webui-tree-text: ${merged.textColor};
			--webui-tree-border: ${merged.borderColor};
			--webui-tree-accent: ${accentColor};
		`;
	}

	// ==================== SVG Icons ====================

	const svgIcons = {
		expandArrow: `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>`,
		collapseArrow: `<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6"/></svg>`,
		folder: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"/></svg>`,
		folderOpen: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M5 19a2 2 0 01-2-2V7a2 2 0 012-2h4l2 2h9a2 2 0 012 2v1H4v7l1.5-5h17L21 17a2 2 0 01-2 2H5z"/></svg>`,
		file: `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><path d="M14 2v6h6"/></svg>`,
		dot: `<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="4"/></svg>`
	};

	// ==================== Tree Building ====================

	interface TreeNode {
		data: any;
		children: TreeNode[];
		depth: number;
		hasChildren: boolean;
		isExpanded: boolean;
		path: string;
		pathIds: string[];
		index: number;
		setSize: number;
		posInSet: number;
		totalDescendants: number; // Total count of all descendants (recursive)
		directChildren: number; // Count of direct children only
	}

	function buildTree(flatData: any[]): TreeNode[] {
		const nodeMap = new Map<string, TreeNode>();
		const roots: TreeNode[] = [];

		// First pass: create all nodes
		flatData.forEach((item, idx) => {
			const id = String(item[nodeIdField] || '');
			nodeMap.set(id, {
				data: item,
				children: [],
				depth: 0,
				hasChildren: false,
				isExpanded: false,
				path: '',
				pathIds: [],
				index: idx,
				setSize: 0,
				posInSet: 0,
				totalDescendants: 0,
				directChildren: 0
			});
		});

		// Second pass: build parent-child relationships
		flatData.forEach((item) => {
			const id = String(item[nodeIdField] || '');
			const parentId = item[parentIdField] ? String(item[parentIdField]) : null;
			const node = nodeMap.get(id);

			if (!node) return;

			if (parentId && nodeMap.has(parentId)) {
				const parent = nodeMap.get(parentId)!;
				parent.children.push(node);
				parent.hasChildren = true;
			} else {
				roots.push(node);
			}
		});

		// Third pass: calculate depths, paths, ARIA attributes, sort children
		function processNode(node: TreeNode, depth: number, parentPath: string, parentPathIds: string[]): number {
			node.depth = depth;
			const label = node.data[labelField] || '';
			const nodeId = String(node.data[nodeIdField] || '');
			node.path = parentPath ? `${parentPath} / ${label}` : label;
			node.pathIds = [...parentPathIds, nodeId];

			// Determine if node should be expanded
			if (collapsedNodes.has(nodeId)) {
				node.isExpanded = false;
			} else if (expandedNodes.has(nodeId)) {
				node.isExpanded = true;
			} else if (defaultExpandLevel === -1 || depth < defaultExpandLevel) {
				node.isExpanded = true;
			} else {
				node.isExpanded = false;
			}

			// Sort children alphabetically
			node.children.sort((a, b) => {
				const aLabel = a.data[labelField] || '';
				const bLabel = b.data[labelField] || '';
				return aLabel.localeCompare(bLabel);
			});

			// Calculate direct children count
			node.directChildren = node.children.length;

			// Set ARIA setsize and posinset for siblings, and calculate total descendants
			node.setSize = node.children.length;
			let totalDescendants = node.children.length;
			node.children.forEach((child, idx) => {
				child.posInSet = idx + 1;
				totalDescendants += processNode(child, depth + 1, node.path, node.pathIds);
			});
			node.totalDescendants = totalDescendants;

			return totalDescendants;
		}

		// Sort roots and process
		roots.sort((a, b) => {
			const aLabel = a.data[labelField] || '';
			const bLabel = b.data[labelField] || '';
			return aLabel.localeCompare(bLabel);
		});

		const rootSetSize = roots.length;
		roots.forEach((root, idx) => {
			root.setSize = rootSetSize;
			root.posInSet = idx + 1;
			processNode(root, 0, '', []);
		});

		// Update statistics
		totalNodes = flatData.length;

		return roots;
	}

	function flattenTree(roots: TreeNode[]): any[] {
		const result: any[] = [];

		function traverse(node: TreeNode, siblingCount: number, siblingIndex: number): void {
			result.push({
				...node.data,
				_treeDepth: node.depth,
				_treePath: node.path,
				_treePathIds: node.pathIds,
				_treeHasChildren: node.hasChildren,
				_treeIsExpanded: node.isExpanded,
				_treeNodeId: String(node.data[nodeIdField] || ''),
				_treeSetSize: siblingCount,
				_treePosInSet: siblingIndex + 1,
				_treeLevel: node.depth + 1, // ARIA level is 1-based
				_treeTotalDescendants: node.totalDescendants,
				_treeDirectChildren: node.directChildren
			});

			if (node.isExpanded && node.children.length > 0) {
				const childCount = node.children.length;
				node.children.forEach((child, idx) => traverse(child, childCount, idx));
			}
		}

		const rootCount = roots.length;
		roots.forEach((root, idx) => traverse(root, rootCount, idx));

		visibleNodes = result.length;
		expandedCount = expandedNodes.size;

		return result;
	}

	function rebuildFlattenedData(): void {
		const tree = buildTree(rowData);
		flattenedData = flattenTree(tree);
	}

	// ==================== State Management ====================

	function getStorageKey(): string {
		return `webui-tree-grid-state-${gridId}`;
	}

	function saveStateToStorage(): void {
		if (!persistState) return;
		try {
			savedState.expandedNodes = Array.from(expandedNodes);
			savedState.collapsedNodes = Array.from(collapsedNodes);
			savedState.selectedNodeId = selectedNodeId;
			localStorage.setItem(getStorageKey(), JSON.stringify(savedState));
		} catch (e) {
			console.warn('WebUITreeGrid: Failed to save state', e);
		}
	}

	function loadStateFromStorage(): void {
		if (!persistState) return;
		try {
			const stored = localStorage.getItem(getStorageKey());
			if (stored) {
				savedState = JSON.parse(stored);
				expandedNodes = new Set(savedState.expandedNodes || []);
				collapsedNodes = new Set(savedState.collapsedNodes || []);
				selectedNodeId = savedState.selectedNodeId;
			}
		} catch (e) {
			console.warn('WebUITreeGrid: Failed to load state', e);
		}
	}

	function captureScrollState(): void {
		if (!gridApi || isRestoringState) return;

		const verticalRange = gridApi.getVerticalPixelRange();
		savedState.scrollTop = verticalRange?.top || 0;

		const viewport = gridContainer?.querySelector('.ag-body-viewport');
		savedState.scrollLeft = viewport?.scrollLeft || 0;

		savedState.sortModel = gridApi.getColumnState()
			?.filter((c) => c.sort)
			.map((c) => ({ colId: c.colId, sort: c.sort, sortIndex: c.sortIndex })) || [];

		savedState.filterModel = gridApi.getFilterModel() || {};

		saveStateToStorage();
	}

	function restoreScrollState(): void {
		if (!gridApi) return;

		isRestoringState = true;

		setTimeout(() => {
			const viewport = gridContainer?.querySelector('.ag-body-viewport');
			if (viewport && savedState.scrollTop > 0) {
				viewport.scrollTop = savedState.scrollTop;
				viewport.scrollLeft = savedState.scrollLeft;
			}

			if (selectedNodeId) {
				gridApi?.forEachNode((node) => {
					if (node.data?._treeNodeId === selectedNodeId) {
						node.setSelected(true, true, 'api');
					}
				});
			}

			isRestoringState = false;
		}, 50);
	}

	// ==================== Toggle Expand/Collapse ====================

	async function toggleNode(nodeId: string, forceState?: boolean): Promise<void> {
		const node = flattenedData.find((n) => n._treeNodeId === nodeId);
		if (!node || !node._treeHasChildren) return;

		const shouldExpand = forceState !== undefined ? forceState : !node._treeIsExpanded;

		if (shouldExpand) {
			// Check if we need to lazy load children
			if (lazyLoad && loadChildren && !lazyLoadedNodes.has(nodeId)) {
				loadingNodes.add(nodeId);
				loadingNodes = loadingNodes; // Trigger reactivity

				try {
					const children = await loadChildren(nodeId);

					// Add loaded children to rowData
					if (children && children.length > 0) {
						// Insert children after parent
						const parentIndex = rowData.findIndex(item => String(item[nodeIdField]) === nodeId);
						if (parentIndex >= 0) {
							rowData = [
								...rowData.slice(0, parentIndex + 1),
								...children,
								...rowData.slice(parentIndex + 1)
							];
						}
					}

					lazyLoadedNodes.add(nodeId);
				} catch (error) {
					console.error('WebUITreeGrid: Failed to load children', error);
					dispatch('lazyLoadError', { nodeId, error });
					loadingNodes.delete(nodeId);
					return;
				} finally {
					loadingNodes.delete(nodeId);
					loadingNodes = loadingNodes; // Trigger reactivity
				}
			}

			expandedNodes.add(nodeId);
			collapsedNodes.delete(nodeId);
		} else {
			expandedNodes.delete(nodeId);
			collapsedNodes.add(nodeId);
		}

		captureScrollState();
		rebuildFlattenedData();

		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		restoreScrollState();

		dispatch('nodeToggled', { nodeId, isExpanded: shouldExpand });
		saveStateToStorage();
	}

	// ==================== Path Navigation ====================

	/** Expand all ancestors of a node to make it visible */
	export function expandToNode(nodeId: string): void {
		const node = rowData.find((item) => String(item[nodeIdField]) === nodeId);
		if (!node) return;

		// Find all ancestors
		let currentId = node[parentIdField] ? String(node[parentIdField]) : null;
		const ancestorIds: string[] = [];

		while (currentId) {
			ancestorIds.push(currentId);
			const parent = rowData.find((item) => String(item[nodeIdField]) === currentId);
			currentId = parent?.[parentIdField] ? String(parent[parentIdField]) : null;
		}

		// Expand all ancestors
		ancestorIds.forEach((id) => {
			expandedNodes.add(id);
			collapsedNodes.delete(id);
		});

		captureScrollState();
		rebuildFlattenedData();

		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		// Select and scroll to the node
		selectNode(nodeId);
		saveStateToStorage();
	}

	/** Find node by path string (e.g., "Root / Child / Grandchild") */
	export function findNodeByPath(pathString: string): any | null {
		const node = flattenedData.find((n) => n._treePath === pathString);
		return node ? rowData.find((item) => String(item[nodeIdField]) === node._treeNodeId) : null;
	}

	/** Get path to a node */
	export function getNodePath(nodeId: string): string {
		const node = flattenedData.find((n) => n._treeNodeId === nodeId);
		return node?._treePath || '';
	}

	// ==================== Type-Ahead Search ====================

	function handleTypeAhead(char: string): void {
		if (!enableTypeAhead || !gridApi) return;

		typeAheadBuffer += char.toLowerCase();

		if (typeAheadTimer) {
			clearTimeout(typeAheadTimer);
		}

		typeAheadTimer = setTimeout(() => {
			typeAheadBuffer = '';
		}, typeAheadDelay);

		// Find matching node
		const matchIndex = flattenedData.findIndex((node) => {
			const label = (node[labelField] || '').toLowerCase();
			return label.startsWith(typeAheadBuffer);
		});

		if (matchIndex >= 0) {
			gridApi.ensureIndexVisible(matchIndex);
			gridApi.setFocusedCell(matchIndex, columnDefs[0]?.field || 'name');

			const matchNode = flattenedData[matchIndex];
			if (matchNode?._treeNodeId) {
				focusedNodeId = matchNode._treeNodeId;
				dispatch('nodeFocused', { nodeId: focusedNodeId, path: matchNode._treePath });
			}
		}
	}

	// ==================== Column Definition ====================

	function buildColumnDefs(): ColDef[] {
		if (columnDefs.length === 0) return [];

		const treeColumn: ColDef = {
			...columnDefs[0],
			sortable: false,
			cellRenderer: (params: any) => {
				const data = params.data;
				if (!data) return '';

				const depth = data._treeDepth || 0;
				const hasChildren = data._treeHasChildren;
				const isExpanded = data._treeIsExpanded;
				const nodeId = data._treeNodeId;
				const label = params.value || '';
				const path = data._treePath || '';
				const level = data._treeLevel || 1;
				const setSize = data._treeSetSize || 1;
				const posInSet = data._treePosInSet || 1;

				const indent = depth * indentSize;
				const isLoading = loadingNodes.has(nodeId);

				// Build drag handle (if drag-drop enabled)
				let dragHandle = '';
				if (enableDragDrop) {
					dragHandle = `<span class="tree-drag-handle" draggable="true" data-node-id="${nodeId}" style="cursor:move;margin-right:4px;color:var(--webui-tree-border);display:inline-flex;align-items:center;justify-content:center;min-width:16px;">⋮⋮</span>`;
				}

				// Build expand/collapse button with ARIA
				let toggleBtn = '';
				if (hasChildren) {
					if (isLoading) {
						// Show loading spinner
						toggleBtn = `<span class="tree-loading" style="margin-right:4px;display:inline-flex;align-items:center;justify-content:center;min-width:16px;min-height:16px;">
							<span class="mini-spinner"></span>
						</span>`;
					} else {
						const arrowIcon = useSvgIcons
							? (isExpanded ? svgIcons.expandArrow : svgIcons.collapseArrow)
							: (isExpanded ? icons.expandArrow : icons.collapseArrow);

						toggleBtn = `<button
							class="tree-toggle"
							data-node-id="${nodeId}"
							aria-expanded="${isExpanded}"
							aria-label="${isExpanded ? 'Collapse' : 'Expand'} ${label}"
							tabindex="-1"
							style="cursor:pointer;margin-right:4px;font-size:10px;background:none;border:none;padding:2px;color:inherit;display:inline-flex;align-items:center;justify-content:center;min-width:16px;min-height:16px;"
						>${arrowIcon}</button>`;
					}
				} else {
					const dotIcon = useSvgIcons ? svgIcons.dot : '•';
					toggleBtn = `<span style="margin-right:4px;color:var(--webui-tree-border);display:inline-flex;align-items:center;justify-content:center;min-width:16px;">${dotIcon}</span>`;
				}

				// Build folder/file icon
				let icon = '';
				if (showIcons) {
					if (useSvgIcons) {
						if (hasChildren) {
							icon = isExpanded ? svgIcons.folderOpen : svgIcons.folder;
						} else {
							icon = svgIcons.file;
						}
						icon = `<span style="margin-right:6px;display:inline-flex;align-items:center;color:var(--webui-tree-accent);">${icon}</span>`;
					} else {
						icon = hasChildren ? (isExpanded ? icons.expanded : icons.collapsed) : icons.leaf;
						icon = `<span style="margin-right:4px;">${icon}</span>`;
					}
				}

				// Build breadcrumb tooltip
				const tooltip = showBreadcrumb ? `title="${path}"` : '';

				// ARIA attributes for treeitem
				const ariaAttrs = `role="treeitem" aria-level="${level}" aria-setsize="${setSize}" aria-posinset="${posInSet}"${hasChildren ? ` aria-expanded="${isExpanded}"` : ''}`;

				// Child count badge for parent nodes (only if showChildCount is enabled)
				let childCountBadge = '';
				if (showChildCount && hasChildren) {
					const totalDescendants = data._treeTotalDescendants || 0;
					if (totalDescendants > 0) {
						childCountBadge = `<span class="tree-child-count" title="${totalDescendants} items inside">(${totalDescendants})</span>`;
					}
				}

				return `<div
					${ariaAttrs}
					${tooltip}
					style="padding-left:${indent}px;display:flex;align-items:center;white-space:nowrap;height:100%;"
					data-path="${path}"
					data-node-id="${nodeId}"
				>${dragHandle}${toggleBtn}${icon}<span class="tree-label">${label}</span>${childCountBadge}</div>`;
			}
		};

		// Apply auto-tooltip for long text in other columns
		const processedOtherColumns = columnDefs.slice(1).map(col => {
			if (!autoTooltipForLongText) return col;

			// Skip columns that already have custom cellRenderer
			if (col.cellRenderer) return col;

			// Add tooltip wrapper for text columns
			return {
				...col,
				cellRenderer: (params: any) => {
					const value = params.value;
					if (value === null || value === undefined) return '';

					const text = String(value);
					const needsTooltip = tooltipMaxLength === 0 || text.length > tooltipMaxLength;

					if (needsTooltip) {
						const displayText = tooltipMaxLength > 0 && text.length > tooltipMaxLength
							? text.substring(0, tooltipMaxLength) + '...'
							: text;
						return `<span class="tree-cell-text" title="${text.replace(/"/g, '&quot;')}">${displayText}</span>`;
					}
					return text;
				}
			};
		});

		return [treeColumn, ...processedOtherColumns];
	}

	// ==================== Helper Functions for Column Definitions ====================

	/**
	 * Create a description column with automatic tooltip for long text.
	 * Use this helper when defining columnDefs to get consistent tooltip behavior.
	 *
	 * @example
	 * columnDefs = [
	 *   { field: 'name', headerName: 'Name' },
	 *   createDescriptionColumn('description', 'Description', { width: 300 }),
	 * ];
	 */
	export function createDescriptionColumn(
		field: string,
		headerName: string,
		options: Partial<ColDef> = {}
	): ColDef {
		return {
			field,
			headerName,
			flex: 1,
			minWidth: 200,
			...options,
			cellRenderer: (params: any) => {
				const value = params.value;
				if (value === null || value === undefined || value === '') {
					return '<span class="text-gray-400 dark:text-gray-500">-</span>';
				}

				const text = String(value);
				const maxLen = tooltipMaxLength || 50;
				const needsTooltip = text.length > maxLen;

				if (needsTooltip) {
					const displayText = text.substring(0, maxLen) + '...';
					return `<span class="tree-cell-description" title="${text.replace(/"/g, '&quot;').replace(/\n/g, '&#10;')}">${displayText}</span>`;
				}
				return `<span class="tree-cell-description">${text}</span>`;
			},
			tooltipField: field,
			tooltipComponent: undefined // Use default browser tooltip
		};
	}

	/**
	 * Get total descendants count for a node by ID.
	 * Useful for external components that need this info.
	 */
	export function getDescendantsCount(nodeId: string): number {
		const node = flattenedData.find(n => n._treeNodeId === nodeId);
		return node?._treeTotalDescendants || 0;
	}

	// ==================== Event Handlers ====================

	function handleCellClicked(event: CellClickedEvent): void {
		const target = event.event?.target as HTMLElement;
		const data = event.data;

		// Check if clicked on toggle button
		if (target?.classList.contains('tree-toggle') || target?.closest('.tree-toggle')) {
			const toggleBtn = target.classList.contains('tree-toggle') ? target : target.closest('.tree-toggle') as HTMLElement;
			const nodeId = toggleBtn?.getAttribute('data-node-id');
			if (nodeId) {
				toggleNode(nodeId);
				return;
			}
		}

		// Regular cell click - update selection
		if (data?._treeNodeId) {
			selectedNodeId = data._treeNodeId;
			focusedNodeId = data._treeNodeId;
			breadcrumbPath = data._treePath || '';
			saveStateToStorage();
			dispatch('nodeSelected', { nodeId: selectedNodeId, path: breadcrumbPath, data });
		}

		dispatch('cellClicked', event);
	}

	function handleRowClicked(event: any): void {
		const data = event.data;
		if (data?._treeNodeId) {
			selectedNodeId = data._treeNodeId;
			focusedNodeId = data._treeNodeId;
			breadcrumbPath = data._treePath || '';
			saveStateToStorage();
		}
		dispatch('rowClicked', event);
	}

	function handleKeyDown(event: KeyboardEvent): void {
		if (!gridApi) return;

		const focusedCell = gridApi.getFocusedCell();
		if (!focusedCell) return;

		const node = gridApi.getDisplayedRowAtIndex(focusedCell.rowIndex);
		if (!node?.data) return;

		const nodeId = node.data._treeNodeId;
		const hasChildren = node.data._treeHasChildren;
		const isExpanded = node.data._treeIsExpanded;
		const parentPath = node.data._treePathIds;

		switch (event.key) {
			case 'ArrowRight':
				// Expand if collapsed, or move to first child if expanded
				if (hasChildren) {
					if (!isExpanded) {
						event.preventDefault();
						toggleNode(nodeId, true);
					} else {
						// Move focus to first child
						const childIndex = flattenedData.findIndex(
							(n, idx) => idx > focusedCell.rowIndex && n._treeDepth === node.data._treeDepth + 1
						);
						if (childIndex >= 0) {
							event.preventDefault();
							gridApi.setFocusedCell(childIndex, focusedCell.column);
						}
					}
				}
				break;

			case 'ArrowLeft':
				// Collapse if expanded, or move to parent if collapsed
				if (hasChildren && isExpanded) {
					event.preventDefault();
					toggleNode(nodeId, false);
				} else if (parentPath && parentPath.length > 1) {
					// Move to parent
					const parentId = parentPath[parentPath.length - 2];
					const parentIndex = flattenedData.findIndex((n) => n._treeNodeId === parentId);
					if (parentIndex >= 0) {
						event.preventDefault();
						gridApi.setFocusedCell(parentIndex, focusedCell.column);
					}
				}
				break;

			case 'Home':
				// Move to first node
				event.preventDefault();
				gridApi.setFocusedCell(0, focusedCell.column);
				break;

			case 'End':
				// Move to last node
				event.preventDefault();
				gridApi.setFocusedCell(flattenedData.length - 1, focusedCell.column);
				break;

			case 'Enter':
			case ' ':
				// Toggle expand/collapse or select
				if (hasChildren) {
					event.preventDefault();
					toggleNode(nodeId);
				} else if (rowSelection) {
					event.preventDefault();
					selectNode(nodeId);
				}
				break;

			case '*':
				// Expand all siblings at this level
				event.preventDefault();
				const parentId = parentPath && parentPath.length > 1 ? parentPath[parentPath.length - 2] : null;
				flattenedData.forEach((n) => {
					const nParentPath = n._treePathIds || [];
					const nParentId = nParentPath.length > 1 ? nParentPath[nParentPath.length - 2] : null;
					if (nParentId === parentId && n._treeHasChildren) {
						expandedNodes.add(n._treeNodeId);
						collapsedNodes.delete(n._treeNodeId);
					}
				});
				rebuildFlattenedData();
				gridApi.setGridOption('rowData', flattenedData);
				saveStateToStorage();
				break;

			default:
				// Type-ahead search for single printable characters
				if (event.key.length === 1 && !event.ctrlKey && !event.altKey && !event.metaKey) {
					handleTypeAhead(event.key);
				}
		}

		// Update focused node
		const newFocusedCell = gridApi.getFocusedCell();
		if (newFocusedCell) {
			const newNode = gridApi.getDisplayedRowAtIndex(newFocusedCell.rowIndex);
			if (newNode?.data?._treeNodeId) {
				focusedNodeId = newNode.data._treeNodeId;
				breadcrumbPath = newNode.data._treePath || '';
			}
		}
	}

	function handleScroll(): void {
		if (scrollDebounceTimer) {
			clearTimeout(scrollDebounceTimer);
		}
		scrollDebounceTimer = setTimeout(() => {
			captureScrollState();
		}, 100);
	}

	// ==================== Drag & Drop Handlers ====================

	function handleDragStart(event: DragEvent): void {
		if (!enableDragDrop) return;

		const target = event.target as HTMLElement;
		const dragHandle = target.closest('.tree-drag-handle');
		if (!dragHandle) return;

		const nodeId = dragHandle.getAttribute('data-node-id');
		if (nodeId) {
			draggedNodeId = nodeId;
			event.dataTransfer!.effectAllowed = 'move';
			event.dataTransfer!.setData('text/plain', nodeId);

			// Add dragging class
			setTimeout(() => {
				const row = target.closest('.ag-row');
				if (row) row.classList.add('tree-dragging');
			}, 0);
		}
	}

	function handleDragOver(event: DragEvent): void {
		if (!enableDragDrop || !draggedNodeId) return;

		event.preventDefault();
		event.dataTransfer!.dropEffect = 'move';

		const target = event.target as HTMLElement;
		const cellDiv = target.closest('[data-node-id]') as HTMLElement;
		if (!cellDiv) return;

		const targetNodeId = cellDiv.getAttribute('data-node-id');
		if (!targetNodeId || targetNodeId === draggedNodeId) return;

		// Determine drop position based on mouse Y position
		const rect = cellDiv.getBoundingClientRect();
		const relativeY = event.clientY - rect.top;
		const height = rect.height;

		if (relativeY < height * 0.25) {
			dropPosition = 'before';
		} else if (relativeY > height * 0.75) {
			dropPosition = 'after';
		} else {
			dropPosition = 'inside';
		}

		dropTargetNodeId = targetNodeId;

		// Update visual feedback
		updateDropIndicator(cellDiv, dropPosition);
	}

	function handleDragLeave(event: DragEvent): void {
		if (!enableDragDrop) return;

		const target = event.target as HTMLElement;
		const cellDiv = target.closest('[data-node-id]');
		if (cellDiv) {
			cellDiv.classList.remove('drop-before', 'drop-after', 'drop-inside');
		}
	}

	function handleDrop(event: DragEvent): void {
		if (!enableDragDrop || !draggedNodeId || !dropTargetNodeId) return;

		event.preventDefault();

		// Remove visual feedback
		cleanupDragIndicators();

		// Perform the reorder
		performNodeReorder(draggedNodeId, dropTargetNodeId, dropPosition!);

		// Reset state
		draggedNodeId = null;
		dropTargetNodeId = null;
		dropPosition = null;
	}

	function handleDragEnd(event: DragEvent): void {
		if (!enableDragDrop) return;

		cleanupDragIndicators();
		draggedNodeId = null;
		dropTargetNodeId = null;
		dropPosition = null;
	}

	function updateDropIndicator(element: HTMLElement, position: 'before' | 'after' | 'inside'): void {
		// Remove all previous indicators
		document.querySelectorAll('.drop-before, .drop-after, .drop-inside').forEach(el => {
			el.classList.remove('drop-before', 'drop-after', 'drop-inside');
		});

		// Add new indicator
		element.classList.add(`drop-${position}`);
	}

	function cleanupDragIndicators(): void {
		document.querySelectorAll('.tree-dragging').forEach(el => {
			el.classList.remove('tree-dragging');
		});
		document.querySelectorAll('.drop-before, .drop-after, .drop-inside').forEach(el => {
			el.classList.remove('drop-before', 'drop-after', 'drop-inside');
		});
	}

	function performNodeReorder(draggedId: string, targetId: string, position: 'before' | 'after' | 'inside'): void {
		// Find nodes
		const draggedNode = rowData.find(item => String(item[nodeIdField]) === draggedId);
		const targetNode = rowData.find(item => String(item[nodeIdField]) === targetId);

		if (!draggedNode || !targetNode) return;

		// Create new array with reordered nodes
		let newRowData = [...rowData];

		// Remove dragged node
		newRowData = newRowData.filter(item => String(item[nodeIdField]) !== draggedId);

		// Find insert position
		const targetIndex = newRowData.findIndex(item => String(item[nodeIdField]) === targetId);
		if (targetIndex === -1) return;

		// Update parent ID based on position
		if (position === 'inside') {
			draggedNode[parentIdField] = targetNode[nodeIdField];
		} else if (position === 'before' || position === 'after') {
			draggedNode[parentIdField] = targetNode[parentIdField];
		}

		// Insert at new position
		const insertIndex = position === 'after' ? targetIndex + 1 : targetIndex;
		newRowData.splice(insertIndex, 0, draggedNode);

		// Update rowData
		rowData = newRowData;

		// Rebuild tree
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		// Notify parent
		if (onOrderChanged) {
			onOrderChanged(rowData);
		}

		dispatch('nodeReordered', {
			draggedId,
			targetId,
			position,
			newRowData: rowData
		});

		saveStateToStorage();
	}

	// ==================== Grid Options ====================

	function buildGridOptions(): GridOptions {
		return {
			theme: 'legacy',  // Use legacy CSS themes (ag-grid.css) instead of Theming API
			columnDefs: buildColumnDefs(),
			rowData: flattenedData,
			rowHeight,
			headerHeight,
			rowSelection: rowSelection || undefined,
			animateRows: false,
			enableCellTextSelection: true,
			suppressRowClickSelection: false,

			defaultColDef: {
				resizable: true,
				sortable: true,
				filter: true,
				minWidth: 50
			},

			onGridReady: (params) => {
				gridApi = params.api;

				const viewport = gridContainer?.querySelector('.ag-body-viewport');
				if (viewport) {
					viewport.addEventListener('scroll', handleScroll, { passive: true });
				}

				gridContainer?.addEventListener('keydown', handleKeyDown);

				// Setup drag-drop listeners if enabled
				if (enableDragDrop) {
					gridContainer?.addEventListener('dragstart', handleDragStart);
					gridContainer?.addEventListener('dragover', handleDragOver);
					gridContainer?.addEventListener('dragleave', handleDragLeave);
					gridContainer?.addEventListener('drop', handleDrop);
					gridContainer?.addEventListener('dragend', handleDragEnd);
				}

				dispatch('gridReady', params);
			},

			onFirstDataRendered: () => {
				restoreScrollState();
				dispatch('firstDataRendered');
			},

			onCellClicked: handleCellClicked,
			onRowClicked: handleRowClicked,

			onSelectionChanged: () => {
				const selected = gridApi?.getSelectedRows() || [];
				if (selected.length > 0 && selected[0]._treeNodeId) {
					selectedNodeId = selected[0]._treeNodeId;
					breadcrumbPath = selected[0]._treePath || '';
					saveStateToStorage();
				}
				dispatch('selectionChanged', { selectedRows: selected });
			},

			onSortChanged: () => captureScrollState(),
			onFilterChanged: () => captureScrollState()
		};
	}

	// ==================== Public API ====================

	export function getApi(): GridApi | null {
		return gridApi;
	}

	export function refreshData(newData: any[]): void {
		captureScrollState();
		rowData = newData;
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}
		restoreScrollState();
	}

	export function expandAll(): void {
		captureScrollState();
		collapsedNodes.clear();
		rowData.forEach((item) => {
			expandedNodes.add(String(item[nodeIdField] || ''));
		});
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}
		restoreScrollState();
		saveStateToStorage();
		dispatch('expandAll');
	}

	export function collapseAll(): void {
		captureScrollState();
		expandedNodes.clear();
		rowData.forEach((item) => {
			collapsedNodes.add(String(item[nodeIdField] || ''));
		});
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}
		restoreScrollState();
		saveStateToStorage();
		dispatch('collapseAll');
	}

	export function expandToLevel(level: number): void {
		captureScrollState();
		collapsedNodes.clear();
		expandedNodes.clear();

		const tree = buildTree(rowData);
		function markExpanded(nodes: TreeNode[], currentLevel: number): void {
			nodes.forEach((node) => {
				if ((level === -1 || currentLevel < level) && node.hasChildren) {
					expandedNodes.add(String(node.data[nodeIdField] || ''));
				}
				markExpanded(node.children, currentLevel + 1);
			});
		}
		markExpanded(tree, 0);

		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}
		restoreScrollState();
		saveStateToStorage();
	}

	export function getSelectedNode(): any | null {
		if (!selectedNodeId) return null;
		return rowData.find((item) => String(item[nodeIdField]) === selectedNodeId) || null;
	}

	export function selectNode(nodeId: string): void {
		selectedNodeId = nodeId;
		if (gridApi) {
			gridApi.forEachNode((node) => {
				if (node.data?._treeNodeId === nodeId) {
					node.setSelected(true, true, 'api');
					gridApi?.ensureNodeVisible(node);
					breadcrumbPath = node.data._treePath || '';
				}
			});
		}
		saveStateToStorage();
		dispatch('nodeSelected', { nodeId, path: breadcrumbPath });
	}

	export function clearState(): void {
		expandedNodes.clear();
		collapsedNodes.clear();
		selectedNodeId = null;
		focusedNodeId = null;
		breadcrumbPath = '';
		savedState = {
			scrollTop: 0,
			scrollLeft: 0,
			expandedNodes: [],
			collapsedNodes: [],
			selectedNodeId: null,
			sortModel: [],
			filterModel: {}
		};
		localStorage.removeItem(getStorageKey());
	}

	/** Get tree statistics */
	export function getStats(): { total: number; visible: number; expanded: number } {
		return { total: totalNodes, visible: visibleNodes, expanded: expandedCount };
	}

	/** Get current breadcrumb path */
	export function getBreadcrumb(): string {
		return breadcrumbPath;
	}

	/** Get current database config (if useDbConfig is enabled) */
	export function getDbConfig(): UIComponentConfig | null {
		return dbConfig;
	}

	/** Refresh config from database */
	export async function refreshDbConfig(): Promise<void> {
		await loadDbConfig();
	}

	// ==================== Phase 2 Tree Operations ====================

	/** Expand a specific node */
	export function expandNode(nodeId: string): void {
		if (!expandedNodes.has(nodeId)) {
			toggleNode(nodeId, true);
		}
	}

	/** Collapse a specific node */
	export function collapseNode(nodeId: string): void {
		if (expandedNodes.has(nodeId)) {
			toggleNode(nodeId, false);
		}
	}

	/** Get list of expanded node IDs */
	export function getExpandedNodes(): string[] {
		return Array.from(expandedNodes);
	}

	/** Set expanded node IDs */
	export function setExpandedNodes(nodeIds: string[]): void {
		expandedNodes = new Set(nodeIds);
		collapsedNodes.clear();
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}
		saveStateToStorage();
	}

	/** Move a node to a new parent */
	export function moveNode(nodeId: string, newParentId: string | null): void {
		const node = rowData.find(item => String(item[nodeIdField]) === nodeId);
		if (!node) return;

		// Update parent ID
		node[parentIdField] = newParentId;

		// Rebuild tree
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		dispatch('nodeMoved', { nodeId, newParentId });
		saveStateToStorage();
	}

	/** Add a new node */
	export function addNode(parentId: string | null, nodeData: any): void {
		// Set parent ID
		nodeData[parentIdField] = parentId;

		// Add to rowData
		rowData = [...rowData, nodeData];

		// If parent is specified, mark it as having children and expand it
		if (parentId) {
			const parent = rowData.find(item => String(item[nodeIdField]) === parentId);
			if (parent) {
				expandedNodes.add(parentId);
				collapsedNodes.delete(parentId);
			}
		}

		// Rebuild tree
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		dispatch('nodeAdded', { parentId, nodeData });
		saveStateToStorage();
	}

	/** Remove a node (and its children) */
	export function removeNode(nodeId: string): void {
		// Find node and all descendants
		const nodeToRemove = rowData.find(item => String(item[nodeIdField]) === nodeId);
		if (!nodeToRemove) return;

		// Get all descendant IDs
		function getDescendants(id: string): string[] {
			const children = rowData.filter(item => String(item[parentIdField]) === id);
			let descendants: string[] = children.map(child => String(child[nodeIdField]));

			for (const child of children) {
				descendants = descendants.concat(getDescendants(String(child[nodeIdField])));
			}

			return descendants;
		}

		const idsToRemove = [nodeId, ...getDescendants(nodeId)];

		// Remove nodes
		rowData = rowData.filter(item => !idsToRemove.includes(String(item[nodeIdField])));

		// Rebuild tree
		rebuildFlattenedData();
		if (gridApi) {
			gridApi.setGridOption('rowData', flattenedData);
		}

		dispatch('nodeRemoved', { nodeId, removedCount: idsToRemove.length });
		saveStateToStorage();
	}

	/** Search tree and highlight results */
	export function searchTree(query: string): any[] {
		if (!query) return [];

		const results: any[] = [];
		const queryLower = query.toLowerCase();

		for (const item of rowData) {
			const label = String(item[labelField] || '').toLowerCase();
			if (label.includes(queryLower)) {
				results.push(item);

				// Auto-expand to show this result
				const nodeId = String(item[nodeIdField]);
				expandToNode(nodeId);
			}
		}

		return results;
	}

	/** Filter tree by predicate */
	export function filterTree(predicate: (item: any) => boolean): void {
		// This would require a more complex implementation
		// For now, just dispatch event
		dispatch('filterRequested', { predicate });
	}

	// ==================== Database Config Loading ====================

	async function loadDbConfig(): Promise<void> {
		if (!useDbConfig) return;

		configLoading = true;
		try {
			dbConfig = await fetchConfigByType('treegrid');
			if (dbConfig) {
				// Apply database defaults to props that weren't explicitly set
				const merged = mergeTreeGridProps(dbConfig, {
					gridId,
					ariaLabel,
					columnDefs,
					rowData,
					nodeIdField,
					parentIdField,
					labelField,
					rowHeight,
					headerHeight,
					height,
					indentSize,
					defaultExpandLevel,
					showIcons,
					icons,
					useSvgIcons,
					persistState,
					rowSelection,
					loading,
					enableTypeAhead,
					typeAheadDelay,
					showBreadcrumb,
					accentColor,
					themeOverrides
				});

				// Update local props from merged config
				// Only update if the prop wasn't explicitly set (still has default value)
				if (rowHeight === 36 && merged.rowHeight !== 36) rowHeight = merged.rowHeight;
				if (headerHeight === 40 && merged.headerHeight !== 40) headerHeight = merged.headerHeight;
				if (height === '400px' && merged.height !== '400px') height = merged.height;
				if (indentSize === 24 && merged.indentSize !== 24) indentSize = merged.indentSize;
				if (defaultExpandLevel === 2 && merged.defaultExpandLevel !== 2)
					defaultExpandLevel = merged.defaultExpandLevel;
				if (accentColor === '#3b82f6' && merged.accentColor !== '#3b82f6')
					accentColor = merged.accentColor;

				// Apply theme config if available
				const themeConfig = dbConfig.theme_config || {};
				if (themeConfig.icons) {
					icons = { ...icons, ...themeConfig.icons };
				}

				// Apply feature flags
				const featureFlags = dbConfig.feature_flags || {};
				if (featureFlags.keyboardNavigation === false) {
					// Disable keyboard navigation
				}
				if (featureFlags.typeaheadSearch === false) {
					enableTypeAhead = false;
				}
				if (featureFlags.breadcrumbPath === false) {
					showBreadcrumb = false;
				}

				dispatch('configLoaded', { config: dbConfig });
			}
		} catch (e) {
			console.warn('WebUITreeGrid: Failed to load config from database', e);
		} finally {
			configLoading = false;
		}
	}

	// ==================== Reactive Updates ====================

	$: if (rowData && rowData.length >= 0) {
		rebuildFlattenedData();
		if (gridApi && !isRestoringState) {
			gridApi.setGridOption('rowData', flattenedData);
		}
	}

	// ==================== Lifecycle ====================

	// Subscription to config updates from Admin UI
	let configUpdateUnsubscribe: (() => void) | null = null;

	onMount(async () => {
		setupDarkModeObserver();
		loadStateFromStorage();

		// Load database config first if enabled
		if (useDbConfig) {
			await loadDbConfig();

			// Subscribe to config updates from Admin UI
			configUpdateUnsubscribe = onConfigUpdate.subscribe((event) => {
				if (event && event.componentType === 'treegrid') {
					// Config was updated by Admin, refresh this component
					loadDbConfig().then(() => {
						dispatch('configReloaded', { config: dbConfig, trigger: 'adminUpdate' });
					});
				}
			});
		}

		rebuildFlattenedData();

		if (gridContainer) {
			createGrid(gridContainer, buildGridOptions());

			// Note: ResizeObserver removed - grid maintains fixed width, chatbox overlays on top
			// If responsive resize is needed in future, uncomment:
			// resizeObserver = new ResizeObserver(() => {
			//     if (gridApi) setTimeout(() => gridApi?.sizeColumnsToFit(), 100);
			// });
			// resizeObserver.observe(gridContainer);
		}
	});

	onDestroy(() => {
		// Cleanup config update subscription
		if (configUpdateUnsubscribe) {
			configUpdateUnsubscribe();
		}

		captureScrollState();

		if (darkModeObserver) {
			darkModeObserver.disconnect();
		}

		if (resizeObserver) {
			resizeObserver.disconnect();
			resizeObserver = null;
		}

		const viewport = gridContainer?.querySelector('.ag-body-viewport');
		if (viewport) {
			viewport.removeEventListener('scroll', handleScroll);
		}

		gridContainer?.removeEventListener('keydown', handleKeyDown);

		// Cleanup drag-drop listeners
		if (enableDragDrop) {
			gridContainer?.removeEventListener('dragstart', handleDragStart);
			gridContainer?.removeEventListener('dragover', handleDragOver);
			gridContainer?.removeEventListener('dragleave', handleDragLeave);
			gridContainer?.removeEventListener('drop', handleDrop);
			gridContainer?.removeEventListener('dragend', handleDragEnd);
		}

		if (scrollDebounceTimer) {
			clearTimeout(scrollDebounceTimer);
		}

		if (typeAheadTimer) {
			clearTimeout(typeAheadTimer);
		}

		if (gridApi) {
			gridApi.destroy();
			gridApi = null;
		}
	});
</script>

<div
	class="webui-tree-grid-wrapper"
	style="height: {height}; {themeStyles}"
	role="application"
	aria-label={ariaLabel}
>
	{#if loading}
		<div class="webui-tree-grid-loading" role="status" aria-live="polite">
			<div class="loading-spinner" aria-hidden="true"></div>
			<span>Loading...</span>
		</div>
	{/if}

	{#if showBreadcrumb && breadcrumbPath}
		<div class="webui-tree-breadcrumb" aria-label="Current path">
			<span class="breadcrumb-icon" aria-hidden="true">📍</span>
			<span class="breadcrumb-text">{breadcrumbPath}</span>
		</div>
	{/if}

	<div
		bind:this={gridContainer}
		id={gridId}
		class="ag-theme-quartz webui-tree-grid {isDarkMode ? 'ag-theme-quartz-dark' : ''}"
		style="width: 100%; height: calc(100% - {(showBreadcrumb && breadcrumbPath ? 28 : 0) + (showTotalRows ? 28 : 0)}px);"
		role="tree"
		aria-label={ariaLabel}
	></div>

	{#if showTotalRows}
		<div class="webui-tree-statusbar" aria-label="Grid statistics">
			<span class="statusbar-item">
				<span class="statusbar-label">Total:</span>
				<span class="statusbar-value">{totalNodes.toLocaleString()}</span>
			</span>
			<span class="statusbar-divider">|</span>
			<span class="statusbar-item">
				<span class="statusbar-label">Visible:</span>
				<span class="statusbar-value">{visibleNodes.toLocaleString()}</span>
			</span>
			<span class="statusbar-divider">|</span>
			<span class="statusbar-item">
				<span class="statusbar-label">Expanded:</span>
				<span class="statusbar-value">{expandedCount}</span>
			</span>
		</div>
	{/if}
</div>

<style>
	.webui-tree-grid-wrapper {
		position: relative;
		width: 100%;
	}

	/* Breadcrumb */
	.webui-tree-breadcrumb {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 4px 8px;
		background: var(--webui-tree-header-bg, #f3f4f6);
		border-bottom: 1px solid var(--webui-tree-border, #e5e7eb);
		font-size: 12px;
		color: var(--webui-tree-text, #6b7280);
		height: 28px;
		overflow: hidden;
	}

	:global(.dark) .webui-tree-breadcrumb {
		background: var(--webui-tree-header-bg, #374151);
		border-color: var(--webui-tree-border, #4b5563);
		color: var(--webui-tree-text, #9ca3af);
	}

	.breadcrumb-icon {
		flex-shrink: 0;
	}

	.breadcrumb-text {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	/* Loading overlay */
	.webui-tree-grid-loading {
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
		backdrop-filter: blur(2px);
	}

	:global(.dark) .webui-tree-grid-loading {
		background: rgba(31, 41, 55, 0.9);
		color: #9ca3af;
	}

	.loading-spinner {
		width: 20px;
		height: 20px;
		border: 2px solid #e5e7eb;
		border-top-color: var(--webui-tree-accent, #3b82f6);
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	/* AG Grid Theme Overrides */
	/* AG Grid Theme - Typography: xs (11px), compact rows */
	:global(.webui-tree-grid.ag-theme-quartz) {
		--ag-background-color: var(--webui-tree-bg, #ffffff);
		--ag-header-background-color: var(--webui-tree-header-bg, #f3f4f6);
		--ag-odd-row-background-color: var(--webui-tree-odd-row-bg, #fafafa);
		--ag-row-hover-color: var(--webui-tree-hover, #e5e7eb);
		--ag-selected-row-background-color: var(--webui-tree-selected, #dbeafe);
		--ag-foreground-color: var(--webui-tree-text, #1f2937);
		--ag-border-color: var(--webui-tree-border, #e5e7eb);
		--ag-font-size: var(--hbc-font-size-xs, 11px); /* xs = 11px standard */
		--ag-range-selection-border-color: var(--webui-tree-accent, #3b82f6);
	}

	:global(.webui-tree-grid.ag-theme-quartz-dark) {
		--ag-background-color: var(--webui-tree-bg, #1f2937);
		--ag-header-background-color: var(--webui-tree-header-bg, #374151);
		--ag-odd-row-background-color: var(--webui-tree-odd-row-bg, #111827);
		--ag-row-hover-color: var(--webui-tree-hover, #4b5563);
		--ag-selected-row-background-color: var(--webui-tree-selected, #1e3a5f);
		--ag-foreground-color: var(--webui-tree-text, #e5e7eb);
		--ag-border-color: var(--webui-tree-border, #4b5563);
		--ag-font-size: var(--hbc-font-size-xs, 11px); /* xs = 11px standard */
	}

	/* Tree toggle button styling */
	:global(.webui-tree-grid .tree-toggle) {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 18px;
		height: 18px;
		border-radius: 3px;
		transition: all 0.15s ease;
	}

	:global(.webui-tree-grid .tree-toggle:hover) {
		background: var(--webui-tree-hover, #e5e7eb);
		color: var(--webui-tree-accent, #3b82f6) !important;
		transform: scale(1.1);
	}

	:global(.webui-tree-grid .tree-toggle:focus) {
		outline: 2px solid var(--webui-tree-accent, #3b82f6);
		outline-offset: 1px;
	}

	:global(.webui-tree-grid .ag-row-selected .tree-toggle) {
		color: var(--webui-tree-accent, #1d4ed8) !important;
	}

	/* Tree label styling - match grid font size (xs = 11px) */
	:global(.webui-tree-grid .tree-label) {
		overflow: hidden;
		text-overflow: ellipsis;
		font-size: var(--ag-font-size, 11px) !important;
	}

	/* Parent rows (has children / group rows) - ALL columns bold */
	:global(.webui-tree-grid .ag-row-group),
	:global(.webui-tree-grid .ag-row-group .ag-cell),
	:global(.webui-tree-grid .ag-row-group .ag-cell *),
	:global(.webui-tree-grid .ag-row-group-expanded),
	:global(.webui-tree-grid .ag-row-group-expanded .ag-cell),
	:global(.webui-tree-grid .ag-row-group-expanded .ag-cell *),
	:global(.webui-tree-grid .ag-row-group-contracted),
	:global(.webui-tree-grid .ag-row-group-contracted .ag-cell),
	:global(.webui-tree-grid .ag-row-group-contracted .ag-cell *) {
		font-weight: 600 !important;
	}

	/* Leaf rows (no children) - ALL columns NOT bold */
	:global(.webui-tree-grid .ag-row:not(.ag-row-group)),
	:global(.webui-tree-grid .ag-row:not(.ag-row-group) .ag-cell),
	:global(.webui-tree-grid .ag-row:not(.ag-row-group) .ag-cell *) {
		font-weight: 400 !important;
	}

	/* Cell content vertical centering */
	:global(.webui-tree-grid .ag-cell) {
		display: flex !important;
		align-items: center !important;
	}

	:global(.webui-tree-grid .ag-cell-value) {
		display: flex !important;
		align-items: center !important;
		width: 100%;
		overflow: hidden;
	}

	/* ALL cells - allow wrap, compact line-height */
	:global(.webui-tree-grid .ag-cell),
	:global(.webui-tree-grid .ag-cell-value),
	:global(.webui-tree-grid .ag-cell-value span),
	:global(.webui-tree-grid .ag-cell-value div),
	:global(.webui-tree-grid .ag-cell-wrapper),
	:global(.webui-tree-grid .ag-cell-wrapper span),
	:global(.webui-tree-grid .ag-cell-wrapper div) {
		white-space: normal !important;
		word-wrap: break-word !important;
		overflow-wrap: break-word !important;
		line-height: 1.2 !important;
	}

	/* Compact cell padding */
	:global(.webui-tree-grid .ag-cell) {
		padding-top: 2px !important;
		padding-bottom: 2px !important;
	}

	/* Row styling */
	:global(.webui-tree-grid .ag-row) {
		transition: background-color 0.15s ease;
	}

	/* Focus indicator - accessibility */
	:global(.webui-tree-grid .ag-cell-focus) {
		outline: 2px solid var(--webui-tree-accent, #3b82f6) !important;
		outline-offset: -2px;
	}

	:global(.webui-tree-grid .ag-row-focus) {
		box-shadow: inset 0 0 0 1px var(--webui-tree-accent, #3b82f6);
	}

	/* Header styling */
	:global(.webui-tree-grid .ag-header-cell) {
		font-weight: 600;
	}

	/* Smooth scrolling */
	:global(.webui-tree-grid .ag-body-viewport) {
		scroll-behavior: auto;
	}

	/* High contrast mode support */
	@media (prefers-contrast: high) {
		:global(.webui-tree-grid .tree-toggle) {
			border: 1px solid currentColor;
		}

		:global(.webui-tree-grid .ag-row-selected) {
			border: 2px solid var(--webui-tree-accent, #3b82f6);
		}
	}

	/* Reduced motion support */
	@media (prefers-reduced-motion: reduce) {
		.loading-spinner {
			animation: none;
		}

		:global(.webui-tree-grid .tree-toggle) {
			transition: none;
		}

		:global(.webui-tree-grid .ag-row) {
			transition: none;
		}
	}

	/* ==================== Phase 2 Styles ==================== */

	/* Mini loading spinner for lazy load */
	:global(.webui-tree-grid .mini-spinner) {
		display: inline-block;
		width: 12px;
		height: 12px;
		border: 2px solid var(--webui-tree-border, #e5e7eb);
		border-top-color: var(--webui-tree-accent, #3b82f6);
		border-radius: 50%;
		animation: spin 0.6s linear infinite;
	}

	/* Drag handle */
	:global(.webui-tree-grid .tree-drag-handle) {
		opacity: 0.4;
		transition: opacity 0.15s ease;
	}

	:global(.webui-tree-grid .ag-row:hover .tree-drag-handle) {
		opacity: 1;
	}

	/* Drag indicators */
	:global(.webui-tree-grid .ag-row.tree-dragging) {
		opacity: 0.5;
		background: var(--webui-tree-hover, #e5e7eb) !important;
	}

	:global(.webui-tree-grid .drop-before) {
		border-top: 2px solid var(--webui-tree-accent, #3b82f6);
	}

	:global(.webui-tree-grid .drop-after) {
		border-bottom: 2px solid var(--webui-tree-accent, #3b82f6);
	}

	:global(.webui-tree-grid .drop-inside) {
		background: rgba(59, 130, 246, 0.1) !important;
		outline: 2px dashed var(--webui-tree-accent, #3b82f6);
		outline-offset: -2px;
	}

	/* Dark mode drag indicators */
	:global(.dark .webui-tree-grid .ag-row.tree-dragging) {
		background: var(--webui-tree-hover, #4b5563) !important;
	}

	/* ==================== Child Count Badge ==================== */

	:global(.webui-tree-grid .tree-child-count) {
		margin-left: 6px;
		padding: 1px 6px;
		font-size: 11px;
		font-weight: 500;
		color: #6b7280;
		background: #f3f4f6;
		border-radius: 10px;
		cursor: help;
	}

	:global(.dark .webui-tree-grid .tree-child-count) {
		color: #9ca3af;
		background: #374151;
	}

	:global(.webui-tree-grid .ag-row:hover .tree-child-count) {
		background: #e5e7eb;
	}

	:global(.dark .webui-tree-grid .ag-row:hover .tree-child-count) {
		background: #4b5563;
	}

	/* ==================== Status Bar ==================== */

	.webui-tree-statusbar {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 4px 12px;
		background: var(--webui-tree-header-bg, #f3f4f6);
		border-top: 1px solid var(--webui-tree-border, #e5e7eb);
		font-size: var(--hbc-font-size-xs, 11px);
		font-weight: 600;
		color: var(--webui-tree-text, #6b7280);
		height: 28px;
	}

	:global(.dark) .webui-tree-statusbar {
		background: var(--webui-tree-header-bg, #374151);
		border-color: var(--webui-tree-border, #4b5563);
		color: var(--webui-tree-text, #9ca3af);
	}

	.statusbar-item {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.statusbar-label {
		color: #9ca3af;
	}

	:global(.dark) .statusbar-label {
		color: #6b7280;
	}

	.statusbar-value {
		font-weight: 600;
		color: var(--webui-tree-accent, #3b82f6);
	}

	.statusbar-divider {
		color: #d1d5db;
	}

	:global(.dark) .statusbar-divider {
		color: #4b5563;
	}

	/* ==================== Long Text with Tooltip ==================== */

	:global(.webui-tree-grid .tree-cell-text),
	:global(.webui-tree-grid .tree-cell-description) {
		display: block;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		cursor: help;
	}

	:global(.webui-tree-grid .tree-cell-description) {
		color: #6b7280;
		font-size: 12px;
	}

	:global(.dark .webui-tree-grid .tree-cell-description) {
		color: #9ca3af;
	}
</style>
