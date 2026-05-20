<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { createGrid, type GridApi, type GridOptions } from 'ag-grid-community';

	// Props
	export let token: string = '';

	// State
	let loading = false;
	let error: string | null = null;
	let apis: any[] = [];
	let testingApi: string | null = null;
	let testResult: any = null;

	// AG Grid
	let gridContainer: HTMLElement;
	let gridApi: GridApi | null = null;

	// Dark mode detection
	let isDarkMode = false;
	$: {
		if (typeof document !== 'undefined') {
			isDarkMode = document.documentElement.classList.contains('dark');
		}
	}

	const columnDefs = [
		{
			field: 'api_name',
			headerName: 'API Name',
			width: 150,
			sortable: true,
			filter: true
		},
		{
			field: 'api_endpoint',
			headerName: 'Endpoint',
			flex: 1,
			sortable: true,
			filter: true
		},
		{
			field: 'http_method',
			headerName: 'Method',
			width: 90,
			sortable: true,
			cellStyle: (params: any) => {
				const method = params.value;
				const colors: Record<string, string> = {
					GET: '#22c55e',
					POST: '#3b82f6',
					PUT: '#f59e0b',
					DELETE: '#ef4444'
				};
				return { color: colors[method] || '#9ca3af', fontWeight: 'bold' };
			}
		},
		{
			field: 'description',
			headerName: 'Description',
			flex: 1,
			sortable: true,
			filter: true
		},
		{
			field: 'last_test_status',
			headerName: 'Last Test',
			width: 100,
			cellRenderer: (params: any) => {
				const status = params.value;
				if (!status) return '<span class="text-gray-400">-</span>';
				const color = status === 'success' ? 'text-green-500' : 'text-red-500';
				const icon = status === 'success' ? '✓' : '✗';
				return `<span class="${color}">${icon} ${status}</span>`;
			}
		},
		{
			field: 'last_test_at',
			headerName: 'Tested At',
			width: 150,
			valueFormatter: (params: any) => {
				if (!params.value) return '-';
				return new Date(params.value).toLocaleString();
			}
		},
		{
			headerName: 'Actions',
			width: 120,
			cellRenderer: (params: any) => {
				const apiName = params.data.api_name;
				return `
					<button
						class="test-btn px-2 py-1 text-xs bg-blue-500 hover:bg-blue-600 text-white rounded"
						data-api="${apiName}"
					>
						Test API
					</button>
				`;
			}
		}
	];

	const gridOptions: GridOptions = {
		theme: 'legacy',  // Use legacy CSS themes
		columnDefs,
		rowData: [],
		defaultColDef: {
			resizable: true,
			suppressMovable: true
		},
		rowHeight: 40,
		headerHeight: 40,
		domLayout: 'autoHeight',
		suppressHorizontalScroll: false,
		onGridReady: (params) => {
			gridApi = params.api;
		},
		onCellClicked: (event) => {
			if (event.colDef.headerName === 'Actions') {
				const target = event.event?.target as HTMLElement;
				if (target?.classList.contains('test-btn')) {
					const apiName = target.getAttribute('data-api');
					if (apiName) {
						testApi(apiName);
					}
				}
			}
		}
	};

	function getAuthHeaders() {
		return {
			Authorization: `Bearer ${token || localStorage.getItem('token')}`,
			'Content-Type': 'application/json'
		};
	}

	async function loadApis() {
		loading = true;
		error = null;
		try {
			const response = await fetch('/api/v1/ragflow/api-registry', {
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			const data = await response.json();
			apis = data.apis || [];
			if (gridApi) {
				gridApi.setGridOption('rowData', apis);
			}
		} catch (err: any) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	async function testApi(apiName: string) {
		testingApi = apiName;
		testResult = null;
		try {
			const response = await fetch(`/api/v1/ragflow/api-registry/test/${apiName}`, {
				method: 'POST',
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			testResult = await response.json();
			// Reload to show updated test status
			await loadApis();
		} catch (err: any) {
			testResult = { status: 'failed', error: err.message };
		} finally {
			testingApi = null;
		}
	}

	async function generateWithLLM() {
		loading = true;
		error = null;
		try {
			const response = await fetch('/api/v1/ragflow/api-registry/generate', {
				method: 'POST',
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}`);
			}
			const data = await response.json();
			if (data.status === 'not_implemented') {
				error = data.message;
			} else {
				await loadApis();
			}
		} catch (err: any) {
			error = err.message;
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		if (gridContainer) {
			createGrid(gridContainer, gridOptions);
		}
		loadApis();
	});

	onDestroy(() => {
		if (gridApi) {
			gridApi.destroy();
		}
	});
</script>

<div class="ragflow-api-manager">
	<!-- Header -->
	<div class="flex items-center justify-between mb-4">
		<h3 class="text-lg font-semibold dark:text-white">RAGFlow API Registry</h3>
		<div class="flex gap-2">
			<button
				class="px-3 py-1.5 text-sm bg-gray-500 hover:bg-gray-600 text-white rounded disabled:opacity-50"
				on:click={loadApis}
				disabled={loading}
			>
				{loading ? 'Loading...' : 'Refresh'}
			</button>
			<button
				class="px-3 py-1.5 text-sm bg-purple-500 hover:bg-purple-600 text-white rounded disabled:opacity-50"
				on:click={generateWithLLM}
				disabled={loading}
				title="Generate API list using LLM"
			>
				Generate with LLM
			</button>
		</div>
	</div>

	<!-- Error message -->
	{#if error}
		<div class="mb-4 p-3 bg-red-100 dark:bg-red-900/30 border border-red-300 dark:border-red-700 rounded text-red-700 dark:text-red-300 text-sm">
			{error}
		</div>
	{/if}

	<!-- Test Result -->
	{#if testResult}
		<div class="mb-4 p-3 rounded text-sm {testResult.status === 'success' ? 'bg-green-100 dark:bg-green-900/30 border border-green-300 dark:border-green-700 text-green-700 dark:text-green-300' : 'bg-red-100 dark:bg-red-900/30 border border-red-300 dark:border-red-700 text-red-700 dark:text-red-300'}">
			<div class="flex justify-between items-center">
				<span class="font-medium">Test Result: {testResult.status}</span>
				{#if testResult.response_time_ms}
					<span class="text-xs">{testResult.response_time_ms}ms</span>
				{/if}
			</div>
			{#if testResult.error}
				<div class="mt-1 text-xs">{testResult.error}</div>
			{/if}
			{#if testResult.result}
				<details class="mt-2">
					<summary class="cursor-pointer text-xs">View Response</summary>
					<pre class="mt-1 p-2 bg-black/10 dark:bg-white/10 rounded text-xs overflow-auto max-h-40">{JSON.stringify(testResult.result, null, 2)}</pre>
				</details>
			{/if}
		</div>
	{/if}

	<!-- Testing indicator -->
	{#if testingApi}
		<div class="mb-4 p-3 bg-blue-100 dark:bg-blue-900/30 border border-blue-300 dark:border-blue-700 rounded text-blue-700 dark:text-blue-300 text-sm">
			Testing {testingApi}...
		</div>
	{/if}

	<!-- AG Grid -->
	<div
		bind:this={gridContainer}
		class="ag-theme-alpine {isDarkMode ? 'ag-theme-alpine-dark' : ''}"
		style="width: 100%; min-height: 200px;"
	></div>

	<!-- Stats -->
	<div class="mt-3 text-xs text-gray-500 dark:text-gray-400">
		{apis.length} APIs registered
	</div>
</div>

<style>
	.ragflow-api-manager {
		padding: 1rem;
	}

	:global(.ag-theme-alpine) {
		--ag-header-background-color: #f3f4f6;
		--ag-odd-row-background-color: #fafafa;
		--ag-row-hover-color: #e5e7eb;
	}

	:global(.ag-theme-alpine-dark) {
		--ag-background-color: #1f2937;
		--ag-header-background-color: #374151;
		--ag-odd-row-background-color: #111827;
		--ag-row-hover-color: #4b5563;
		--ag-foreground-color: #e5e7eb;
	}
</style>
