<script lang="ts">
	/**
	 * Highlights List Panel (TriliumNext-style)
	 *
	 * Displays a table of contents / outline for the current note:
	 * - Headings (H1-H6)
	 * - Highlighted/marked text
	 * - Code blocks
	 * - Links
	 * - Click to scroll to that section
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { fade, slide } from 'svelte/transition';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageContent: string = '';
	export let editorElement: HTMLElement | null = null;

	// Outline item types
	interface OutlineItem {
		id: string;
		type: 'heading' | 'highlight' | 'code' | 'link' | 'image';
		level: number;
		text: string;
		element?: HTMLElement;
		line?: number;
	}

	// State
	let outlineItems: OutlineItem[] = [];
	let activeItemId: string | null = null;
	let filter: 'all' | 'headings' | 'highlights' | 'code' | 'links' = 'all';

	// Parse content to extract outline
	const parseOutline = () => {
		outlineItems = [];

		if (!pageContent) return;

		const lines = pageContent.split('\n');
		let lineNum = 0;

		for (const line of lines) {
			lineNum++;

			// Markdown headings
			const headingMatch = line.match(/^(#{1,6})\s+(.+)$/);
			if (headingMatch) {
				outlineItems.push({
					id: `heading-${lineNum}`,
					type: 'heading',
					level: headingMatch[1].length,
					text: headingMatch[2].trim(),
					line: lineNum
				});
				continue;
			}

			// HTML headings
			const htmlHeadingMatch = line.match(/<h([1-6])[^>]*>(.+?)<\/h\1>/i);
			if (htmlHeadingMatch) {
				outlineItems.push({
					id: `heading-${lineNum}`,
					type: 'heading',
					level: parseInt(htmlHeadingMatch[1]),
					text: htmlHeadingMatch[2].replace(/<[^>]+>/g, '').trim(),
					line: lineNum
				});
				continue;
			}

			// Highlighted text (==text==)
			const highlightMatches = line.matchAll(/==([^=]+)==/g);
			for (const match of highlightMatches) {
				outlineItems.push({
					id: `highlight-${lineNum}-${match.index}`,
					type: 'highlight',
					level: 0,
					text: match[1].trim(),
					line: lineNum
				});
			}

			// Code blocks
			if (line.startsWith('```')) {
				const lang = line.slice(3).trim();
				outlineItems.push({
					id: `code-${lineNum}`,
					type: 'code',
					level: 0,
					text: lang || 'Code block',
					line: lineNum
				});
				continue;
			}

			// Links
			const linkMatches = line.matchAll(/\[([^\]]+)\]\([^)]+\)/g);
			for (const match of linkMatches) {
				outlineItems.push({
					id: `link-${lineNum}-${match.index}`,
					type: 'link',
					level: 0,
					text: match[1].trim(),
					line: lineNum
				});
			}

			// Images
			const imageMatch = line.match(/!\[([^\]]*)\]\([^)]+\)/);
			if (imageMatch) {
				outlineItems.push({
					id: `image-${lineNum}`,
					type: 'image',
					level: 0,
					text: imageMatch[1] || 'Image',
					line: lineNum
				});
			}
		}
	};

	// Filter items
	$: filteredItems = filter === 'all'
		? outlineItems
		: outlineItems.filter((item) => item.type === filter.slice(0, -1) || item.type === filter);

	// Get heading items only for TOC
	$: headingItems = outlineItems.filter((item) => item.type === 'heading');

	// Count by type
	$: counts = {
		all: outlineItems.length,
		headings: outlineItems.filter((i) => i.type === 'heading').length,
		highlights: outlineItems.filter((i) => i.type === 'highlight').length,
		code: outlineItems.filter((i) => i.type === 'code').length,
		links: outlineItems.filter((i) => i.type === 'link').length
	};

	const scrollToItem = (item: OutlineItem) => {
		activeItemId = item.id;

		// Dispatch event to scroll editor to this line
		dispatch('scrollTo', { line: item.line, item });

		// If we have editor element, try to scroll to heading
		if (editorElement && item.type === 'heading') {
			const headings = editorElement.querySelectorAll(`h${item.level}`);
			for (const heading of headings) {
				if (heading.textContent?.trim() === item.text) {
					heading.scrollIntoView({ behavior: 'smooth', block: 'center' });
					break;
				}
			}
		}
	};

	const getItemIcon = (type: OutlineItem['type']) => {
		switch (type) {
			case 'heading':
				return '📑';
			case 'highlight':
				return '🖍️';
			case 'code':
				return '💻';
			case 'link':
				return '🔗';
			case 'image':
				return '🖼️';
			default:
				return '📄';
		}
	};

	const getItemColor = (type: OutlineItem['type']) => {
		switch (type) {
			case 'heading':
				return 'text-blue-600 dark:text-blue-400';
			case 'highlight':
				return 'text-yellow-600 dark:text-yellow-400';
			case 'code':
				return 'text-purple-600 dark:text-purple-400';
			case 'link':
				return 'text-green-600 dark:text-green-400';
			case 'image':
				return 'text-pink-600 dark:text-pink-400';
			default:
				return 'text-gray-600 dark:text-gray-400';
		}
	};

	// Re-parse when content changes
	$: if (pageContent) {
		parseOutline();
	}

	onMount(() => {
		parseOutline();
	});
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2 mb-3">
			<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" />
			</svg>
			<span class="font-medium text-sm">{$i18n.t('Highlights & Outline')}</span>
		</div>

		<!-- Filter tabs -->
		<div class="flex gap-1 overflow-x-auto">
			{#each [
				{ key: 'all', label: 'All' },
				{ key: 'headings', label: 'Headings' },
				{ key: 'highlights', label: 'Highlights' },
				{ key: 'code', label: 'Code' },
				{ key: 'links', label: 'Links' }
			] as tab}
				<button
					class="px-2 py-1 text-xs rounded transition flex-shrink-0 {filter === tab.key
						? 'bg-blue-500 text-white'
						: 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => (filter = tab.key)}
				>
					{$i18n.t(tab.label)}
					{#if counts[tab.key] > 0}
						<span class="ml-1 opacity-75">({counts[tab.key]})</span>
					{/if}
				</button>
			{/each}
		</div>
	</div>

	<div class="flex-1 overflow-y-auto">
		{#if filteredItems.length === 0}
			<div class="p-4 text-center">
				<svg class="size-10 mx-auto mb-2 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
				</svg>
				<p class="text-sm text-gray-500">{$i18n.t('No items found')}</p>
				<p class="text-xs text-gray-400 mt-1">
					{$i18n.t('Add headings, highlights, or code blocks to your note')}
				</p>
			</div>
		{:else}
			<div class="p-2">
				<!-- Table of Contents (headings only) -->
				{#if filter === 'all' && headingItems.length > 0}
					<div class="mb-4">
						<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide px-2 py-1">
							{$i18n.t('Table of Contents')}
						</div>
						<nav class="space-y-0.5">
							{#each headingItems as item (item.id)}
								<button
									class="w-full text-left px-2 py-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-800 transition group {activeItemId === item.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}"
									style="padding-left: {8 + (item.level - 1) * 16}px"
									on:click={() => scrollToItem(item)}
									transition:fade={{ duration: 100 }}
								>
									<div class="flex items-center gap-2">
										<span class="text-xs text-gray-400 font-mono">H{item.level}</span>
										<span class="text-sm text-gray-700 dark:text-gray-300 truncate group-hover:text-blue-600 dark:group-hover:text-blue-400">
											{item.text}
										</span>
									</div>
								</button>
							{/each}
						</nav>
					</div>
				{/if}

				<!-- All items list -->
				{#if filter !== 'all' || outlineItems.some((i) => i.type !== 'heading')}
					<div>
						{#if filter === 'all'}
							<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide px-2 py-1">
								{$i18n.t('All Items')}
							</div>
						{/if}

						<div class="space-y-0.5">
							{#each filteredItems as item (item.id)}
								<button
									class="w-full text-left px-2 py-2 rounded hover:bg-gray-100 dark:hover:bg-gray-800 transition group {activeItemId === item.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}"
									on:click={() => scrollToItem(item)}
									transition:slide={{ duration: 150 }}
								>
									<div class="flex items-start gap-2">
										<span class="text-sm flex-shrink-0">{getItemIcon(item.type)}</span>
										<div class="min-w-0 flex-1">
											<div class="flex items-center gap-2">
												<span class="text-sm {getItemColor(item.type)} truncate">
													{item.text}
												</span>
												{#if item.type === 'heading'}
													<span class="text-xs text-gray-400 font-mono flex-shrink-0">H{item.level}</span>
												{/if}
											</div>
											{#if item.line}
												<span class="text-xs text-gray-400">
													{$i18n.t('Line')} {item.line}
												</span>
											{/if}
										</div>
									</div>
								</button>
							{/each}
						</div>
					</div>
				{/if}
			</div>
		{/if}
	</div>

	<!-- Footer stats -->
	<div class="px-4 py-2 border-t border-gray-100 dark:border-gray-800 bg-gray-50 dark:bg-gray-900/50">
		<div class="flex items-center justify-between text-xs text-gray-500">
			<span>{$i18n.t('{{count}} items', { count: filteredItems.length })}</span>
			<div class="flex items-center gap-2">
				<span title={$i18n.t('Headings')}>📑 {counts.headings}</span>
				<span title={$i18n.t('Highlights')}>🖍️ {counts.highlights}</span>
				<span title={$i18n.t('Code')}>💻 {counts.code}</span>
				<span title={$i18n.t('Links')}>🔗 {counts.links}</span>
			</div>
		</div>
	</div>
</div>
