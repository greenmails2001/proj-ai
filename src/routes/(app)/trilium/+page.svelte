<script lang="ts">
	/**
	 * TriliumNext Notebooks - Main Page
	 *
	 * Displays all notebooks the user can access (owned + shared).
	 * Clicking a notebook navigates to notebook detail view.
	 */
	import { toast } from 'svelte-sonner';
	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import { WEBUI_NAME, user } from '$lib/stores';

	import { getNotebooks, createNotebook, deleteNotebook, searchPages } from '$lib/apis/trilium';
	import type { Notebook, NotebookForm, SearchResult } from '$lib/apis/trilium';

	import Plus from '$lib/components/icons/Plus.svelte';
	import Search from '$lib/components/icons/Search.svelte';
	import EllipsisHorizontal from '$lib/components/icons/EllipsisHorizontal.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import DeleteConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let notebooks: Notebook[] = [];
	let query = '';
	let showDeleteConfirm = false;
	let selectedNotebook: Notebook | null = null;
	let showCreateModal = false;
	let newNotebookTitle = '';

	// Global search state
	let searchMode: 'notebooks' | 'pages' = 'notebooks';
	let pageResults: SearchResult[] = [];
	let searching = false;
	let searchTimeout: ReturnType<typeof setTimeout>;

	// Filtered notebooks based on search
	$: filteredNotebooks = query && searchMode === 'notebooks'
		? notebooks.filter(nb =>
			nb.title.toLowerCase().includes(query.toLowerCase()) ||
			nb.description?.toLowerCase().includes(query.toLowerCase())
		)
		: notebooks;

	// Full-text page search with debounce
	const handlePageSearch = async () => {
		if (!query.trim() || searchMode !== 'pages') {
			pageResults = [];
			return;
		}

		searching = true;
		try {
			pageResults = await searchPages(localStorage.token, {
				query: query,
				limit: 50
			});
		} catch (error) {
			console.error('Search failed:', error);
			pageResults = [];
		} finally {
			searching = false;
		}
	};

	// Reactive search trigger with debounce
	$: {
		if (searchTimeout) clearTimeout(searchTimeout);
		if (searchMode === 'pages' && query.trim()) {
			searchTimeout = setTimeout(handlePageSearch, 300);
		} else {
			pageResults = [];
		}
		query; // Dependency
	}

	// Group by owned vs shared
	$: ownedNotebooks = filteredNotebooks.filter(nb => nb.user_id === $user?.id);
	$: sharedNotebooks = filteredNotebooks.filter(nb => nb.user_id !== $user?.id);

	const loadNotebooks = async () => {
		try {
			notebooks = await getNotebooks(localStorage.token, true, false);
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const createNotebookHandler = async () => {
		if (!newNotebookTitle.trim()) {
			toast.error($i18n.t('Notebook title is required'));
			return;
		}

		try {
			const form: NotebookForm = {
				title: newNotebookTitle.trim(),
				icon: '📓'
			};
			const notebook = await createNotebook(localStorage.token, form);
			if (notebook) {
				toast.success($i18n.t('Notebook created'));
				showCreateModal = false;
				newNotebookTitle = '';
				await loadNotebooks();
				// Navigate to the new notebook
				goto(`/trilium/${notebook.id}`);
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const deleteNotebookHandler = async () => {
		if (!selectedNotebook) return;

		try {
			await deleteNotebook(localStorage.token, selectedNotebook.id, false);
			toast.success($i18n.t('Notebook deleted'));
			showDeleteConfirm = false;
			selectedNotebook = null;
			await loadNotebooks();
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const formatDate = (timestamp: number) => {
		const date = new Date(timestamp / 1000); // Convert from nanoseconds
		return date.toLocaleDateString();
	};

	onMount(async () => {
		await loadNotebooks();
		loaded = true;
	});
</script>

<svelte:head>
	<title>{$i18n.t('Notebooks')} • {$WEBUI_NAME}</title>
</svelte:head>

<!-- Delete Confirmation Dialog -->
<DeleteConfirmDialog
	bind:show={showDeleteConfirm}
	title={$i18n.t('Delete notebook?')}
	on:confirm={deleteNotebookHandler}
>
	<div class="text-sm text-gray-500">
		{$i18n.t('This will delete')} <span class="font-semibold">{selectedNotebook?.title}</span>.
		{$i18n.t('All sections and pages will be moved to trash.')}
	</div>
</DeleteConfirmDialog>

<!-- Create Notebook Modal -->
{#if showCreateModal}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
		<div class="bg-white dark:bg-gray-900 rounded-2xl p-6 w-96 shadow-xl">
			<h3 class="text-lg font-semibold mb-4">{$i18n.t('Create Notebook')}</h3>
			<input
				type="text"
				class="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-xl bg-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
				placeholder={$i18n.t('Notebook title')}
				bind:value={newNotebookTitle}
				on:keydown={(e) => e.key === 'Enter' && createNotebookHandler()}
			/>
			<div class="flex justify-end gap-2 mt-4">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={() => { showCreateModal = false; newNotebookTitle = ''; }}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
					on:click={createNotebookHandler}
				>
					{$i18n.t('Create')}
				</button>
			</div>
		</div>
	</div>
{/if}

<div class="w-full min-h-full h-full">
	{#if loaded}
		<!-- Search Bar -->
		<div class="flex flex-col gap-2 px-3.5 pt-2">
			<!-- Search Mode Toggle -->
			<div class="flex gap-1 text-xs">
				<button
					class="px-3 py-1.5 rounded-lg transition {searchMode === 'notebooks' ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800'}"
					on:click={() => { searchMode = 'notebooks'; }}
				>
					📓 {$i18n.t('Notebooks')}
				</button>
				<button
					class="px-3 py-1.5 rounded-lg transition {searchMode === 'pages' ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-600' : 'text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800'}"
					on:click={() => { searchMode = 'pages'; }}
				>
					📝 {$i18n.t('Pages')}
				</button>
			</div>

			<!-- Search Input -->
			<div class="flex flex-1 items-center w-full space-x-2">
				<div class="flex flex-1 items-center border border-gray-200 dark:border-gray-700 rounded-xl px-3 py-2 focus-within:ring-2 focus-within:ring-blue-500 focus-within:border-transparent">
					<div class="self-center mr-3">
						<Search className="size-4 text-gray-400" />
					</div>
					<input
						class="w-full text-sm outline-none bg-transparent"
						bind:value={query}
						placeholder={searchMode === 'notebooks' ? $i18n.t('Search notebooks by title...') : $i18n.t('Search page content...')}
					/>
					{#if searching}
						<Spinner className="size-4" />
					{/if}
				</div>
			</div>
		</div>

		<div class="px-4.5 pt-4 h-full overflow-y-auto">
			<!-- Page Search Results -->
			{#if searchMode === 'pages' && query.trim()}
				<div class="mb-6">
					<h2 class="text-xs text-gray-500 dark:text-gray-400 font-medium mb-3 px-1 flex items-center gap-2">
						{$i18n.t('Search Results')}
						{#if pageResults.length > 0}
							<span class="text-gray-400">({pageResults.length})</span>
						{/if}
					</h2>

					{#if pageResults.length > 0}
						<div class="space-y-2">
							{#each pageResults as result (result.page_id)}
								<a
									href="/trilium/{result.notebook_id}/{result.section_id}/{result.page_id}"
									class="block p-4 border border-gray-100 dark:border-gray-800 rounded-xl hover:bg-gray-50 dark:hover:bg-gray-850 transition"
								>
									<div class="flex items-start gap-3">
										<div class="text-lg">📝</div>
										<div class="flex-1 min-w-0">
											<div class="font-medium">{result.title}</div>
											<div class="text-xs text-gray-500 mt-0.5">
												{result.notebook_title} / {result.section_title}
											</div>
											{#if result.snippet}
												<div class="text-sm text-gray-400 mt-2 line-clamp-2">
													{@html result.snippet}
												</div>
											{/if}
										</div>
									</div>
								</a>
							{/each}
						</div>
					{:else if !searching}
						<div class="text-center py-8 text-gray-400">
							<div class="text-3xl mb-2">🔍</div>
							<div class="text-sm">{$i18n.t('No pages found')}</div>
							<div class="text-xs mt-1">{$i18n.t('Try different keywords')}</div>
						</div>
					{/if}
				</div>
			{/if}

			<!-- Owned Notebooks (only show when in notebook mode or no search query) -->
			{#if searchMode === 'notebooks' && ownedNotebooks.length > 0}
				<div class="mb-6">
					<h2 class="text-xs text-gray-500 dark:text-gray-400 font-medium mb-3 px-1">
						{$i18n.t('My Notebooks')}
					</h2>
					<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
						{#each ownedNotebooks as notebook (notebook.id)}
							<a
								href="/trilium/{notebook.id}"
								class="flex items-start gap-3 p-4 border border-gray-100 dark:border-gray-800 rounded-2xl hover:bg-gray-50 dark:hover:bg-gray-850 transition cursor-pointer"
							>
								<div class="text-2xl">{notebook.icon || '📓'}</div>
								<div class="flex-1 min-w-0">
									<div class="font-semibold truncate">{notebook.title}</div>
									{#if notebook.description}
										<div class="text-xs text-gray-500 truncate mt-0.5">{notebook.description}</div>
									{/if}
									<div class="text-xs text-gray-400 mt-1">
										{formatDate(notebook.updated_at)}
									</div>
								</div>
								<button
									class="p-1 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition"
									on:click|stopPropagation|preventDefault={() => {
										selectedNotebook = notebook;
										showDeleteConfirm = true;
									}}
								>
									<EllipsisHorizontal className="size-4" />
								</button>
							</a>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Shared Notebooks -->
			{#if searchMode === 'notebooks' && sharedNotebooks.length > 0}
				<div class="mb-6">
					<h2 class="text-xs text-gray-500 dark:text-gray-400 font-medium mb-3 px-1">
						{$i18n.t('Shared with me')}
					</h2>
					<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
						{#each sharedNotebooks as notebook (notebook.id)}
							<a
								href="/trilium/{notebook.id}"
								class="flex items-start gap-3 p-4 border border-gray-100 dark:border-gray-800 rounded-2xl hover:bg-gray-50 dark:hover:bg-gray-850 transition cursor-pointer"
							>
								<div class="text-2xl">{notebook.icon || '📓'}</div>
								<div class="flex-1 min-w-0">
									<div class="font-semibold truncate">{notebook.title}</div>
									{#if notebook.description}
										<div class="text-xs text-gray-500 truncate mt-0.5">{notebook.description}</div>
									{/if}
									<div class="text-xs text-gray-400 mt-1">
										{formatDate(notebook.updated_at)}
									</div>
								</div>
							</a>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Empty State for Notebooks (only show when in notebook mode) -->
			{#if searchMode === 'notebooks' && filteredNotebooks.length === 0 && !query}
				<div class="w-full h-full flex flex-col items-center justify-center">
					<div class="pb-20 text-center">
						<div class="text-4xl mb-3">📓</div>
						<div class="text-xl font-medium text-gray-400 dark:text-gray-600">
							{$i18n.t('No Notebooks')}
						</div>
						<div class="mt-1 text-sm text-gray-300 dark:text-gray-700">
							{$i18n.t('Create your first notebook by clicking the button below.')}
						</div>
					</div>
				</div>
			{/if}
		</div>

		<!-- Create Button -->
		<div class="fixed bottom-5 right-5">
			<Tooltip content={$i18n.t('Create Notebook')}>
				<button
					class="p-3 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition"
					on:click={() => { showCreateModal = true; }}
				>
					<Plus className="size-5" strokeWidth="2.5" />
				</button>
			</Tooltip>
		</div>
	{:else}
		<div class="w-full h-full flex justify-center items-center">
			<Spinner className="size-5" />
		</div>
	{/if}
</div>
