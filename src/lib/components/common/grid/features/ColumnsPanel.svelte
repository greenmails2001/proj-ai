<script lang="ts">
	/**
	 * ColumnsPanel - Column visibility and management panel
	 *
	 * Simulates AG Grid Enterprise Columns Tool Panel.
	 * Allows users to show/hide columns, reorder, and pin columns.
	 *
	 * Usage:
	 * <ColumnsPanel
	 *   gridApi={gridApi}
	 *   showSearch={true}
	 *   showSelectAll={true}
	 * />
	 *
	 * Note: Drag-and-drop reordering requires manual drag via buttons.
	 */
	import type { GridApi, Column } from 'ag-grid-community';
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let showSearch: boolean = true;
	export let showSelectAll: boolean = true;
	export let showPinning: boolean = true;
	export let showReorder: boolean = true;
	export let className: string = '';

	// State
	interface ColumnInfo {
		id: string;
		colId: string;
		headerName: string;
		visible: boolean;
		pinned: 'left' | 'right' | null;
		field: string;
	}

	let columns: ColumnInfo[] = [];
	let searchText: string = '';
	let allSelected: boolean = true;

	// Load columns from grid
	function loadColumns() {
		if (!gridApi) return;

		const allColumns = gridApi.getColumns() || [];
		columns = allColumns
			.filter((col) => {
				const colDef = col.getColDef();
				// Exclude expand column and other internal columns
				return !colDef.field?.startsWith('__');
			})
			.map((col) => ({
				id: col.getColId(),
				colId: col.getColId(),
				headerName: col.getColDef().headerName || col.getColId(),
				visible: col.isVisible(),
				pinned: col.getPinned() as 'left' | 'right' | null,
				field: col.getColDef().field || ''
			}));

		updateAllSelected();
	}

	// Update allSelected state
	function updateAllSelected() {
		const visibleColumns = columns.filter((c) => c.visible);
		allSelected = visibleColumns.length === columns.length;
	}

	// Toggle column visibility
	function toggleColumn(colId: string) {
		if (!gridApi) return;

		const col = columns.find((c) => c.colId === colId);
		if (!col) return;

		const newVisible = !col.visible;
		// AG Grid v32+: use setColumnsVisible (plural) with array
		gridApi.setColumnsVisible([colId], newVisible);

		col.visible = newVisible;
		columns = [...columns];
		updateAllSelected();

		dispatch('columnVisibilityChanged', { colId, visible: newVisible });
	}

	// Toggle all columns
	function toggleAll() {
		if (!gridApi) return;

		const newVisible = !allSelected;
		const colIds = columns.map((col) => col.colId);
		// AG Grid v32+: use setColumnsVisible (plural) with array
		gridApi.setColumnsVisible(colIds, newVisible);
		columns.forEach((col) => {
			col.visible = newVisible;
		});

		columns = [...columns];
		allSelected = newVisible;

		dispatch('allColumnsToggled', { visible: newVisible });
	}

	// Toggle column pinning
	function togglePinned(colId: string, side: 'left' | 'right' | null) {
		if (!gridApi) return;

		const col = columns.find((c) => c.colId === colId);
		if (!col) return;

		// Toggle: if already pinned to this side, unpin; otherwise pin
		const newPinned = col.pinned === side ? null : side;
		// AG Grid v32+: use setColumnsPinned (plural) with array
		gridApi.setColumnsPinned([colId], newPinned);

		col.pinned = newPinned;
		columns = [...columns];

		dispatch('columnPinned', { colId, pinned: newPinned });
	}

	// Move column up
	function moveColumnUp(index: number) {
		if (index <= 0 || !gridApi) return;

		const temp = columns[index];
		columns[index] = columns[index - 1];
		columns[index - 1] = temp;
		columns = [...columns];

		applyColumnOrder();
	}

	// Move column down
	function moveColumnDown(index: number) {
		if (index >= columns.length - 1 || !gridApi) return;

		const temp = columns[index];
		columns[index] = columns[index + 1];
		columns[index + 1] = temp;
		columns = [...columns];

		applyColumnOrder();
	}

	// Apply column order to grid
	function applyColumnOrder() {
		if (!gridApi) return;

		const columnState = columns.map((col, index) => ({
			colId: col.colId,
			hide: !col.visible,
			pinned: col.pinned
		}));

		gridApi.applyColumnState({ state: columnState, applyOrder: true });
		dispatch('columnsReordered', { columns: columns.map((c) => c.colId) });
	}

	// Filter columns by search
	$: filteredColumns = searchText
		? columns.filter((c) =>
				c.headerName.toLowerCase().includes(searchText.toLowerCase()) ||
				c.field.toLowerCase().includes(searchText.toLowerCase())
			)
		: columns;

	// Watch for grid API changes
	$: if (gridApi) {
		loadColumns();
	}

	// Listen for column changes from grid
	let listeners: { event: string; handler: () => void }[] = [];

	onMount(() => {
		if (gridApi) {
			const events = ['columnVisible', 'columnPinned', 'columnMoved'];
			listeners = events.map((event) => ({
				event,
				handler: () => loadColumns()
			}));

			listeners.forEach(({ event, handler }) => {
				gridApi.addEventListener(event, handler);
			});

			loadColumns();
		}
	});

	onDestroy(() => {
		if (gridApi) {
			listeners.forEach(({ event, handler }) => {
				gridApi.removeEventListener(event, handler);
			});
		}
	});

	// Public API
	export function refresh() {
		loadColumns();
	}

	export function showAll() {
		if (!gridApi) return;
		const colIds = columns.map((col) => col.colId);
		gridApi.setColumnsVisible(colIds, true);
		columns.forEach((col) => {
			col.visible = true;
		});
		columns = [...columns];
		allSelected = true;
	}

	export function hideAll() {
		if (!gridApi) return;
		const colIds = columns.map((col) => col.colId);
		gridApi.setColumnsVisible(colIds, false);
		columns.forEach((col) => {
			col.visible = false;
		});
		columns = [...columns];
		allSelected = false;
	}
</script>

<div class="columns-panel {className}">
	{#if showSearch}
		<div class="panel-search">
			<input
				type="text"
				bind:value={searchText}
				placeholder="Search columns..."
				class="search-input"
			/>
		</div>
	{/if}

	{#if showSelectAll && !searchText}
		<div class="panel-header">
			<label class="select-all">
				<input
					type="checkbox"
					checked={allSelected}
					on:change={toggleAll}
				/>
				<span>Select All</span>
			</label>
		</div>
	{/if}

	<div class="columns-list">
		{#each filteredColumns as col, index (col.id)}
			<div class="column-item">
				<div class="column-main">
					{#if showReorder && !searchText}
						<div class="reorder-controls">
							<button
								type="button"
								class="reorder-btn"
								disabled={index === 0}
								on:click={() => moveColumnUp(columns.indexOf(col))}
								title="Move up"
							>
								▲
							</button>
							<button
								type="button"
								class="reorder-btn"
								disabled={index === filteredColumns.length - 1}
								on:click={() => moveColumnDown(columns.indexOf(col))}
								title="Move down"
							>
								▼
							</button>
						</div>
					{/if}

					<label class="column-checkbox">
						<input
							type="checkbox"
							checked={col.visible}
							on:change={() => toggleColumn(col.colId)}
						/>
						<span class="column-name" title={col.field}>{col.headerName}</span>
					</label>
				</div>

				{#if showPinning && col.visible}
					<div class="pin-controls">
						<button
							type="button"
							class="pin-btn"
							class:active={col.pinned === 'left'}
							on:click={() => togglePinned(col.colId, 'left')}
							title="Pin left"
						>
							◀
						</button>
						<button
							type="button"
							class="pin-btn"
							class:active={col.pinned === 'right'}
							on:click={() => togglePinned(col.colId, 'right')}
							title="Pin right"
						>
							▶
						</button>
					</div>
				{/if}
			</div>
		{/each}
	</div>

	{#if filteredColumns.length === 0}
		<div class="empty-message">
			{searchText ? 'No matching columns' : 'No columns available'}
		</div>
	{/if}
</div>

<style>
	.columns-panel {
		display: flex;
		flex-direction: column;
		height: 100%;
		background: white;
		border: 1px solid #E5E7EB;
		border-radius: 6px;
		overflow: hidden;
	}

	.panel-search {
		padding: 8px;
		border-bottom: 1px solid #E5E7EB;
	}

	.search-input {
		width: 100%;
		padding: 6px 10px;
		border: 1px solid #D1D5DB;
		border-radius: 4px;
		font-size: 13px;
		background: white;
		color: #111827;
	}

	.search-input:focus {
		outline: none;
		border-color: #D97706;
		box-shadow: 0 0 0 2px rgba(217, 119, 6, 0.1);
	}

	.panel-header {
		padding: 8px 12px;
		border-bottom: 1px solid #E5E7EB;
		background: #F9FAFB;
	}

	.select-all {
		display: flex;
		align-items: center;
		gap: 8px;
		cursor: pointer;
		font-size: 13px;
		font-weight: 500;
		color: #374151;
	}

	.columns-list {
		flex: 1;
		overflow-y: auto;
		padding: 4px 0;
	}

	.column-item {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 6px 12px;
		transition: background 0.1s ease;
	}

	.column-item:hover {
		background: #F3F4F6;
	}

	.column-main {
		display: flex;
		align-items: center;
		gap: 8px;
		flex: 1;
		min-width: 0;
	}

	.reorder-controls {
		display: flex;
		flex-direction: column;
		gap: 1px;
	}

	.reorder-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 16px;
		height: 12px;
		padding: 0;
		border: none;
		background: transparent;
		color: #9CA3AF;
		font-size: 8px;
		cursor: pointer;
		border-radius: 2px;
		transition: all 0.1s ease;
	}

	.reorder-btn:hover:not(:disabled) {
		background: #E5E7EB;
		color: #374151;
	}

	.reorder-btn:disabled {
		opacity: 0.3;
		cursor: not-allowed;
	}

	.column-checkbox {
		display: flex;
		align-items: center;
		gap: 8px;
		cursor: pointer;
		flex: 1;
		min-width: 0;
	}

	.column-name {
		font-size: 13px;
		color: #374151;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.pin-controls {
		display: flex;
		gap: 2px;
	}

	.pin-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 20px;
		height: 20px;
		padding: 0;
		border: none;
		background: transparent;
		color: #9CA3AF;
		font-size: 8px;
		cursor: pointer;
		border-radius: 3px;
		transition: all 0.1s ease;
	}

	.pin-btn:hover {
		background: #E5E7EB;
		color: #374151;
	}

	.pin-btn.active {
		background: #FEF3C7;
		color: #D97706;
	}

	.empty-message {
		padding: 16px;
		text-align: center;
		color: #9CA3AF;
		font-size: 13px;
		font-style: italic;
	}

	/* Checkbox styling */
	input[type='checkbox'] {
		width: 16px;
		height: 16px;
		accent-color: #D97706;
		cursor: pointer;
	}

	/* Dark mode */
	:global(.dark) .columns-panel {
		background: #1F2937;
		border-color: #374151;
	}

	:global(.dark) .panel-search {
		border-bottom-color: #374151;
	}

	:global(.dark) .search-input {
		background: #374151;
		border-color: #4B5563;
		color: #F3F4F6;
	}

	:global(.dark) .panel-header {
		background: #374151;
		border-bottom-color: #4B5563;
	}

	:global(.dark) .select-all {
		color: #E5E7EB;
	}

	:global(.dark) .column-item:hover {
		background: #374151;
	}

	:global(.dark) .column-name {
		color: #E5E7EB;
	}

	:global(.dark) .reorder-btn:hover:not(:disabled) {
		background: #4B5563;
		color: #E5E7EB;
	}

	:global(.dark) .pin-btn:hover {
		background: #4B5563;
		color: #E5E7EB;
	}

	:global(.dark) .pin-btn.active {
		background: #78350F;
		color: #FDE68A;
	}
</style>
