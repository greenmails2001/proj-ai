<script lang="ts">
	/**
	 * HTML Viewer Plugin
	 *
	 * Renders HTML files with proper handling of relative CSS/JS paths.
	 * Injects a <base> tag to resolve relative URLs via the sibling endpoint.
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
		progress: 0
	};

	let iframeEl: HTMLIFrameElement;
	let blobUrl: string = '';

	const loadContent = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			// Extract token and file_id from URL
			const url = new URL(file.url, window.location.origin);
			const token = url.searchParams.get('token');

			// Extract file_id from URL path: /api/v1/aidocs/files/{file_id}/content
			const pathMatch = url.pathname.match(/\/files\/([^/]+)\/content/);
			const fileId = pathMatch ? pathMatch[1] : null;

			if (!fileId) {
				throw new Error('Could not extract file ID from URL');
			}

			const headers: HeadersInit = {};
			if (token) {
				headers['Authorization'] = `Bearer ${token}`;
			}

			// Fetch HTML content
			const response = await fetch(file.url, { headers });
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}: ${response.statusText}`);
			}

			let htmlContent: string;

			// Check if response is JSON (FileContentResponse from backend)
			const contentType = response.headers.get('content-type') || '';
			if (contentType.includes('application/json')) {
				const data = await response.json();
				htmlContent = data.content || '';
			} else {
				htmlContent = await response.text();
			}

			// Build base URL for sibling files (CSS, JS, images)
			const siblingBaseUrl = `/api/v1/aidocs/files/${fileId}/sibling/`;
			const tokenParam = token ? `?token=${encodeURIComponent(token)}` : '';

			// Inject <base> tag to handle relative URLs
			// Also inject a script to intercept relative URLs
			const baseTag = `<base href="${siblingBaseUrl}">`;

			// Find position to inject base tag (after <head> or at start)
			let modifiedHtml: string;
			if (htmlContent.toLowerCase().includes('<head>')) {
				modifiedHtml = htmlContent.replace(/<head>/i, `<head>\n${baseTag}`);
			} else if (htmlContent.toLowerCase().includes('<html>')) {
				modifiedHtml = htmlContent.replace(/<html>/i, `<html>\n<head>${baseTag}</head>`);
			} else {
				modifiedHtml = `<head>${baseTag}</head>\n${htmlContent}`;
			}

			// Rewrite relative URLs to include token
			// For src and href attributes that don't start with http/https/data/blob/#
			if (token) {
				modifiedHtml = modifiedHtml.replace(
					/(src|href)=["'](?!http|https|data:|blob:|#|javascript:)([^"']+)["']/gi,
					(match, attr, path) => {
						// Add token to the URL
						const separator = path.includes('?') ? '&' : '?';
						return `${attr}="${path}${separator}token=${encodeURIComponent(token)}"`;
					}
				);
			}

			// Create blob URL for iframe
			const blob = new Blob([modifiedHtml], { type: 'text/html' });
			blobUrl = URL.createObjectURL(blob);

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load HTML';
			onError?.(e);
		}
	};

	const openInNewTab = () => {
		if (blobUrl) {
			window.open(blobUrl, '_blank');
		}
	};

	const reload = () => {
		loadContent();
	};

	onMount(() => {
		loadContent();
	});

	onDestroy(() => {
		if (blobUrl) {
			URL.revokeObjectURL(blobUrl);
		}
	});
</script>

<div class="html-viewer" style="height: {height}">
	{#if showToolbar}
		<div class="toolbar">
			<div class="file-info">
				<span class="icon">🌐</span>
				<span class="name">{file.title || file.filename}</span>
			</div>

			<div class="spacer" />

			<button on:click={reload} title="Reload" class="icon-btn">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
					/>
				</svg>
			</button>

			<button on:click={openInNewTab} title="Open in New Tab" class="icon-btn">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
					/>
				</svg>
			</button>
		</div>
	{/if}

	<div class="content">
		{#if state.loading}
			<div class="loading">
				<div class="spinner" />
				<span>Loading HTML...</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span class="error-icon">🌐</span>
				<span class="error-msg">{state.error}</span>
				<button class="retry-btn" on:click={reload}>Retry</button>
			</div>
		{:else if blobUrl}
			<iframe
				bind:this={iframeEl}
				src={blobUrl}
				title={file.title || file.filename}
				sandbox="allow-same-origin allow-scripts allow-popups allow-forms"
			/>
		{/if}
	</div>
</div>

<style>
	.html-viewer {
		display: flex;
		flex-direction: column;
		background: var(--color-gray-100, #f3f4f6);
		border-radius: 8px;
		overflow: hidden;
	}

	:global(.dark) .html-viewer {
		background: var(--color-gray-900, #111827);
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
		background: var(--color-gray-800, #1f2937);
		border-bottom-color: var(--color-gray-700, #374151);
	}

	.file-info {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		min-width: 0;
	}

	.icon {
		font-size: 1.25rem;
		flex-shrink: 0;
	}

	.name {
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-gray-700, #374151);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	:global(.dark) .name {
		color: var(--color-gray-200, #e5e7eb);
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
		transition: all 0.2s;
	}

	:global(.dark) .icon-btn {
		color: var(--color-gray-400, #9ca3af);
	}

	.icon-btn:hover {
		background: var(--color-gray-300, #d1d5db);
		color: var(--color-gray-900, #111827);
	}

	:global(.dark) .icon-btn:hover {
		background: var(--color-gray-700, #374151);
		color: white;
	}

	.content {
		flex: 1;
		position: relative;
		overflow: hidden;
	}

	iframe {
		width: 100%;
		height: 100%;
		border: none;
		background: white;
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
		background: var(--color-gray-50, #f9fafb);
	}

	:global(.dark) .loading,
	:global(.dark) .error {
		background: var(--color-gray-900, #111827);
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

	.error-icon {
		font-size: 3rem;
	}

	.error-msg {
		color: var(--color-red-500, #ef4444);
	}

	.retry-btn {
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
