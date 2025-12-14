/**
 * WebUI Shared Library - Tree Data Processor
 *
 * Utility functions for building, flattening, and manipulating tree structures.
 * Used by WebUITreeGrid and other tree-based components.
 *
 * @version 1.0.0
 */

import type {
	TreeNode,
	FlattenedTreeNode,
	TreeBuildOptions
} from '../core/types';

// ==================== Tree Building ====================

/**
 * Build a tree structure from flat array data
 *
 * @param data - Flat array of items with parent references
 * @param options - Tree building options
 * @returns Array of root TreeNode objects
 *
 * @example
 * ```ts
 * const data = [
 *   { id: '1', parent_id: null, name: 'Root' },
 *   { id: '2', parent_id: '1', name: 'Child 1' },
 *   { id: '3', parent_id: '1', name: 'Child 2' },
 * ];
 *
 * const tree = buildTree(data, {
 *   nodeIdField: 'id',
 *   parentIdField: 'parent_id',
 *   labelField: 'name'
 * });
 * ```
 */
export function buildTree<T = any>(
	data: T[],
	options: TreeBuildOptions
): TreeNode<T>[] {
	const {
		nodeIdField,
		parentIdField,
		labelField,
		sortField,
		sortDirection = 'asc',
		defaultExpanded = false,
		maxDepth = Infinity
	} = options;

	// Create lookup map for efficient parent finding
	const nodeMap = new Map<string, TreeNode<T>>();
	const roots: TreeNode<T>[] = [];

	// First pass: create all nodes
	for (const item of data) {
		const id = String((item as any)[nodeIdField]);
		const parentId = (item as any)[parentIdField];

		const node: TreeNode<T> = {
			id,
			parentId: parentId ? String(parentId) : null,
			data: item,
			children: [],
			level: 0,
			expanded: defaultExpanded,
			visible: true,
			hasChildren: false,
			isLeaf: true,
			path: [id]
		};

		nodeMap.set(id, node);
	}

	// Second pass: build parent-child relationships
	for (const node of Array.from(nodeMap.values())) {
		if (node.parentId && nodeMap.has(node.parentId)) {
			const parent = nodeMap.get(node.parentId)!;
			parent.children.push(node);
			parent.hasChildren = true;
			parent.isLeaf = false;
			node.level = parent.level + 1;
			node.path = [...parent.path, node.id];
		} else {
			// Root node
			roots.push(node);
		}
	}

	// Third pass: sort children and apply depth limit
	function processNode(node: TreeNode<T>, currentDepth: number): void {
		// Sort children if sortField is specified
		if (sortField && node.children.length > 0) {
			node.children.sort((a, b) => {
				const aVal = (a.data as any)[sortField];
				const bVal = (b.data as any)[sortField];

				if (typeof aVal === 'string' && typeof bVal === 'string') {
					return sortDirection === 'asc'
						? aVal.localeCompare(bVal)
						: bVal.localeCompare(aVal);
				}

				if (typeof aVal === 'number' && typeof bVal === 'number') {
					return sortDirection === 'asc' ? aVal - bVal : bVal - aVal;
				}

				return 0;
			});
		}

		// Apply depth limit
		if (currentDepth >= maxDepth) {
			node.children = [];
			node.hasChildren = false;
			node.isLeaf = true;
		}

		// Recurse to children
		for (const child of node.children) {
			processNode(child, currentDepth + 1);
		}
	}

	// Sort roots
	if (sortField) {
		roots.sort((a, b) => {
			const aVal = (a.data as any)[sortField];
			const bVal = (b.data as any)[sortField];

			if (typeof aVal === 'string' && typeof bVal === 'string') {
				return sortDirection === 'asc'
					? aVal.localeCompare(bVal)
					: bVal.localeCompare(aVal);
			}

			return 0;
		});
	}

	// Process all roots
	for (const root of roots) {
		processNode(root, 0);
	}

	return roots;
}

// ==================== Tree Flattening ====================

/**
 * Flatten tree structure into array for display
 *
 * @param nodes - Array of root TreeNode objects
 * @param expandedIds - Set of expanded node IDs
 * @returns Flattened array of nodes
 */
export function flattenTree<T = any>(
	nodes: TreeNode<T>[],
	expandedIds: Set<string> = new Set()
): FlattenedTreeNode<T>[] {
	const result: FlattenedTreeNode<T>[] = [];
	let flatIndex = 0;
	let displayIndex = 0;

	function processNode(node: TreeNode<T>, visible: boolean): void {
		const nodeVisible = visible;
		const isExpanded = expandedIds.has(node.id);

		const flatNode: FlattenedTreeNode<T> = {
			...node,
			expanded: isExpanded,
			visible: nodeVisible,
			flatIndex: flatIndex++,
			displayIndex: nodeVisible ? displayIndex++ : -1
		};

		if (nodeVisible) {
			result.push(flatNode);
		}

		// Process children if expanded
		if (node.hasChildren && isExpanded) {
			for (const child of node.children) {
				processNode(child, nodeVisible);
			}
		}
	}

	for (const root of nodes) {
		processNode(root, true);
	}

	return result;
}

/**
 * Rebuild flattened data when expansion state changes
 *
 * @param tree - Root tree nodes
 * @param expandedIds - Set of expanded node IDs
 * @returns Updated flattened array
 */
export function rebuildFlattenedData<T = any>(
	tree: TreeNode<T>[],
	expandedIds: Set<string>
): FlattenedTreeNode<T>[] {
	return flattenTree(tree, expandedIds);
}

// ==================== Tree Navigation ====================

/**
 * Find a node by ID in the tree
 *
 * @param nodes - Root nodes to search
 * @param nodeId - ID of node to find
 * @returns Found node or null
 */
export function findNodeById<T = any>(
	nodes: TreeNode<T>[],
	nodeId: string
): TreeNode<T> | null {
	for (const node of nodes) {
		if (node.id === nodeId) {
			return node;
		}

		if (node.children.length > 0) {
			const found = findNodeById(node.children, nodeId);
			if (found) {
				return found;
			}
		}
	}

	return null;
}

/**
 * Get all ancestor node IDs for a given node
 *
 * @param nodes - Root nodes
 * @param nodeId - ID of node to find ancestors for
 * @returns Array of ancestor IDs (from root to parent)
 */
export function getAncestorIds<T = any>(
	nodes: TreeNode<T>[],
	nodeId: string
): string[] {
	const node = findNodeById(nodes, nodeId);
	if (!node) return [];

	return node.path.slice(0, -1); // All except the node itself
}

/**
 * Get all descendant node IDs for a given node
 *
 * @param node - Node to get descendants for
 * @returns Array of all descendant IDs
 */
export function getDescendantIds<T = any>(node: TreeNode<T>): string[] {
	const result: string[] = [];

	function collect(n: TreeNode<T>): void {
		for (const child of n.children) {
			result.push(child.id);
			collect(child);
		}
	}

	collect(node);
	return result;
}

/**
 * Get IDs needed to expand to show a specific node
 *
 * @param nodes - Root nodes
 * @param nodeId - Target node ID
 * @returns Set of IDs that need to be expanded
 */
export function getExpandPathIds<T = any>(
	nodes: TreeNode<T>[],
	nodeId: string
): Set<string> {
	const ancestorIds = getAncestorIds(nodes, nodeId);
	return new Set(ancestorIds);
}

// ==================== Tree Search ====================

/**
 * Search tree nodes by label
 *
 * @param nodes - Root nodes to search
 * @param query - Search query
 * @param labelField - Field to search in node data
 * @param options - Search options
 * @returns Array of matching nodes
 */
export function searchTree<T = any>(
	nodes: TreeNode<T>[],
	query: string,
	labelField: string,
	options: {
		caseSensitive?: boolean;
		matchFromStart?: boolean;
	} = {}
): TreeNode<T>[] {
	const { caseSensitive = false, matchFromStart = false } = options;

	const results: TreeNode<T>[] = [];
	const searchQuery = caseSensitive ? query : query.toLowerCase();

	function searchNode(node: TreeNode<T>): void {
		const label = String((node.data as any)[labelField] || '');
		const searchLabel = caseSensitive ? label : label.toLowerCase();

		const matches = matchFromStart
			? searchLabel.startsWith(searchQuery)
			: searchLabel.includes(searchQuery);

		if (matches) {
			results.push(node);
		}

		for (const child of node.children) {
			searchNode(child);
		}
	}

	for (const root of nodes) {
		searchNode(root);
	}

	return results;
}

/**
 * Find next matching node for type-ahead search
 *
 * @param flatNodes - Flattened visible nodes
 * @param startIndex - Index to start searching from
 * @param query - Search query (single character for type-ahead)
 * @param labelField - Field containing display label
 * @returns Index of matching node or -1
 */
export function findTypeAheadMatch<T = any>(
	flatNodes: FlattenedTreeNode<T>[],
	startIndex: number,
	query: string,
	labelField: string
): number {
	const searchChar = query.toLowerCase();
	const totalNodes = flatNodes.length;

	// Search from current position to end
	for (let i = startIndex + 1; i < totalNodes; i++) {
		const label = String((flatNodes[i].data as any)[labelField] || '');
		if (label.toLowerCase().startsWith(searchChar)) {
			return i;
		}
	}

	// Wrap around to beginning
	for (let i = 0; i <= startIndex; i++) {
		const label = String((flatNodes[i].data as any)[labelField] || '');
		if (label.toLowerCase().startsWith(searchChar)) {
			return i;
		}
	}

	return -1;
}

// ==================== Tree Manipulation ====================

/**
 * Toggle expansion state of a node
 *
 * @param expandedIds - Current expanded IDs set
 * @param nodeId - ID of node to toggle
 * @returns New expanded IDs set
 */
export function toggleNodeExpansion(
	expandedIds: Set<string>,
	nodeId: string
): Set<string> {
	const newSet = new Set(expandedIds);

	if (newSet.has(nodeId)) {
		newSet.delete(nodeId);
	} else {
		newSet.add(nodeId);
	}

	return newSet;
}

/**
 * Expand all nodes to a specific level
 *
 * @param nodes - Root nodes
 * @param level - Level to expand to (0 = collapse all, -1 = expand all)
 * @returns Set of expanded node IDs
 */
export function expandToLevel<T = any>(
	nodes: TreeNode<T>[],
	level: number
): Set<string> {
	const expandedIds = new Set<string>();

	if (level === 0) {
		return expandedIds;
	}

	function processNode(node: TreeNode<T>, currentLevel: number): void {
		if (level === -1 || currentLevel < level) {
			if (node.hasChildren) {
				expandedIds.add(node.id);
			}

			for (const child of node.children) {
				processNode(child, currentLevel + 1);
			}
		}
	}

	for (const root of nodes) {
		processNode(root, 0);
	}

	return expandedIds;
}

/**
 * Get all node IDs for expand all operation
 *
 * @param nodes - Root nodes
 * @returns Set of all node IDs that have children
 */
export function getAllExpandableIds<T = any>(
	nodes: TreeNode<T>[]
): Set<string> {
	return expandToLevel(nodes, -1);
}

// ==================== Tree Statistics ====================

/**
 * Count total nodes in tree
 *
 * @param nodes - Root nodes
 * @returns Total node count
 */
export function countNodes<T = any>(nodes: TreeNode<T>[]): number {
	let count = 0;

	function countRecursive(node: TreeNode<T>): void {
		count++;
		for (const child of node.children) {
			countRecursive(child);
		}
	}

	for (const root of nodes) {
		countRecursive(root);
	}

	return count;
}

/**
 * Get maximum depth of tree
 *
 * @param nodes - Root nodes
 * @returns Maximum depth (0 for empty, 1 for flat list)
 */
export function getTreeDepth<T = any>(nodes: TreeNode<T>[]): number {
	let maxDepth = 0;

	function findDepth(node: TreeNode<T>, depth: number): void {
		maxDepth = Math.max(maxDepth, depth);

		for (const child of node.children) {
			findDepth(child, depth + 1);
		}
	}

	for (const root of nodes) {
		findDepth(root, 1);
	}

	return maxDepth;
}

/**
 * Get tree statistics
 *
 * @param nodes - Root nodes
 * @returns Statistics object
 */
export function getTreeStats<T = any>(nodes: TreeNode<T>[]): {
	totalNodes: number;
	rootCount: number;
	leafCount: number;
	maxDepth: number;
	avgChildrenPerNode: number;
} {
	let totalNodes = 0;
	let leafCount = 0;
	let totalChildren = 0;
	let nodesWithChildren = 0;
	let maxDepth = 0;

	function processNode(node: TreeNode<T>, depth: number): void {
		totalNodes++;
		maxDepth = Math.max(maxDepth, depth);

		if (node.isLeaf) {
			leafCount++;
		} else {
			nodesWithChildren++;
			totalChildren += node.children.length;
		}

		for (const child of node.children) {
			processNode(child, depth + 1);
		}
	}

	for (const root of nodes) {
		processNode(root, 1);
	}

	return {
		totalNodes,
		rootCount: nodes.length,
		leafCount,
		maxDepth,
		avgChildrenPerNode: nodesWithChildren > 0
			? Math.round((totalChildren / nodesWithChildren) * 10) / 10
			: 0
	};
}
