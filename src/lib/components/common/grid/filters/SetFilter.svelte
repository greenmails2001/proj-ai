<script context="module" lang="ts">
	import type { IFilterComp, IFilterParams, IAfterGuiAttachedParams } from 'ag-grid-community';

	// Types - exported for external use
	export interface SetFilterParams extends IFilterParams {
		values?: any[]; // Predefined values
		selectAllOnMiniFilter?: boolean; // Select all when mini filter changes
		excelMode?: 'windows' | 'mac'; // Excel-like behavior
		caseSensitive?: boolean; // Case sensitive filtering
		defaultToNothingSelected?: boolean; // Default state
		suppressSelectAll?: boolean; // Hide Select All checkbox
		suppressMiniFilter?: boolean; // Hide search box
		debounceMs?: number; // Debounce for search
		comparator?: (a: any, b: any) => number; // Custom sort for values
	}
</script>

<script lang="ts">
	/**
	 * SetFilter - Multi-select filter component for AG Grid
	 *
	 * Simulates AG Grid Enterprise Set Filter feature.
	 * Provides checkbox list with search functionality.
	 *
	 * Features:
	 * - Multi-select checkboxes
	 * - Search/Mini filter
	 * - Select All / Clear All
	 * - Keyboard navigation
	 * - Dark mode support
	 * - Case sensitive/insensitive search
	 * - Custom value sorting
	 */
	import { onMount, onDestroy } from 'svelte';

	// Props (passed from AG Grid)
	export let params: SetFilterParams;

	// State
	let searchTerm: string = '';
	let selectedValues: Set<any> = new Set();
	let allValues: any[] = [];
	let filteredValues: any[] = [];
	let isSelectAll: boolean = true;
	let isIndeterminate: boolean = false;
	let searchInput: HTMLInputElement;
	let filterContainer: HTMLElement;
	let debounceTimer: ReturnType<typeof setTimeout> | null = null;
	let isDarkMode: boolean = false;

	// Extract params with defaults
	const {
		values = null,
		selectAllOnMiniFilter = false,
		excelMode = 'windows',
		caseSensitive = false,
		defaultToNothingSelected = false,
		suppressSelectAll = false,
		suppressMiniFilter = false,
		debounceMs = 300,
		comparator = null
	} = params;

	// AG Grid Filter interface implementation
	export function doesFilterPass(params: any): boolean {
		if (selectedValues.size === 0 || selectedValues.size === allValues.length) {
			return true; // No filter or all selected
		}

		const value = params.data[params.colDef.field];
		return selectedValues.has(value);
	}

	export function isFilterActive(): boolean {
		return selectedValues.size > 0 && selectedValues.size < allValues.length;
	}

	export function getModel(): any {
		if (!isFilterActive()) return null;
		return {
			filterType: 'set',
			values: Array.from(selectedValues)
		};
	}

	export function setModel(model: any): void {
		if (!model) {
			selectAll();
			return;
		}

		if (model.values) {
			selectedValues = new Set(model.values);
			updateSelectAllState();
			params.filterChangedCallback();
		}
	}

	export function afterGuiAttached(params?: IAfterGuiAttachedParams): void {
		if (!suppressMiniFilter && searchInput) {
			searchInput.focus();
		}
	}

	// Initialize values from column data
	function initializeValues(): void {
		if (values) {
			// Use predefined values
			allValues = [...values];
		} else {
			// Extract unique values from column
			const uniqueValues = new Set<any>();
			params.api.forEachNode((node) => {
				const value = node.data?.[params.colDef.field];
				if (value !== null && value !== undefined) {
					uniqueValues.add(value);
				}
			});
			allValues = Array.from(uniqueValues);
		}

		// Sort values
		if (comparator) {
			allValues.sort(comparator);
		} else {
			allValues.sort((a, b) => {
				const aStr = String(a);
				const bStr = String(b);
				return aStr.localeCompare(bStr, undefined, { numeric: true });
			});
		}

		// Initialize selection
		if (defaultToNothingSelected) {
			selectedValues = new Set();
			isSelectAll = false;
		} else {
			selectedValues = new Set(allValues);
			isSelectAll = true;
		}

		filteredValues = [...allValues];
	}

	// Search/filter values
	function filterValues(): void {
		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}

		debounceTimer = setTimeout(() => {
			if (!searchTerm.trim()) {
				filteredValues = [...allValues];
				return;
			}

			const term = caseSensitive ? searchTerm : searchTerm.toLowerCase();

			filteredValues = allValues.filter((value) => {
				const valueStr = caseSensitive ? String(value) : String(value).toLowerCase();
				return valueStr.includes(term);
			});

			if (selectAllOnMiniFilter) {
				// Select all matching values
				filteredValues.forEach((value) => selectedValues.add(value));
			}

			updateSelectAllState();
		}, debounceMs);
	}

	// Toggle select all
	function toggleSelectAll(): void {
		if (isSelectAll) {
			// Deselect all
			filteredValues.forEach((value) => selectedValues.delete(value));
		} else {
			// Select all
			filteredValues.forEach((value) => selectedValues.add(value));
		}

		updateSelectAllState();
		params.filterChangedCallback();
	}

	// Toggle individual value
	function toggleValue(value: any): void {
		if (selectedValues.has(value)) {
			selectedValues.delete(value);
		} else {
			selectedValues.add(value);
		}

		selectedValues = selectedValues; // Trigger reactivity
		updateSelectAllState();
		params.filterChangedCallback();
	}

	// Update select all state
	function updateSelectAllState(): void {
		const selectedCount = filteredValues.filter((v) => selectedValues.has(v)).length;
		const totalCount = filteredValues.length;

		isSelectAll = selectedCount === totalCount;
		isIndeterminate = selectedCount > 0 && selectedCount < totalCount;
	}

	// Select all values
	function selectAll(): void {
		selectedValues = new Set(allValues);
		isSelectAll = true;
		isIndeterminate = false;
		filteredValues = [...allValues];
		searchTerm = '';
		params.filterChangedCallback();
	}

	// Clear all selections
	function clearAll(): void {
		selectedValues.clear();
		selectedValues = selectedValues; // Trigger reactivity
		isSelectAll = false;
		isIndeterminate = false;
		params.filterChangedCallback();
	}

	// Handle keyboard navigation
	function handleKeyDown(event: KeyboardEvent): void {
		if (event.key === 'Enter') {
			toggleSelectAll();
		}
	}

	// Dark mode detection
	function updateDarkMode(): void {
		if (typeof document !== 'undefined') {
			isDarkMode = document.documentElement.classList.contains('dark');
		}
	}

	onMount(() => {
		initializeValues();
		updateDarkMode();

		// Watch for dark mode changes
		const observer = new MutationObserver(updateDarkMode);
		observer.observe(document.documentElement, {
			attributes: true,
			attributeFilter: ['class']
		});

		return () => observer.disconnect();
	});

	onDestroy(() => {
		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}
	});

	// Reactive updates
	$: {
		searchTerm;
		filterValues();
	}

	$: {
		selectedValues;
		updateSelectAllState();
	}
</script>

<div bind:this={filterContainer} class="set-filter" class:dark={isDarkMode}>
	<!-- Search box -->
	{#if !suppressMiniFilter}
		<div class="filter-search">
			<input
				bind:this={searchInput}
				bind:value={searchTerm}
				type="text"
				placeholder="Search..."
				class="search-input"
				aria-label="Search filter values"
			/>
			{#if searchTerm}
				<button
					class="clear-search"
					on:click={() => (searchTerm = '')}
					aria-label="Clear search"
				>
					✕
				</button>
			{/if}
		</div>
	{/if}

	<!-- Select All checkbox -->
	{#if !suppressSelectAll}
		<div class="filter-option select-all">
			<label class="checkbox-label">
				<input
					type="checkbox"
					checked={isSelectAll}
					indeterminate={isIndeterminate}
					on:change={toggleSelectAll}
					on:keydown={handleKeyDown}
					aria-label="Select all"
				/>
				<span class="checkbox-text">(Select All)</span>
			</label>
		</div>
		<div class="filter-separator"></div>
	{/if}

	<!-- Value list -->
	<div class="filter-values" role="listbox" aria-label="Filter values">
		{#if filteredValues.length === 0}
			<div class="no-values">No values found</div>
		{:else}
			{#each filteredValues as value}
				<div class="filter-option">
					<label class="checkbox-label">
						<input
							type="checkbox"
							checked={selectedValues.has(value)}
							on:change={() => toggleValue(value)}
							aria-label={String(value)}
						/>
						<span class="checkbox-text" title={String(value)}>
							{value === null || value === undefined ? '(Blanks)' : String(value)}
						</span>
					</label>
				</div>
			{/each}
		{/if}
	</div>

	<!-- Action buttons -->
	<div class="filter-actions">
		<button class="action-button" on:click={selectAll} aria-label="Select all">
			Select All
		</button>
		<button class="action-button" on:click={clearAll} aria-label="Clear all">
			Clear
		</button>
	</div>
</div>

<style>
	.set-filter {
		display: flex;
		flex-direction: column;
		min-width: 200px;
		max-width: 300px;
		min-height: 200px;
		max-height: 400px;
		background: white;
		border: 1px solid #e5e7eb;
		border-radius: 4px;
		font-size: 13px;
		overflow: hidden;
	}

	.filter-search {
		position: relative;
		padding: 8px;
		border-bottom: 1px solid #e5e7eb;
	}

	.search-input {
		width: 100%;
		padding: 6px 28px 6px 8px;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		font-size: 13px;
		outline: none;
		background: white;
		color: #374151;
	}

	.search-input:focus {
		border-color: #3b82f6;
		box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.1);
	}

	.clear-search {
		position: absolute;
		right: 12px;
		top: 50%;
		transform: translateY(-50%);
		width: 20px;
		height: 20px;
		padding: 0;
		border: none;
		background: transparent;
		color: #9ca3af;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
		border-radius: 3px;
		font-size: 14px;
		line-height: 1;
	}

	.clear-search:hover {
		background: #f3f4f6;
		color: #374151;
	}

	.filter-separator {
		height: 1px;
		background: #e5e7eb;
		margin: 0;
	}

	.select-all {
		padding: 8px;
		border-bottom: 1px solid #e5e7eb;
		font-weight: 500;
	}

	.filter-values {
		flex: 1;
		overflow-y: auto;
		padding: 4px 0;
	}

	.filter-option {
		padding: 6px 12px;
		cursor: pointer;
		transition: background 0.1s ease;
	}

	.filter-option:hover {
		background: #f3f4f6;
	}

	.checkbox-label {
		display: flex;
		align-items: center;
		gap: 8px;
		cursor: pointer;
		user-select: none;
	}

	.checkbox-label input[type='checkbox'] {
		width: 16px;
		height: 16px;
		cursor: pointer;
		accent-color: #3b82f6;
	}

	.checkbox-text {
		flex: 1;
		color: #374151;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.no-values {
		padding: 16px 12px;
		text-align: center;
		color: #9ca3af;
		font-style: italic;
	}

	.filter-actions {
		display: flex;
		gap: 4px;
		padding: 8px;
		border-top: 1px solid #e5e7eb;
	}

	.action-button {
		flex: 1;
		padding: 6px 12px;
		border: 1px solid #d1d5db;
		border-radius: 4px;
		background: white;
		color: #374151;
		font-size: 12px;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.action-button:hover {
		background: #f3f4f6;
		border-color: #9ca3af;
	}

	.action-button:active {
		background: #e5e7eb;
	}

	/* Scrollbar styling */
	.filter-values::-webkit-scrollbar {
		width: 8px;
	}

	.filter-values::-webkit-scrollbar-track {
		background: #f9fafb;
	}

	.filter-values::-webkit-scrollbar-thumb {
		background: #d1d5db;
		border-radius: 4px;
	}

	.filter-values::-webkit-scrollbar-thumb:hover {
		background: #9ca3af;
	}

	/* Dark mode */
	.set-filter.dark {
		background: #1f2937;
		border-color: #374151;
	}

	.dark .filter-search,
	.dark .select-all,
	.dark .filter-actions {
		border-color: #374151;
	}

	.dark .search-input {
		background: #111827;
		border-color: #4b5563;
		color: #e5e7eb;
	}

	.dark .search-input:focus {
		border-color: #3b82f6;
	}

	.dark .search-input::placeholder {
		color: #6b7280;
	}

	.dark .clear-search {
		color: #6b7280;
	}

	.dark .clear-search:hover {
		background: #374151;
		color: #e5e7eb;
	}

	.dark .filter-separator {
		background: #374151;
	}

	.dark .filter-option:hover {
		background: #374151;
	}

	.dark .checkbox-text {
		color: #e5e7eb;
	}

	.dark .no-values {
		color: #6b7280;
	}

	.dark .action-button {
		background: #374151;
		border-color: #4b5563;
		color: #e5e7eb;
	}

	.dark .action-button:hover {
		background: #4b5563;
		border-color: #6b7280;
	}

	.dark .action-button:active {
		background: #1f2937;
	}

	.dark .filter-values::-webkit-scrollbar-track {
		background: #111827;
	}

	.dark .filter-values::-webkit-scrollbar-thumb {
		background: #4b5563;
	}

	.dark .filter-values::-webkit-scrollbar-thumb:hover {
		background: #6b7280;
	}
</style>
