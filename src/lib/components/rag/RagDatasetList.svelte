<script lang="ts">
	/**
	 * RAG Dataset List Component (Hình 1 - Listbox với %)
	 *
	 * Displays datasets in a 3-column grid with progress bars.
	 * Shows: name, doc count, chunk count, progress, tokens.
	 */

	import RagProgressBar from './RagProgressBar.svelte';

	export let datasets: any[] = [];
	export let onDatasetClick: (dataset: any) => void = () => {};

	// Calculate chunk progress for each dataset
	function getChunkProgress(dataset: any): number {
		if (!dataset.document_count || dataset.document_count === 0) return 0;
		const chunkedDocs = dataset.chunk_count > 0 ? dataset.document_count : 0;
		return Math.round((chunkedDocs / dataset.document_count) * 100);
	}

	function getStatus(dataset: any): string {
		const progress = getChunkProgress(dataset);
		if (progress === 0) return 'pending';
		if (progress < 100) return 'chunking';
		return 'complete';
	}
</script>

<div class="rag-dataset-list grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
	{#each datasets as dataset}
		<button
			class="dataset-card p-4 rounded-lg border border-gray-300 dark:border-gray-700
			       bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-750
			       transition-colors text-left"
			on:click={() => onDatasetClick(dataset)}
		>
			<!-- Header -->
			<div class="flex items-start justify-between mb-3">
				<div class="flex-1 min-w-0">
					<h3 class="text-sm font-semibold text-gray-900 dark:text-gray-100 truncate">
						📁 {dataset.name || 'Unknown Dataset'}
					</h3>
					<p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
						{dataset.document_count || 0} docs, {dataset.chunk_count || 0} chunks
					</p>
				</div>
			</div>

			<!-- Progress Bar -->
			<div class="mb-2">
				<RagProgressBar
					label="Chunking"
					progress={getChunkProgress(dataset)}
					status={getStatus(dataset)}
					showPercentage={true}
					animated={true}
				/>
			</div>

			<!-- Stats -->
			<div class="flex items-center justify-between text-xs text-gray-600 dark:text-gray-400">
				<span>💾 {((dataset.chunk_count || 0) * 512 / 1000).toFixed(1)}K tokens</span>
				<span class="text-gray-400">→</span>
			</div>
		</button>
	{/each}
</div>

{#if datasets.length === 0}
	<div class="text-center py-12 text-gray-500 dark:text-gray-400">
		<p class="text-sm">No datasets found</p>
		<p class="text-xs mt-1">Create a dataset to get started</p>
	</div>
{/if}

<style>
	.dataset-card:active {
		transform: scale(0.98);
	}
</style>
