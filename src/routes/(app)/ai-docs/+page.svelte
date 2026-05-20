<script lang="ts">
	/**
	 * AI-Docs Landing Page
	 *
	 * Displays all root-level folders as cards.
	 * Users can click to navigate into folders.
	 */
	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import { WEBUI_NAME, user, showSidebar as showWebUISidebar, mobile } from '$lib/stores';
	import { getFolders, formatFileSize, type Folder } from '$lib/apis/aidocs';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	let loading = true;
	let folders: Folder[] = [];
	let error: string | null = null;

	// WebUI sidebar width
	const WEBUI_SIDEBAR_WIDTH = 260;
	$: contentMarginLeft = !$mobile && $showWebUISidebar ? WEBUI_SIDEBAR_WIDTH : 0;

	const loadFolders = async () => {
		loading = true;
		error = null;
		try {
			const response = await getFolders(localStorage.token);
			folders = response.items;
		} catch (e: any) {
			error = e.message || 'Failed to load folders';
			console.error('Error loading folders:', e);
		} finally {
			loading = false;
		}
	};

	onMount(() => {
		loadFolders();
	});
</script>

<svelte:head>
	<title>{$i18n.t('Documents')} | {$WEBUI_NAME}</title>
</svelte:head>

<div
	class="h-full overflow-y-auto p-6"
	style="margin-left: {contentMarginLeft}px;"
>
	<!-- Header -->
	<div class="mb-8">
		<h1 class="text-2xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
			<span class="text-3xl">📚</span>
			{$i18n.t('Documentation Center')}
		</h1>
		<p class="text-gray-500 dark:text-gray-400 mt-2">
			{$i18n.t('Browse project documentation, guides, and session notes')}
		</p>
	</div>

	{#if loading}
		<div class="flex justify-center py-12">
			<Spinner className="size-8" />
		</div>
	{:else if error}
		<div class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-4 text-red-700 dark:text-red-400">
			{error}
		</div>
	{:else if folders.length === 0}
		<div class="text-center py-12 text-gray-500 dark:text-gray-400">
			<div class="text-6xl mb-4">📂</div>
			<p>{$i18n.t('No documents found')}</p>
			<p class="text-sm mt-2">
				{$i18n.t('Run sync to import documents from the filesystem')}
			</p>
			{#if $user?.role === 'admin'}
				<button
					class="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
					on:click={async () => {
						const { syncDocuments } = await import('$lib/apis/aidocs');
						await syncDocuments(localStorage.token);
						loadFolders();
					}}
				>
					{$i18n.t('Sync Documents')}
				</button>
			{/if}
		</div>
	{:else}
		<!-- Folder Grid -->
		<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
			{#each folders as folder (folder.id)}
				<a
					href="/ai-docs/{folder.code}"
					class="group block bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700
						hover:border-blue-500 dark:hover:border-blue-500 hover:shadow-lg transition-all duration-200 p-4"
				>
					<div class="flex items-start gap-3">
						<span class="text-3xl">{folder.icon || '📁'}</span>
						<div class="flex-1 min-w-0">
							<h3 class="font-medium text-xs text-gray-900 dark:text-white truncate group-hover:text-blue-600 dark:group-hover:text-blue-400">
								{folder.name}
							</h3>
							{#if folder.description}
								<p class="text-xs text-gray-500 dark:text-gray-400 line-clamp-2 mt-0.5">
									{folder.description}
								</p>
							{/if}
							<div class="flex items-center gap-3 mt-2 text-xs text-gray-400">
								<span>{folder.file_count} files</span>
								<span>{formatFileSize(folder.total_size)}</span>
							</div>
						</div>
					</div>

					{#if folder.is_session_folder}
						<div class="mt-3 flex items-center gap-1 text-xs text-blue-500">
							<span>📅</span>
							<span>{$i18n.t('Session folder')}</span>
						</div>
					{/if}
				</a>
			{/each}
		</div>

		<!-- Quick Stats -->
		<div class="mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between text-sm text-gray-500 dark:text-gray-400">
				<span>
					{folders.length} {$i18n.t('folders')} |
					{folders.reduce((sum, f) => sum + f.file_count, 0)} {$i18n.t('files')} |
					{formatFileSize(folders.reduce((sum, f) => sum + f.total_size, 0))} {$i18n.t('total')}
				</span>
				{#if $user?.role === 'admin'}
					<button
						class="text-blue-500 hover:text-blue-700 hover:underline"
						on:click={async () => {
							const { syncDocuments } = await import('$lib/apis/aidocs');
							loading = true;
							await syncDocuments(localStorage.token);
							loadFolders();
						}}
					>
						{$i18n.t('Resync')}
					</button>
				{/if}
			</div>
		</div>
	{/if}
</div>
