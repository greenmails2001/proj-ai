<script lang="ts">
	/**
	 * Pagination - Custom pagination component for AG Grid
	 *
	 * Provides page navigation, page size selector, and row count display.
	 * Works with AG Grid Community Edition.
	 *
	 * Usage:
	 * <Pagination
	 *   gridApi={gridApi}
	 *   pageSizeOptions={[10, 25, 50, 100]}
	 *   showRowCount={true}
	 * />
	 */
	import type { GridApi } from 'ag-grid-community';
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let pageSizeOptions: number[] = [10, 25, 50, 100];
	export let defaultPageSize: number = 25;
	export let showRowCount: boolean = true;
	export let showPageSizeSelector: boolean = true;
	export let showFirstLast: boolean = true;
	export let compact: boolean = false;
	export let className: string = '';

	// State
	let currentPage: number = 0;
	let totalPages: number = 0;
	let pageSize: number = defaultPageSize;
	let totalRows: number = 0;
	let displayedRows: number = 0;

	// Update pagination info from grid
	function updatePaginationInfo() {
		if (!gridApi) return;

		currentPage = gridApi.paginationGetCurrentPage();
		totalPages = gridApi.paginationGetTotalPages();
		pageSize = gridApi.paginationGetPageSize();
		totalRows = gridApi.paginationGetRowCount();

		// Calculate displayed rows
		const startRow = currentPage * pageSize + 1;
		const endRow = Math.min((currentPage + 1) * pageSize, totalRows);
		displayedRows = endRow - startRow + 1;
	}

	// Navigation functions
	function goToFirstPage() {
		if (!gridApi || currentPage === 0) return;
		gridApi.paginationGoToFirstPage();
		updatePaginationInfo();
		dispatch('pageChange', { page: 0 });
	}

	function goToPreviousPage() {
		if (!gridApi || currentPage === 0) return;
		gridApi.paginationGoToPreviousPage();
		updatePaginationInfo();
		dispatch('pageChange', { page: currentPage - 1 });
	}

	function goToNextPage() {
		if (!gridApi || currentPage >= totalPages - 1) return;
		gridApi.paginationGoToNextPage();
		updatePaginationInfo();
		dispatch('pageChange', { page: currentPage + 1 });
	}

	function goToLastPage() {
		if (!gridApi || currentPage >= totalPages - 1) return;
		gridApi.paginationGoToLastPage();
		updatePaginationInfo();
		dispatch('pageChange', { page: totalPages - 1 });
	}

	function goToPage(page: number) {
		if (!gridApi || page < 0 || page >= totalPages) return;
		gridApi.paginationGoToPage(page);
		updatePaginationInfo();
		dispatch('pageChange', { page });
	}

	function changePageSize(event: Event) {
		const select = event.target as HTMLSelectElement;
		const newSize = parseInt(select.value);
		if (!gridApi || isNaN(newSize)) return;

		// AG Grid v32+: use setGridOption instead of deprecated paginationSetPageSize
		gridApi.setGridOption('paginationPageSize', newSize);
		pageSize = newSize;
		updatePaginationInfo();
		dispatch('pageSizeChange', { pageSize: newSize });
	}

	// Calculate row range display
	$: startRow = currentPage * pageSize + 1;
	$: endRow = Math.min((currentPage + 1) * pageSize, totalRows);

	// Watch for grid API changes
	$: if (gridApi) {
		updatePaginationInfo();
	}

	// Event listener for pagination changes
	let paginationChangedListener: (() => void) | null = null;

	onMount(() => {
		if (gridApi) {
			paginationChangedListener = () => updatePaginationInfo();
			gridApi.addEventListener('paginationChanged', paginationChangedListener);
			updatePaginationInfo();
		}
	});

	onDestroy(() => {
		if (gridApi && paginationChangedListener) {
			gridApi.removeEventListener('paginationChanged', paginationChangedListener);
		}
	});

	// Public API
	export function refresh() {
		updatePaginationInfo();
	}
</script>

<div class="pagination {className}" class:compact>
	{#if showRowCount}
		<div class="pagination-info">
			{#if totalRows > 0}
				<span class="row-count">
					{startRow} to {endRow} of {totalRows.toLocaleString()}
				</span>
			{:else}
				<span class="row-count empty">No rows</span>
			{/if}
		</div>
	{/if}

	{#if showPageSizeSelector}
		<div class="page-size-selector">
			<label>
				<span class="page-size-label">Page Size:</span>
				<select value={pageSize} on:change={changePageSize}>
					{#each pageSizeOptions as option}
						<option value={option}>{option}</option>
					{/each}
				</select>
			</label>
		</div>
	{/if}

	<div class="pagination-controls">
		{#if showFirstLast}
			<button
				type="button"
				class="page-btn"
				disabled={currentPage === 0}
				on:click={goToFirstPage}
				title="First page"
			>
				<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
					<polyline points="11 17 6 12 11 7"></polyline>
					<polyline points="18 17 13 12 18 7"></polyline>
				</svg>
			</button>
		{/if}

		<button
			type="button"
			class="page-btn"
			disabled={currentPage === 0}
			on:click={goToPreviousPage}
			title="Previous page"
		>
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<polyline points="15 18 9 12 15 6"></polyline>
			</svg>
		</button>

		<div class="page-indicator">
			<span class="current-page">Page {currentPage + 1}</span>
			<span class="page-separator">of</span>
			<span class="total-pages">{totalPages || 1}</span>
		</div>

		<button
			type="button"
			class="page-btn"
			disabled={currentPage >= totalPages - 1}
			on:click={goToNextPage}
			title="Next page"
		>
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<polyline points="9 18 15 12 9 6"></polyline>
			</svg>
		</button>

		{#if showFirstLast}
			<button
				type="button"
				class="page-btn"
				disabled={currentPage >= totalPages - 1}
				on:click={goToLastPage}
				title="Last page"
			>
				<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
					<polyline points="13 17 18 12 13 7"></polyline>
					<polyline points="6 17 11 12 6 7"></polyline>
				</svg>
			</button>
		{/if}
	</div>
</div>

<style>
	.pagination {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		padding: 12px 16px;
		background: #F9FAFB;
		border-top: 1px solid #E5E7EB;
		font-size: 13px;
	}

	.pagination.compact {
		padding: 8px 12px;
		gap: 12px;
	}

	.pagination-info {
		display: flex;
		align-items: center;
	}

	.row-count {
		color: #4B5563;
		font-weight: 500;
	}

	.row-count.empty {
		color: #9CA3AF;
		font-style: italic;
	}

	.page-size-selector {
		display: flex;
		align-items: center;
	}

	.page-size-selector label {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.page-size-label {
		color: #6B7280;
	}

	.page-size-selector select {
		padding: 4px 8px;
		border: 1px solid #D1D5DB;
		border-radius: 4px;
		background: white;
		color: #374151;
		font-size: 13px;
		cursor: pointer;
	}

	.page-size-selector select:focus {
		outline: none;
		border-color: #D97706;
		box-shadow: 0 0 0 2px rgba(217, 119, 6, 0.1);
	}

	.pagination-controls {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.page-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 28px;
		height: 28px;
		padding: 0;
		border: 1px solid #D1D5DB;
		border-radius: 4px;
		background: white;
		color: #374151;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.page-btn:hover:not(:disabled) {
		background: #F3F4F6;
		border-color: #9CA3AF;
	}

	.page-btn:disabled {
		opacity: 0.4;
		cursor: not-allowed;
	}

	.page-btn svg {
		width: 16px;
		height: 16px;
	}

	.page-indicator {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 0 8px;
		color: #4B5563;
	}

	.current-page {
		font-weight: 600;
		color: #111827;
	}

	.page-separator {
		color: #9CA3AF;
	}

	/* Compact mode */
	.compact .page-size-label {
		display: none;
	}

	.compact .page-btn {
		width: 24px;
		height: 24px;
	}

	.compact .page-btn svg {
		width: 14px;
		height: 14px;
	}

	/* Dark mode */
	:global(.dark) .pagination {
		background: #1F2937;
		border-top-color: #374151;
	}

	:global(.dark) .row-count {
		color: #D1D5DB;
	}

	:global(.dark) .page-size-label {
		color: #9CA3AF;
	}

	:global(.dark) .page-size-selector select {
		background: #374151;
		border-color: #4B5563;
		color: #E5E7EB;
	}

	:global(.dark) .page-btn {
		background: #374151;
		border-color: #4B5563;
		color: #E5E7EB;
	}

	:global(.dark) .page-btn:hover:not(:disabled) {
		background: #4B5563;
		border-color: #6B7280;
	}

	:global(.dark) .page-indicator {
		color: #D1D5DB;
	}

	:global(.dark) .current-page {
		color: #F3F4F6;
	}
</style>
