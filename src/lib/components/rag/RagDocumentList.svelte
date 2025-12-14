<script lang="ts">
	/**
	 * RAG Document ListView (Hình 2)
	 * Tabular format with sortable columns
	 */

	import RagStatusBadge from './RagStatusBadge.svelte';

	export let documents: any[] = [];
	export let onDocumentClick: (doc: any) => void = () => {};

	let sortBy: string = 'name';
	let sortOrder: 'asc' | 'desc' = 'asc';

	$: sortedDocuments = [...documents].sort((a, b) => {
		let aVal = a[sortBy];
		let bVal = b[sortBy];

		if (sortBy === 'upload_date') {
			aVal = new Date(aVal || 0).getTime();
			bVal = new Date(bVal || 0).getTime();
		}

		if (aVal < bVal) return sortOrder === 'asc' ? -1 : 1;
		if (aVal > bVal) return sortOrder === 'asc' ? 1 : -1;
		return 0;
	});

	function toggleSort(column: string) {
		if (sortBy === column) {
			sortOrder = sortOrder === 'asc' ? 'desc' : 'asc';
		} else {
			sortBy = column;
			sortOrder = 'asc';
		}
	}
</script>

<div class="rag-document-list overflow-x-auto">
	<table class="w-full text-sm">
		<thead class="bg-gray-50 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
			<tr>
				<th class="px-4 py-3 text-left font-medium text-gray-700 dark:text-gray-300 cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-750"
				    on:click={() => toggleSort('name')}>
					Name {sortBy === 'name' ? (sortOrder === 'asc' ? '↑' : '↓') : ''}
				</th>
				<th class="px-4 py-3 text-center font-medium text-gray-700 dark:text-gray-300 cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-750"
				    on:click={() => toggleSort('chunk_count')}>
					Chunks {sortBy === 'chunk_count' ? (sortOrder === 'asc' ? '↑' : '↓') : ''}
				</th>
				<th class="px-4 py-3 text-center font-medium text-gray-700 dark:text-gray-300 cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-750"
				    on:click={() => toggleSort('upload_date')}>
					Upload Date {sortBy === 'upload_date' ? (sortOrder === 'asc' ? '↑' : '↓') : ''}
				</th>
				<th class="px-4 py-3 text-center font-medium text-gray-700 dark:text-gray-300">
					Method
				</th>
				<th class="px-4 py-3 text-center font-medium text-gray-700 dark:text-gray-300">
					Status
				</th>
			</tr>
		</thead>
		<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
			{#each sortedDocuments as doc}
				<tr class="hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer transition-colors"
				    on:click={() => onDocumentClick(doc)}>
					<td class="px-4 py-3 text-gray-900 dark:text-gray-100">
						{doc.name || 'Untitled'}
					</td>
					<td class="px-4 py-3 text-center text-gray-600 dark:text-gray-400">
						{doc.chunk_count || 0}
					</td>
					<td class="px-4 py-3 text-center text-gray-600 dark:text-gray-400">
						{new Date(doc.upload_date || Date.now()).toLocaleDateString()}
					</td>
					<td class="px-4 py-3 text-center text-gray-600 dark:text-gray-400">
						<span class="px-2 py-1 rounded bg-gray-100 dark:bg-gray-700 text-xs">
							{doc.parsing_method || 'naive'}
						</span>
					</td>
					<td class="px-4 py-3 text-center">
						<RagStatusBadge status={doc.parsing_status || 'pending'} showIcon={true} />
					</td>
				</tr>
			{/each}
		</tbody>
	</table>

	{#if sortedDocuments.length === 0}
		<div class="text-center py-12 text-gray-500 dark:text-gray-400">
			<p class="text-sm">No documents found</p>
		</div>
	{/if}
</div>
