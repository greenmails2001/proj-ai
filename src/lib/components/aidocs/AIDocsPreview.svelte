<script lang="ts">
	/**
	 * AI-Docs Preview Component
	 *
	 * Uses the universal FilePreview plugin system for multi-format preview.
	 * Supports: PDF, DOCX, XLSX, PPTX, Images, Video, Markdown, CAD, etc.
	 */
	import { getContext, onMount } from 'svelte';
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

	// Props
	export let fileId: string;
	export let token: string;

	// State
	let loading = true;
	let file: File | null = null;
	let error: string | null = null;

	// Computed URLs
	$: contentUrl = file ? `${getFileContentUrl(file.id)}?token=${encodeURIComponent(token)}` : '';
	$: downloadUrl = file ? `${getFileDownloadUrl(file.id)}?token=${encodeURIComponent(token)}` : '';

	// Convert File to FileInfo for plugin system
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

	const loadFile = async () => {
		loading = true;
		error = null;

		try {
			file = await getFile(token, fileId);
		} catch (e: any) {
			error = e.message || 'Failed to load file';
			console.error('Error loading file:', e);
		} finally {
			loading = false;
		}
	};

	const handleDownload = () => {
		if (downloadUrl) {
			window.open(downloadUrl, '_blank');
		}
	};

	// Reload when fileId changes
	$: if (fileId) {
		loadFile();
	}
</script>

<div class="h-full flex flex-col overflow-hidden bg-gray-50 dark:bg-gray-900">
	{#if loading}
		<div class="flex-1 flex justify-center items-center">
			<Spinner className="size-8" />
		</div>
	{:else if error}
		<div class="flex-1 flex items-center justify-center p-6">
			<div class="text-center">
				<div class="text-red-500 text-lg mb-2">Error loading file</div>
				<div class="text-gray-500">{error}</div>
			</div>
		</div>
	{:else if file && fileInfo}
		<!-- Header Bar -->
		<div
			class="flex-shrink-0 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-4 py-3"
		>
			<div class="flex items-center justify-between">
				<div class="flex items-center gap-3 min-w-0">
					<span class="text-xl flex-shrink-0">{getFileIcon(file)}</span>
					<div class="min-w-0">
						<h2 class="font-semibold text-gray-900 dark:text-white truncate">
							{file.title || file.filename}
						</h2>
						<div class="flex items-center gap-2 text-xs text-gray-500">
							<span class="px-1.5 py-0.5 rounded bg-gray-100 dark:bg-gray-700">
								{file.file_extension?.toUpperCase() || 'FILE'}
							</span>
							<span>{formatFileSize(file.file_size)}</span>
						</div>
					</div>
				</div>
				<button
					class="px-3 py-1.5 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-1.5"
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
					<span class="hidden sm:inline">{$i18n.t('Download')}</span>
				</button>
			</div>
		</div>

		<!-- Content Area - Using FilePreview Plugin System -->
		<div class="flex-1 overflow-hidden">
			<FilePreview file={fileInfo} height="100%" showToolbar={true} readonly={true} />
		</div>
	{/if}
</div>
