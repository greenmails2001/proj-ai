<script lang="ts">
	/**
	 * TriliumNext-style Search Panel
	 *
	 * Advanced search with filters:
	 * - Full-text search
	 * - Search in titles, content, attributes
	 * - Date range filters
	 * - Type filters (notes, images, code)
	 * - Label/relation filters
	 * - Search history
	 * - Saved searches
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { goto } from '$app/navigation';
	import { slide, fade } from 'svelte/transition';

	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let notebookId: string = '';
	export let show = false;

	// Search state
	let searchQuery = '';
	let searchResults: SearchResult[] = [];
	let loading = false;
	let error: string | null = null;
	let showFilters = false;
	let searchHistory: string[] = [];

	// Filter state
	let filters = {
		searchIn: {
			title: true,
			content: true,
			attributes: false
		},
		noteType: 'all' as 'all' | 'text' | 'code' | 'image' | 'file',
		dateRange: 'any' as 'any' | 'today' | 'week' | 'month' | 'custom',
		customDateFrom: '',
		customDateTo: '',
		hasLabel: '',
		hasRelation: '',
		orderBy: 'relevance' as 'relevance' | 'date' | 'title'
	};

	// Types
	interface SearchResult {
		id: string;
		title: string;
		icon?: string;
		snippet: string;
		type: 'text' | 'code' | 'image' | 'file';
		notebookTitle?: string;
		sectionTitle?: string;
		matchType: 'title' | 'content' | 'attribute';
		score: number;
		updatedAt: number;
	}

	// Load search history from localStorage
	onMount(() => {
		const saved = localStorage.getItem('trilium_search_history');
		if (saved) {
			try {
				searchHistory = JSON.parse(saved).slice(0, 10);
			} catch {
				searchHistory = [];
			}
		}
	});

	// Save search to history
	const addToHistory = (query: string) => {
		if (!query.trim()) return;
		searchHistory = [query, ...searchHistory.filter(h => h !== query)].slice(0, 10);
		localStorage.setItem('trilium_search_history', JSON.stringify(searchHistory));
	};

	// Perform search
	const performSearch = async () => {
		if (!searchQuery.trim()) {
			searchResults = [];
			return;
		}

		loading = true;
		error = null;
		addToHistory(searchQuery);

		try {
			// TODO: Replace with actual API call
			// const response = await searchPages(localStorage.token, {
			//   query: searchQuery,
			//   filters
			// });
			// searchResults = response;

			// Simulated search results for demonstration
			await new Promise(resolve => setTimeout(resolve, 500));

			searchResults = [
				{
					id: 'result-1',
					title: 'Getting Started Guide',
					icon: '📖',
					snippet: `...contains information about <mark>${searchQuery}</mark> and how to use it effectively...`,
					type: 'text',
					notebookTitle: 'Documentation',
					sectionTitle: 'Guides',
					matchType: 'content',
					score: 0.95,
					updatedAt: Date.now() / 1000 - 3600
				},
				{
					id: 'result-2',
					title: `API Reference: ${searchQuery}`,
					icon: '🔧',
					snippet: `Technical reference for the <mark>${searchQuery}</mark> module and its methods...`,
					type: 'text',
					notebookTitle: 'API Docs',
					sectionTitle: 'Reference',
					matchType: 'title',
					score: 0.88,
					updatedAt: Date.now() / 1000 - 86400
				},
				{
					id: 'result-3',
					title: 'Configuration Examples',
					icon: '⚙️',
					snippet: `Example configurations showing how to set up <mark>${searchQuery}</mark> in different scenarios...`,
					type: 'code',
					notebookTitle: 'Examples',
					sectionTitle: 'Config',
					matchType: 'content',
					score: 0.75,
					updatedAt: Date.now() / 1000 - 172800
				}
			];
		} catch (e: any) {
			error = e.message || 'Search failed';
			searchResults = [];
		} finally {
			loading = false;
		}
	};

	// Handle Enter key
	const handleKeyDown = (e: KeyboardEvent) => {
		if (e.key === 'Enter') {
			performSearch();
		} else if (e.key === 'Escape') {
			show = false;
		}
	};

	// Clear filters
	const clearFilters = () => {
		filters = {
			searchIn: { title: true, content: true, attributes: false },
			noteType: 'all',
			dateRange: 'any',
			customDateFrom: '',
			customDateTo: '',
			hasLabel: '',
			hasRelation: '',
			orderBy: 'relevance'
		};
	};

	// Navigate to result
	const navigateToResult = (result: SearchResult) => {
		if (notebookId) {
			// TODO: Get actual sectionId from result
			goto(`/trilium/${notebookId}/default/${result.id}`);
		}
		show = false;
	};

	// Format relative time
	const formatRelativeTime = (timestamp: number): string => {
		const now = Date.now() / 1000;
		const diff = now - timestamp;

		if (diff < 60) return 'Just now';
		if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
		if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
		if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
		return new Date(timestamp * 1000).toLocaleDateString();
	};

	// Get active filter count
	$: activeFilterCount = [
		!filters.searchIn.title || !filters.searchIn.content || filters.searchIn.attributes,
		filters.noteType !== 'all',
		filters.dateRange !== 'any',
		filters.hasLabel,
		filters.hasRelation,
		filters.orderBy !== 'relevance'
	].filter(Boolean).length;
</script>

{#if show}
	<div
		class="fixed inset-0 z-50 flex items-start justify-center pt-20 bg-black/50"
		transition:fade={{ duration: 150 }}
		on:click|self={() => (show = false)}
		on:keydown={(e) => e.key === 'Escape' && (show = false)}
	>
		<div
			class="bg-white dark:bg-gray-800 rounded-xl shadow-2xl w-full max-w-2xl max-h-[80vh] overflow-hidden flex flex-col"
			transition:slide={{ duration: 200 }}
		>
			<!-- Search Header -->
			<div class="p-4 border-b border-gray-200 dark:border-gray-700">
				<div class="flex items-center gap-3">
					<!-- Search Icon -->
					<svg class="size-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
							d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
					</svg>

					<!-- Search Input -->
					<input
						type="text"
						class="flex-1 bg-transparent border-none outline-none text-lg text-gray-900 dark:text-white placeholder:text-gray-400"
						placeholder={$i18n.t('Search notes...')}
						bind:value={searchQuery}
						on:keydown={handleKeyDown}
						autofocus
					/>

					<!-- Filter Toggle -->
					<button
						class="p-2 rounded-lg transition relative
							{showFilters ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-400'}"
						on:click={() => (showFilters = !showFilters)}
						title={$i18n.t('Filters')}
					>
						<svg class="size-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
								d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" />
						</svg>
						{#if activeFilterCount > 0}
							<span class="absolute -top-1 -right-1 w-4 h-4 bg-blue-500 text-white text-xs rounded-full flex items-center justify-center">
								{activeFilterCount}
							</span>
						{/if}
					</button>

					<!-- Search Button -->
					<button
						class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition disabled:opacity-50"
						on:click={performSearch}
						disabled={loading || !searchQuery.trim()}
					>
						{#if loading}
							<Spinner className="size-4" />
						{:else}
							{$i18n.t('Search')}
						{/if}
					</button>
				</div>

				<!-- Filters Panel -->
				{#if showFilters}
					<div class="mt-4 pt-4 border-t border-gray-100 dark:border-gray-700" transition:slide>
						<div class="grid grid-cols-2 gap-4 text-sm">
							<!-- Search In -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Search in')}
								</label>
								<div class="space-y-1">
									<label class="flex items-center gap-2 cursor-pointer">
										<input type="checkbox" bind:checked={filters.searchIn.title} class="rounded" />
										<span>{$i18n.t('Titles')}</span>
									</label>
									<label class="flex items-center gap-2 cursor-pointer">
										<input type="checkbox" bind:checked={filters.searchIn.content} class="rounded" />
										<span>{$i18n.t('Content')}</span>
									</label>
									<label class="flex items-center gap-2 cursor-pointer">
										<input type="checkbox" bind:checked={filters.searchIn.attributes} class="rounded" />
										<span>{$i18n.t('Attributes')}</span>
									</label>
								</div>
							</div>

							<!-- Note Type -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Note type')}
								</label>
								<select
									bind:value={filters.noteType}
									class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg border-none"
								>
									<option value="all">{$i18n.t('All types')}</option>
									<option value="text">{$i18n.t('Text notes')}</option>
									<option value="code">{$i18n.t('Code notes')}</option>
									<option value="image">{$i18n.t('Images')}</option>
									<option value="file">{$i18n.t('Files')}</option>
								</select>
							</div>

							<!-- Date Range -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Date modified')}
								</label>
								<select
									bind:value={filters.dateRange}
									class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg border-none"
								>
									<option value="any">{$i18n.t('Any time')}</option>
									<option value="today">{$i18n.t('Today')}</option>
									<option value="week">{$i18n.t('This week')}</option>
									<option value="month">{$i18n.t('This month')}</option>
									<option value="custom">{$i18n.t('Custom range')}</option>
								</select>

								{#if filters.dateRange === 'custom'}
									<div class="mt-2 flex gap-2" transition:slide>
										<input
											type="date"
											bind:value={filters.customDateFrom}
											class="flex-1 px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-sm"
										/>
										<input
											type="date"
											bind:value={filters.customDateTo}
											class="flex-1 px-2 py-1 bg-gray-100 dark:bg-gray-700 rounded text-sm"
										/>
									</div>
								{/if}
							</div>

							<!-- Order By -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Sort by')}
								</label>
								<select
									bind:value={filters.orderBy}
									class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg border-none"
								>
									<option value="relevance">{$i18n.t('Relevance')}</option>
									<option value="date">{$i18n.t('Date modified')}</option>
									<option value="title">{$i18n.t('Title')}</option>
								</select>
							</div>

							<!-- Label Filter -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Has label')}
								</label>
								<input
									type="text"
									bind:value={filters.hasLabel}
									placeholder="#label"
									class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg border-none"
								/>
							</div>

							<!-- Relation Filter -->
							<div>
								<label class="block text-gray-600 dark:text-gray-400 mb-2 font-medium">
									{$i18n.t('Has relation')}
								</label>
								<input
									type="text"
									bind:value={filters.hasRelation}
									placeholder="~relationName"
									class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg border-none"
								/>
							</div>
						</div>

						<!-- Clear Filters -->
						{#if activeFilterCount > 0}
							<button
								class="mt-3 text-sm text-blue-500 hover:text-blue-600 transition"
								on:click={clearFilters}
							>
								{$i18n.t('Clear all filters')}
							</button>
						{/if}
					</div>
				{/if}
			</div>

			<!-- Results / History -->
			<div class="flex-1 overflow-y-auto">
				{#if error}
					<div class="p-4 m-4 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-600 dark:text-red-400">
						{error}
					</div>
				{:else if loading}
					<div class="flex justify-center items-center py-12">
						<Spinner className="size-6" />
					</div>
				{:else if searchResults.length > 0}
					<!-- Results -->
					<div class="divide-y divide-gray-100 dark:divide-gray-700">
						{#each searchResults as result (result.id)}
							<button
								class="w-full p-4 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition text-left"
								on:click={() => navigateToResult(result)}
							>
								<div class="flex items-start gap-3">
									<!-- Icon -->
									<span class="text-xl">{result.icon || '📄'}</span>

									<!-- Content -->
									<div class="flex-1 min-w-0">
										<div class="flex items-center gap-2 mb-1">
											<h4 class="font-medium text-gray-900 dark:text-white truncate">
												{result.title}
											</h4>
											<span class="text-xs px-1.5 py-0.5 rounded bg-gray-100 dark:bg-gray-700 text-gray-500">
												{result.matchType}
											</span>
										</div>

										<p class="text-sm text-gray-600 dark:text-gray-400 line-clamp-2">
											{@html result.snippet}
										</p>

										<div class="flex items-center gap-2 mt-2 text-xs text-gray-400">
											{#if result.notebookTitle}
												<span>{result.notebookTitle}</span>
												<span>/</span>
											{/if}
											{#if result.sectionTitle}
												<span>{result.sectionTitle}</span>
												<span>•</span>
											{/if}
											<span>{formatRelativeTime(result.updatedAt)}</span>
										</div>
									</div>

									<!-- Score -->
									<div class="flex-shrink-0 text-xs text-gray-400">
										{Math.round(result.score * 100)}%
									</div>
								</div>
							</button>
						{/each}
					</div>
				{:else if searchQuery}
					<!-- No Results -->
					<div class="py-12 text-center">
						<div class="text-4xl mb-3">🔍</div>
						<h4 class="text-gray-900 dark:text-white font-medium mb-1">
							{$i18n.t('No results found')}
						</h4>
						<p class="text-sm text-gray-500">
							{$i18n.t('Try different keywords or adjust filters')}
						</p>
					</div>
				{:else}
					<!-- Search History -->
					<div class="p-4">
						{#if searchHistory.length > 0}
							<h4 class="text-sm font-medium text-gray-600 dark:text-gray-400 mb-3">
								{$i18n.t('Recent searches')}
							</h4>
							<div class="space-y-1">
								{#each searchHistory as historyItem}
									<button
										class="w-full px-3 py-2 text-left text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition flex items-center gap-2"
										on:click={() => {
											searchQuery = historyItem;
											performSearch();
										}}
									>
										<svg class="size-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
												d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
										</svg>
										{historyItem}
									</button>
								{/each}
							</div>
						{:else}
							<div class="py-8 text-center text-gray-400">
								<div class="text-3xl mb-2">🔎</div>
								<p class="text-sm">{$i18n.t('Start typing to search notes')}</p>
							</div>
						{/if}
					</div>
				{/if}
			</div>

			<!-- Footer -->
			<div class="px-4 py-3 border-t border-gray-100 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50 text-xs text-gray-400 flex items-center justify-between">
				<div class="flex items-center gap-4">
					<span class="flex items-center gap-1">
						<kbd class="px-1.5 py-0.5 bg-gray-200 dark:bg-gray-700 rounded">Enter</kbd>
						{$i18n.t('to search')}
					</span>
					<span class="flex items-center gap-1">
						<kbd class="px-1.5 py-0.5 bg-gray-200 dark:bg-gray-700 rounded">Esc</kbd>
						{$i18n.t('to close')}
					</span>
				</div>
				{#if searchResults.length > 0}
					<span>{searchResults.length} {$i18n.t('results')}</span>
				{/if}
			</div>
		</div>
	</div>
{/if}

<style>
	.line-clamp-2 {
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	:global(.search-highlight mark) {
		background-color: #fef08a;
		padding: 0 2px;
		border-radius: 2px;
	}

	:global(.dark .search-highlight mark) {
		background-color: #854d0e;
		color: #fef08a;
	}
</style>
