<script lang="ts">
	/**
	 * ArtifactCardInline.svelte
	 *
	 * Claude-style inline artifact card that appears in chat messages.
	 * Shows a compact preview with title, type icon, and click-to-expand.
	 * Like Claude's artifact cards in Hình 1.
	 *
	 * Features:
	 * - Compact card with icon + title
	 * - Type indicator (Document, Code, Diagram, etc.)
	 * - Click to open in Frame B
	 * - Persist to DB on creation
	 */

	import { createEventDispatcher } from 'svelte';
	import { claudeArtifactsActions } from '$lib/stores/claudeArtifacts';
	import type { Artifact } from '$lib/utils/artifacts';

	export let artifact: Artifact;
	export let chatId: string = '';
	export let token: string = '';

	const dispatch = createEventDispatcher();

	// Type icons and labels
	const typeConfig: Record<string, { icon: string; label: string; color: string }> = {
		'text/html': { icon: '🌐', label: 'HTML', color: 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300' },
		'text/markdown': { icon: '📝', label: 'Document', color: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300' },
		'text/mermaid': { icon: '📊', label: 'Diagram', color: 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300' },
		'text/csv': { icon: '📋', label: 'Table', color: 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300' },
		'image/svg+xml': { icon: '🎨', label: 'SVG', color: 'bg-pink-100 dark:bg-pink-900/30 text-pink-700 dark:text-pink-300' },
		'application/json': { icon: '{ }', label: 'JSON', color: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300' },
		'application/vnd.code': { icon: '💻', label: 'Code', color: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300' },
		'application/vnd.react': { icon: '⚛️', label: 'React', color: 'bg-cyan-100 dark:bg-cyan-900/30 text-cyan-700 dark:text-cyan-300' },
		'application/vnd.svelte.dashboard': { icon: '📈', label: 'Dashboard', color: 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-700 dark:text-indigo-300' },
	};

	$: config = typeConfig[artifact.type] || { icon: '📄', label: 'Document', color: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300' };

	// Handle click - open in Frame B
	async function handleClick() {
		// Set conversation context for artifact store
		if (chatId) {
			claudeArtifactsActions.setConversation(chatId);
		}

		// Add to store and persist to DB if token provided
		if (token) {
			await claudeArtifactsActions.addArtifactWithPersist(artifact, token);
		} else {
			claudeArtifactsActions.addArtifact(artifact);
		}

		// Open Frame B panel
		claudeArtifactsActions.setPanelOpen(true);

		// Dispatch event for parent components
		dispatch('open', { artifact });
	}

	// Preview content (first few lines or chars)
	$: previewText = artifact.content?.slice(0, 100)?.split('\n')[0] || '';
</script>

<!-- Claude-style Artifact Card -->
<button
	class="artifact-card-inline group w-full max-w-md my-2 p-3 rounded-xl border border-gray-200 dark:border-gray-700
		   bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-750
		   shadow-sm hover:shadow-md transition-all duration-200 text-left cursor-pointer"
	on:click={handleClick}
>
	<div class="flex items-start gap-3">
		<!-- Icon with type color -->
		<div class="flex-shrink-0 w-10 h-10 rounded-lg {config.color} flex items-center justify-center text-lg">
			{config.icon}
		</div>

		<!-- Content -->
		<div class="flex-1 min-w-0">
			<!-- Title -->
			<h4 class="font-medium text-sm text-gray-900 dark:text-gray-100 truncate">
				{artifact.title || 'Untitled'}
			</h4>

			<!-- Type label -->
			<p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
				{config.label}
				{#if artifact.language}
					<span class="opacity-70">• {artifact.language}</span>
				{/if}
			</p>

			<!-- Preview text -->
			{#if previewText}
				<p class="text-xs text-gray-400 dark:text-gray-500 mt-1 truncate font-mono">
					{previewText}...
				</p>
			{/if}
		</div>

		<!-- Expand indicator -->
		<div class="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
			<svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
			</svg>
		</div>
	</div>
</button>

<style>
	.artifact-card-inline {
		/* Subtle left border like Claude */
		border-left: 3px solid transparent;
	}

	.artifact-card-inline:hover {
		border-left-color: #d97706; /* amber-600 */
	}

	:global(.dark) .artifact-card-inline:hover {
		border-left-color: #f59e0b; /* amber-500 */
	}
</style>
