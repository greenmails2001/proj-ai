<script lang="ts">
	/**
	 * RAG Document Grid View
	 * Card-based layout for documents
	 */

	import RagDocumentCard from './RagDocumentCard.svelte';

	export let documents: any[] = [];
	export let onDocumentClick: (doc: any) => void = () => {};
</script>

<div class="rag-document-grid grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
	{#each documents as doc}
		<RagDocumentCard document={doc} onClick={() => onDocumentClick(doc)} />
	{/each}
</div>

{#if documents.length === 0}
	<div class="text-center py-12">
		<p class="text-sm text-gray-500 dark:text-gray-400">No documents found</p>
	</div>
{/if}
