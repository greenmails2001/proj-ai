<script lang="ts">
	/**
	 * LaTeX Renderer - Renders mathematical formulas
	 * Uses KaTeX for rendering
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { onMount } from 'svelte';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let container: HTMLDivElement;
	let rendered = false;
	let error: string | null = null;

	onMount(async () => {
		await renderLatex();
	});

	async function renderLatex() {
		if (!container || !artifact.content) return;

		try {
			// Check if KaTeX is available globally
			if (typeof window !== 'undefined' && (window as any).katex) {
				const katex = (window as any).katex;
				container.innerHTML = katex.renderToString(artifact.content, {
					displayMode: true,
					throwOnError: false,
					output: 'html'
				});
				rendered = true;
			} else {
				// Fallback: display as formatted text
				container.innerHTML = `<div class="latex-fallback">${escapeHtml(artifact.content)}</div>`;
				rendered = true;
			}
		} catch (e: any) {
			error = e.message || 'Failed to render LaTeX';
			container.innerHTML = `<pre class="error">${escapeHtml(artifact.content)}</pre>`;
		}
	}

	function escapeHtml(text: string): string {
		return text
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;')
			.replace(/'/g, '&#039;');
	}
</script>

<svelte:head>
	<!-- KaTeX CSS -->
	<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css" crossorigin="anonymous">
	<!-- KaTeX JS -->
	<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js" crossorigin="anonymous"></script>
</svelte:head>

<div class="latex-renderer h-full flex flex-col">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-2 bg-gray-100 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2">
			<span class="text-lg">🔢</span>
			<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
				{artifact.title || 'Mathematical Formula'}
			</span>
		</div>
		<span class="text-xs text-gray-500">LaTeX</span>
	</div>

	<!-- Content -->
	<div class="flex-1 flex items-center justify-center p-8 bg-white dark:bg-gray-900 overflow-auto">
		{#if error}
			<div class="text-center text-red-500">
				<p class="font-medium mb-2">Render Error</p>
				<p class="text-sm">{error}</p>
			</div>
		{/if}
		<div
			bind:this={container}
			class="latex-content text-2xl text-gray-900 dark:text-gray-100"
		></div>
	</div>

	<!-- Source toggle -->
	<div class="px-4 py-2 bg-gray-50 dark:bg-gray-800 border-t border-gray-200 dark:border-gray-700">
		<details class="text-sm">
			<summary class="cursor-pointer text-gray-500 hover:text-gray-700 dark:hover:text-gray-300">
				View Source
			</summary>
			<pre class="mt-2 p-2 bg-gray-100 dark:bg-gray-700 rounded text-xs font-mono overflow-auto">{artifact.content}</pre>
		</details>
	</div>
</div>

<style>
	.latex-renderer :global(.katex) {
		font-size: 1.5em;
	}

	.latex-renderer :global(.katex-display) {
		margin: 0;
	}

	.latex-fallback {
		font-family: 'Times New Roman', serif;
		font-size: 1.5rem;
		font-style: italic;
	}
</style>
