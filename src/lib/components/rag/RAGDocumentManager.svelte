<script lang="ts">
	import { toast } from 'svelte-sonner';
	import { onMount, getContext } from 'svelte';
	const i18n = getContext('i18n');

	import { WEBUI_NAME } from '$lib/stores';
	import {
		getDatasets,
		getDocuments,
		uploadDocument,
		deleteDocument,
		getConfig,
		type Dataset,
		type Document
	} from '$lib/apis/ragflow';

	import Spinner from '../common/Spinner.svelte';
	import Plus from '../icons/Plus.svelte';
	import Search from '../icons/Search.svelte';
	import GarbageBin from '../icons/GarbageBin.svelte';
	import DeleteConfirmDialog from '../common/ConfirmDialog.svelte';
	import DocumentCard from './DocumentCard.svelte';
	import DocumentUploader from './DocumentUploader.svelte';

	let loaded = false;
	let datasets: Dataset[] = [];
	let selectedDataset: Dataset | null = null;
	let documents: Document[] = [];
	let filteredDocuments: Document[] = [];
	let query = '';

	let showUploader = false;
	let showDeleteConfirm = false;
	let selectedDocument: Document | null = null;

	// Auto-refresh interval for parsing status (2 seconds)
	let refreshInterval: any = null;

	// View mode: grid (default), list
	let viewMode: 'grid' | 'list' = 'grid';

	// Load saved view mode from localStorage
	const loadViewMode = () => {
		if (typeof localStorage !== 'undefined') {
			const saved = localStorage.getItem('rag_view_mode');
			if (saved === 'grid' || saved === 'list') {
				viewMode = saved;
			}
		}
	};

	// Save view mode to localStorage
	const setViewMode = (mode: 'grid' | 'list') => {
		viewMode = mode;
		if (typeof localStorage !== 'undefined') {
			localStorage.setItem('rag_view_mode', mode);
		}
	};

	// RAGFlow configuration (fetched from backend)
	let ragflowPublicUrl = 'https://ai.hbcg.vn:19080'; // Default fallback

	const loadRAGFlowConfig = async () => {
		try {
			const config = await getConfig(localStorage.token);
			ragflowPublicUrl = config.public_url;
		} catch (error) {
			console.warn('Failed to load RAGFlow config, using default URL');
		}
	};

	$: if (query !== undefined && documents) {
		filteredDocuments = query
			? documents.filter((doc) =>
					doc.name.toLowerCase().includes(query.toLowerCase())
			  )
			: documents;
	}

	const loadDatasets = async () => {
		try {
			datasets = await getDatasets(localStorage.token);
			if (datasets.length > 0 && !selectedDataset) {
				selectedDataset = datasets[0];
				await loadDocuments();
			}
		} catch (error) {
			toast.error($i18n.t('Failed to load datasets'));
			console.error(error);
		}
	};

	const loadDocuments = async () => {
		if (!selectedDataset) return;

		try {
			documents = await getDocuments(localStorage.token, selectedDataset.id);
			filteredDocuments = documents;
		} catch (error) {
			toast.error($i18n.t('Failed to load documents'));
			console.error(error);
		}
	};

	const handleDatasetChange = async (event: Event) => {
		const target = event.target as HTMLSelectElement;
		selectedDataset = datasets.find((ds) => ds.id === target.value) || null;
		await loadDocuments();
	};

	const handleUploadComplete = async (response: any) => {
		toast.success($i18n.t('Document uploaded successfully'));
		showUploader = false;
		await loadDocuments();

		// Start auto-refresh for parsing status
		startAutoRefresh();
	};

	const handleDeleteDocument = async () => {
		if (!selectedDataset || !selectedDocument) return;

		try {
			await deleteDocument(localStorage.token, selectedDataset.id, selectedDocument.id);
			toast.success($i18n.t('Document deleted successfully'));
			showDeleteConfirm = false;
			selectedDocument = null;
			await loadDocuments();
		} catch (error) {
			toast.error($i18n.t('Failed to delete document'));
			console.error(error);
		}
	};

	const startAutoRefresh = () => {
		// Clear existing interval
		if (refreshInterval) clearInterval(refreshInterval);

		// Refresh every 2 seconds if there are documents in progress
		refreshInterval = setInterval(async () => {
			const hasInProgress = documents.some(
				(doc) =>
					doc.parsing_status !== 'COMPLETE' &&
					doc.parsing_status !== 'FAILED' &&
					doc.parsing_status !== 'PENDING'
			);
			if (hasInProgress) {
				await loadDocuments();
			} else {
				// Stop auto-refresh if no documents are in progress
				stopAutoRefresh();
			}
		}, 2000); // 2 seconds
	};

	const stopAutoRefresh = () => {
		if (refreshInterval) {
			clearInterval(refreshInterval);
			refreshInterval = null;
		}
	};

	const openInRAGFlow = () => {
		if (!selectedDataset) return;
		const url = `${ragflowPublicUrl}/knowledge/${selectedDataset.id}`;
		window.open(url, '_blank');
	};

	onMount(async () => {
		loadViewMode(); // Restore saved view mode
		await loadRAGFlowConfig(); // Load RAGFlow public URL
		await loadDatasets();
		loaded = true;

		// Check if any documents are in progress
		const hasInProgress = documents.some(
			(doc) =>
				doc.parsing_status !== 'COMPLETE' &&
				doc.parsing_status !== 'FAILED' &&
				doc.parsing_status !== 'PENDING'
		);
		if (hasInProgress) {
			startAutoRefresh();
		}

		// Cleanup on component destroy
		return () => {
			stopAutoRefresh();
		};
	});
</script>

<svelte:head>
	<title>
		{$i18n.t('RAG Documents')} • {$WEBUI_NAME}
	</title>
</svelte:head>

{#if loaded}
	<DeleteConfirmDialog
		bind:show={showDeleteConfirm}
		on:confirm={handleDeleteDocument}
	/>

	<DocumentUploader
		bind:show={showUploader}
		datasetId={selectedDataset?.id || ''}
		on:uploaded={handleUploadComplete}
	/>

	<div class="flex flex-col gap-1 px-1 mt-1.5 mb-3">
		<div class="flex justify-between items-center">
			<div class="flex items-center md:self-center text-xl font-medium px-0.5 gap-2 shrink-0">
				<div>
					{$i18n.t('RAG Documents')}
				</div>

				<div class="text-lg font-medium text-gray-500 dark:text-gray-500">
					{filteredDocuments.length}
				</div>
			</div>

			<div class="flex w-full justify-end gap-1.5">
				<!-- Open in RAGFlow Button -->
				<button
					class="px-2 py-1.5 rounded-xl bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition font-medium text-sm flex items-center disabled:opacity-50"
					disabled={!selectedDataset}
					on:click={openInRAGFlow}
					title={$i18n.t('Open in RAGFlow')}
				>
					<svg
						class="size-4"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						xmlns="http://www.w3.org/2000/svg"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
						></path>
					</svg>
					<div class="hidden md:block md:ml-1 text-xs">{$i18n.t('RAGFlow')}</div>
				</button>

				<!-- Upload Button -->
				<button
					class="px-2 py-1.5 rounded-xl bg-black text-white dark:bg-white dark:text-black transition font-medium text-sm flex items-center disabled:opacity-50"
					disabled={!selectedDataset}
					on:click={() => (showUploader = true)}
				>
					<Plus className="size-3" strokeWidth="2.5" />
					<div class="hidden md:block md:ml-1 text-xs">{$i18n.t('Upload Document')}</div>
				</button>
			</div>
		</div>
	</div>

	<div
		class="py-2 bg-white dark:bg-gray-900 rounded-3xl border border-gray-100 dark:border-gray-850"
	>
		<!-- View Mode Switcher -->
		<div class="flex w-full px-3.5 py-2 border-b border-gray-100 dark:border-gray-850">
			<div class="flex gap-1">
				<button
					class="px-3 py-1.5 rounded-lg text-xs font-medium transition {viewMode === 'grid'
						? 'bg-gray-900 text-white dark:bg-white dark:text-black'
						: 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => setViewMode('grid')}
				>
					Grid
				</button>
				<button
					class="px-3 py-1.5 rounded-lg text-xs font-medium transition {viewMode === 'list'
						? 'bg-gray-900 text-white dark:bg-white dark:text-black'
						: 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700'}"
					on:click={() => setViewMode('list')}
				>
					List
				</button>
			</div>
		</div>

		<!-- Dataset Selector & Search -->
		<div class="flex w-full space-x-2 py-0.5 px-3.5 pb-2 pt-2">
			<div class="flex flex-1 gap-2">
				<!-- Dataset Dropdown -->
				<div class="flex-1">
					<select
						class="w-full rounded-lg bg-transparent text-sm outline-none border border-gray-100 dark:border-gray-850 px-3 py-2"
						on:change={handleDatasetChange}
					>
						{#each datasets as dataset}
							<option value={dataset.id} selected={dataset.id === selectedDataset?.id}>
								{dataset.name} ({dataset.document_num} docs, {dataset.chunk_num} chunks)
								{#if dataset.chunk_progress < 100}
									- {dataset.chunk_progress.toFixed(0)}% chunked
								{:else}
									- Complete
								{/if}
							</option>
						{/each}
					</select>
				</div>

				<!-- Search -->
				<div class="flex flex-1 items-center">
					<div class="self-center ml-1 mr-3">
						<Search className="size-3.5" />
					</div>

					<input
						class="w-full text-sm bg-transparent outline-none"
						placeholder={$i18n.t('Search documents...')}
						bind:value={query}
					/>
				</div>
			</div>
		</div>

		<!-- Dataset Progress Indicators -->
		{#if selectedDataset && (selectedDataset.upload_progress < 100 || selectedDataset.chunk_progress < 100)}
			<div class="px-3.5 pb-2 space-y-2">
				<!-- Upload Progress -->
				<div class="space-y-1">
					<div class="flex justify-between items-center text-xs">
						<span class="text-gray-600 dark:text-gray-400">
							{$i18n.t('Upload Progress')}
						</span>
						<span class="text-gray-500 font-medium">
							{selectedDataset.upload_progress.toFixed(1)}%
						</span>
					</div>
					<div class="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-2">
						<div
							class="bg-blue-600 h-2 rounded-full transition-all duration-300"
							style="width: {selectedDataset.upload_progress}%"
						></div>
					</div>
				</div>

				<!-- Chunk Progress -->
				<div class="space-y-1">
					<div class="flex justify-between items-center text-xs">
						<span class="text-gray-600 dark:text-gray-400">
							{$i18n.t('Chunking Progress')}
						</span>
						<span class="text-gray-500 font-medium">
							{selectedDataset.chunk_progress.toFixed(1)}%
						</span>
					</div>
					<div class="w-full bg-gray-200 dark:bg-gray-800 rounded-full h-2">
						<div
							class="bg-orange-600 h-2 rounded-full transition-all duration-300"
							style="width: {selectedDataset.chunk_progress}%"
						></div>
					</div>
				</div>

				<!-- Stats -->
				<div class="flex items-center gap-4 text-xs text-gray-500 dark:text-gray-400 pt-1">
					<div class="flex items-center gap-1">
						<span>💾</span>
						<span>{selectedDataset.total_tokens.toLocaleString()} tokens</span>
					</div>
					<div class="flex items-center gap-1">
						<span>📄</span>
						<span>{selectedDataset.document_num} documents</span>
					</div>
					<div class="flex items-center gap-1">
						<span>🧩</span>
						<span>{selectedDataset.chunk_num} chunks</span>
					</div>
				</div>
			</div>
		{/if}

		<!-- Documents Display -->
		<div class="px-3.5 pt-2">
			{#if filteredDocuments.length > 0}
				{#if viewMode === 'grid'}
					<!-- Grid View (Responsive) -->
					<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5 3xl:grid-cols-6 gap-3">
						{#each filteredDocuments as document}
							<DocumentCard
								{document}
								on:delete={() => {
									selectedDocument = document;
									showDeleteConfirm = true;
								}}
								on:refresh={loadDocuments}
							/>
						{/each}
					</div>
				{:else if viewMode === 'list'}
					<!-- List View (Table) -->
					<div class="overflow-x-auto">
						<table class="w-full text-sm">
							<thead class="border-b border-gray-200 dark:border-gray-800">
								<tr class="text-left text-gray-600 dark:text-gray-400">
									<th class="px-3 py-2 font-medium">Name</th>
									<th class="px-3 py-2 font-medium text-center">Chunks</th>
									<th class="px-3 py-2 font-medium text-center">Tokens</th>
									<th class="px-3 py-2 font-medium">Upload Date</th>
									<th class="px-3 py-2 font-medium text-center">Size</th>
									<th class="px-3 py-2 font-medium text-center">Status</th>
									<th class="px-3 py-2 font-medium text-center">Actions</th>
								</tr>
							</thead>
							<tbody>
								{#each filteredDocuments as document}
									<tr class="border-b border-gray-100 dark:border-gray-850 hover:bg-gray-50 dark:hover:bg-gray-850 transition">
										<td class="px-3 py-3">
											<div class="font-medium truncate max-w-xs" title={document.name}>
												{document.name}
											</div>
										</td>
										<td class="px-3 py-3 text-center">{document.chunks}</td>
										<td class="px-3 py-3 text-center">{document.tokens.toLocaleString()}</td>
										<td class="px-3 py-3 text-xs text-gray-500">
											{#if document.created_at}
												{new Date(document.created_at).toLocaleDateString()}
											{:else}
												-
											{/if}
										</td>
										<td class="px-3 py-3 text-center text-xs">
											{#if document.size}
												{(document.size / 1024 / 1024).toFixed(2)} MB
											{:else}
												-
											{/if}
										</td>
										<td class="px-3 py-3">
											<div class="flex items-center justify-center">
												<span
													class="px-2 py-1 rounded-md text-xs font-medium {document.parsing_status === 'COMPLETE'
														? 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300'
														: document.parsing_status === 'FAILED'
														? 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300'
														: document.parsing_status === 'CHUNKING'
														? 'bg-orange-100 text-orange-700 dark:bg-orange-900 dark:text-orange-300'
														: document.parsing_status === 'PARSING'
														? 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300'
														: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'}"
												>
													{document.parsing_status}
												</span>
											</div>
										</td>
										<td class="px-3 py-3">
											<div class="flex items-center justify-center">
												<button
													class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition"
													title={$i18n.t('Delete')}
													on:click={() => {
														selectedDocument = document;
														showDeleteConfirm = true;
													}}
												>
													<GarbageBin className="size-4 text-gray-600 dark:text-gray-400" />
												</button>
											</div>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			{:else}
				<div class="flex flex-col items-center justify-center py-12 text-gray-500">
					<div class="text-sm">{$i18n.t('No documents found')}</div>
					{#if selectedDataset}
						<button
							class="mt-4 px-4 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition text-sm"
							on:click={() => (showUploader = true)}
						>
							{$i18n.t('Upload your first document')}
						</button>
					{/if}
				</div>
			{/if}
		</div>
	</div>
{:else}
	<div class="flex justify-center items-center py-12">
		<Spinner className="size-8" />
	</div>
{/if}
