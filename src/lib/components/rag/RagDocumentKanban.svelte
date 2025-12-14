<script lang="ts">
	/**
	 * RAG Document Kanban View
	 * Status-based workflow columns (read-only)
	 */

	import RagDocumentCard from './RagDocumentCard.svelte';

	export let documents: any[] = [];
	export let onDocumentClick: (doc: any) => void = () => {};

	const columns = ['UPLOADING', 'UPLOADED', 'CHUNKING', 'COMPLETE'];

	function getColumnDocuments(status: string): any[] {
		return documents.filter((doc) => {
			const docStatus = (doc.parsing_status || 'pending').toUpperCase();
			if (status === 'UPLOADING' && doc.upload_progress < 100) return true;
			if (status === 'UPLOADED' && doc.upload_progress === 100 && doc.chunk_progress === 0)
				return true;
			if (status === 'CHUNKING' && doc.chunk_progress > 0 && doc.chunk_progress < 100) return true;
			if (status === 'COMPLETE' && docStatus === 'COMPLETE') return true;
			return false;
		});
	}

	function getColumnColor(status: string): string {
		const colors: Record<string, string> = {
			UPLOADING: 'border-blue-400 bg-blue-50 dark:bg-blue-900/20',
			UPLOADED: 'border-cyan-400 bg-cyan-50 dark:bg-cyan-900/20',
			CHUNKING: 'border-orange-400 bg-orange-50 dark:bg-orange-900/20',
			COMPLETE: 'border-green-400 bg-green-50 dark:bg-green-900/20'
		};
		return colors[status] || 'border-gray-400 bg-gray-50';
	}
</script>

<div class="rag-document-kanban flex gap-4 overflow-x-auto pb-4">
	{#each columns as column}
		{@const columnDocs = getColumnDocuments(column)}
		<div class="kanban-column flex-shrink-0 w-80">
			<!-- Column Header -->
			<div
				class="column-header px-4 py-2 rounded-t-lg border-t-4 {getColumnColor(column)}
				       font-semibold text-sm"
			>
				{column}
				<span class="text-xs font-normal ml-2">({columnDocs.length})</span>
			</div>

			<!-- Column Body -->
			<div class="column-body space-y-2 p-2 bg-gray-100 dark:bg-gray-900 rounded-b-lg min-h-[200px]">
				{#each columnDocs as doc}
					<RagDocumentCard document={doc} onClick={() => onDocumentClick(doc)} />
				{/each}

				{#if columnDocs.length === 0}
					<div class="text-center py-8 text-gray-400 text-xs">No documents</div>
				{/if}
			</div>
		</div>
	{/each}
</div>

<style>
	.rag-document-kanban {
		min-height: 400px;
	}

	.kanban-column {
		min-width: 320px;
	}
</style>
