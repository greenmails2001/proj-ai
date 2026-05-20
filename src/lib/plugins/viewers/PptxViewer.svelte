<script lang="ts">
	/**
	 * PPTX Viewer Plugin
	 *
	 * Renders PowerPoint presentations as slides.
	 * Uses pptxjs library for parsing and rendering.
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
		currentPage: 1,
		totalPages: 0
	};

	let containerEl: HTMLDivElement;
	let slidesHtml: string[] = [];

	// Load pptxjs from CDN
	const loadPptxJs = async (): Promise<void> => {
		if ((window as any).pptxjs) {
			return;
		}

		// Load jQuery first (pptxjs dependency)
		if (!(window as any).jQuery) {
			await new Promise<void>((resolve, reject) => {
				const script = document.createElement('script');
				script.src = 'https://code.jquery.com/jquery-3.7.1.min.js';
				script.onload = () => resolve();
				script.onerror = () => reject(new Error('Failed to load jQuery'));
				document.head.appendChild(script);
			});
		}

		// Load JSZip
		if (!(window as any).JSZip) {
			await new Promise<void>((resolve, reject) => {
				const script = document.createElement('script');
				script.src = 'https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js';
				script.onload = () => resolve();
				script.onerror = () => reject(new Error('Failed to load JSZip'));
				document.head.appendChild(script);
			});
		}

		// Load pptxjs
		await new Promise<void>((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://nicknisi.github.io/pptxjs/js/pptxjs.min.js';
			script.onload = () => resolve();
			script.onerror = () => reject(new Error('Failed to load pptxjs'));
			document.head.appendChild(script);
		});

		// Load pptxjs CSS
		const link = document.createElement('link');
		link.rel = 'stylesheet';
		link.href = 'https://nicknisi.github.io/pptxjs/css/pptxjs.css';
		document.head.appendChild(link);
	};

	const loadPresentation = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			await loadPptxJs();

			const $ = (window as any).jQuery;

			if (!containerEl) {
				throw new Error('Container not ready');
			}

			// Clear previous content
			containerEl.innerHTML = '<div id="pptx-result"></div>';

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

			// Use pptxjs to render
			$('#pptx-result').pptxToHtml({
				pptxFileUrl: URL.createObjectURL(blob),
				slidesScale: 100,
				slideMode: true,
				keyBoardShortCut: false,
				slideModeConfig: {
					first: 1,
					nav: false,
					showPlayPauseBtn: false,
					showFullscreenBtn: true,
					showSlideNum: true,
					autoSlide: 0,
					randomAutoSlide: false,
					loop: false,
					background: '#000'
				}
			});

			// Wait for rendering to complete
			await new Promise((resolve) => setTimeout(resolve, 500));

			// Count slides
			const slideCount = $('#pptx-result .slide').length;
			state.totalPages = slideCount || 1;
			state.currentPage = 1;

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load presentation';

			// Fallback: offer download
			if (containerEl) {
				containerEl.innerHTML = '';
			}

			onError?.(e);
		}
	};

	const goToSlide = (slideNum: number) => {
		if (slideNum < 1 || slideNum > state.totalPages!) return;

		state.currentPage = slideNum;

		const $ = (window as any).jQuery;
		if ($ && $.fn.pptxToHtml) {
			// Navigate to slide using pptxjs API
			$('#pptx-result').trigger('slideGoto', [slideNum]);
		}
	};

	const prevSlide = () => goToSlide((state.currentPage ?? 1) - 1);
	const nextSlide = () => goToSlide((state.currentPage ?? 1) + 1);

	onMount(() => {
		loadPresentation();
	});
</script>

<div class="pptx-viewer" style="height: {height}">
	{#if showToolbar && !state.loading && !state.error}
		<div class="toolbar">
			<!-- Slide navigation -->
			<button on:click={prevSlide} disabled={state.currentPage === 1} title="Previous Slide">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 19l-7-7 7-7"
					/>
				</svg>
			</button>
			<span class="slide-info"> Slide {state.currentPage} / {state.totalPages} </span>
			<button
				on:click={nextSlide}
				disabled={state.currentPage === state.totalPages}
				title="Next Slide"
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

			<div class="spacer" />

			<!-- Download -->
			<button on:click={() => window.open(file.url, '_blank')} title="Download Presentation">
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
				<span>Loading presentation...</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span>📙</span>
				<span>{state.error}</span>
				<p class="error-hint">PowerPoint files may require download for full viewing</p>
				<button class="download-btn" on:click={() => window.open(file.url, '_blank')}>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
						/>
					</svg>
					Download
				</button>
			</div>
		{/if}

		<div class="pptx-container" class:hidden={state.loading || state.error} bind:this={containerEl} />
	</div>
</div>

<style>
	.pptx-viewer {
		display: flex;
		flex-direction: column;
		background: #2d2d2d;
		border-radius: 8px;
		overflow: hidden;
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: #1a1a1a;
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

	.slide-info {
		font-size: 0.875rem;
		color: #ccc;
		min-width: 100px;
		text-align: center;
	}

	.spacer {
		flex: 1;
	}

	.content {
		flex: 1;
		overflow: auto;
		display: flex;
		align-items: center;
		justify-content: center;
		position: relative;
	}

	.pptx-container {
		width: 100%;
		height: 100%;
	}

	.pptx-container.hidden {
		display: none;
	}

	/* pptxjs override styles */
	:global(.pptx-wrapper) {
		background: #2d2d2d !important;
	}

	:global(.pptx-wrapper .slide) {
		margin: 0 auto;
		box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.3);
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
		color: #888;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid #3a3a3a;
		border-top-color: #f97316;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.error {
		color: #ccc;
	}

	.error span:first-child {
		font-size: 3rem;
	}

	.error-hint {
		font-size: 0.875rem;
		color: #888;
	}

	.download-btn {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin-top: 0.5rem;
		padding: 0.5rem 1rem;
		background: #f97316;
		color: white;
		border: none;
		border-radius: 4px;
		cursor: pointer;
	}

	.download-btn:hover {
		background: #ea580c;
	}
</style>
