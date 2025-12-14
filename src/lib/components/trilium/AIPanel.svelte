<script lang="ts">
	/**
	 * AI Panel
	 *
	 * AI-powered features for notes:
	 * - Summarization
	 * - Q&A about page content
	 * - Related pages (RAG)
	 * - Auto-tagging suggestions
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let pageContent: string = '';
	export let pageTitle: string = '';

	// State
	let activeTab: 'summarize' | 'ask' | 'related' | 'tags' = 'summarize';
	let loading = false;
	let summary: string = '';
	let question: string = '';
	let answer: string = '';
	let relatedPages: RelatedPage[] = [];
	let suggestedTags: string[] = [];

	interface RelatedPage {
		page_id: string;
		title: string;
		similarity: number;
		snippet?: string;
		notebook_title?: string;
		section_title?: string;
	}

	// API calls - these would connect to your LangGraph/RAG backend
	const summarizePage = async () => {
		if (!pageContent.trim()) {
			toast.error($i18n.t('No content to summarize'));
			return;
		}

		loading = true;
		try {
			// Call LangGraph API for summarization
			const response = await fetch('/api/v1/trilium/ai/summarize', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					page_id: pageId,
					content: pageContent,
					title: pageTitle
				})
			});

			if (!response.ok) {
				throw new Error('Failed to summarize');
			}

			const data = await response.json();
			summary = data.summary;
		} catch (error) {
			// Fallback: Generate a simple summary locally
			summary = generateLocalSummary(pageContent);
			toast.info($i18n.t('Generated local summary (AI service unavailable)'));
		} finally {
			loading = false;
		}
	};

	const askQuestion = async () => {
		if (!question.trim()) {
			toast.error($i18n.t('Please enter a question'));
			return;
		}

		loading = true;
		try {
			const response = await fetch('/api/v1/trilium/ai/ask', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					page_id: pageId,
					content: pageContent,
					question: question
				})
			});

			if (!response.ok) {
				throw new Error('Failed to get answer');
			}

			const data = await response.json();
			answer = data.answer;
		} catch (error) {
			answer = $i18n.t('AI service is currently unavailable. Please try again later.');
		} finally {
			loading = false;
		}
	};

	const findRelatedPages = async () => {
		loading = true;
		try {
			const response = await fetch('/api/v1/trilium/ai/related', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					page_id: pageId,
					content: pageContent,
					limit: 5
				})
			});

			if (!response.ok) {
				throw new Error('Failed to find related pages');
			}

			const data = await response.json();
			relatedPages = data.pages;
		} catch (error) {
			relatedPages = [];
			toast.info($i18n.t('RAG service unavailable'));
		} finally {
			loading = false;
		}
	};

	const suggestTags = async () => {
		loading = true;
		try {
			const response = await fetch('/api/v1/trilium/ai/tags', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					page_id: pageId,
					content: pageContent,
					title: pageTitle
				})
			});

			if (!response.ok) {
				throw new Error('Failed to suggest tags');
			}

			const data = await response.json();
			suggestedTags = data.tags;
		} catch (error) {
			// Fallback: Extract keywords locally
			suggestedTags = extractKeywords(pageContent, pageTitle);
			toast.info($i18n.t('Generated local tags (AI service unavailable)'));
		} finally {
			loading = false;
		}
	};

	// Local fallback functions
	const generateLocalSummary = (content: string): string => {
		// Simple extractive summary: first 2-3 sentences
		const sentences = content
			.replace(/<[^>]*>/g, '') // Remove HTML
			.split(/[.!?]+/)
			.filter((s) => s.trim().length > 20)
			.slice(0, 3);

		if (sentences.length === 0) {
			return $i18n.t('Content is too short to summarize.');
		}

		return sentences.join('. ').trim() + '.';
	};

	const extractKeywords = (content: string, title: string): string[] => {
		const text = `${title} ${content}`.toLowerCase().replace(/<[^>]*>/g, '');
		const words = text.split(/\W+/).filter((w) => w.length > 4);

		// Count word frequency
		const freq: Record<string, number> = {};
		for (const word of words) {
			freq[word] = (freq[word] || 0) + 1;
		}

		// Get top words, excluding common stop words
		const stopWords = new Set([
			'about', 'above', 'after', 'again', 'against', 'because', 'before', 'being',
			'below', 'between', 'could', 'doing', 'during', 'every', 'having', 'other',
			'should', 'their', 'there', 'these', 'those', 'through', 'under', 'until',
			'where', 'which', 'while', 'would', 'your'
		]);

		return Object.entries(freq)
			.filter(([word]) => !stopWords.has(word))
			.sort((a, b) => b[1] - a[1])
			.slice(0, 5)
			.map(([word]) => word);
	};

	const handleTabChange = async (tab: typeof activeTab) => {
		activeTab = tab;

		// Auto-load content for some tabs
		if (tab === 'summarize' && !summary) {
			await summarizePage();
		} else if (tab === 'related' && relatedPages.length === 0) {
			await findRelatedPages();
		} else if (tab === 'tags' && suggestedTags.length === 0) {
			await suggestTags();
		}
	};

	const applyTag = (tag: string) => {
		dispatch('addTag', { name: tag });
		toast.success($i18n.t('Tag added: {{tag}}', { tag }));
	};
</script>

<div class="h-full flex flex-col">
	<!-- Header -->
	<div class="p-3 border-b border-gray-200 dark:border-gray-700">
		<h3 class="font-semibold flex items-center gap-2">
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
				/>
			</svg>
			{$i18n.t('AI Assistant')}
		</h3>
	</div>

	<!-- Tab Navigation -->
	<div class="flex border-b border-gray-200 dark:border-gray-700 text-xs">
		<button
			class="flex-1 px-3 py-2 transition {activeTab === 'summarize'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => handleTabChange('summarize')}
		>
			📝 {$i18n.t('Summary')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {activeTab === 'ask'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => handleTabChange('ask')}
		>
			💬 {$i18n.t('Ask')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {activeTab === 'related'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => handleTabChange('related')}
		>
			🔗 {$i18n.t('Related')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {activeTab === 'tags'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => handleTabChange('tags')}
		>
			🏷️ {$i18n.t('Tags')}
		</button>
	</div>

	<!-- Tab Content -->
	<div class="flex-1 overflow-y-auto p-3">
		{#if loading}
			<div class="flex justify-center items-center h-32">
				<Spinner className="size-5" />
			</div>
		{:else if activeTab === 'summarize'}
			<!-- Summarize Tab -->
			<div class="space-y-3">
				{#if summary}
					<div class="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
						<div class="text-xs text-blue-600 dark:text-blue-400 font-medium mb-2">
							{$i18n.t('Summary')}
						</div>
						<p class="text-sm">{summary}</p>
					</div>
				{:else}
					<div class="text-center py-8 text-gray-400">
						<div class="text-2xl mb-2">📝</div>
						<div class="text-sm">{$i18n.t('Click to generate summary')}</div>
					</div>
				{/if}
				<button
					class="w-full px-3 py-2 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
					on:click={summarizePage}
				>
					{summary ? $i18n.t('Regenerate Summary') : $i18n.t('Generate Summary')}
				</button>
			</div>
		{:else if activeTab === 'ask'}
			<!-- Ask Tab -->
			<div class="space-y-3">
				<div class="flex gap-2">
					<input
						type="text"
						class="flex-1 px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-transparent text-sm"
						placeholder={$i18n.t('Ask about this page...')}
						bind:value={question}
						on:keydown={(e) => e.key === 'Enter' && askQuestion()}
					/>
					<button
						class="px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
						on:click={askQuestion}
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
							/>
						</svg>
					</button>
				</div>
				{#if answer}
					<div class="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-xs text-gray-500 font-medium mb-2">
							{$i18n.t('Answer')}
						</div>
						<p class="text-sm">{answer}</p>
					</div>
				{:else}
					<div class="text-center py-8 text-gray-400">
						<div class="text-2xl mb-2">💬</div>
						<div class="text-sm">{$i18n.t('Ask any question about the page content')}</div>
					</div>
				{/if}
			</div>
		{:else if activeTab === 'related'}
			<!-- Related Pages Tab -->
			<div class="space-y-2">
				{#if relatedPages.length > 0}
					{#each relatedPages as page (page.page_id)}
						<a
							href="/trilium/{page.page_id}"
							class="block p-3 bg-gray-50 dark:bg-gray-800 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition"
						>
							<div class="flex items-center justify-between">
								<div class="font-medium text-sm">{page.title}</div>
								<div class="text-xs text-gray-400">
									{Math.round(page.similarity * 100)}%
								</div>
							</div>
							{#if page.snippet}
								<div class="text-xs text-gray-500 mt-1 line-clamp-2">
									{page.snippet}
								</div>
							{/if}
							{#if page.notebook_title}
								<div class="text-xs text-gray-400 mt-1">
									{page.notebook_title}
									{#if page.section_title}
										/ {page.section_title}
									{/if}
								</div>
							{/if}
						</a>
					{/each}
				{:else}
					<div class="text-center py-8 text-gray-400">
						<div class="text-2xl mb-2">🔗</div>
						<div class="text-sm">{$i18n.t('No related pages found')}</div>
					</div>
				{/if}
				<button
					class="w-full px-3 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition"
					on:click={findRelatedPages}
				>
					{$i18n.t('Refresh')}
				</button>
			</div>
		{:else if activeTab === 'tags'}
			<!-- Tag Suggestions Tab -->
			<div class="space-y-3">
				{#if suggestedTags.length > 0}
					<div class="flex flex-wrap gap-2">
						{#each suggestedTags as tag}
							<Tooltip content={$i18n.t('Click to add as label')}>
								<button
									class="px-3 py-1.5 text-sm bg-gray-100 dark:bg-gray-800 hover:bg-blue-100 dark:hover:bg-blue-900/30 rounded-full transition"
									on:click={() => applyTag(tag)}
								>
									#{tag}
								</button>
							</Tooltip>
						{/each}
					</div>
				{:else}
					<div class="text-center py-8 text-gray-400">
						<div class="text-2xl mb-2">🏷️</div>
						<div class="text-sm">{$i18n.t('Click to suggest tags')}</div>
					</div>
				{/if}
				<button
					class="w-full px-3 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition"
					on:click={suggestTags}
				>
					{suggestedTags.length > 0 ? $i18n.t('Regenerate Tags') : $i18n.t('Suggest Tags')}
				</button>
			</div>
		{/if}
	</div>

	<!-- Footer -->
	<div class="p-3 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-400">
		<div class="flex items-center justify-between">
			<span>{$i18n.t('Powered by AI')}</span>
			<span>{$i18n.t('RAG + LangGraph')}</span>
		</div>
	</div>
</div>
