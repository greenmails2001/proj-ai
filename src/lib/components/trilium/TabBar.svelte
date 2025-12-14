<script lang="ts">
	/**
	 * Tab Bar Component (TriliumNext-style)
	 *
	 * Multiple tabs support like browser tabs:
	 * - Open notes in new tabs
	 * - Close tabs
	 * - Drag and drop to reorder
	 * - Tab context menu
	 * - Keyboard shortcuts (Ctrl+W to close, Ctrl+Tab to switch)
	 */
	import { createEventDispatcher, getContext, onMount, onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import { fade, slide } from 'svelte/transition';
	import { flip } from 'svelte/animate';

	const i18n = getContext('i18n');

	// Animation config (defined separately to avoid parsing issues)
	const flipConfig = { duration: 200 };
	const dispatch = createEventDispatcher();

	// Tab interface
	export interface Tab {
		id: string;
		pageId: string;
		notebookId: string;
		sectionId: string;
		title: string;
		icon?: string;
		isModified?: boolean;
		isPinned?: boolean;
	}

	// Props
	export let tabs: Tab[] = [];
	export let activeTabId: string = '';
	export let maxTabs: number = 20;

	// State
	let showContextMenu = false;
	let contextMenuTab: Tab | null = null;
	let contextMenuX = 0;
	let contextMenuY = 0;
	let draggedTab: Tab | null = null;
	let dragOverTabId: string | null = null;

	// Methods
	export function openTab(tab: Omit<Tab, 'id'>): Tab {
		// Check if tab already exists
		const existing = tabs.find((t) => t.pageId === tab.pageId);
		if (existing) {
			activeTabId = existing.id;
			return existing;
		}

		// Check max tabs
		if (tabs.length >= maxTabs) {
			// Close oldest non-pinned tab
			const nonPinned = tabs.filter((t) => !t.isPinned);
			if (nonPinned.length > 0) {
				closeTab(nonPinned[0].id);
			}
		}

		const newTab: Tab = {
			...tab,
			id: crypto.randomUUID()
		};

		tabs = [...tabs, newTab];
		activeTabId = newTab.id;
		saveTabs();
		return newTab;
	}

	export function closeTab(tabId: string) {
		const index = tabs.findIndex((t) => t.id === tabId);
		if (index === -1) return;

		const tab = tabs[index];
		if (tab.isPinned) return; // Can't close pinned tabs

		// Dispatch close event to parent - let TabStateService handle persistence
		dispatch('close', { tab });
		// Note: Parent will handle removing from tabs and navigation
	}

	export function closeAllTabs() {
		// Dispatch closeAll event to parent
		dispatch('closeAll');
	}

	export function closeOtherTabs(keepTabId: string) {
		// Dispatch closeOthers event to parent
		dispatch('closeOthers', { keepTabId });
	}

	function selectTab(tab: Tab) {
		activeTabId = tab.id;
		navigateToTab(tab);
		dispatch('select', { tab });
	}

	function navigateToTab(tab: Tab) {
		goto(`/trilium/${tab.notebookId}/${tab.sectionId}/${tab.pageId}`);
	}

	function togglePinTab(tabId: string) {
		tabs = tabs.map((t) =>
			t.id === tabId ? { ...t, isPinned: !t.isPinned } : t
		);
		saveTabs();
	}

	function duplicateTab(tab: Tab) {
		// NOTE: Duplicate is intentionally disabled because we don't allow
		// the same page to appear multiple times in tabs.
		// This function is kept for potential future use with copy-to-new-page feature.
		// Instead, just navigate to the tab (effectively a no-op since it's the same page)
		selectTab(tab);
	}

	// Context menu
	function showTabContextMenu(e: MouseEvent, tab: Tab) {
		e.preventDefault();
		contextMenuTab = tab;
		contextMenuX = e.clientX;
		contextMenuY = e.clientY;
		showContextMenu = true;
	}

	function hideContextMenu() {
		showContextMenu = false;
		contextMenuTab = null;
	}

	// Drag and drop
	function handleDragStart(e: DragEvent, tab: Tab) {
		if (tab.isPinned) {
			e.preventDefault();
			return;
		}
		draggedTab = tab;
		if (e.dataTransfer) {
			e.dataTransfer.effectAllowed = 'move';
		}
	}

	function handleDragOver(e: DragEvent, tab: Tab) {
		e.preventDefault();
		if (draggedTab && draggedTab.id !== tab.id && !tab.isPinned) {
			dragOverTabId = tab.id;
		}
	}

	function handleDragLeave() {
		dragOverTabId = null;
	}

	function handleDrop(e: DragEvent, targetTab: Tab) {
		e.preventDefault();
		if (!draggedTab || draggedTab.id === targetTab.id) return;

		const fromIndex = tabs.findIndex((t) => t.id === draggedTab!.id);
		const toIndex = tabs.findIndex((t) => t.id === targetTab.id);

		if (fromIndex !== -1 && toIndex !== -1) {
			const newTabs = [...tabs];
			const [removed] = newTabs.splice(fromIndex, 1);
			newTabs.splice(toIndex, 0, removed);
			tabs = newTabs;
			saveTabs();
		}

		draggedTab = null;
		dragOverTabId = null;
	}

	function handleDragEnd() {
		draggedTab = null;
		dragOverTabId = null;
	}

	// Keyboard shortcuts
	function handleKeyDown(e: KeyboardEvent) {
		// Ctrl+W - Close current tab
		if ((e.ctrlKey || e.metaKey) && e.key === 'w') {
			e.preventDefault();
			if (activeTabId) {
				closeTab(activeTabId);
			}
		}

		// Ctrl+Tab - Next tab
		if ((e.ctrlKey || e.metaKey) && e.key === 'Tab' && !e.shiftKey) {
			e.preventDefault();
			const currentIndex = tabs.findIndex((t) => t.id === activeTabId);
			const nextIndex = (currentIndex + 1) % tabs.length;
			selectTab(tabs[nextIndex]);
		}

		// Ctrl+Shift+Tab - Previous tab
		if ((e.ctrlKey || e.metaKey) && e.key === 'Tab' && e.shiftKey) {
			e.preventDefault();
			const currentIndex = tabs.findIndex((t) => t.id === activeTabId);
			const prevIndex = (currentIndex - 1 + tabs.length) % tabs.length;
			selectTab(tabs[prevIndex]);
		}
	}

	// Persistence - DISABLED: Now handled by TabStateService in +page.svelte
	// The parent component passes tabs and activeTabId as props
	// and handles persistence via TabStateService (PostgreSQL)
	function saveTabs() {
		// Emit event instead of saving directly
		dispatch('reorder', { tabs });
	}

	function loadTabs() {
		// No-op: tabs are loaded by parent via TabStateService
	}

	onMount(() => {
		// Don't load tabs - they come from props via TabStateService
		window.addEventListener('keydown', handleKeyDown);
		window.addEventListener('click', hideContextMenu);
	});

	onDestroy(() => {
		window.removeEventListener('keydown', handleKeyDown);
		window.removeEventListener('click', hideContextMenu);
	});
</script>

<div class="tab-bar flex items-center bg-gray-100 dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 overflow-x-auto">
	<!-- Tabs -->
	<div class="flex items-center flex-1 min-w-0">
		{#each tabs as tab (tab.id)}
			<div
				class="tab group relative flex items-center min-w-[120px] max-w-[200px] h-9 px-3 border-r border-gray-200 dark:border-gray-800 cursor-pointer transition-all
					{activeTabId === tab.id
						? 'bg-white dark:bg-gray-800 text-gray-800 dark:text-white'
						: 'bg-gray-50 dark:bg-gray-900/50 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800/50'}
					{dragOverTabId === tab.id ? 'ring-2 ring-blue-500 ring-inset' : ''}
					{draggedTab?.id === tab.id ? 'opacity-50' : ''}"
				draggable={!tab.isPinned}
				on:click={() => selectTab(tab)}
				on:contextmenu={(e) => showTabContextMenu(e, tab)}
				on:dragstart={(e) => handleDragStart(e, tab)}
				on:dragover={(e) => handleDragOver(e, tab)}
				on:dragleave={handleDragLeave}
				on:drop={(e) => handleDrop(e, tab)}
				on:dragend={handleDragEnd}
				animate:flip={flipConfig}
			>
				<!-- Pin indicator -->
				{#if tab.isPinned}
					<svg class="size-3 mr-1 text-yellow-500 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
						<path d="M10 2a.75.75 0 01.75.75v1.5a.75.75 0 01-1.5 0v-1.5A.75.75 0 0110 2zm0 10a.75.75 0 01.75.75v4.5a.75.75 0 01-1.5 0v-4.5A.75.75 0 0110 12zm0-7a2 2 0 100 4 2 2 0 000-4z" />
					</svg>
				{/if}

				<!-- Icon -->
				<span class="text-sm mr-1.5 flex-shrink-0">{tab.icon || '📄'}</span>

				<!-- Title -->
				<span class="flex-1 truncate text-sm">{tab.title}</span>

				<!-- Modified indicator -->
				{#if tab.isModified}
					<span class="w-2 h-2 rounded-full bg-orange-500 ml-1 flex-shrink-0"></span>
				{/if}

				<!-- Close button -->
				{#if !tab.isPinned}
					<button
						class="ml-1 p-0.5 rounded hover:bg-gray-200 dark:hover:bg-gray-700 opacity-0 group-hover:opacity-100 flex-shrink-0 {activeTabId === tab.id ? 'opacity-100' : ''}"
						on:click|stopPropagation={() => closeTab(tab.id)}
						title={$i18n.t('Close tab')}
					>
						<svg class="size-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
						</svg>
					</button>
				{/if}

				<!-- Active indicator -->
				{#if activeTabId === tab.id}
					<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-500"></div>
				{/if}
			</div>
		{/each}
	</div>

	<!-- New tab button -->
	<button
		class="flex items-center justify-center w-9 h-9 hover:bg-gray-200 dark:hover:bg-gray-800 transition flex-shrink-0"
		on:click={() => dispatch('newTab')}
		title={$i18n.t('New tab')}
	>
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
		</svg>
	</button>

	<!-- Tab menu button -->
	<button
		class="flex items-center justify-center w-9 h-9 hover:bg-gray-200 dark:hover:bg-gray-800 transition flex-shrink-0 border-l border-gray-200 dark:border-gray-800"
		on:click={() => dispatch('showTabList')}
		title={$i18n.t('Tab list')}
	>
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
		</svg>
	</button>
</div>

<!-- Context menu -->
{#if showContextMenu && contextMenuTab}
	<div
		class="fixed z-50 bg-white dark:bg-gray-800 rounded-lg shadow-xl border border-gray-200 dark:border-gray-700 py-1 min-w-[180px]"
		style="left: {contextMenuX}px; top: {contextMenuY}px"
		transition:fade={{ duration: 100 }}
		on:click|stopPropagation
	>
		<button
			class="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-100 dark:hover:bg-gray-700"
			on:click={() => { if (contextMenuTab) { closeTab(contextMenuTab.id); hideContextMenu(); } }}
			disabled={contextMenuTab.isPinned}
		>
			<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
			</svg>
			{$i18n.t('Close tab')}
		</button>

		<button
			class="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-100 dark:hover:bg-gray-700"
			on:click={() => { if (contextMenuTab) { closeOtherTabs(contextMenuTab.id); hideContextMenu(); } }}
		>
			<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
			</svg>
			{$i18n.t('Close other tabs')}
		</button>

		<button
			class="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-100 dark:hover:bg-gray-700"
			on:click={() => { closeAllTabs(); hideContextMenu(); }}
		>
			{$i18n.t('Close all tabs')}
		</button>

		<div class="my-1 border-t border-gray-100 dark:border-gray-700"></div>

		<button
			class="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-100 dark:hover:bg-gray-700"
			on:click={() => { if (contextMenuTab) { togglePinTab(contextMenuTab.id); hideContextMenu(); } }}
		>
			<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
			</svg>
			{contextMenuTab.isPinned ? $i18n.t('Unpin tab') : $i18n.t('Pin tab')}
		</button>

		<!-- Duplicate tab removed - each page can only appear once in tabs -->
		<button
			class="w-full flex items-center gap-2 px-3 py-2 text-sm text-left hover:bg-gray-100 dark:hover:bg-gray-700"
			on:click={() => { if (contextMenuTab) { navigateToTab(contextMenuTab); hideContextMenu(); } }}
		>
			<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
			</svg>
			{$i18n.t('Go to page')}
		</button>
	</div>
{/if}

<style>
	.tab-bar {
		scrollbar-width: none;
		-ms-overflow-style: none;
	}

	.tab-bar::-webkit-scrollbar {
		display: none;
	}
</style>
