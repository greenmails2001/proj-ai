<script lang="ts">
	/**
	 * Markdown Renderer - Renders Markdown artifacts
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { marked } from 'marked';

	export let artifact: Artifact;

	$: renderedContent = marked.parse(artifact.content || '');
</script>

<div class="markdown-renderer prose dark:prose-invert max-w-none p-4 bg-white dark:bg-gray-800 rounded-lg">
	{@html renderedContent}
</div>

<style>
	.markdown-renderer :global(pre) {
		background: rgb(31, 41, 55);
		border-radius: 0.5rem;
		padding: 1rem;
		overflow-x: auto;
	}

	.markdown-renderer :global(code) {
		font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
		font-size: 0.875rem;
	}

	.markdown-renderer :global(table) {
		width: 100%;
		border-collapse: collapse;
	}

	.markdown-renderer :global(th),
	.markdown-renderer :global(td) {
		border: 1px solid rgb(209, 213, 219);
		padding: 0.5rem;
	}

	:global(.dark) .markdown-renderer :global(th),
	:global(.dark) .markdown-renderer :global(td) {
		border-color: rgb(75, 85, 99);
	}
</style>
