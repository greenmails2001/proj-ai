# WebUI Shared UI Library

Thư viện UI components, themes, và utilities dùng chung cho các trang trong Open WebUI.

## 📁 Cấu trúc thư mục

```
src/lib/ui/
├── core/
│   └── types.ts          # TypeScript type definitions
├── components/           # Reusable Svelte components (future)
├── themes/
│   ├── presets.ts        # Theme configurations (light/dark/colors)
│   └── css-generator.ts  # CSS variable generation
├── utils/
│   ├── tree-processor.ts # Tree data utilities
│   └── state-manager.ts  # Grid state persistence
├── patterns/
│   └── MasterDetail.svelte # Master-detail layout pattern
└── index.ts              # Main entry point
```

## 🚀 Quick Start

### 1. Import từ thư viện

```typescript
// Import tất cả
import * as WebUI from '$lib/ui';

// Import specific items
import { buildTree, flattenTree, getTheme } from '$lib/ui';
import MasterDetail from '$lib/ui/patterns/MasterDetail.svelte';
```

### 2. Sử dụng Tree Processing

```typescript
import { buildTree, flattenTree, searchTree } from '$lib/ui';

// Build tree từ flat data
const tree = buildTree(flatData, {
  nodeIdField: 'id',
  parentIdField: 'parent_id',
  labelField: 'name',
  sortField: 'name',
  defaultExpanded: false
});

// Flatten để hiển thị
const expandedIds = new Set(['1', '2']);
const visibleNodes = flattenTree(tree, expandedIds);

// Tìm kiếm
const results = searchTree(tree, 'keyword', 'name');
```

### 3. Sử dụng Theme System

```typescript
import { getTheme, injectThemeVariables, createCustomTheme } from '$lib/ui';

// Get preset theme
const theme = getTheme('dark');

// Inject CSS variables vào document
injectThemeVariables(theme);

// Tạo custom theme
const myTheme = createCustomTheme('light', {
  name: 'hbc-brand',
  displayName: 'HBC Brand',
  colors: {
    primary: '#00875A',
    primaryLight: '#36B37E',
    primaryDark: '#006644'
  }
});
```

### 4. Sử dụng State Manager

```typescript
import {
  saveStateToStorage,
  loadStateFromStorage,
  captureGridState,
  restoreGridState
} from '$lib/ui';

// Save state
const state = captureGridState(gridApi, container, 'id');
saveStateToStorage('my-grid', state);

// Load state
const savedState = loadStateFromStorage('my-grid');
if (savedState) {
  restoreGridState(gridApi, container, savedState, 'id');
}
```

### 5. Sử dụng Master-Detail Pattern

```svelte
<script>
  import MasterDetail from '$lib/ui/patterns/MasterDetail.svelte';

  const masterColumns = [
    { field: 'id', headerName: 'ID', width: 80 },
    { field: 'name', headerName: 'Name', flex: 1 }
  ];

  const detailColumns = [
    { field: 'item', headerName: 'Item', flex: 1 },
    { field: 'quantity', headerName: 'Qty', width: 100 }
  ];

  // Hàm lấy detail data từ master row
  async function getDetails(masterRow) {
    const response = await fetch(`/api/items?parent=${masterRow.id}`);
    return response.json();
  }
</script>

<MasterDetail
  masterGridId="orders"
  detailGridId="order-items"
  masterColumnDefs={masterColumns}
  detailColumnDefs={detailColumns}
  masterData={orders}
  detailDataFn={getDetails}
  linkField="id"
  masterTitle="Orders"
  detailTitle="Order Items"
  masterHeight="250px"
  detailHeight="300px"
  theme="dark"
  on:masterSelectionChanged={(e) => console.log('Selected:', e.detail)}
/>
```

## 📖 API Reference

### Tree Processor

| Function | Description |
|----------|-------------|
| `buildTree(data, options)` | Build tree từ flat array |
| `flattenTree(nodes, expandedIds)` | Flatten tree để hiển thị |
| `findNodeById(nodes, id)` | Tìm node theo ID |
| `getAncestorIds(nodes, id)` | Lấy danh sách ancestor IDs |
| `getDescendantIds(node)` | Lấy danh sách descendant IDs |
| `searchTree(nodes, query, field)` | Tìm kiếm trong tree |
| `expandToLevel(nodes, level)` | Expand đến level chỉ định |
| `getTreeStats(nodes)` | Thống kê tree (count, depth, etc.) |

### State Manager

| Function | Description |
|----------|-------------|
| `saveStateToStorage(id, state)` | Lưu state vào localStorage |
| `loadStateFromStorage(id)` | Load state từ localStorage |
| `captureGridState(api, container)` | Capture state từ AG Grid |
| `restoreGridState(api, container, state)` | Restore state vào AG Grid |
| `createDebouncedSave(id, delay)` | Tạo debounced save function |

### Theme System

| Function | Description |
|----------|-------------|
| `getTheme(name)` | Lấy theme preset theo tên |
| `getThemeNames()` | Lấy danh sách tên theme |
| `getLightThemes()` | Lấy các theme sáng |
| `getDarkThemes()` | Lấy các theme tối |
| `getAutoTheme()` | Auto-detect light/dark |
| `createCustomTheme(base, overrides)` | Tạo theme custom |
| `injectThemeVariables(theme)` | Inject CSS variables |
| `generateScopedCSS(theme, id)` | Generate scoped CSS |

### Theme Presets

| Name | Mode | Description |
|------|------|-------------|
| `light` | Light | Default light theme |
| `lightCompact` | Light | Compact spacing |
| `lightComfortable` | Light | Comfortable spacing |
| `dark` | Dark | Default dark theme |
| `darkCompact` | Dark | Compact spacing |
| `darkComfortable` | Dark | Comfortable spacing |
| `blue` | Light | Blue accent |
| `blueDark` | Dark | Blue accent |
| `green` | Light | Green accent |
| `greenDark` | Dark | Green accent |
| `purple` | Light | Purple accent |
| `purpleDark` | Dark | Purple accent |

## 🔧 Tạo Component Mới

### Bước 1: Tạo component file

```bash
# Tạo file mới
touch src/lib/ui/components/MyComponent.svelte
```

### Bước 2: Import utilities cần thiết

```svelte
<script lang="ts">
  import { onMount, onDestroy, createEventDispatcher } from 'svelte';
  import { buildTree, flattenTree } from '$lib/ui';
  import { getTheme, type ThemePreset } from '$lib/ui';
  import { saveStateToStorage, loadStateFromStorage } from '$lib/ui';
  import type { TreeNode, TreeBuildOptions } from '$lib/ui';

  const dispatch = createEventDispatcher();

  // Props
  export let data: any[] = [];
  export let theme: string | ThemePreset = 'light';
  export let persistState: boolean = true;

  // Internal state
  let isDarkMode = false;
  $: themePreset = typeof theme === 'string' ? getTheme(theme) : theme;
  $: isDarkMode = themePreset.isDark;
</script>
```

### Bước 3: Sử dụng theme colors

```svelte
<style>
  .my-component {
    background: var(--webui-background);
    color: var(--webui-foreground);
    border: 1px solid var(--webui-border);
  }

  .my-component.dark {
    background: var(--webui-background-alt);
  }

  .my-component :global(.primary) {
    color: var(--webui-primary);
  }
</style>
```

### Bước 4: Expose public API

```svelte
<script lang="ts">
  // Public API methods
  export function refresh(): void {
    // ...
  }

  export function getData(): any[] {
    return data;
  }

  export function setTheme(newTheme: string | ThemePreset): void {
    theme = newTheme;
  }
</script>
```

## 📋 Existing Components

### WebUIGrid (components/common/WebUIGrid.svelte)

AG Grid wrapper với state persistence.

```svelte
<script>
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
</script>

<WebUIGrid
  gridId="my-grid"
  columnDefs={columns}
  rowData={data}
  height="400px"
  rowSelection="single"
  persistState={true}
  on:rowClicked={(e) => handleClick(e.detail)}
/>
```

### WebUITreeGrid (components/common/WebUITreeGrid.svelte)

Custom tree grid với ARIA accessibility.

```svelte
<script>
  import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
</script>

<WebUITreeGrid
  gridId="org-tree"
  rowData={employees}
  nodeIdField="id"
  parentIdField="manager_id"
  labelField="name"
  defaultExpandLevel={2}
  enableSearch={true}
  on:nodeSelect={(e) => handleSelect(e.detail)}
/>
```

## 🗄️ Database Configuration (NEW)

Components can load default props from database, allowing admins to customize behavior without code changes.

### Enable Database Config

```svelte
<script>
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
</script>

<!-- With useDbConfig=true, defaults load from Admin > UI Components -->
<WebUIGrid
  gridId="my-grid"
  columnDefs={columns}
  rowData={data}
  useDbConfig={true}
  on:configLoaded={(e) => console.log('Config loaded:', e.detail.config)}
/>
```

### Using Config Loader Directly

```typescript
import { fetchConfigByType, mergeGridProps } from '$lib/ui';

// Fetch configuration for grid components
const gridConfig = await fetchConfigByType('grid');

// Merge database defaults with your props
const mergedProps = mergeGridProps(gridConfig, {
  rowHeight: 40,  // This overrides database default
  // Other props use database defaults
});
```

### Admin Configuration

Visit **Admin Panel > UI Components** to:
- View/edit default props for WebUIGrid and WebUITreeGrid
- Configure theme settings (colors, icons)
- Enable/disable features
- Export configuration

### Database Tables

| Table | Description |
|-------|-------------|
| `ui_component_config` | Component default configurations |
| `ui_component_instance` | Per-instance overrides (future) |

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/ui-components/` | List all components |
| GET | `/api/v1/ui-components/{id}` | Get component by ID |
| GET | `/api/v1/ui-components/type/{type}` | Get component by type (grid/treegrid) |
| PATCH | `/api/v1/ui-components/{id}/props` | Update default props |
| PATCH | `/api/v1/ui-components/{id}/theme` | Update theme config |

## 🎨 CSS Variables

Thư viện inject các CSS variables sau:

```css
/* Colors */
--webui-background
--webui-background-alt
--webui-background-hover
--webui-background-selected
--webui-foreground
--webui-foreground-secondary
--webui-foreground-muted
--webui-border
--webui-border-light
--webui-primary
--webui-primary-light
--webui-primary-dark
--webui-success
--webui-warning
--webui-error
--webui-info
--webui-tree-line
--webui-tree-icon
--webui-tree-icon-hover

/* Spacing */
--webui-row-height
--webui-header-height
--webui-cell-padding
--webui-icon-size
--webui-indent-size

/* Typography */
--webui-font-family
--webui-font-size
--webui-font-weight
--webui-line-height
```

## 📝 Best Practices

1. **State Persistence**: Luôn dùng `gridId` unique cho mỗi grid
2. **Theme**: Dùng CSS variables thay vì hardcode colors
3. **Tree Data**: Luôn có `nodeIdField` và `parentIdField`
4. **Events**: Dispatch events cho parent components
5. **TypeScript**: Import types từ `$lib/ui` để có type safety
6. **Performance**: Dùng `debounce` cho scroll events

## 🔗 Related Files

- `src/lib/components/common/WebUIGrid.svelte` - Base AG Grid wrapper
- `src/lib/components/common/WebUITreeGrid.svelte` - Tree grid component
- `src/lib/components/admin/Settings/RAGFlowLDAPManager.svelte` - Example usage
