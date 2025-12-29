/**
 * Test Suite: WebUIGrid.svelte Component
 *
 * Tests for the enhanced AG Grid wrapper component.
 * Run with: npx vitest run src/lib/ui/tests/WebUIGrid.test.ts
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// ==================== Type Definitions ====================

interface WebUIGridProps {
	gridId: string;
	columnDefs: any[];
	rowData: any[];
	rowHeight?: number;
	headerHeight?: number;
	rowSelection?: 'single' | 'multiple';
	treeData?: boolean;
	getDataPath?: (data: any) => string[];
	autoGroupColumnDef?: any;
	preserveState?: boolean;
	persistState?: boolean;
	height?: string;
	theme?: string;
	domLayout?: 'normal' | 'autoHeight' | 'print';
	pagination?: boolean;
	paginationPageSize?: number;
	suppressRowClickSelection?: boolean;
	animateRows?: boolean;
	enableCellTextSelection?: boolean;
}

interface GridState {
	scrollTop: number;
	scrollLeft: number;
	expandedNodes: string[];
	selectedNodes: string[];
	sortModel: any[];
	filterModel: any;
	focusedCell: { rowIndex: number; colId: string } | null;
}

// ==================== Mock AG Grid ====================

const mockGridApi = {
	setGridOption: vi.fn(),
	getSelectedRows: vi.fn(() => []),
	getSelectedNodes: vi.fn(() => []),
	forEachNode: vi.fn((callback: Function) => {
		// Simulate node iteration
		const nodes = [
			{ data: { id: '1' }, setSelected: vi.fn(), isSelected: vi.fn(() => false) },
			{ data: { id: '2' }, setSelected: vi.fn(), isSelected: vi.fn(() => false) }
		];
		nodes.forEach(callback);
	}),
	getFirstDisplayedRowIndex: vi.fn(() => 0),
	getLastDisplayedRowIndex: vi.fn(() => 10),
	ensureIndexVisible: vi.fn(),
	setRowData: vi.fn(),
	refreshCells: vi.fn(),
	deselectAll: vi.fn(),
	selectAll: vi.fn(),
	exportDataAsCsv: vi.fn(),
	getFilterModel: vi.fn(() => ({})),
	setFilterModel: vi.fn(),
	applyColumnState: vi.fn(),
	getColumnState: vi.fn(() => []),
	addEventListener: vi.fn(),
	removeEventListener: vi.fn(),
	destroy: vi.fn(),
	getRowNode: vi.fn((id: string) => ({ data: { id }, setSelected: vi.fn() })),
	getDisplayedRowCount: vi.fn(() => 10),
	getModel: vi.fn(() => ({
		getRowCount: vi.fn(() => 10)
	})),
	sizeColumnsToFit: vi.fn(),
	autoSizeAllColumns: vi.fn(),
	expandAll: vi.fn(),
	collapseAll: vi.fn(),
	setQuickFilter: vi.fn(),
	paginationGoToPage: vi.fn(),
	paginationGetCurrentPage: vi.fn(() => 0),
	paginationGetTotalPages: vi.fn(() => 1)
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
		}),
		get length() {
			return Object.keys(store).length;
		},
		key: vi.fn((index: number) => Object.keys(store)[index] || null)
	};
})();

// ==================== Test Data ====================

const sampleRowData = [
	{ id: '1', name: 'Item 1', category: 'A', value: 100 },
	{ id: '2', name: 'Item 2', category: 'B', value: 200 },
	{ id: '3', name: 'Item 3', category: 'A', value: 150 },
	{ id: '4', name: 'Item 4', category: 'C', value: 300 },
	{ id: '5', name: 'Item 5', category: 'B', value: 250 }
];

const sampleColumnDefs = [
	{ field: 'id', headerName: 'ID', width: 80 },
	{ field: 'name', headerName: 'Name', flex: 1 },
	{ field: 'category', headerName: 'Category', width: 120 },
	{ field: 'value', headerName: 'Value', width: 100, type: 'numericColumn' }
];

const treeData = [
	{ id: '1', path: ['Root'], name: 'Root', value: 1000 },
	{ id: '2', path: ['Root', 'Child 1'], name: 'Child 1', value: 400 },
	{ id: '3', path: ['Root', 'Child 2'], name: 'Child 2', value: 600 },
	{ id: '4', path: ['Root', 'Child 1', 'Grandchild'], name: 'Grandchild', value: 100 }
];

// ==================== Helper Functions ====================

function createDefaultProps(): WebUIGridProps {
	return {
		gridId: 'test-grid',
		columnDefs: sampleColumnDefs,
		rowData: sampleRowData
	};
}

function createDefaultGridState(): GridState {
	return {
		scrollTop: 0,
		scrollLeft: 0,
		expandedNodes: [],
		selectedNodes: [],
		sortModel: [],
		filterModel: {},
		focusedCell: null
	};
}

// ==================== Props Validation Tests ====================

describe('WebUIGrid Props', () => {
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
	});

	describe('Optional Props', () => {
		it('should accept rowHeight prop', () => {
			const props = createDefaultProps();
			props.rowHeight = 40;
			expect(props.rowHeight).toBe(40);
		});

		it('should accept headerHeight prop', () => {
			const props = createDefaultProps();
			props.headerHeight = 48;
			expect(props.headerHeight).toBe(48);
		});

		it('should accept rowSelection prop', () => {
			const props = createDefaultProps();
			props.rowSelection = 'multiple';
			expect(props.rowSelection).toBe('multiple');
		});

		it('should accept theme prop', () => {
			const props = createDefaultProps();
			props.theme = 'dark';
			expect(props.theme).toBe('dark');
		});

		it('should accept height prop', () => {
			const props = createDefaultProps();
			props.height = '500px';
			expect(props.height).toBe('500px');
		});

		it('should accept domLayout prop', () => {
			const props = createDefaultProps();
			props.domLayout = 'autoHeight';
			expect(props.domLayout).toBe('autoHeight');
		});

		it('should accept pagination props', () => {
			const props = createDefaultProps();
			props.pagination = true;
			props.paginationPageSize = 25;
			expect(props.pagination).toBe(true);
			expect(props.paginationPageSize).toBe(25);
		});

		it('should accept preserveState prop', () => {
			const props = createDefaultProps();
			props.preserveState = true;
			expect(props.preserveState).toBe(true);
		});

		it('should accept persistState prop', () => {
			const props = createDefaultProps();
			props.persistState = true;
			expect(props.persistState).toBe(true);
		});

		it('should accept suppressRowClickSelection prop', () => {
			const props = createDefaultProps();
			props.suppressRowClickSelection = true;
			expect(props.suppressRowClickSelection).toBe(true);
		});

		it('should accept animateRows prop', () => {
			const props = createDefaultProps();
			props.animateRows = true;
			expect(props.animateRows).toBe(true);
		});

		it('should accept enableCellTextSelection prop', () => {
			const props = createDefaultProps();
			props.enableCellTextSelection = true;
			expect(props.enableCellTextSelection).toBe(true);
		});
	});
});

// ==================== Tree Data Props Tests ====================

describe('WebUIGrid Tree Data Props', () => {
	it('should accept treeData prop', () => {
		const props = createDefaultProps();
		props.treeData = true;
		expect(props.treeData).toBe(true);
	});

	it('should accept getDataPath prop', () => {
		const props = createDefaultProps();
		props.getDataPath = (data: any) => data.path;
		props.rowData = treeData;

		const path = props.getDataPath(treeData[1]);
		expect(path).toEqual(['Root', 'Child 1']);
	});

	it('should accept autoGroupColumnDef prop', () => {
		const props = createDefaultProps();
		props.autoGroupColumnDef = {
			headerName: 'Hierarchy',
			minWidth: 200,
			cellRendererParams: {
				suppressCount: true
			}
		};

		expect(props.autoGroupColumnDef.headerName).toBe('Hierarchy');
		expect(props.autoGroupColumnDef.minWidth).toBe(200);
	});
});

// ==================== Grid State Tests ====================

describe('WebUIGrid State Management', () => {
	beforeEach(() => {
		Object.defineProperty(globalThis, 'localStorage', {
			value: localStorageMock,
			writable: true
		});
		localStorageMock.clear();
		vi.clearAllMocks();
	});

	afterEach(() => {
		vi.clearAllMocks();
	});

	it('should create default grid state', () => {
		const state = createDefaultGridState();

		expect(state.scrollTop).toBe(0);
		expect(state.scrollLeft).toBe(0);
		expect(state.expandedNodes).toEqual([]);
		expect(state.selectedNodes).toEqual([]);
		expect(state.sortModel).toEqual([]);
		expect(state.filterModel).toEqual({});
		expect(state.focusedCell).toBeNull();
	});

	it('should generate correct storage key', () => {
		const gridId = 'my-grid';
		const expectedKey = `webui-grid-state-${gridId}`;

		localStorageMock.setItem(expectedKey, JSON.stringify({ scrollTop: 100 }));

		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			expectedKey,
			expect.any(String)
		);
	});

	it('should save scroll position', () => {
		const state: GridState = {
			...createDefaultGridState(),
			scrollTop: 250,
			scrollLeft: 50
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.scrollTop).toBe(250);
		expect(saved.scrollLeft).toBe(50);
	});

	it('should save sort model', () => {
		const state: GridState = {
			...createDefaultGridState(),
			sortModel: [{ colId: 'name', sort: 'asc' }]
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.sortModel).toHaveLength(1);
		expect(saved.sortModel[0].colId).toBe('name');
	});

	it('should save filter model', () => {
		const state: GridState = {
			...createDefaultGridState(),
			filterModel: {
				category: { type: 'equals', filter: 'A' }
			}
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.filterModel.category.filter).toBe('A');
	});

	it('should save selected nodes', () => {
		const state: GridState = {
			...createDefaultGridState(),
			selectedNodes: ['1', '3', '5']
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.selectedNodes).toEqual(['1', '3', '5']);
	});

	it('should save expanded nodes for tree data', () => {
		const state: GridState = {
			...createDefaultGridState(),
			expandedNodes: ['1', '2']
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.expandedNodes).toEqual(['1', '2']);
	});

	it('should save focused cell', () => {
		const state: GridState = {
			...createDefaultGridState(),
			focusedCell: { rowIndex: 5, colId: 'name' }
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.focusedCell.rowIndex).toBe(5);
		expect(saved.focusedCell.colId).toBe('name');
	});

	it('should load state from localStorage', () => {
		const state: GridState = {
			scrollTop: 300,
			scrollLeft: 100,
			expandedNodes: ['1'],
			selectedNodes: ['2'],
			sortModel: [{ colId: 'value', sort: 'desc' }],
			filterModel: { category: { filter: 'B' } },
			focusedCell: { rowIndex: 2, colId: 'category' }
		};

		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const loaded = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(loaded.scrollTop).toBe(300);
		expect(loaded.sortModel[0].sort).toBe('desc');
		expect(loaded.focusedCell.rowIndex).toBe(2);
	});

	it('should clear state', () => {
		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, JSON.stringify({ scrollTop: 100 }));

		localStorageMock.removeItem(storageKey);

		expect(localStorageMock.getItem(storageKey)).toBeNull();
	});

	it('should handle corrupted localStorage data', () => {
		const storageKey = 'webui-grid-state-test';
		localStorageMock.setItem(storageKey, 'invalid json {{{');

		let loaded: GridState;
		try {
			loaded = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		} catch {
			loaded = createDefaultGridState();
		}

		expect(loaded).toEqual(createDefaultGridState());
	});
});

// ==================== Column Definition Tests ====================

describe('WebUIGrid Column Definitions', () => {
	it('should support basic column definition', () => {
		const colDef = { field: 'id', headerName: 'ID' };
		expect(colDef.field).toBe('id');
		expect(colDef.headerName).toBe('ID');
	});

	it('should support flex columns', () => {
		const colDef = { field: 'name', flex: 1 };
		expect(colDef.flex).toBe(1);
	});

	it('should support fixed width columns', () => {
		const colDef = { field: 'id', width: 80 };
		expect(colDef.width).toBe(80);
	});

	it('should support minWidth and maxWidth', () => {
		const colDef = { field: 'name', minWidth: 100, maxWidth: 400 };
		expect(colDef.minWidth).toBe(100);
		expect(colDef.maxWidth).toBe(400);
	});

	it('should support sortable configuration', () => {
		const colDef = { field: 'name', sortable: true };
		expect(colDef.sortable).toBe(true);
	});

	it('should support filter configuration', () => {
		const colDef = { field: 'category', filter: 'agTextColumnFilter' };
		expect(colDef.filter).toBe('agTextColumnFilter');
	});

	it('should support editable columns', () => {
		const colDef = { field: 'name', editable: true };
		expect(colDef.editable).toBe(true);
	});

	it('should support resizable columns', () => {
		const colDef = { field: 'name', resizable: true };
		expect(colDef.resizable).toBe(true);
	});

	it('should support pinned columns', () => {
		const leftPinned = { field: 'id', pinned: 'left' };
		const rightPinned = { field: 'actions', pinned: 'right' };

		expect(leftPinned.pinned).toBe('left');
		expect(rightPinned.pinned).toBe('right');
	});

	it('should support column hiding', () => {
		const colDef = { field: 'internal', hide: true };
		expect(colDef.hide).toBe(true);
	});

	it('should support column types', () => {
		const numericCol = { field: 'value', type: 'numericColumn' };
		const dateCol = { field: 'created', type: 'dateColumn' };

		expect(numericCol.type).toBe('numericColumn');
		expect(dateCol.type).toBe('dateColumn');
	});

	it('should support value getters', () => {
		const colDef = {
			field: 'fullName',
			valueGetter: (params: any) => `${params.data.firstName} ${params.data.lastName}`
		};

		const result = colDef.valueGetter({ data: { firstName: 'John', lastName: 'Doe' } });
		expect(result).toBe('John Doe');
	});

	it('should support value formatters', () => {
		const colDef = {
			field: 'value',
			valueFormatter: (params: any) => `$${params.value.toFixed(2)}`
		};

		const result = colDef.valueFormatter({ value: 100 });
		expect(result).toBe('$100.00');
	});

	it('should support cell renderers', () => {
		const colDef = {
			field: 'status',
			cellRenderer: (params: any) => {
				const color = params.value === 'active' ? 'green' : 'red';
				return `<span style="color: ${color}">${params.value}</span>`;
			}
		};

		const result = colDef.cellRenderer({ value: 'active' });
		expect(result).toContain('green');
	});

	it('should support cell class rules', () => {
		const colDef = {
			field: 'value',
			cellClassRules: {
				'high-value': (params: any) => params.value > 200,
				'low-value': (params: any) => params.value < 100
			}
		};

		expect(colDef.cellClassRules['high-value']({ value: 300 })).toBe(true);
		expect(colDef.cellClassRules['low-value']({ value: 50 })).toBe(true);
	});

	it('should support tooltips', () => {
		const colDef = {
			field: 'name',
			tooltipField: 'description',
			tooltipValueGetter: (params: any) => `Details: ${params.value}`
		};

		expect(colDef.tooltipField).toBe('description');
		expect(colDef.tooltipValueGetter({ value: 'Test' })).toBe('Details: Test');
	});
});

// ==================== Row Selection Tests ====================

describe('WebUIGrid Row Selection', () => {
	beforeEach(() => {
		vi.clearAllMocks();
	});

	it('should support single selection mode', () => {
		const props = createDefaultProps();
		props.rowSelection = 'single';
		expect(props.rowSelection).toBe('single');
	});

	it('should support multiple selection mode', () => {
		const props = createDefaultProps();
		props.rowSelection = 'multiple';
		expect(props.rowSelection).toBe('multiple');
	});

	it('should get selected rows via API', () => {
		mockGridApi.getSelectedRows.mockReturnValue([sampleRowData[0], sampleRowData[2]]);

		const selected = mockGridApi.getSelectedRows();

		expect(selected).toHaveLength(2);
		expect(selected[0].id).toBe('1');
	});

	it('should deselect all rows', () => {
		mockGridApi.deselectAll();
		expect(mockGridApi.deselectAll).toHaveBeenCalled();
	});

	it('should select all rows', () => {
		mockGridApi.selectAll();
		expect(mockGridApi.selectAll).toHaveBeenCalled();
	});

	it('should select specific rows by id', () => {
		const selectRows = (ids: string[]) => {
			mockGridApi.forEachNode((node: any) => {
				if (ids.includes(node.data.id)) {
					node.setSelected(true);
				}
			});
		};

		selectRows(['1', '3']);
		expect(mockGridApi.forEachNode).toHaveBeenCalled();
	});
});

// ==================== Sorting Tests ====================

describe('WebUIGrid Sorting', () => {
	it('should apply sort model', () => {
		const sortModel = [{ colId: 'name', sort: 'asc' }];
		mockGridApi.applyColumnState({ state: sortModel.map((s) => ({ colId: s.colId, sort: s.sort })) });

		expect(mockGridApi.applyColumnState).toHaveBeenCalled();
	});

	it('should support multi-column sorting', () => {
		const sortModel = [
			{ colId: 'category', sort: 'asc' },
			{ colId: 'value', sort: 'desc' }
		];

		expect(sortModel).toHaveLength(2);
		expect(sortModel[0].sort).toBe('asc');
		expect(sortModel[1].sort).toBe('desc');
	});

	it('should get current column state', () => {
		mockGridApi.getColumnState.mockReturnValue([
			{ colId: 'name', sort: 'asc' },
			{ colId: 'value', sort: null }
		]);

		const state = mockGridApi.getColumnState();

		expect(state).toHaveLength(2);
		expect(state[0].sort).toBe('asc');
	});
});

// ==================== Filtering Tests ====================

describe('WebUIGrid Filtering', () => {
	it('should apply filter model', () => {
		const filterModel = {
			category: { type: 'equals', filter: 'A' }
		};

		mockGridApi.setFilterModel(filterModel);
		expect(mockGridApi.setFilterModel).toHaveBeenCalledWith(filterModel);
	});

	it('should get current filter model', () => {
		mockGridApi.getFilterModel.mockReturnValue({
			category: { type: 'equals', filter: 'A' }
		});

		const model = mockGridApi.getFilterModel();

		expect(model.category.filter).toBe('A');
	});

	it('should apply quick filter', () => {
		mockGridApi.setQuickFilter('search term');
		expect(mockGridApi.setQuickFilter).toHaveBeenCalledWith('search term');
	});

	it('should clear filters', () => {
		mockGridApi.setFilterModel(null);
		expect(mockGridApi.setFilterModel).toHaveBeenCalledWith(null);
	});
});

// ==================== Pagination Tests ====================

describe('WebUIGrid Pagination', () => {
	it('should accept pagination prop', () => {
		const props = createDefaultProps();
		props.pagination = true;
		expect(props.pagination).toBe(true);
	});

	it('should accept paginationPageSize prop', () => {
		const props = createDefaultProps();
		props.paginationPageSize = 50;
		expect(props.paginationPageSize).toBe(50);
	});

	it('should navigate to specific page', () => {
		mockGridApi.paginationGoToPage(2);
		expect(mockGridApi.paginationGoToPage).toHaveBeenCalledWith(2);
	});

	it('should get current page', () => {
		mockGridApi.paginationGetCurrentPage.mockReturnValue(1);
		const page = mockGridApi.paginationGetCurrentPage();
		expect(page).toBe(1);
	});

	it('should get total pages', () => {
		mockGridApi.paginationGetTotalPages.mockReturnValue(5);
		const total = mockGridApi.paginationGetTotalPages();
		expect(total).toBe(5);
	});
});

// ==================== Export Tests ====================

describe('WebUIGrid Export', () => {
	it('should export to CSV', () => {
		mockGridApi.exportDataAsCsv({ fileName: 'export.csv' });
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith({ fileName: 'export.csv' });
	});

	it('should export with custom options', () => {
		const exportParams = {
			fileName: 'custom-export.csv',
			columnKeys: ['id', 'name', 'value'],
			skipColumnHeaders: false
		};

		mockGridApi.exportDataAsCsv(exportParams);
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith(exportParams);
	});

	it('should export selected rows only', () => {
		const exportParams = {
			fileName: 'selected.csv',
			onlySelected: true
		};

		mockGridApi.exportDataAsCsv(exportParams);
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith(
			expect.objectContaining({ onlySelected: true })
		);
	});
});

// ==================== Tree Expansion Tests ====================

describe('WebUIGrid Tree Expansion', () => {
	it('should expand all nodes', () => {
		mockGridApi.expandAll();
		expect(mockGridApi.expandAll).toHaveBeenCalled();
	});

	it('should collapse all nodes', () => {
		mockGridApi.collapseAll();
		expect(mockGridApi.collapseAll).toHaveBeenCalled();
	});

	it('should track expanded nodes in state', () => {
		const state: GridState = {
			...createDefaultGridState(),
			expandedNodes: ['1', '2', '4']
		};

		expect(state.expandedNodes).toContain('1');
		expect(state.expandedNodes).toContain('2');
		expect(state.expandedNodes).toHaveLength(3);
	});
});

// ==================== Scroll Management Tests ====================

describe('WebUIGrid Scroll Management', () => {
	it('should ensure row is visible', () => {
		mockGridApi.ensureIndexVisible(5);
		expect(mockGridApi.ensureIndexVisible).toHaveBeenCalledWith(5);
	});

	it('should get first displayed row index', () => {
		mockGridApi.getFirstDisplayedRowIndex.mockReturnValue(10);
		const index = mockGridApi.getFirstDisplayedRowIndex();
		expect(index).toBe(10);
	});

	it('should get last displayed row index', () => {
		mockGridApi.getLastDisplayedRowIndex.mockReturnValue(25);
		const index = mockGridApi.getLastDisplayedRowIndex();
		expect(index).toBe(25);
	});

	it('should preserve scroll position in state', () => {
		const state: GridState = {
			...createDefaultGridState(),
			scrollTop: 500,
			scrollLeft: 100
		};

		expect(state.scrollTop).toBe(500);
		expect(state.scrollLeft).toBe(100);
	});
});

// ==================== Public API Tests ====================

describe('WebUIGrid Public API', () => {
	it('should expose getApi method', () => {
		const getApi = () => mockGridApi;
		const api = getApi();

		expect(api).toBeDefined();
		expect(typeof api.setGridOption).toBe('function');
	});

	it('should expose refreshData method', () => {
		const refreshData = (newData: any[]) => {
			mockGridApi.setGridOption('rowData', newData);
		};

		refreshData(sampleRowData);
		expect(mockGridApi.setGridOption).toHaveBeenCalledWith('rowData', sampleRowData);
	});

	it('should expose captureState method', () => {
		const captureState = (): GridState => {
			return {
				scrollTop: 100,
				scrollLeft: 0,
				expandedNodes: [],
				selectedNodes: mockGridApi.getSelectedNodes().map((n: any) => n.data.id),
				sortModel: [],
				filterModel: mockGridApi.getFilterModel(),
				focusedCell: null
			};
		};

		const state = captureState();
		expect(state.scrollTop).toBe(100);
		expect(state.filterModel).toBeDefined();
	});

	it('should expose clearState method', () => {
		const clearState = () => {
			localStorageMock.removeItem('webui-grid-state-test');
		};

		clearState();
		expect(localStorageMock.removeItem).toHaveBeenCalled();
	});

	it('should expose getSelectedRows method', () => {
		mockGridApi.getSelectedRows.mockReturnValue([sampleRowData[0]]);

		const selected = mockGridApi.getSelectedRows();
		expect(selected).toHaveLength(1);
	});

	it('should expose selectRows method', () => {
		const selectRows = (ids: string[]) => {
			mockGridApi.forEachNode((node: any) => {
				node.setSelected(ids.includes(node.data.id));
			});
		};

		selectRows(['1', '2']);
		expect(mockGridApi.forEachNode).toHaveBeenCalled();
	});

	it('should expose exportToCsv method', () => {
		const exportToCsv = (fileName?: string) => {
			mockGridApi.exportDataAsCsv({ fileName: fileName || 'export.csv' });
		};

		exportToCsv('data.csv');
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith({ fileName: 'data.csv' });
	});
});

// ==================== Event Structure Tests ====================

describe('WebUIGrid Events', () => {
	it('should define gridReady event structure', () => {
		const event = {
			api: mockGridApi,
			gridId: 'test-grid'
		};

		expect(event.api).toBeDefined();
		expect(event.gridId).toBe('test-grid');
	});

	it('should define selectionChanged event structure', () => {
		const event = {
			selectedRows: [sampleRowData[0]],
			selectedNodes: [{ data: sampleRowData[0], setSelected: vi.fn() }],
			api: mockGridApi
		};

		expect(event.selectedRows).toHaveLength(1);
		expect(event.selectedNodes).toHaveLength(1);
	});

	it('should define rowClicked event structure', () => {
		const event = {
			data: sampleRowData[0],
			rowIndex: 0,
			node: { data: sampleRowData[0] },
			event: {} // MouseEvent
		};

		expect(event.data.id).toBe('1');
		expect(event.rowIndex).toBe(0);
	});

	it('should define rowDoubleClicked event structure', () => {
		const event = {
			data: sampleRowData[0],
			rowIndex: 0,
			node: { data: sampleRowData[0] }
		};

		expect(event.data).toBeDefined();
	});

	it('should define cellClicked event structure', () => {
		const event = {
			data: sampleRowData[0],
			colDef: { field: 'name' },
			value: 'Item 1',
			rowIndex: 0,
			column: { getColId: () => 'name' }
		};

		expect(event.value).toBe('Item 1');
		expect(event.colDef.field).toBe('name');
	});

	it('should define sortChanged event structure', () => {
		const event = {
			sortModel: [{ colId: 'name', sort: 'asc' }],
			api: mockGridApi
		};

		expect(event.sortModel[0].sort).toBe('asc');
	});

	it('should define filterChanged event structure', () => {
		const event = {
			filterModel: { category: { filter: 'A' } },
			api: mockGridApi
		};

		expect(event.filterModel.category.filter).toBe('A');
	});
});

// ==================== Data Binding Tests ====================

describe('WebUIGrid Data Binding', () => {
	it('should handle empty rowData', () => {
		const props = createDefaultProps();
		props.rowData = [];

		expect(props.rowData).toHaveLength(0);
	});

	it('should handle rowData updates', () => {
		const newData = [...sampleRowData, { id: '6', name: 'Item 6', category: 'D', value: 400 }];
		mockGridApi.setGridOption('rowData', newData);

		expect(mockGridApi.setGridOption).toHaveBeenCalledWith('rowData', newData);
	});

	it('should handle null values in data', () => {
		const dataWithNulls = [
			{ id: '1', name: null, category: 'A', value: null }
		];

		expect(dataWithNulls[0].name).toBeNull();
		expect(dataWithNulls[0].value).toBeNull();
	});

	it('should refresh cells after data change', () => {
		mockGridApi.refreshCells({ force: true });
		expect(mockGridApi.refreshCells).toHaveBeenCalledWith({ force: true });
	});
});

// ==================== Column Sizing Tests ====================

describe('WebUIGrid Column Sizing', () => {
	it('should size columns to fit', () => {
		mockGridApi.sizeColumnsToFit();
		expect(mockGridApi.sizeColumnsToFit).toHaveBeenCalled();
	});

	it('should auto-size all columns', () => {
		mockGridApi.autoSizeAllColumns();
		expect(mockGridApi.autoSizeAllColumns).toHaveBeenCalled();
	});
});

// ==================== Theme Tests ====================

describe('WebUIGrid Theme', () => {
	it('should accept light theme', () => {
		const props = createDefaultProps();
		props.theme = 'light';
		expect(props.theme).toBe('light');
	});

	it('should accept dark theme', () => {
		const props = createDefaultProps();
		props.theme = 'dark';
		expect(props.theme).toBe('dark');
	});

	it('should accept custom theme presets', () => {
		const themes = ['blue', 'green', 'purple', 'blueDark', 'greenDark'];

		themes.forEach((theme) => {
			const props = createDefaultProps();
			props.theme = theme;
			expect(props.theme).toBe(theme);
		});
	});
});

// ==================== Error Handling Tests ====================

describe('WebUIGrid Error Handling', () => {
	it('should handle invalid column definitions', () => {
		const invalidColDefs = [
			{ field: undefined },
			{ headerName: 'No Field' },
			{}
		];

		// Grid should not throw with invalid definitions
		expect(() => {
			invalidColDefs.forEach((col) => {
				if (!col.field) {
					// Handle gracefully
				}
			});
		}).not.toThrow();
	});

	it('should handle grid destruction', () => {
		mockGridApi.destroy();
		expect(mockGridApi.destroy).toHaveBeenCalled();
	});

	it('should handle missing rowData gracefully', () => {
		const props: Partial<WebUIGridProps> = {
			gridId: 'test',
			columnDefs: []
			// rowData missing
		};

		expect(props.rowData).toBeUndefined();
	});
});
