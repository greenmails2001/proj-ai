<script lang="ts">
	/**
	 * QuickFilter - Search box component for AG Grid
	 *
	 * Provides a search input that filters all columns in the grid.
	 * Similar to AG Grid Enterprise's Quick Filter feature.
	 *
	 * Usage:
	 * <QuickFilter
	 *   gridApi={gridApi}
	 *   placeholder="Search..."
	 *   debounceMs={300}
	 * />
	 */
	import type { GridApi } from 'ag-grid-community';
	import { createEventDispatcher } from 'svelte';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let placeholder: string = 'Search all columns...';
	export let debounceMs: number = 300;
	export let showClear: boolean = true;
	export let showIcon: boolean = true;
	export let size: 'sm' | 'md' | 'lg' = 'md';
	export let className: string = '';

	// State
	let searchText: string = '';
	let debounceTimer: ReturnType<typeof setTimeout> | null = null;
	let inputElement: HTMLInputElement;

	// Size classes
	const sizeClasses = {
		sm: 'h-7 text-xs px-2',
		md: 'h-9 text-sm px-3',
		lg: 'h-11 text-base px-4'
	};

	const iconSizes = {
		sm: 'w-3.5 h-3.5',
		md: 'w-4 h-4',
		lg: 'w-5 h-5'
	};

	// Apply filter with debounce
	function applyFilter() {
		if (!gridApi) return;

		gridApi.setGridOption('quickFilterText', searchText);
		dispatch('filter', { text: searchText });
	}

	function handleInput() {
		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}

		debounceTimer = setTimeout(() => {
			applyFilter();
		}, debounceMs);
	}

	function handleClear() {
		searchText = '';
		if (gridApi) {
			gridApi.setGridOption('quickFilterText', '');
		}
		dispatch('clear');
		inputElement?.focus();
	}

	function handleKeyDown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			handleClear();
		} else if (event.key === 'Enter') {
			// Immediate search on Enter
			if (debounceTimer) {
				clearTimeout(debounceTimer);
			}
			applyFilter();
		}
	}

	// Public API
	export function focus() {
		inputElement?.focus();
	}

	export function clear() {
		handleClear();
	}

	export function getValue(): string {
		return searchText;
	}

	export function setValue(text: string) {
		searchText = text;
		applyFilter();
	}
</script>

<div class="quick-filter {className}" class:has-value={searchText.length > 0}>
	{#if showIcon}
		<div class="filter-icon {iconSizes[size]}">
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<circle cx="11" cy="11" r="8"></circle>
				<path d="M21 21l-4.35-4.35"></path>
			</svg>
		</div>
	{/if}

	<input
		bind:this={inputElement}
		bind:value={searchText}
		type="text"
		class="filter-input {sizeClasses[size]}"
		class:with-icon={showIcon}
		class:with-clear={showClear && searchText.length > 0}
		{placeholder}
		on:input={handleInput}
		on:keydown={handleKeyDown}
	/>

	{#if showClear && searchText.length > 0}
		<button
			type="button"
			class="filter-clear {iconSizes[size]}"
			on:click={handleClear}
			title="Clear search"
		>
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
				<line x1="18" y1="6" x2="6" y2="18"></line>
				<line x1="6" y1="6" x2="18" y2="18"></line>
			</svg>
		</button>
	{/if}
</div>

<style>
	.quick-filter {
		position: relative;
		display: flex;
		align-items: center;
		width: 100%;
		max-width: 300px;
	}

	.filter-icon {
		position: absolute;
		left: 10px;
		color: #9CA3AF;
		pointer-events: none;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.filter-input {
		width: 100%;
		border: 1px solid #E5E7EB;
		border-radius: 6px;
		background: white;
		color: #111827;
		outline: none;
		transition: all 0.15s ease;
	}

	.filter-input.with-icon {
		padding-left: 34px;
	}

	.filter-input.with-clear {
		padding-right: 32px;
	}

	.filter-input::placeholder {
		color: #9CA3AF;
	}

	.filter-input:focus {
		border-color: #D97706;
		box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.1);
	}

	.filter-input:hover:not(:focus) {
		border-color: #D1D5DB;
	}

	.has-value .filter-icon {
		color: #D97706;
	}

	.filter-clear {
		position: absolute;
		right: 8px;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 2px;
		color: #9CA3AF;
		background: transparent;
		border: none;
		border-radius: 4px;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.filter-clear:hover {
		color: #374151;
		background: #F3F4F6;
	}

	/* Dark mode */
	:global(.dark) .filter-input {
		background: #374151;
		border-color: #4B5563;
		color: #F3F4F6;
	}

	:global(.dark) .filter-input::placeholder {
		color: #9CA3AF;
	}

	:global(.dark) .filter-input:focus {
		border-color: #D97706;
		box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.2);
	}

	:global(.dark) .filter-input:hover:not(:focus) {
		border-color: #6B7280;
	}

	:global(.dark) .filter-clear:hover {
		color: #E5E7EB;
		background: #4B5563;
	}
</style>
