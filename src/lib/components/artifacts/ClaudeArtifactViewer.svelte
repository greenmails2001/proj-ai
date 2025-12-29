<script lang="ts">
	/**
	 * Claude Artifact Viewer - Main Viewer Component
	 *
	 * Purpose: Main viewer with Preview/Code toggle, Download, Versioning
	 * Location: /u01/apps/n9/sources/webui-source/src/lib/components/artifacts/ClaudeArtifactViewer.svelte
	 *
	 * Features:
	 * - Preview/Code toggle
	 * - Download artifact
	 * - Artifact versioning (version X of Y)
	 * - Navigation (prev/next)
	 * - Type-specific rendering
	 */

	import { onMount } from 'svelte';
	import {
		selectedArtifact,
		viewMode,
		artifacts,
		claudeArtifactsActions
	} from '$lib/stores/claudeArtifacts';
	import { downloadArtifact, copyArtifactToClipboard } from '$lib/utils/artifacts';

	import ClaudeSandbox from './ClaudeSandbox.svelte';
	import DashboardCanvas from './DashboardCanvas.svelte';
	import MermaidDiagram from './MermaidDiagram.svelte';
	import BpmnArtifact from '$custom/BpmnArtifact.svelte';

	export let darkMode: boolean = false;
	export let allowSameOrigin: boolean = false;
	export let allowForms: boolean = false;

	let showCodeView: boolean = false;

	// Sync with store
	$: showCodeView = $viewMode === 'code';

	function toggleViewMode() {
		claudeArtifactsActions.toggleViewMode();
	}

	function handleDownload() {
		if ($selectedArtifact) {
			downloadArtifact($selectedArtifact);
		}
	}

	async function handleCopy() {
		if ($selectedArtifact) {
			try {
				await copyArtifactToClipboard($selectedArtifact);
				alert('✅ Copied to clipboard!');
			} catch (error) {
				alert('❌ Failed to copy to clipboard');
			}
		}
	}

	function handlePrevious() {
		claudeArtifactsActions.previousArtifact();
	}

	function handleNext() {
		claudeArtifactsActions.nextArtifact();
	}

	// Get current artifact index
	$: currentIndex =
		$artifacts.findIndex((a) => a.id === $selectedArtifact?.id) + 1;
	$: totalCount = $artifacts.length;

	// Get version info (for same identifier)
	$: versions = $selectedArtifact
		? claudeArtifactsActions.getArtifactVersions($selectedArtifact.identifier)
		: [];
	$: currentVersion = $selectedArtifact?.version || 1;
	$: totalVersions = versions.length;
</script>

{#if $selectedArtifact}
	<div class="claude-artifact-viewer flex flex-col h-full">
		<!-- Header -->
		<div class="viewer-header flex items-center justify-between p-3 border-b border-gray-200 dark:border-gray-700">
			<!-- Left: Title + Version Info -->
			<div class="flex-1">
				<h3 class="text-sm font-semibold text-gray-900 dark:text-gray-100">
					{$selectedArtifact.title}
				</h3>
				<div class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
					{#if totalVersions > 1}
						Version {currentVersion} of {totalVersions}
					{/if}
					{#if totalCount > 1}
						• Artifact {currentIndex} of {totalCount}
					{/if}
				</div>
			</div>

			<!-- Right: Actions -->
			<div class="flex items-center gap-2">
				<!-- Preview/Code Toggle -->
				<button
					on:click={toggleViewMode}
					class="px-3 py-1.5 text-xs font-medium rounded-lg transition-colors
                           {showCodeView
						? 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-gray-100'
						: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300'}"
					title={showCodeView ? 'Show Preview' : 'Show Code'}
				>
					{showCodeView ? '👁️ Preview' : '💻 Code'}
				</button>

				<!-- Download -->
				<button
					on:click={handleDownload}
					class="px-3 py-1.5 text-xs font-medium bg-green-100 dark:bg-green-900/30
                           text-green-700 dark:text-green-300 rounded-lg hover:bg-green-200
                           dark:hover:bg-green-900/50 transition-colors"
					title="Download artifact"
				>
					💾 Download
				</button>

				<!-- Copy -->
				<button
					on:click={handleCopy}
					class="px-3 py-1.5 text-xs font-medium bg-gray-100 dark:bg-gray-800
                           text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-200
                           dark:hover:bg-gray-700 transition-colors"
					title="Copy to clipboard"
				>
					📋 Copy
				</button>

				<!-- Navigation -->
				{#if totalCount > 1}
					<div class="flex items-center gap-1 ml-2 pl-2 border-l border-gray-300 dark:border-gray-600">
						<button
							on:click={handlePrevious}
							class="p-1.5 text-gray-600 dark:text-gray-400 hover:bg-gray-100
                                   dark:hover:bg-gray-800 rounded transition-colors"
							title="Previous artifact"
						>
							◀️
						</button>
						<button
							on:click={handleNext}
							class="p-1.5 text-gray-600 dark:text-gray-400 hover:bg-gray-100
                                   dark:hover:bg-gray-800 rounded transition-colors"
							title="Next artifact"
						>
							▶️
						</button>
					</div>
				{/if}
			</div>
		</div>

		<!-- Content -->
		<div class="viewer-content flex-1 overflow-auto p-4 bg-gray-50 dark:bg-gray-900">
			{#if showCodeView}
				<!-- Code View -->
				<pre
					class="code-block bg-white dark:bg-gray-800 border border-gray-200
                           dark:border-gray-700 rounded-lg p-4 overflow-x-auto text-xs
                           font-mono">{$selectedArtifact.content}</pre>
			{:else}
				<!-- Preview View -->
				<div class="preview-container">
					{#if $selectedArtifact.type === 'text/html'}
						<ClaudeSandbox
							artifact={$selectedArtifact}
							{allowSameOrigin}
							{allowForms}
						/>
					{:else if $selectedArtifact.type === 'application/vnd.svelte.dashboard'}
						<DashboardCanvas artifact={$selectedArtifact} />
					{:else if $selectedArtifact.type === 'text/mermaid'}
						<MermaidDiagram artifact={$selectedArtifact} {darkMode} />
					{:else if $selectedArtifact.type === 'application/vnd.bpmn+xml'}
						<BpmnArtifact
							bpmnXml={$selectedArtifact.content}
							nodeStates={$selectedArtifact.metadata || {}}
							title={$selectedArtifact.title}
						/>
					{:else}
						<div class="unsupported-type p-4 bg-yellow-50 dark:bg-yellow-900/20
                                    border border-yellow-200 dark:border-yellow-800 rounded-lg">
							<p class="text-sm text-yellow-800 dark:text-yellow-300">
								⚠️ Unsupported artifact type: {$selectedArtifact.type}
							</p>
						</div>
					{/if}
				</div>
			{/if}
		</div>
	</div>
{:else}
	<!-- No Artifact Selected -->
	<div class="no-artifact flex items-center justify-center h-full p-8 text-center">
		<div>
			<p class="text-sm text-gray-500 dark:text-gray-400">
				No artifact selected
			</p>
		</div>
	</div>
{/if}

<style>
	.claude-artifact-viewer {
		background: white;
		border-radius: 8px;
	}

	:global(.dark) .claude-artifact-viewer {
		background: rgb(17, 24, 39);
	}

	.viewer-header {
		background: white;
	}

	:global(.dark) .viewer-header {
		background: rgb(31, 41, 55);
	}

	.code-block {
		white-space: pre-wrap;
		word-wrap: break-word;
		line-height: 1.5;
	}

	.preview-container {
		min-height: 200px;
	}

	.no-artifact {
		background: white;
	}

	:global(.dark) .no-artifact {
		background: rgb(17, 24, 39);
	}
</style>
