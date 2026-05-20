<script lang="ts">
	/**
	 * XLSX Viewer Plugin
	 *
	 * Uses SheetJS (xlsx) library to render Excel spreadsheets.
	 * Displays as HTML table with sheet tabs.
	 */
	import { onMount, tick } from 'svelte';
	import type { ViewerProps, PreviewState } from '../types';

	export let file: ViewerProps['file'];
	export let height: string = '100%';
	export let showToolbar: boolean = true;
	export let onLoadStart: ViewerProps['onLoadStart'] = undefined;
	export let onLoadComplete: ViewerProps['onLoadComplete'] = undefined;
	export let onError: ViewerProps['onError'] = undefined;

	let state: PreviewState = {
		loading: true,
		error: null,
		progress: 0
	};

	let workbook: any = null;
	let sheetNames: string[] = [];
	let currentSheet: string = '';
	let tableHtml: string = '';

	// Load SheetJS from CDN
	const loadXlsx = async (): Promise<any> => {
		if ((window as any).XLSX) {
			return (window as any).XLSX;
		}

		return new Promise((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://cdn.sheetjs.com/xlsx-0.20.1/package/dist/xlsx.full.min.js';
			script.onload = () => {
				resolve((window as any).XLSX);
			};
			script.onerror = () => reject(new Error('Failed to load SheetJS'));
			document.head.appendChild(script);
		});
	};

	const loadSpreadsheet = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			const XLSX = await loadXlsx();

			// Extract token from URL for authorization
			const url = new URL(file.url, window.location.origin);
			const token = url.searchParams.get('token');

			const headers: HeadersInit = {};
			if (token) {
				headers['Authorization'] = `Bearer ${token}`;
			}

			const response = await fetch(file.url, { headers });
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}: ${response.statusText}`);
			}

			// Check content type - backend may return JSON with file info
			const contentType = response.headers.get('content-type') || '';
			let arrayBuffer: ArrayBuffer;

			if (contentType.includes('application/json')) {
				// Backend returned JSON, need to fetch the actual file via /view endpoint
				const urlObj = new URL(file.url, window.location.origin);
				const viewUrl = file.url.replace('/content', '/view');
				const viewResponse = await fetch(viewUrl, { headers });
				if (!viewResponse.ok) {
					throw new Error(`HTTP ${viewResponse.status}: ${viewResponse.statusText}`);
				}
				arrayBuffer = await viewResponse.arrayBuffer();
			} else {
				arrayBuffer = await response.arrayBuffer();
			}

			workbook = XLSX.read(arrayBuffer, { type: 'array' });

			sheetNames = workbook.SheetNames;
			if (sheetNames.length > 0) {
				currentSheet = sheetNames[0];
				renderSheet(currentSheet);
				await tick(); // Ensure Svelte updates DOM before hiding loading
			}

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load spreadsheet';
			onError?.(e);
		}
	};

	const renderSheet = (sheetName: string) => {
		if (!workbook) return;

		const XLSX = (window as any).XLSX;
		const worksheet = workbook.Sheets[sheetName];

		tableHtml = XLSX.utils.sheet_to_html(worksheet, {
			id: 'xlsx-table',
			editable: false
		});

		currentSheet = sheetName;
	};

	const selectSheet = (sheetName: string) => {
		renderSheet(sheetName);
	};

	onMount(() => {
		loadSpreadsheet();
	});
</script>

<div class="xlsx-viewer" style="height: {height}">
	{#if showToolbar && !state.loading && !state.error && sheetNames.length > 0}
		<div class="toolbar">
			<!-- Sheet tabs -->
			<div class="sheet-tabs">
				{#each sheetNames as sheet}
					<button
						class="sheet-tab"
						class:active={currentSheet === sheet}
						on:click={() => selectSheet(sheet)}
					>
						{sheet}
					</button>
				{/each}
			</div>

			<div class="spacer" />

			<!-- Download -->
			<button class="icon-btn" on:click={() => window.open(file.url, '_blank')} title="Download">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
					/>
				</svg>
			</button>
		</div>
	{/if}

	<div class="content">
		{#if state.loading}
			<div class="loading">
				<div class="spinner" />
				<span>Loading spreadsheet...</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span>📗</span>
				<span>{state.error}</span>
				<button class="retry-btn" on:click={loadSpreadsheet}>Retry</button>
			</div>
		{:else}
			<div class="table-container">
				{@html tableHtml}
			</div>
		{/if}
	</div>
</div>

<style>
	.xlsx-viewer {
		display: flex;
		flex-direction: column;
		background: var(--color-gray-50, #f9fafb);
		border-radius: 8px;
		overflow: hidden;
	}

	:global(.dark) .xlsx-viewer {
		background: var(--color-gray-900, #111827);
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem;
		background: var(--color-gray-100, #f3f4f6);
		border-bottom: 1px solid var(--color-gray-200, #e5e7eb);
		overflow-x: auto;
	}

	:global(.dark) .toolbar {
		background: var(--color-gray-800, #1f2937);
		border-bottom-color: var(--color-gray-700, #374151);
	}

	.sheet-tabs {
		display: flex;
		gap: 0.25rem;
	}

	.sheet-tab {
		padding: 0.375rem 0.75rem;
		background: transparent;
		border: 1px solid var(--color-gray-300, #d1d5db);
		border-radius: 4px;
		font-size: 0.8125rem;
		color: var(--color-gray-600, #4b5563);
		cursor: pointer;
		transition: all 0.2s;
		white-space: nowrap;
	}

	:global(.dark) .sheet-tab {
		border-color: var(--color-gray-600, #4b5563);
		color: var(--color-gray-300, #d1d5db);
	}

	.sheet-tab:hover {
		background: var(--color-gray-200, #e5e7eb);
	}

	:global(.dark) .sheet-tab:hover {
		background: var(--color-gray-700, #374151);
	}

	.sheet-tab.active {
		background: var(--color-green-600, #16a34a);
		border-color: var(--color-green-600, #16a34a);
		color: white;
	}

	.spacer {
		flex: 1;
	}

	.icon-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		background: transparent;
		border: none;
		border-radius: 4px;
		color: var(--color-gray-600, #4b5563);
		cursor: pointer;
	}

	:global(.dark) .icon-btn {
		color: var(--color-gray-300, #d1d5db);
	}

	.icon-btn:hover {
		background: var(--color-gray-200, #e5e7eb);
	}

	:global(.dark) .icon-btn:hover {
		background: var(--color-gray-700, #374151);
	}

	.content {
		flex: 1;
		overflow: auto;
		position: relative;
	}

	.table-container {
		padding: 1rem;
		min-width: max-content;
	}

	/* Table styles */
	:global(#xlsx-table) {
		border-collapse: collapse;
		font-size: 0.8125rem;
		font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
	}

	:global(#xlsx-table td),
	:global(#xlsx-table th) {
		border: 1px solid var(--color-gray-300, #d1d5db);
		padding: 0.375rem 0.5rem;
		text-align: left;
		white-space: nowrap;
		max-width: 300px;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	:global(.dark #xlsx-table td),
	:global(.dark #xlsx-table th) {
		border-color: var(--color-gray-600, #4b5563);
	}

	:global(#xlsx-table th) {
		background: var(--color-gray-100, #f3f4f6);
		font-weight: 600;
	}

	:global(.dark #xlsx-table th) {
		background: var(--color-gray-800, #1f2937);
	}

	:global(#xlsx-table tr:nth-child(even) td) {
		background: var(--color-gray-50, #f9fafb);
	}

	:global(.dark #xlsx-table tr:nth-child(even) td) {
		background: var(--color-gray-800, #1f2937);
	}

	:global(#xlsx-table tr:hover td) {
		background: var(--color-blue-50, #eff6ff);
	}

	:global(.dark #xlsx-table tr:hover td) {
		background: var(--color-blue-900, #1e3a5f);
	}

	.loading,
	.error {
		position: absolute;
		inset: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		color: var(--color-gray-500, #6b7280);
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid var(--color-gray-300, #d1d5db);
		border-top-color: var(--color-green-600, #16a34a);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.error {
		color: var(--color-red-500, #ef4444);
	}

	.error span:first-child {
		font-size: 3rem;
	}

	.retry-btn {
		margin-top: 0.5rem;
		padding: 0.5rem 1rem;
		background: var(--color-green-600, #16a34a);
		color: white;
		border: none;
		border-radius: 4px;
		cursor: pointer;
	}

	.retry-btn:hover {
		background: var(--color-green-700, #15803d);
	}
</style>
