<script lang="ts">
	/**
	 * DOCX Viewer Plugin
	 *
	 * Uses docx-preview library to render Word documents.
	 * Supports styles, images, tables, lists.
	 */
	import { onMount } from 'svelte';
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
		zoom: 1
	};

	let containerEl: HTMLDivElement;
	let docxPreview: any = null;

	const zoomLevels = [0.5, 0.75, 1, 1.25, 1.5, 2];

	// Load JSZip (required dependency for docx-preview)
	const loadJSZip = async (): Promise<void> => {
		if ((window as any).JSZip) {
			return;
		}

		return new Promise((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js';
			script.onload = () => resolve();
			script.onerror = () => reject(new Error('Failed to load JSZip'));
			document.head.appendChild(script);
		});
	};

	// Load docx-preview from CDN
	const loadDocxPreview = async (): Promise<any> => {
		if ((window as any).docx) {
			return (window as any).docx;
		}

		// Load JSZip first (required dependency)
		await loadJSZip();

		return new Promise((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://unpkg.com/docx-preview@0.1.20/dist/docx-preview.min.js';
			script.onload = () => {
				resolve((window as any).docx);
			};
			script.onerror = () => reject(new Error('Failed to load docx-preview'));
			document.head.appendChild(script);
		});
	};

	const loadDocument = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			docxPreview = await loadDocxPreview();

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

			const blob = await response.blob();

			if (!containerEl) {
				throw new Error('Container not ready');
			}

			// Clear previous content
			containerEl.innerHTML = '';

			await docxPreview.renderAsync(blob, containerEl, null, {
				className: 'docx-wrapper',
				inWrapper: true,
				ignoreWidth: false,
				ignoreHeight: false,
				ignoreFonts: false,
				breakPages: true,
				ignoreLastRenderedPageBreak: true,
				experimental: true,
				trimXmlDeclaration: true,
				useBase64URL: true,
				renderHeaders: true,
				renderFooters: true,
				renderFootnotes: true,
				renderEndnotes: true
			});

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load document';
			onError?.(e);
		}
	};

	const zoomIn = () => {
		const currentIdx = zoomLevels.findIndex((z) => z >= (state.zoom ?? 1));
		if (currentIdx < zoomLevels.length - 1) {
			state.zoom = zoomLevels[currentIdx + 1];
		}
	};

	const zoomOut = () => {
		const currentIdx = zoomLevels.findIndex((z) => z >= (state.zoom ?? 1));
		if (currentIdx > 0) {
			state.zoom = zoomLevels[currentIdx - 1];
		}
	};

	onMount(() => {
		loadDocument();
	});
</script>

<div class="docx-viewer" style="height: {height}">
	{#if showToolbar && !state.loading && !state.error}
		<div class="toolbar">
			<!-- Zoom controls -->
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

			<div class="separator" />

			<!-- Download -->
			<button on:click={() => window.open(file.url, '_blank')} title="Download Document">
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
				<span>Loading document...</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span>📘</span>
				<span>{state.error}</span>
				<button class="retry-btn" on:click={loadDocument}>Retry</button>
			</div>
		{/if}

		<div
			class="docx-container"
			class:hidden={state.loading || state.error}
			bind:this={containerEl}
			style="transform: scale({state.zoom}); transform-origin: top center;"
		/>
	</div>
</div>

<style>
	.docx-viewer {
		display: flex;
		flex-direction: column;
		background: var(--color-gray-100, #f3f4f6);
		border-radius: 8px;
		overflow: hidden;
	}

	:global(.dark) .docx-viewer {
		background: var(--color-gray-800, #1f2937);
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: var(--color-gray-200, #e5e7eb);
		border-bottom: 1px solid var(--color-gray-300, #d1d5db);
	}

	:global(.dark) .toolbar {
		background: var(--color-gray-700, #374151);
		border-bottom-color: var(--color-gray-600, #4b5563);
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
		color: var(--color-gray-600, #4b5563);
		cursor: pointer;
		transition: all 0.2s;
	}

	:global(.dark) .toolbar button {
		color: var(--color-gray-300, #d1d5db);
	}

	.toolbar button:hover:not(:disabled) {
		background: var(--color-gray-300, #d1d5db);
		color: var(--color-gray-900, #111827);
	}

	:global(.dark) .toolbar button:hover:not(:disabled) {
		background: var(--color-gray-600, #4b5563);
		color: white;
	}

	.toolbar button:disabled {
		opacity: 0.4;
		cursor: not-allowed;
	}

	.zoom-level {
		min-width: 50px;
		text-align: center;
		font-size: 0.875rem;
		color: var(--color-gray-600, #4b5563);
	}

	:global(.dark) .zoom-level {
		color: var(--color-gray-300, #d1d5db);
	}

	.separator {
		width: 1px;
		height: 20px;
		background: var(--color-gray-300, #d1d5db);
		margin: 0 0.5rem;
	}

	:global(.dark) .separator {
		background: var(--color-gray-600, #4b5563);
	}

	.content {
		flex: 1;
		overflow: auto;
		position: relative;
	}

	.docx-container {
		min-height: 100%;
		padding: 1rem;
		transition: transform 0.2s ease;
	}

	.docx-container.hidden {
		display: none;
	}

	/* docx-preview styles override */
	:global(.docx-wrapper) {
		background: white;
		padding: 2rem;
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
		margin: 0 auto;
		max-width: 900px;
	}

	:global(.docx-wrapper > section.docx) {
		padding: 1rem;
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
		background: inherit;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid var(--color-gray-300, #d1d5db);
		border-top-color: var(--color-blue-600, #2563eb);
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
		background: var(--color-blue-600, #2563eb);
		color: white;
		border: none;
		border-radius: 4px;
		cursor: pointer;
	}

	.retry-btn:hover {
		background: var(--color-blue-700, #1d4ed8);
	}
</style>
