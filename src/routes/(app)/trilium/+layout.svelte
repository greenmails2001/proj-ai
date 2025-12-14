<script lang="ts">
	import { toast } from 'svelte-sonner';
	import { onMount, getContext } from 'svelte';
	import { WEBUI_NAME, config, user, showSidebar as showWebUISidebar, mobile } from '$lib/stores';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';

	import { createNotebook, createPage, createSection, type NotebookForm, type PageForm, type SectionForm } from '$lib/apis/trilium';
	import TriliumSidebar from '$lib/components/trilium/TriliumSidebar.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let sidebarCollapsed = false;
	let sidebarComponent: TriliumSidebar;

	// Modal states
	let showCreateNotebook = false;
	let newNotebookTitle = '';
	let showCreatePage = false;
	let newPageTitle = '';
	let createPageSectionId: string | null = null;
	let createPageNotebookId: string | null = null;
	let showCreateSection = false;
	let newSectionTitle = '';
	let createSectionNotebookId: string | null = null;

	// Only show Trilium sidebar when inside a notebook (not on main listing page)
	$: showTriliumSidebar = $page.params.notebookId !== undefined;

	// WebUI sidebar width (matches Sidebar.svelte's 260px)
	const WEBUI_SIDEBAR_WIDTH = 260;

	// On desktop: push content when WebUI sidebar is open
	// On mobile/tablet: allow overlay (don't push)
	$: contentMarginLeft = !$mobile && $showWebUISidebar ? WEBUI_SIDEBAR_WIDTH : 0;

	const handleCreateNotebook = async () => {
		if (!newNotebookTitle.trim()) {
			toast.error($i18n.t('Notebook title is required'));
			return;
		}

		try {
			const form: NotebookForm = {
				title: newNotebookTitle.trim()
			};
			const notebook = await createNotebook(localStorage.token, form);
			if (notebook) {
				toast.success($i18n.t('Notebook created'));
				showCreateNotebook = false;
				newNotebookTitle = '';
				goto(`/trilium/${notebook.id}`);
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const handleCreatePage = async () => {
		if (!newPageTitle.trim() || !createPageSectionId) {
			toast.error($i18n.t('Page title is required'));
			return;
		}

		try {
			const form: PageForm = {
				section_id: createPageSectionId,
				title: newPageTitle.trim()
			};
			const newPage = await createPage(localStorage.token, form);
			if (newPage) {
				toast.success($i18n.t('Page created'));
				showCreatePage = false;
				newPageTitle = '';
				// Reload sidebar to show new page
				if (sidebarComponent) {
					sidebarComponent.reloadPagesForSection(createPageSectionId);
				}
				goto(`/trilium/${createPageNotebookId}/${createPageSectionId}/${newPage.id}`);
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const handleCreateSection = async () => {
		if (!newSectionTitle.trim() || !createSectionNotebookId) {
			toast.error($i18n.t('Section title is required'));
			return;
		}

		try {
			const form: SectionForm = {
				notebook_id: createSectionNotebookId,
				title: newSectionTitle.trim()
			};
			const newSection = await createSection(localStorage.token, form);
			if (newSection) {
				toast.success($i18n.t('Section created'));
				showCreateSection = false;
				newSectionTitle = '';
				// Reload sidebar to show new section
				if (sidebarComponent) {
					sidebarComponent.reloadNotebook(createSectionNotebookId);
				}
			}
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	onMount(async () => {
		// Check permission (same as notes feature for now)
		if (!($user?.role === 'admin' || ($user?.permissions?.features?.notes ?? true))) {
			goto('/');
			return;
		}

		loaded = true;
	});
</script>

<svelte:head>
	<title>
		{$i18n.t('Notebooks')} • {$WEBUI_NAME}
	</title>
</svelte:head>

<!-- Create Notebook Modal -->
{#if showCreateNotebook}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
		<div class="bg-white dark:bg-gray-900 rounded-2xl p-6 w-96 shadow-xl">
			<h3 class="text-lg font-semibold mb-4">{$i18n.t('Create Notebook')}</h3>
			<input
				type="text"
				class="w-full px-4 py-2 border border-gray-200 dark:border-gray-700 rounded-xl bg-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
				placeholder={$i18n.t('Notebook title')}
				bind:value={newNotebookTitle}
				on:keydown={(e) => e.key === 'Enter' && handleCreateNotebook()}
				autofocus
			/>
			<div class="flex justify-end gap-2 mt-4">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={() => { showCreateNotebook = false; newNotebookTitle = ''; }}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
					on:click={handleCreateNotebook}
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
				on:keydown={(e) => e.key === 'Enter' && handleCreatePage()}
				autofocus
			/>
			<div class="flex justify-end gap-2 mt-4">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={() => { showCreatePage = false; newPageTitle = ''; }}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
					on:click={handleCreatePage}
				>
					{$i18n.t('Create')}
				</button>
			</div>
		</div>
	</div>
{/if}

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
				on:keydown={(e) => e.key === 'Enter' && handleCreateSection()}
				autofocus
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
					on:click={handleCreateSection}
				>
					{$i18n.t('Create')}
				</button>
			</div>
		</div>
	</div>
{/if}

{#if loaded}
	<div
		class="w-full h-full flex transition-all duration-300"
		style="margin-left: {contentMarginLeft}px;"
	>
		<!-- Second Sidebar (Trilium tree view) - only when inside a notebook -->
		{#if showTriliumSidebar}
			<TriliumSidebar
				bind:this={sidebarComponent}
				collapsed={sidebarCollapsed}
				on:collapse={() => { sidebarCollapsed = true; }}
				on:expand={() => { sidebarCollapsed = false; }}
				on:create-notebook={() => { showCreateNotebook = true; }}
				on:create-section={(e) => {
					createSectionNotebookId = e.detail.notebookId;
					showCreateSection = true;
				}}
				on:create-page={(e) => {
					createPageSectionId = e.detail.sectionId;
					createPageNotebookId = e.detail.notebookId;
					showCreatePage = true;
				}}
			/>
		{/if}

		<!-- Main content -->
		<div class="flex-1 h-full overflow-hidden">
			<slot />
		</div>
	</div>
{/if}
