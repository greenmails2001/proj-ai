<script lang="ts">
	/**
	 * Book View Component (TriliumNext-style)
	 *
	 * Auto-layout view that displays child pages as cards in a grid:
	 * - Groups child pages by parent
	 * - Card view with icon, title, preview
	 * - Grid layout with auto-sizing
	 * - Supports nested groups (Formatting examples, Basic examples, etc.)
	 * - Click to navigate or expand
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { fade, scale } from 'svelte/transition';
	import { flip } from 'svelte/animate';
	import type { PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pages: PageWithBranch[] = [];
	export let notebookId: string;
	export let sectionId: string;
	export let title: string = '';
	export let icon: string = '📚';
	export let columns: 2 | 3 | 4 | 'auto' = 'auto';
	export let showPreview: boolean = true;
	export let maxPreviewLength: number = 100;

	// State
	let expandedGroups: Set<string> = new Set();
	let viewMode: 'grid' | 'list' | 'compact' = 'grid';
	let sortBy: 'position' | 'title' | 'created' | 'modified' = 'position';

	// Group pages by parent (for nested structure)
	interface PageGroup {
		id: string;
		title: string;
		icon?: string;
		pages: PageWithBranch[];
		hasChildren: boolean;
	}

	// Build groups from pages
	$: pageGroups = buildGroups(pages);

	// Sort pages within groups
	$: sortedPages = sortPages(pages, sortBy);

	function buildGroups(pages: PageWithBranch[]): PageGroup[] {
		const groups: PageGroup[] = [];
		const topLevelPages: PageWithBranch[] = [];
		const childrenMap = new Map<string, PageWithBranch[]>();

		// First pass: categorize pages
		for (const page of pages) {
			if (page.children && page.children.length > 0) {
				// This is a group (has children)
				groups.push({
					id: page.id,
					title: page.title,
					icon: page.icon,
					pages: page.children,
					hasChildren: true
				});
			} else if (!page.branch?.parent_id) {
				// Top-level page without children
				topLevelPages.push(page);
			} else {
				// Child page (grouped under parent)
				const parentId = page.branch.parent_id;
				if (!childrenMap.has(parentId)) {
					childrenMap.set(parentId, []);
				}
				childrenMap.get(parentId)!.push(page);
			}
		}

		// If there are ungrouped top-level pages, create a default group
		if (topLevelPages.length > 0) {
			groups.unshift({
				id: 'default',
				title: $i18n.t('Pages'),
				icon: '📄',
				pages: topLevelPages,
				hasChildren: false
			});
		}

		return groups;
	}

	function sortPages(pages: PageWithBranch[], by: string): PageWithBranch[] {
		return [...pages].sort((a, b) => {
			switch (by) {
				case 'title':
					return a.title.localeCompare(b.title);
				case 'created':
					return b.created_at - a.created_at;
				case 'modified':
					return b.updated_at - a.updated_at;
				case 'position':
				default:
					return (a.branch?.position || 0) - (b.branch?.position || 0);
			}
		});
	}

	function getPreview(page: PageWithBranch): string {
		const content = page.content?.content_md || page.content?.content_html || '';
		// Strip HTML tags
		const text = content.replace(/<[^>]+>/g, '').trim();
		if (text.length <= maxPreviewLength) return text;
		return text.slice(0, maxPreviewLength) + '...';
	}

	function toggleGroup(groupId: string) {
		if (expandedGroups.has(groupId)) {
			expandedGroups.delete(groupId);
		} else {
			expandedGroups.add(groupId);
		}
		expandedGroups = expandedGroups;
	}

	function navigateToPage(pageId: string) {
		// Dispatch event for parent to handle navigation
		dispatch('pageSelect', { pageId });
		// Also navigate directly as fallback
		goto(`/trilium/${notebookId}/${sectionId}/${pageId}`);
	}

	// Grid column class
	$: gridCols = columns === 'auto'
		? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4'
		: `grid-cols-${columns}`;
</script>

<div class="book-view">
	<!-- Header -->
	<div class="flex items-center justify-between mb-4">
		<div class="flex items-center gap-2">
			<span class="text-2xl">{icon}</span>
			<h2 class="text-xl font-bold text-gray-800 dark:text-white">{title}</h2>
			<span class="text-sm text-gray-500">({pages.length} {$i18n.t('pages')})</span>
		</div>

		<!-- View controls -->
		<div class="flex items-center gap-2">
			<!-- View mode -->
			<div class="flex bg-gray-100 dark:bg-gray-800 rounded-lg p-0.5">
				<button
					class="p-1.5 rounded transition {viewMode === 'grid' ? 'bg-white dark:bg-gray-700 shadow' : ''}"
					on:click={() => (viewMode = 'grid')}
					title={$i18n.t('Grid view')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
					</svg>
				</button>
				<button
					class="p-1.5 rounded transition {viewMode === 'list' ? 'bg-white dark:bg-gray-700 shadow' : ''}"
					on:click={() => (viewMode = 'list')}
					title={$i18n.t('List view')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" />
					</svg>
				</button>
				<button
					class="p-1.5 rounded transition {viewMode === 'compact' ? 'bg-white dark:bg-gray-700 shadow' : ''}"
					on:click={() => (viewMode = 'compact')}
					title={$i18n.t('Compact view')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
					</svg>
				</button>
			</div>

			<!-- Sort -->
			<select
				class="px-2 py-1.5 bg-gray-100 dark:bg-gray-800 rounded-lg text-sm border-0 focus:ring-2 focus:ring-blue-500"
				bind:value={sortBy}
			>
				<option value="position">{$i18n.t('By position')}</option>
				<option value="title">{$i18n.t('By title')}</option>
				<option value="created">{$i18n.t('By created')}</option>
				<option value="modified">{$i18n.t('By modified')}</option>
			</select>
		</div>
	</div>

	<!-- Content -->
	{#if pageGroups.length > 0}
		<div class="space-y-6">
			{#each pageGroups as group (group.id)}
				<div class="group-container" transition:fade={{ duration: 150 }}>
					<!-- Group header (if has children) -->
					{#if group.hasChildren}
						<button
							class="w-full flex items-center gap-2 px-3 py-2 bg-gray-50 dark:bg-gray-800/50 rounded-lg mb-3 hover:bg-gray-100 dark:hover:bg-gray-800 transition"
							on:click={() => toggleGroup(group.id)}
						>
							<svg
								class="size-4 text-gray-500 transition-transform {expandedGroups.has(group.id) ? 'rotate-90' : ''}"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
							>
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
							</svg>
							<span class="text-lg">{group.icon || '📁'}</span>
							<span class="font-medium text-gray-800 dark:text-white">{group.title}</span>
							<span class="text-sm text-gray-500">({group.pages.length})</span>
						</button>
					{/if}

					<!-- Pages grid/list -->
					{#if !group.hasChildren || expandedGroups.has(group.id)}
						{#if viewMode === 'grid'}
							<div class="grid {gridCols} gap-4">
								{#each sortPages(group.pages, sortBy) as page, i (page.id)}
									<button
										class="book-card group bg-white dark:bg-gray-800 rounded-xl shadow-sm hover:shadow-md border border-gray-100 dark:border-gray-700 overflow-hidden text-left transition-all hover:-translate-y-1"
										on:click={() => navigateToPage(page.id)}
										transition:scale={{ duration: 200, delay: i * 30 }}
										animate:flip={{ duration: 300 }}
									>
										<!-- Card header with gradient -->
										<div class="h-2 bg-gradient-to-r from-blue-400 to-purple-500"></div>

										<div class="p-4">
											<!-- Icon and title -->
											<div class="flex items-start gap-3 mb-2">
												<span class="text-2xl flex-shrink-0">{page.icon || '📄'}</span>
												<div class="min-w-0 flex-1">
													<h3 class="font-medium text-gray-800 dark:text-white truncate group-hover:text-blue-600 dark:group-hover:text-blue-400">
														{page.title}
													</h3>
													<span class="text-xs text-gray-400">{page.type || 'text'}</span>
												</div>
											</div>

											<!-- Preview -->
											{#if showPreview}
												<p class="text-sm text-gray-500 dark:text-gray-400 line-clamp-2 mb-3">
													{getPreview(page) || $i18n.t('No content')}
												</p>
											{/if}

											<!-- Footer -->
											<div class="flex items-center justify-between text-xs text-gray-400">
												<span>{new Date(page.updated_at * 1000).toLocaleDateString()}</span>
												{#if page.children && page.children.length > 0}
													<span class="flex items-center gap-1">
														<svg class="size-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
															<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
														</svg>
														{page.children.length}
													</span>
												{/if}
											</div>
										</div>
									</button>
								{/each}
							</div>
						{:else if viewMode === 'list'}
							<div class="space-y-2">
								{#each sortPages(group.pages, sortBy) as page, i (page.id)}
									<button
										class="w-full flex items-center gap-4 px-4 py-3 bg-white dark:bg-gray-800 rounded-lg border border-gray-100 dark:border-gray-700 hover:border-blue-300 dark:hover:border-blue-700 hover:shadow-sm text-left transition"
										on:click={() => navigateToPage(page.id)}
										transition:fade={{ duration: 100, delay: i * 20 }}
									>
										<span class="text-xl flex-shrink-0">{page.icon || '📄'}</span>
										<div class="min-w-0 flex-1">
											<div class="font-medium text-gray-800 dark:text-white truncate">{page.title}</div>
											{#if showPreview}
												<p class="text-sm text-gray-500 truncate">{getPreview(page)}</p>
											{/if}
										</div>
										<div class="text-xs text-gray-400 flex-shrink-0">
											{new Date(page.updated_at * 1000).toLocaleDateString()}
										</div>
										{#if page.children && page.children.length > 0}
											<span class="px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-xs">
												{page.children.length} {$i18n.t('children')}
											</span>
										{/if}
									</button>
								{/each}
							</div>
						{:else}
							<!-- Compact view -->
							<div class="flex flex-wrap gap-2">
								{#each sortPages(group.pages, sortBy) as page (page.id)}
									<button
										class="flex items-center gap-1.5 px-3 py-1.5 bg-gray-100 dark:bg-gray-800 hover:bg-blue-100 dark:hover:bg-blue-900/30 rounded-full text-sm transition"
										on:click={() => navigateToPage(page.id)}
									>
										<span>{page.icon || '📄'}</span>
										<span class="text-gray-700 dark:text-gray-300">{page.title}</span>
									</button>
								{/each}
							</div>
						{/if}
					{/if}
				</div>
			{/each}
		</div>
	{:else}
		<!-- Empty state -->
		<div class="text-center py-12">
			<svg class="size-16 mx-auto mb-4 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
			</svg>
			<h3 class="text-lg font-medium text-gray-700 dark:text-gray-300 mb-2">
				{$i18n.t('No pages yet')}
			</h3>
			<p class="text-gray-500 mb-4">
				{$i18n.t('Add some child pages to see them here')}
			</p>
			<button
				class="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg transition"
				on:click={() => dispatch('createPage')}
			>
				{$i18n.t('Create Page')}
			</button>
		</div>
	{/if}
</div>

<style>
	.book-card {
		min-height: 140px;
	}

	.line-clamp-2 {
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}
</style>
