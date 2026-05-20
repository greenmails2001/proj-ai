<script lang="ts">
	/**
	 * Markdown Viewer Plugin
	 *
	 * Renders Markdown content with syntax highlighting.
	 */
	import { onMount } from 'svelte';
	import { marked } from 'marked';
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

	let content = '';

	// Configure marked
	marked.setOptions({
		breaks: true,
		gfm: true
	});

	const loadContent = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			// Extract token from URL if present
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

			// Check if response is JSON (FileContentResponse from backend)
			const contentType = response.headers.get('content-type') || '';
			if (contentType.includes('application/json')) {
				const data = await response.json();
				content = data.content || '';
			} else {
				// Raw text response
				content = await response.text();
			}

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load content';
			onError?.(e);
		}
	};

	onMount(() => {
		loadContent();
	});
</script>

<div class="markdown-viewer" style="height: {height}">
	{#if state.loading}
		<div class="loading">
			<div class="spinner" />
			<span>Loading...</span>
		</div>
	{:else if state.error}
		<div class="error">
			<span>❌</span>
			<span>{state.error}</span>
		</div>
	{:else}
		<div class="content prose dark:prose-invert max-w-none">
			{@html marked.parse(content)}
		</div>
	{/if}
</div>

<style>
	.markdown-viewer {
		overflow: auto;
		background: var(--color-gray-50, #f9fafb);
		border-radius: 8px;
	}

	:global(.dark) .markdown-viewer {
		background: var(--color-gray-800, #1f2937);
	}

	.content {
		padding: 1.5rem 2rem;
	}

	.loading,
	.error {
		height: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		color: var(--color-gray-500, #6b7280);
	}

	.spinner {
		width: 32px;
		height: 32px;
		border: 3px solid var(--color-gray-300, #d1d5db);
		border-top-color: var(--color-blue-600, #2563eb);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	:global(.dark) .spinner {
		border-color: var(--color-gray-600, #4b5563);
		border-top-color: var(--color-blue-500, #3b82f6);
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.error {
		color: var(--color-red-500, #ef4444);
	}
</style>
