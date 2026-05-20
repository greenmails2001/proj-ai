<script lang="ts">
	/**
	 * AI-Docs Sidebar
	 *
	 * Tree-view sidebar showing:
	 * - Folder hierarchy (expandable tree)
	 * - Search functionality
	 * - Quick navigation
	 *
	 * Similar to TriliumSidebar but for document folders.
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { slide } from 'svelte/transition';
	import { page } from '$app/stores';

	import {
		getFolderTree,
		searchDocuments,
		type FolderTreeNode,
		type SearchResult
	} from '$lib/apis/aidocs';

	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import AIDocsFolderTree from './AIDocsFolderTree.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let collapsed = false;

	// State
	let folderTree: FolderTreeNode[] = [];
	let expandedFolders: Set<string> = new Set();
	let loading = false;
	let searchQuery = '';
	let searchResults: SearchResult[] = [];
	let searching = false;

	// Current route params
	$: noteCode = $page.params.noteCode;
	$: section = $page.params.section;
	$: pageId = $page.params.page;

	// Construct full active code from noteCode + section (if present)
	// URL uses relative section, but folder codes are full paths
	$: activeCode = section && section !== '_files'
		? `${noteCode}_${section}`
		: noteCode;

	// Auto-expand current path when activeCode changes or tree loads
	$: if (activeCode && folderTree.length > 0) {
		expandToPath(activeCode);
	}

	/**
	 * Find folder by code and expand all ancestor nodes.
	 * Uses recursive DFS - when target is found in a subtree, expand that parent.
	 */
	const expandToPath = (targetCode: string) => {
		const findAndExpandPath = (nodes: FolderTreeNode[]): boolean => {
			for (const node of nodes) {
				// Check if this node is the target
				if (node.code === targetCode) {
					// Found the target - if it has children, expand it too
					if (node.children.length > 0) {
						expandedFolders.add(node.id);
					}
					return true;
				}

				// Check children recursively
				if (node.children.length > 0) {
					const foundInChildren = findAndExpandPath(node.children);
					if (foundInChildren) {
						// Target is in this subtree, so expand this node
						expandedFolders.add(node.id);
						return true;
					}
				}
			}
			return false;
		};

		findAndExpandPath(folderTree);
		expandedFolders = expandedFolders;
	};

	const findFolderByCode = (nodes: FolderTreeNode[], code: string): FolderTreeNode | null => {
		for (const node of nodes) {
			if (node.code === code) return node;
			if (node.children.length > 0) {
				const found = findFolderByCode(node.children, code);
				if (found) return found;
			}
		}
		return null;
	};

	const loadFolderTree = async () => {
		loading = true;
		try {
			folderTree = await getFolderTree(localStorage.token);
		} catch (error) {
			console.error('Failed to load folder tree:', error);
		} finally {
			loading = false;
		}
	};

	const toggleFolder = (folderId: string) => {
		if (expandedFolders.has(folderId)) {
			expandedFolders.delete(folderId);
		} else {
			expandedFolders.add(folderId);
		}
		expandedFolders = expandedFolders;
	};

	const handleSearch = async () => {
		if (!searchQuery.trim()) {
			searchResults = [];
			return;
		}

		searching = true;
		try {
			const response = await searchDocuments(localStorage.token, searchQuery, 20);
			searchResults = response.items;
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

	// Export functions for parent component
	export const reloadTree = () => {
		loadFolderTree();
	};

	onMount(() => {
		loadFolderTree();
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
				<a href="/ai-docs" class="font-semibold text-gray-900 dark:text-white flex items-center gap-2 hover:text-blue-600 dark:hover:text-blue-400">
					<span>📚</span>
					<span>{$i18n.t('Documents')}</span>
				</a>
				<div class="flex items-center gap-1">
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
					placeholder={$i18n.t('Search documents...')}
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
				{#each searchResults as result (result.id)}
					<a
						href="/ai-docs/{result.path.replace(/\//g, '_').replace(/_[^_]+$/, '')}/{result.id}"
						class="block px-3 py-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition"
					>
						<div class="flex items-center gap-1.5">
							<span class="text-xs">{result.icon || '📄'}</span>
							<span class="font-medium text-xs truncate">{result.name}</span>
						</div>
						<div class="text-xs text-gray-500 truncate mt-0.5">
							{result.path}
						</div>
					</a>
				{/each}
			</div>
		{:else if searchQuery && !searching}
			<div class="flex-1 flex items-center justify-center text-gray-400 text-sm">
				{$i18n.t('No results found')}
			</div>
		{:else}
			<!-- Folder Tree -->
			<div class="flex-1 overflow-y-auto">
				{#if loading}
					<div class="flex justify-center py-8">
						<Spinner className="size-5" />
					</div>
				{:else if folderTree.length === 0}
					<div class="text-center py-8 text-gray-400 text-sm">
						{$i18n.t('No documents yet')}
					</div>
				{:else}
					<div class="py-2">
						{#each folderTree as folder (folder.id)}
							<AIDocsFolderTree
								node={folder}
								level={0}
								{expandedFolders}
								{activeCode}
								on:toggle={(e) => toggleFolder(e.detail)}
							/>
						{/each}
					</div>
				{/if}
			</div>
		{/if}

		<!-- Footer -->
		<div class="p-3 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
			<div class="flex items-center justify-between text-xs text-gray-500">
				<span>{folderTree.length} {$i18n.t('folders')}</span>
				<a href="/ai-docs" class="text-blue-500 hover:underline">{$i18n.t('View all')}</a>
			</div>
		</div>
	</div>
{:else}
	<!-- Collapsed state -->
	<div
		class="w-12 h-full flex flex-col items-center py-4 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
		in:slide={{ axis: 'x', duration: 200 }}
	>
		<Tooltip content={$i18n.t('Expand Documents')} placement="right">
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
			{#each folderTree.slice(0, 8) as folder (folder.id)}
				<Tooltip content={folder.name} placement="right">
					<a
						href="/ai-docs/{folder.code}"
						class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition
							{activeCode === folder.code || activeCode?.startsWith(folder.code + '_') ? 'bg-blue-100 dark:bg-blue-900/30' : ''}"
					>
						<span class="text-base">{folder.icon || '📁'}</span>
					</a>
				</Tooltip>
			{/each}
		</div>
	</div>
{/if}
