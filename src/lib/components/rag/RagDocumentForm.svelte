<script lang="ts">
	/**
	 * RAG Document Form View (Read-Only)
	 * Full metadata display with action buttons
	 */

	import RagProgressBar from './RagProgressBar.svelte';
	import RagStatusBadge from './RagStatusBadge.svelte';

	export let document: any;
	export let onOpenRAGFlow: (doc: any) => void = () => {};
	export let onReparse: (doc: any) => void = () => {};
	export let onDelete: (doc: any) => void = () => {};
	export let canAccessRAGFlow: boolean = true;

	// Calculate progress percentages
	$: uploadProgress = document.upload_progress || 0;
	$: chunkProgress = document.chunk_progress || 0;
	$: status = document.parsing_status || 'pending';
	$: hasError = status === 'failed' || status === 'FAILED';

	// Format file size
	function formatFileSize(bytes: number): string {
		if (!bytes) return '0 B';
		const k = 1024;
		const sizes = ['B', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
	}

	// Format date
	function formatDate(date: any): string {
		if (!date) return 'N/A';
		return new Date(date).toLocaleString('vi-VN', {
			year: 'numeric',
			month: '2-digit',
			day: '2-digit',
			hour: '2-digit',
			minute: '2-digit'
		});
	}
</script>

<div class="rag-document-form bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-700 p-6 space-y-6">
	<!-- Header -->
	<div class="flex items-start justify-between">
		<div class="flex-1">
			<h2 class="text-xl font-semibold text-gray-900 dark:text-gray-100 flex items-center gap-2">
				📄 {document.name || 'Untitled Document'}
			</h2>
			<p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
				Dataset: {document.dataset_name || 'Unknown'}
			</p>
		</div>
		<RagStatusBadge status={status} showIcon={true} />
	</div>

	<!-- Progress Section -->
	<div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 space-y-3">
		<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300">Processing Progress</h3>

		<RagProgressBar
			label="Upload Progress"
			progress={uploadProgress}
			status={status}
			showPercentage={true}
			animated={true}
		/>

		<RagProgressBar
			label="Chunking Progress"
			progress={chunkProgress}
			status={status}
			showPercentage={true}
			animated={true}
		/>
	</div>

	<!-- Metadata Section -->
	<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
		<!-- File Information -->
		<div class="space-y-3">
			<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300">File Information</h3>

			<div class="bg-gray-50 dark:bg-gray-800 rounded p-3 space-y-2">
				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">File Size:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						{formatFileSize(document.size || 0)}
					</span>
				</div>

				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">File Type:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						{document.file_type || 'Unknown'}
					</span>
				</div>

				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">Upload Date:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						{formatDate(document.upload_date)}
					</span>
				</div>
			</div>
		</div>

		<!-- Processing Information -->
		<div class="space-y-3">
			<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300">Processing Information</h3>

			<div class="bg-gray-50 dark:bg-gray-800 rounded p-3 space-y-2">
				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">Parsing Method:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						<span class="px-2 py-0.5 rounded bg-gray-200 dark:bg-gray-700 text-xs">
							{document.parsing_method || 'naive'}
						</span>
					</span>
				</div>

				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">Chunk Count:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						{document.chunk_count || 0} chunks
					</span>
				</div>

				<div class="flex justify-between text-sm">
					<span class="text-gray-600 dark:text-gray-400">Token Count:</span>
					<span class="font-medium text-gray-900 dark:text-gray-100">
						{document.token_count ? document.token_count.toLocaleString() : 0} tokens
					</span>
				</div>
			</div>
		</div>
	</div>

	<!-- Error Message (if failed) -->
	{#if hasError && document.error_message}
		<div class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
			<div class="flex items-start gap-2">
				<span class="text-red-600 dark:text-red-400 text-lg">❌</span>
				<div class="flex-1">
					<h4 class="text-sm font-medium text-red-800 dark:text-red-300 mb-1">
						Processing Failed
					</h4>
					<p class="text-xs text-red-600 dark:text-red-400">
						{document.error_message}
					</p>
				</div>
			</div>
		</div>
	{/if}

	<!-- Additional Metadata (if available) -->
	{#if document.metadata}
		<div class="space-y-3">
			<h3 class="text-sm font-medium text-gray-700 dark:text-gray-300">Additional Metadata</h3>

			<div class="bg-gray-50 dark:bg-gray-800 rounded p-3">
				<pre class="text-xs text-gray-700 dark:text-gray-300 overflow-x-auto">
{JSON.stringify(document.metadata, null, 2)}
				</pre>
			</div>
		</div>
	{/if}

	<!-- Action Buttons -->
	<div class="flex flex-wrap gap-3 pt-4 border-t border-gray-200 dark:border-gray-700">
		<!-- Open in RAGFlow -->
		<button
			on:click={() => onOpenRAGFlow(document)}
			disabled={!canAccessRAGFlow}
			class="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
				   bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white
				   disabled:opacity-50 disabled:cursor-not-allowed
				   transition-colors"
			title={canAccessRAGFlow ? 'Open document in RAGFlow' : 'You do not have permission to access RAGFlow'}
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					  d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
			</svg>
			Open in RAGFlow
		</button>

		<!-- Re-parse (if failed) -->
		{#if hasError}
			<button
				on:click={() => onReparse(document)}
				class="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
					   bg-yellow-600 hover:bg-yellow-700 active:bg-yellow-800 text-white
					   transition-colors"
				title="Retry parsing this document"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
						  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
				</svg>
				Re-parse
			</button>
		{/if}

		<!-- Delete -->
		<button
			on:click={() => onDelete(document)}
			class="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg
				   bg-red-600 hover:bg-red-700 active:bg-red-800 text-white
				   transition-colors"
			title="Delete this document"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
			</svg>
			Delete
		</button>
	</div>
</div>

<style>
	.rag-document-form {
		max-width: 800px;
		margin: 0 auto;
	}

	pre {
		font-family: 'Courier New', Courier, monospace;
	}
</style>
