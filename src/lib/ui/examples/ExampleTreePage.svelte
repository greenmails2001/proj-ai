<script lang="ts">
	/**
	 * Example: How to create a new page with tree grid
	 *
	 * Copy this file and modify for your use case.
	 */
	import { onMount } from 'svelte';
	import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
	import { getTheme, injectThemeVariables } from '$lib/ui';
	import type { TreeNode } from '$lib/ui';

	// ==================== Data & State ====================

	let treeGrid: WebUITreeGrid;
	let loading = true;
	let data: any[] = [];
	let searchQuery = '';

	// Theme (auto-detect from document)
	$: isDarkMode = typeof document !== 'undefined' && document.documentElement.classList.contains('dark');

	// ==================== Column Definitions ====================

	// Define columns for the tree grid
	// Note: First column is always the tree column with expand/collapse icons
	const columnDefs = [
		{
			field: 'name',
			headerName: 'Name',
			flex: 2,
			minWidth: 200
		},
		{
			field: 'type',
			headerName: 'Type',
			width: 120
		},
		{
			field: 'status',
			headerName: 'Status',
			width: 100,
			cellRenderer: (params: any) => {
				const status = params.value;
				const color = status === 'active' ? '#10b981' : '#6b7280';
				return `<span style="color: ${color}">${status}</span>`;
			}
		},
		{
			field: 'count',
			headerName: 'Count',
			width: 80,
			type: 'numericColumn'
		}
	];

	// ==================== Data Loading ====================

	async function loadData() {
		loading = true;
		try {
			// Replace with your API call
			// const response = await fetch('/api/your-endpoint');
			// data = await response.json();

			// Example data
			data = [
				{ id: '1', parent_id: null, name: 'Root 1', type: 'folder', status: 'active', count: 10 },
				{ id: '2', parent_id: '1', name: 'Child 1.1', type: 'file', status: 'active', count: 5 },
				{ id: '3', parent_id: '1', name: 'Child 1.2', type: 'folder', status: 'inactive', count: 3 },
				{ id: '4', parent_id: '3', name: 'Child 1.2.1', type: 'file', status: 'active', count: 1 },
				{ id: '5', parent_id: null, name: 'Root 2', type: 'folder', status: 'active', count: 20 },
				{ id: '6', parent_id: '5', name: 'Child 2.1', type: 'file', status: 'active', count: 8 }
			];
		} catch (error) {
			console.error('Failed to load data:', error);
		} finally {
			loading = false;
		}
	}

	// ==================== Event Handlers ====================

	function handleNodeSelect(event: CustomEvent) {
		const { node, path, selected } = event.detail;
		console.log('Node selected:', node.data.name, 'Path:', path);

		// Do something with selected node
		// e.g., load details, navigate, etc.
	}

	function handleNodeExpand(event: CustomEvent) {
		const { node, expanded, expandedIds } = event.detail;
		console.log('Node expanded:', node.data.name, 'Expanded:', expanded);
	}

	function handleSearch() {
		if (treeGrid && searchQuery) {
			const results = treeGrid.search(searchQuery);
			console.log('Search results:', results.length);

			// Optionally select first result
			if (results.length > 0) {
				treeGrid.selectNode(results[0].id);
				treeGrid.expandToNode(results[0].id);
			}
		}
	}

	function handleExpandAll() {
		treeGrid?.expandAll();
	}

	function handleCollapseAll() {
		treeGrid?.collapseAll();
	}

	function handleExport() {
		// Get all visible data
		const visibleData = treeGrid?.getVisibleNodes() || [];
		const csv = visibleData.map(n => `${n.data.name},${n.data.type},${n.data.status}`).join('\n');
		console.log('Export:', csv);

		// Download as CSV
		const blob = new Blob([`Name,Type,Status\n${csv}`], { type: 'text/csv' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = 'tree-export.csv';
		a.click();
	}

	// ==================== Lifecycle ====================

	onMount(() => {
		loadData();
	});
</script>

<div class="page-container" class:dark={isDarkMode}>
	<!-- Page Header -->
	<div class="page-header">
		<h1>Example Tree Page</h1>
		<p class="subtitle">Demonstrates how to use WebUITreeGrid with shared UI library</p>
	</div>

	<!-- Toolbar -->
	<div class="toolbar">
		<div class="search-box">
			<input
				type="text"
				placeholder="Search..."
				bind:value={searchQuery}
				on:keydown={(e) => e.key === 'Enter' && handleSearch()}
			/>
			<button on:click={handleSearch}>Search</button>
		</div>

		<div class="actions">
			<button on:click={handleExpandAll}>Expand All</button>
			<button on:click={handleCollapseAll}>Collapse All</button>
			<button on:click={handleExport}>Export CSV</button>
			<button on:click={loadData}>Refresh</button>
		</div>
	</div>

	<!-- Tree Grid -->
	<div class="grid-container">
		{#if loading}
			<div class="loading">Loading...</div>
		{:else}
			<WebUITreeGrid
				bind:this={treeGrid}
				gridId="example-tree"
				rowData={data}
				nodeIdField="id"
				parentIdField="parent_id"
				labelField="name"
				columnDefs={columnDefs}
				defaultExpandLevel={1}
				height="500px"
				enableSearch={true}
				enableKeyboardNav={true}
				persistState={true}
				ariaLabel="Example tree data"
				on:nodeSelect={handleNodeSelect}
				on:nodeExpand={handleNodeExpand}
			/>
		{/if}
	</div>
</div>

<style>
	.page-container {
		padding: 24px;
		max-width: 1200px;
		margin: 0 auto;
	}

	.page-header {
		margin-bottom: 24px;
	}

	.page-header h1 {
		margin: 0 0 8px 0;
		font-size: 24px;
		font-weight: 600;
		color: #111827;
	}

	.dark .page-header h1 {
		color: #f9fafb;
	}

	.subtitle {
		margin: 0;
		color: #6b7280;
	}

	.dark .subtitle {
		color: #9ca3af;
	}

	.toolbar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 16px;
		gap: 16px;
		flex-wrap: wrap;
	}

	.search-box {
		display: flex;
		gap: 8px;
	}

	.search-box input {
		padding: 8px 12px;
		border: 1px solid #d1d5db;
		border-radius: 6px;
		font-size: 14px;
		width: 200px;
	}

	.dark .search-box input {
		background: #374151;
		border-color: #4b5563;
		color: #f9fafb;
	}

	.actions {
		display: flex;
		gap: 8px;
	}

	button {
		padding: 8px 16px;
		border: 1px solid #d1d5db;
		border-radius: 6px;
		background: white;
		font-size: 14px;
		cursor: pointer;
		transition: background-color 0.15s;
	}

	button:hover {
		background: #f3f4f6;
	}

	.dark button {
		background: #374151;
		border-color: #4b5563;
		color: #f9fafb;
	}

	.dark button:hover {
		background: #4b5563;
	}

	.grid-container {
		border: 1px solid #e5e7eb;
		border-radius: 8px;
		overflow: hidden;
	}

	.dark .grid-container {
		border-color: #374151;
	}

	.loading {
		display: flex;
		align-items: center;
		justify-content: center;
		height: 500px;
		color: #6b7280;
	}
</style>
