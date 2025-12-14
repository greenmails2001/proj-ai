<script lang="ts">
	/**
	 * Similar Notes Panel (TriliumNext-style)
	 *
	 * Displays notes similar to the current note:
	 * - Based on content similarity (AI/embeddings)
	 * - Based on shared attributes
	 * - Based on title similarity
	 * - Click to navigate to similar note
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { goto } from '$app/navigation';
	import { fade } from 'svelte/transition';
	import { aiRelated, type RelatedPage, type PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let notebookId: string;
	export let sectionId: string;
	export let page: PageWithBranch | null = null;
	export let pageContent: string = '';

	// State
	let similarNotes: RelatedPage[] = [];
	let loading = false;
	let hasSearched = false;

	// Similarity threshold for display
	const SIMILARITY_THRESHOLD = 0.3;

	const findSimilarNotes = async () => {
		if (!page || !pageContent.trim()) {
			toast.error($i18n.t('Note content is required to find similar notes'));
			return;
		}

		loading = true;
		hasSearched = true;
		try {
			const response = await aiRelated(localStorage.token, {
				page_id: pageId,
				content: pageContent,
				limit: 10
			});

			// Filter out current note and low similarity notes
			similarNotes = response.pages
				.filter((p) => p.page_id !== pageId && p.similarity >= SIMILARITY_THRESHOLD)
				.sort((a, b) => b.similarity - a.similarity);
		} catch (error) {
			toast.error(`${error}`);
			similarNotes = [];
		} finally {
			loading = false;
		}
	};

	const navigateToNote = (noteId: string) => {
		// In a real implementation, we'd get the proper path for this note
		goto(`/trilium/${notebookId}/${sectionId}/${noteId}`);
	};

	const formatSimilarity = (similarity: number) => {
		return Math.round(similarity * 100) + '%';
	};

	const getSimilarityColor = (similarity: number) => {
		if (similarity >= 0.8) return 'text-green-500';
		if (similarity >= 0.6) return 'text-blue-500';
		if (similarity >= 0.4) return 'text-yellow-500';
		return 'text-gray-500';
	};

	const getSimilarityBgColor = (similarity: number) => {
		if (similarity >= 0.8) return 'bg-green-50 dark:bg-green-900/20';
		if (similarity >= 0.6) return 'bg-blue-50 dark:bg-blue-900/20';
		if (similarity >= 0.4) return 'bg-yellow-50 dark:bg-yellow-900/20';
		return 'bg-gray-50 dark:bg-gray-800';
	};

	// Auto-search on mount if content is available
	onMount(() => {
		if (pageContent && pageContent.length > 50) {
			findSimilarNotes();
		}
	});
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
		<div class="flex items-center gap-2">
			<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z" />
			</svg>
			<span class="font-medium text-sm">{$i18n.t('Similar Notes')}</span>
			{#if similarNotes.length > 0}
				<span class="text-xs text-gray-400">({similarNotes.length})</span>
			{/if}
		</div>

		<button
			class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition disabled:opacity-50"
			on:click={findSimilarNotes}
			disabled={loading}
			title={$i18n.t('Refresh')}
		>
			<svg class="size-4 text-gray-500 {loading ? 'animate-spin' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
			</svg>
		</button>
	</div>

	<div class="flex-1 overflow-y-auto">
		{#if loading}
			<div class="flex flex-col items-center justify-center p-8 gap-3">
				<svg class="animate-spin size-8 text-blue-500" fill="none" viewBox="0 0 24 24">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
					<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
				</svg>
				<span class="text-sm text-gray-500">{$i18n.t('Analyzing content...')}</span>
			</div>
		{:else if !hasSearched}
			<!-- Initial state - prompt to search -->
			<div class="p-4">
				<div class="text-center py-8">
					<svg class="size-12 mx-auto mb-3 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
					</svg>
					<p class="text-sm text-gray-500 mb-4">
						{$i18n.t('Find notes with similar content using AI')}
					</p>
					<button
						class="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg text-sm font-medium transition"
						on:click={findSimilarNotes}
					>
						{$i18n.t('Find Similar Notes')}
					</button>
				</div>
			</div>
		{:else if similarNotes.length === 0}
			<!-- No similar notes found -->
			<div class="p-4">
				<div class="text-center py-8">
					<svg class="size-12 mx-auto mb-3 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
					</svg>
					<p class="text-sm text-gray-500">
						{$i18n.t('No similar notes found')}
					</p>
					<p class="text-xs text-gray-400 mt-1">
						{$i18n.t('Try adding more content to this note')}
					</p>
				</div>
			</div>
		{:else}
			<!-- Similar notes list -->
			<div class="p-4 space-y-3">
				{#each similarNotes as note, index (note.page_id)}
					<button
						class="w-full text-left rounded-lg overflow-hidden transition hover:ring-2 hover:ring-blue-300 dark:hover:ring-blue-700 {getSimilarityBgColor(note.similarity)}"
						on:click={() => navigateToNote(note.page_id)}
						transition:fade={{ duration: 150, delay: index * 50 }}
					>
						<div class="p-3 space-y-2">
							<!-- Title row -->
							<div class="flex items-start justify-between gap-2">
								<div class="flex items-center gap-2 min-w-0">
									<span class="text-base">📄</span>
									<span class="font-medium text-sm text-gray-800 dark:text-gray-200 truncate">
										{note.title}
									</span>
								</div>
								<span class="flex-shrink-0 px-2 py-0.5 rounded text-xs font-bold {getSimilarityColor(note.similarity)}">
									{formatSimilarity(note.similarity)}
								</span>
							</div>

							<!-- Snippet -->
							{#if note.snippet}
								<p class="text-xs text-gray-500 dark:text-gray-400 line-clamp-2">
									{note.snippet}
								</p>
							{/if}

							<!-- Location -->
							{#if note.notebook_title || note.section_title}
								<div class="flex items-center gap-1 text-xs text-gray-400">
									{#if note.notebook_title}
										<span class="flex items-center gap-1">
											<span>📓</span>
											<span>{note.notebook_title}</span>
										</span>
									{/if}
									{#if note.section_title}
										<span class="text-gray-300">/</span>
										<span>{note.section_title}</span>
									{/if}
								</div>
							{/if}
						</div>

						<!-- Similarity bar -->
						<div class="h-1 bg-gray-200 dark:bg-gray-700">
							<div
								class="h-full transition-all duration-500 {note.similarity >= 0.8 ? 'bg-green-500' : note.similarity >= 0.6 ? 'bg-blue-500' : note.similarity >= 0.4 ? 'bg-yellow-500' : 'bg-gray-400'}"
								style="width: {note.similarity * 100}%"
							></div>
						</div>
					</button>
				{/each}
			</div>
		{/if}

		<!-- Legend -->
		{#if hasSearched && similarNotes.length > 0}
			<div class="p-4 border-t border-gray-100 dark:border-gray-800">
				<div class="text-xs text-gray-500 dark:text-gray-400">
					<div class="font-medium mb-2">{$i18n.t('Similarity Legend')}</div>
					<div class="grid grid-cols-2 gap-2">
						<div class="flex items-center gap-2">
							<span class="w-3 h-3 rounded bg-green-500"></span>
							<span>80%+ {$i18n.t('Very similar')}</span>
						</div>
						<div class="flex items-center gap-2">
							<span class="w-3 h-3 rounded bg-blue-500"></span>
							<span>60-80% {$i18n.t('Similar')}</span>
						</div>
						<div class="flex items-center gap-2">
							<span class="w-3 h-3 rounded bg-yellow-500"></span>
							<span>40-60% {$i18n.t('Related')}</span>
						</div>
						<div class="flex items-center gap-2">
							<span class="w-3 h-3 rounded bg-gray-400"></span>
							<span>30-40% {$i18n.t('Loosely related')}</span>
						</div>
					</div>
				</div>
			</div>
		{/if}
	</div>
</div>
