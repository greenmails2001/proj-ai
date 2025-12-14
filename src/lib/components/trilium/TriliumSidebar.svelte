<script lang="ts">
	/**
	 * TriliumNext Sidebar
	 *
	 * Tree-view sidebar showing:
	 * - All notebooks (owned + shared)
	 * - Sections within selected notebook
	 * - Pages within selected section
	 * - Quick actions (search, create)
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';

	import {
		getNotebooks,
		getNotebook,
		getPageTree,
		searchPages,
		type Notebook,
		type NotebookWithSections,
		type Section,
		type PageWithBranch,
		type SearchResult
	} from '$lib/apis/trilium';

	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Plus from '$lib/components/icons/Plus.svelte';
	import ChevronRight from '$lib/components/icons/ChevronRight.svelte';
	import PageContextMenu from '$lib/components/trilium/PageContextMenu.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let collapsed = false;

	// State
	let notebooks: Notebook[] = [];
	let selectedNotebook: NotebookWithSections | null = null;
	let selectedSectionId: string | null = null;
	let sectionPagesMap: Map<string, PageWithBranch[]> = new Map(); // Pages per section
	let expandedNotebooks: Set<string> = new Set();
	let expandedSections: Set<string> = new Set();
	let expandedPages: Set<string> = new Set();
	let loading = false;
	let searchQuery = '';
	let searchResults: SearchResult[] = [];
	let searching = false;

	// Context menu state
	let showContextMenu = false;
	let contextMenuPage: PageWithBranch | null = null;
	let contextMenuX = 0;
	let contextMenuY = 0;
	let contextMenuNotebookId = '';
	let contextMenuSectionId = '';

	// Current route params
	$: notebookId = $page.params.notebookId;
	$: sectionId = $page.params.sectionId;
	$: pageId = $page.params.pageId;

	// Auto-expand current notebook/section
	$: if (notebookId) {
		expandedNotebooks.add(notebookId);
		expandedNotebooks = expandedNotebooks;
		loadNotebookDetails(notebookId);
	}

	$: if (sectionId) {
		expandedSections.add(sectionId);
		expandedSections = expandedSections;
		selectedSectionId = sectionId;
		loadPagesForSection(sectionId);
	}

	const loadNotebooks = async () => {
		loading = true;
		try {
			notebooks = await getNotebooks(localStorage.token);
		} catch (error) {
			console.error('Failed to load notebooks:', error);
		} finally {
			loading = false;
		}
	};

	const loadNotebookDetails = async (id: string) => {
		try {
			selectedNotebook = await getNotebook(localStorage.token, id);
		} catch (error) {
			console.error('Failed to load notebook:', error);
		}
	};

	const loadPagesForSection = async (secId: string, forceReload = false) => {
		// Skip if already loaded (unless force reload)
		if (!forceReload && sectionPagesMap.has(secId)) return;

		try {
			const pages = await getPageTree(localStorage.token, secId);
			sectionPagesMap.set(secId, pages);
			sectionPagesMap = sectionPagesMap; // Trigger reactivity
		} catch (error) {
			console.error('Failed to load pages:', error);
			sectionPagesMap.set(secId, []);
			sectionPagesMap = sectionPagesMap;
		}
	};

	// Exported functions for parent component to call
	export const reloadPagesForSection = (secId: string) => {
		loadPagesForSection(secId, true);
	};

	export const reloadNotebook = async (nbId: string) => {
		await loadNotebookDetails(nbId);
	};

	export const reloadAll = () => {
		loadNotebooks();
	};

	const toggleNotebook = (id: string) => {
		if (expandedNotebooks.has(id)) {
			expandedNotebooks.delete(id);
		} else {
			expandedNotebooks.add(id);
			loadNotebookDetails(id);
		}
		expandedNotebooks = expandedNotebooks;
	};

	const toggleSection = (id: string) => {
		if (expandedSections.has(id)) {
			expandedSections.delete(id);
		} else {
			expandedSections.add(id);
			loadPagesForSection(id);
		}
		expandedSections = expandedSections;
	};

	const togglePage = (id: string) => {
		if (expandedPages.has(id)) {
			expandedPages.delete(id);
		} else {
			expandedPages.add(id);
		}
		expandedPages = expandedPages;
	};

	const handleSearch = async () => {
		if (!searchQuery.trim()) {
			searchResults = [];
			return;
		}

		searching = true;
		try {
			searchResults = await searchPages(localStorage.token, {
				query: searchQuery,
				limit: 20
			});
		} catch (error) {
			console.error('Search failed:', error);
			searchResults = [];
		} finally {
			searching = false;
		}
	};

	// Debounced search
	let searchTimeout: ReturnType<typeof setTimeout>;
	$: {
		if (searchTimeout) clearTimeout(searchTimeout);
		searchTimeout = setTimeout(handleSearch, 300);
		searchQuery; // Dependency
	}

	const handlePageContextMenu = (
		e: MouseEvent,
		pageItem: PageWithBranch,
		nbId: string,
		secId: string
	) => {
		e.preventDefault();
		contextMenuPage = pageItem;
		contextMenuX = e.clientX;
		contextMenuY = e.clientY;
		contextMenuNotebookId = nbId;
		contextMenuSectionId = secId;
		showContextMenu = true;
	};

	const handleContextMenuAction = (e: CustomEvent) => {
		const { page: actionPage, notebookId: nbId, sectionId: secId } = e.detail;
		const eventType = e.type;

		// Dispatch to parent for handling
		dispatch(eventType, { page: actionPage, notebookId: nbId, sectionId: secId });
	};

	onMount(() => {
		loadNotebooks();
	});
</script>

{#if !collapsed}
	<div
		class="w-64 h-full flex flex-col bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
		in:slide={{ axis: 'x', duration: 200 }}
	>
		<!-- Header -->
		<div class="p-3 border-b border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between mb-2">
				<h3 class="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
					<span>📓</span>
					<span>{$i18n.t('Notebooks')}</span>
				</h3>
				<div class="flex items-center gap-1">
					<Tooltip content={$i18n.t('New Notebook')}>
						<button
							class="p-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
							on:click={() => dispatch('create-notebook')}
						>
							<Plus className="size-4" />
						</button>
					</Tooltip>
					<Tooltip content={$i18n.t('Collapse')}>
						<button
							class="p-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-400"
							on:click={() => dispatch('collapse')}
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
							</svg>
						</button>
					</Tooltip>
				</div>
			</div>

			<!-- Search -->
			<div class="relative">
				<input
					type="text"
					bind:value={searchQuery}
					placeholder={$i18n.t('Search pages...')}
					class="w-full px-3 py-1.5 pl-8 text-sm border border-gray-200 dark:border-gray-700 rounded-lg
						bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-white
						focus:ring-2 focus:ring-blue-500 focus:border-transparent"
				/>
				<svg class="absolute left-2.5 top-2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
				</svg>
				{#if searching}
					<div class="absolute right-2.5 top-2">
						<Spinner className="size-4" />
					</div>
				{/if}
			</div>
		</div>

		<!-- Search Results -->
		{#if searchQuery && searchResults.length > 0}
			<div class="flex-1 overflow-y-auto p-2">
				<div class="text-xs text-gray-500 mb-2 px-2">{$i18n.t('Search Results')}</div>
				{#each searchResults as result (result.page_id)}
					<a
						href="/trilium/{result.notebook_id}/{result.section_id}/{result.page_id}"
						class="block px-3 py-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition"
					>
						<div class="font-medium text-sm truncate">{result.title}</div>
						<div class="text-xs text-gray-500 truncate">
							{result.notebook_title} / {result.section_title}
						</div>
						{#if result.snippet}
							<div class="text-xs text-gray-400 mt-1 line-clamp-2">{result.snippet}</div>
						{/if}
					</a>
				{/each}
			</div>
		{:else if searchQuery && !searching}
			<div class="flex-1 flex items-center justify-center text-gray-400 text-sm">
				{$i18n.t('No results found')}
			</div>
		{:else}
			<!-- Notebook Tree -->
			<div class="flex-1 overflow-y-auto">
				{#if loading}
					<div class="flex justify-center py-8">
						<Spinner className="size-5" />
					</div>
				{:else if notebooks.length === 0}
					<div class="text-center py-8 text-gray-400 text-sm">
						{$i18n.t('No notebooks yet')}
					</div>
				{:else}
					<div class="py-2">
						{#each notebooks as notebook (notebook.id)}
							{@const isExpanded = expandedNotebooks.has(notebook.id)}
							{@const isActive = notebookId === notebook.id}
							{@const nbSections = isExpanded && selectedNotebook?.id === notebook.id ? selectedNotebook.sections : []}

							<div class="px-2">
								<!-- Notebook Row -->
								<div class="flex items-center group">
									<button
										class="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded"
										on:click={() => toggleNotebook(notebook.id)}
									>
										<ChevronRight className="size-3 transition {isExpanded ? 'rotate-90' : ''}" />
									</button>
									<a
										href="/trilium/{notebook.id}"
										class="flex-1 flex items-center gap-2 px-2 py-1.5 rounded-lg transition
											{isActive ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400' : 'hover:bg-gray-100 dark:hover:bg-gray-800'}"
									>
										<span>{notebook.icon || '📓'}</span>
										<span class="text-sm truncate">{notebook.title}</span>
									</a>
									<!-- Add Section button (visible on hover) -->
									<Tooltip content={$i18n.t('Add Section')}>
										<button
											class="p-0.5 opacity-0 group-hover:opacity-100 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
											on:click|stopPropagation={() => dispatch('create-section', { notebookId: notebook.id })}
										>
											<Plus className="size-3" />
										</button>
									</Tooltip>
								</div>

								<!-- Sections -->
								{#if isExpanded && nbSections.length > 0}
									<div class="ml-4 border-l border-gray-200 dark:border-gray-700 pl-2 mt-1">
										{#each nbSections as section (section.id)}
											{@const isSectionExpanded = expandedSections.has(section.id)}
											{@const isSectionActive = sectionId === section.id}
											{@const sectionPages = sectionPagesMap.get(section.id) || []}

											<div>
												<!-- Section Row -->
												<div class="flex items-center group">
													<button
														class="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded"
														on:click={() => toggleSection(section.id)}
													>
														<ChevronRight className="size-3 transition {isSectionExpanded ? 'rotate-90' : ''}" />
													</button>
													<button
														class="flex-1 flex items-center gap-2 px-2 py-1 rounded-lg transition text-left
															{isSectionActive ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400' : 'hover:bg-gray-100 dark:hover:bg-gray-800'}"
														on:click={() => {
															selectedSectionId = section.id;
															loadPagesForSection(section.id);
														}}
													>
														<span class="text-xs">{section.icon || '📑'}</span>
														<span class="text-sm truncate">{section.title}</span>
													</button>
													<!-- Add Page button (visible on hover) -->
													<Tooltip content={$i18n.t('Add Page')}>
														<button
															class="p-0.5 opacity-0 group-hover:opacity-100 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
															on:click|stopPropagation={() => dispatch('create-page', { sectionId: section.id, notebookId: notebook.id })}
														>
															<Plus className="size-3" />
														</button>
													</Tooltip>
												</div>

												<!-- Pages -->
												{#if isSectionExpanded && sectionPages.length > 0}
													<div class="ml-4 border-l border-gray-200 dark:border-gray-700 pl-2 mt-1">
														{#each sectionPages as pageItem (pageItem.id)}
															{@const hasChildren = pageItem.children && pageItem.children.length > 0}
															{@const isPageExpanded = expandedPages.has(pageItem.id)}
															{@const isPageActive = pageId === pageItem.id}

															<div>
																<div class="flex items-center">
																	{#if hasChildren}
																		<button
																			class="p-0.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded"
																			on:click={() => togglePage(pageItem.id)}
																		>
																			<ChevronRight className="size-2.5 transition {isPageExpanded ? 'rotate-90' : ''}" />
																		</button>
																	{:else}
																		<span class="w-4"></span>
																	{/if}
																	<a
																		href="/trilium/{notebook.id}/{section.id}/{pageItem.id}"
																		class="flex-1 px-2 py-1 text-sm rounded transition truncate
																			{isPageActive ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 font-medium' : 'hover:bg-gray-100 dark:hover:bg-gray-800'}"
																		on:contextmenu={(e) => handlePageContextMenu(e, pageItem, notebook.id, section.id)}
																	>
																		{#if pageItem.icon}<span class="mr-1">{pageItem.icon}</span>{/if}{pageItem.title}
																	</a>
																</div>

																<!-- Nested Pages (children) -->
																{#if hasChildren && isPageExpanded}
																	<div class="ml-4 border-l border-gray-200 dark:border-gray-700 pl-2">
																		{#each pageItem.children || [] as child (child.id)}
																			<a
																				href="/trilium/{notebook.id}/{section.id}/{child.id}"
																				class="block px-2 py-1 text-sm rounded transition truncate
																					{pageId === child.id ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 font-medium' : 'hover:bg-gray-100 dark:hover:bg-gray-800'}"
																				on:contextmenu={(e) => handlePageContextMenu(e, child, notebook.id, section.id)}
																			>
																				{#if child.icon}<span class="mr-1">{child.icon}</span>{/if}{child.title}
																			</a>
																		{/each}
																	</div>
																{/if}
															</div>
														{/each}
													</div>
												{/if}
											</div>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			</div>
		{/if}

		<!-- Footer -->
		<div class="p-3 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
			<div class="flex items-center justify-between text-xs text-gray-500">
				<span>{notebooks.length} {$i18n.t('notebooks')}</span>
				<a href="/trilium" class="text-blue-500 hover:underline">{$i18n.t('View all')}</a>
			</div>
		</div>
	</div>
{:else}
	<!-- Collapsed state -->
	<div
		class="w-12 h-full flex flex-col items-center py-4 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
		in:slide={{ axis: 'x', duration: 200 }}
	>
		<Tooltip content={$i18n.t('Expand Notebooks')} placement="right">
			<button
				class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 mb-4"
				on:click={() => dispatch('expand')}
			>
				<svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
				</svg>
			</button>
		</Tooltip>

		<div class="flex-1 flex flex-col gap-1 overflow-y-auto px-1">
			{#each notebooks.slice(0, 10) as notebook (notebook.id)}
				<Tooltip content={notebook.title} placement="right">
					<a
						href="/trilium/{notebook.id}"
						class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition
							{notebookId === notebook.id ? 'bg-blue-100 dark:bg-blue-900/30' : ''}"
					>
						<span class="text-base">{notebook.icon || '📓'}</span>
					</a>
				</Tooltip>
			{/each}
		</div>
	</div>
{/if}

<!-- Page Context Menu -->
<PageContextMenu
	bind:show={showContextMenu}
	page={contextMenuPage}
	x={contextMenuX}
	y={contextMenuY}
	notebookId={contextMenuNotebookId}
	sectionId={contextMenuSectionId}
	on:open-tab={handleContextMenuAction}
	on:insert-after={handleContextMenuAction}
	on:insert-child={handleContextMenuAction}
	on:cut={handleContextMenuAction}
	on:copy={handleContextMenuAction}
	on:paste-into={handleContextMenuAction}
	on:paste-after={handleContextMenuAction}
	on:export-subtree={handleContextMenuAction}
	on:export-single={handleContextMenuAction}
	on:export-pdf={handleContextMenuAction}
	on:export-html={handleContextMenuAction}
	on:export-md={handleContextMenuAction}
	on:import={handleContextMenuAction}
	on:protect={handleContextMenuAction}
	on:clone={handleContextMenuAction}
	on:move={handleContextMenuAction}
	on:edit-prefix={handleContextMenuAction}
	on:collapse-tree={handleContextMenuAction}
	on:force-reload={handleContextMenuAction}
	on:convert-text={handleContextMenuAction}
	on:convert-code={handleContextMenuAction}
	on:sort-alpha={handleContextMenuAction}
	on:sort-date={handleContextMenuAction}
	on:delete={handleContextMenuAction}
/>
