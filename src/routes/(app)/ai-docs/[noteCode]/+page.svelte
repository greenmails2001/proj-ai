<script lang="ts">
	/**
	 * AI-Docs Folder Page
	 *
	 * Displays folder contents with files and subfolders.
	 * First level of navigation - shows sections (subfolders).
	 */
	import { onMount, getContext } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { WEBUI_NAME } from '$lib/stores';
	import {
		getFolderByCode,
		formatFileSize,
		getFileIcon,
		buildBreadcrumbs,
		type FolderDetail,
		type Folder,
		type File
	} from '$lib/apis/aidocs';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	$: noteCode = $page.params.noteCode;

	let loading = true;
	let folderDetail: FolderDetail | null = null;
	let error: string | null = null;

	$: breadcrumbs = folderDetail ? buildBreadcrumbs(folderDetail.folder.root_path) : [];

	const loadFolder = async (code: string) => {
		loading = true;
		error = null;
		try {
			folderDetail = await getFolderByCode(localStorage.token, code);
		} catch (e: any) {
			error = e.message || 'Failed to load folder';
			console.error('Error loading folder:', e);
		} finally {
			loading = false;
		}
	};

	$: if (noteCode) {
		loadFolder(noteCode);
	}
</script>

<svelte:head>
	{#if folderDetail}
		<title>{folderDetail.folder.name} | {$i18n.t('Documents')} | {$WEBUI_NAME}</title>
	{:else}
		<title>{$i18n.t('Documents')} | {$WEBUI_NAME}</title>
	{/if}
</svelte:head>

<div class="h-full overflow-y-auto">
	{#if loading}
		<div class="flex justify-center py-12">
			<Spinner className="size-8" />
		</div>
	{:else if error}
		<div class="p-6">
			<div class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-4 text-red-700 dark:text-red-400">
				{error}
			</div>
			<a href="/ai-docs" class="mt-4 inline-block text-blue-500 hover:underline">
				← {$i18n.t('Back to Documents')}
			</a>
		</div>
	{:else if folderDetail}
		<!-- Header -->
		<div class="sticky top-0 z-10 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
			<!-- Breadcrumbs -->
			<nav class="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400 mb-2">
				<a href="/ai-docs" class="hover:text-blue-500">📚 {$i18n.t('Documents')}</a>
				{#each breadcrumbs as crumb, index}
					<span>/</span>
					{#if index === breadcrumbs.length - 1}
						<span class="text-gray-900 dark:text-white">{crumb.name}</span>
					{:else}
						<a href="/ai-docs/{crumb.code}" class="hover:text-blue-500">{crumb.name}</a>
					{/if}
				{/each}
			</nav>

			<!-- Title -->
			<div class="flex items-center gap-3">
				<span class="text-3xl">{folderDetail.folder.icon || '📁'}</span>
				<div>
					<h1 class="text-xl font-bold text-gray-900 dark:text-white">
						{folderDetail.folder.name}
					</h1>
					{#if folderDetail.folder.description}
						<p class="text-sm text-gray-500 dark:text-gray-400 mt-0.5">
							{folderDetail.folder.description}
						</p>
					{/if}
				</div>
			</div>
		</div>

		<!-- Content -->
		<div class="p-6">
			<!-- Subfolders (Sections) -->
			{#if folderDetail.subfolders.length > 0}
				<div class="mb-8">
					<h2 class="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4">
						{$i18n.t('Sections')}
					</h2>
					<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
						{#each folderDetail.subfolders as subfolder (subfolder.id)}
							<a
								href="/ai-docs/{noteCode}/{subfolder.code.replace(noteCode + '_', '')}"
								class="group flex items-center gap-3 p-4 bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700
									hover:border-blue-500 dark:hover:border-blue-500 hover:shadow-md transition-all"
							>
								<span class="text-2xl">{subfolder.icon || '📂'}</span>
								<div class="flex-1 min-w-0">
									<h3 class="font-medium text-xs text-gray-900 dark:text-white truncate group-hover:text-blue-600 dark:group-hover:text-blue-400">
										{subfolder.name}
									</h3>
									<div class="text-xs text-gray-400 mt-0.5">
										{subfolder.file_count} files
									</div>
								</div>
								<svg class="w-4 h-4 text-gray-400 group-hover:text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
								</svg>
							</a>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Files -->
			{#if folderDetail.files.length > 0}
				<div>
					<h2 class="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4">
						{$i18n.t('Files')} ({folderDetail.files.length})
					</h2>
					<div class="space-y-2">
						{#each folderDetail.files as file (file.id)}
							<a
								href="/ai-docs/{noteCode}/_files/{file.id}"
								class="group flex items-center gap-4 p-3 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700
									hover:border-blue-500 dark:hover:border-blue-500 transition-all"
							>
								<span class="text-xl">{getFileIcon(file)}</span>
								<div class="flex-1 min-w-0">
									<div class="flex items-center gap-2">
										<span class="font-medium text-xs text-gray-900 dark:text-white truncate group-hover:text-blue-600 dark:group-hover:text-blue-400">
											{file.title || file.filename}
										</span>
										<span class="text-xs px-2 py-0.5 rounded bg-gray-100 dark:bg-gray-700 text-gray-500">
											{file.file_extension?.toUpperCase() || 'FILE'}
										</span>
									</div>
									<div class="text-xs text-gray-400 mt-0.5">
										{formatFileSize(file.file_size)}
										{#if file.view_count > 0}
											· {file.view_count} views
										{/if}
									</div>
								</div>
								<svg class="w-4 h-4 text-gray-400 group-hover:text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
								</svg>
							</a>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Empty state -->
			{#if folderDetail.subfolders.length === 0 && folderDetail.files.length === 0}
				<div class="text-center py-12 text-gray-500 dark:text-gray-400">
					<div class="text-5xl mb-4">📂</div>
					<p>{$i18n.t('This folder is empty')}</p>
				</div>
			{/if}
		</div>
	{/if}
</div>
