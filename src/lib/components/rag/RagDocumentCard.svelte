<script lang="ts">
	/**
	 * RAG Document Card Component
	 * Single document card with progress and actions
	 */

	import RagProgressBar from './RagProgressBar.svelte';
	import RagStatusBadge from './RagStatusBadge.svelte';

	export let document: any;
	export let onClick: () => void = () => {};

	$: uploadProgress = document.upload_progress || 0;
	$: chunkProgress = document.chunk_progress || 0;
	$: status = document.parsing_status || 'pending';
</script>

<div
	class="rag-document-card p-4 rounded-lg border border-gray-300 dark:border-gray-700
	       bg-white dark:bg-gray-800 hover:shadow-md transition-shadow cursor-pointer"
	on:click={onClick}
	on:keypress={(e) => e.key === 'Enter' && onClick()}
	role="button"
	tabindex="0"
>
	<!-- Header -->
	<div class="flex items-start justify-between mb-3">
		<div class="flex-1 min-w-0">
			<h4 class="text-sm font-medium text-gray-900 dark:text-gray-100 truncate" title={document.name}>
				📄 {document.name || 'Untitled'}
			</h4>
			<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">
				{document.chunk_count || 0} chunks
			</p>
		</div>
		<RagStatusBadge status={status} showIcon={false} />
	</div>

	<!-- Progress Bars -->
	<div class="space-y-2 mb-3">
		<RagProgressBar
			label="Upload"
			progress={uploadProgress}
			status={uploadProgress === 100 ? 'uploaded' : 'uploading'}
			showPercentage={false}
			animated={true}
		/>
		<RagProgressBar
			label="Chunking"
			progress={chunkProgress}
			status={chunkProgress === 100 ? 'complete' : 'chunking'}
			showPercentage={false}
			animated={true}
		/>
	</div>

	<!-- Footer -->
	<div class="flex items-center justify-between text-xs text-gray-600 dark:text-gray-400">
		<span>{new Date(document.upload_date || Date.now()).toLocaleDateString()}</span>
		<span>{document.parsing_method || 'naive'}</span>
	</div>
</div>

<style>
	.rag-document-card:active {
		transform: scale(0.98);
	}
</style>
