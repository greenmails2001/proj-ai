/**
 * Test Suite: state-manager.ts
 *
 * Comprehensive tests for grid state management functions.
 * Run with: npx vitest run src/lib/ui/tests/state-manager.test.ts
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import {
	createDefaultGridState,
	getStorageKey,
	saveStateToStorage,
	loadStateFromStorage,
	clearStateFromStorage,
	clearAllStates,
	createDefaultTreeState,
	saveTreeState,
	loadTreeState,
	createDebouncedSave,
	clearDebounceTimer,
	mergeGridStates,
	areStatesEqual,
	// Scroll preservation functions (NEW)
	captureScrollPosition,
	restoreScrollPosition,
	withScrollPreservation,
	createScrollPreservingOps,
	scrollToRow,
	isRowVisible,
	ensureRowVisible
} from '../utils/state-manager';
import type { GridState } from '../core/types';

// Mock localStorage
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
		key: vi.fn((index: number) => Object.keys(store)[index] || null),
		// For testing purposes
		_getStore: () => store,
		_setStore: (newStore: Record<string, string>) => {
			store = newStore;
		}
	};
})();

// Replace global localStorage
Object.defineProperty(global, 'localStorage', { value: localStorageMock });

// Mock requestAnimationFrame
global.requestAnimationFrame = vi.fn((callback: FrameRequestCallback) => {
	return setTimeout(() => callback(Date.now()), 0) as unknown as number;
});

// ==================== Setup & Teardown ====================

beforeEach(() => {
	localStorageMock.clear();
	vi.clearAllMocks();
});

// ==================== createDefaultGridState Tests ====================

describe('createDefaultGridState', () => {
	it('should return default state object', () => {
		const state = createDefaultGridState();

		expect(state.scrollTop).toBe(0);
		expect(state.scrollLeft).toBe(0);
		expect(state.expandedNodes).toEqual([]);
		expect(state.selectedNodes).toEqual([]);
		expect(state.sortModel).toEqual([]);
		expect(state.filterModel).toEqual({});
		expect(state.focusedCell).toBeNull();
	});

	it('should return new object each call', () => {
		const state1 = createDefaultGridState();
		const state2 = createDefaultGridState();

		expect(state1).not.toBe(state2);
	});
});

// ==================== getStorageKey Tests ====================

describe('getStorageKey', () => {
	it('should return correct key for grid', () => {
		const key = getStorageKey('my-grid', false);
		expect(key).toBe('webui-grid-state-my-grid');
	});

	it('should return correct key for tree', () => {
		const key = getStorageKey('my-tree', true);
		expect(key).toBe('webui-tree-state-my-tree');
	});

	it('should handle special characters in gridId', () => {
		const key = getStorageKey('grid-with-dashes_and_underscores', false);
		expect(key).toContain('grid-with-dashes_and_underscores');
	});
});

// ==================== saveStateToStorage Tests ====================

describe('saveStateToStorage', () => {
	it('should save state to localStorage', () => {
		const state = createDefaultGridState();
		state.scrollTop = 100;
		state.selectedNodes = ['1', '2'];

		const result = saveStateToStorage('test-grid', state);

		expect(result).toBe(true);
		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			'webui-grid-state-test-grid',
			expect.any(String)
		);
	});

	it('should serialize state correctly', () => {
		const state: GridState = {
			scrollTop: 150,
			scrollLeft: 50,
			expandedNodes: ['a', 'b'],
			selectedNodes: ['1'],
			sortModel: [{ colId: 'name', sort: 'asc' }],
			filterModel: { name: { type: 'contains', filter: 'test' } },
			focusedCell: { rowIndex: 5, colId: 'name' }
		};

		saveStateToStorage('test-grid', state);

		const savedValue = localStorageMock.setItem.mock.calls[0][1];
		const parsed = JSON.parse(savedValue);

		expect(parsed.scrollTop).toBe(150);
		expect(parsed.expandedNodes).toEqual(['a', 'b']);
		expect(parsed.focusedCell).toEqual({ rowIndex: 5, colId: 'name' });
	});

	it('should handle tree state flag', () => {
		const state = createDefaultGridState();
		saveStateToStorage('test-tree', state, true);

		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			'webui-tree-state-test-tree',
			expect.any(String)
		);
	});
});

// ==================== loadStateFromStorage Tests ====================

describe('loadStateFromStorage', () => {
	it('should load state from localStorage', () => {
		const savedState: GridState = {
			scrollTop: 200,
			scrollLeft: 0,
			expandedNodes: ['1'],
			selectedNodes: ['2'],
			sortModel: [],
			filterModel: {},
			focusedCell: null
		};

		localStorageMock._setStore({
			'webui-grid-state-test-grid': JSON.stringify(savedState)
		});

		const loaded = loadStateFromStorage('test-grid');

		expect(loaded).not.toBeNull();
		expect(loaded?.scrollTop).toBe(200);
		expect(loaded?.expandedNodes).toEqual(['1']);
	});

	it('should return null for non-existent key', () => {
		const loaded = loadStateFromStorage('non-existent-grid');
		expect(loaded).toBeNull();
	});

	it('should return null for invalid JSON', () => {
		localStorageMock._setStore({
			'webui-grid-state-invalid': 'not valid json {'
		});

		const loaded = loadStateFromStorage('invalid');
		expect(loaded).toBeNull();
	});

	it('should load tree state with correct key', () => {
		const savedState = createDefaultGridState();
		localStorageMock._setStore({
			'webui-tree-state-test-tree': JSON.stringify(savedState)
		});

		const loaded = loadStateFromStorage('test-tree', true);
		expect(loaded).not.toBeNull();
	});
});

// ==================== clearStateFromStorage Tests ====================

describe('clearStateFromStorage', () => {
	it('should remove state from localStorage', () => {
		localStorageMock._setStore({
			'webui-grid-state-test': JSON.stringify(createDefaultGridState())
		});

		clearStateFromStorage('test');

		expect(localStorageMock.removeItem).toHaveBeenCalledWith('webui-grid-state-test');
	});

	it('should clear tree state with correct key', () => {
		clearStateFromStorage('test', true);

		expect(localStorageMock.removeItem).toHaveBeenCalledWith('webui-tree-state-test');
	});
});

// ==================== clearAllStates Tests ====================

describe('clearAllStates', () => {
	it('should remove all grid and tree states', () => {
		// Setup localStorage with test keys
		const store = {
			'webui-grid-state-grid1': '{}',
			'webui-grid-state-grid2': '{}',
			'webui-tree-state-tree1': '{}',
			'other-key': 'should-not-be-removed'
		};
		localStorageMock._setStore(store);

		// Mock Object.keys to return the store keys when called on localStorage
		const originalObjectKeys = Object.keys;
		vi.spyOn(Object, 'keys').mockImplementation((obj) => {
			if (obj === localStorage) {
				return originalObjectKeys(store);
			}
			return originalObjectKeys(obj as object);
		});

		clearAllStates();

		// Should remove grid and tree states
		expect(localStorageMock.removeItem).toHaveBeenCalledWith('webui-grid-state-grid1');
		expect(localStorageMock.removeItem).toHaveBeenCalledWith('webui-grid-state-grid2');
		expect(localStorageMock.removeItem).toHaveBeenCalledWith('webui-tree-state-tree1');
		// Should NOT remove other keys (not called with 'other-key')
		expect(localStorageMock.removeItem).not.toHaveBeenCalledWith('other-key');

		// Restore Object.keys
		vi.restoreAllMocks();
	});
});

// ==================== TreeState Tests ====================

describe('Tree State Functions', () => {
	it('should create default tree state', () => {
		const state = createDefaultTreeState();

		expect(state.expandedIds).toEqual([]);
		expect(state.selectedId).toBeNull();
		expect(state.scrollPosition).toBe(0);
		expect(state.searchQuery).toBe('');
	});

	it('should save tree state', () => {
		const state = {
			expandedIds: ['1', '2'],
			selectedId: '3',
			scrollPosition: 100,
			searchQuery: 'test'
		};

		const result = saveTreeState('my-tree', state);

		expect(result).toBe(true);
		expect(localStorageMock.setItem).toHaveBeenCalledWith(
			'webui-tree-state-my-tree',
			JSON.stringify(state)
		);
	});

	it('should load tree state', () => {
		const state = {
			expandedIds: ['1'],
			selectedId: '2',
			scrollPosition: 50,
			searchQuery: ''
		};

		localStorageMock._setStore({
			'webui-tree-state-my-tree': JSON.stringify(state)
		});

		const loaded = loadTreeState('my-tree');

		expect(loaded?.expandedIds).toEqual(['1']);
		expect(loaded?.selectedId).toBe('2');
	});
});

// ==================== Debounced Save Tests ====================

describe('createDebouncedSave', () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});

	afterEach(() => {
		vi.useRealTimers();
	});

	it('should debounce save calls', () => {
		const debouncedSave = createDebouncedSave('test-grid', 100);
		const state = createDefaultGridState();

		// Call multiple times rapidly
		debouncedSave(state);
		debouncedSave(state);
		debouncedSave(state);

		// Should not have saved yet
		expect(localStorageMock.setItem).not.toHaveBeenCalled();

		// Fast-forward past debounce time
		vi.advanceTimersByTime(150);

		// Should have saved once
		expect(localStorageMock.setItem).toHaveBeenCalledTimes(1);
	});

	it('should use custom delay', () => {
		const debouncedSave = createDebouncedSave('test-grid', 500);
		const state = createDefaultGridState();

		debouncedSave(state);

		vi.advanceTimersByTime(200);
		expect(localStorageMock.setItem).not.toHaveBeenCalled();

		vi.advanceTimersByTime(400);
		expect(localStorageMock.setItem).toHaveBeenCalledTimes(1);
	});
});

describe('clearDebounceTimer', () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});

	afterEach(() => {
		vi.useRealTimers();
	});

	it('should cancel pending debounced save', () => {
		const debouncedSave = createDebouncedSave('test-grid', 100);
		const state = createDefaultGridState();

		debouncedSave(state);
		clearDebounceTimer('test-grid');

		vi.advanceTimersByTime(200);

		expect(localStorageMock.setItem).not.toHaveBeenCalled();
	});
});

// ==================== State Merge Tests ====================

describe('mergeGridStates', () => {
	it('should merge two states', () => {
		const base: GridState = {
			scrollTop: 100,
			scrollLeft: 0,
			expandedNodes: ['1'],
			selectedNodes: ['a'],
			sortModel: [],
			filterModel: {},
			focusedCell: null
		};

		const override: Partial<GridState> = {
			scrollTop: 200,
			selectedNodes: ['b', 'c']
		};

		const merged = mergeGridStates(base, override);

		expect(merged.scrollTop).toBe(200); // Overridden
		expect(merged.scrollLeft).toBe(0); // From base
		expect(merged.expandedNodes).toEqual(['1']); // From base
		expect(merged.selectedNodes).toEqual(['b', 'c']); // Overridden
	});

	it('should handle empty override', () => {
		const base = createDefaultGridState();
		base.scrollTop = 100;

		const merged = mergeGridStates(base, {});

		expect(merged.scrollTop).toBe(100);
	});
});

describe('areStatesEqual', () => {
	it('should return true for equal states', () => {
		const state1 = createDefaultGridState();
		const state2 = createDefaultGridState();

		expect(areStatesEqual(state1, state2)).toBe(true);
	});

	it('should return false for different states', () => {
		const state1 = createDefaultGridState();
		const state2 = createDefaultGridState();
		state2.scrollTop = 100;

		expect(areStatesEqual(state1, state2)).toBe(false);
	});

	it('should compare deeply', () => {
		const state1 = createDefaultGridState();
		state1.expandedNodes = ['1', '2'];

		const state2 = createDefaultGridState();
		state2.expandedNodes = ['1', '2'];

		expect(areStatesEqual(state1, state2)).toBe(true);
	});

	it('should detect array order difference', () => {
		const state1 = createDefaultGridState();
		state1.expandedNodes = ['1', '2'];

		const state2 = createDefaultGridState();
		state2.expandedNodes = ['2', '1'];

		expect(areStatesEqual(state1, state2)).toBe(false);
	});
});

// ==================== Error Handling Tests ====================

describe('Error Handling', () => {
	it('should handle localStorage quota exceeded', () => {
		localStorageMock.setItem.mockImplementationOnce(() => {
			throw new Error('QuotaExceededError');
		});

		const state = createDefaultGridState();
		const result = saveStateToStorage('test', state);

		expect(result).toBe(false);
	});

	it('should handle localStorage access denied', () => {
		localStorageMock.getItem.mockImplementationOnce(() => {
			throw new Error('SecurityError');
		});

		const loaded = loadStateFromStorage('test');
		expect(loaded).toBeNull();
	});
});

// ==================== Scroll Preservation Tests ====================

// Mock HTMLElement for scroll tests
const createMockContainer = (scrollTop = 0, scrollLeft = 0, clientHeight = 500) => ({
	scrollTop,
	scrollLeft,
	clientHeight,
	scrollTo: vi.fn(),
	scrollHeight: 2000
});

describe('captureScrollPosition', () => {
	it('should capture scroll position from container', () => {
		const container = createMockContainer(150, 25) as unknown as HTMLElement;
		const position = captureScrollPosition(container);

		expect(position.top).toBe(150);
		expect(position.left).toBe(25);
	});

	it('should return zeros for null container', () => {
		const position = captureScrollPosition(null);

		expect(position.top).toBe(0);
		expect(position.left).toBe(0);
	});

	it('should return zeros for undefined container', () => {
		const position = captureScrollPosition(undefined as unknown as HTMLElement);

		expect(position.top).toBe(0);
		expect(position.left).toBe(0);
	});
});

describe('restoreScrollPosition', () => {
	it('should restore scroll position to container', () => {
		const container = createMockContainer() as unknown as HTMLElement;
		const position = { top: 200, left: 50 };

		restoreScrollPosition(container, position);

		expect(container.scrollTop).toBe(200);
		expect(container.scrollLeft).toBe(50);
	});

	it('should use smooth scroll when specified', () => {
		const container = createMockContainer() as unknown as HTMLElement;
		const position = { top: 200, left: 50 };

		restoreScrollPosition(container, position, true);

		expect(container.scrollTo).toHaveBeenCalledWith({
			top: 200,
			left: 50,
			behavior: 'smooth'
		});
	});

	it('should handle null container gracefully', () => {
		// Should not throw
		expect(() => restoreScrollPosition(null, { top: 100, left: 0 })).not.toThrow();
	});
});

describe('withScrollPreservation', () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});

	afterEach(() => {
		vi.useRealTimers();
	});

	it('should preserve scroll position during sync operation', async () => {
		const container = createMockContainer(300, 0) as unknown as HTMLElement;
		let called = false;

		const result = await withScrollPreservation(container, () => {
			called = true;
			// Simulate operation that would reset scroll
			(container as any).scrollTop = 0;
			return 'result';
		});

		// Run requestAnimationFrame
		vi.runAllTimers();

		expect(called).toBe(true);
		expect(result).toBe('result');
		expect(container.scrollTop).toBe(300); // Restored
	});

	it('should preserve scroll position during async operation', async () => {
		// Use real timers for async test to avoid deadlock
		vi.useRealTimers();

		const container = createMockContainer(400, 20) as unknown as HTMLElement;

		const result = await withScrollPreservation(container, async () => {
			// Simulate async work (uses real timers)
			await new Promise(resolve => setTimeout(resolve, 5));
			(container as any).scrollTop = 0;
			return 42;
		});

		// Wait for requestAnimationFrame to complete
		await new Promise(resolve => setTimeout(resolve, 50));

		expect(result).toBe(42);
		expect(container.scrollTop).toBe(400);

		// Restore fake timers for other tests
		vi.useFakeTimers();
	});

	it('should handle null container', async () => {
		const result = await withScrollPreservation(null, () => 'works');

		vi.runAllTimers();

		expect(result).toBe('works');
	});

	it('should support custom delay', async () => {
		const container = createMockContainer(100, 0) as unknown as HTMLElement;

		await withScrollPreservation(container, () => {
			(container as any).scrollTop = 0;
		}, 50);

		// Before delay
		expect(container.scrollTop).toBe(0);

		// After delay
		vi.advanceTimersByTime(50);
		expect(container.scrollTop).toBe(100);
	});
});

describe('createScrollPreservingOps', () => {
	beforeEach(() => {
		vi.useFakeTimers();
	});

	afterEach(() => {
		vi.useRealTimers();
	});

	it('should create toggle operation that preserves scroll', () => {
		const container = createMockContainer(250, 0) as unknown as HTMLElement;
		const ops = createScrollPreservingOps(() => container);

		ops.toggle(() => {
			(container as any).scrollTop = 0;
		});

		vi.runAllTimers();

		expect(container.scrollTop).toBe(250);
	});

	it('should create expandAll operation that preserves scroll', () => {
		const container = createMockContainer(500, 0) as unknown as HTMLElement;
		const ops = createScrollPreservingOps(() => container);

		ops.expandAll(() => {
			(container as any).scrollTop = 0;
		});

		vi.runAllTimers();

		expect(container.scrollTop).toBe(500);
	});

	it('should create collapseAll operation that scrolls to top', () => {
		const container = createMockContainer(500, 0) as unknown as HTMLElement;
		const ops = createScrollPreservingOps(() => container);

		ops.collapseAll(() => {
			// Operation runs
		});

		vi.runAllTimers();

		// collapseAll scrolls to top intentionally
		expect(container.scrollTop).toBe(0);
	});

	it('should handle dynamic container getter', () => {
		let currentContainer: any = null;
		const ops = createScrollPreservingOps(() => currentContainer);

		// No container yet - should not throw
		expect(() => ops.toggle(() => {})).not.toThrow();

		// Set container
		currentContainer = createMockContainer(100, 0);
		ops.toggle(() => {
			currentContainer.scrollTop = 0;
		});

		vi.runAllTimers();

		expect(currentContainer.scrollTop).toBe(100);
	});
});

describe('scrollToRow', () => {
	it('should scroll to row at given index (center position)', () => {
		const container = createMockContainer(0, 0, 500) as unknown as HTMLElement;
		// Row index 10, rowHeight=36: rowTop = 10 * 36 = 360
		// Center: scrollTop = 360 - 500/2 + 36/2 = 360 - 250 + 18 = 128
		scrollToRow(container, 10, 36);

		expect(container.scrollTop).toBe(128);
	});

	it('should scroll to top position', () => {
		const container = createMockContainer(0, 0, 500) as unknown as HTMLElement;
		// Row index 10, rowHeight=36: rowTop = 360
		// Top: scrollTop = 360
		scrollToRow(container, 10, 36, 'top');

		expect(container.scrollTop).toBe(360);
	});

	it('should scroll to bottom position', () => {
		const container = createMockContainer(0, 0, 500) as unknown as HTMLElement;
		// Row index 10, rowHeight=36: rowBottom = 11 * 36 = 396
		// Bottom: scrollTop = 396 - 500 = -104 → clamped to 0
		scrollToRow(container, 10, 36, 'bottom');

		expect(container.scrollTop).toBe(0);

		// With larger row index
		// Row index 20, rowHeight=36: rowBottom = 21 * 36 = 756
		// Bottom: scrollTop = 756 - 500 = 256
		scrollToRow(container, 20, 36, 'bottom');
		expect(container.scrollTop).toBe(256);
	});

	it('should not scroll to negative position', () => {
		const container = createMockContainer(0, 0, 500) as unknown as HTMLElement;
		// Row 0 center: 0 - 250 + 18 = -232 → clamped to 0
		scrollToRow(container, 0, 36);

		expect(container.scrollTop).toBe(0);
	});

	it('should handle null container', () => {
		expect(() => scrollToRow(null, 10, 36)).not.toThrow();
	});
});

describe('isRowVisible', () => {
	it('should return true for visible row', () => {
		const container = createMockContainer(100, 0, 500) as unknown as HTMLElement;
		// scrollTop=100, clientHeight=500, viewport=100-600
		// Row index 5, rowHeight=36: rowTop=180, rowBottom=216
		// Row is within viewport (180 >= 100 && 216 <= 600)
		const visible = isRowVisible(container, 5, 36);

		expect(visible).toBe(true);
	});

	it('should return false for row above viewport', () => {
		const container = createMockContainer(500, 0, 300) as unknown as HTMLElement;
		// scrollTop=500, clientHeight=300, viewport=500-800
		// Row index 2, rowHeight=36: rowTop=72, rowBottom=108
		// Row is above viewport (72 < 500)
		const visible = isRowVisible(container, 2, 36);

		expect(visible).toBe(false);
	});

	it('should return false for row below viewport', () => {
		const container = createMockContainer(0, 0, 300) as unknown as HTMLElement;
		// scrollTop=0, clientHeight=300, viewport=0-300
		// Row index 10, rowHeight=36: rowTop=360, rowBottom=396
		// Row is below viewport (360 > 300)
		const visible = isRowVisible(container, 10, 36);

		expect(visible).toBe(false);
	});

	it('should handle null container', () => {
		const visible = isRowVisible(null, 5, 36);
		expect(visible).toBe(false);
	});

	it('should return false for partially visible row at top', () => {
		const container = createMockContainer(100, 0, 500) as unknown as HTMLElement;
		// scrollTop=100, clientHeight=500, viewport=100-600
		// Row index 2, rowHeight=36: rowTop=72, rowBottom=108
		// Row starts at 72 (below scrollTop 100) - partially visible
		const visible = isRowVisible(container, 2, 36);

		// isRowVisible checks FULLY visible: rowTop >= scrollTop && rowBottom <= scrollTop + containerHeight
		// 72 >= 100 is FALSE, so should return false
		expect(visible).toBe(false);
	});
});

describe('ensureRowVisible', () => {
	it('should scroll down to show row below viewport', () => {
		const container = createMockContainer(0, 0, 300) as unknown as HTMLElement;
		// scrollTop=0, clientHeight=300, viewport=0-300
		// Row index 10, rowHeight=36: rowTop=360, rowBottom=396
		// Row is below viewport, need to scroll so rowBottom (396) is at viewport bottom
		// scrollTop = 396 - 300 + 8 (padding) = 104
		ensureRowVisible(container, 10, 36, 8);

		expect(container.scrollTop).toBe(104);
	});

	it('should scroll up to show row above viewport', () => {
		const container = createMockContainer(500, 0, 300) as unknown as HTMLElement;
		// scrollTop=500, clientHeight=300, viewport=500-800
		// Row index 2, rowHeight=36: rowTop=72
		// Row is above viewport (72 < 500)
		// scrollTop = 72 - 8 (padding) = 64
		ensureRowVisible(container, 2, 36, 8);

		expect(container.scrollTop).toBe(64);
	});

	it('should not scroll for already visible row', () => {
		const container = createMockContainer(100, 0, 500) as unknown as HTMLElement;
		// scrollTop=100, clientHeight=500, viewport=100-600
		// Row index 5, rowHeight=36: rowTop=180, rowBottom=216
		// Row is fully within viewport (180 >= 108 && 216 <= 592 with padding 8)
		ensureRowVisible(container, 5, 36, 8);

		// Should not change
		expect(container.scrollTop).toBe(100);
	});

	it('should handle null container', () => {
		expect(() => ensureRowVisible(null, 5, 36)).not.toThrow();
	});

	it('should use default padding of 0', () => {
		const container = createMockContainer(0, 0, 300) as unknown as HTMLElement;
		// scrollTop=0, clientHeight=300, viewport=0-300
		// Row index 10, rowHeight=36: rowTop=360, rowBottom=396
		// scrollTop = 396 - 300 + 0 (default padding) = 96
		ensureRowVisible(container, 10, 36);

		expect(container.scrollTop).toBe(96);
	});
});
