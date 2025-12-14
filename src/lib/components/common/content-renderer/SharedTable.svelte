<script lang="ts">
	/**
	 * SharedTable - Unified Table Renderer
	 *
	 * Used by both Trilium Notebook and Chat Messages
	 * Features: Export, sorting, scrolling, responsive
	 *
	 * @version 1.0.0
	 */
	import { createEventDispatcher } from 'svelte';
	import type { TableConfig, TableExportOptions, RenderContext } from './types';

	export let html: string = '';
	export let config: TableConfig = {};
	export let context: RenderContext = { mode: 'chat', theme: 'light', editable: false };

	const dispatch = createEventDispatcher();

	// Default config
	const defaultConfig: TableConfig = {
		striped: true,
		bordered: true,
		hoverable: true,
		compact: false,
		stickyHeader: false,
		maxHeight: undefined,
		enableExport: true,
		enableSearch: false
	};

	$: mergedConfig = { ...defaultConfig, ...config };

	// Parse table HTML to extract data for export
	function parseTableData(): { headers: string[]; rows: string[][] } {
		const parser = new DOMParser();
		const doc = parser.parseFromString(html, 'text/html');
		const table = doc.querySelector('table');

		if (!table) return { headers: [], rows: [] };

		const headers: string[] = [];
		const rows: string[][] = [];

		// Extract headers
		const headerCells = table.querySelectorAll('thead th, tr:first-child th');
		headerCells.forEach((cell) => {
			headers.push(cell.textContent?.trim() || '');
		});

		// If no thead, use first row
		if (headers.length === 0) {
			const firstRow = table.querySelector('tr');
			if (firstRow) {
				firstRow.querySelectorAll('td, th').forEach((cell) => {
					headers.push(cell.textContent?.trim() || '');
				});
			}
		}

		// Extract data rows
		const dataRows = table.querySelectorAll('tbody tr, tr:not(:first-child)');
		dataRows.forEach((row) => {
			const cells: string[] = [];
			row.querySelectorAll('td, th').forEach((cell) => {
				cells.push(cell.textContent?.trim() || '');
			});
			if (cells.length > 0) {
				rows.push(cells);
			}
		});

		return { headers, rows };
	}

	function exportToCSV() {
		const { headers, rows } = parseTableData();

		const csvContent = [
			headers.join(','),
			...rows.map((row) =>
				row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(',')
			)
		].join('\n');

		const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
		const url = URL.createObjectURL(blob);
		const link = document.createElement('a');
		link.href = url;
		link.download = `table-export-${Date.now()}.csv`;
		link.click();
		URL.revokeObjectURL(url);

		dispatch('export', { format: 'csv', rows: rows.length });
	}

	function copyTable() {
		const { headers, rows } = parseTableData();
		const text = [headers.join('\t'), ...rows.map((row) => row.join('\t'))].join('\n');
		navigator.clipboard.writeText(text);
		dispatch('copy');
	}

	// CSS classes based on config
	$: tableClasses = [
		'shared-table',
		mergedConfig.striped && 'striped',
		mergedConfig.bordered && 'bordered',
		mergedConfig.hoverable && 'hoverable',
		mergedConfig.compact && 'compact',
		mergedConfig.stickyHeader && 'sticky-header',
		context.theme === 'dark' && 'dark-theme'
	]
		.filter(Boolean)
		.join(' ');
</script>

<div class="shared-table-container" style={mergedConfig.maxHeight ? `max-height: ${mergedConfig.maxHeight}` : ''}>
	{#if mergedConfig.enableExport}
		<div class="table-toolbar">
			<button
				class="toolbar-btn"
				on:click={copyTable}
				title="Copy table"
			>
				<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
					<rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
					<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
				</svg>
			</button>
			<button
				class="toolbar-btn"
				on:click={exportToCSV}
				title="Export CSV"
			>
				<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
					<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
					<polyline points="7 10 12 15 17 10"></polyline>
					<line x1="12" y1="15" x2="12" y2="3"></line>
				</svg>
				CSV
			</button>
		</div>
	{/if}

	<div class="table-wrapper {tableClasses}">
		{@html html}
	</div>
</div>

<style>
	.shared-table-container {
		position: relative;
		margin: 1rem 0;
	}

	.table-toolbar {
		display: flex;
		gap: 0.25rem;
		justify-content: flex-end;
		padding: 0.25rem;
		background: var(--color-bg-secondary, #f9fafb);
		border: 1px solid var(--color-border-light, #e5e7eb);
		border-bottom: none;
		border-radius: 0.375rem 0.375rem 0 0;
	}

	.toolbar-btn {
		display: flex;
		align-items: center;
		gap: 0.25rem;
		padding: 0.25rem 0.5rem;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #6b7280);
		background: transparent;
		border: none;
		border-radius: 0.25rem;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.toolbar-btn:hover {
		background: var(--color-bg-hover, #e5e7eb);
		color: var(--color-text-primary, #111827);
	}

	.table-wrapper {
		overflow-x: auto;
		max-width: 100%;
		scrollbar-width: thin;
		scrollbar-color: var(--color-scrollbar-thumb, #9ca3af) var(--color-scrollbar-track, #f3f4f6);
	}

	.table-wrapper::-webkit-scrollbar {
		height: 6px;
	}

	.table-wrapper::-webkit-scrollbar-track {
		background: var(--color-scrollbar-track, #f3f4f6);
		border-radius: 3px;
	}

	.table-wrapper::-webkit-scrollbar-thumb {
		background: var(--color-scrollbar-thumb, #9ca3af);
		border-radius: 3px;
	}

	/* Table styling via :global */
	.table-wrapper :global(table) {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.875rem;
		line-height: 1.4;
	}

	.table-wrapper :global(th),
	.table-wrapper :global(td) {
		padding: 0.5rem 0.75rem;
		text-align: left;
		min-width: 60px;
		max-width: 300px;
		word-wrap: break-word;
		overflow-wrap: break-word;
	}

	/* Bordered variant */
	.table-wrapper.bordered :global(th),
	.table-wrapper.bordered :global(td) {
		border: 1px solid var(--color-border-table, #d1d5db);
	}

	/* Header styling */
	.table-wrapper :global(th) {
		background: var(--color-bg-table-header, #f3f4f6);
		font-weight: 600;
		color: var(--color-text-primary, #111827);
	}

	/* Striped variant */
	.table-wrapper.striped :global(tbody tr:nth-child(even)) {
		background: var(--color-bg-table-stripe, #f9fafb);
	}

	/* Hoverable variant */
	.table-wrapper.hoverable :global(tbody tr:hover) {
		background: var(--color-bg-hover, #e5e7eb);
	}

	/* Compact variant */
	.table-wrapper.compact :global(th),
	.table-wrapper.compact :global(td) {
		padding: 0.375rem 0.5rem;
		font-size: 0.8125rem;
	}

	/* Sticky header */
	.table-wrapper.sticky-header {
		max-height: 400px;
		overflow-y: auto;
	}

	.table-wrapper.sticky-header :global(thead) {
		position: sticky;
		top: 0;
		z-index: 1;
	}

	/* Dark theme */
	.table-wrapper.dark-theme :global(th) {
		background: var(--color-bg-table-header-dark, #374151);
		color: var(--color-text-primary-dark, #f9fafb);
	}

	.table-wrapper.dark-theme :global(td) {
		border-color: var(--color-border-table-dark, #4b5563);
	}

	.table-wrapper.dark-theme.striped :global(tbody tr:nth-child(even)) {
		background: var(--color-bg-table-stripe-dark, #1f2937);
	}

	.table-wrapper.dark-theme.hoverable :global(tbody tr:hover) {
		background: var(--color-bg-hover-dark, #374151);
	}

	/* Dark theme toolbar */
	.dark-theme .table-toolbar {
		background: var(--color-bg-secondary-dark, #1f2937);
		border-color: var(--color-border-dark, #374151);
	}

	.dark-theme .toolbar-btn {
		color: var(--color-text-secondary-dark, #9ca3af);
	}

	.dark-theme .toolbar-btn:hover {
		background: var(--color-bg-hover-dark, #374151);
		color: var(--color-text-primary-dark, #f9fafb);
	}
</style>
