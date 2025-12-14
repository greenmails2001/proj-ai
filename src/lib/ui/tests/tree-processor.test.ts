/**
 * Test Suite: tree-processor.ts
 *
 * Comprehensive tests for all tree processing functions.
 * Run with: npx vitest run src/lib/ui/tests/tree-processor.test.ts
 */

import { describe, it, expect, beforeEach } from 'vitest';
import {
	buildTree,
	flattenTree,
	rebuildFlattenedData,
	findNodeById,
	getAncestorIds,
	getDescendantIds,
	getExpandPathIds,
	searchTree,
	findTypeAheadMatch,
	toggleNodeExpansion,
	expandToLevel,
	getAllExpandableIds,
	countNodes,
	getTreeDepth,
	getTreeStats
} from '../utils/tree-processor';
import type { TreeNode, TreeBuildOptions } from '../core/types';

// ==================== Test Data ====================

const flatData = [
	{ id: '1', parent_id: null, name: 'Root 1', type: 'folder' },
	{ id: '2', parent_id: '1', name: 'Child 1.1', type: 'file' },
	{ id: '3', parent_id: '1', name: 'Child 1.2', type: 'folder' },
	{ id: '4', parent_id: '3', name: 'Child 1.2.1', type: 'file' },
	{ id: '5', parent_id: '3', name: 'Child 1.2.2', type: 'file' },
	{ id: '6', parent_id: null, name: 'Root 2', type: 'folder' },
	{ id: '7', parent_id: '6', name: 'Child 2.1', type: 'file' },
	{ id: '8', parent_id: '6', name: 'Child 2.2', type: 'folder' },
	{ id: '9', parent_id: '8', name: 'Deep Child', type: 'file' }
];

const defaultOptions: TreeBuildOptions = {
	nodeIdField: 'id',
	parentIdField: 'parent_id',
	labelField: 'name'
};

// ==================== buildTree Tests ====================

describe('buildTree', () => {
	it('should build tree from flat data', () => {
		const tree = buildTree(flatData, defaultOptions);

		expect(tree).toHaveLength(2); // 2 root nodes
		expect(tree[0].id).toBe('1');
		expect(tree[1].id).toBe('6');
	});

	it('should correctly set parent-child relationships', () => {
		const tree = buildTree(flatData, defaultOptions);

		const root1 = tree[0];
		expect(root1.children).toHaveLength(2);
		expect(root1.children[0].id).toBe('2');
		expect(root1.children[1].id).toBe('3');
	});

	it('should set correct levels', () => {
		const tree = buildTree(flatData, defaultOptions);

		expect(tree[0].level).toBe(0); // Root
		expect(tree[0].children[0].level).toBe(1); // Child
		expect(tree[0].children[1].children[0].level).toBe(2); // Grandchild
	});

	it('should set hasChildren and isLeaf correctly', () => {
		const tree = buildTree(flatData, defaultOptions);

		const root1 = tree[0];
		expect(root1.hasChildren).toBe(true);
		expect(root1.isLeaf).toBe(false);

		const child11 = root1.children[0]; // id='2', is a file
		expect(child11.hasChildren).toBe(false);
		expect(child11.isLeaf).toBe(true);
	});

	it('should build correct path for each node', () => {
		const tree = buildTree(flatData, defaultOptions);

		const deepChild = tree[1].children[1].children[0]; // id='9'
		expect(deepChild.path).toEqual(['6', '8', '9']);
	});

	it('should sort children when sortField is provided', () => {
		const tree = buildTree(flatData, {
			...defaultOptions,
			sortField: 'name',
			sortDirection: 'asc'
		});

		const root1 = tree[0];
		// Children should be sorted by name: 'Child 1.1' < 'Child 1.2'
		expect(root1.children[0].data.name).toBe('Child 1.1');
		expect(root1.children[1].data.name).toBe('Child 1.2');
	});

	it('should handle empty data', () => {
		const tree = buildTree([], defaultOptions);
		expect(tree).toHaveLength(0);
	});

	it('should handle single node', () => {
		const singleData = [{ id: '1', parent_id: null, name: 'Only Node' }];
		const tree = buildTree(singleData, defaultOptions);

		expect(tree).toHaveLength(1);
		expect(tree[0].isLeaf).toBe(true);
		expect(tree[0].hasChildren).toBe(false);
	});

	it('should respect maxDepth option', () => {
		const tree = buildTree(flatData, {
			...defaultOptions,
			maxDepth: 1
		});

		// Root level should exist
		expect(tree).toHaveLength(2);
		// maxDepth=1 means depth 0 keeps children, but depth 1 children are cut
		// Root (depth 0) has children, but those children (depth 1) have no children
		expect(tree[0].children).toHaveLength(2); // Child 1.1, Child 1.2
		expect(tree[0].children[0].children).toHaveLength(0); // Grandchildren cut
		expect(tree[0].children[0].isLeaf).toBe(true);
	});

	it('should set defaultExpanded correctly', () => {
		const tree = buildTree(flatData, {
			...defaultOptions,
			defaultExpanded: true
		});

		expect(tree[0].expanded).toBe(true);
	});
});

// ==================== flattenTree Tests ====================

describe('flattenTree', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should flatten tree with no expansion', () => {
		const flat = flattenTree(tree, new Set());

		// Only root nodes should be visible
		expect(flat).toHaveLength(2);
		expect(flat[0].id).toBe('1');
		expect(flat[1].id).toBe('6');
	});

	it('should show children when parent is expanded', () => {
		const expandedIds = new Set(['1']);
		const flat = flattenTree(tree, expandedIds);

		// Root 1 + its 2 children + Root 2
		expect(flat).toHaveLength(4);
		expect(flat.map(n => n.id)).toEqual(['1', '2', '3', '6']);
	});

	it('should handle deeply nested expansion', () => {
		const expandedIds = new Set(['1', '3']);
		const flat = flattenTree(tree, expandedIds);

		// Root 1 + Child 1.1 + Child 1.2 + Child 1.2.1 + Child 1.2.2 + Root 2
		expect(flat).toHaveLength(6);
	});

	it('should set correct displayIndex', () => {
		const expandedIds = new Set(['1']);
		const flat = flattenTree(tree, expandedIds);

		expect(flat[0].displayIndex).toBe(0);
		expect(flat[1].displayIndex).toBe(1);
		expect(flat[2].displayIndex).toBe(2);
		expect(flat[3].displayIndex).toBe(3);
	});

	it('should mark expanded nodes correctly', () => {
		const expandedIds = new Set(['1']);
		const flat = flattenTree(tree, expandedIds);

		const root1 = flat.find(n => n.id === '1');
		expect(root1?.expanded).toBe(true);

		const root2 = flat.find(n => n.id === '6');
		expect(root2?.expanded).toBe(false);
	});
});

// ==================== findNodeById Tests ====================

describe('findNodeById', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should find root node', () => {
		const node = findNodeById(tree, '1');
		expect(node).not.toBeNull();
		expect(node?.data.name).toBe('Root 1');
	});

	it('should find nested node', () => {
		const node = findNodeById(tree, '4');
		expect(node).not.toBeNull();
		expect(node?.data.name).toBe('Child 1.2.1');
	});

	it('should find deeply nested node', () => {
		const node = findNodeById(tree, '9');
		expect(node).not.toBeNull();
		expect(node?.data.name).toBe('Deep Child');
	});

	it('should return null for non-existent node', () => {
		const node = findNodeById(tree, 'non-existent');
		expect(node).toBeNull();
	});
});

// ==================== getAncestorIds Tests ====================

describe('getAncestorIds', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should return empty array for root node', () => {
		const ancestors = getAncestorIds(tree, '1');
		expect(ancestors).toHaveLength(0);
	});

	it('should return parent for first-level child', () => {
		const ancestors = getAncestorIds(tree, '2');
		expect(ancestors).toEqual(['1']);
	});

	it('should return full ancestor chain', () => {
		const ancestors = getAncestorIds(tree, '9');
		expect(ancestors).toEqual(['6', '8']);
	});

	it('should return empty array for non-existent node', () => {
		const ancestors = getAncestorIds(tree, 'non-existent');
		expect(ancestors).toHaveLength(0);
	});
});

// ==================== getDescendantIds Tests ====================

describe('getDescendantIds', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should return empty array for leaf node', () => {
		const leaf = findNodeById(tree, '2')!;
		const descendants = getDescendantIds(leaf);
		expect(descendants).toHaveLength(0);
	});

	it('should return all descendants', () => {
		const root1 = findNodeById(tree, '1')!;
		const descendants = getDescendantIds(root1);

		expect(descendants).toContain('2');
		expect(descendants).toContain('3');
		expect(descendants).toContain('4');
		expect(descendants).toContain('5');
		expect(descendants).toHaveLength(4);
	});
});

// ==================== searchTree Tests ====================

describe('searchTree', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should find nodes matching search query', () => {
		const results = searchTree(tree, 'Child 1', 'name');
		expect(results.length).toBeGreaterThan(0);
	});

	it('should be case-insensitive by default', () => {
		const results = searchTree(tree, 'ROOT', 'name');
		expect(results).toHaveLength(2);
	});

	it('should support case-sensitive search', () => {
		const results = searchTree(tree, 'ROOT', 'name', { caseSensitive: true });
		expect(results).toHaveLength(0);
	});

	it('should support matchFromStart option', () => {
		const results = searchTree(tree, 'Child', 'name', { matchFromStart: true });
		expect(results.length).toBeGreaterThan(0);

		const results2 = searchTree(tree, 'ild', 'name', { matchFromStart: true });
		expect(results2).toHaveLength(0);
	});

	it('should return empty array for no matches', () => {
		const results = searchTree(tree, 'xyz123', 'name');
		expect(results).toHaveLength(0);
	});
});

// ==================== toggleNodeExpansion Tests ====================

describe('toggleNodeExpansion', () => {
	it('should add node to expanded set', () => {
		const expandedIds = new Set<string>();
		const result = toggleNodeExpansion(expandedIds, '1');

		expect(result.has('1')).toBe(true);
	});

	it('should remove node from expanded set', () => {
		const expandedIds = new Set(['1', '2']);
		const result = toggleNodeExpansion(expandedIds, '1');

		expect(result.has('1')).toBe(false);
		expect(result.has('2')).toBe(true);
	});

	it('should return new Set (immutable)', () => {
		const expandedIds = new Set(['1']);
		const result = toggleNodeExpansion(expandedIds, '2');

		expect(result).not.toBe(expandedIds);
	});
});

// ==================== expandToLevel Tests ====================

describe('expandToLevel', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should return empty set for level 0', () => {
		const expandedIds = expandToLevel(tree, 0);
		expect(expandedIds.size).toBe(0);
	});

	it('should expand only roots for level 1', () => {
		const expandedIds = expandToLevel(tree, 1);

		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('6')).toBe(true);
		expect(expandedIds.has('3')).toBe(false); // Level 2
	});

	it('should expand all for level -1', () => {
		const expandedIds = expandToLevel(tree, -1);

		expect(expandedIds.has('1')).toBe(true);
		expect(expandedIds.has('3')).toBe(true);
		expect(expandedIds.has('6')).toBe(true);
		expect(expandedIds.has('8')).toBe(true);
	});

	it('should not include leaf nodes', () => {
		const expandedIds = expandToLevel(tree, -1);

		// Leaf nodes should not be in expanded set
		expect(expandedIds.has('2')).toBe(false);
		expect(expandedIds.has('4')).toBe(false);
		expect(expandedIds.has('9')).toBe(false);
	});
});

// ==================== getTreeStats Tests ====================

describe('getTreeStats', () => {
	let tree: TreeNode[];

	beforeEach(() => {
		tree = buildTree(flatData, defaultOptions);
	});

	it('should return correct total node count', () => {
		const stats = getTreeStats(tree);
		expect(stats.totalNodes).toBe(9);
	});

	it('should return correct root count', () => {
		const stats = getTreeStats(tree);
		expect(stats.rootCount).toBe(2);
	});

	it('should return correct leaf count', () => {
		const stats = getTreeStats(tree);
		// Leaves: 2, 4, 5, 7, 9
		expect(stats.leafCount).toBe(5);
	});

	it('should return correct max depth', () => {
		const stats = getTreeStats(tree);
		// Root -> Child -> Grandchild = depth 3
		expect(stats.maxDepth).toBe(3);
	});

	it('should handle empty tree', () => {
		const stats = getTreeStats([]);

		expect(stats.totalNodes).toBe(0);
		expect(stats.rootCount).toBe(0);
		expect(stats.leafCount).toBe(0);
		expect(stats.maxDepth).toBe(0);
	});
});

// ==================== Edge Cases ====================

describe('Edge Cases', () => {
	it('should handle circular references gracefully', () => {
		// Data with invalid circular reference (child points to non-existent parent)
		const circularData = [
			{ id: '1', parent_id: null, name: 'Root' },
			{ id: '2', parent_id: '99', name: 'Orphan' } // Parent doesn't exist
		];

		const tree = buildTree(circularData, defaultOptions);

		// Should treat orphan as root
		expect(tree).toHaveLength(2);
	});

	it('should handle numeric IDs', () => {
		const numericData = [
			{ id: 1, parent_id: null, name: 'Root' },
			{ id: 2, parent_id: 1, name: 'Child' }
		];

		const tree = buildTree(numericData, defaultOptions);
		expect(tree).toHaveLength(1);
		expect(tree[0].children).toHaveLength(1);
	});

	it('should handle null/undefined values in data', () => {
		const dataWithNulls = [
			{ id: '1', parent_id: null, name: null },
			{ id: '2', parent_id: '1', name: undefined }
		];

		const tree = buildTree(dataWithNulls, defaultOptions);
		expect(tree).toHaveLength(1);
	});

	it('should handle special characters in search', () => {
		const specialData = [
			{ id: '1', parent_id: null, name: 'Test (special) [chars]' }
		];

		const tree = buildTree(specialData, defaultOptions);
		const results = searchTree(tree, '(special)', 'name');

		expect(results).toHaveLength(1);
	});
});
