<script lang="ts">
	/**
	 * PDF Viewer Plugin
	 *
	 * Uses PDF.js for rendering PDFs with toolbar controls.
	 * Supports zoom, page navigation, fullscreen.
	 */
	import { onMount, onDestroy, tick } from 'svelte';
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
		progress: 0,
		currentPage: 1,
		totalPages: 0,
		zoom: 1
	};

	let containerEl: HTMLDivElement;
	let canvasEl: HTMLCanvasElement;
	let pdfDoc: any = null;
	let pageRendering = false;
	let pageNumPending: number | null = null;

	const zoomLevels = [0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3];

	// Load PDF.js from CDN
	const loadPdfJs = async (): Promise<any> => {
		// Check if already loaded
		if ((window as any).pdfjsLib) {
			return (window as any).pdfjsLib;
		}

		return new Promise((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js';
			script.onload = () => {
				const pdfjsLib = (window as any).pdfjsLib;
				pdfjsLib.GlobalWorkerOptions.workerSrc =
					'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
				resolve(pdfjsLib);
			};
			script.onerror = () => reject(new Error('Failed to load PDF.js'));
			document.head.appendChild(script);
		});
	};

	const loadPdf = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			const pdfjsLib = await loadPdfJs();

			// Extract token from URL for authorization
			const url = new URL(file.url, window.location.origin);
			const token = url.searchParams.get('token');

			const loadingTask = pdfjsLib.getDocument({
				url: file.url,
				httpHeaders: token ? { Authorization: `Bearer ${token}` } : {}
			});

			loadingTask.onProgress = (progress: { loaded: number; total: number }) => {
				if (progress.total > 0) {
					state.progress = Math.round((progress.loaded / progress.total) * 100);
				}
			};

			pdfDoc = await loadingTask.promise;
			state.totalPages = pdfDoc.numPages;
			state.currentPage = 1;
			state.loading = false;

			// Wait for DOM to update so canvas is available
			await tick();

			// Render first page
			await renderPage(1);
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load PDF';
			onError?.(e);
		}
	};

	const renderPage = async (pageNum: number) => {
		if (!pdfDoc || !canvasEl) return;

		if (pageRendering) {
			pageNumPending = pageNum;
			return;
		}

		pageRendering = true;

		try {
			const page = await pdfDoc.getPage(pageNum);
			const scale = state.zoom ?? 1;
			const viewport = page.getViewport({ scale: scale * 1.5 }); // Higher quality

			const canvas = canvasEl;
			const ctx = canvas.getContext('2d');

			canvas.height = viewport.height;
			canvas.width = viewport.width;

			await page.render({
				canvasContext: ctx,
				viewport: viewport
			}).promise;

			pageRendering = false;

			if (pageNumPending !== null) {
				const pending = pageNumPending;
				pageNumPending = null;
				await renderPage(pending);
			}
		} catch (e: any) {
			pageRendering = false;
			console.error('Error rendering page:', e);
		}
	};

	const goToPage = (pageNum: number) => {
		if (!pdfDoc) return;
		if (pageNum < 1 || pageNum > state.totalPages!) return;
		state.currentPage = pageNum;
		renderPage(pageNum);
	};

	const prevPage = () => goToPage((state.currentPage ?? 1) - 1);
	const nextPage = () => goToPage((state.currentPage ?? 1) + 1);

	const zoomIn = () => {
		const currentIdx = zoomLevels.findIndex((z) => z >= (state.zoom ?? 1));
		if (currentIdx < zoomLevels.length - 1) {
			state.zoom = zoomLevels[currentIdx + 1];
			renderPage(state.currentPage ?? 1);
		}
	};

	const zoomOut = () => {
		const currentIdx = zoomLevels.findIndex((z) => z >= (state.zoom ?? 1));
		if (currentIdx > 0) {
			state.zoom = zoomLevels[currentIdx - 1];
			renderPage(state.currentPage ?? 1);
		}
	};

	const handleKeydown = (e: KeyboardEvent) => {
		if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
			e.preventDefault();
			prevPage();
		} else if (e.key === 'ArrowRight' || e.key === 'PageDown') {
			e.preventDefault();
			nextPage();
		} else if (e.key === '+' || e.key === '=') {
			e.preventDefault();
			zoomIn();
		} else if (e.key === '-') {
			e.preventDefault();
			zoomOut();
		}
	};

	onMount(() => {
		loadPdf();
		window.addEventListener('keydown', handleKeydown);
	});

	onDestroy(() => {
		window.removeEventListener('keydown', handleKeydown);
		if (pdfDoc) {
			pdfDoc.destroy();
		}
	});
</script>

<div class="pdf-viewer" style="height: {height}">
	{#if showToolbar && !state.loading && !state.error}
		<div class="toolbar">
			<!-- Page navigation -->
			<div class="toolbar-group">
				<button on:click={prevPage} disabled={state.currentPage === 1} title="Previous Page">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M15 19l-7-7 7-7"
						/>
					</svg>
				</button>
				<span class="page-info">
					<input
						type="number"
						min="1"
						max={state.totalPages}
						value={state.currentPage}
						on:change={(e) => goToPage(parseInt(e.currentTarget.value))}
						class="page-input"
					/>
					<span>/ {state.totalPages}</span>
				</span>
				<button
					on:click={nextPage}
					disabled={state.currentPage === state.totalPages}
					title="Next Page"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M9 5l7 7-7 7"
						/>
					</svg>
				</button>
			</div>

			<div class="separator" />

			<!-- Zoom controls -->
			<div class="toolbar-group">
				<button on:click={zoomOut} disabled={state.zoom === zoomLevels[0]} title="Zoom Out">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 12H4" />
					</svg>
				</button>
				<span class="zoom-level">{Math.round((state.zoom ?? 1) * 100)}%</span>
				<button
					on:click={zoomIn}
					disabled={state.zoom === zoomLevels[zoomLevels.length - 1]}
					title="Zoom In"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M12 4v16m8-8H4"
						/>
					</svg>
				</button>
			</div>

			<div class="separator" />

			<!-- Download -->
			<button on:click={() => window.open(file.url, '_blank')} title="Download PDF">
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

	<div class="content" bind:this={containerEl}>
		{#if state.loading}
			<div class="loading">
				<div class="spinner" />
				<span>Loading PDF... {state.progress}%</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span>📕</span>
				<span>{state.error}</span>
				<button class="retry-btn" on:click={loadPdf}>Retry</button>
			</div>
		{:else}
			<div class="canvas-container">
				<canvas bind:this={canvasEl} />
			</div>
		{/if}
	</div>
</div>

<style>
	.pdf-viewer {
		display: flex;
		flex-direction: column;
		background: #525659;
		border-radius: 8px;
		overflow: hidden;
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: #323639;
		border-bottom: 1px solid #404346;
		flex-wrap: wrap;
	}

	.toolbar-group {
		display: flex;
		align-items: center;
		gap: 0.25rem;
	}

	.toolbar button {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		background: transparent;
		border: none;
		border-radius: 4px;
		color: #ccc;
		cursor: pointer;
		transition: all 0.2s;
	}

	.toolbar button:hover:not(:disabled) {
		background: #404346;
		color: white;
	}

	.toolbar button:disabled {
		opacity: 0.4;
		cursor: not-allowed;
	}

	.page-info {
		display: flex;
		align-items: center;
		gap: 0.25rem;
		color: #ccc;
		font-size: 0.875rem;
	}

	.page-input {
		width: 50px;
		padding: 0.25rem 0.5rem;
		background: #404346;
		border: 1px solid #525659;
		border-radius: 4px;
		color: white;
		text-align: center;
		font-size: 0.875rem;
	}

	.page-input:focus {
		outline: none;
		border-color: #2563eb;
	}

	.zoom-level {
		min-width: 50px;
		text-align: center;
		font-size: 0.875rem;
		color: #ccc;
	}

	.separator {
		width: 1px;
		height: 20px;
		background: #404346;
		margin: 0 0.5rem;
	}

	.content {
		flex: 1;
		overflow: auto;
		display: flex;
		align-items: flex-start;
		justify-content: center;
		padding: 1rem;
	}

	.canvas-container {
		box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
		background: white;
	}

	canvas {
		display: block;
	}

	.loading,
	.error {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		color: #888;
		height: 100%;
		width: 100%;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid #404346;
		border-top-color: #2563eb;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.error {
		color: #ef4444;
	}

	.error span:first-child {
		font-size: 3rem;
	}

	.retry-btn {
		margin-top: 0.5rem;
		padding: 0.5rem 1rem;
		background: #2563eb;
		color: white;
		border: none;
		border-radius: 4px;
		cursor: pointer;
	}

	.retry-btn:hover {
		background: #1d4ed8;
	}
</style>
