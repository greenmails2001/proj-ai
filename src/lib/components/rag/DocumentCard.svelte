<script lang="ts">
	import { createEventDispatcher, getContext } from 'svelte';
	import type { Document } from '$lib/apis/ragflow';
	const i18n = getContext('i18n');

	import GarbageBin from '../icons/GarbageBin.svelte';
	import Check from '../icons/Check.svelte';
	import XMark from '../icons/XMark.svelte';
	import Spinner from '../common/Spinner.svelte';

	export let document: Document;

	const dispatch = createEventDispatcher();

	const getStatusColor = (status: string) => {
		switch (status) {
			case 'DONE':
				return 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300';
			case 'RUNNING':
				return 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300';
			case 'FAIL':
				return 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300';
			default:
				return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300';
		}
	};

	const getParsingStatusColor = (status: string) => {
		switch (status) {
			case 'COMPLETE':
				return 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300';
			case 'CHUNKING':
				return 'bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300';
			case 'PARSING':
				return 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300';
			case 'UPLOADING':
				return 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300';
			case 'FAILED':
				return 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300';
			default: // PENDING
				return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300';
		}
	};

	const getStatusIcon = (status: string) => {
		switch (status) {
			case 'DONE':
				return Check;
			case 'FAIL':
				return XMark;
			case 'RUNNING':
				return Spinner;
			default:
				return null;
		}
	};

	const formatBytes = (bytes: number) => {
		if (bytes === 0) return '0 Bytes';
		const k = 1024;
		const sizes = ['Bytes', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
	};

	const StatusIcon = getStatusIcon(document.status);
</script>

<div
	class="flex flex-col p-4 rounded-xl border border-gray-100 dark:border-gray-850 bg-white dark:bg-gray-900 hover:bg-gray-50 dark:hover:bg-gray-850 transition"
>
	<!-- Header -->
	<div class="flex justify-between items-start gap-2 mb-3">
		<div class="flex-1 min-w-0">
			<div class="text-sm font-medium truncate" title={document.name}>
				{document.name}
			</div>
			<div class="text-xs text-gray-500 mt-0.5">
				{formatBytes(document.size)}
			</div>
		</div>

		<button
			class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition"
			title={$i18n.t('Delete')}
			on:click={() => dispatch('delete')}
		>
			<GarbageBin className="size-4 text-gray-600 dark:text-gray-400" />
		</button>
	</div>

	<!-- Status Badges -->
	<div class="flex items-center gap-2 mb-3 flex-wrap">
		<span
			class="px-2 py-1 rounded-md text-xs font-medium flex items-center gap-1.5 {getParsingStatusColor(
				document.parsing_status
			)}"
		>
			{#if StatusIcon && document.status === 'RUNNING'}
				<svelte:component this={StatusIcon} className="size-3" />
			{/if}
			{document.parsing_status}
		</span>
	</div>

	<!-- Dual Progress Bars -->
	{#if document.parsing_status !== 'COMPLETE' && document.parsing_status !== 'FAILED'}
		<div class="space-y-2 mb-3">
			<!-- Upload Progress -->
			<div class="space-y-1">
				<div class="flex justify-between items-center text-xs">
					<span class="text-gray-600 dark:text-gray-400">{$i18n.t('Upload')}</span>
					<span class="text-gray-500">{Math.round(document.upload_progress)}%</span>
				</div>
				<div class="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-1.5">
					<div
						class="bg-blue-600 h-1.5 rounded-full transition-all duration-300"
						style="width: {document.upload_progress}%"
					></div>
				</div>
			</div>

			<!-- Chunk Progress -->
			<div class="space-y-1">
				<div class="flex justify-between items-center text-xs">
					<span class="text-gray-600 dark:text-gray-400">{$i18n.t('Chunk')}</span>
					<span class="text-gray-500">{Math.round(document.chunk_progress)}%</span>
				</div>
				<div class="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-1.5">
					<div
						class="bg-orange-600 h-1.5 rounded-full transition-all duration-300"
						style="width: {document.chunk_progress}%"
					></div>
				</div>
			</div>
		</div>
	{/if}

	<!-- Stats -->
	<div class="grid grid-cols-2 gap-2 text-xs">
		<div class="flex flex-col p-2 rounded-lg bg-gray-50 dark:bg-gray-800">
			<div class="text-gray-500">{$i18n.t('Chunks')}</div>
			<div class="font-medium mt-0.5">{document.chunks}</div>
		</div>
		<div class="flex flex-col p-2 rounded-lg bg-gray-50 dark:bg-gray-800">
			<div class="text-gray-500">{$i18n.t('Tokens')}</div>
			<div class="font-medium mt-0.5">{document.tokens.toLocaleString()}</div>
		</div>
	</div>

	<!-- Message (for errors or progress) -->
	{#if document.message}
		<div class="mt-3 text-xs text-gray-500 line-clamp-2" title={document.message}>
			{document.message}
		</div>
	{/if}
</div>
