<script lang="ts">
	/**
	 * TriliumNext - Page Editor
	 *
	 * Full-featured page editor with:
	 * - TipTap/ProseMirror rich text editing
	 * - Auto-save with debounce
	 * - Version history access
	 * - Attributes panel
	 * - Page caching for fast navigation
	 * - Loading splash for transitions
	 */
	import { toast } from 'svelte-sonner';
	import { onMount, onDestroy, getContext } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { WEBUI_NAME, user } from '$lib/stores';

	import {
		getPage,
		getPageMeta,
		getPageChunks,
		getPageFullContent,
		invalidatePageCache,
		updatePage,
		updatePageContent,
		getChildPages,
		type PageWithBranch,
		type PageMeta,
		type ContentChunk
	} from '$lib/apis/trilium';

	// Cache service for fast page switching
	import {
		pageCacheService,
		isPageLoading,
		pageLoadingMessage,
		pageLoadingProgress,
		pageCacheStats
	} from '$lib/services/trilium/PageCacheService';

	// Tab state service for persisting open tabs to database
	import {
		tabStateService,
		openTabs,
		activeTabStore,
		isRestoringTabs,
		lastTabSyncTime
	} from '$lib/services/trilium/TabStateService';

	import ChevronLeft from '$lib/components/icons/ChevronLeft.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import LoadingSplash from '$lib/components/trilium/LoadingSplash.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import TriliumPageEditor from '$lib/components/trilium/TriliumPageEditor.svelte';
	import RevisionsPanel from '$lib/components/trilium/RevisionsPanel.svelte';
	import AIPanel from '$lib/components/trilium/AIPanel.svelte';
	import MindMapPanel from '$lib/components/trilium/MindMapPanel.svelte';
	import BacklinksPanel from '$lib/components/trilium/BacklinksPanel.svelte';
	import NoteMapPanel from '$lib/components/trilium/NoteMapPanel.svelte';
	import SearchPanel from '$lib/components/trilium/SearchPanel.svelte';
	import OptionsPanel from '$lib/components/trilium/OptionsPanel.svelte';
	import IconPicker from '$lib/components/trilium/IconPicker.svelte';
	// New TriliumNext-style panels
	import NoteInfoPanel from '$lib/components/trilium/NoteInfoPanel.svelte';
	import BasicPropertiesPanel from '$lib/components/trilium/BasicPropertiesPanel.svelte';
	import OwnedAttributesPanel from '$lib/components/trilium/OwnedAttributesPanel.svelte';
	import InheritedAttributesPanel from '$lib/components/trilium/InheritedAttributesPanel.svelte';
	import NotePathsPanel from '$lib/components/trilium/NotePathsPanel.svelte';
	import SimilarNotesPanel from '$lib/components/trilium/SimilarNotesPanel.svelte';
	import HighlightsListPanel from '$lib/components/trilium/HighlightsListPanel.svelte';
	import BookView from '$lib/components/trilium/BookView.svelte';
	import TabBar, { type Tab } from '$lib/components/trilium/TabBar.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let saving = false;
	let isLoadingContent = false; // Flag to prevent handleEditorChange during load
	let isLoadingPage = false; // Flag to prevent multiple loadPage() calls
	let pageData: PageWithBranch | null = null;

	// Editor state
	let editorValue = '';
	let editorHtml = '';
	let lastSavedContent = '';
	let hasUnsavedChanges = false;
	let saveTimeout: ReturnType<typeof setTimeout> | null = null;

	// UI state
	let showRevisions = false;
	let showAI = false;
	let showMindMap = false;
	let showBacklinks = false;
	let showNoteMap = false;
	let showSearch = false;
	let showOptions = false;
	let editingTitle = false;
	let titleInput = '';
	let showIconPicker = false;
	let iconButtonElement: HTMLElement;
	let pageIcon = '';

	// New TriliumNext-style panel states
	let showNoteInfo = false;
	let showBasicProps = false;
	let showOwnedAttrs = false;
	let showInheritedAttrs = false;
	let showNotePaths = false;
	let showSimilarNotes = false;
	let showHighlights = false;
	let showBookView = false;

	// Tab system - using stores from TabStateService
	// Local reactive aliases
	$: tabs = $openTabs;
	$: activeTabId = $activeTabStore;
	let editorElement: HTMLElement | null = null;

	// Child pages for BookView
	let childPages: PageWithBranch[] = [];

	// Auto-detect if this is a parent page (has children)
	$: hasChildren = childPages.length > 0;
	// Show BookView automatically for parent pages, but allow toggle to editor
	$: isParentPage = hasChildren;

	$: notebookId = $page.params.notebookId;
	$: sectionId = $page.params.sectionId;
	$: pageId = $page.params.pageId;

	// Track previous pageId to detect changes
	let previousPageId: string | null = null;

	// Reload page when pageId changes (navigation from sidebar)
	// Using function to avoid multiple reactive triggers
	const handlePageIdChange = (newPageId: string, wasLoaded: boolean, prevId: string | null) => {
		if (!newPageId || !wasLoaded || newPageId === prevId || isLoadingPage) {
			return;
		}
		console.log('[Trilium] Page change detected:', { newPageId, prevId, wasLoaded });
		// Save any pending changes before switching (but NOT during loading)
		if (hasUnsavedChanges && prevId && !isLoadingContent) {
			saveContent();
		}
		if (saveTimeout) {
			clearTimeout(saveTimeout);
			saveTimeout = null;
		}
		// Reset BookView toggle to default (auto-detect will handle it)
		showBookView = false;
		previousPageId = newPageId;
		loadPage();
	};

	$: handlePageIdChange(pageId, loaded, previousPageId);

	// Helper to close all side panels
	const closeAllPanels = () => {
		showRevisions = false;
		showAI = false;
		showMindMap = false;
		showBacklinks = false;
		showNoteMap = false;
		showNoteInfo = false;
		showBasicProps = false;
		showOwnedAttrs = false;
		showInheritedAttrs = false;
		showNotePaths = false;
		showSimilarNotes = false;
		showHighlights = false;
	};

	// Toggle panel with exclusive mode
	const togglePanel = (panel: string) => {
		const panelStates: Record<string, boolean> = {
			revisions: showRevisions,
			ai: showAI,
			mindMap: showMindMap,
			backlinks: showBacklinks,
			noteMap: showNoteMap,
			noteInfo: showNoteInfo,
			basicProps: showBasicProps,
			ownedAttrs: showOwnedAttrs,
			inheritedAttrs: showInheritedAttrs,
			notePaths: showNotePaths,
			similarNotes: showSimilarNotes,
			highlights: showHighlights
		};

		const isCurrentlyOpen = panelStates[panel];
		closeAllPanels();

		if (!isCurrentlyOpen) {
			switch (panel) {
				case 'revisions': showRevisions = true; break;
				case 'ai': showAI = true; break;
				case 'mindMap': showMindMap = true; break;
				case 'backlinks': showBacklinks = true; break;
				case 'noteMap': showNoteMap = true; break;
				case 'noteInfo': showNoteInfo = true; break;
				case 'basicProps': showBasicProps = true; break;
				case 'ownedAttrs': showOwnedAttrs = true; break;
				case 'inheritedAttrs': showInheritedAttrs = true; break;
				case 'notePaths': showNotePaths = true; break;
				case 'similarNotes': showSimilarNotes = true; break;
				case 'highlights': showHighlights = true; break;
			}
		}
	};

	const loadPage = async () => {
		// Prevent multiple simultaneous calls
		if (isLoadingPage) {
			console.log('[Trilium] loadPage() skipped - already loading');
			return;
		}
		console.log('[Trilium] loadPage() called for:', pageId);
		isLoadingPage = true;
		isLoadingContent = true; // Prevent handleEditorChange from detecting changes
		hasUnsavedChanges = false; // Reset unsaved state
		try {
			// Show loading splash
			pageCacheService.setLoading(true, 'Loading page...', 0);

			// Simple loading - use original getPage API (disabled chunking for now)
			pageCacheService.setLoading(true, 'Fetching page...', 50);
			pageData = await getPage(localStorage.token, pageId);

			editorValue = pageData.content?.content_md || '';
			editorHtml = pageData.content?.content_html || '';
			lastSavedContent = editorValue;
			titleInput = pageData.title;
			pageIcon = pageData.icon || '';

			// Update local cache with fresh data
			pageCacheService.setLoading(true, 'Caching...', 95);
			await pageCacheService.set({
				id: pageId,
				notebookId,
				sectionId,
				content: editorValue,
				title: titleInput,
				icon: pageIcon,
				lastModified: pageData?.updated_at || Date.now() / 1000,
				version: 1
			});

			// Load child pages for BookView
			try {
				childPages = await getChildPages(localStorage.token, pageId);
			} catch {
				childPages = [];
			}

			// Preload adjacent pages in background (sibling pages)
			if (childPages.length > 0) {
				const siblingIds = childPages.map(p => p.id).filter(id => id !== pageId);
				pageCacheService.preloadAdjacent(
					notebookId,
					sectionId,
					siblingIds.slice(0, 3),
					async (pid) => {
						const p = await getPage(localStorage.token, pid);
						return {
							id: pid,
							notebookId,
							sectionId,
							content: p.content?.content_md || '',
							title: p.title,
							icon: p.icon,
							lastModified: p.updated_at,
							version: 1
						};
					}
				);
			}

			// Update tab if exists
			updateCurrentTab();

			console.log('[Trilium] loadPage() completed successfully');
			pageCacheService.setLoading(false);
		} catch (error) {
			console.error('[Trilium] loadPage() error:', error);
			pageCacheService.setLoading(false);
			toast.error(`${error}`);
			goto(`/trilium/${notebookId}`);
		} finally {
			isLoadingPage = false;
			// Allow change detection after a short delay to let editor settle
			setTimeout(() => {
				isLoadingContent = false;
			}, 500);
		}
	};

	// Tab management - uses TabStateService for persistence
	const updateCurrentTab = () => {
		if (!pageData) return;

		// Check if tab already exists
		const existingTab = tabStateService.getTabByPageId(pageId);
		if (existingTab) {
			// Update existing tab
			tabStateService.updateTab(existingTab.id, {
				title: pageData.title,
				icon: pageData.icon
			});
			tabStateService.setActiveTab(existingTab.id);
		} else {
			// Add new tab (will automatically be set as active)
			const newTab: Tab = {
				id: `tab-${Date.now()}`,
				pageId,
				notebookId,
				sectionId,
				title: pageData.title,
				icon: pageData.icon
			};
			tabStateService.addTab(newTab);
		}
	};

	const handleTabSelect = (e: CustomEvent<{ tab: Tab }>) => {
		const tab = e.detail.tab;
		if (tab.pageId !== pageId) {
			// Set as active before navigating
			tabStateService.setActiveTab(tab.id);
			goto(`/trilium/${tab.notebookId}/${tab.sectionId}/${tab.pageId}`);
		}
	};

	const handleTabClose = (e: CustomEvent<{ tab: Tab }>) => {
		const tab = e.detail.tab;
		const wasActive = activeTabId === tab.id;

		// Remove tab via service (handles persistence)
		tabStateService.removeTab(tab.id);

		if (wasActive) {
			// Switch to another tab or go back
			const remainingTabs = tabStateService.getTabCount();
			if (remainingTabs > 0) {
				const activeTab = tabStateService.getActiveTab();
				if (activeTab) {
					goto(`/trilium/${activeTab.notebookId}/${activeTab.sectionId}/${activeTab.pageId}`);
				} else {
					goto(`/trilium/${notebookId}`);
				}
			} else {
				goto(`/trilium/${notebookId}`);
			}
		}
	};

	const handleTabsReorder = (e: CustomEvent<{ tabs: Tab[] }>) => {
		// Update order via service (handles persistence)
		tabStateService.reorderTabs(e.detail.tabs);
	};

	const handleCloseAll = () => {
		// Close all non-pinned tabs
		tabStateService.clearAll();
		goto(`/trilium/${notebookId}`);
	};

	const handleCloseOthers = (e: CustomEvent<{ keepTabId: string }>) => {
		tabStateService.closeOthers(e.detail.keepTabId);
	};

	const handleEditorChange = (e: { html: string; md: string }) => {
		// Skip change detection while loading content
		if (isLoadingContent) {
			return;
		}

		editorHtml = e.html;
		editorValue = e.md;
		hasUnsavedChanges = editorValue !== lastSavedContent;

		// Debounced auto-save (2 seconds after last change)
		if (saveTimeout) {
			clearTimeout(saveTimeout);
		}
		saveTimeout = setTimeout(() => {
			if (hasUnsavedChanges && !isLoadingContent) {
				saveContent();
			}
		}, 2000);
	};

	const saveContent = async () => {
		if (!pageData || saving || isLoadingPage || isLoadingContent) return;

		saving = true;
		try {
			await updatePageContent(localStorage.token, pageId, {
				content_html: editorHtml,
				content_md: editorValue
			});
			lastSavedContent = editorValue;
			hasUnsavedChanges = false;

			// Invalidate server-side cache (triggers re-chunking if needed)
			try {
				await invalidatePageCache(localStorage.token, pageId);
			} catch {
				// Ignore if chunking API not available
			}

			// Update local cache with new content
			await pageCacheService.set({
				id: pageId,
				notebookId,
				sectionId,
				content: editorValue,
				title: pageData.title,
				icon: pageData.icon,
				lastModified: Date.now() / 1000,
				version: 1
			});
		} catch (error) {
			toast.error($i18n.t('Failed to save: {{error}}', { error: `${error}` }));
		} finally {
			saving = false;
		}
	};

	const saveTitle = async () => {
		if (!pageData || !titleInput.trim()) return;

		try {
			await updatePage(localStorage.token, pageId, {
				title: titleInput.trim()
			});
			pageData.title = titleInput.trim();
			editingTitle = false;
			toast.success($i18n.t('Title updated'));
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const handleIconSelect = async (e: CustomEvent<{ icon: string }>) => {
		if (!pageData) return;
		const newIcon = e.detail.icon;
		try {
			await updatePage(localStorage.token, pageId, { icon: newIcon });
			pageIcon = newIcon;
			pageData.icon = newIcon;
			toast.success($i18n.t('Icon updated'));
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const handleIconRemove = async () => {
		if (!pageData) return;
		try {
			await updatePage(localStorage.token, pageId, { icon: '' });
			pageIcon = '';
			pageData.icon = '';
			toast.success($i18n.t('Icon removed'));
		} catch (error) {
			toast.error(`${error}`);
		}
	};

	const handleKeyDown = (e: KeyboardEvent) => {
		// Ctrl/Cmd + S to save
		if ((e.ctrlKey || e.metaKey) && e.key === 's') {
			e.preventDefault();
			saveContent();
		}
		// Ctrl/Cmd + Shift + F to open search
		if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'f') {
			e.preventDefault();
			showSearch = true;
		}
	};

	const formatDate = (timestamp: number) => {
		return new Date(timestamp * 1000).toLocaleString();
	};

	onMount(async () => {
		previousPageId = pageId;
		// Initialize tab state service (restores tabs from database)
		await tabStateService.init();
		await loadPage();
		loaded = true;
		window.addEventListener('keydown', handleKeyDown);
	});

	onDestroy(() => {
		// Save any pending changes before leaving
		if (saveTimeout) {
			clearTimeout(saveTimeout);
		}
		if (hasUnsavedChanges && !isLoadingPage && !isLoadingContent) {
			saveContent();
		}
		// Ensure tab state is saved
		tabStateService.sync();
		window.removeEventListener('keydown', handleKeyDown);
	});
</script>

<svelte:head>
	<title>{pageData?.title || $i18n.t('Page')} • {$WEBUI_NAME}</title>
</svelte:head>

<div class="w-full h-full flex flex-col">
	<!-- Loading Splash for page transitions -->
	<LoadingSplash
		show={$isPageLoading}
		message={$pageLoadingMessage}
		progress={$pageLoadingProgress}
		variant="overlay"
	/>

	{#if loaded && pageData}
		<!-- Header -->
		<div class="flex items-center gap-3 px-4 py-3 border-b border-gray-100 dark:border-gray-800">
			<a
				href="/trilium/{notebookId}"
				class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
			>
				<ChevronLeft className="size-5" />
			</a>

			<!-- Icon + Title (editable) -->
			<div class="flex-1 flex items-center gap-2">
				<!-- Icon Picker Button -->
				<button
					bind:this={iconButtonElement}
					class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition group"
					on:click={() => (showIconPicker = !showIconPicker)}
					title={$i18n.t('Click to change icon')}
				>
					{#if pageIcon}
						<span class="text-xl">{pageIcon}</span>
					{:else}
						<span class="text-gray-400 group-hover:text-gray-600 dark:group-hover:text-gray-300">
							<svg class="size-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.828 14.828a4 4 0 01-5.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
							</svg>
						</span>
					{/if}
				</button>

				<!-- Title -->
				{#if editingTitle}
					<input
						type="text"
						class="text-lg font-semibold bg-transparent border-b-2 border-blue-500 focus:outline-none flex-1"
						bind:value={titleInput}
						on:blur={saveTitle}
						on:keydown={(e) => {
							if (e.key === 'Enter') saveTitle();
							if (e.key === 'Escape') {
								titleInput = pageData?.title || '';
								editingTitle = false;
							}
						}}
						autofocus
					/>
				{:else}
					<button
						class="text-lg font-semibold hover:text-blue-600 dark:hover:text-blue-400 transition text-left"
						on:click={() => { editingTitle = true; }}
					>
						{pageData.title}
					</button>
				{/if}
			</div>

			<!-- Status indicator -->
			<div class="flex items-center gap-2">
				{#if saving}
					<span class="text-xs text-gray-500 flex items-center gap-1">
						<Spinner className="size-3" />
						{$i18n.t('Saving...')}
					</span>
				{:else if hasUnsavedChanges}
					<span class="text-xs text-orange-500">{$i18n.t('Unsaved changes')}</span>
				{:else}
					<span class="text-xs text-green-500">{$i18n.t('Saved')}</span>
				{/if}
			</div>

			<!-- Action buttons - Primary tools -->
			<div class="flex items-center gap-1">
				<Tooltip content={$i18n.t('Owned Attributes')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showOwnedAttrs ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('ownedAttrs')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Inherited Attributes')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showInheritedAttrs ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('inheritedAttrs')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('History')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showRevisions ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('revisions')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
						</svg>
					</button>
				</Tooltip>

				<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

				<!-- New TriliumNext panels -->
				<Tooltip content={$i18n.t('Note Info')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showNoteInfo ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('noteInfo')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Basic Properties')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showBasicProps ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('basicProps')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Note Paths')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showNotePaths ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('notePaths')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Similar Notes')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showSimilarNotes ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('similarNotes')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Highlights & Outline')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showHighlights ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('highlights')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" />
						</svg>
					</button>
				</Tooltip>

				<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

				<!-- Navigation/View toggle - Shows different modes based on page type -->
				{#if isParentPage}
					<!-- Parent page: toggle between BookView (default) and Editor -->
					<Tooltip content={showBookView ? $i18n.t('Book View') : $i18n.t('Edit Content')}>
						<button
							class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showBookView ? 'bg-blue-100 dark:bg-blue-900/50' : 'bg-green-100 dark:bg-green-900/50'}"
							on:click={() => { showBookView = !showBookView; }}
						>
							{#if showBookView}
								<!-- Show edit icon when in editor mode (toggle back to BookView) -->
								<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
								</svg>
							{:else}
								<!-- Show book icon when in BookView (toggle to editor) -->
								<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
								</svg>
							{/if}
						</button>
					</Tooltip>
					<!-- Child count badge -->
					{#if childPages.length > 0}
						<span class="ml-1 px-1.5 py-0.5 text-xs font-medium rounded-full bg-purple-100 dark:bg-purple-900/50 text-purple-700 dark:text-purple-300">
							{childPages.length}
						</span>
					{/if}
				{:else}
					<!-- Leaf page: toggle Book View (only useful if manually want to see empty state) -->
					<Tooltip content={$i18n.t('Book View')}>
						<button
							class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showBookView ? 'bg-green-100 dark:bg-green-900/50' : ''}"
							on:click={() => { showBookView = !showBookView; }}
						>
							<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
							</svg>
						</button>
					</Tooltip>
				{/if}

				<Tooltip content={$i18n.t('AI Assistant')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showAI ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('ai')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Mind Map')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showMindMap ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('mindMap')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Backlinks')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showBacklinks ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('backlinks')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Note Map')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition {showNoteMap ? 'bg-blue-100 dark:bg-blue-900/50' : ''}"
						on:click={() => togglePanel('noteMap')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z" />
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.879 16.121A3 3 0 1012.015 11L11 14H9c0 .768.293 1.536.879 2.121z" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Search Notes (Ctrl+Shift+F)')}>
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
						on:click={() => { showSearch = true; }}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
						</svg>
					</button>
				</Tooltip>

				<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

				<Tooltip content={$i18n.t('Save')} placement="bottom">
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
						on:click={saveContent}
						disabled={saving || !hasUnsavedChanges}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
						</svg>
					</button>
				</Tooltip>

				<Tooltip content={$i18n.t('Options')} placement="bottom">
					<button
						class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
						on:click={() => { showOptions = true; }}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
						</svg>
					</button>
				</Tooltip>
			</div>
		</div>

		<!-- Tab Bar -->
		{#if tabs.length > 0}
			<TabBar
				{tabs}
				{activeTabId}
				on:select={handleTabSelect}
				on:close={handleTabClose}
				on:reorder={handleTabsReorder}
				on:closeAll={handleCloseAll}
				on:closeOthers={handleCloseOthers}
			/>
		{/if}

		<!-- Main content area -->
		<div class="flex flex-1 overflow-hidden">
			<!-- Editor with TriliumNext-style toolbar -->
			<div class="flex-1 overflow-hidden" bind:this={editorElement}>
				{#if (isParentPage && !showBookView) || (!isParentPage && showBookView)}
					<!-- Book View (auto-layout child pages) - Default for parent pages -->
					<BookView
						pages={childPages}
						{notebookId}
						{sectionId}
						title={pageData?.title || ''}
						icon={pageData?.icon || '📚'}
						on:pageSelect={(e) => goto(`/trilium/${notebookId}/${sectionId}/${e.detail.pageId}`)}
					/>
				{:else}
					<TriliumPageEditor
						id="trilium-page-editor"
						className="min-h-[500px]"
						placeholder={$i18n.t('Start writing...')}
						value={editorValue}
						onChange={handleEditorChange}
					/>
				{/if}
			</div>

			<!-- Side panel (All panel types) -->
			{#if showRevisions || showAI || showMindMap || showBacklinks || showNoteMap || showNoteInfo || showBasicProps || showOwnedAttrs || showInheritedAttrs || showNotePaths || showSimilarNotes || showHighlights}
				<div class="w-80 border-l border-gray-100 dark:border-gray-800 overflow-hidden bg-gray-50 dark:bg-gray-900/50 flex flex-col">
					{#if showRevisions}
						<RevisionsPanel
							{pageId}
							on:restored={loadPage}
						/>
					{/if}

					{#if showAI}
						<AIPanel
							{pageId}
							pageContent={editorValue}
							pageTitle={pageData?.title || ''}
						/>
					{/if}

					{#if showMindMap}
						<MindMapPanel
							{pageId}
							pageTitle={pageData?.title || ''}
							pages={[]}
						/>
					{/if}

					{#if showBacklinks}
						<BacklinksPanel
							{pageId}
							{notebookId}
							{sectionId}
						/>
					{/if}

					{#if showNoteMap}
						<NoteMapPanel
							{pageId}
							{notebookId}
							{sectionId}
							pageTitle={pageData?.title || ''}
						/>
					{/if}

					<!-- New TriliumNext-style panels -->
					{#if showNoteInfo}
						<NoteInfoPanel
							page={pageData}
						/>
					{/if}

					{#if showBasicProps}
						<BasicPropertiesPanel
							{pageId}
							page={pageData}
							on:update={loadPage}
						/>
					{/if}

					{#if showOwnedAttrs}
						<OwnedAttributesPanel
							{pageId}
							page={pageData}
						/>
					{/if}

					{#if showInheritedAttrs}
						<InheritedAttributesPanel
							{pageId}
							{notebookId}
							{sectionId}
							page={pageData}
						/>
					{/if}

					{#if showNotePaths}
						<NotePathsPanel
							{pageId}
							{notebookId}
							{sectionId}
							page={pageData}
						/>
					{/if}

					{#if showSimilarNotes}
						<SimilarNotesPanel
							{pageId}
							{notebookId}
							{sectionId}
							page={pageData}
							pageContent={editorValue}
						/>
					{/if}

					{#if showHighlights}
						<HighlightsListPanel
							pageContent={editorValue}
							{editorElement}
						/>
					{/if}
				</div>
			{/if}
		</div>

		<!-- Footer with metadata -->
		<div class="px-4 py-2 border-t border-gray-100 dark:border-gray-800 text-xs text-gray-400 flex items-center justify-between">
			<div class="flex items-center gap-3">
				<span>
					{$i18n.t('Created')}: {formatDate(pageData.created_at)}
					{#if pageData.updated_at !== pageData.created_at}
						• {$i18n.t('Updated')}: {formatDate(pageData.updated_at)}
					{/if}
				</span>
				<!-- Cache status indicator -->
				{#if $pageCacheStats.memoryCount > 0 || $pageCacheStats.dbCount > 0}
					<span class="flex items-center gap-1 text-green-500" title="Page cached for fast loading">
						<svg class="size-3" fill="currentColor" viewBox="0 0 20 20">
							<path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
						</svg>
						Cached ({$pageCacheStats.memoryCount}M / {$pageCacheStats.dbCount}D)
					</span>
				{/if}
				<!-- Tab sync indicator -->
				{#if $isRestoringTabs}
					<span class="flex items-center gap-1 text-blue-500" title="Restoring tabs...">
						<Spinner className="size-3" />
						{$i18n.t('Syncing tabs...')}
					</span>
				{:else if $lastTabSyncTime}
					<span class="flex items-center gap-1 text-green-500" title="Tabs synced to database">
						<svg class="size-3" fill="currentColor" viewBox="0 0 20 20">
							<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
						</svg>
						{tabs.length} {$i18n.t('tabs synced')}
					</span>
				{/if}
			</div>
			<div class="flex items-center gap-2">
				<span class="text-gray-300 dark:text-gray-600">|</span>
				<span>Ctrl+S {$i18n.t('to save')}</span>
				<span class="text-gray-300 dark:text-gray-600">|</span>
				<span>Ctrl+Shift+F {$i18n.t('to search')}</span>
			</div>
		</div>
	{:else}
		<div class="w-full h-full flex justify-center items-center">
			<Spinner className="size-5" />
		</div>
	{/if}
</div>

<!-- Icon Picker (positioned relative to button) -->
<IconPicker
	bind:show={showIconPicker}
	currentIcon={pageIcon}
	anchorElement={iconButtonElement}
	on:select={handleIconSelect}
	on:remove={handleIconRemove}
/>

<!-- Search Panel Modal -->
<SearchPanel
	bind:show={showSearch}
	{notebookId}
/>

<!-- Options Panel Modal -->
<OptionsPanel
	bind:show={showOptions}
/>
