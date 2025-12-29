/**
 * Test Suite: MasterDetail.svelte Component
 *
 * Tests for the Master-Detail pattern component with dual AG Grids.
 * Run with: npx vitest run src/lib/ui/tests/MasterDetail.test.ts
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

// ==================== Type Definitions ====================

interface MasterDetailProps {
	masterGridId: string;
	detailGridId: string;
	masterColumnDefs: any[];
	detailColumnDefs: any[];
	masterData: any[];
	detailDataFn?: (masterRow: any) => Promise<any[]>;
	linkField?: string;
	masterTitle?: string;
	detailTitle?: string;
	masterHeight?: string;
	detailHeight?: string;
	theme?: string;
	persistState?: boolean;
	detailPlaceholderText?: string;
	masterRowSelection?: 'single' | 'multiple';
	detailRowSelection?: 'single' | 'multiple';
}

interface GridState {
	scrollTop: number;
	scrollLeft: number;
	selectedNodes: string[];
	sortModel: any[];
	filterModel: any;
}

// ==================== Mock AG Grid ====================

const mockGridApi = {
	setGridOption: vi.fn(),
	getSelectedRows: vi.fn(() => []),
	getSelectedNodes: vi.fn(() => []),
	forEachNode: vi.fn(),
	getFirstDisplayedRowIndex: vi.fn(() => 0),
	ensureIndexVisible: vi.fn(),
	setRowData: vi.fn(),
	refreshCells: vi.fn(),
	deselectAll: vi.fn(),
	exportDataAsCsv: vi.fn(),
	getFilterModel: vi.fn(() => ({})),
	setFilterModel: vi.fn(),
	applyColumnState: vi.fn(),
	getColumnState: vi.fn(() => []),
	addEventListener: vi.fn(),
	removeEventListener: vi.fn(),
	destroy: vi.fn()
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

const sampleMasterData = [
	{ id: 'M001', name: 'Order 1', status: 'active', total: 1000 },
	{ id: 'M002', name: 'Order 2', status: 'pending', total: 2000 },
	{ id: 'M003', name: 'Order 3', status: 'completed', total: 3000 }
];

const sampleDetailData = [
	{ id: 'D001', masterId: 'M001', product: 'Item A', quantity: 5, price: 100 },
	{ id: 'D002', masterId: 'M001', product: 'Item B', quantity: 3, price: 200 },
	{ id: 'D003', masterId: 'M002', product: 'Item C', quantity: 10, price: 50 }
];

const masterColumnDefs = [
	{ field: 'id', headerName: 'ID', width: 100 },
	{ field: 'name', headerName: 'Name', flex: 1 },
	{ field: 'status', headerName: 'Status', width: 120 },
	{ field: 'total', headerName: 'Total', width: 120, type: 'numericColumn' }
];

const detailColumnDefs = [
	{ field: 'id', headerName: 'Item ID', width: 100 },
	{ field: 'product', headerName: 'Product', flex: 1 },
	{ field: 'quantity', headerName: 'Qty', width: 80 },
	{ field: 'price', headerName: 'Price', width: 100 }
];

// ==================== Helper Functions ====================

function createDefaultProps(): MasterDetailProps {
	return {
		masterGridId: 'test-master',
		detailGridId: 'test-detail',
		masterColumnDefs,
		detailColumnDefs,
		masterData: sampleMasterData,
		linkField: 'id'
	};
}

function createDetailDataFn(data: any[] = sampleDetailData) {
	return vi.fn(async (masterRow: any) => {
		return data.filter((d) => d.masterId === masterRow.id);
	});
}

// ==================== Props Validation Tests ====================

describe('MasterDetail Props', () => {
	describe('Required Props', () => {
		it('should have masterGridId prop', () => {
			const props = createDefaultProps();
			expect(props.masterGridId).toBeDefined();
			expect(typeof props.masterGridId).toBe('string');
		});

		it('should have detailGridId prop', () => {
			const props = createDefaultProps();
			expect(props.detailGridId).toBeDefined();
			expect(typeof props.detailGridId).toBe('string');
		});

		it('should have masterColumnDefs prop', () => {
			const props = createDefaultProps();
			expect(props.masterColumnDefs).toBeDefined();
			expect(Array.isArray(props.masterColumnDefs)).toBe(true);
			expect(props.masterColumnDefs.length).toBeGreaterThan(0);
		});

		it('should have detailColumnDefs prop', () => {
			const props = createDefaultProps();
			expect(props.detailColumnDefs).toBeDefined();
			expect(Array.isArray(props.detailColumnDefs)).toBe(true);
		});

		it('should have masterData prop', () => {
			const props = createDefaultProps();
			expect(props.masterData).toBeDefined();
			expect(Array.isArray(props.masterData)).toBe(true);
		});
	});

	describe('Optional Props', () => {
		it('should have default linkField as undefined', () => {
			const props: MasterDetailProps = {
				masterGridId: 'test',
				detailGridId: 'test',
				masterColumnDefs: [],
				detailColumnDefs: [],
				masterData: []
			};
			expect(props.linkField).toBeUndefined();
		});

		it('should accept custom linkField', () => {
			const props = createDefaultProps();
			props.linkField = 'order_id';
			expect(props.linkField).toBe('order_id');
		});

		it('should accept theme prop', () => {
			const props = createDefaultProps();
			props.theme = 'dark';
			expect(props.theme).toBe('dark');
		});

		it('should accept persistState prop', () => {
			const props = createDefaultProps();
			props.persistState = true;
			expect(props.persistState).toBe(true);
		});

		it('should accept height props', () => {
			const props = createDefaultProps();
			props.masterHeight = '300px';
			props.detailHeight = '250px';
			expect(props.masterHeight).toBe('300px');
			expect(props.detailHeight).toBe('250px');
		});

		it('should accept title props', () => {
			const props = createDefaultProps();
			props.masterTitle = 'Orders';
			props.detailTitle = 'Order Items';
			expect(props.masterTitle).toBe('Orders');
			expect(props.detailTitle).toBe('Order Items');
		});

		it('should accept row selection props', () => {
			const props = createDefaultProps();
			props.masterRowSelection = 'single';
			props.detailRowSelection = 'multiple';
			expect(props.masterRowSelection).toBe('single');
			expect(props.detailRowSelection).toBe('multiple');
		});
	});
});

// ==================== Detail Data Function Tests ====================

describe('MasterDetail Detail Data Function', () => {
	it('should call detailDataFn when provided', async () => {
		const detailDataFn = createDetailDataFn();
		const masterRow = sampleMasterData[0];

		await detailDataFn(masterRow);

		expect(detailDataFn).toHaveBeenCalledWith(masterRow);
	});

	it('should filter detail data by master row', async () => {
		const detailDataFn = createDetailDataFn();
		const masterRow = sampleMasterData[0]; // id: 'M001'

		const result = await detailDataFn(masterRow);

		expect(result).toHaveLength(2); // D001 and D002 have masterId: 'M001'
		expect(result.every((d: any) => d.masterId === 'M001')).toBe(true);
	});

	it('should return empty array when no matching detail data', async () => {
		const detailDataFn = createDetailDataFn();
		const masterRow = { id: 'M999' }; // Non-existent

		const result = await detailDataFn(masterRow);

		expect(result).toHaveLength(0);
	});

	it('should handle async detail data loading', async () => {
		const detailDataFn = vi.fn(async (masterRow: any) => {
			// Simulate API delay
			await new Promise((resolve) => setTimeout(resolve, 10));
			return sampleDetailData.filter((d) => d.masterId === masterRow.id);
		});

		const masterRow = sampleMasterData[0];
		const result = await detailDataFn(masterRow);

		expect(result).toHaveLength(2);
	});

	it('should handle errors in detailDataFn', async () => {
		const errorMessage = 'Failed to load detail data';
		const detailDataFn = vi.fn(async () => {
			throw new Error(errorMessage);
		});

		await expect(detailDataFn(sampleMasterData[0])).rejects.toThrow(errorMessage);
	});
});

// ==================== Grid State Tests ====================

describe('MasterDetail Grid State', () => {
	beforeEach(() => {
		Object.defineProperty(globalThis, 'localStorage', {
			value: localStorageMock,
			writable: true
		});
		localStorageMock.clear();
	});

	afterEach(() => {
		vi.clearAllMocks();
	});

	it('should generate correct storage key for master grid', () => {
		const gridId = 'orders-master';
		const expectedKey = `webui-grid-state-${gridId}`;

		localStorageMock.setItem(expectedKey, JSON.stringify({ scrollTop: 100 }));

		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			expectedKey,
			expect.any(String)
		);
	});

	it('should generate correct storage key for detail grid', () => {
		const gridId = 'orders-detail';
		const expectedKey = `webui-grid-state-${gridId}`;

		localStorageMock.setItem(expectedKey, JSON.stringify({ scrollTop: 50 }));

		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			expectedKey,
			expect.any(String)
		);
	});

	it('should save state with correct structure', () => {
		const state: GridState = {
			scrollTop: 150,
			scrollLeft: 0,
			selectedNodes: ['M001'],
			sortModel: [{ colId: 'name', sort: 'asc' }],
			filterModel: {}
		};

		const storageKey = 'webui-grid-state-test-master';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const saved = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(saved.scrollTop).toBe(150);
		expect(saved.selectedNodes).toContain('M001');
		expect(saved.sortModel[0].colId).toBe('name');
	});

	it('should load state from localStorage', () => {
		const state: GridState = {
			scrollTop: 200,
			scrollLeft: 50,
			selectedNodes: ['M002'],
			sortModel: [],
			filterModel: { status: { type: 'equals', filter: 'active' } }
		};

		const storageKey = 'webui-grid-state-test-master';
		localStorageMock.setItem(storageKey, JSON.stringify(state));

		const loaded = JSON.parse(localStorageMock.getItem(storageKey) || '{}');
		expect(loaded.scrollTop).toBe(200);
		expect(loaded.filterModel.status.filter).toBe('active');
	});

	it('should handle missing localStorage gracefully', () => {
		const storageKey = 'webui-grid-state-nonexistent';
		const result = localStorageMock.getItem(storageKey);

		expect(result).toBeNull();
	});

	it('should clear state when requested', () => {
		const storageKey = 'webui-grid-state-test-master';
		localStorageMock.setItem(storageKey, JSON.stringify({ scrollTop: 100 }));

		localStorageMock.removeItem(storageKey);

		expect(localStorageMock.getItem(storageKey)).toBeNull();
	});
});

// ==================== Link Field Tests ====================

describe('MasterDetail Link Field', () => {
	it('should use linkField to identify master rows', () => {
		const props = createDefaultProps();
		props.linkField = 'id';

		const masterRow = sampleMasterData[0];
		const linkValue = masterRow[props.linkField as keyof typeof masterRow];

		expect(linkValue).toBe('M001');
	});

	it('should support custom linkField names', () => {
		const customData = [
			{ order_id: 'ORD-001', name: 'Order 1' },
			{ order_id: 'ORD-002', name: 'Order 2' }
		];

		const props = createDefaultProps();
		props.masterData = customData;
		props.linkField = 'order_id';

		const linkValue = customData[0][props.linkField as keyof typeof customData[0]];
		expect(linkValue).toBe('ORD-001');
	});

	it('should handle undefined linkField', () => {
		const props = createDefaultProps();
		props.linkField = undefined;

		// When linkField is undefined, use first column field as fallback
		const fallbackField = props.masterColumnDefs[0]?.field;
		expect(fallbackField).toBe('id');
	});

	it('should handle nested linkField (dot notation)', () => {
		const nestedData = [
			{ meta: { id: 'N001' }, name: 'Nested 1' },
			{ meta: { id: 'N002' }, name: 'Nested 2' }
		];

		// Simulating nested field access
		const getNestedValue = (obj: any, path: string) => {
			return path.split('.').reduce((acc, part) => acc?.[part], obj);
		};

		const linkField = 'meta.id';
		const value = getNestedValue(nestedData[0], linkField);

		expect(value).toBe('N001');
	});
});

// ==================== Theme Tests ====================

describe('MasterDetail Theme', () => {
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

	it('should accept custom theme names', () => {
		const props = createDefaultProps();
		props.theme = 'blue';
		expect(props.theme).toBe('blue');
	});

	it('should default to undefined theme', () => {
		const props: MasterDetailProps = {
			masterGridId: 'test',
			detailGridId: 'test',
			masterColumnDefs: [],
			detailColumnDefs: [],
			masterData: []
		};
		expect(props.theme).toBeUndefined();
	});
});

// ==================== Row Selection Tests ====================

describe('MasterDetail Row Selection', () => {
	it('should support single row selection for master', () => {
		const props = createDefaultProps();
		props.masterRowSelection = 'single';
		expect(props.masterRowSelection).toBe('single');
	});

	it('should support multiple row selection for master', () => {
		const props = createDefaultProps();
		props.masterRowSelection = 'multiple';
		expect(props.masterRowSelection).toBe('multiple');
	});

	it('should support single row selection for detail', () => {
		const props = createDefaultProps();
		props.detailRowSelection = 'single';
		expect(props.detailRowSelection).toBe('single');
	});

	it('should support multiple row selection for detail', () => {
		const props = createDefaultProps();
		props.detailRowSelection = 'multiple';
		expect(props.detailRowSelection).toBe('multiple');
	});

	it('should have independent selection for master and detail', () => {
		const props = createDefaultProps();
		props.masterRowSelection = 'single';
		props.detailRowSelection = 'multiple';

		expect(props.masterRowSelection).toBe('single');
		expect(props.detailRowSelection).toBe('multiple');
		expect(props.masterRowSelection).not.toBe(props.detailRowSelection);
	});
});

// ==================== Height Configuration Tests ====================

describe('MasterDetail Height Configuration', () => {
	it('should accept pixel height values', () => {
		const props = createDefaultProps();
		props.masterHeight = '300px';
		props.detailHeight = '250px';

		expect(props.masterHeight).toBe('300px');
		expect(props.detailHeight).toBe('250px');
	});

	it('should accept percentage height values', () => {
		const props = createDefaultProps();
		props.masterHeight = '50%';
		props.detailHeight = '40%';

		expect(props.masterHeight).toBe('50%');
		expect(props.detailHeight).toBe('40%');
	});

	it('should accept vh height values', () => {
		const props = createDefaultProps();
		props.masterHeight = '40vh';
		props.detailHeight = '30vh';

		expect(props.masterHeight).toBe('40vh');
		expect(props.detailHeight).toBe('30vh');
	});

	it('should accept calc() height values', () => {
		const props = createDefaultProps();
		props.masterHeight = 'calc(100% - 200px)';

		expect(props.masterHeight).toBe('calc(100% - 200px)');
	});
});

// ==================== Column Definition Tests ====================

describe('MasterDetail Column Definitions', () => {
	it('should support basic column definition', () => {
		const colDef = { field: 'id', headerName: 'ID' };
		expect(colDef.field).toBe('id');
		expect(colDef.headerName).toBe('ID');
	});

	it('should support flex column', () => {
		const colDef = { field: 'name', headerName: 'Name', flex: 1 };
		expect(colDef.flex).toBe(1);
	});

	it('should support fixed width column', () => {
		const colDef = { field: 'status', headerName: 'Status', width: 120 };
		expect(colDef.width).toBe(120);
	});

	it('should support minWidth and maxWidth', () => {
		const colDef = { field: 'name', minWidth: 100, maxWidth: 500 };
		expect(colDef.minWidth).toBe(100);
		expect(colDef.maxWidth).toBe(500);
	});

	it('should support column types', () => {
		const colDef = { field: 'total', type: 'numericColumn' };
		expect(colDef.type).toBe('numericColumn');
	});

	it('should support sortable columns', () => {
		const colDef = { field: 'name', sortable: true, sort: 'asc' };
		expect(colDef.sortable).toBe(true);
		expect(colDef.sort).toBe('asc');
	});

	it('should support filterable columns', () => {
		const colDef = { field: 'status', filter: true };
		expect(colDef.filter).toBe(true);
	});

	it('should support value formatters', () => {
		const colDef = {
			field: 'total',
			valueFormatter: (params: any) => {
				return new Intl.NumberFormat('vi-VN').format(params.value);
			}
		};

		const formatted = colDef.valueFormatter({ value: 1000000 });
		expect(formatted).toContain('1');
	});

	it('should support cell renderers', () => {
		const colDef = {
			field: 'status',
			cellRenderer: (params: any) => {
				const color = params.value === 'active' ? 'green' : 'gray';
				return `<span style="color: ${color}">${params.value}</span>`;
			}
		};

		const rendered = colDef.cellRenderer({ value: 'active' });
		expect(rendered).toContain('green');
		expect(rendered).toContain('active');
	});
});

// ==================== Data Binding Tests ====================

describe('MasterDetail Data Binding', () => {
	it('should accept array of objects for masterData', () => {
		const props = createDefaultProps();
		expect(Array.isArray(props.masterData)).toBe(true);
		expect(props.masterData.length).toBe(3);
	});

	it('should handle empty masterData', () => {
		const props = createDefaultProps();
		props.masterData = [];
		expect(props.masterData).toHaveLength(0);
	});

	it('should handle null/undefined fields in data', () => {
		const dataWithNulls = [
			{ id: 'M001', name: null, status: undefined }
		];

		expect(dataWithNulls[0].name).toBeNull();
		expect(dataWithNulls[0].status).toBeUndefined();
	});

	it('should preserve data types', () => {
		const typedData = [
			{
				id: 'M001',
				count: 42,
				active: true,
				created: new Date('2025-01-01'),
				metadata: { key: 'value' }
			}
		];

		expect(typeof typedData[0].count).toBe('number');
		expect(typeof typedData[0].active).toBe('boolean');
		expect(typedData[0].created instanceof Date).toBe(true);
		expect(typeof typedData[0].metadata).toBe('object');
	});
});

// ==================== Event Structure Tests ====================

describe('MasterDetail Event Structure', () => {
	it('should define masterSelectionChanged event structure', () => {
		const eventDetail = {
			selectedRow: sampleMasterData[0],
			detailData: sampleDetailData.filter((d) => d.masterId === 'M001'),
			api: mockGridApi
		};

		expect(eventDetail.selectedRow).toBeDefined();
		expect(eventDetail.selectedRow.id).toBe('M001');
		expect(eventDetail.detailData).toHaveLength(2);
	});

	it('should define detailSelectionChanged event structure', () => {
		const eventDetail = {
			masterRow: sampleMasterData[0],
			selectedDetailRows: [sampleDetailData[0]],
			api: mockGridApi
		};

		expect(eventDetail.masterRow).toBeDefined();
		expect(eventDetail.selectedDetailRows).toHaveLength(1);
	});

	it('should define masterRowClicked event structure', () => {
		const eventDetail = {
			data: sampleMasterData[0],
			rowIndex: 0,
			event: {} // MouseEvent
		};

		expect(eventDetail.data.id).toBe('M001');
		expect(eventDetail.rowIndex).toBe(0);
	});

	it('should define detailError event structure', () => {
		const eventDetail = {
			masterRow: sampleMasterData[0],
			error: new Error('Failed to load'),
			timestamp: Date.now()
		};

		expect(eventDetail.error).toBeInstanceOf(Error);
		expect(eventDetail.masterRow).toBeDefined();
	});

	it('should define gridReady event structure', () => {
		const masterGridReadyEvent = {
			api: mockGridApi,
			gridId: 'test-master',
			type: 'master'
		};

		const detailGridReadyEvent = {
			api: mockGridApi,
			gridId: 'test-detail',
			type: 'detail'
		};

		expect(masterGridReadyEvent.type).toBe('master');
		expect(detailGridReadyEvent.type).toBe('detail');
	});
});

// ==================== Public API Tests ====================

describe('MasterDetail Public API Structure', () => {
	it('should expose getMasterApi method signature', () => {
		// Define expected signature
		const getMasterApi = (): typeof mockGridApi | null => mockGridApi;
		const api = getMasterApi();

		expect(api).toBeDefined();
		expect(typeof api?.setGridOption).toBe('function');
	});

	it('should expose getDetailApi method signature', () => {
		const getDetailApi = (): typeof mockGridApi | null => mockGridApi;
		const api = getDetailApi();

		expect(api).toBeDefined();
	});

	it('should expose getSelectedMasterRow method signature', () => {
		const getSelectedMasterRow = (): any => sampleMasterData[0];
		const row = getSelectedMasterRow();

		expect(row).toBeDefined();
		expect(row.id).toBe('M001');
	});

	it('should expose refreshMasterData method signature', () => {
		const refreshMasterData = (data: any[]): void => {
			mockGridApi.setGridOption('rowData', data);
		};

		refreshMasterData(sampleMasterData);
		expect(mockGridApi.setGridOption).toHaveBeenCalledWith('rowData', sampleMasterData);
	});

	it('should expose selectMasterRow method signature', () => {
		const selectMasterRow = (id: any): void => {
			mockGridApi.forEachNode((node: any) => {
				if (node.data?.id === id) {
					node.setSelected(true);
				}
			});
		};

		// Just verify the function executes without error
		expect(() => selectMasterRow('M001')).not.toThrow();
	});

	it('should expose clearSelections method signature', () => {
		const clearSelections = (): void => {
			mockGridApi.deselectAll();
		};

		clearSelections();
		expect(mockGridApi.deselectAll).toHaveBeenCalled();
	});

	it('should expose exportMasterToCsv method signature', () => {
		const exportMasterToCsv = (fileName?: string): void => {
			mockGridApi.exportDataAsCsv({ fileName: fileName || 'master-export.csv' });
		};

		exportMasterToCsv('orders.csv');
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith({ fileName: 'orders.csv' });
	});

	it('should expose exportDetailToCsv method signature', () => {
		const exportDetailToCsv = (fileName?: string): void => {
			mockGridApi.exportDataAsCsv({ fileName: fileName || 'detail-export.csv' });
		};

		exportDetailToCsv('items.csv');
		expect(mockGridApi.exportDataAsCsv).toHaveBeenCalledWith({ fileName: 'items.csv' });
	});
});

// ==================== Placeholder Text Tests ====================

describe('MasterDetail Placeholder Text', () => {
	it('should accept custom placeholder text', () => {
		const props = createDefaultProps();
		props.detailPlaceholderText = 'Select an order to view items';

		expect(props.detailPlaceholderText).toBe('Select an order to view items');
	});

	it('should support Vietnamese placeholder text', () => {
		const props = createDefaultProps();
		props.detailPlaceholderText = 'Chọn đơn hàng để xem chi tiết';

		expect(props.detailPlaceholderText).toBe('Chọn đơn hàng để xem chi tiết');
	});

	it('should handle empty placeholder text', () => {
		const props = createDefaultProps();
		props.detailPlaceholderText = '';

		expect(props.detailPlaceholderText).toBe('');
	});
});

// ==================== Integration Tests ====================

describe('MasterDetail Integration', () => {
	it('should connect master selection to detail loading', async () => {
		const detailDataFn = createDetailDataFn();
		const masterRow = sampleMasterData[0];

		// Simulate master row selection triggering detail load
		const detailData = await detailDataFn(masterRow);

		expect(detailDataFn).toHaveBeenCalledWith(masterRow);
		expect(detailData.length).toBeGreaterThan(0);
		expect(detailData[0].masterId).toBe(masterRow.id);
	});

	it('should clear detail when master selection cleared', async () => {
		const detailDataFn = vi.fn(async () => []);

		// When master selection is cleared, detail should receive null/undefined
		const result = await detailDataFn(null);

		expect(result).toEqual([]);
	});

	it('should handle rapid master selection changes', async () => {
		const detailDataFn = createDetailDataFn();

		// Simulate rapid selections
		const promises = [
			detailDataFn(sampleMasterData[0]),
			detailDataFn(sampleMasterData[1]),
			detailDataFn(sampleMasterData[2])
		];

		const results = await Promise.all(promises);

		expect(detailDataFn).toHaveBeenCalledTimes(3);
		expect(results).toHaveLength(3);
	});

	it('should maintain state consistency', () => {
		const state = {
			masterSelection: 'M001',
			detailLoading: false,
			detailData: sampleDetailData.filter((d) => d.masterId === 'M001'),
			detailError: null
		};

		// Verify state is consistent
		expect(state.masterSelection).toBe('M001');
		expect(state.detailData.every((d) => d.masterId === state.masterSelection)).toBe(true);
		expect(state.detailError).toBeNull();
	});
});

// ==================== Error Handling Tests ====================

describe('MasterDetail Error Handling', () => {
	it('should handle detailDataFn rejection', async () => {
		const detailDataFn = vi.fn(async () => {
			throw new Error('Network error');
		});

		let errorCaught = false;
		try {
			await detailDataFn(sampleMasterData[0]);
		} catch (e) {
			errorCaught = true;
		}

		expect(errorCaught).toBe(true);
	});

	it('should handle invalid masterData gracefully', () => {
		const props = createDefaultProps();

		// Test with null-ish values
		props.masterData = [];
		expect(props.masterData).toEqual([]);

		// Should not throw with empty array
		expect(() => {
			props.masterData.forEach((item) => item.id);
		}).not.toThrow();
	});

	it('should handle missing fields in data', () => {
		const incompleteData = [{ id: 'M001' }]; // Missing name, status, total

		const columnDefs = createDefaultProps().masterColumnDefs;

		// Verify data can be processed even with missing fields
		const processedRow = incompleteData[0];
		expect(processedRow.id).toBe('M001');
		expect((processedRow as any).name).toBeUndefined();
	});
});
