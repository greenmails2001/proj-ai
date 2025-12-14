<script lang="ts">
	/**
	 * TriliumNext - Notebook Detail Page
	 *
	 * Shows sections as tabs and pages in a tree structure.
	 * This is the main workspace for a notebook.
	 */
	import { toast } from 'svelte-sonner';
	import { onMount, getContext } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { WEBUI_NAME, user } from '$lib/stores';

	import {
		getNotebook,
		createSection,
		deleteSection,
		getPageTree,
		createPage,
		deleteBranch
	} from '$lib/apis/trilium';
	import type {
		NotebookWithSections,
		Section,
		PageWithBranch,
		SectionForm,
		PageForm
	} from '$lib/apis/trilium';

	import Plus from '$lib/components/icons/Plus.svelte';
	import ChevronLeft from '$lib/components/icons/ChevronLeft.svelte';
	import ChevronRight from '$lib/components/icons/ChevronRight.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import ClonePageModal from '$lib/components/trilium/ClonePageModal.svelte';
	import PageContextMenu from '$lib/components/trilium/PageContextMenu.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let notebook: NotebookWithSections | null = null;
	let selectedSectionId: string | null = null;
	let pages: PageWithBranch[] = [];
	let expandedPages: Set<string> = new Set();

	// Modal states
	let showCreateSection = false;
	let newSectionTitle = '';
	let showCreatePage = false;
	let newPageTitle = '';
	let newPageParentId: string | null = null;

	// Context menu and clone modal states
	let showContextMenu = false;
	let contextMenuX = 0;
	let contextMenuY = 0;
	let contextMenuPage: PageWithBranch | null = null;
	let showCloneModal = false;
	let pageToClone: PageWithBranch | null = null;

	$: notebookId = $page.params.notebookId;
	$: selectedSection = notebook?.sections?.find(s => s.id === selectedSectionId) || null;

	const loadNotebook = async () => {
		try {
			notebook = await getNotebook(localStorage.token, notebookId);
			// Select first section by default
			if (notebook?.sections?.length > 0 && !selectedSectionId) {
				selectedSectionId = notebook.sections[0].id;
			}
		} catch (error) {
			toast.error(`${error}`);
			goto('/trilium');
		}
	};

	const loadPages = async () => {
		if (!selectedSectionId) {
			pages = [];
			return;
		}
		try {
			pages = await getPageTree(localStorage.token, selectedSectionId);
		} catch (error) {
			toast.error(`${error}`);
			pages = [];
		}
	};

	// Reload pages when section changes
	$: if (selectedSectionId) {
		loadPages();
	}

	const createSectionHandler = async () => {
		if (!newSectionTitle.trim()) {
			toast.error($i18n.t('Section title is required'));
			return;
		}

		try {
			const form: SectionForm = {
				notebook_id: notebookId,
				title: newSectionTitle.trim()
			};
			const section = await createSection(localStorage.token, form);
			if (section) {
				toast.success($i18n.t('Section created'));
				showCreateSection = false;
				newSectionTitle = '';
				await loadNotebook();
				selectedSectionId = section.id;
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const createPageHandler = async () => {
		if (!newPageTitle.trim() || !selectedSectionId) {
			toast.error($i18n.t('Page title is required'));
			return;
		}

		try {
			const form: PageForm = {
				section_id: selectedSectionId,
				title: newPageTitle.trim(),
				parent_id: newPageParentId || undefined
			};
			const page = await createPage(localStorage.token, form);
			if (page) {
				toast.success($i18n.t('Page created'));
				showCreatePage = false;
				newPageTitle = '';
				newPageParentId = null;
				await loadPages();
				// Navigate to the page
				goto(`/trilium/${notebookId}/${selectedSectionId}/${page.id}`);
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const toggleExpand = (pageId: string) => {
		if (expandedPages.has(pageId)) {
			expandedPages.delete(pageId);
		} else {
			expandedPages.add(pageId);
		}
		expandedPages = expandedPages; // Trigger reactivity
	};

	const handleContextMenu = (e: MouseEvent, pageItem: PageWithBranch) => {
		e.preventDefault();
		contextMenuX = e.clientX;
		contextMenuY = e.clientY;
		contextMenuPage = pageItem;
		showContextMenu = true;
	};

	const handleClone = (pageItem: PageWithBranch) => {
		pageToClone = pageItem;
		showCloneModal = true;
	};

	const handleDelete = async (pageItem: PageWithBranch) => {
		if (!pageItem.branch?.id) {
			toast.error($i18n.t('Cannot delete: no branch found'));
			return;
		}

		if (!confirm($i18n.t('Are you sure you want to delete this page from this section?'))) {
			return;
		}

		try {
			await deleteBranch(localStorage.token, pageItem.branch.id);
			toast.success($i18n.t('Page removed'));
			await loadPages();
		} catch (error) {
			toast.error($i18n.t('Failed to delete: {{error}}', { error: `${error}` }));
		}
	};

	const handleAddSubpage = (parentPage: PageWithBranch) => {
		newPageParentId = parentPage.id;
		showCreatePage = true;
	};

	onMount(async () => {
		await loadNotebook();
		loaded = true;
	});
</script>

<svelte:head>
	<title>{notebook?.title || $i18n.t('Notebook')} • {$WEBUI_NAME}</title>
</svelte:head>

<!-- Create Section Modal -->
{#if showCreateSection}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
		<div class="bg-white dark:bg-gray-900 rounded-2xl p-6 w-96 shadow-xl">
			<h3 class="text-lg font-semibold mb-4">{$i18n.t('Create Section')}</h3>
			<input
				type="text"
				class="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-xl bg-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
				placeholder={$i18n.t('Section title')}
				bind:value={newSectionTitle}
				on:keydown={(e) => e.key === 'Enter' && createSectionHandler()}
			/>
			<div class="flex justify-end gap-2 mt-4">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={() => { showCreateSection = false; newSectionTitle = ''; }}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
					on:click={createSectionHandler}
				>
					{$i18n.t('Create')}
				</button>
			</div>
		</div>
	</div>
{/if}

<!-- Create Page Modal -->
{#if showCreatePage}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
		<div class="bg-white dark:bg-gray-900 rounded-2xl p-6 w-96 shadow-xl">
			<h3 class="text-lg font-semibold mb-4">{$i18n.t('Create Page')}</h3>
			<input
				type="text"
				class="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-xl bg-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
				placeholder={$i18n.t('Page title')}
				bind:value={newPageTitle}
				on:keydown={(e) => e.key === 'Enter' && createPageHandler()}
			/>
			<div class="flex justify-end gap-2 mt-4">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={() => { showCreatePage = false; newPageTitle = ''; newPageParentId = null; }}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
					on:click={createPageHandler}
				>
					{$i18n.t('Create')}
				</button>
			</div>
		</div>
	</div>
{/if}

<div class="w-full h-full flex flex-col">
	{#if loaded && notebook}
		<!-- Header -->
		<div class="flex items-center gap-3 px-4 py-3 border-b border-gray-100 dark:border-gray-800">
			<a
				href="/trilium"
				class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
			>
				<ChevronLeft className="size-5" />
			</a>
			<div class="text-xl">{notebook.icon || '📓'}</div>
			<h1 class="text-lg font-semibold">{notebook.title}</h1>
		</div>

		<!-- Section Tabs -->
		<div class="flex items-center gap-1 px-4 py-2 border-b border-gray-100 dark:border-gray-800 overflow-x-auto">
			{#each notebook.sections || [] as section (section.id)}
				<button
					class="px-4 py-2 rounded-lg transition whitespace-nowrap {selectedSectionId === section.id
						? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400'
						: 'hover:bg-gray-100 dark:hover:bg-gray-800'
					}"
					on:click={() => { selectedSectionId = section.id; }}
				>
					{section.icon || ''} {section.title}
				</button>
			{/each}
			<Tooltip content={$i18n.t('Add Section')}>
				<button
					class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
					on:click={() => { showCreateSection = true; }}
				>
					<Plus className="size-4" />
				</button>
			</Tooltip>
		</div>

		<!-- Main Content -->
		<div class="flex flex-1 overflow-hidden">
			<!-- Page Tree (Left Sidebar) -->
			<div class="w-64 border-r border-gray-100 dark:border-gray-800 overflow-y-auto">
				<div class="p-2">
					{#if selectedSection}
						<div class="flex items-center justify-between mb-2 px-2">
							<span class="text-xs text-gray-500 font-medium">{$i18n.t('Pages')}</span>
							<Tooltip content={$i18n.t('Add Page')}>
								<button
									class="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition"
									on:click={() => { showCreatePage = true; }}
								>
									<Plus className="size-3.5" />
								</button>
							</Tooltip>
						</div>

						{#if pages.length > 0}
							{#each pages as pageItem (pageItem.id)}
								{@const hasChildren = pageItem.children && pageItem.children.length > 0}
								{@const isExpanded = expandedPages.has(pageItem.id)}
								<div class="mb-0.5">
									<a
										href="/trilium/{notebookId}/{selectedSectionId}/{pageItem.id}"
										class="flex items-center gap-1.5 px-2 py-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition text-sm group"
										on:contextmenu={(e) => handleContextMenu(e, pageItem)}
									>
										{#if hasChildren}
											<button
												class="p-0.5"
												on:click|stopPropagation|preventDefault={() => toggleExpand(pageItem.id)}
											>
												<ChevronRight className="size-3 transition {isExpanded ? 'rotate-90' : ''}" />
											</button>
										{:else}
											<span class="w-4"></span>
										{/if}
										<span class="truncate flex-1">{pageItem.title}</span>
										<!-- Clone indicator if page has multiple branches -->
										{#if pageItem.branch?.prefix}
											<span class="text-xs text-gray-400">{pageItem.branch.prefix}</span>
										{/if}
									</a>

									{#if hasChildren && isExpanded}
										<div class="ml-4 border-l border-gray-200 dark:border-gray-700 pl-2">
											{#each pageItem.children || [] as child (child.id)}
												<a
													href="/trilium/{notebookId}/{selectedSectionId}/{child.id}"
													class="flex items-center gap-1.5 px-2 py-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition text-sm"
													on:contextmenu={(e) => handleContextMenu(e, child)}
												>
													<span class="truncate">{child.title}</span>
													{#if child.branch?.prefix}
														<span class="text-xs text-gray-400">{child.branch.prefix}</span>
													{/if}
												</a>
											{/each}
										</div>
									{/if}
								</div>
							{/each}
						{:else}
							<div class="text-center py-8 text-gray-400 text-sm">
								{$i18n.t('No pages yet')}
							</div>
						{/if}
					{:else}
						<div class="text-center py-8 text-gray-400 text-sm">
							{$i18n.t('Create a section to start')}
						</div>
					{/if}
				</div>
			</div>

			<!-- Page Content (Right) -->
			<div class="flex-1 flex items-center justify-center bg-gray-50 dark:bg-gray-900/50">
				<div class="text-center text-gray-400">
					<div class="text-4xl mb-2">📝</div>
					<div>{$i18n.t('Select a page to view')}</div>
				</div>
			</div>
		</div>
	{:else}
		<div class="w-full h-full flex justify-center items-center">
			<Spinner className="size-5" />
		</div>
	{/if}
</div>

<!-- Context Menu -->
<PageContextMenu
	bind:show={showContextMenu}
	page={contextMenuPage}
	x={contextMenuX}
	y={contextMenuY}
	on:clone={(e) => handleClone(e.detail.page)}
	on:delete={(e) => handleDelete(e.detail.page)}
	on:add-subpage={(e) => handleAddSubpage(e.detail.page)}
	on:attributes={(e) => goto(`/trilium/${notebookId}/${selectedSectionId}/${e.detail.page.id}?tab=attributes`)}
	on:history={(e) => goto(`/trilium/${notebookId}/${selectedSectionId}/${e.detail.page.id}?tab=history`)}
/>

<!-- Clone Page Modal -->
{#if pageToClone && selectedSectionId}
	<ClonePageModal
		bind:show={showCloneModal}
		page={pageToClone}
		currentSectionId={selectedSectionId}
		on:cloned={() => loadPages()}
		on:close={() => { pageToClone = null; }}
	/>
{/if}
