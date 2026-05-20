<script lang="ts">
	/**
	 * AI-Docs File Preview Page
	 *
	 * Uses the universal FilePreview plugin system.
	 * Supports: PDF, DOCX, XLSX, PPTX, Images, Video, Markdown, CAD, etc.
	 */
	import { getContext } from 'svelte';
	import { page } from '$app/stores';
	import { WEBUI_NAME } from '$lib/stores';
	import {
		getFile,
		getFileContentUrl,
		getFileDownloadUrl,
		formatFileSize,
		getFileIcon,
		type File
	} from '$lib/apis/aidocs';
	import { FilePreview, type FileInfo } from '$lib/plugins';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	$: noteCode = $page.params.noteCode;
	$: section = $page.params.section;
	$: pageId = $page.params.page;

	let loading = true;
	let file: File | null = null;
	let error: string | null = null;

	// Computed URLs
	$: contentUrl = file
		? `${getFileContentUrl(file.id)}?token=${encodeURIComponent(localStorage.token)}`
		: '';
	$: downloadUrl = file
		? `${getFileDownloadUrl(file.id)}?token=${encodeURIComponent(localStorage.token)}`
		: '';

	// Convert to FileInfo for plugin system
	let fileInfo: FileInfo | null = null;
	$: fileInfo = file
		? {
				id: file.id,
				filename: file.filename,
				extension: file.file_extension || '',
				mimeType: file.mime_type,
				size: file.file_size,
				url: contentUrl,
				title: file.title
			}
		: null;

	const loadFile = async (fileId: string) => {
		loading = true;
		error = null;
		try {
			file = await getFile(localStorage.token, fileId);
		} catch (e: any) {
			error = e.message || 'Failed to load file';
			console.error('Error loading file:', e);
		} finally {
			loading = false;
		}
	};

	$: if (pageId) {
		loadFile(pageId);
	}

	const handleDownload = () => {
		if (downloadUrl) {
			window.open(downloadUrl, '_blank');
		}
	};
</script>

<svelte:head>
	{#if file}
		<title>{file.title || file.filename} | {$i18n.t('Documents')} | {$WEBUI_NAME}</title>
	{:else}
		<title>{$i18n.t('Documents')} | {$WEBUI_NAME}</title>
	{/if}
</svelte:head>

<div class="h-full flex flex-col overflow-hidden">
	{#if loading}
		<div class="flex-1 flex justify-center items-center">
			<Spinner className="size-8" />
		</div>
	{:else if error}
		<div class="p-6">
			<div
				class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-4 text-red-700 dark:text-red-400"
			>
				{error}
			</div>
			<a
				href="/ai-docs/{noteCode}/{section}"
				class="mt-4 inline-block text-blue-500 hover:underline"
			>
				← {$i18n.t('Back')}
			</a>
		</div>
	{:else if file && fileInfo}
		<!-- Header -->
		<div
			class="flex-shrink-0 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4"
		>
			<div class="flex items-center justify-between">
				<div class="flex items-center gap-3 min-w-0">
					<a
						href="/ai-docs/{noteCode}/{section}"
						class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
					>
						<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M15 19l-7-7 7-7"
							/>
						</svg>
					</a>
					<span class="text-2xl">{getFileIcon(file)}</span>
					<div class="min-w-0">
						<h1 class="text-lg font-semibold text-gray-900 dark:text-white truncate">
							{file.title || file.filename}
						</h1>
						<div class="flex items-center gap-3 text-sm text-gray-500 dark:text-gray-400">
							<span class="px-2 py-0.5 rounded bg-gray-100 dark:bg-gray-700">
								{file.file_extension?.toUpperCase() || 'FILE'}
							</span>
							<span>{formatFileSize(file.file_size)}</span>
							<span>{file.view_count} views</span>
						</div>
					</div>
				</div>

				<div class="flex items-center gap-2 flex-shrink-0">
					<button
						class="px-4 py-2 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-2"
						on:click={handleDownload}
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
							/>
						</svg>
						{$i18n.t('Download')}
					</button>
				</div>
			</div>
		</div>

		<!-- Content Preview - Using FilePreview Plugin System -->
		<div class="flex-1 overflow-hidden bg-gray-50 dark:bg-gray-900">
			<FilePreview file={fileInfo} height="100%" showToolbar={true} readonly={true} />
		</div>
	{/if}
</div>
