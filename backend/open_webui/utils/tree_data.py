"""
Tree Data Utilities for Open WebUI

This module provides utilities for processing hierarchical/tree data structures,
optimized for use with AG Grid tree views (WebUITreeGrid) on the frontend.

Supports multiple tree representations:
- Adjacency List (parent_id reference) - Default, simple, good for most cases
- Materialized Path (path column like "1.3.5") - Fast queries, O(n) moves
- Nested Set (left/right values) - Fast reads, slow writes

Research Sources:
- PostgreSQL Recursive CTEs: https://neon.com/postgresql/postgresql-tutorial/postgresql-recursive-query
- SQLAlchemy Materialized Paths: https://docs.sqlalchemy.org/en/20/_modules/examples/materialized_paths/materialized_paths.html
- Hierarchical Models in PostgreSQL: https://www.ackee.agency/blog/hierarchical-models-in-postgresql
- Pydantic Recursive Models: https://www.getorchestra.io/guides/pydantic-recursive-models-in-fastapi-a-detailed-tutorial

@author HBC AI Team
@version 1.0.0
"""

from typing import Any, Dict, List, Optional, Callable, TypeVar, Generic, Set
from pydantic import BaseModel, Field
from functools import lru_cache
import hashlib
import json
import logging

log = logging.getLogger(__name__)

T = TypeVar('T')


# ==================== Pydantic Models ====================

class TreeNodeBase(BaseModel):
    """Base model for tree node data"""
    id: str
    name: str
    parent_id: Optional[str] = None

    class Config:
        extra = "allow"  # Allow additional fields


class TreeNodeWithChildren(TreeNodeBase):
    """Tree node with nested children (for recursive responses)"""
    children: List['TreeNodeWithChildren'] = Field(default_factory=list)
    depth: int = 0
    path: str = ""
    has_children: bool = False
    is_expanded: bool = False


# Required for Pydantic v2 recursive models
TreeNodeWithChildren.model_rebuild()


class FlatTreeNode(TreeNodeBase):
    """Flat tree node with computed tree metadata (for AG Grid)"""
    tree_depth: int = Field(default=0, alias="depth")
    tree_path: str = Field(default="", alias="path")
    tree_path_ids: List[str] = Field(default_factory=list, alias="pathIds")
    tree_has_children: bool = Field(default=False, alias="hasChildren")
    tree_is_expanded: bool = Field(default=False, alias="isExpanded")
    tree_node_id: str = Field(default="", alias="nodeId")
    tree_set_size: int = Field(default=0, alias="setSize")
    tree_pos_in_set: int = Field(default=0, alias="posInSet")
    tree_level: int = Field(default=1, alias="level")


class TreeStats(BaseModel):
    """Statistics about a tree structure"""
    total_nodes: int = 0
    root_nodes: int = 0
    leaf_nodes: int = 0
    max_depth: int = 0
    avg_children: float = 0.0


class TreeResponse(BaseModel):
    """Standard tree API response"""
    tree: List[TreeNodeWithChildren]
    flat: List[Dict[str, Any]]  # Flattened for AG Grid
    stats: TreeStats
    cache_key: Optional[str] = None


# ==================== Core Tree Processing ====================

class TreeProcessor(Generic[T]):
    """
    Generic tree data processor supporting multiple representations.

    Example usage:
    ```python
    processor = TreeProcessor(
        id_field="id",
        parent_field="parent_id",
        label_field="name"
    )

    # Convert flat data to nested tree
    tree = processor.build_tree(flat_data)

    # Flatten for AG Grid
    flat = processor.flatten_tree(tree, expanded_ids={"1", "2", "3"})

    # Get statistics
    stats = processor.get_stats(tree)
    ```
    """

    def __init__(
        self,
        id_field: str = "id",
        parent_field: str = "parent_id",
        label_field: str = "name",
        sort_field: Optional[str] = None,
        sort_reverse: bool = False,
    ):
        self.id_field = id_field
        self.parent_field = parent_field
        self.label_field = label_field
        self.sort_field = sort_field or label_field
        self.sort_reverse = sort_reverse

    def build_tree(
        self,
        flat_data: List[Dict[str, Any]],
        expanded_ids: Optional[Set[str]] = None,
        default_expand_level: int = 2,
    ) -> List[TreeNodeWithChildren]:
        """
        Build nested tree structure from flat adjacency list data.

        Args:
            flat_data: List of dicts with id, parent_id fields
            expanded_ids: Set of node IDs that should be expanded
            default_expand_level: Auto-expand nodes up to this depth (-1 = all)

        Returns:
            List of root TreeNodeWithChildren with nested children
        """
        if not flat_data:
            return []

        expanded_ids = expanded_ids or set()

        # Create node map
        node_map: Dict[str, TreeNodeWithChildren] = {}
        for item in flat_data:
            node_id = str(item.get(self.id_field, ""))
            node_map[node_id] = TreeNodeWithChildren(
                id=node_id,
                name=str(item.get(self.label_field, "")),
                parent_id=str(item.get(self.parent_field, "")) if item.get(self.parent_field) else None,
                **{k: v for k, v in item.items() if k not in [self.id_field, self.parent_field, self.label_field]}
            )

        # Build parent-child relationships
        roots: List[TreeNodeWithChildren] = []
        for node in node_map.values():
            if node.parent_id and node.parent_id in node_map:
                parent = node_map[node.parent_id]
                parent.children.append(node)
                parent.has_children = True
            else:
                roots.append(node)

        # Process tree: set depth, path, sort, expansion state
        def process_node(node: TreeNodeWithChildren, depth: int, parent_path: str, parent_path_ids: List[str]):
            node.depth = depth
            node.path = f"{parent_path} / {node.name}" if parent_path else node.name
            node_path_ids = parent_path_ids + [node.id]

            # Determine expansion state
            if node.id in expanded_ids:
                node.is_expanded = True
            elif default_expand_level == -1 or depth < default_expand_level:
                node.is_expanded = True

            # Sort children
            node.children.sort(key=lambda n: getattr(n, self.sort_field, n.name), reverse=self.sort_reverse)

            # Process children recursively
            for child in node.children:
                process_node(child, depth + 1, node.path, node_path_ids)

        # Sort roots and process
        roots.sort(key=lambda n: getattr(n, self.sort_field, n.name), reverse=self.sort_reverse)
        for root in roots:
            process_node(root, 0, "", [])

        return roots

    def flatten_tree(
        self,
        tree: List[TreeNodeWithChildren],
        expanded_ids: Optional[Set[str]] = None,
        include_collapsed: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Flatten nested tree to list suitable for AG Grid.

        Args:
            tree: Nested tree structure
            expanded_ids: Set of expanded node IDs (overrides node.is_expanded)
            include_collapsed: If True, include collapsed children (hidden by default)

        Returns:
            List of flat dicts with _tree_* metadata fields
        """
        result: List[Dict[str, Any]] = []

        def traverse(
            node: TreeNodeWithChildren,
            sibling_count: int,
            sibling_index: int,
            parent_path_ids: List[str],
        ):
            node_id = node.id
            path_ids = parent_path_ids + [node_id]

            # Check expansion state
            is_expanded = node.is_expanded
            if expanded_ids is not None:
                is_expanded = node_id in expanded_ids

            # Build flat node dict
            flat_node = node.model_dump(exclude={"children", "depth", "path", "has_children", "is_expanded"})
            flat_node.update({
                "_treeDepth": node.depth,
                "_treePath": node.path,
                "_treePathIds": path_ids,
                "_treeHasChildren": node.has_children,
                "_treeIsExpanded": is_expanded,
                "_treeNodeId": node_id,
                "_treeSetSize": sibling_count,
                "_treePosInSet": sibling_index + 1,
                "_treeLevel": node.depth + 1,  # ARIA level is 1-based
            })
            result.append(flat_node)

            # Traverse children if expanded or include_collapsed
            if (is_expanded or include_collapsed) and node.children:
                child_count = len(node.children)
                for idx, child in enumerate(node.children):
                    traverse(child, child_count, idx, path_ids)

        root_count = len(tree)
        for idx, root in enumerate(tree):
            traverse(root, root_count, idx, [])

        return result

    def get_stats(self, tree: List[TreeNodeWithChildren]) -> TreeStats:
        """Calculate statistics about the tree structure."""
        stats = TreeStats()
        total_children = 0
        parent_count = 0

        def traverse(node: TreeNodeWithChildren, depth: int):
            nonlocal total_children, parent_count

            stats.total_nodes += 1
            stats.max_depth = max(stats.max_depth, depth)

            if node.children:
                parent_count += 1
                total_children += len(node.children)
                for child in node.children:
                    traverse(child, depth + 1)
            else:
                stats.leaf_nodes += 1

        stats.root_nodes = len(tree)
        for root in tree:
            traverse(root, 0)

        if parent_count > 0:
            stats.avg_children = total_children / parent_count

        return stats

    def find_node(self, tree: List[TreeNodeWithChildren], node_id: str) -> Optional[TreeNodeWithChildren]:
        """Find a node by ID in the tree."""
        for root in tree:
            result = self._find_in_subtree(root, node_id)
            if result:
                return result
        return None

    def _find_in_subtree(self, node: TreeNodeWithChildren, node_id: str) -> Optional[TreeNodeWithChildren]:
        if node.id == node_id:
            return node
        for child in node.children:
            result = self._find_in_subtree(child, node_id)
            if result:
                return result
        return None

    def get_ancestors(self, flat_data: List[Dict[str, Any]], node_id: str) -> List[str]:
        """Get list of ancestor IDs from root to parent (not including node itself)."""
        node_map = {str(item.get(self.id_field, "")): item for item in flat_data}
        ancestors = []

        current = node_map.get(node_id)
        while current:
            parent_id = current.get(self.parent_field)
            if parent_id and str(parent_id) in node_map:
                ancestors.insert(0, str(parent_id))
                current = node_map.get(str(parent_id))
            else:
                break

        return ancestors

    def get_descendants(self, tree: List[TreeNodeWithChildren], node_id: str) -> List[str]:
        """Get list of all descendant IDs."""
        node = self.find_node(tree, node_id)
        if not node:
            return []

        descendants = []

        def collect(n: TreeNodeWithChildren):
            for child in n.children:
                descendants.append(child.id)
                collect(child)

        collect(node)
        return descendants

    def filter_tree(
        self,
        tree: List[TreeNodeWithChildren],
        predicate: Callable[[TreeNodeWithChildren], bool],
        include_ancestors: bool = True,
    ) -> List[TreeNodeWithChildren]:
        """
        Filter tree nodes while preserving hierarchy.

        Args:
            tree: Tree to filter
            predicate: Function returning True for nodes to keep
            include_ancestors: If True, keep ancestors of matching nodes
        """
        matching_ids: Set[str] = set()
        ancestor_ids: Set[str] = set()

        def find_matches(node: TreeNodeWithChildren, ancestors: List[str]):
            if predicate(node):
                matching_ids.add(node.id)
                if include_ancestors:
                    ancestor_ids.update(ancestors)

            for child in node.children:
                find_matches(child, ancestors + [node.id])

        for root in tree:
            find_matches(root, [])

        keep_ids = matching_ids | ancestor_ids

        def filter_node(node: TreeNodeWithChildren) -> Optional[TreeNodeWithChildren]:
            if node.id not in keep_ids:
                return None

            filtered_children = []
            for child in node.children:
                filtered_child = filter_node(child)
                if filtered_child:
                    filtered_children.append(filtered_child)

            return TreeNodeWithChildren(
                id=node.id,
                name=node.name,
                parent_id=node.parent_id,
                children=filtered_children,
                depth=node.depth,
                path=node.path,
                has_children=len(filtered_children) > 0,
                is_expanded=node.is_expanded,
            )

        result = []
        for root in tree:
            filtered_root = filter_node(root)
            if filtered_root:
                result.append(filtered_root)

        return result


# ==================== Database Query Helpers ====================

def get_recursive_cte_query(
    table_name: str,
    id_column: str = "id",
    parent_column: str = "parent_id",
    select_columns: List[str] = None,
    where_clause: str = "",
    order_by: str = "name",
) -> str:
    """
    Generate PostgreSQL recursive CTE query for tree traversal.

    Args:
        table_name: Name of the table with hierarchical data
        id_column: Column name for node ID
        parent_column: Column name for parent reference
        select_columns: Columns to select (default: all)
        where_clause: Optional WHERE condition for root selection
        order_by: Column to sort by

    Returns:
        SQL query string using WITH RECURSIVE

    Example:
        >>> query = get_recursive_cte_query("ldap_organizational_units", "dn", "parent_dn")
        >>> rows = db.execute(text(query)).fetchall()
    """
    columns = ", ".join(select_columns) if select_columns else "*"
    root_filter = f"WHERE {where_clause}" if where_clause else f"WHERE {parent_column} IS NULL"

    return f"""
    WITH RECURSIVE tree AS (
        -- Anchor: root nodes
        SELECT {columns}, 0 AS depth, ARRAY[{id_column}::text] AS path_ids
        FROM {table_name}
        {root_filter}

        UNION ALL

        -- Recursive: children
        SELECT t2.{columns if columns == '*' else ', '.join([f't2.{c}' for c in select_columns or []])},
               t1.depth + 1,
               t1.path_ids || t2.{id_column}::text
        FROM tree t1
        INNER JOIN {table_name} t2 ON t2.{parent_column} = t1.{id_column}
    )
    SELECT * FROM tree
    ORDER BY depth, {order_by}
    """


def get_descendants_query(
    table_name: str,
    root_id: str,
    id_column: str = "id",
    parent_column: str = "parent_id",
) -> str:
    """
    Generate query to get all descendants of a node.

    Args:
        table_name: Table name
        root_id: ID of the root node
        id_column: Column name for node ID
        parent_column: Column name for parent reference

    Returns:
        SQL query string
    """
    return f"""
    WITH RECURSIVE descendants AS (
        SELECT {id_column}, {parent_column}, 1 AS depth
        FROM {table_name}
        WHERE {parent_column} = :root_id

        UNION ALL

        SELECT t.{id_column}, t.{parent_column}, d.depth + 1
        FROM {table_name} t
        INNER JOIN descendants d ON t.{parent_column} = d.{id_column}
    )
    SELECT * FROM descendants
    """


def get_ancestors_query(
    table_name: str,
    node_id: str,
    id_column: str = "id",
    parent_column: str = "parent_id",
) -> str:
    """
    Generate query to get all ancestors of a node.

    Args:
        table_name: Table name
        node_id: ID of the node
        id_column: Column name for node ID
        parent_column: Column name for parent reference

    Returns:
        SQL query string
    """
    return f"""
    WITH RECURSIVE ancestors AS (
        SELECT {id_column}, {parent_column}, 0 AS depth
        FROM {table_name}
        WHERE {id_column} = :node_id

        UNION ALL

        SELECT t.{id_column}, t.{parent_column}, a.depth + 1
        FROM {table_name} t
        INNER JOIN ancestors a ON t.{id_column} = a.{parent_column}
    )
    SELECT * FROM ancestors
    WHERE depth > 0  -- Exclude the node itself
    ORDER BY depth DESC  -- Root first
    """


# ==================== Caching ====================

def get_tree_cache_key(
    data_hash: str,
    expanded_ids: Optional[Set[str]] = None,
    default_expand_level: int = 2,
) -> str:
    """Generate cache key for tree data."""
    expanded_str = ",".join(sorted(expanded_ids)) if expanded_ids else ""
    key_data = f"{data_hash}:{expanded_str}:{default_expand_level}"
    return hashlib.md5(key_data.encode()).hexdigest()[:16]


def hash_flat_data(flat_data: List[Dict[str, Any]]) -> str:
    """Generate hash of flat data for cache invalidation."""
    # Sort to ensure consistent hashing
    sorted_data = sorted(flat_data, key=lambda x: str(x.get("id", "")))
    data_str = json.dumps(sorted_data, sort_keys=True, default=str)
    return hashlib.md5(data_str.encode()).hexdigest()[:16]


# ==================== Convenience Functions ====================

def process_tree_response(
    flat_data: List[Dict[str, Any]],
    id_field: str = "id",
    parent_field: str = "parent_id",
    label_field: str = "name",
    expanded_ids: Optional[Set[str]] = None,
    default_expand_level: int = 2,
) -> TreeResponse:
    """
    Process flat data into complete tree response for frontend.

    Args:
        flat_data: List of dicts with hierarchical data
        id_field: Field name for node ID
        parent_field: Field name for parent reference
        label_field: Field name for display label
        expanded_ids: Set of expanded node IDs
        default_expand_level: Auto-expand level

    Returns:
        TreeResponse with nested tree, flat data, and stats
    """
    processor = TreeProcessor(
        id_field=id_field,
        parent_field=parent_field,
        label_field=label_field,
    )

    tree = processor.build_tree(flat_data, expanded_ids, default_expand_level)
    flat = processor.flatten_tree(tree)
    stats = processor.get_stats(tree)

    # Generate cache key
    data_hash = hash_flat_data(flat_data)
    cache_key = get_tree_cache_key(data_hash, expanded_ids, default_expand_level)

    return TreeResponse(
        tree=tree,
        flat=flat,
        stats=stats,
        cache_key=cache_key,
    )


def adjacency_to_nested(
    flat_data: List[Dict[str, Any]],
    id_field: str = "id",
    parent_field: str = "parent_id",
) -> List[Dict[str, Any]]:
    """
    Simple conversion from adjacency list to nested structure.
    Returns raw dicts (not Pydantic models) for flexibility.
    """
    node_map = {str(item.get(id_field, "")): {**item, "children": []} for item in flat_data}
    roots = []

    for node in node_map.values():
        parent_id = node.get(parent_field)
        if parent_id and str(parent_id) in node_map:
            node_map[str(parent_id)]["children"].append(node)
        else:
            roots.append(node)

    return roots


def nested_to_adjacency(
    nested_data: List[Dict[str, Any]],
    id_field: str = "id",
    parent_field: str = "parent_id",
    children_field: str = "children",
) -> List[Dict[str, Any]]:
    """
    Convert nested structure back to flat adjacency list.
    """
    result = []

    def flatten(node: Dict[str, Any], parent_id: Optional[str] = None):
        flat_node = {k: v for k, v in node.items() if k != children_field}
        flat_node[parent_field] = parent_id
        result.append(flat_node)

        for child in node.get(children_field, []):
            flatten(child, str(node.get(id_field, "")))

    for root in nested_data:
        flatten(root, None)

    return result
