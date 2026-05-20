<script lang="ts">
	/**
	 * Video Viewer Plugin
	 *
	 * Native HTML5 video player with controls.
	 */
	import { onMount, onDestroy } from 'svelte';
	import type { ViewerProps, PreviewState } from '../types';

	export let file: ViewerProps['file'];
	export let height: string = '100%';
	export let onLoadStart: ViewerProps['onLoadStart'] = undefined;
	export let onLoadComplete: ViewerProps['onLoadComplete'] = undefined;
	export let onError: ViewerProps['onError'] = undefined;

	let state: PreviewState = {
		loading: true,
		error: null,
		progress: 0
	};

	let videoEl: HTMLVideoElement;
	let videoSrc: string = '';

	const loadVideo = async () => {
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
			videoSrc = URL.createObjectURL(blob);
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load video';
			onError?.(e);
		}
	};

	const handleLoadedMetadata = () => {
		state.loading = false;
		onLoadComplete?.();
	};

	const handleError = () => {
		state.loading = false;
		state.error = 'Failed to load video';
		onError?.(new Error(state.error));
	};

	const handleProgress = () => {
		if (videoEl && videoEl.buffered.length > 0) {
			state.progress = (videoEl.buffered.end(0) / videoEl.duration) * 100;
		}
	};

	onMount(() => {
		loadVideo();
	});

	onDestroy(() => {
		if (videoSrc) {
			URL.revokeObjectURL(videoSrc);
		}
	});
</script>

<div class="video-viewer" style="height: {height}">
	{#if state.loading}
		<div class="loading">
			<div class="spinner" />
			<span>Loading video...</span>
		</div>
	{/if}

	{#if state.error}
		<div class="error">
			<span>❌</span>
			<span>{state.error}</span>
		</div>
	{:else if videoSrc}
		<video
			bind:this={videoEl}
			src={videoSrc}
			controls
			preload="metadata"
			on:loadedmetadata={handleLoadedMetadata}
			on:error={handleError}
			on:progress={handleProgress}
			class:hidden={state.loading}
		>
			<track kind="captions" />
			Your browser does not support video playback.
		</video>
	{/if}
</div>

<style>
	.video-viewer {
		display: flex;
		align-items: center;
		justify-content: center;
		background: #000;
		border-radius: 8px;
		overflow: hidden;
		position: relative;
	}

	video {
		max-width: 100%;
		max-height: 100%;
		outline: none;
	}

	video.hidden {
		visibility: hidden;
		position: absolute;
	}

	.loading,
	.error {
		position: absolute;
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
