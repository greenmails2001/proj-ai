<script lang="ts">
	/**
	 * InlineContent - Displays short content (<80 lines) inline with copy icon
	 *
	 * Features:
	 * - Copy icon in top-right corner (like Claude.ai images 4,5,6)
	 * - Renders markdown/code/text appropriately
	 * - Collapsible code blocks (>5 lines show preview, click to expand)
	 * - Code block click opens in Frame B
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import { slide } from 'svelte/transition';

	import Markdown from './Markdown.svelte';
	import { copyToClipboard as _copyToClipboard } from '$lib/utils';
	import { settings } from '$lib/stores';
	import type { CodeBlock } from '$lib/utils/contentClassifier';
	import { getCodePreview } from '$lib/utils/contentClassifier';

	const i18n = getContext<Writable<i18nType>>('i18n');
	const dispatch = createEventDispatcher();

	// Types
	interface ContentSegment {
		type: 'text' | 'code';
		content?: string;
		codeBlock?: CodeBlock;
		blockIndex?: number;
	}

	// Props
	export let id: string;
	export let content: string;
	export let codeBlocks: CodeBlock[] = [];
	export let model: any = null;
	export let done = true;
	export let showCopyIcon = true;
	export let onCodeBlockClick: (block: CodeBlock) => void = () => {};

	// State
	let expandedCodeBlocks: Set<number> = new Set();

	// Split content into segments
	$: contentSegments = splitContentByCodeBlocks(content, codeBlocks);

	/**
	 * Split content into text and code block segments
	 */
	function splitContentByCodeBlocks(content: string, codeBlocks: CodeBlock[]): ContentSegment[] {
		if (codeBlocks.length === 0) {
			return [{ type: 'text', content }];
		}

		const segments: ContentSegment[] = [];
		const codeBlockRegex = /```(\w*)\n([\s\S]*?)```/g;
		let lastIndex = 0;
		let blockIndex = 0;
		let match;

		while ((match = codeBlockRegex.exec(content)) !== null) {
			// Add text before code block
			if (match.index > lastIndex) {
				const textContent = content.slice(lastIndex, match.index).trim();
				if (textContent) {
					segments.push({ type: 'text', content: textContent });
				}
			}

			// Add code block
			if (codeBlocks[blockIndex]) {
				segments.push({
					type: 'code',
					codeBlock: codeBlocks[blockIndex],
					blockIndex
				});
				blockIndex++;
			}

			lastIndex = match.index + match[0].length;
		}

		// Add remaining text after last code block
		if (lastIndex < content.length) {
			const textContent = content.slice(lastIndex).trim();
			if (textContent) {
				segments.push({ type: 'text', content: textContent });
			}
		}

		return segments;
	}

	function toggleCodeBlock(index: number) {
		if (expandedCodeBlocks.has(index)) {
			expandedCodeBlocks.delete(index);
		} else {
			expandedCodeBlocks.add(index);
		}
		expandedCodeBlocks = new Set(expandedCodeBlocks); // Trigger reactivity
	}

	async function copyContent() {
		const res = await _copyToClipboard(content, null, $settings?.copyFormatted ?? false);
		if (res) {
			toast.success($i18n.t('Copied to clipboard!'));
		}
	}

	function handleCodeBlockClick(block: CodeBlock, index: number) {
		// Emit event to open in Frame B
		dispatch('openCodeInArtifact', { block, index });
		onCodeBlockClick(block);
	}
</script>

<div class="inline-content relative group" role="article">
	<!-- Copy Icon - Top Right (Claude.ai style) -->
	{#if showCopyIcon}
		<button
			class="copy-icon absolute top-2 right-2 z-10 p-1.5 rounded-lg
			       bg-white/80 dark:bg-gray-800/80 backdrop-blur-sm
			       border border-gray-200 dark:border-gray-700
			       text-gray-500 dark:text-gray-400
			       hover:text-gray-700 dark:hover:text-gray-200
			       hover:bg-gray-100 dark:hover:bg-gray-700
			       opacity-0 group-hover:opacity-100 transition-opacity duration-200
			       shadow-sm"
			on:click={copyContent}
			title="Copy content"
		>
			<svg
				xmlns="http://www.w3.org/2000/svg"
				fill="none"
				viewBox="0 0 24 24"
				stroke-width="2"
				stroke="currentColor"
				class="w-4 h-4"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					d="M15.666 3.888A2.25 2.25 0 0013.5 2.25h-3c-1.03 0-1.9.693-2.166 1.638m7.332 0c.055.194.084.4.084.612v0a.75.75 0 01-.75.75H9a.75.75 0 01-.75-.75v0c0-.212.03-.418.084-.612m7.332 0c.646.049 1.288.11 1.927.184 1.1.128 1.907 1.077 1.907 2.185V19.5a2.25 2.25 0 01-2.25 2.25H6.75A2.25 2.25 0 014.5 19.5V6.257c0-1.108.806-2.057 1.907-2.185a48.208 48.208 0 011.927-.184"
				/>
			</svg>
		</button>
	{/if}

	<!-- Content Area -->
	<div class="content-area">
		{#if codeBlocks.length > 0}
			<!-- Content with collapsible code blocks -->
			{#each contentSegments as segment}
				{#if segment.type === 'text' && segment.content}
					<div class="text-segment">
						<Markdown
							{id}
							content={segment.content}
							{model}
							{done}
						/>
					</div>
				{:else if segment.type === 'code' && segment.codeBlock && segment.blockIndex !== undefined}
					{@const block = segment.codeBlock}
					{@const blockIndex = segment.blockIndex}
					{@const isExpanded = expandedCodeBlocks.has(blockIndex)}
					{@const isCollapsible = block.isCollapsible}

					<div class="code-block-wrapper my-3">
						{#if isCollapsible && !isExpanded}
							<!-- Collapsed Code Block Preview -->
							<button
								class="code-preview w-full text-left bg-gray-50 dark:bg-gray-800/50 rounded-lg border border-gray-200 dark:border-gray-700 overflow-hidden cursor-pointer hover:border-blue-400 dark:hover:border-blue-600 transition-colors"
								on:click={() => toggleCodeBlock(blockIndex)}
							>
								<!-- Code Header -->
								<div class="flex items-center justify-between px-3 py-2 bg-gray-100 dark:bg-gray-700/50 border-b border-gray-200 dark:border-gray-600">
									<div class="flex items-center gap-2">
										<span class="text-xs font-mono text-gray-600 dark:text-gray-400">
											{block.language || 'code'}
										</span>
										<span class="text-xs text-gray-500 dark:text-gray-500">
											{block.lineCount} lines
										</span>
									</div>
									<div class="flex items-center gap-2">
										<span
											class="text-xs px-2 py-1 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded"
											on:click|stopPropagation={() => handleCodeBlockClick(block, blockIndex)}
											on:keydown|stopPropagation={(e) => e.key === 'Enter' && handleCodeBlockClick(block, blockIndex)}
											role="button"
											tabindex="0"
										>
											↗ Open
										</span>
										<svg
											class="w-4 h-4 text-gray-500 transform transition-transform"
											fill="none"
											stroke="currentColor"
											viewBox="0 0 24 24"
										>
											<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
										</svg>
									</div>
								</div>
								<!-- Preview Content -->
								<pre class="px-3 py-2 text-sm text-gray-600 dark:text-gray-400 font-mono overflow-hidden"><code>{getCodePreview(block.code, 3)}</code></pre>
							</button>
						{:else}
							<!-- Expanded Code Block -->
							<div class="code-expanded bg-gray-50 dark:bg-gray-800/50 rounded-lg border border-gray-200 dark:border-gray-700 overflow-hidden">
								<!-- Code Header -->
								<div class="flex items-center justify-between px-3 py-2 bg-gray-100 dark:bg-gray-700/50 border-b border-gray-200 dark:border-gray-600">
									<div class="flex items-center gap-2">
										<span class="text-xs font-mono text-gray-600 dark:text-gray-400">
											{block.language || 'code'}
										</span>
										<span class="text-xs text-gray-500 dark:text-gray-500">
											{block.lineCount} lines
										</span>
									</div>
									<div class="flex items-center gap-2">
										<button
											class="text-xs px-2 py-1 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded"
											on:click={() => handleCodeBlockClick(block, blockIndex)}
											title="Open in Artifact Panel"
										>
											↗ Open
										</button>
										{#if isCollapsible}
											<button
												class="text-xs px-2 py-1 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-600 rounded"
												on:click={() => toggleCodeBlock(blockIndex)}
												title="Collapse"
											>
												<svg
													class="w-4 h-4 transform rotate-180"
													fill="none"
													stroke="currentColor"
													viewBox="0 0 24 24"
												>
													<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
												</svg>
											</button>
										{/if}
									</div>
								</div>
								<!-- Full Code Content -->
								<div transition:slide={{ duration: 200 }}>
									<pre class="px-3 py-2 text-sm overflow-x-auto max-h-96 overflow-y-auto"><code class="language-{block.language}">{block.code}</code></pre>
								</div>
							</div>
						{/if}
					</div>
				{/if}
			{/each}
		{:else}
			<!-- Simple content without code blocks -->
			<Markdown
				{id}
				{content}
				{model}
				{done}
			/>
		{/if}
	</div>
</div>

<style>
	.inline-content {
		position: relative;
	}

	.code-preview:hover {
		box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.3);
	}

	pre {
		margin: 0;
		white-space: pre-wrap;
		word-break: break-word;
	}

	code {
		font-family: 'Fira Code', 'Monaco', 'Consolas', monospace;
	}
</style>
