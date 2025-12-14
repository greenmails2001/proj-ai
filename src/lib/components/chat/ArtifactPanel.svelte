<script lang="ts">
	import { onMount } from 'svelte';
	import { claudeArtifacts, claudeArtifactsActions, selectedArtifact } from '$lib/stores/claudeArtifacts';
	import ClaudeArtifactViewer from '$lib/components/artifacts/ClaudeArtifactViewer.svelte';

	export let visible = false;

	let isClosing = false;
	let isMounted = false;
	let panelWidth = 600; // Default width in pixels
	let isResizing = false;

	// Use derived store for current artifact
	$: currentArtifact = $selectedArtifact;
	$: hasArtifact = currentArtifact !== null && currentArtifact !== undefined;

	onMount(() => {
		setTimeout(() => {
			isMounted = true;
		}, 50);

		// Load saved panel width
		const savedWidth = localStorage.getItem('claude_artifact_panel_width');
		if (savedWidth) {
			panelWidth = parseInt(savedWidth, 10);
		}
	});

	function closePanel() {
		isClosing = true;
		setTimeout(() => {
			visible = false;
			isClosing = false;
			claudeArtifactsActions.setPanelOpen(false);
		}, 250);
	}

	function startResize(e: MouseEvent) {
		isResizing = true;
		e.preventDefault();

		const startX = e.clientX;
		const startWidth = panelWidth;

		function handleMouseMove(moveEvent: MouseEvent) {
			if (!isResizing) return;

			const deltaX = startX - moveEvent.clientX;
			const newWidth = Math.max(400, Math.min(1200, startWidth + deltaX));
			panelWidth = newWidth;
		}

		function handleMouseUp() {
			isResizing = false;
			localStorage.setItem('claude_artifact_panel_width', panelWidth.toString());
			document.removeEventListener('mousemove', handleMouseMove);
			document.removeEventListener('mouseup', handleMouseUp);
		}

		document.addEventListener('mousemove', handleMouseMove);
		document.addEventListener('mouseup', handleMouseUp);
	}
</script>

{#if visible && hasArtifact && isMounted}
	<!-- No overlay - Frame A stays fully visible (Claude.ai behavior) -->
	<!-- User can still interact with chat while Frame B is open -->

	<!-- Right Panel (Frame B) -->
	<div
		class="fixed top-0 right-0 h-full bg-white dark:bg-gray-900 shadow-2xl z-50
		       border-l border-gray-200 dark:border-gray-700
		       transition-transform duration-250 ease-out flex"
		class:translate-x-0={!isClosing}
		class:translate-x-full={isClosing}
		style="width: {panelWidth}px;"
		role="dialog"
		aria-label="Artifact preview panel"
	>
		<!-- Resize Handle (Left edge) -->
		<div
			class="w-1 cursor-ew-resize hover:bg-blue-500 active:bg-blue-600 transition-colors"
			on:mousedown={startResize}
			role="separator"
			aria-orientation="vertical"
			aria-label="Resize panel"
		/>

		<!-- Panel Content -->
		<div class="flex-1 flex flex-col overflow-hidden">
			<!-- Header -->
			<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
				<div class="flex items-center gap-2">
					<div class="text-lg font-semibold text-gray-900 dark:text-gray-100">
						Artifact Preview
					</div>
					{#if currentArtifact}
						<div class="text-sm text-gray-500 dark:text-gray-400">
							{currentArtifact.title || currentArtifact.identifier}
						</div>
					{/if}
				</div>

				<!-- Close Button -->
				<button
					on:click={closePanel}
					class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
					       text-gray-600 dark:text-gray-400 transition-colors"
					aria-label="Close panel"
					title="Close artifact panel"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Artifact Viewer -->
			<div class="flex-1 overflow-auto p-4">
				{#if currentArtifact}
					<ClaudeArtifactViewer artifact={currentArtifact} />
				{:else}
					<div class="flex items-center justify-center h-full text-gray-500">
						No artifact selected
					</div>
				{/if}
			</div>
		</div>
	</div>
{/if}

<style>
	/* Smooth transitions */
	.duration-250 {
		transition-duration: 250ms;
	}
</style>
