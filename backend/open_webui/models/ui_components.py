"""
UI Components Model - Database schema for managing WebUIGrid/WebUITreeGrid configurations

This allows admins to customize component props, themes, and behaviors from the Admin UI.
Changes are persisted to database and loaded by frontend components.
"""

import time
import uuid
from typing import Optional, List

from open_webui.internal.db import Base, JSONField, get_db

from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Boolean, Column, String, Text, Integer


####################
# UI Component DB Schema
####################


class UIComponent(Base):
    """
    Database model for UI Component configurations.

    Each row represents a configurable UI component (WebUIGrid, WebUITreeGrid, etc.)
    with its default props, theme settings, and feature flags.
    """
    __tablename__ = "ui_component_config"

    id = Column(String, primary_key=True)  # e.g., "webui-grid", "webui-tree-grid"
    name = Column(String(100), nullable=False)  # Display name
    component_type = Column(String(50), nullable=False)  # "grid" | "treegrid" | "master-detail"
    description = Column(Text, nullable=True)
    version = Column(String(20), default="1.0.0")

    # Component file location
    svelte_file = Column(String(255), nullable=True)  # e.g., "$lib/components/common/WebUIGrid.svelte"

    # Configuration as JSON
    default_props = Column(JSONField, default={})  # Default prop values
    theme_config = Column(JSONField, default={})   # Theme/styling overrides
    feature_flags = Column(JSONField, default={})  # Enable/disable features

    # Props schema (for UI generation)
    props_schema = Column(JSONField, default=[])   # Array of prop definitions
    events_schema = Column(JSONField, default=[])  # Array of event definitions

    # Status
    enabled = Column(Boolean, default=True)
    is_system = Column(Boolean, default=True)  # System components cannot be deleted

    # Ordering for display
    display_order = Column(Integer, default=0)

    # Metadata
    updated_at = Column(BigInteger)
    created_at = Column(BigInteger)


####################
# UI Component Instance DB Schema (for specific usages)
####################


class UIComponentInstance(Base):
    """
    Database model for specific UI Component instances.

    When a component is used in a specific context (e.g., "vanna-query-grid"),
    it can have customized settings that override the defaults.
    """
    __tablename__ = "ui_component_instance"

    id = Column(String, primary_key=True)  # UUID
    instance_id = Column(String(100), nullable=False, unique=True)  # e.g., "vanna-query-grid"
    component_id = Column(String, nullable=False)  # References ui_component.id

    name = Column(String(100), nullable=False)  # Display name
    description = Column(Text, nullable=True)

    # Instance-specific overrides
    props_override = Column(JSONField, default={})   # Override default props
    theme_override = Column(JSONField, default={})   # Override theme
    feature_override = Column(JSONField, default={}) # Override features

    # Context info
    page_path = Column(String(255), nullable=True)  # e.g., "/admin/vanna-training"

    # Status
    enabled = Column(Boolean, default=True)

    # Metadata
    updated_at = Column(BigInteger)
    created_at = Column(BigInteger)


####################
# Pydantic Models
####################


class PropDefinition(BaseModel):
    """Schema for a single prop definition"""
    name: str
    type: str  # "string" | "number" | "boolean" | "object" | "array"
    default: Optional[str] = None
    description: Optional[str] = None
    required: bool = False
    options: Optional[List[str]] = None  # For enum types


class EventDefinition(BaseModel):
    """Schema for a single event definition"""
    name: str
    payload: str
    description: Optional[str] = None


class UIComponentModel(BaseModel):
    """Pydantic model for UI Component"""
    id: str
    name: str
    component_type: str
    description: Optional[str] = None
    version: str = "1.0.0"
    svelte_file: Optional[str] = None
    default_props: dict = {}
    theme_config: dict = {}
    feature_flags: dict = {}
    props_schema: List[dict] = []
    events_schema: List[dict] = []
    enabled: bool = True
    is_system: bool = True
    display_order: int = 0
    updated_at: int
    created_at: int

    model_config = ConfigDict(from_attributes=True)


class UIComponentForm(BaseModel):
    """Form for creating/updating UI Component"""
    name: str
    component_type: str
    description: Optional[str] = None
    version: str = "1.0.0"
    svelte_file: Optional[str] = None
    default_props: dict = {}
    theme_config: dict = {}
    feature_flags: dict = {}
    props_schema: List[dict] = []
    events_schema: List[dict] = []
    enabled: bool = True
    display_order: int = 0


class UIComponentInstanceModel(BaseModel):
    """Pydantic model for UI Component Instance"""
    id: str
    instance_id: str
    component_id: str
    name: str
    description: Optional[str] = None
    props_override: dict = {}
    theme_override: dict = {}
    feature_override: dict = {}
    page_path: Optional[str] = None
    enabled: bool = True
    updated_at: int
    created_at: int

    model_config = ConfigDict(from_attributes=True)


####################
# UI Components Table
####################


class UIComponentsTable:
    """Database operations for UI Components"""

    def insert_new_component(self, form_data: UIComponentForm) -> Optional[UIComponentModel]:
        with get_db() as db:
            component_id = str(uuid.uuid4())
            timestamp = int(time.time())

            component = UIComponent(
                id=component_id,
                name=form_data.name,
                component_type=form_data.component_type,
                description=form_data.description,
                version=form_data.version,
                svelte_file=form_data.svelte_file,
                default_props=form_data.default_props,
                theme_config=form_data.theme_config,
                feature_flags=form_data.feature_flags,
                props_schema=form_data.props_schema,
                events_schema=form_data.events_schema,
                enabled=form_data.enabled,
                is_system=False,
                display_order=form_data.display_order,
                updated_at=timestamp,
                created_at=timestamp,
            )

            db.add(component)
            db.commit()
            db.refresh(component)
            return UIComponentModel.model_validate(component)

    def get_component_by_id(self, id: str) -> Optional[UIComponentModel]:
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            return UIComponentModel.model_validate(component) if component else None

    def get_component_by_type(self, component_type: str) -> Optional[UIComponentModel]:
        with get_db() as db:
            component = db.query(UIComponent).filter_by(component_type=component_type).first()
            return UIComponentModel.model_validate(component) if component else None

    def get_all_components(self) -> List[UIComponentModel]:
        with get_db() as db:
            components = db.query(UIComponent).order_by(UIComponent.display_order).all()
            return [UIComponentModel.model_validate(c) for c in components]

    def get_enabled_components(self) -> List[UIComponentModel]:
        with get_db() as db:
            components = db.query(UIComponent).filter_by(enabled=True).order_by(UIComponent.display_order).all()
            return [UIComponentModel.model_validate(c) for c in components]

    def update_component_by_id(self, id: str, form_data: UIComponentForm) -> Optional[UIComponentModel]:
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            if not component:
                return None

            component.name = form_data.name
            component.component_type = form_data.component_type
            component.description = form_data.description
            component.version = form_data.version
            component.svelte_file = form_data.svelte_file
            component.default_props = form_data.default_props
            component.theme_config = form_data.theme_config
            component.feature_flags = form_data.feature_flags
            component.props_schema = form_data.props_schema
            component.events_schema = form_data.events_schema
            component.enabled = form_data.enabled
            component.display_order = form_data.display_order
            component.updated_at = int(time.time())

            db.commit()
            db.refresh(component)
            return UIComponentModel.model_validate(component)

    def update_component_props(self, id: str, default_props: dict) -> Optional[UIComponentModel]:
        """Update only the default_props of a component"""
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            if not component:
                return None

            component.default_props = default_props
            component.updated_at = int(time.time())

            db.commit()
            db.refresh(component)
            return UIComponentModel.model_validate(component)

    def update_component_theme(self, id: str, theme_config: dict) -> Optional[UIComponentModel]:
        """Update only the theme_config of a component"""
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            if not component:
                return None

            component.theme_config = theme_config
            component.updated_at = int(time.time())

            db.commit()
            db.refresh(component)
            return UIComponentModel.model_validate(component)

    def toggle_component_enabled(self, id: str) -> Optional[UIComponentModel]:
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            if not component:
                return None

            component.enabled = not component.enabled
            component.updated_at = int(time.time())

            db.commit()
            db.refresh(component)
            return UIComponentModel.model_validate(component)

    def delete_component_by_id(self, id: str) -> bool:
        with get_db() as db:
            component = db.query(UIComponent).filter_by(id=id).first()
            if not component or component.is_system:
                return False

            db.delete(component)
            db.commit()
            return True

    def seed_default_components(self) -> int:
        """Seed default system components if they don't exist"""
        defaults = [
            # ========================================
            # Grid Components (AG Grid-based)
            # ========================================
            {
                "id": "webui-grid",
                "name": "WebUIGrid",
                "component_type": "grid",
                "description": "Enhanced AG Grid Community wrapper with state preservation",
                "version": "1.0.0",
                "svelte_file": "$lib/components/common/WebUIGrid.svelte",
                "default_props": {
                    "rowHeight": 36,
                    "headerHeight": 40,
                    "height": "400px",
                    "rowSelection": "single",
                    "preserveState": True,
                    "persistState": True,
                    "scrollDebounce": 100
                },
                "theme_config": {
                    "theme": "ag-theme-quartz",
                    "darkMode": "auto"
                },
                "feature_flags": {
                    "statePreservation": True,
                    "virtualScrolling": True,
                    "darkModeSupport": True
                },
                "props_schema": [
                    {"name": "gridId", "type": "string", "default": "webui-grid-default", "description": "Unique ID for state persistence"},
                    {"name": "rowHeight", "type": "number", "default": "36", "description": "Row height in pixels"},
                    {"name": "headerHeight", "type": "number", "default": "40", "description": "Header height in pixels"},
                    {"name": "height", "type": "string", "default": "400px", "description": "Grid container height"},
                    {"name": "rowSelection", "type": "string", "default": "single", "description": "Selection mode", "options": ["single", "multiple", "null"]},
                    {"name": "preserveState", "type": "boolean", "default": "true", "description": "Preserve state on data refresh"},
                    {"name": "persistState", "type": "boolean", "default": "true", "description": "Persist state to localStorage"}
                ],
                "events_schema": [
                    {"name": "gridReady", "payload": "{ api: GridApi }", "description": "Grid initialized"},
                    {"name": "rowClicked", "payload": "RowClickedEvent", "description": "Row clicked"},
                    {"name": "selectionChanged", "payload": "SelectionChangedEvent", "description": "Selection changed"}
                ],
                "is_system": True,
                "display_order": 1
            },
            {
                "id": "webui-tree-grid",
                "name": "WebUITreeGrid",
                "component_type": "treegrid",
                "description": "Hierarchical tree view with AG Grid (Enterprise feature, FREE implementation)",
                "version": "2.0.0",
                "svelte_file": "$lib/components/common/WebUITreeGrid.svelte",
                "default_props": {
                    "rowHeight": 36,
                    "headerHeight": 40,
                    "height": "400px",
                    "indentSize": 24,
                    "defaultExpandLevel": 2,
                    "showIcons": True,
                    "useSvgIcons": False,
                    "persistState": True,
                    "rowSelection": "single",
                    "enableTypeahead": True
                },
                "theme_config": {
                    "theme": "ag-theme-quartz",
                    "darkMode": "auto",
                    "icons": {
                        "expanded": "📂",
                        "collapsed": "📁",
                        "leaf": "📄"
                    }
                },
                "feature_flags": {
                    "keyboardNavigation": True,
                    "typeaheadSearch": True,
                    "breadcrumbPath": True,
                    "ariaAccessibility": True,
                    "darkModeSupport": True
                },
                "props_schema": [
                    {"name": "gridId", "type": "string", "default": "webui-tree-grid", "description": "Unique ID for state persistence"},
                    {"name": "nodeIdField", "type": "string", "default": "id", "description": "Field for unique node ID"},
                    {"name": "parentIdField", "type": "string", "default": "parent_id", "description": "Field for parent node ID"},
                    {"name": "labelField", "type": "string", "default": "name", "description": "Field for tree display name"},
                    {"name": "indentSize", "type": "number", "default": "24", "description": "Indent per level (px)"},
                    {"name": "defaultExpandLevel", "type": "number", "default": "2", "description": "Auto-expand levels"},
                    {"name": "showIcons", "type": "boolean", "default": "true", "description": "Show folder/file icons"},
                    {"name": "enableTypeahead", "type": "boolean", "default": "true", "description": "Enable type-ahead search"}
                ],
                "events_schema": [
                    {"name": "gridReady", "payload": "{ api: GridApi }", "description": "Grid initialized"},
                    {"name": "nodeExpand", "payload": "{ node, expanded }", "description": "Node expand/collapse"},
                    {"name": "nodeSelect", "payload": "{ node, selected }", "description": "Node selection changed"},
                    {"name": "pathChange", "payload": "{ path: TreeNode[] }", "description": "Navigation path changed"}
                ],
                "is_system": True,
                "display_order": 2
            },

            # ========================================
            # Content Renderer Components (Chat/Trilium)
            # ========================================
            {
                "id": "ui-shared-table",
                "name": "SharedTable",
                "component_type": "content-table",
                "description": "Unified table renderer for Trilium Notebook and Chat. Supports HTML table parsing, column sorting, CSV/JSON export, dark mode, and responsive scrolling.",
                "version": "1.0.0",
                "svelte_file": "$lib/components/common/content-renderer/SharedTable.svelte",
                "default_props": {
                    "striped": True,
                    "bordered": True,
                    "hoverable": True,
                    "compact": False,
                    "enableExport": True,
                    "stickyHeader": False,
                    "maxHeight": "400px"
                },
                "theme_config": {
                    "headerBgColor": "var(--color-bg-table-header)",
                    "stripeBgColor": "var(--color-bg-table-stripe)",
                    "borderColor": "var(--color-border-table)",
                    "hoverBgColor": "var(--color-bg-hover)"
                },
                "feature_flags": {
                    "sorting": True,
                    "export": True,
                    "stickyHeader": False,
                    "emptyRowRemoval": True,
                    "responsiveScroll": True
                },
                "props_schema": [
                    {"name": "html", "type": "string", "default": "''", "description": "Raw HTML table string to render"},
                    {"name": "config", "type": "object", "default": "{}", "description": "Table configuration options"},
                    {"name": "context", "type": "object", "default": "{}", "description": "Rendering context (mode, theme, editable)"}
                ],
                "events_schema": [
                    {"name": "export", "payload": "{ format, data }", "description": "Fired when user exports table data"},
                    {"name": "sort", "payload": "{ column, direction }", "description": "Fired when user clicks column header"},
                    {"name": "cellClick", "payload": "{ row, col, value }", "description": "Fired when user clicks a cell"}
                ],
                "is_system": True,
                "display_order": 10
            },
            {
                "id": "ui-shared-codeblock",
                "name": "SharedCodeBlock",
                "component_type": "content-code",
                "description": "Code block renderer with Shiki syntax highlighting, copy button, line numbers, code execution, and collapsible sections. Supports 100+ languages.",
                "version": "1.0.0",
                "svelte_file": "$lib/components/common/content-renderer/SharedCodeBlock.svelte",
                "default_props": {
                    "showLineNumbers": True,
                    "showCopyButton": True,
                    "showExecuteButton": False,
                    "collapsible": False,
                    "collapsed": False,
                    "maxHeight": "500px",
                    "highlightLines": []
                },
                "theme_config": {
                    "light": {
                        "borderColor": "#d1d5db",
                        "headerBg": "rgba(0, 0, 0, 0.03)",
                        "lineNumbersBg": "rgba(0, 0, 0, 0.02)",
                        "codeBg": "transparent"
                    },
                    "dark": {
                        "borderColor": "#4b5563",
                        "headerBg": "rgba(255, 255, 255, 0.05)",
                        "lineNumbersBg": "rgba(255, 255, 255, 0.03)",
                        "codeBg": "transparent"
                    }
                },
                "feature_flags": {
                    "syntaxHighlight": True,
                    "copyButton": True,
                    "lineNumbers": True,
                    "lineHighlight": True,
                    "codeExecution": False,
                    "collapsible": False
                },
                "props_schema": [
                    {"name": "code", "type": "string", "default": "''", "description": "Raw code content"},
                    {"name": "language", "type": "string", "default": "'plaintext'", "description": "Programming language for highlighting"},
                    {"name": "config", "type": "object", "default": "{}", "description": "Code block configuration"},
                    {"name": "context", "type": "object", "default": "{}", "description": "Rendering context"}
                ],
                "events_schema": [
                    {"name": "copy", "payload": "{ code }", "description": "Fired when user copies code"},
                    {"name": "execute", "payload": "CodeExecutionResult", "description": "Fired after code execution (if enabled)"},
                    {"name": "toggle", "payload": "{ collapsed }", "description": "Fired when collapse state changes"}
                ],
                "is_system": True,
                "display_order": 11
            },
            {
                "id": "ui-shared-blockquote",
                "name": "SharedBlockquote",
                "component_type": "content-blockquote",
                "description": "Blockquote renderer with GitHub-style alerts support. Automatically detects [!NOTE], [!TIP], [!IMPORTANT], [!WARNING], [!CAUTION] markers.",
                "version": "1.0.0",
                "svelte_file": "$lib/components/common/content-renderer/SharedBlockquote.svelte",
                "default_props": {
                    "alertType": None,
                    "showIcon": True,
                    "showTitle": True
                },
                "theme_config": {
                    "noteBorderColor": "var(--color-alert-note-border)",
                    "noteBgColor": "var(--color-alert-note-bg)",
                    "tipBorderColor": "var(--color-alert-tip-border)",
                    "tipBgColor": "var(--color-alert-tip-bg)",
                    "warningBorderColor": "var(--color-alert-warning-border)",
                    "warningBgColor": "var(--color-alert-warning-bg)",
                    "cautionBorderColor": "var(--color-alert-caution-border)",
                    "cautionBgColor": "var(--color-alert-caution-bg)"
                },
                "feature_flags": {
                    "githubAlerts": True,
                    "autoDetect": True,
                    "customIcons": True
                },
                "props_schema": [
                    {"name": "content", "type": "string", "default": "''", "description": "Blockquote content (can include alert marker)"},
                    {"name": "config", "type": "object", "default": "{}", "description": "Blockquote configuration"},
                    {"name": "context", "type": "object", "default": "{}", "description": "Rendering context"}
                ],
                "events_schema": [
                    {"name": "click", "payload": "{ content }", "description": "Fired when blockquote is clicked"}
                ],
                "is_system": True,
                "display_order": 12
            },
            {
                "id": "ui-shared-list",
                "name": "SharedList",
                "component_type": "content-list",
                "description": "List renderer supporting ordered lists, unordered lists, and GitHub-style task lists with interactive checkbox toggle.",
                "version": "1.0.0",
                "svelte_file": "$lib/components/common/content-renderer/SharedList.svelte",
                "default_props": {
                    "ordered": False,
                    "taskList": False,
                    "startNumber": 1,
                    "nestingLevel": 0
                },
                "theme_config": {
                    "bulletColor": "var(--color-text-secondary)",
                    "checkboxColor": "var(--color-primary)",
                    "completedColor": "var(--color-text-muted)"
                },
                "feature_flags": {
                    "taskList": True,
                    "interactiveCheckbox": True,
                    "nestedLists": True,
                    "keyboardNavigation": True
                },
                "props_schema": [
                    {"name": "items", "type": "array", "default": "[]", "description": "Array of list items"},
                    {"name": "config", "type": "object", "default": "{}", "description": "List configuration"},
                    {"name": "context", "type": "object", "default": "{}", "description": "Rendering context"}
                ],
                "events_schema": [
                    {"name": "toggle", "payload": "{ index, checked }", "description": "Fired when task checkbox is toggled"},
                    {"name": "itemClick", "payload": "{ index, item }", "description": "Fired when list item is clicked"}
                ],
                "is_system": True,
                "display_order": 13
            }
        ]

        count = 0
        with get_db() as db:
            for comp_data in defaults:
                existing = db.query(UIComponent).filter_by(id=comp_data["id"]).first()
                if not existing:
                    timestamp = int(time.time())
                    component = UIComponent(
                        id=comp_data["id"],
                        name=comp_data["name"],
                        component_type=comp_data["component_type"],
                        description=comp_data["description"],
                        version=comp_data["version"],
                        svelte_file=comp_data["svelte_file"],
                        default_props=comp_data["default_props"],
                        theme_config=comp_data["theme_config"],
                        feature_flags=comp_data["feature_flags"],
                        props_schema=comp_data["props_schema"],
                        events_schema=comp_data["events_schema"],
                        enabled=True,
                        is_system=comp_data["is_system"],
                        display_order=comp_data["display_order"],
                        updated_at=timestamp,
                        created_at=timestamp,
                    )
                    db.add(component)
                    count += 1

            if count > 0:
                db.commit()

        return count


# Singleton instance
UIComponents = UIComponentsTable()
