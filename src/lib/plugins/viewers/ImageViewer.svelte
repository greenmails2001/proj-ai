<script lang="ts">
	/**
	 * Image Viewer Plugin
	 *
	 * Native browser image preview with zoom and pan.
	 */
	import { onMount, onDestroy } from 'svelte';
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

	let imageEl: HTMLImageElement;
	let containerEl: HTMLDivElement;
	let imageSrc: string = '';

	const zoomLevels = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3, 4];

	const loadImage = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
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
			imageSrc = URL.createObjectURL(blob);
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load image';
			onError?.(e);
		}
	};

	const handleLoad = () => {
		state.loading = false;
		state.progress = 100;
		onLoadComplete?.();
	};

	const handleError = () => {
		state.loading = false;
		state.error = 'Failed to load image';
		onError?.(new Error(state.error));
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

	const resetZoom = () => {
		state.zoom = 1;
	};

	const fitToContainer = () => {
		if (!imageEl || !containerEl) return;
		const containerRect = containerEl.getBoundingClientRect();
		const scaleX = containerRect.width / imageEl.naturalWidth;
		const scaleY = containerRect.height / imageEl.naturalHeight;
		state.zoom = Math.min(scaleX, scaleY, 1) * 0.95;
	};

	onMount(() => {
		loadImage();
	});

	onDestroy(() => {
		if (imageSrc) {
			URL.revokeObjectURL(imageSrc);
		}
	});
</script>

<div class="image-viewer" style="height: {height}">
	{#if showToolbar}
		<div class="toolbar">
			<button on:click={zoomOut} title="Zoom Out" disabled={state.zoom === zoomLevels[0]}>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 12H4" />
				</svg>
			</button>
			<span class="zoom-level">{Math.round((state.zoom ?? 1) * 100)}%</span>
			<button
				on:click={zoomIn}
				title="Zoom In"
				disabled={state.zoom === zoomLevels[zoomLevels.length - 1]}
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
			<button on:click={fitToContainer} title="Fit to Window">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4"
					/>
				</svg>
			</button>
			<button on:click={resetZoom} title="Reset Zoom">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
					/>
				</svg>
			</button>
		</div>
	{/if}

	<div class="content" bind:this={containerEl}>
		{#if state.loading}
			<div class="loading">
				<div class="spinner" />
				<span>Loading image...</span>
			</div>
		{/if}

		{#if state.error}
			<div class="error">
				<span>❌</span>
				<span>{state.error}</span>
			</div>
		{:else}
			<div class="image-container" style="transform: scale({state.zoom})">
				{#if imageSrc}
					<img
						bind:this={imageEl}
						src={imageSrc}
						alt={file.title || file.filename}
						on:load={handleLoad}
						on:error={handleError}
						class:hidden={state.loading}
						draggable="false"
					/>
				{/if}
			</div>
		{/if}
	</div>
</div>

<style>
	.image-viewer {
		display: flex;
		flex-direction: column;
		background: #1a1a1a;
		border-radius: 8px;
		overflow: hidden;
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: #2a2a2a;
		border-bottom: 1px solid #3a3a3a;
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
		background: #3a3a3a;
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
		color: #ccc;
	}

	.separator {
		width: 1px;
		height: 20px;
		background: #3a3a3a;
		margin: 0 0.5rem;
	}

	.content {
		flex: 1;
		overflow: auto;
		display: flex;
		align-items: center;
		justify-content: center;
		position: relative;
	}

	.image-container {
		transition: transform 0.2s ease;
		transform-origin: center center;
	}

	.image-container img {
		max-width: none;
		display: block;
		user-select: none;
	}

	.image-container img.hidden {
		visibility: hidden;
		position: absolute;
	}

	.loading,
	.error {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1rem;
		color: #888;
	}

	.spinner {
		width: 32px;
		height: 32px;
		border: 3px solid #3a3a3a;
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
</style>
