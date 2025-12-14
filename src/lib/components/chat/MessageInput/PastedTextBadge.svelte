<script lang="ts">
	/**
	 * PastedTextBadge - Claude.ai style badge for pasted text files
	 *
	 * Features:
	 * - Compact badge showing text file icon + name
	 * - Character count display
	 * - Dismiss button (x icon)
	 * - Click to preview content
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import Tooltip from '../../common/Tooltip.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let name: string;
	export let charCount: number = 0;
	export let fileSize: number = 0;
	export let loading: boolean = false;
	export let dismissible: boolean = true;

	// Format character count
	function formatCharCount(count: number): string {
		if (count >= 1000000) {
			return `${(count / 1000000).toFixed(1)}M chars`;
		} else if (count >= 1000) {
			return `${(count / 1000).toFixed(1)}K chars`;
		}
		return `${count} chars`;
	}

	// Format file size
	function formatSize(bytes: number): string {
		if (bytes === 0) return '';
		if (bytes >= 1024 * 1024) {
			return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
		} else if (bytes >= 1024) {
			return `${(bytes / 1024).toFixed(1)} KB`;
		}
		return `${bytes} B`;
	}

	// Truncate filename
	function truncateName(name: string, maxLength: number = 20): string {
		if (name.length <= maxLength) return name;
		const ext = name.split('.').pop() || '';
		const baseName = name.slice(0, name.length - ext.length - 1);
		const truncated = baseName.slice(0, maxLength - ext.length - 4) + '...';
		return truncated + '.' + ext;
	}
</script>

<div class="pasted-text-badge group relative inline-flex items-center gap-1.5
            px-2.5 py-1.5
            bg-gray-100 dark:bg-gray-800
            hover:bg-gray-200 dark:hover:bg-gray-700
            border border-gray-200 dark:border-gray-700
            rounded-lg text-sm cursor-pointer transition-colors"
     on:click={() => dispatch('click')}
     on:keydown={(e) => e.key === 'Enter' && dispatch('click')}
     role="button"
     tabindex="0"
>
	<!-- File Icon -->
	<div class="flex-shrink-0 text-gray-500 dark:text-gray-400">
		{#if loading}
			<!-- Spinner -->
			<svg class="animate-spin h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
				<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
				<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
			</svg>
		{:else}
			<!-- Document icon -->
			<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" class="w-4 h-4">
				<path fill-rule="evenodd" d="M4.5 2A1.5 1.5 0 0 0 3 3.5v13A1.5 1.5 0 0 0 4.5 18h11a1.5 1.5 0 0 0 1.5-1.5V7.621a1.5 1.5 0 0 0-.44-1.06l-4.12-4.122A1.5 1.5 0 0 0 11.379 2H4.5Zm2.25 8.5a.75.75 0 0 0 0 1.5h6.5a.75.75 0 0 0 0-1.5h-6.5Zm0 3a.75.75 0 0 0 0 1.5h6.5a.75.75 0 0 0 0-1.5h-6.5Z" clip-rule="evenodd" />
			</svg>
		{/if}
	</div>

	<!-- File Info -->
	<div class="flex flex-col min-w-0">
		<Tooltip content={name} placement="top">
			<span class="text-xs font-medium text-gray-700 dark:text-gray-300 truncate max-w-[120px]">
				{truncateName(name)}
			</span>
		</Tooltip>
		{#if charCount > 0 || fileSize > 0}
			<span class="text-[10px] text-gray-500 dark:text-gray-500">
				{charCount > 0 ? formatCharCount(charCount) : formatSize(fileSize)}
			</span>
		{/if}
	</div>

	<!-- Dismiss Button -->
	{#if dismissible}
		<button
			type="button"
			class="flex-shrink-0 p-0.5 ml-1
			       text-gray-400 hover:text-gray-600 dark:text-gray-500 dark:hover:text-gray-300
			       rounded-full hover:bg-gray-300 dark:hover:bg-gray-600
			       opacity-0 group-hover:opacity-100 transition-opacity"
			on:click|stopPropagation={() => dispatch('dismiss')}
			aria-label="Remove file"
		>
			<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" class="w-3.5 h-3.5">
				<path d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z" />
			</svg>
		</button>
	{/if}
</div>

<style>
	.pasted-text-badge {
		/* Ensure consistent height */
		min-height: 36px;
	}
</style>
