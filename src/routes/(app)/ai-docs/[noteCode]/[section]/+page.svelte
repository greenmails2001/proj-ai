<script lang="ts">
	/**
	 * AI-Docs Section Page
	 *
	 * Displays section contents (files within a subfolder).
	 * Second level of navigation.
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
		type FolderDetail
	} from '$lib/apis/aidocs';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	$: noteCode = $page.params.noteCode;
	$: section = $page.params.section;
	$: fullCode = `${noteCode}_${section}`;

	let loading = true;
	let folderDetail: FolderDetail | null = null;
	let error: string | null = null;

	$: breadcrumbs = folderDetail ? buildBreadcrumbs(folderDetail.folder.root_path) : [];

	const loadSection = async (code: string) => {
		loading = true;
		error = null;
		try {
			folderDetail = await getFolderByCode(localStorage.token, code);
		} catch (e: any) {
			error = e.message || 'Failed to load section';
			console.error('Error loading section:', e);
		} finally {
			loading = false;
		}
	};

	$: if (fullCode) {
		loadSection(fullCode);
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
			<a href="/ai-docs/{noteCode}" class="mt-4 inline-block text-blue-500 hover:underline">
				← {$i18n.t('Back')}
			</a>
		</div>
	{:else if folderDetail}
		<!-- Header -->
		<div class="sticky top-0 z-10 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-6 py-4">
			<!-- Breadcrumbs -->
			<nav class="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400 mb-2 flex-wrap">
				<a href="/ai-docs" class="hover:text-blue-500">📚 {$i18n.t('Documents')}</a>
				<span>/</span>
				<a href="/ai-docs/{noteCode}" class="hover:text-blue-500">{breadcrumbs[0]?.name || noteCode}</a>
				{#if breadcrumbs.length > 1}
					{#each breadcrumbs.slice(1) as crumb, index}
						<span>/</span>
						{#if index === breadcrumbs.length - 2}
							<span class="text-gray-900 dark:text-white">{crumb.name}</span>
						{:else}
							<a href="/ai-docs/{noteCode}/{crumb.code.replace(noteCode + '_', '')}" class="hover:text-blue-500">{crumb.name}</a>
						{/if}
					{/each}
				{/if}
			</nav>

			<!-- Title -->
			<div class="flex items-center gap-3">
				<span class="text-3xl">{folderDetail.folder.icon || '📂'}</span>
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
				{#if folderDetail.folder.is_session_folder}
					<span class="text-xs px-2 py-1 rounded-full bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400">
						📅 {$i18n.t('Session')}
					</span>
				{/if}
			</div>
		</div>

		<!-- Content -->
		<div class="p-6">
			<!-- Subfolders -->
			{#if folderDetail.subfolders.length > 0}
				<div class="mb-8">
					<h2 class="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4">
						{$i18n.t('Subfolders')}
					</h2>
					<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
						{#each folderDetail.subfolders as subfolder (subfolder.id)}
							{@const subCode = subfolder.code.replace(fullCode + '_', '')}
							<a
								href="/ai-docs/{noteCode}/{section}/{subCode}"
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
							</a>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Files List -->
			{#if folderDetail.files.length > 0}
				<div>
					<h2 class="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4">
						{$i18n.t('Files')} ({folderDetail.files.length})
					</h2>
					<div class="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 divide-y divide-gray-200 dark:divide-gray-700">
						{#each folderDetail.files as file (file.id)}
							<a
								href="/ai-docs/{noteCode}/{section}/{file.id}"
								class="group flex items-center gap-4 p-4 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors first:rounded-t-xl last:rounded-b-xl"
							>
								<span class="text-2xl flex-shrink-0">{getFileIcon(file)}</span>
								<div class="flex-1 min-w-0">
									<div class="flex items-center gap-2 flex-wrap">
										<span class="font-medium text-xs text-gray-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
											{file.title || file.filename}
										</span>
										<span class="text-xs px-2 py-0.5 rounded bg-gray-100 dark:bg-gray-700 text-gray-500">
											{file.file_extension?.toUpperCase() || 'FILE'}
										</span>
									</div>
									<div class="text-xs text-gray-500 dark:text-gray-400 mt-1 truncate">
										{file.filename}
									</div>
								</div>
								<div class="text-right text-xs text-gray-400 flex-shrink-0">
									<div>{formatFileSize(file.file_size)}</div>
									{#if file.view_count > 0}
										<div class="text-xs">{file.view_count} views</div>
									{/if}
								</div>
								<svg class="w-5 h-5 text-gray-300 group-hover:text-blue-500 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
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
					<p>{$i18n.t('This section is empty')}</p>
				</div>
			{/if}
		</div>
	{/if}
</div>
