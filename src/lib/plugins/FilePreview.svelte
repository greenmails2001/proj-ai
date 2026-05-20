<script lang="ts">
	/**
	 * Universal File Preview Component
	 *
	 * Reusable across:
	 * - AI-Docs document preview
	 * - LangGraph OSS workflow artifacts
	 * - Chat file attachments
	 *
	 * Usage:
	 *   <FilePreview url={fileUrl} filename="report.pdf" />
	 *   <FilePreview file={fileInfo} height="500px" />
	 */
	import { onMount } from 'svelte';
	import type { FileInfo, ViewerPlugin } from './types';
	import { createFileInfo, getExtension } from './types';
	import { getPluginRegistry, findPluginForFile } from './registry';
	import { registerBuiltInPlugins, getViewerByExtension, FallbackViewer } from './viewers';

	// Props - either provide url+filename OR file object
	export let url: string = '';
	export let filename: string = '';
	export let file: FileInfo | null = null;

	// Display options
	export let height: string = '100%';
	export let showToolbar: boolean = true;
	export let readonly: boolean = true;

	// Callbacks
	export let onLoadStart: (() => void) | undefined = undefined;
	export let onLoadComplete: (() => void) | undefined = undefined;
	export let onError: ((error: Error) => void) | undefined = undefined;

	// Internal state
	let initialized = false;
	let fileInfo: FileInfo | null = null;
	let ViewerComponent: any = FallbackViewer;

	// Initialize plugins
	const initPlugins = () => {
		const registry = getPluginRegistry();
		if (registry.getAll().length === 0) {
			registerBuiltInPlugins();
			console.log('[FilePreview] Plugins registered:', registry.getStats());
		}
		initialized = true;
	};

	// Update fileInfo when props change
	const updateFileInfo = () => {
		if (file) {
			fileInfo = file;
		} else if (url) {
			fileInfo = createFileInfo(url, filename);
		} else {
			fileInfo = null;
		}

		// Find viewer for this file
		if (fileInfo) {
			const plugin = findPluginForFile(fileInfo);
			if (plugin) {
				ViewerComponent = plugin.component;
				console.log('[FilePreview] Using plugin:', plugin.meta.name, 'for', fileInfo.extension);
			} else {
				ViewerComponent = getViewerByExtension(fileInfo.extension);
				console.log('[FilePreview] Using extension-based viewer for', fileInfo.extension);
			}
		}
	};

	// React to prop changes
	$: if (initialized) {
		file, url, filename; // Dependencies
		updateFileInfo();
	}

	onMount(() => {
		initPlugins();
		updateFileInfo();
	});
</script>

{#if initialized && fileInfo}
	<div class="file-preview" style="height: {height}">
		<svelte:component
			this={ViewerComponent}
			file={fileInfo}
			{height}
			{showToolbar}
			{readonly}
			{onLoadStart}
			{onLoadComplete}
			{onError}
		/>
	</div>
{:else if !initialized}
	<div class="file-preview loading" style="height: {height}">
		<div class="spinner" />
		<span class="loading-text">Initializing...</span>
	</div>
{:else}
	<div class="file-preview error" style="height: {height}">
		<span class="error-icon">📄</span>
		<span class="error-text">No file to preview</span>
	</div>
{/if}

<style>
	.file-preview {
		width: 100%;
		border-radius: 8px;
		overflow: hidden;
	}

	.file-preview.loading,
	.file-preview.error {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		background: var(--color-gray-100, #f3f4f6);
	}

	:global(.dark) .file-preview.loading,
	:global(.dark) .file-preview.error {
		background: var(--color-gray-800, #1f2937);
	}

	.spinner {
		width: 32px;
		height: 32px;
		border: 3px solid var(--color-gray-300, #d1d5db);
		border-top-color: var(--color-blue-600, #2563eb);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	.loading-text,
	.error-text {
		font-size: 0.875rem;
		color: var(--color-gray-500, #6b7280);
	}

	.error-icon {
		font-size: 2rem;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}
</style>
