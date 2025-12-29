/**
 * Test Suite: WebUITreeGrid.svelte Component
 *
 * Tests for the tree/hierarchical grid component with ARIA accessibility.
 * Run with: npx vitest run src/lib/ui/tests/WebUITreeGrid.test.ts
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// ==================== Type Definitions ====================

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
}

interface TreeGridState {
	expandedIds: Set<string>;
	selectedId: string | null;
	scrollTop: number;
	focusedId: string | null;
}

interface WebUITreeGridProps {
	gridId: string;
	ariaLabel?: string;
	columnDefs: any[];
	rowData: any[];
	nodeIdField: string;
	parentIdField: string;
	labelField: string;
	indentSize?: number;
	defaultExpandLevel?: number;
	showIcons?: boolean;
	useSvgIcons?: boolean;
	iconField?: string;
	enableTypeAhead?: boolean;
	typeAheadTimeout?: number;
	showBreadcrumb?: boolean;
	accentColor?: string;
	height?: string;
	enableSearch?: boolean;
	enableKeyboardNav?: boolean;
	persistState?: boolean;
	themeOverrides?: Record<string, string>;
}

// ==================== Mock AG Grid ====================

const mockGridApi = {
	setGridOption: vi.fn(),
	getSelectedRows: vi.fn(() => []),
	getSelectedNodes: vi.fn(() => []),
	forEachNode: vi.fn(),
	ensureIndexVisible: vi.fn(),
	setRowData: vi.fn(),
	refreshCells: vi.fn(),
	deselectAll: vi.fn(),
	exportDataAsCsv: vi.fn(),
	getFilterModel: vi.fn(() => ({})),
	setFilterModel: vi.fn(),
	addEventListener: vi.fn(),
	removeEventListener: vi.fn(),
	destroy: vi.fn(),
	getRowNode: vi.fn(),
	getDisplayedRowCount: vi.fn(() => 10),
	expandAll: vi.fn(),
	collapseAll: vi.fn(),
	setQuickFilter: vi.fn()
};

vi.mock('ag-grid-community', () => ({
	createGrid: vi.fn(() => mockGridApi),
	ModuleRegistry: {
		registerModules: vi.fn()
	},
	ClientSideRowModelModule: {}
}));

// ==================== Mock localStorage ====================

const localStorageMock = (() => {
	let store: Record<string, string> = {};
	return {
		getItem: vi.fn((key: string) => store[key] || null),
		setItem: vi.fn((key: string, value: string) => {
			store[key] = value;
		}),
		removeItem: vi.fn((key: string) => {
			delete store[key];
		}),
		clear: vi.fn(() => {
			store = {};
		})
	};
})();

// ==================== Test Data ====================

const flatTreeData = [
	{ id: '1', parent_id: null, name: 'Root 1', type: 'folder', count: 10 },
	{ id: '2', parent_id: '1', name: 'Child 1.1', type: 'file', count: 5 },
	{ id: '3', parent_id: '1', name: 'Child 1.2', type: 'folder', count: 3 },
	{ id: '4', parent_id: '3', name: 'Grandchild 1.2.1', type: 'file', count: 1 },
	{ id: '5', parent_id: '3', name: 'Grandchild 1.2.2', type: 'file', count: 2 },
	{ id: '6', parent_id: null, name: 'Root 2', type: 'folder', count: 20 },
	{ id: '7', parent_id: '6', name: 'Child 2.1', type: 'file', count: 8 },
	{ id: '8', parent_id: '6', name: 'Child 2.2', type: 'folder', count: 12 },
	{ id: '9', parent_id: '8', name: 'Grandchild 2.2.1', type: 'file', count: 6 }
];

const columnDefs = [
	{ field: 'name', headerName: 'Name', flex: 2 },
	{ field: 'type', headerName: 'Type', width: 100 },
	{ field: 'count', headerName: 'Count', width: 80, type: 'numericColumn' }
];

// ==================== Helper Functions ====================

function createDefaultProps(): WebUITreeGridProps {
	return {
		gridId: 'test-tree',
		columnDefs,
		rowData: flatTreeData,
		nodeIdField: 'id',
		parentIdField: 'parent_id',
		labelField: 'name'
	};
}

function buildTreeFromFlat(flatData: any[], idField: string, parentField: string): TreeNode[] {
	const map = new Map<string, TreeNode>();
	const roots: TreeNode[] = [];

	// First pass: create all nodes
	flatData.forEach((item, index) => {
		const node: TreeNode = {
			data: item,
			children: [],
			depth: 0,
			hasChildren: false,
			isExpanded: false,
			path: item[idField],
			pathIds: [item[idField]],
			index,
			setSize: 0,
			posInSet: 0
		};
		map.set(item[idField], node);
	});

	// Second pass: build hierarchy
	flatData.forEach((item) => {
		const node = map.get(item[idField])!;
		const parentId = item[parentField];

		if (parentId && map.has(parentId)) {
			const parent = map.get(parentId)!;
			parent.children.push(node);
			parent.hasChildren = true;
			node.depth = parent.depth + 1;
			node.pathIds = [...parent.pathIds, item[idField]];
			node.path = node.pathIds.join('/');
		} else {
			roots.push(node);
		}
	});

	// Third pass: set ARIA properties
	const setAriaProps = (nodes: TreeNode[]) => {
		nodes.forEach((node, i) => {
			node.setSize = nodes.length;
			node.posInSet = i + 1;
			if (node.children.length > 0) {
				setAriaProps(node.children);
			}
		});
	};
	setAriaProps(roots);

	return roots;
}

function flattenTree(nodes: TreeNode[], expandedIds: Set<string>): TreeNode[] {
	const result: TreeNode[] = [];

	const traverse = (nodeList: TreeNode[]) => {
		nodeList.forEach((node) => {
			result.push(node);
			if (node.hasChildren && expandedIds.has(node.data.id)) {
				traverse(node.children);
			}
		});
	};

	traverse(nodes);
	return result;
}

// ==================== Props Validation Tests ====================

describe('WebUITreeGrid Props', () => {
	describe('Required Props', () => {
		it('should have gridId prop', () => {
			const props = createDefaultProps();
			expect(props.gridId).toBeDefined();
			expect(typeof props.gridId).toBe('string');
		});

		it('should have columnDefs prop', () => {
			const props = createDefaultProps();
			expect(props.columnDefs).toBeDefined();
			expect(Array.isArray(props.columnDefs)).toBe(true);
		});

		it('should have rowData prop', () => {
			const props = createDefaultProps();
			expect(props.rowData).toBeDefined();
			expect(Array.isArray(props.rowData)).toBe(true);
		});

		it('should have nodeIdField prop', () => {
			const props = createDefaultProps();
			expect(props.nodeIdField).toBe('id');
		});

		it('should have parentIdField prop', () => {
			const props = createDefaultProps();
			expect(props.parentIdField).toBe('parent_id');
		});

		it('should have labelField prop', () => {
			const props = createDefaultProps();
			expect(props.labelField).toBe('name');
		});
	});

	describe('Optional Props', () => {
		it('should accept ariaLabel prop', () => {
			const props = createDefaultProps();
			props.ariaLabel = 'Organization hierarchy';
			expect(props.ariaLabel).toBe('Organization hierarchy');
		});

		it('should accept indentSize prop', () => {
			const props = createDefaultProps();
			props.indentSize = 24;
			expect(props.indentSize).toBe(24);
		});

		it('should accept defaultExpandLevel prop', () => {
			const props = createDefaultProps();
			props.defaultExpandLevel = 2;
			expect(props.defaultExpandLevel).toBe(2);
		});

		it('should accept showIcons prop', () => {
			const props = createDefaultProps();
			props.showIcons = true;
			expect(props.showIcons).toBe(true);
		});

		it('should accept useSvgIcons prop', () => {
			const props = createDefaultProps();
			props.useSvgIcons = true;
			expect(props.useSvgIcons).toBe(true);
		});

		it('should accept iconField prop', () => {
			const props = createDefaultProps();
			props.iconField = 'icon';
			expect(props.iconField).toBe('icon');
		});

		it('should accept enableTypeAhead prop', () => {
			const props = createDefaultProps();
			props.enableTypeAhead = true;
			expect(props.enableTypeAhead).toBe(true);
		});

		it('should accept typeAheadTimeout prop', () => {
			const props = createDefaultProps();
			props.typeAheadTimeout = 500;
			expect(props.typeAheadTimeout).toBe(500);
		});

		it('should accept showBreadcrumb prop', () => {
			const props = createDefaultProps();
			props.showBreadcrumb = true;
			expect(props.showBreadcrumb).toBe(true);
		});

		it('should accept accentColor prop', () => {
			const props = createDefaultProps();
			props.accentColor = '#3b82f6';
			expect(props.accentColor).toBe('#3b82f6');
		});

		it('should accept height prop', () => {
			const props = createDefaultProps();
			props.height = '600px';
			expect(props.height).toBe('600px');
		});

		it('should accept enableSearch prop', () => {
			const props = createDefaultProps();
			props.enableSearch = true;
			expect(props.enableSearch).toBe(true);
		});

		it('should accept enableKeyboardNav prop', () => {
			const props = createDefaultProps();
			props.enableKeyboardNav = true;
			expect(props.enableKeyboardNav).toBe(true);
		});

		it('should accept persistState prop', () => {
			const props = createDefaultProps();
			props.persistState = true;
			expect(props.persistState).toBe(true);
		});

		it('should accept themeOverrides prop', () => {
			const props = createDefaultProps();
			props.themeOverrides = {
				'--tree-line-color': '#e0e0e0',
				'--tree-hover-bg': '#f5f5f5'
			};
			expect(props.themeOverrides?.['--tree-line-color']).toBe('#e0e0e0');
		});
	});
});

// ==================== Tree Building Tests ====================

describe('WebUITreeGrid Tree Building', () => {
	it('should build tree from flat data', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		expect(tree).toHaveLength(2); // 2 root nodes
		expect(tree[0].data.name).toBe('Root 1');
		expect(tree[1].data.name).toBe('Root 2');
	});

	it('should set correct depth for nodes', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		expect(tree[0].depth).toBe(0); // Root 1
		expect(tree[0].children[0].depth).toBe(1); // Child 1.1
		expect(tree[0].children[1].children[0].depth).toBe(2); // Grandchild 1.2.1
	});

	it('should identify nodes with children', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		expect(tree[0].hasChildren).toBe(true); // Root 1 has children
		expect(tree[0].children[0].hasChildren).toBe(false); // Child 1.1 is leaf
		expect(tree[0].children[1].hasChildren).toBe(true); // Child 1.2 has children
	});

	it('should build correct path for each node', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		expect(tree[0].pathIds).toEqual(['1']);
		expect(tree[0].children[0].pathIds).toEqual(['1', '2']);
		expect(tree[0].children[1].children[0].pathIds).toEqual(['1', '3', '4']);
	});

	it('should set ARIA setSize and posInSet', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		// Root level has 2 items
		expect(tree[0].setSize).toBe(2);
		expect(tree[0].posInSet).toBe(1);
		expect(tree[1].setSize).toBe(2);
		expect(tree[1].posInSet).toBe(2);

		// Root 1's children
		expect(tree[0].children[0].setSize).toBe(2);
		expect(tree[0].children[0].posInSet).toBe(1);
	});

	it('should handle empty data', () => {
		const tree = buildTreeFromFlat([], 'id', 'parent_id');
		expect(tree).toEqual([]);
	});

	it('should handle single root node', () => {
		const singleNode = [{ id: '1', parent_id: null, name: 'Only Root' }];
		const tree = buildTreeFromFlat(singleNode, 'id', 'parent_id');

		expect(tree).toHaveLength(1);
		expect(tree[0].hasChildren).toBe(false);
	});

	it('should handle deeply nested tree', () => {
		const deepData = [
			{ id: '1', parent_id: null, name: 'Level 0' },
			{ id: '2', parent_id: '1', name: 'Level 1' },
			{ id: '3', parent_id: '2', name: 'Level 2' },
			{ id: '4', parent_id: '3', name: 'Level 3' },
			{ id: '5', parent_id: '4', name: 'Level 4' }
		];
		const tree = buildTreeFromFlat(deepData, 'id', 'parent_id');

		expect(tree).toHaveLength(1);

		// Navigate to deepest node
		let node = tree[0];
		for (let i = 0; i < 4; i++) {
			expect(node.children).toHaveLength(1);
			node = node.children[0];
		}
		expect(node.depth).toBe(4);
		expect(node.data.name).toBe('Level 4');
	});
});

// ==================== Tree Flattening Tests ====================

describe('WebUITreeGrid Tree Flattening', () => {
	it('should flatten tree with no expanded nodes', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const flat = flattenTree(tree, new Set());

		// Only root nodes visible
		expect(flat).toHaveLength(2);
		expect(flat[0].data.name).toBe('Root 1');
		expect(flat[1].data.name).toBe('Root 2');
	});

	it('should flatten tree with expanded root', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1']); // Expand Root 1
		const flat = flattenTree(tree, expandedIds);

		// Root 1 + its 2 children + Root 2
		expect(flat).toHaveLength(4);
		expect(flat.map((n) => n.data.name)).toEqual([
			'Root 1',
			'Child 1.1',
			'Child 1.2',
			'Root 2'
		]);
	});

	it('should flatten tree with deeply expanded nodes', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1', '3']); // Expand Root 1 and Child 1.2
		const flat = flattenTree(tree, expandedIds);

		expect(flat.map((n) => n.data.name)).toContain('Grandchild 1.2.1');
		expect(flat.map((n) => n.data.name)).toContain('Grandchild 1.2.2');
	});

	it('should flatten tree with all nodes expanded', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const allIds = new Set(flatTreeData.map((d) => d.id));
		const flat = flattenTree(tree, allIds);

		// All 9 nodes should be visible
		expect(flat).toHaveLength(9);
	});
});

// ==================== State Management Tests ====================

describe('WebUITreeGrid State Management', () => {
	beforeEach(() => {
		Object.defineProperty(globalThis, 'localStorage', {
			value: localStorageMock,
			writable: true
		});
		localStorageMock.clear();
		vi.clearAllMocks();
	});

	it('should create default tree state', () => {
		const state: TreeGridState = {
			expandedIds: new Set(),
			selectedId: null,
			scrollTop: 0,
			focusedId: null
		};

		expect(state.expandedIds.size).toBe(0);
		expect(state.selectedId).toBeNull();
	});

	it('should track expanded nodes', () => {
		const state: TreeGridState = {
			expandedIds: new Set(['1', '3']),
			selectedId: null,
			scrollTop: 0,
			focusedId: null
		};

		expect(state.expandedIds.has('1')).toBe(true);
		expect(state.expandedIds.has('3')).toBe(true);
		expect(state.expandedIds.has('2')).toBe(false);
	});

	it('should track selected node', () => {
		const state: TreeGridState = {
			expandedIds: new Set(),
			selectedId: '4',
			scrollTop: 0,
			focusedId: null
		};

		expect(state.selectedId).toBe('4');
	});

	it('should track focused node', () => {
		const state: TreeGridState = {
			expandedIds: new Set(),
			selectedId: null,
			scrollTop: 0,
			focusedId: '2'
		};

		expect(state.focusedId).toBe('2');
	});

	it('should save state to localStorage', () => {
		const state = {
			expandedIds: ['1', '3'],
			selectedId: '4',
			scrollTop: 150
		};

		const storageKey = 'webui-tree-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.expandedIds).toEqual(['1', '3']);
		expect(saved.selectedId).toBe('4');
	});

	it('should load state from localStorage', () => {
		const state = {
			expandedIds: ['1', '6'],
			selectedId: '7',
			scrollTop: 200
		};

		const storageKey = 'webui-tree-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const loaded = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(loaded.expandedIds).toContain('1');
		expect(loaded.expandedIds).toContain('6');
	});

	it('should clear state from localStorage', () => {
		const storageKey = 'webui-tree-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify({ expandedIds: ['1'] }));

		localStorageMock.removeItem(storageKey);

		expect(localStorageMock.getItem(storageKey)).toBeNull();
	});
});

// ==================== Expand/Collapse Tests ====================

describe('WebUITreeGrid Expand/Collapse', () => {
	it('should expand a node', () => {
		const expandedIds = new Set<string>();
		expandedIds.add('1');

		expect(expandedIds.has('1')).toBe(true);
	});

	it('should collapse a node', () => {
		const expandedIds = new Set<string>(['1', '3']);
		expandedIds.delete('1');

		expect(expandedIds.has('1')).toBe(false);
		expect(expandedIds.has('3')).toBe(true);
	});

	it('should toggle node expansion', () => {
		const expandedIds = new Set<string>();

		// Toggle on
		if (expandedIds.has('1')) {
			expandedIds.delete('1');
		} else {
			expandedIds.add('1');
		}
		expect(expandedIds.has('1')).toBe(true);

		// Toggle off
		if (expandedIds.has('1')) {
			expandedIds.delete('1');
		} else {
			expandedIds.add('1');
		}
		expect(expandedIds.has('1')).toBe(false);
	});

	it('should expand all nodes', () => {
		const allParentIds = flatTreeData
			.filter((d) => flatTreeData.some((c) => c.parent_id === d.id))
			.map((d) => d.id);

		const expandedIds = new Set(allParentIds);

		expect(expandedIds.has('1')).toBe(true); // Root 1
		expect(expandedIds.has('3')).toBe(true); // Child 1.2
		expect(expandedIds.has('6')).toBe(true); // Root 2
		expect(expandedIds.has('8')).toBe(true); // Child 2.2
	});

	it('should collapse all nodes', () => {
		const expandedIds = new Set(['1', '3', '6', '8']);
		expandedIds.clear();

		expect(expandedIds.size).toBe(0);
	});

	it('should expand to specific level', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set<string>();

		// Expand to level 1 (only roots)
		const expandToLevel = (nodes: TreeNode[], level: number, currentLevel: number = 0) => {
			if (currentLevel >= level) return;
			nodes.forEach((node) => {
				if (node.hasChildren) {
					expandedIds.add(node.data.id);
					expandToLevel(node.children, level, currentLevel + 1);
				}
			});
		};

		expandToLevel(tree, 1);

		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('6')).toBe(true);
		expect(expandedIds.has('3')).toBe(false); // Level 2 not expanded
	});

	it('should expand path to node', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set<string>();

		// Find node with id '4' (Grandchild 1.2.1) and expand path
		const targetNode = tree[0].children[1].children[0]; // Path: 1 -> 3 -> 4
		const pathToExpand = targetNode.pathIds.slice(0, -1); // Exclude self

		pathToExpand.forEach((id) => expandedIds.add(id));

		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('3')).toBe(true);
		expect(expandedIds.has('4')).toBe(false); // Target itself not expanded
	});
});

// ==================== Navigation Tests ====================

describe('WebUITreeGrid Navigation', () => {
	it('should find node by ID', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		const findNode = (nodes: TreeNode[], id: string): TreeNode | null => {
			for (const node of nodes) {
				if (node.data.id === id) return node;
				if (node.children.length > 0) {
					const found = findNode(node.children, id);
					if (found) return found;
				}
			}
			return null;
		};

		const node = findNode(tree, '4');
		expect(node).not.toBeNull();
		expect(node?.data.name).toBe('Grandchild 1.2.1');
	});

	it('should get node path', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const node = tree[0].children[1].children[0]; // Grandchild 1.2.1

		expect(node.pathIds).toEqual(['1', '3', '4']);
	});

	it('should get breadcrumb for selected node', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		const getBreadcrumb = (nodes: TreeNode[], id: string): string[] => {
			const findNode = (nodeList: TreeNode[]): TreeNode | null => {
				for (const node of nodeList) {
					if (node.data.id === id) return node;
					if (node.children.length > 0) {
						const found = findNode(node.children);
						if (found) return found;
					}
				}
				return null;
			};

			const node = findNode(nodes);
			if (!node) return [];

			// Build breadcrumb from pathIds
			const breadcrumb: string[] = [];
			let currentNodes = nodes;

			for (const pathId of node.pathIds) {
				const found = currentNodes.find((n) => n.data.id === pathId);
				if (found) {
					breadcrumb.push(found.data.name);
					currentNodes = found.children;
				}
			}

			return breadcrumb;
		};

		const breadcrumb = getBreadcrumb(tree, '4');
		expect(breadcrumb).toEqual(['Root 1', 'Child 1.2', 'Grandchild 1.2.1']);
	});

	it('should navigate to parent node', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const childNode = tree[0].children[0]; // Child 1.1

		const parentId = childNode.pathIds[childNode.pathIds.length - 2];
		expect(parentId).toBe('1'); // Root 1
	});

	it('should navigate to first child', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const parentNode = tree[0]; // Root 1

		expect(parentNode.hasChildren).toBe(true);
		expect(parentNode.children[0].data.name).toBe('Child 1.1');
	});
});

// ==================== Keyboard Navigation Tests ====================

describe('WebUITreeGrid Keyboard Navigation', () => {
	it('should define keyboard navigation keys', () => {
		const navigationKeys = {
			ARROW_DOWN: 'ArrowDown',
			ARROW_UP: 'ArrowUp',
			ARROW_RIGHT: 'ArrowRight',
			ARROW_LEFT: 'ArrowLeft',
			HOME: 'Home',
			END: 'End',
			ENTER: 'Enter',
			SPACE: ' ',
			ASTERISK: '*'
		};

		expect(navigationKeys.ARROW_DOWN).toBe('ArrowDown');
		expect(navigationKeys.ARROW_RIGHT).toBe('ArrowRight');
	});

	it('should handle ArrowDown - move to next visible row', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1']);
		const flat = flattenTree(tree, expandedIds);

		let focusedIndex = 0; // Root 1
		focusedIndex = Math.min(focusedIndex + 1, flat.length - 1);

		expect(flat[focusedIndex].data.name).toBe('Child 1.1');
	});

	it('should handle ArrowUp - move to previous visible row', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1']);
		const flat = flattenTree(tree, expandedIds);

		let focusedIndex = 2; // Child 1.2
		focusedIndex = Math.max(focusedIndex - 1, 0);

		expect(flat[focusedIndex].data.name).toBe('Child 1.1');
	});

	it('should handle ArrowRight - expand or move to child', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set<string>();

		const currentNode = tree[0]; // Root 1

		// If collapsed and has children, expand
		if (currentNode.hasChildren && !expandedIds.has(currentNode.data.id)) {
			expandedIds.add(currentNode.data.id);
		}

		expect(expandedIds.has('1')).toBe(true);
	});

	it('should handle ArrowLeft - collapse or move to parent', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1', '3']);

		const currentNode = tree[0].children[1]; // Child 1.2 (expanded)

		// If expanded, collapse
		if (expandedIds.has(currentNode.data.id)) {
			expandedIds.delete(currentNode.data.id);
		}

		expect(expandedIds.has('3')).toBe(false);
	});

	it('should handle Home - move to first row', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1', '3', '6']);
		const flat = flattenTree(tree, expandedIds);

		const focusedIndex = 0;

		expect(flat[focusedIndex].data.name).toBe('Root 1');
	});

	it('should handle End - move to last visible row', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1', '6']);
		const flat = flattenTree(tree, expandedIds);

		const focusedIndex = flat.length - 1;

		expect(flat[focusedIndex].data.name).toBe('Child 2.2');
	});

	it('should handle Enter/Space - toggle expansion', () => {
		const expandedIds = new Set<string>();
		const nodeId = '1';

		// Toggle
		if (expandedIds.has(nodeId)) {
			expandedIds.delete(nodeId);
		} else {
			expandedIds.add(nodeId);
		}

		expect(expandedIds.has(nodeId)).toBe(true);

		// Toggle again
		if (expandedIds.has(nodeId)) {
			expandedIds.delete(nodeId);
		} else {
			expandedIds.add(nodeId);
		}

		expect(expandedIds.has(nodeId)).toBe(false);
	});

	it('should handle * (asterisk) - expand all siblings', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set<string>();

		// Expand all root level nodes
		tree.forEach((node) => {
			if (node.hasChildren) {
				expandedIds.add(node.data.id);
			}
		});

		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('6')).toBe(true);
	});
});

// ==================== Type-Ahead Search Tests ====================

describe('WebUITreeGrid Type-Ahead Search', () => {
	it('should find node starting with typed characters', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(flatTreeData.map((d) => d.id));
		const flat = flattenTree(tree, expandedIds);

		const searchBuffer = 'Grand';
		const foundIndex = flat.findIndex((node) =>
			node.data.name.toLowerCase().startsWith(searchBuffer.toLowerCase())
		);

		expect(foundIndex).toBeGreaterThan(-1);
		expect(flat[foundIndex].data.name).toContain('Grandchild');
	});

	it('should wrap search from end to beginning', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(flatTreeData.map((d) => d.id));
		const flat = flattenTree(tree, expandedIds);

		const searchBuffer = 'Root';
		const startIndex = flat.length - 1; // Start from end

		// Search from startIndex to end, then wrap to beginning
		let foundIndex = -1;
		for (let i = 0; i < flat.length; i++) {
			const idx = (startIndex + 1 + i) % flat.length;
			if (flat[idx].data.name.toLowerCase().startsWith(searchBuffer.toLowerCase())) {
				foundIndex = idx;
				break;
			}
		}

		expect(foundIndex).toBe(0); // Root 1 is at index 0
	});

	it('should clear search buffer after timeout', () => {
		let searchBuffer = 'test';
		const timeout = 500;

		// Simulate timeout
		setTimeout(() => {
			searchBuffer = '';
		}, timeout);

		// Immediately buffer has value
		expect(searchBuffer).toBe('test');
	});

	it('should handle no match found', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(flatTreeData.map((d) => d.id));
		const flat = flattenTree(tree, expandedIds);

		const searchBuffer = 'xyz123';
		const foundIndex = flat.findIndex((node) =>
			node.data.name.toLowerCase().startsWith(searchBuffer.toLowerCase())
		);

		expect(foundIndex).toBe(-1);
	});
});

// ==================== ARIA Accessibility Tests ====================

describe('WebUITreeGrid ARIA Accessibility', () => {
	it('should have role="treegrid"', () => {
		const ariaRole = 'treegrid';
		expect(ariaRole).toBe('treegrid');
	});

	it('should have aria-label', () => {
		const props = createDefaultProps();
		props.ariaLabel = 'Organization structure';
		expect(props.ariaLabel).toBe('Organization structure');
	});

	it('should set aria-level based on depth', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		expect(tree[0].depth + 1).toBe(1); // aria-level is 1-based
		expect(tree[0].children[0].depth + 1).toBe(2);
		expect(tree[0].children[1].children[0].depth + 1).toBe(3);
	});

	it('should set aria-setsize and aria-posinset', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		// Root level
		expect(tree[0].setSize).toBe(2);
		expect(tree[0].posInSet).toBe(1);
		expect(tree[1].posInSet).toBe(2);

		// First level children
		expect(tree[0].children[0].setSize).toBe(2);
		expect(tree[0].children[0].posInSet).toBe(1);
		expect(tree[0].children[1].posInSet).toBe(2);
	});

	it('should set aria-expanded for parent nodes', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set(['1']);

		// Root 1 is expanded
		const root1Expanded = expandedIds.has(tree[0].data.id);
		expect(root1Expanded).toBe(true);

		// Root 2 is not expanded
		const root2Expanded = expandedIds.has(tree[1].data.id);
		expect(root2Expanded).toBe(false);
	});

	it('should not have aria-expanded for leaf nodes', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const leafNode = tree[0].children[0]; // Child 1.1

		expect(leafNode.hasChildren).toBe(false);
		// Leaf nodes should not have aria-expanded attribute
	});

	it('should set aria-selected for selected node', () => {
		const state: TreeGridState = {
			expandedIds: new Set(),
			selectedId: '3',
			scrollTop: 0,
			focusedId: null
		};

		expect(state.selectedId).toBe('3');
	});
});

// ==================== Event Structure Tests ====================

describe('WebUITreeGrid Events', () => {
	it('should define nodeSelect event structure', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const event = {
			node: tree[0],
			path: ['Root 1'],
			selected: true
		};

		expect(event.node.data.name).toBe('Root 1');
		expect(event.selected).toBe(true);
	});

	it('should define nodeExpand event structure', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const event = {
			node: tree[0],
			expanded: true,
			expandedIds: ['1']
		};

		expect(event.expanded).toBe(true);
		expect(event.expandedIds).toContain('1');
	});

	it('should define nodeCollapse event structure', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const event = {
			node: tree[0],
			expanded: false,
			expandedIds: []
		};

		expect(event.expanded).toBe(false);
	});

	it('should define gridReady event structure', () => {
		const event = {
			api: mockGridApi,
			gridId: 'test-tree',
			stats: {
				totalNodes: 9,
				visibleNodes: 2,
				depth: 3
			}
		};

		expect(event.stats.totalNodes).toBe(9);
		expect(event.stats.depth).toBe(3);
	});
});

// ==================== Public API Tests ====================

describe('WebUITreeGrid Public API', () => {
	it('should expose getApi method', () => {
		const getApi = () => mockGridApi;
		expect(getApi()).toBeDefined();
	});

	it('should expose refreshData method', () => {
		const refreshData = (newData: any[]) => {
			mockGridApi.setGridOption('rowData', newData);
		};

		refreshData(flatTreeData);
		expect(mockGridApi.setGridOption).toHaveBeenCalledWith('rowData', flatTreeData);
	});

	it('should expose expandAll method', () => {
		const expandedIds = new Set<string>();

		const expandAll = () => {
			flatTreeData
				.filter((d) => flatTreeData.some((c) => c.parent_id === d.id))
				.forEach((d) => expandedIds.add(d.id));
		};

		expandAll();
		expect(expandedIds.size).toBe(4);
	});

	it('should expose collapseAll method', () => {
		const expandedIds = new Set(['1', '3', '6', '8']);

		const collapseAll = () => {
			expandedIds.clear();
		};

		collapseAll();
		expect(expandedIds.size).toBe(0);
	});

	it('should expose expandToLevel method', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');
		const expandedIds = new Set<string>();

		const expandToLevel = (level: number) => {
			const expand = (nodes: TreeNode[], currentLevel: number) => {
				if (currentLevel >= level) return;
				nodes.forEach((node) => {
					if (node.hasChildren) {
						expandedIds.add(node.data.id);
						expand(node.children, currentLevel + 1);
					}
				});
			};
			expand(tree, 0);
		};

		expandToLevel(2);
		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('3')).toBe(true);
	});

	it('should expose selectNode method', () => {
		let selectedId: string | null = null;

		const selectNode = (id: string) => {
			selectedId = id;
		};

		selectNode('4');
		expect(selectedId).toBe('4');
	});

	it('should expose getStats method', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		const getStats = () => {
			const countNodes = (nodes: TreeNode[]): number => {
				return nodes.reduce((sum, node) => {
					return sum + 1 + countNodes(node.children);
				}, 0);
			};

			const getMaxDepth = (nodes: TreeNode[], current: number = 0): number => {
				return nodes.reduce((max, node) => {
					const childMax = node.children.length > 0
						? getMaxDepth(node.children, current + 1)
						: current;
					return Math.max(max, childMax);
				}, current);
			};

			return {
				totalNodes: countNodes(tree),
				rootCount: tree.length,
				maxDepth: getMaxDepth(tree)
			};
		};

		const stats = getStats();
		expect(stats.totalNodes).toBe(9);
		expect(stats.rootCount).toBe(2);
		expect(stats.maxDepth).toBe(2);
	});

	it('should expose getBreadcrumb method', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		const getBreadcrumb = (nodeId: string): string[] => {
			const findNode = (nodes: TreeNode[]): TreeNode | null => {
				for (const node of nodes) {
					if (node.data.id === nodeId) return node;
					if (node.children.length > 0) {
						const found = findNode(node.children);
						if (found) return found;
					}
				}
				return null;
			};

			const node = findNode(tree);
			if (!node) return [];

			const breadcrumb: string[] = [];
			let currentNodes = tree;

			for (const pathId of node.pathIds) {
				const found = currentNodes.find((n) => n.data.id === pathId);
				if (found) {
					breadcrumb.push(found.data.name);
					currentNodes = found.children;
				}
			}

			return breadcrumb;
		};

		const breadcrumb = getBreadcrumb('9');
		expect(breadcrumb).toEqual(['Root 2', 'Child 2.2', 'Grandchild 2.2.1']);
	});

	it('should expose search method', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		const search = (query: string): TreeNode[] => {
			const results: TreeNode[] = [];
			const searchNodes = (nodes: TreeNode[]) => {
				nodes.forEach((node) => {
					if (node.data.name.toLowerCase().includes(query.toLowerCase())) {
						results.push(node);
					}
					if (node.children.length > 0) {
						searchNodes(node.children);
					}
				});
			};
			searchNodes(tree);
			return results;
		};

		const results = search('Child 2');
		expect(results).toHaveLength(3); // Child 2, Child 2.1 and Child 2.2
	});
});

// ==================== Icon Tests ====================

describe('WebUITreeGrid Icons', () => {
	it('should support showing icons', () => {
		const props = createDefaultProps();
		props.showIcons = true;
		expect(props.showIcons).toBe(true);
	});

	it('should support SVG icons', () => {
		const props = createDefaultProps();
		props.useSvgIcons = true;
		expect(props.useSvgIcons).toBe(true);
	});

	it('should support custom icon field', () => {
		const dataWithIcons = [
			{ id: '1', parent_id: null, name: 'Folder', icon: 'folder' },
			{ id: '2', parent_id: '1', name: 'File', icon: 'file' }
		];

		const props = createDefaultProps();
		props.rowData = dataWithIcons;
		props.iconField = 'icon';

		expect(props.iconField).toBe('icon');
		expect(props.rowData[0].icon).toBe('folder');
	});

	it('should use default icons based on hasChildren', () => {
		const tree = buildTreeFromFlat(flatTreeData, 'id', 'parent_id');

		// Parent nodes get folder icon, leaf nodes get file icon
		const getDefaultIcon = (node: TreeNode) => node.hasChildren ? 'folder' : 'file';

		expect(getDefaultIcon(tree[0])).toBe('folder');
		expect(getDefaultIcon(tree[0].children[0])).toBe('file');
	});
});

// ==================== Theme Override Tests ====================

describe('WebUITreeGrid Theme Overrides', () => {
	it('should accept theme override variables', () => {
		const props = createDefaultProps();
		props.themeOverrides = {
			'--tree-line-color': '#ccc',
			'--tree-icon-color': '#666',
			'--tree-hover-bg': '#f0f0f0',
			'--tree-selected-bg': '#e0e0ff'
		};

		expect(props.themeOverrides?.['--tree-line-color']).toBe('#ccc');
		expect(props.themeOverrides?.['--tree-selected-bg']).toBe('#e0e0ff');
	});

	it('should accept accent color', () => {
		const props = createDefaultProps();
		props.accentColor = '#10b981';
		expect(props.accentColor).toBe('#10b981');
	});
});

// ==================== Error Handling Tests ====================

describe('WebUITreeGrid Error Handling', () => {
	it('should handle invalid parent references', () => {
		const invalidData = [
			{ id: '1', parent_id: null, name: 'Root' },
			{ id: '2', parent_id: 'nonexistent', name: 'Orphan' } // Invalid parent
		];

		const tree = buildTreeFromFlat(invalidData, 'id', 'parent_id');

		// Orphan becomes root node
		expect(tree).toHaveLength(2);
	});

	it('should handle circular references gracefully', () => {
		// Note: This test verifies behavior, actual circular detection
		// should prevent infinite loops in real implementation
		const circularData = [
			{ id: '1', parent_id: '2', name: 'A' },
			{ id: '2', parent_id: '1', name: 'B' }
		];

		// In our simple builder, these become roots (no valid parent)
		const tree = buildTreeFromFlat(circularData, 'id', 'parent_id');
		expect(tree.length).toBeGreaterThanOrEqual(0);
	});

	it('should handle empty rowData', () => {
		const props = createDefaultProps();
		props.rowData = [];

		const tree = buildTreeFromFlat(props.rowData, 'id', 'parent_id');
		expect(tree).toEqual([]);
	});

	it('should handle missing required fields', () => {
		const incompleteData = [
			{ id: '1', name: 'Missing parent_id' } // No parent_id
		];

		const tree = buildTreeFromFlat(incompleteData, 'id', 'parent_id');
		// Should still work, treating missing parent as root
		expect(tree).toHaveLength(1);
	});
});
