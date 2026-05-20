<script lang="ts">
	/**
	 * FMBUploadTab Component
	 *
	 * Upload Oracle Forms Builder XML files to RAGFlow for processing.
	 * Features:
	 * - Drag-drop file upload
	 * - Upload progress tracking
	 * - Dataset statistics
	 * - Recent uploads list
	 * - Start processing pipeline
	 */

	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { LANGGRAPH_API_BASE_URL } from '$lib/apis/langgraph';

	// API base URL - uses LangGraph server directly
	const API_BASE = `${LANGGRAPH_API_BASE_URL}/api/fmb`;

	// State
	let datasetStats: any = null;
	let recentDocuments: any[] = [];
	let loadingStats = false;
	let loadingDocs = false;

	// Upload state
	let files: FileList | null = null;
	let uploading = false;
	let uploadProgress = 0;
	let uploadResults: any[] = [];
	let dragOver = false;
	let fileInputElement: HTMLInputElement;

	// Processing state
	let selectedDocIds: string[] = [];
	let processing = false;
	let currentJobId: string | null = null;
	let jobStatus: any = null;

	// Fetch dataset statistics
	async function fetchStats() {
		loadingStats = true;
		try {
			const response = await fetch(`${API_BASE}/documents/stats`);
			if (response.ok) {
				const data = await response.json();
				datasetStats = data.stats;
			} else {
				toast.error('Failed to fetch dataset statistics');
			}
		} catch (error) {
			console.error('Error fetching stats:', error);
			toast.error('Failed to connect to FMB API');
		} finally {
			loadingStats = false;
		}
	}

	// Fetch recent documents
	async function fetchDocuments() {
		loadingDocs = true;
		try {
			const response = await fetch(`${API_BASE}/documents?page=1&page_size=10`);
			if (response.ok) {
				const data = await response.json();
				recentDocuments = data.documents || [];
			}
		} catch (error) {
			console.error('Error fetching documents:', error);
		} finally {
			loadingDocs = false;
		}
	}

	// Drag and drop handlers
	const handleDragOver = (e: DragEvent) => {
		e.preventDefault();
		dragOver = true;
	};

	const handleDragLeave = (e: DragEvent) => {
		e.preventDefault();
		dragOver = false;
	};

	const handleDrop = (e: DragEvent) => {
		e.preventDefault();
		dragOver = false;

		if (e.dataTransfer?.files) {
			// Filter to only XML files
			const xmlFiles = Array.from(e.dataTransfer.files).filter(
				(f) => f.name.toLowerCase().endsWith('.xml') || f.name.toLowerCase().endsWith('.fmb')
			);

			if (xmlFiles.length !== e.dataTransfer.files.length) {
				toast.warning('Only XML and FMB files are accepted');
			}

			if (xmlFiles.length > 0) {
				const dt = new DataTransfer();
				xmlFiles.forEach((f) => dt.items.add(f));
				files = dt.files;
			}
		}
	};

	const handleFileInput = (e: Event) => {
		const target = e.target as HTMLInputElement;
		if (target.files) {
			// Filter to only XML files
			const xmlFiles = Array.from(target.files).filter(
				(f) => f.name.toLowerCase().endsWith('.xml') || f.name.toLowerCase().endsWith('.fmb')
			);

			if (xmlFiles.length > 0) {
				const dt = new DataTransfer();
				xmlFiles.forEach((f) => dt.items.add(f));
				files = dt.files;
			} else {
				toast.warning('Please select XML or FMB files');
			}
		}
	};

	const removeFile = (index: number) => {
		if (!files) return;

		const dt = new DataTransfer();
		for (let i = 0; i < files.length; i++) {
			if (i !== index) {
				dt.items.add(files[i]);
			}
		}
		files = dt.files;

		if (fileInputElement) {
			fileInputElement.files = files;
		}
	};

	// Upload files
	async function handleUpload() {
		if (!files || files.length === 0) {
			toast.error('Please select files to upload');
			return;
		}

		uploading = true;
		uploadProgress = 0;
		uploadResults = [];

		try {
			const formData = new FormData();
			for (let i = 0; i < files.length; i++) {
				formData.append('files', files[i]);
			}

			const response = await fetch(`${API_BASE}/upload`, {
				method: 'POST',
				body: formData
			});

			if (response.ok) {
				const result = await response.json();
				uploadResults = result.documents || [];

				if (result.uploaded > 0) {
					toast.success(`Uploaded ${result.uploaded} file(s) successfully`);
				}
				if (result.failed > 0) {
					toast.warning(`${result.failed} file(s) failed to upload`);
				}

				// Refresh data
				await fetchStats();
				await fetchDocuments();

				// Clear files
				files = null;
				if (fileInputElement) {
					fileInputElement.value = '';
				}
			} else {
				const error = await response.json();
				toast.error(`Upload failed: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error uploading files:', error);
			toast.error('Failed to upload files');
		} finally {
			uploading = false;
			uploadProgress = 100;
		}
	}

	// Toggle document selection
	function toggleDocSelection(docId: string) {
		if (selectedDocIds.includes(docId)) {
			selectedDocIds = selectedDocIds.filter((id) => id !== docId);
		} else {
			selectedDocIds = [...selectedDocIds, docId];
		}
	}

	// Select all documents
	function selectAllDocs() {
		if (selectedDocIds.length === recentDocuments.length) {
			selectedDocIds = [];
		} else {
			selectedDocIds = recentDocuments.map((d) => d.id);
		}
	}

	// Start processing pipeline
	async function startProcessing() {
		if (selectedDocIds.length === 0) {
			toast.error('Please select documents to process');
			return;
		}

		processing = true;
		try {
			const response = await fetch(`${API_BASE}/process`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					document_ids: selectedDocIds,
					options: {}
				})
			});

			if (response.ok) {
				const result = await response.json();
				currentJobId = result.job_id;
				toast.success(`Processing started: ${result.total_documents} documents`);

				// Start polling for status
				pollJobStatus();
			} else {
				const error = await response.json();
				toast.error(`Failed to start processing: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error starting processing:', error);
			toast.error('Failed to start processing');
		} finally {
			processing = false;
		}
	}

	// Poll job status
	async function pollJobStatus() {
		if (!currentJobId) return;

		try {
			const response = await fetch(`${API_BASE}/status/${currentJobId}`);
			if (response.ok) {
				jobStatus = await response.json();

				if (jobStatus.status === 'running' || jobStatus.status === 'pending') {
					// Continue polling
					setTimeout(pollJobStatus, 2000);
				} else if (jobStatus.status === 'completed') {
					toast.success(
						`Processing completed: ${jobStatus.templates_extracted} templates extracted`
					);
				} else if (jobStatus.status === 'failed') {
					toast.error('Processing failed');
				}
			}
		} catch (error) {
			console.error('Error polling job status:', error);
		}
	}

	// Format bytes
	const formatBytes = (bytes: number) => {
		if (bytes === 0) return '0 B';
		const k = 1024;
		const sizes = ['B', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
	};

	// Format timestamp
	const formatTime = (timestamp: number) => {
		if (!timestamp) return '-';
		const date = new Date(timestamp);
		return date.toLocaleString('vi-VN');
	};

	onMount(() => {
		fetchStats();
		fetchDocuments();
	});
</script>

<div class="fmb-upload-tab p-4 space-y-6">
	<!-- Header -->
	<div class="flex items-center justify-between">
		<div>
			<h2 class="text-xl font-bold text-gray-900 dark:text-white">FMB XML Upload</h2>
			<p class="text-sm text-gray-600 dark:text-gray-400">
				Upload Oracle Forms Builder XML files for SQL extraction
			</p>
		</div>
		<button
			on:click={() => {
				fetchStats();
				fetchDocuments();
			}}
			disabled={loadingStats || loadingDocs}
			class="px-3 py-2 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition-colors text-sm flex items-center gap-2"
		>
			{#if loadingStats || loadingDocs}
				<span class="animate-spin">⏳</span>
			{:else}
				🔄
			{/if}
			Refresh
		</button>
	</div>

	<!-- Stats Cards -->
	<div class="grid grid-cols-1 md:grid-cols-4 gap-4">
		<div
			class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700"
		>
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Total Documents</span>
				<span class="text-2xl">📄</span>
			</div>
			<div class="text-2xl font-bold text-gray-900 dark:text-white mt-2">
				{loadingStats ? '...' : datasetStats?.total || 0}
			</div>
		</div>

		<div
			class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700"
		>
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Total Size</span>
				<span class="text-2xl">💾</span>
			</div>
			<div class="text-2xl font-bold text-blue-600 dark:text-blue-400 mt-2">
				{loadingStats ? '...' : formatBytes(datasetStats?.total_size || 0)}
			</div>
		</div>

		<div
			class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700"
		>
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Chunks</span>
				<span class="text-2xl">📊</span>
			</div>
			<div class="text-2xl font-bold text-green-600 dark:text-green-400 mt-2">
				{loadingStats ? '...' : datasetStats?.total_chunks || 0}
			</div>
		</div>

		<div
			class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700"
		>
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Status</span>
				<span class="text-2xl">🔄</span>
			</div>
			<div class="text-lg font-bold text-purple-600 dark:text-purple-400 mt-2">
				{#if loadingStats}
					...
				{:else if datasetStats?.by_status}
					{#each Object.entries(datasetStats.by_status) as [status, count]}
						<span class="text-xs mr-2">{status}: {count}</span>
					{/each}
				{:else}
					-
				{/if}
			</div>
		</div>
	</div>

	<!-- Upload Zone -->
	<div
		class="bg-white dark:bg-gray-800 rounded-lg shadow p-6 border border-gray-200 dark:border-gray-700"
	>
		<h3 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">Upload XML Files</h3>

		<!-- Drop Zone -->
		<div
			class="border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer {dragOver
				? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
				: 'border-gray-300 dark:border-gray-600 hover:border-gray-400 dark:hover:border-gray-500'}"
			on:dragover={handleDragOver}
			on:dragleave={handleDragLeave}
			on:drop={handleDrop}
			on:click={() => fileInputElement?.click()}
			on:keydown={(e) => e.key === 'Enter' && fileInputElement?.click()}
			role="button"
			tabindex="0"
		>
			<div class="flex flex-col items-center gap-3">
				<svg class="w-12 h-12 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
					/>
				</svg>

				<div class="text-gray-600 dark:text-gray-400">
					<span class="font-medium">Drag and drop FMB/XML files here</span>
					<br />
					<span class="text-sm">or click to browse</span>
				</div>

				<input
					bind:this={fileInputElement}
					type="file"
					multiple
					accept=".xml,.fmb"
					class="hidden"
					on:change={handleFileInput}
					disabled={uploading}
				/>

				<div class="text-xs text-gray-500 dark:text-gray-500">
					Accepts: .xml, .fmb files (Oracle Forms Builder exports)
				</div>
			</div>
		</div>

		<!-- Selected Files -->
		{#if files && files.length > 0}
			<div class="mt-4 space-y-2">
				<div class="text-sm font-medium text-gray-700 dark:text-gray-300">
					Selected Files ({files.length})
				</div>

				<div class="max-h-48 overflow-y-auto space-y-2">
					{#each Array.from(files) as file, index}
						<div
							class="flex items-center justify-between p-3 rounded-lg bg-gray-50 dark:bg-gray-700/50"
						>
							<div class="flex items-center gap-3 min-w-0">
								<span class="text-xl">📄</span>
								<div class="min-w-0">
									<div class="text-sm font-medium text-gray-900 dark:text-white truncate">
										{file.name}
									</div>
									<div class="text-xs text-gray-500">
										{formatBytes(file.size)}
									</div>
								</div>
							</div>

							<button
								class="p-1.5 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
								disabled={uploading}
								on:click|stopPropagation={() => removeFile(index)}
							>
								<svg class="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
								</svg>
							</button>
						</div>
					{/each}
				</div>

				<button
					on:click={handleUpload}
					disabled={uploading}
					class="w-full px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors flex items-center justify-center gap-2"
				>
					{#if uploading}
						<span class="animate-spin">⏳</span>
						Uploading...
					{:else}
						📤 Upload {files.length} File(s)
					{/if}
				</button>
			</div>
		{/if}

		<!-- Upload Results -->
		{#if uploadResults.length > 0}
			<div class="mt-4 p-4 rounded-lg bg-gray-50 dark:bg-gray-700/50">
				<div class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Upload Results</div>
				<div class="space-y-1">
					{#each uploadResults as result}
						<div class="flex items-center gap-2 text-sm">
							{#if result.success}
								<span class="text-green-500">✓</span>
							{:else}
								<span class="text-red-500">✗</span>
							{/if}
							<span class="text-gray-700 dark:text-gray-300">{result.filename}</span>
							{#if result.error}
								<span class="text-red-500 text-xs">({result.error})</span>
							{/if}
						</div>
					{/each}
				</div>
			</div>
		{/if}
	</div>

	<!-- Recent Documents -->
	<div
		class="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden border border-gray-200 dark:border-gray-700"
	>
		<div class="p-4 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
			<h3 class="text-lg font-semibold text-gray-900 dark:text-white">Recent Documents</h3>

			<div class="flex items-center gap-2">
				{#if selectedDocIds.length > 0}
					<span class="text-sm text-gray-600 dark:text-gray-400">
						{selectedDocIds.length} selected
					</span>
					<button
						on:click={startProcessing}
						disabled={processing}
						class="px-3 py-1.5 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white text-sm font-medium rounded-lg transition-colors flex items-center gap-1"
					>
						{#if processing}
							<span class="animate-spin">⏳</span>
						{:else}
							⚡
						{/if}
						Process Selected
					</button>
				{/if}
			</div>
		</div>

		{#if loadingDocs}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				<span class="animate-spin inline-block">⏳</span> Loading documents...
			</div>
		{:else if recentDocuments.length === 0}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				No documents found. Upload some XML files to get started.
			</div>
		{:else}
			<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
				<thead class="bg-gray-50 dark:bg-gray-900">
					<tr>
						<th class="px-4 py-3 text-left">
							<input
								type="checkbox"
								checked={selectedDocIds.length === recentDocuments.length && recentDocuments.length > 0}
								on:change={selectAllDocs}
								class="rounded border-gray-300 dark:border-gray-600"
							/>
						</th>
						<th
							class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase"
							>Name</th
						>
						<th
							class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase"
							>Status</th
						>
						<th
							class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase"
							>Size</th
						>
						<th
							class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase"
							>Chunks</th
						>
						<th
							class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase"
							>Created</th
						>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
					{#each recentDocuments as doc}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
							<td class="px-4 py-3">
								<input
									type="checkbox"
									checked={selectedDocIds.includes(doc.id)}
									on:change={() => toggleDocSelection(doc.id)}
									class="rounded border-gray-300 dark:border-gray-600"
								/>
							</td>
							<td class="px-4 py-3">
								<div class="text-sm font-medium text-gray-900 dark:text-white truncate max-w-xs" title={doc.name}>
									{doc.name}
								</div>
							</td>
							<td class="px-4 py-3">
								<span
									class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium
									{doc.status === 'SUCCESS'
										? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
										: doc.status === 'RUNNING'
											? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400'
											: doc.status === 'FAILED'
												? 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400'
												: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-400'}"
								>
									{doc.status || 'PENDING'}
								</span>
							</td>
							<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
								{formatBytes(doc.size || 0)}
							</td>
							<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
								{doc.chunk_count || 0}
							</td>
							<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
								{formatTime(doc.created_at)}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		{/if}
	</div>

	<!-- Job Status -->
	{#if jobStatus}
		<div
			class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700"
		>
			<h3 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">Processing Status</h3>

			<div class="space-y-3">
				<div class="flex items-center justify-between">
					<span class="text-gray-600 dark:text-gray-400">Job ID:</span>
					<span class="font-mono text-sm text-gray-900 dark:text-white"
						>{jobStatus.job_id?.substring(0, 8)}...</span
					>
				</div>

				<div class="flex items-center justify-between">
					<span class="text-gray-600 dark:text-gray-400">Status:</span>
					<span
						class="font-medium {jobStatus.status === 'completed'
							? 'text-green-600'
							: jobStatus.status === 'running'
								? 'text-yellow-600'
								: jobStatus.status === 'failed'
									? 'text-red-600'
									: 'text-gray-600'}"
					>
						{jobStatus.status}
					</span>
				</div>

				<div class="flex items-center justify-between">
					<span class="text-gray-600 dark:text-gray-400">Stage:</span>
					<span class="text-gray-900 dark:text-white">{jobStatus.current_stage}</span>
				</div>

				<div class="flex items-center justify-between">
					<span class="text-gray-600 dark:text-gray-400">Progress:</span>
					<span class="text-gray-900 dark:text-white"
						>{jobStatus.processed_documents}/{jobStatus.total_documents} documents</span
					>
				</div>

				<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
					<div
						class="bg-blue-600 h-2 rounded-full transition-all duration-300"
						style="width: {jobStatus.progress}%"
					></div>
				</div>

				<div class="flex items-center justify-between">
					<span class="text-gray-600 dark:text-gray-400">Templates Extracted:</span>
					<span class="text-green-600 font-bold">{jobStatus.templates_extracted}</span>
				</div>

				{#if jobStatus.errors && jobStatus.errors.length > 0}
					<div class="mt-2 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
						<div class="text-sm font-medium text-red-800 dark:text-red-400 mb-1">Errors:</div>
						{#each jobStatus.errors as error}
							<div class="text-xs text-red-600 dark:text-red-400">{error}</div>
						{/each}
					</div>
				{/if}
			</div>
		</div>
	{/if}
</div>
