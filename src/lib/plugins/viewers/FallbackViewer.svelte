<script lang="ts">
	/**
	 * Fallback Viewer - Download Only
	 *
	 * Used when no specific viewer is available for the file type.
	 * Shows file info and download button.
	 */
	import { getContext } from 'svelte';
	import type { ViewerProps } from '../types';

	const i18n = getContext('i18n');

	export let file: ViewerProps['file'];
	export let height: string = '400px';
	export let onError: ViewerProps['onError'] = undefined;

	const formatSize = (bytes?: number): string => {
		if (!bytes) return 'Unknown size';
		const k = 1024;
		const sizes = ['B', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
	};

	const handleDownload = () => {
		window.open(file.url, '_blank');
	};

	const getIcon = (ext: string): string => {
		const icons: Record<string, string> = {
			zip: '🗜️',
			rar: '🗜️',
			'7z': '🗜️',
			tar: '🗜️',
			gz: '🗜️',
			exe: '⚙️',
			dmg: '💿',
			iso: '💿',
			bin: '💾'
		};
		return icons[ext] || '📄';
	};
</script>

<div class="fallback-viewer" style="height: {height}">
	<div class="content">
		<div class="icon">{getIcon(file.extension)}</div>
		<h3 class="filename">{file.title || file.filename}</h3>
		<div class="meta">
			<span class="extension">{file.extension.toUpperCase()}</span>
			{#if file.size}
				<span class="size">{formatSize(file.size)}</span>
			{/if}
		</div>
		<p class="message">
			{$i18n?.t?.('This file type cannot be previewed') || 'This file type cannot be previewed'}
		</p>
		<button class="download-btn" on:click={handleDownload}>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
				/>
			</svg>
			{$i18n?.t?.('Download') || 'Download'}
		</button>
	</div>
</div>

<style>
	.fallback-viewer {
		display: flex;
		align-items: center;
		justify-content: center;
		background: var(--color-gray-50, #f9fafb);
		border-radius: 8px;
	}

	:global(.dark) .fallback-viewer {
		background: var(--color-gray-800, #1f2937);
	}

	.content {
		text-align: center;
		padding: 2rem;
	}

	.icon {
		font-size: 4rem;
		margin-bottom: 1rem;
	}

	.filename {
		font-size: 1.125rem;
		font-weight: 600;
		color: var(--color-gray-900, #111827);
		margin-bottom: 0.5rem;
		word-break: break-all;
	}

	:global(.dark) .filename {
		color: var(--color-gray-100, #f3f4f6);
	}

	.meta {
		display: flex;
		gap: 0.75rem;
		justify-content: center;
		margin-bottom: 1rem;
	}

	.extension {
		padding: 0.25rem 0.5rem;
		background: var(--color-gray-200, #e5e7eb);
		border-radius: 4px;
		font-size: 0.75rem;
		font-weight: 500;
	}

	:global(.dark) .extension {
		background: var(--color-gray-700, #374151);
	}

	.size {
		color: var(--color-gray-500, #6b7280);
		font-size: 0.875rem;
	}

	.message {
		color: var(--color-gray-500, #6b7280);
		margin-bottom: 1.5rem;
	}

	.download-btn {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.75rem 1.5rem;
		background: var(--color-blue-600, #2563eb);
		color: white;
		border: none;
		border-radius: 8px;
		font-weight: 500;
		cursor: pointer;
		transition: background 0.2s;
	}

	.download-btn:hover {
		background: var(--color-blue-700, #1d4ed8);
	}
</style>
