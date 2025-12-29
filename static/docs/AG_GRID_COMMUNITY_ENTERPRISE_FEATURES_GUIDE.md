# AG Grid Community - Enterprise-like Features Developer Guide

**Version:** 1.0.0
**Date:** 2025-12-15
**Author:** HBC AI Team

---

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Architecture](#architecture)
4. [Core Features](#core-features)
   - [Cell Renderers](#cell-renderers)
   - [Column Utilities](#column-utilities)
   - [Filtering](#filtering)
   - [UI Components](#ui-components)
   - [Master-Detail](#master-detail)
   - [Excel Export](#excel-export)
5. [API Reference](#api-reference)
6. [Examples](#examples)
7. [Migration from AG Grid Enterprise](#migration-from-ag-grid-enterprise)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## Overview

### What is this?

This is a **custom library** that simulates **AG Grid Enterprise features** ($1,895/developer license) using only **AG Grid Community Edition** (free, MIT license).

It provides:

- ✅ **14+ Custom Cell Renderers** (Avatar, Badge, Progress, Rating, Currency, Date, etc.)
- ✅ **Advanced Filtering** (Quick Filter, Set Filter with search)
- ✅ **Master-Detail Grids** (expandable rows with nested grids)
- ✅ **Context Menu** (right-click with submenus)
- ✅ **Columns Panel** (show/hide, pin, reorder columns)
- ✅ **Excel Export** with styling (via SheetJS)
- ✅ **Inline Editing** mode
- ✅ **Dark Mode** support
- ✅ **Custom Themes** (Claude colors: Orange #D97706, Blue #3B82F6)

### Why use this?

| Feature | AG Grid Enterprise | This Library |
|---------|-------------------|--------------|
| **Cost** | $1,895/dev/year | **$0 (Free)** |
| **License** | Commercial | **MIT** |
| **Cell Renderers** | Built-in | **14+ Custom** |
| **Master-Detail** | Native | **Simulated** |
| **Set Filter** | Native | **Custom Svelte** |
| **Excel Export** | Native | **SheetJS** |
| **Context Menu** | Native | **Custom** |
| **Columns Panel** | Native | **Custom** |

### Prerequisites

- **AG Grid Community** ^35.0.0 (already included in Open WebUI)
- **Svelte** 4.2.18+
- **TypeScript** (optional but recommended)

---

## Quick Start

### 1. Installation (Already Done in Open WebUI)

```bash
npm install ag-grid-community@latest
```

**Note:** For Open WebUI, this is already installed. You can start using the components immediately.

### 2. Basic Usage

```svelte
<script lang="ts">
  import type { GridApi, ColDef } from 'ag-grid-community';
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
  import {
    AvatarRenderer,
    BadgeRenderer,
    ProgressRenderer,
    createRowNumberColumnJS,
    createCheckboxColumnJS,
    QuickFilter,
    Pagination
  } from '$lib/components/common/grid';

  let gridApi: GridApi | null = null;

  const rowData = [
    { id: 1, name: 'John Doe', status: 'active', progress: 85 },
    { id: 2, name: 'Jane Smith', status: 'inactive', progress: 42 }
  ];

  const columnDefs: ColDef[] = [
    createRowNumberColumnJS(),
    createCheckboxColumnJS(),
    {
      field: 'name',
      headerName: 'Employee',
      cellRenderer: AvatarRenderer,
      cellRendererParams: {
        nameField: 'name',
        showName: true
      }
    },
    {
      field: 'status',
      headerName: 'Status',
      cellRenderer: BadgeRenderer,
      cellRendererParams: {
        colorMap: {
          active: 'success',
          inactive: 'error'
        }
      }
    },
    {
      field: 'progress',
      headerName: 'Progress',
      cellRenderer: ProgressRenderer,
      cellRendererParams: {
        type: 'bar',
        showValue: true
      }
    }
  ];

  function onGridReady(params: any) {
    gridApi = params.api;
  }
</script>

<QuickFilter {gridApi} placeholder="Search..." />

<WebUIGrid
  gridId="my-grid"
  {rowData}
  {columnDefs}
  rowSelection="multiple"
  height="500px"
  on:gridReady={onGridReady}
/>

<Pagination {gridApi} />
```

### 3. Live Demo

Visit the demo page: **http://192.168.1.247:7900/admin/grid-demo**

---

## Architecture

### Component Structure

```
src/lib/components/common/grid/
├── renderers/
│   └── cellRenderers.ts          # 14+ Pure JS renderers
├── features/
│   ├── QuickFilter.svelte        # Search box component
│   ├── Pagination.svelte         # Pagination controls
│   ├── StatusBar.svelte          # Status bar with counts
│   ├── ColumnsPanel.svelte       # Column visibility panel
│   ├── ContextMenu.svelte        # Right-click menu
│   └── MasterDetailGrid.svelte   # Master-detail pattern
├── filters/
│   └── SetFilter.svelte          # Multi-select filter
├── themes/
│   └── webui-grid-theme.css      # Custom theme (Claude colors)
├── utils/
│   └── excelExport.ts            # Excel export with styling
└── index.ts                      # Main export file
```

### Design Principles

1. **Pure JavaScript Renderers** - All cell renderers return HTML strings (no Svelte components inside grid)
2. **AG Grid Community Compatible** - Uses only free features (no Enterprise dependencies)
3. **TypeScript First** - Full type safety with interfaces and generics
4. **Dark Mode Support** - All components adapt to dark/light mode
5. **Performance** - Optimized for 10,000+ rows with virtual scrolling

---

## Core Features

### Cell Renderers

All cell renderers are **pure JavaScript functions** that return HTML strings. This is compatible with AG Grid Community (unlike Svelte components which require ag-grid-svelte).

#### Avatar Renderer

Displays user avatar with initials fallback and colored background.

**Usage:**

```typescript
{
  field: 'name',
  headerName: 'Employee',
  width: 200,
  cellRenderer: AvatarRenderer,
  cellRendererParams: {
    nameField: 'name',
    emailField: 'email',
    avatarField: 'avatar',
    showName: true,
    showEmail: true,
    size: 36
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `nameField` | string | `'name'` | Field name for user's name |
| `emailField` | string | `'email'` | Field name for email |
| `avatarField` | string | `'avatar'` | Field name for avatar URL |
| `showName` | boolean | `true` | Show name next to avatar |
| `showEmail` | boolean | `false` | Show email below name |
| `size` | number | `36` | Avatar size in pixels |

**Output:**

- If `avatar` URL exists: displays image
- If no avatar: shows initials with colored background
- Background color is generated from name (consistent per user)

---

#### Badge Renderer

Displays colored status badges with 3 variants (filled, outlined, soft).

**Usage:**

```typescript
{
  field: 'status',
  headerName: 'Status',
  width: 110,
  cellRenderer: BadgeRenderer,
  cellRendererParams: {
    variant: 'soft',
    size: 'sm',
    dot: false,
    colorMap: {
      active: 'success',
      inactive: 'error',
      pending: 'warning'
    }
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `colorMap` | Record<string, ColorType> | `{}` | Maps values to colors |
| `variant` | `'filled' \| 'outlined' \| 'soft'` | `'soft'` | Badge style |
| `size` | `'xs' \| 'sm' \| 'md'` | `'sm'` | Badge size |
| `dot` | boolean | `false` | Show colored dot before text |
| `icon` | string | - | Optional emoji/icon before text |

**Color Types:**

- `success` - Green (#10B981)
- `warning` - Orange (#F59E0B)
- `error` - Red (#EF4444)
- `info` - Blue (#3B82F6)
- `neutral` - Gray (#9CA3AF)
- `primary` - Claude Orange (#D97706)

**Example Output:**

- **Active** → Green soft badge
- **Inactive** → Red soft badge
- **Pending** → Orange soft badge

---

#### Progress Renderer

Displays progress as bar or circle with color thresholds.

**Usage:**

```typescript
{
  field: 'progress',
  headerName: 'Progress',
  width: 160,
  cellRenderer: ProgressRenderer,
  cellRendererParams: {
    type: 'bar',
    showValue: true,
    height: 8,
    colorThresholds: [
      { value: 40, color: '#EF4444' },  // Red for 0-40%
      { value: 70, color: '#F59E0B' },  // Orange for 41-70%
      { value: 100, color: '#10B981' }  // Green for 71-100%
    ]
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | `'bar' \| 'circle'` | `'bar'` | Display style |
| `showValue` | boolean | `true` | Show percentage text |
| `height` | number | `8` | Bar height (bar type only) |
| `colorThresholds` | Array<{value, color}> | See below | Color ranges |

**Default Color Thresholds:**

```typescript
[
  { value: 40, color: '#EF4444' },   // Red (0-40%)
  { value: 70, color: '#F59E0B' },   // Orange (41-70%)
  { value: 100, color: '#10B981' }   // Green (71-100%)
]
```

**Output:**

- **Bar type**: Horizontal progress bar with percentage
- **Circle type**: SVG circle progress with percentage in center

---

#### Rating Renderer

Displays star ratings with half-star support.

**Usage:**

```typescript
{
  field: 'rating',
  headerName: 'Rating',
  width: 130,
  cellRenderer: RatingRenderer,
  cellRendererParams: {
    maxStars: 5,
    color: '#D97706',
    size: 16,
    showValue: true
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `maxStars` | number | `5` | Maximum number of stars |
| `color` | string | `'#D97706'` | Star color |
| `size` | number | `16` | Star size in pixels |
| `showValue` | boolean | `false` | Show numeric value |

**Output:**

- **Full stars**: For integer values (e.g., 4.0 → ★★★★☆)
- **Half stars**: For decimal values (e.g., 4.5 → ★★★★☆ with half opacity)
- **Numeric value**: Optional text display (e.g., "4.5")

---

#### Currency Renderer

Formats numbers as currency with locale support.

**Usage:**

```typescript
{
  field: 'salary',
  headerName: 'Salary',
  width: 120,
  cellRenderer: CurrencyRenderer,
  cellRendererParams: {
    currency: 'USD',
    locale: 'en-US',
    colorPositive: false,
    colorNegative: true
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `currency` | string | `'USD'` | ISO currency code |
| `locale` | string | `'en-US'` | Locale for formatting |
| `colorPositive` | boolean | `false` | Color positive values green |
| `colorNegative` | boolean | `true` | Color negative values red |

**Supported Currencies:**

All ISO 4217 codes (USD, EUR, VND, GBP, JPY, etc.)

**Output:**

- Uses native `Intl.NumberFormat` for formatting
- Example: `$95,000.00` (en-US), `95.000,00 €` (de-DE)

---

#### Date Renderer

Formats dates with relative time support.

**Usage:**

```typescript
{
  field: 'joinDate',
  headerName: 'Join Date',
  width: 130,
  cellRenderer: DateRenderer,
  cellRendererParams: {
    format: 'MMM dd, yyyy',
    locale: 'en-US',
    relative: false
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `format` | string | - | Date format (ignored if relative) |
| `locale` | string | `'en-US'` | Locale for formatting |
| `relative` | boolean | `false` | Show relative time (e.g., "2 days ago") |

**Output:**

- **Absolute**: `Jan 15, 2023` (format: `MMM dd, yyyy`)
- **Relative**: `2 days ago`, `3 weeks ago`, `1 year ago`

---

#### Icon/Flag Renderer

Displays country flags or emoji icons.

**Usage:**

```typescript
{
  field: 'country',
  headerName: 'Country',
  width: 130,
  cellRenderer: IconRenderer,
  cellRendererParams: {
    type: 'flag',
    showLabel: true,
    labelField: 'country',
    size: 20
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `type` | `'flag' \| 'icon'` | `'flag'` | Display type |
| `showLabel` | boolean | `true` | Show text label |
| `labelField` | string | - | Field for label text |
| `size` | number | `20` | Icon size in pixels |

**Supported Countries:**

US, UK, VN, JP, KR, CN, DE, FR, ES, IT, AU, BR, IN, RU, CA, MX, PL (15+ flags)

**Output:**

- **Flag type**: 🇺🇸 US, 🇻🇳 VN, 🇯🇵 JP
- **Icon type**: Any emoji or Unicode character

---

#### Link Renderer

Creates clickable links with external icon.

**Usage:**

```typescript
{
  field: 'linkedin',
  headerName: 'LinkedIn',
  width: 100,
  cellRenderer: LinkRenderer,
  cellRendererParams: {
    label: 'Profile',
    target: '_blank',
    showIcon: true
  }
}
```

**Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `label` | string | `'Link'` | Link text |
| `target` | `'_blank' \| '_self'` | `'_blank'` | Link target |
| `showIcon` | boolean | `true` | Show external icon (↗) |

**Output:**

- Blue link with hover underline
- External icon (↗) if `showIcon: true`
- Opens in new tab if `target: '_blank'`

---

#### Checkbox Renderer

Displays checkmark or X for boolean values.

**Usage:**

```typescript
{
  field: 'isManager',
  headerName: 'Manager',
  width: 90,
  cellRenderer: CheckboxRenderer
}
```

**Output:**

- ✓ (green) for `true`
- ✗ (gray) for `false`

**Note:** This is a display-only renderer. For editable checkboxes, use AG Grid's `checkboxSelection`.

---

#### Actions Renderer

Displays action buttons (edit, delete, view) with click handlers.

**Usage:**

```typescript
import { createActionsColumnJS } from '$lib/components/common/grid';

const columnDefs: ColDef[] = [
  // ... other columns
  createActionsColumnJS({
    buttons: [
      {
        icon: 'view',
        tooltip: 'View Details',
        onClick: (data) => alert(`Viewing: ${data.name}`)
      },
      {
        icon: 'edit',
        tooltip: 'Edit',
        onClick: (data) => alert(`Editing: ${data.name}`)
      },
      {
        icon: 'delete',
        tooltip: 'Delete',
        variant: 'danger',
        confirm: true,
        confirmMessage: 'Are you sure?',
        onClick: (data) => alert(`Deleting: ${data.name}`)
      }
    ]
  })
];
```

**Button Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `icon` | string | - | Button icon (see icons below) |
| `tooltip` | string | - | Hover tooltip |
| `variant` | `'default' \| 'danger'` | `'default'` | Button style |
| `confirm` | boolean | `false` | Show confirm dialog |
| `confirmMessage` | string | `'Are you sure?'` | Confirm dialog text |
| `onClick` | function | - | Click handler (receives row data) |

**Built-in Icons:**

- `view` → 👁️
- `edit` → ✏️
- `delete` → 🗑️
- `copy` → 📋
- `download` → ⬇️
- `share` → 🔗

**Output:**

- Horizontal row of icon buttons
- Default: Gray background on hover
- Danger: Red background for destructive actions
- Confirm dialog for `confirm: true`

---

### Column Utilities

Utility functions to create common column types.

#### Row Number Column

```typescript
import { createRowNumberColumnJS } from '$lib/components/common/grid';

const columnDefs: ColDef[] = [
  createRowNumberColumnJS(),
  // ... other columns
];
```

**Output:**

- Column with `#` header
- Auto-numbered rows (1, 2, 3, ...)
- Pinned to left
- Not sortable/filterable
- Width: 60px

---

#### Checkbox Selection Column

```typescript
import { createCheckboxColumnJS } from '$lib/components/common/grid';

const columnDefs: ColDef[] = [
  createCheckboxColumnJS(),
  // ... other columns
];
```

**Output:**

- Checkbox column for row selection
- Header checkbox selects all
- Pinned to left
- Width: 50px

---

### Filtering

#### Quick Filter

Global search across all columns.

**Usage:**

```svelte
<script>
  import { QuickFilter } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;

  function handleFilter(event: CustomEvent) {
    console.log('Filtered:', event.detail.text);
  }
</script>

<QuickFilter
  {gridApi}
  placeholder="Search all columns..."
  debounceMs={300}
  showClear={true}
  showIcon={true}
  size="md"
  on:filter={handleFilter}
/>
```

**Props:**

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `gridApi` | GridApi \| null | `null` | AG Grid API instance |
| `placeholder` | string | `'Search all columns...'` | Input placeholder |
| `debounceMs` | number | `300` | Debounce delay (ms) |
| `showClear` | boolean | `true` | Show clear button |
| `showIcon` | boolean | `true` | Show search icon |
| `size` | `'sm' \| 'md' \| 'lg'` | `'md'` | Input size |

**Features:**

- Real-time filtering with debounce
- Case-insensitive search
- Clear button (X) when text entered
- Enter key for immediate search
- Escape key to clear

---

#### Set Filter

Multi-select dropdown filter (simulates AG Grid Enterprise Set Filter).

**Important:** AG Grid Community now includes `agSetColumnFilter` as a built-in filter. Use it instead of the custom Svelte component for better compatibility.

**Usage:**

```typescript
{
  field: 'department',
  headerName: 'Department',
  width: 130,
  filter: 'agSetColumnFilter',
  filterParams: {
    values: ['Engineering', 'Marketing', 'Sales', 'Design', 'Finance', 'HR'],
    buttons: ['apply', 'reset']
  }
}
```

**Filter Params:**

| Param | Type | Description |
|-------|------|-------------|
| `values` | any[] | Predefined list of values |
| `buttons` | string[] | Show apply/reset buttons |

**Features:**

- Multi-select checkboxes
- Search/mini filter
- Select All / Clear All
- Apply / Reset buttons

---

### UI Components

#### Pagination

Client-side pagination controls.

**Usage:**

```svelte
<script>
  import { Pagination } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;

  function handlePageChange(event: CustomEvent) {
    console.log('Page:', event.detail.page);
  }

  function handlePageSizeChange(event: CustomEvent) {
    console.log('Page size:', event.detail.pageSize);
  }
</script>

<Pagination
  {gridApi}
  pageSizeOptions={[5, 10, 20, 50]}
  defaultPageSize={10}
  showRowCount={true}
  showPageSizeSelector={true}
  on:pageChange={handlePageChange}
  on:pageSizeChange={handlePageSizeChange}
/>
```

**Props:**

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `gridApi` | GridApi \| null | `null` | AG Grid API instance |
| `pageSizeOptions` | number[] | `[10, 20, 50, 100]` | Page size choices |
| `defaultPageSize` | number | `10` | Initial page size |
| `showRowCount` | boolean | `true` | Show "X of Y rows" |
| `showPageSizeSelector` | boolean | `true` | Show page size dropdown |

**Features:**

- Previous/Next buttons
- Page size dropdown
- Row count display
- Keyboard navigation (Arrow keys)

**Note:** This is for **client-side pagination only**. For server-side pagination, use AG Grid's built-in pagination with `paginationMode: 'server'`.

---

#### Status Bar

Displays grid statistics (row count, selection, filtered).

**Usage:**

```svelte
<script>
  import { StatusBar } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;
</script>

<StatusBar
  {gridApi}
  showRowCount={true}
  showSelectionCount={true}
  showFilteredCount={true}
/>
```

**Props:**

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `gridApi` | GridApi \| null | `null` | AG Grid API instance |
| `showRowCount` | boolean | `true` | Show total rows |
| `showSelectionCount` | boolean | `true` | Show selected rows |
| `showFilteredCount` | boolean | `true` | Show filtered rows |

**Output:**

```
Total: 100 | Selected: 5 | Filtered: 50
```

---

#### Context Menu

Right-click context menu with submenus.

**Usage:**

```svelte
<script>
  import { ContextMenu, type ContextMenuItem } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;

  const menuItems: ContextMenuItem[] = [
    {
      id: 'viewDetails',
      label: 'View Details',
      icon: '👁️',
      action: (params) => alert(`Viewing: ${params.rowData?.name}`)
    },
    {
      id: 'sendEmail',
      label: 'Send Email',
      icon: '✉️',
      action: (params) => {
        if (params.rowData?.email) {
          window.location.href = `mailto:${params.rowData.email}`;
        }
      }
    },
    { id: 'sep1', label: '', separator: true },
    {
      id: 'export',
      label: 'Export',
      icon: '⬇️',
      subMenu: [
        {
          id: 'exportCsv',
          label: 'Export as CSV',
          action: (params) => params.api.exportDataAsCsv()
        },
        {
          id: 'exportExcel',
          label: 'Export as Excel',
          action: (params) => alert('Excel export')
        }
      ]
    }
  ];
</script>

<ContextMenu
  {gridApi}
  items={menuItems}
  defaultItems={true}
/>
```

**MenuItem Interface:**

```typescript
interface ContextMenuItem {
  id: string;
  label: string;
  icon?: string;
  shortcut?: string;
  disabled?: boolean | ((params: MenuParams) => boolean);
  hidden?: boolean | ((params: MenuParams) => boolean);
  separator?: boolean;
  subMenu?: ContextMenuItem[];
  action?: (params: MenuParams) => void;
}
```

**Features:**

- Right-click to open menu
- Submenus (hover to expand)
- Keyboard shortcuts display
- Separators for grouping
- Conditional enabled/hidden (functions)
- Default items (Copy, Copy Row, Export)

---

#### Columns Panel

Show/hide, pin, and reorder columns.

**Usage:**

```svelte
<script>
  import { ColumnsPanel } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;
  let showPanel = false;
</script>

<button on:click={() => showPanel = !showPanel}>
  📊 Columns
</button>

{#if showPanel}
  <ColumnsPanel
    {gridApi}
    showSearch={true}
    showSelectAll={true}
    showPinning={true}
    showReorder={true}
  />
{/if}
```

**Props:**

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `gridApi` | GridApi \| null | `null` | AG Grid API instance |
| `showSearch` | boolean | `true` | Show search box |
| `showSelectAll` | boolean | `true` | Show "Select All" checkbox |
| `showPinning` | boolean | `true` | Show pin buttons |
| `showReorder` | boolean | `true` | Show reorder buttons |

**Features:**

- Toggle column visibility (checkboxes)
- Search columns by name
- Pin columns left/right
- Reorder columns (up/down buttons)
- Select All / Deselect All

**Note:** Drag-and-drop reordering is not implemented (requires mouse event handling). Use up/down buttons instead.

---

### Master-Detail

Expandable rows with nested grids.

**Usage:**

```svelte
<script>
  import type { GridApi, ColDef } from 'ag-grid-community';
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';

  let gridApi: GridApi | null = null;
  let expandedRowId: string | null = null;

  const masterData = [
    {
      id: '1',
      name: 'John Smith',
      tasks: [
        { id: 't1', title: 'Task 1', status: 'completed' },
        { id: 't2', title: 'Task 2', status: 'in_progress' }
      ]
    }
  ];

  const masterColumns: ColDef[] = [
    {
      field: '__expand',
      headerName: '',
      width: 50,
      pinned: 'left',
      sortable: false,
      filter: false,
      cellRenderer: (params: any) => {
        const hasDetails = params.data?.tasks?.length > 0;
        if (!hasDetails) return '';
        const isExpanded = expandedRowId === params.data.id;
        return `<button class="expand-button" data-row-id="${params.data.id}"
          style="width: 32px; height: 32px; border: none; background: transparent; cursor: pointer;
          display: flex; align-items: center; justify-content: center; border-radius: 4px;
          transition: background 0.15s ease; font-size: 12px; color: #6B7280;">
          <span style="transform: rotate(${isExpanded ? '90deg' : '0deg'});
            transition: transform 0.2s ease; display: block;">▶</span>
        </button>`;
      }
    },
    { field: 'name', headerName: 'Employee' }
  ];

  const detailColumns: ColDef[] = [
    { field: 'title', headerName: 'Task' },
    { field: 'status', headerName: 'Status' }
  ];

  function onRowClicked(event: any) {
    const target = event.event?.target as HTMLElement | null;
    const expandButton = target?.closest('.expand-button') as HTMLButtonElement | null;

    if (expandButton) {
      const rowId = expandButton.getAttribute('data-row-id');
      expandedRowId = expandedRowId === rowId ? null : rowId;
      gridApi?.refreshCells({ columns: ['__expand'], force: true });
    }
  }

  $: expandedRowData = masterData.find(e => e.id === expandedRowId);
  $: detailData = expandedRowData?.tasks || [];
</script>

<div class="master-grid" style="height: {expandedRowId ? '60%' : '100%'};">
  <WebUIGrid
    gridId="master"
    rowData={masterData}
    columnDefs={masterColumns}
    height="100%"
    on:gridReady={(e) => gridApi = e.detail.api}
    on:rowClicked={onRowClicked}
  />
</div>

{#if expandedRowId && expandedRowData}
  <div class="detail-panel">
    <h3>Tasks for {expandedRowData.name}</h3>
    <WebUIGrid
      gridId="detail"
      rowData={detailData}
      columnDefs={detailColumns}
      height="200px"
    />
  </div>
{/if}
```

**Key Points:**

1. **Expand Column**: Custom renderer with button that rotates on expand
2. **Row Click Handler**: Detects expand button clicks and toggles `expandedRowId`
3. **Cell Refresh**: Calls `refreshCells()` to update expand icon rotation
4. **Detail Panel**: Conditional Svelte block (`{#if expandedRowId}`)
5. **Height Animation**: Master grid shrinks to 60% when detail is shown

**CSS for Expand Button:**

```css
:global(.expand-button:hover) {
  background: #F3F4F6 !important;
}
```

---

### Excel Export

Export grid data to .xlsx with styling.

**Usage:**

```svelte
<script>
  import { exportToExcel, type ExcelExportOptions } from '$lib/components/common/grid';
  import type { GridApi } from 'ag-grid-community';

  let gridApi: GridApi | null = null;

  async function handleExportExcel() {
    if (!gridApi) return;

    try {
      await exportToExcel(gridApi, {
        fileName: 'employees.xlsx',
        sheetName: 'Employees',
        includeHeaders: true,
        autoWidth: true,
        styleHeaders: true,
        headerBgColor: '#D97706',  // Claude orange
        headerFontColor: '#FFFFFF',
        includeFilters: true
      });
    } catch (error) {
      alert('Excel export failed: ' + error);
    }
  }
</script>

<button on:click={handleExportExcel}>
  📊 Export to Excel
</button>
```

**Options:**

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `fileName` | string | `'export.xlsx'` | File name |
| `sheetName` | string | `'Sheet1'` | Sheet name |
| `includeHeaders` | boolean | `true` | Include column headers |
| `autoWidth` | boolean | `true` | Auto-size columns |
| `styleHeaders` | boolean | `true` | Apply header styling |
| `headerBgColor` | string | `'#D97706'` | Header background color |
| `headerFontColor` | string | `'#FFFFFF'` | Header text color |
| `includeFilters` | boolean | `false` | Include filter dropdowns |

**Features:**

- Uses **SheetJS (xlsx)** library
- Supports large datasets (10,000+ rows)
- Custom styling (colors, fonts, borders)
- Auto-width columns
- Filter dropdowns (optional)
- Works in all browsers

**Dependencies:**

```bash
npm install xlsx
```

Already included in Open WebUI.

---

## API Reference

### Cell Renderer Functions

All renderers follow this signature:

```typescript
function Renderer(params: ICellRendererParams & CustomParams): string | HTMLElement
```

Where:
- `params.value` - Cell value
- `params.data` - Row data
- `params.node` - Row node
- `params.colDef` - Column definition
- `params.api` - Grid API

**Return value:**
- HTML string: `"<div>...</div>"`
- HTMLElement: `document.createElement('div')`

---

### Column Utilities

#### `createRowNumberColumnJS()`

```typescript
function createRowNumberColumnJS(): ColDef
```

Returns a column definition for row numbers.

**Output:**

```typescript
{
  headerName: '#',
  width: 60,
  pinned: 'left',
  sortable: false,
  filter: false,
  suppressMenu: true,
  valueGetter: (params: any) => (params.node?.rowIndex ?? 0) + 1,
  cellStyle: { textAlign: 'center', color: '#9CA3AF' }
}
```

---

#### `createCheckboxColumnJS()`

```typescript
function createCheckboxColumnJS(): ColDef
```

Returns a column definition for checkbox selection.

**Output:**

```typescript
{
  headerName: '',
  width: 50,
  pinned: 'left',
  checkboxSelection: true,
  headerCheckboxSelection: true,
  sortable: false,
  filter: false,
  suppressMenu: true
}
```

---

#### `createActionsColumnJS(config)`

```typescript
function createActionsColumnJS(config: ActionsRendererParams): ColDef
```

Returns a column definition for action buttons.

**Config:**

```typescript
interface ActionsRendererParams {
  buttons: ActionButton[];
}

interface ActionButton {
  icon: string;
  tooltip?: string;
  variant?: 'default' | 'danger';
  onClick?: (data: any) => void;
  confirm?: boolean;
  confirmMessage?: string;
}
```

**Output:**

```typescript
{
  headerName: 'Actions',
  width: 120,
  pinned: 'right',
  sortable: false,
  filter: false,
  suppressMenu: true,
  cellRenderer: ActionsRenderer,
  cellRendererParams: config
}
```

---

### Export Utilities

#### `exportToExcel(gridApi, options)`

```typescript
async function exportToExcel(
  gridApi: GridApi,
  options?: ExcelExportOptions
): Promise<void>
```

Exports grid data to .xlsx file.

**Options:**

```typescript
interface ExcelExportOptions {
  fileName?: string;
  sheetName?: string;
  includeHeaders?: boolean;
  autoWidth?: boolean;
  styleHeaders?: boolean;
  headerBgColor?: string;
  headerFontColor?: string;
  includeFilters?: boolean;
}
```

**Example:**

```typescript
await exportToExcel(gridApi, {
  fileName: 'report.xlsx',
  sheetName: 'Sales Data',
  headerBgColor: '#D97706',
  includeFilters: true
});
```

---

## Examples

### Example 1: Basic Grid with Custom Renderers

```svelte
<script lang="ts">
  import type { GridApi, ColDef } from 'ag-grid-community';
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
  import {
    AvatarRenderer,
    BadgeRenderer,
    ProgressRenderer,
    createRowNumberColumnJS,
    createCheckboxColumnJS
  } from '$lib/components/common/grid';

  let gridApi: GridApi | null = null;

  const employees = [
    {
      id: 1,
      name: 'John Doe',
      email: 'john@example.com',
      status: 'active',
      progress: 85
    }
  ];

  const columns: ColDef[] = [
    createRowNumberColumnJS(),
    createCheckboxColumnJS(),
    {
      field: 'name',
      cellRenderer: AvatarRenderer,
      cellRendererParams: { nameField: 'name', emailField: 'email', showEmail: true }
    },
    {
      field: 'status',
      cellRenderer: BadgeRenderer,
      cellRendererParams: { colorMap: { active: 'success', inactive: 'error' } }
    },
    {
      field: 'progress',
      cellRenderer: ProgressRenderer,
      cellRendererParams: { type: 'bar', showValue: true }
    }
  ];
</script>

<WebUIGrid
  gridId="employees"
  rowData={employees}
  columnDefs={columns}
  rowSelection="multiple"
  height="400px"
  on:gridReady={(e) => gridApi = e.detail.api}
/>
```

---

### Example 2: Grid with Quick Filter and Pagination

```svelte
<script lang="ts">
  import type { GridApi, ColDef } from 'ag-grid-community';
  import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
  import { QuickFilter, Pagination, StatusBar } from '$lib/components/common/grid';

  let gridApi: GridApi | null = null;
  const rowData = [...]; // Your data

  const columns: ColDef[] = [...];
</script>

<div class="grid-container">
  <!-- Search -->
  <QuickFilter {gridApi} placeholder="Search..." />

  <!-- Grid -->
  <WebUIGrid
    gridId="my-grid"
    {rowData}
    columnDefs={columns}
    height="500px"
    on:gridReady={(e) => gridApi = e.detail.api}
  />

  <!-- Status Bar -->
  <StatusBar {gridApi} />

  <!-- Pagination -->
  <Pagination {gridApi} defaultPageSize={10} />
</div>
```

---

### Example 3: Master-Detail Grid

See [Master-Detail](#master-detail) section above for complete example.

---

### Example 4: Context Menu

See [Context Menu](#context-menu) section above for complete example.

---

### Example 5: Excel Export

See [Excel Export](#excel-export) section above for complete example.

---

## Migration from AG Grid Enterprise

If you're currently using AG Grid Enterprise and want to migrate to this free library:

### Feature Mapping

| AG Grid Enterprise | This Library | Notes |
|--------------------|--------------|-------|
| `agAnimateShowChangeCellRenderer` | `ProgressRenderer` | Similar functionality |
| `agGroupCellRenderer` | Not supported | Use custom renderer |
| `agSparklineCellRenderer` | Not supported | Consider Chart.js |
| **Master Detail** | `MasterDetailGrid` | Fully implemented |
| **Set Filter** | `agSetColumnFilter` | Built-in in Community |
| **Tool Panel** | `ColumnsPanel` | Fully implemented |
| **Context Menu** | `ContextMenu` | Fully implemented |
| **Excel Export** | `exportToExcel()` | Via SheetJS |
| **Status Bar** | `StatusBar` | Fully implemented |

### Migration Steps

1. **Remove AG Grid Enterprise dependency:**

```bash
npm uninstall ag-grid-enterprise
```

2. **Update imports:**

```typescript
// OLD (Enterprise)
import 'ag-grid-enterprise';
import { LicenseManager } from 'ag-grid-enterprise';

// NEW (Community + Custom)
import {
  AvatarRenderer,
  BadgeRenderer,
  exportToExcel
} from '$lib/components/common/grid';
```

3. **Replace Enterprise features:**

```typescript
// OLD (Enterprise Master-Detail)
const gridOptions = {
  masterDetail: true,
  detailCellRendererParams: {...}
};

// NEW (Custom Master-Detail)
// See Master-Detail section for implementation
```

4. **Update cell renderers:**

```typescript
// OLD (Enterprise)
cellRenderer: 'agAnimateShowChangeCellRenderer'

// NEW (Custom)
cellRenderer: ProgressRenderer,
cellRendererParams: { type: 'bar', showValue: true }
```

5. **Update Set Filter:**

```typescript
// OLD (Enterprise)
filter: 'agSetColumnFilter'

// NEW (Community - now built-in!)
filter: 'agSetColumnFilter',
filterParams: {
  values: ['Option1', 'Option2'],
  buttons: ['apply', 'reset']
}
```

---

## Troubleshooting

### Issue: Cell renderers not displaying

**Cause:** Using Svelte components instead of JS functions.

**Solution:** Use pure JS renderers from `cellRenderers.ts`:

```typescript
// ❌ WRONG
import BadgeRenderer from './BadgeRenderer.svelte';

// ✅ CORRECT
import { BadgeRenderer } from '$lib/components/common/grid';
```

---

### Issue: Set Filter not working

**Cause:** Using custom Svelte SetFilter component.

**Solution:** Use AG Grid Community's built-in `agSetColumnFilter`:

```typescript
// ❌ WRONG
import { SetFilter } from '$lib/components/common/grid';
filter: SetFilter

// ✅ CORRECT
filter: 'agSetColumnFilter',
filterParams: { values: [...], buttons: ['apply', 'reset'] }
```

---

### Issue: Quick Filter not filtering

**Cause:** `gridApi` is `null` or not passed correctly.

**Solution:** Ensure `gridApi` is set in `onGridReady`:

```svelte
<script>
  let gridApi: GridApi | null = null;

  function onGridReady(params: any) {
    gridApi = params.api; // ✅ Set gridApi here
  }
</script>

<QuickFilter {gridApi} />

<WebUIGrid on:gridReady={onGridReady} />
```

---

### Issue: Expand button not clickable

**Cause:** Event handling issue with nested elements.

**Solution:** Use `.closest('.expand-button')` to detect clicks:

```typescript
function onRowClicked(event: any) {
  const target = event.event?.target as HTMLElement | null;
  const expandButton = target?.closest('.expand-button') as HTMLButtonElement | null;

  if (expandButton) {
    // Handle expand logic
  }
}
```

---

### Issue: Excel export fails with error

**Cause:** Missing `xlsx` dependency.

**Solution:** Install SheetJS:

```bash
npm install xlsx
```

Already included in Open WebUI.

---

### Issue: Dark mode not working

**Cause:** Missing dark mode class on grid container.

**Solution:** Use conditional class based on `isDarkMode`:

```svelte
<script>
  let isDarkMode = document.documentElement.classList.contains('dark');
</script>

<div class="ag-theme-quartz {isDarkMode ? 'ag-theme-quartz-dark' : ''}">
  <WebUIGrid ... />
</div>
```

---

## Best Practices

### 1. Always use TypeScript

```typescript
// ✅ GOOD
const columns: ColDef[] = [
  {
    field: 'name',
    headerName: 'Employee',
    cellRenderer: AvatarRenderer,
    cellRendererParams: {
      nameField: 'name',
      showEmail: true
    }
  }
];

// ❌ BAD
const columns = [
  {
    field: 'name',
    cellRenderer: AvatarRenderer,
    cellRendererParams: {
      nameField: 'name'
    }
  }
];
```

---

### 2. Use pure JS renderers (not Svelte components)

```typescript
// ✅ GOOD - Returns HTML string
export function BadgeRenderer(params: ICellRendererParams): string {
  return `<span class="badge">${params.value}</span>`;
}

// ❌ BAD - Svelte component inside grid (causes issues)
<Badge value={params.value} />
```

---

### 3. Always check gridApi before using

```typescript
// ✅ GOOD
function handleExport() {
  if (!gridApi) {
    console.error('Grid API not ready');
    return;
  }
  gridApi.exportDataAsCsv();
}

// ❌ BAD
function handleExport() {
  gridApi.exportDataAsCsv(); // May crash if gridApi is null
}
```

---

### 4. Use reactive statements for dynamic data

```svelte
<script>
  let expandedRowId: string | null = null;
  let employeeData = [...];

  // ✅ GOOD - Reactive
  $: expandedRowData = employeeData.find(e => e.id === expandedRowId);
  $: detailData = expandedRowData?.tasks || [];

  // ❌ BAD - Not reactive
  let expandedRowData = employeeData.find(e => e.id === expandedRowId);
</script>
```

---

### 5. Use debounce for search/filter inputs

```typescript
// ✅ GOOD - Debounced (300ms)
<QuickFilter debounceMs={300} />

// ❌ BAD - No debounce (fires on every keystroke)
<QuickFilter debounceMs={0} />
```

---

### 6. Pin important columns to left

```typescript
// ✅ GOOD
{
  field: 'name',
  headerName: 'Employee',
  pinned: 'left',  // Always visible when scrolling
  cellRenderer: AvatarRenderer
}
```

---

### 7. Use row height appropriate for content

```typescript
// ✅ GOOD - Avatar renderer needs more space
rowHeight={42}  // For avatar (36px) + padding

// ❌ BAD - Too small for avatar
rowHeight={28}  // Avatar will be cut off
```

---

### 8. Enable inline editing only when needed

```typescript
// ✅ GOOD - Toggle edit mode
let editMode = false;

function toggleEditMode() {
  editMode = !editMode;
  gridApi?.getColumns()?.forEach(col => {
    if (col.getColDef().field === 'name') {
      col.getColDef().editable = editMode;
    }
  });
}

// ❌ BAD - Always editable (accidental edits)
defaultColDef: { editable: true }
```

---

### 9. Use color mapping for semantic colors

```typescript
// ✅ GOOD - Clear semantic mapping
cellRendererParams: {
  colorMap: {
    active: 'success',
    inactive: 'error',
    pending: 'warning'
  }
}

// ❌ BAD - Hard-coded colors
cellRendererParams: {
  colorMap: {
    active: '#10B981',
    inactive: '#EF4444'
  }
}
```

---

### 10. Always provide row IDs for state persistence

```typescript
// ✅ GOOD
gridOptions={{
  getRowId: (params) => params.data.id
}}

// ❌ BAD - Uses row index (breaks on sort/filter)
gridOptions={{}}
```

---

## Additional Resources

### Demo Page

Visit the live demo: **http://192.168.1.247:7900/admin/grid-demo**

### Source Code

```
/u01/apps/n9/sources/webui-source/src/
├── lib/components/common/grid/
│   ├── renderers/cellRenderers.ts
│   ├── features/
│   ├── filters/
│   ├── themes/
│   └── utils/
└── routes/(app)/admin/grid-demo/+page.svelte
```

### AG Grid Documentation

- **AG Grid Community Docs:** https://www.ag-grid.com/javascript-data-grid/
- **AG Grid API Reference:** https://www.ag-grid.com/javascript-data-grid/grid-api/
- **AG Grid Column Definitions:** https://www.ag-grid.com/javascript-data-grid/column-definitions/

### Related Libraries

- **SheetJS (xlsx):** https://docs.sheetjs.com/
- **Svelte:** https://svelte.dev/docs
- **TypeScript:** https://www.typescriptlang.org/docs/

---

## License

This library is **MIT licensed** (same as AG Grid Community).

**AG Grid Community:** MIT License
**Custom Components:** MIT License
**SheetJS (xlsx):** Apache-2.0 License

---

## Support

For questions or issues:

1. Check this guide's [Troubleshooting](#troubleshooting) section
2. View live demo at http://192.168.1.247:7900/admin/grid-demo
3. Check AG Grid Community docs at https://www.ag-grid.com/

---

**Last Updated:** 2025-12-15
**Version:** 1.0.0
**Author:** HBC AI Team
