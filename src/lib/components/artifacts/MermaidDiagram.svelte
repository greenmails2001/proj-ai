<script lang="ts">
	/**
	 * Mermaid Diagram - Mermaid.js Renderer
	 *
	 * Purpose: Render Mermaid diagrams (flowchart, sequence, class, state, etc.)
	 * Location: /u01/apps/n9/sources/webui-source/src/lib/components/artifacts/MermaidDiagram.svelte
	 *
	 * Features:
	 * - Render Mermaid diagrams from text
	 * - Auto-resize container
	 * - Dark mode support
	 * - Error handling
	 */

	import { onMount } from 'svelte';
	import type { Artifact } from '$lib/utils/artifacts';
	import mermaid from 'mermaid';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let containerElement: HTMLDivElement;
	let diagramHTML: string = '';
	let error: string | null = null;

	// Configure Mermaid
	function configureMermaid() {
		mermaid.initialize({
			startOnLoad: false,
			theme: darkMode ? 'dark' : 'default',
			securityLevel: 'strict',
			fontFamily: 'system-ui, -apple-system, sans-serif'
		});
	}

	async function renderDiagram() {
		if (!containerElement) return;

		error = null;

		try {
			configureMermaid();

			// Generate unique ID for diagram
			const diagramId = `mermaid-${artifact.id}-${Date.now()}`;

			// Render diagram
			const { svg } = await mermaid.render(diagramId, artifact.content);

			diagramHTML = svg;
		} catch (err: any) {
			console.error('Failed to render Mermaid diagram:', err);
			error = err.message || 'Failed to render diagram';
			diagramHTML = '';
		}
	}

	onMount(() => {
		renderDiagram();
	});

	// Re-render on content or theme change
	$: if (artifact && containerElement) {
		renderDiagram();
	}

	$: if (darkMode !== undefined) {
		configureMermaid();
		if (containerElement) {
			renderDiagram();
		}
	}
</script>

<div class="mermaid-diagram-container w-full" bind:this={containerElement}>
	{#if error}
		<div class="error-message p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
			<p class="text-sm text-red-800 dark:text-red-300 font-medium mb-2">
				❌ Failed to render Mermaid diagram
			</p>
			<p class="text-xs text-red-600 dark:text-red-400 font-mono">
				{error}
			</p>
		</div>
	{:else if diagramHTML}
		<div class="diagram-wrapper">
			{@html diagramHTML}
		</div>
	{:else}
		<div class="loading-message p-4 text-center text-gray-500 dark:text-gray-400">
			<p class="text-sm">Rendering diagram...</p>
		</div>
	{/if}
</div>

<style>
	.mermaid-diagram-container {
		min-height: 200px;
		background: white;
		border-radius: 8px;
		padding: 16px;
		overflow: auto;
	}

	:global(.dark) .mermaid-diagram-container {
		background: rgb(31, 41, 55);
	}

	.diagram-wrapper {
		display: flex;
		justify-content: center;
		align-items: center;
	}

	.diagram-wrapper :global(svg) {
		max-width: 100%;
		height: auto;
	}

	.error-message {
		margin: 8px 0;
	}

	.loading-message {
		animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.5;
		}
	}
</style>
