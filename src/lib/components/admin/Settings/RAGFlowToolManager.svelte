<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { createGrid } from 'ag-grid-community';
	import type { GridOptions } from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';
	import { toast } from 'svelte-sonner';

	// Get token from localStorage for API authentication
	const getAuthToken = (): string => {
		if (typeof localStorage !== 'undefined') {
			return localStorage.getItem('token') || '';
		}
		return '';
	};

	// Helper function to create headers with auth
	const getAuthHeaders = (contentType: string = 'application/json'): HeadersInit => {
		const headers: HeadersInit = {
			Accept: 'application/json',
			Authorization: `Bearer ${getAuthToken()}`
		};
		if (contentType) {
			headers['Content-Type'] = contentType;
		}
		return headers;
	};

	// Active tab state
	let activeTab: 'sys' | 'users' | 'files' = 'sys';

	// Dark mode detection
	let darkMode = false;
	if (typeof window !== 'undefined') {
		darkMode = document.documentElement.classList.contains('dark');
		const observer = new MutationObserver(() => {
			darkMode = document.documentElement.classList.contains('dark');
		});
		observer.observe(document.documentElement, {
			attributes: true,
			attributeFilter: ['class']
		});
	}

	// Master Grid (Users)
	let masterGridContainer: HTMLDivElement;
	let masterGridApi: any = null;

	// Data
	let users: any[] = [];
	let selectedUser: any = null;
	let userDatasets: any[] = [];
	let allDatasets: any[] = [];

	// Loading states
	let loadingUsers = false;
	let loadingDatasets = false;
	let testingConnection = false;

	// Auto-test results
	let connectionStatus: 'success' | 'failed' | 'testing' | null = null;
	let lastTestTime: Date | null = null;

	// Files tab state
	let filesGridContainer: HTMLDivElement;
	let filesGridApi: any = null;
	let allFiles: any[] = [];
	let loadingFiles = false;
	let uploadingFile = false;
	let selectedDatasetId = '';

	// Initialize Master Grid (Users)
	function initializeMasterGrid() {
		if (!masterGridContainer || !users || users.length === 0) return;

		const columnDefs = [
			{
				field: 'id',
				headerName: '#',
				width: 70,
				pinned: 'left',
				cellClass: 'font-medium text-gray-500'
			},
			{
				field: 'name',
				headerName: 'Name',
				flex: 2,
				sortable: true,
				filter: true
			},
			{
				field: 'email',
				headerName: 'Email',
				flex: 2,
				sortable: true,
				filter: true
			},
			{
				field: 'role',
				headerName: 'Role',
				width: 100,
				cellRenderer: (params) => {
					const role = params.value;
					const colors = {
						admin: 'bg-purple-100 text-purple-800 dark:bg-purple-900/20 dark:text-purple-400',
						user: 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400'
					};
					return `<span class="px-2 py-1 text-xs rounded ${colors[role] || colors.user}">${role}</span>`;
				}
			},
			{
				field: 'ragflow_status',
				headerName: 'RAGFlow Status',
				width: 150,
				cellRenderer: (params) => {
					const status = params.value;
					const colors = {
						active: 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400',
						no_account:
							'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400',
						error: 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400'
					};
					const labels = {
						active: 'Active',
						no_account: 'No Account',
						error: 'Error'
					};
					return `<span class="px-2 py-1 text-xs rounded ${colors[status] || colors.no_account}">${labels[status] || status}</span>`;
				}
			},
			{
				field: 'dataset_count',
				headerName: 'Datasets',
				width: 100,
				cellClass: 'text-center'
			},
			{
				headerName: 'Actions',
				width: 180,
				cellRenderer: (params) => {
					const hasAccount = params.data.ragflow_status === 'active';
					if (hasAccount) {
						return `<button class="px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700">View Datasets</button>`;
					} else {
						return `<button class="px-2 py-1 text-xs bg-green-600 text-white rounded hover:bg-green-700">Create Account</button>`;
					}
				},
				onCellClicked: (params) => {
					if (params.data.ragflow_status === 'active') {
						selectUser(params.data);
					} else {
						createRAGFlowAccount(params.data);
					}
				}
			}
		];

		const gridOptions: GridOptions = {
			columnDefs: columnDefs,
			rowData: users,
			defaultColDef: {
				sortable: true,
				filter: true,
				resizable: true
			},
			enableCellTextSelection: true,
			ensureDomOrder: true,
			animateRows: true,
			pagination: true,
			paginationPageSize: 10,
			paginationPageSizeSelector: [10, 20, 50],
			domLayout: 'autoHeight',
			onRowClicked: (event) => {
				if (event.data.ragflow_status === 'active') {
					selectUser(event.data);
				}
			}
		};

		if (masterGridApi) {
			masterGridApi.destroy();
		}

		masterGridApi = createGrid(masterGridContainer, gridOptions);
	}

	// Load users from Open WebUI
	async function loadUsers() {
		loadingUsers = true;
		try {
			const response = await fetch('/api/v1/users/', {
				method: 'GET',
				headers: {
					'Content-Type': 'application/json'
				}
			});

			if (!response.ok) {
				throw new Error('Failed to load users');
			}

			const data = await response.json();

			// Transform users and check RAGFlow status
			users = data.users.map((user, idx) => ({
				id: idx + 1,
				user_id: user.id,
				name: user.name,
				email: user.email,
				role: user.role,
				ragflow_status: 'no_account', // Will be checked by auto-test
				dataset_count: 0
			}));

			// Auto-test RAGFlow connection for all users
			await autoTestRAGFlowConnection();

			setTimeout(() => initializeMasterGrid(), 100);
		} catch (error) {
			console.error('Failed to load users:', error);
			toast.error('❌ Failed to load users');
		} finally {
			loadingUsers = false;
		}
	}

	// Auto-test RAGFlow connection
	async function autoTestRAGFlowConnection() {
		testingConnection = true;
		connectionStatus = 'testing';

		try {
			// Test health endpoint
			const response = await fetch('/api/v1/ragflow/health', {
				method: 'GET',
				headers: getAuthHeaders()
			});
			const result = await response.json();

			if (result.status === 'healthy') {
				connectionStatus = 'success';
				toast.success('✅ RAGFlow connection OK');

				// Check each user's RAGFlow account
				for (const user of users) {
					await checkUserRAGFlowAccount(user);
				}
			} else {
				connectionStatus = 'failed';
				toast.error('❌ RAGFlow connection failed');
			}

			lastTestTime = new Date();
		} catch (error) {
			console.error('RAGFlow connection test failed:', error);
			connectionStatus = 'failed';
			toast.error('❌ RAGFlow connection error');
		} finally {
			testingConnection = false;
		}
	}

	// Load all RAGFlow datasets
	async function loadAllDatasets() {
		loadingDatasets = true;
		try {
			const response = await fetch('/api/v1/ragflow/datasets', {
				method: 'GET',
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error('Failed to load datasets');
			}

			allDatasets = await response.json();
			toast.success(`Loaded ${allDatasets.length} datasets`);
		} catch (error) {
			console.error('Failed to load datasets:', error);
			toast.error('Failed to load datasets');
			allDatasets = [];
		} finally {
			loadingDatasets = false;
		}
	}

	// Check if user has RAGFlow account
	async function checkUserRAGFlowAccount(user: any) {
		try {
			// Try to list datasets for this user
			// In real implementation, you would have user-specific API keys or identifiers
			const response = await fetch('/api/v1/ragflow/datasets', {
				method: 'GET',
				headers: getAuthHeaders()
			});
			if (response.ok) {
				const data = await response.json();
				// Filter datasets by user (assuming dataset naming convention or metadata)
				const userDatasets = data.filter((ds) => ds.name.startsWith(`user_${user.user_id}_`));

				user.ragflow_status = userDatasets.length > 0 ? 'active' : 'no_account';
				user.dataset_count = userDatasets.length;
			}
		} catch (error) {
			user.ragflow_status = 'error';
			user.dataset_count = 0;
		}
	}

	// Select user and load their datasets
	async function selectUser(user: any) {
		selectedUser = user;
		loadingDatasets = true;

		try {
			const response = await fetch('/api/v1/ragflow/datasets', {
				method: 'GET',
				headers: getAuthHeaders()
			});
			const datasets = await response.json();

			// Filter datasets for this user (keep full dataset object with all properties)
			userDatasets = datasets.filter((ds) => ds.name.startsWith(`user_${user.user_id}_`));

			toast.success(`📊 Loaded ${userDatasets.length} datasets for ${user.name}`);
		} catch (error) {
			console.error('Failed to load datasets:', error);
			toast.error('❌ Failed to load datasets');
			userDatasets = [];
		} finally {
			loadingDatasets = false;
		}
	}

	// Create RAGFlow account for user
	async function createRAGFlowAccount(user: any) {
		try {
			// Create default dataset for user
			const datasetName = `user_${user.user_id}_default`;
			const response = await fetch('/api/v1/ragflow/tool/execute', {
				method: 'POST',
				headers: getAuthHeaders(),
				body: JSON.stringify({
					tool_name: 'ragflow_create_dataset',
					parameters: {
						name: datasetName,
						description: `Default RAGFlow dataset for ${user.name}`,
						language: 'English',
						embedding_model: 'BAAI/bge-large-zh-v1.5',
						permission: 'me',
						chunk_method: 'naive'
					}
				})
			});

			if (!response.ok) {
				throw new Error('Failed to create RAGFlow dataset');
			}

			const result = await response.json();

			if (result.success) {
				toast.success(`✅ Created RAGFlow account for ${user.name}`);
				user.ragflow_status = 'active';
				user.dataset_count = 1;

				// Refresh master grid
				if (masterGridApi) {
					masterGridApi.setGridOption('rowData', users);
				}

				// Auto-select user to show their new dataset
				await selectUser(user);
			} else {
				throw new Error(result.error || 'Unknown error');
			}
		} catch (error) {
			console.error('Failed to create RAGFlow account:', error);
			toast.error(`❌ Failed to create account: ${error.message}`);
		}
	}

	// Manual re-test connection
	async function retestConnection() {
		await autoTestRAGFlowConnection();
		if (masterGridApi) {
			masterGridApi.setGridOption('rowData', users);
		}
	}

	// Files tab functions
	async function loadAllFiles() {
		loadingFiles = true;
		try {
			// Load all documents from all datasets
			const response = await fetch('/api/v1/ragflow/datasets', {
				method: 'GET',
				headers: getAuthHeaders()
			});
			if (!response.ok) {
				throw new Error('Failed to load datasets');
			}

			const datasets = await response.json();

			// For each dataset, get its documents
			const filesPromises = datasets.map(async (dataset: any) => {
				try {
					const docsResponse = await fetch(`/api/v1/ragflow/datasets/${dataset.id}/documents`, {
						method: 'GET',
						headers: getAuthHeaders()
					});
					if (docsResponse.ok) {
						const docs = await docsResponse.json();
						return docs.map((doc: any) => ({
							...doc,
							dataset_name: dataset.name,
							dataset_id: dataset.id
						}));
					}
					return [];
				} catch (error) {
					console.error(`Failed to load docs for dataset ${dataset.id}:`, error);
					return [];
				}
			});

			const filesArrays = await Promise.all(filesPromises);
			allFiles = filesArrays.flat();

			toast.success(`✅ Loaded ${allFiles.length} files from ${datasets.length} datasets`);
			setTimeout(() => initializeFilesGrid(), 100);
		} catch (error) {
			console.error('Failed to load files:', error);
			toast.error('❌ Failed to load files');
			allFiles = [];
		} finally {
			loadingFiles = false;
		}
	}

	function initializeFilesGrid() {
		if (!filesGridContainer || !allFiles || allFiles.length === 0) return;

		const columnDefs = [
			{
				field: 'id',
				headerName: '#',
				width: 70,
				valueGetter: (params: any) => params.node.rowIndex + 1,
				cellClass: 'font-medium text-gray-500'
			},
			{
				field: 'name',
				headerName: 'File Name',
				flex: 2,
				sortable: true,
				filter: true
			},
			{
				field: 'dataset_name',
				headerName: 'Dataset',
				flex: 1,
				sortable: true,
				filter: true
			},
			{
				field: 'size',
				headerName: 'Size',
				width: 100,
				valueFormatter: (params: any) => {
					const bytes = params.value;
					if (!bytes) return '-';
					if (bytes < 1024) return `${bytes} B`;
					if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
					return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
				}
			},
			{
				field: 'chunk_count',
				headerName: 'Chunks',
				width: 100,
				cellClass: 'text-center'
			},
			{
				field: 'parsing_status',
				headerName: 'Status',
				width: 120,
				cellRenderer: (params: any) => {
					const status = params.value || 'PENDING';
					const colors: Record<string, string> = {
						COMPLETE: 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400',
						PENDING: 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400',
						PARSING: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400',
						FAILED: 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400'
					};
					return `<span class="px-2 py-1 text-xs rounded ${colors[status] || colors.PENDING}">${status}</span>`;
				}
			},
			{
				field: 'upload_date',
				headerName: 'Upload Date',
				width: 150,
				valueFormatter: (params: any) => {
					if (!params.value) return '-';
					return new Date(params.value).toLocaleString();
				}
			}
		];

		const gridOptions: GridOptions = {
			columnDefs: columnDefs,
			rowData: allFiles,
			defaultColDef: {
				sortable: true,
				filter: true,
				resizable: true
			},
			enableCellTextSelection: true,
			ensureDomOrder: true,
			animateRows: true,
			pagination: true,
			paginationPageSize: 20,
			paginationPageSizeSelector: [10, 20, 50, 100],
			domLayout: 'autoHeight'
		};

		if (filesGridApi) {
			filesGridApi.destroy();
		}

		filesGridApi = createGrid(filesGridContainer, gridOptions);
	}

	async function handleFileUpload(event: Event) {
		const input = event.target as HTMLInputElement;
		const file = input.files?.[0];

		if (!file) return;
		if (!selectedDatasetId) {
			toast.error('❌ Please select a dataset first');
			return;
		}

		uploadingFile = true;
		try {
			const formData = new FormData();
			formData.append('file', file);
			formData.append('dataset_id', selectedDatasetId);

			const response = await fetch('/api/v1/ragflow/upload', {
				method: 'POST',
				headers: {
					Authorization: `Bearer ${getAuthToken()}`
					// Note: Don't set Content-Type for FormData - browser sets it with boundary
				},
				body: formData
			});

			if (!response.ok) {
				throw new Error('Upload failed');
			}

			toast.success(`✅ Uploaded ${file.name} successfully`);
			await loadAllFiles();
		} catch (error) {
			console.error('Upload failed:', error);
			toast.error('❌ Upload failed');
		} finally {
			uploadingFile = false;
			input.value = '';
		}
	}

	onMount(() => {
		loadUsers();
		loadAllDatasets();
	});
</script>

<div class="space-y-4">
	<!-- Connection Status Banner -->
	<div
		class="p-3 rounded-lg border {connectionStatus === 'success'
			? 'bg-green-50 border-green-200 dark:bg-green-900/20 dark:border-green-800'
			: connectionStatus === 'failed'
				? 'bg-red-50 border-red-200 dark:bg-red-900/20 dark:border-red-800'
				: 'bg-yellow-50 border-yellow-200 dark:bg-yellow-900/20 dark:border-yellow-800'}"
	>
		<div class="flex items-center justify-between">
			<div class="flex items-center gap-2">
				{#if testingConnection}
					<div class="animate-spin rounded-full h-4 w-4 border-2 border-gray-500 border-t-transparent"></div>
					<span class="text-sm">Testing RAGFlow connection...</span>
				{:else if connectionStatus === 'success'}
					<svg class="w-4 h-4 text-green-600" fill="currentColor" viewBox="0 0 20 20">
						<path
							fill-rule="evenodd"
							d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
							clip-rule="evenodd"
						/>
					</svg>
					<span class="text-sm text-green-800 dark:text-green-400"
						>RAGFlow connected successfully</span
					>
				{:else if connectionStatus === 'failed'}
					<svg class="w-4 h-4 text-red-600" fill="currentColor" viewBox="0 0 20 20">
						<path
							fill-rule="evenodd"
							d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
							clip-rule="evenodd"
						/>
					</svg>
					<span class="text-sm text-red-800 dark:text-red-400">RAGFlow connection failed</span>
				{/if}

				{#if lastTestTime}
					<span class="text-xs text-gray-500">
						(Last tested: {lastTestTime.toLocaleTimeString()})
					</span>
				{/if}
			</div>

			<button
				on:click={retestConnection}
				disabled={testingConnection}
				class="px-3 py-1 text-xs bg-gray-600 hover:bg-gray-700 text-white rounded disabled:opacity-50"
			>
				🔄 Re-test
			</button>
		</div>
	</div>

	<!-- Tab Navigation -->
	<div class="flex gap-2 border-b border-gray-200 dark:border-gray-700">
		<button
			on:click={() => (activeTab = 'sys')}
			class="px-4 py-2 text-sm font-medium transition-colors {activeTab === 'sys'
				? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-600 dark:border-blue-400'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'}"
		>
			🌐 Sys RAG
		</button>
		<button
			on:click={() => (activeTab = 'users')}
			class="px-4 py-2 text-sm font-medium transition-colors {activeTab === 'users'
				? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-600 dark:border-blue-400'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'}"
		>
			👥 Users RAG
		</button>
		<button
			on:click={() => (activeTab = 'files')}
			class="px-4 py-2 text-sm font-medium transition-colors {activeTab === 'files'
				? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-600 dark:border-blue-400'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'}"
		>
			📁 Files
		</button>
	</div>

	<!-- Tab Content: Sys RAG -->
	{#if activeTab === 'sys'}
		<div>
			<div class="flex items-center justify-between mb-2">
				<h3 class="text-sm font-medium">System RAGFlow Datasets</h3>
			<button
				on:click={loadAllDatasets}
				class="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded"
			>
				🔄 Refresh
			</button>
		</div>

		{#if loadingDatasets}
			<div class="flex items-center justify-center p-8">
				<div class="animate-spin rounded-full h-8 w-8 border-2 border-gray-500 border-t-transparent"></div>
				<span class="ml-3 text-sm">Loading datasets...</span>
			</div>
		{:else if allDatasets.length === 0}
			<div class="p-8 text-center bg-gray-50 dark:bg-gray-850 rounded-lg">
				<p class="text-sm text-gray-500">No datasets found in RAGFlow.</p>
			</div>
		{:else}
			<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
				{#each allDatasets as dataset}
					<div
						class="p-3 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-blue-400 dark:hover:border-blue-600 transition-colors"
					>
						<div class="flex items-start justify-between mb-2">
							<h4 class="text-sm font-medium text-gray-900 dark:text-gray-100 line-clamp-1">
								{dataset.name}
							</h4>
							<span
								class="px-2 py-0.5 text-xs rounded {dataset.chunk_count > 0
									? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400'
									: 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400'}"
							>
								{dataset.chunk_count} chunks
							</span>
						</div>

						<p class="text-xs text-gray-500 dark:text-gray-400 mb-2 line-clamp-2">
							{dataset.description || 'No description'}
						</p>

						<div class="flex items-center justify-between text-xs">
							<span class="text-gray-500">
								{dataset.document_count} docs
							</span>
							<a
								href="http://192.168.1.245:19080/knowledge/{dataset.id}"
								target="_blank"
								class="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300"
							>
								Open in RAGFlow ↗
							</a>
						</div>
					</div>
				{/each}
			</div>
		{/if}
		</div>
	{/if}

	<!-- Tab Content: Users RAG -->
	{#if activeTab === 'users'}
		<!-- Master Grid: Users -->
		<div>
		<div class="flex items-center justify-between mb-2">
			<h3 class="text-sm font-medium">User Management</h3>
			<span class="text-xs text-gray-500">{users.length} users total</span>
		</div>

		{#if loadingUsers}
			<div class="flex items-center justify-center p-8">
				<div class="animate-spin rounded-full h-8 w-8 border-2 border-gray-500 border-t-transparent"></div>
				<span class="ml-3 text-sm">Loading users...</span>
			</div>
		{:else}
			<div
				bind:this={masterGridContainer}
				class="{darkMode ? 'ag-theme-quartz-dark' : 'ag-theme-quartz'}"
				style="width: 100%; height: 400px;"
			/>
		{/if}
	</div>

	<!-- Detail Grid: RAGFlow Datasets (per user) -->
	{#if selectedUser}
		<div>
			<div class="flex items-center justify-between mb-2">
				<h3 class="text-sm font-medium">
					RAGFlow Datasets for <span class="text-blue-600">{selectedUser.name}</span>
				</h3>
				<button
					on:click={() => {
						selectedUser = null;
						userDatasets = [];
					}}
					class="text-xs text-gray-500 hover:text-gray-700"
				>
					✕ Close
				</button>
			</div>

			{#if loadingDatasets}
				<div class="flex items-center justify-center p-8">
					<div class="animate-spin rounded-full h-8 w-8 border-2 border-gray-500 border-t-transparent"></div>
					<span class="ml-3 text-sm">Loading datasets...</span>
				</div>
			{:else if userDatasets.length === 0}
				<div class="p-8 text-center bg-gray-50 dark:bg-gray-850 rounded-lg">
					<p class="text-sm text-gray-500 mb-4">No datasets found for this user.</p>
					<button
						on:click={() => createRAGFlowAccount(selectedUser)}
						class="px-4 py-2 text-sm bg-green-600 hover:bg-green-700 text-white rounded"
					>
						➕ Create First Dataset
					</button>
				</div>
			{:else}
				<!-- Card Grid for User's Datasets (same style as Sys RAG) -->
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
					{#each userDatasets as dataset}
						<div
							class="p-3 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg hover:border-blue-400 dark:hover:border-blue-600 transition-colors"
						>
							<div class="flex items-start justify-between mb-2">
								<h4 class="text-sm font-medium text-gray-900 dark:text-gray-100 line-clamp-1">
									{dataset.name}
								</h4>
								<span
									class="px-2 py-0.5 text-xs rounded {dataset.chunk_count > 0
										? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400'
										: 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400'}"
								>
									{dataset.chunk_count || 0} chunks
								</span>
							</div>

							<p class="text-xs text-gray-500 dark:text-gray-400 mb-2 line-clamp-2">
								{dataset.description || 'No description'}
							</p>

							<div class="flex items-center justify-between text-xs">
								<span class="text-gray-500">
									{dataset.document_count || 0} docs
								</span>
								<a
									href="http://192.168.1.245:19080/knowledge/{dataset.id}"
									target="_blank"
									class="text-blue-600 hover:text-blue-700 dark:text-blue-400 dark:hover:text-blue-300"
								>
									Open in RAGFlow ↗
								</a>
							</div>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	{/if}
	{/if}

	<!-- Tab Content: Files -->
	{#if activeTab === 'files'}
		<div>
			<div class="flex items-center justify-between mb-4">
				<h3 class="text-sm font-medium">All Files in RAGFlow</h3>
				<div class="flex items-center gap-2">
					<button
						on:click={loadAllFiles}
						disabled={loadingFiles}
						class="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded disabled:opacity-50"
					>
						{loadingFiles ? '⏳ Loading...' : '🔄 Refresh'}
					</button>
				</div>
			</div>

			<!-- Upload Section -->
			<div class="mb-4 p-4 bg-gray-50 dark:bg-gray-850 rounded-lg border border-gray-200 dark:border-gray-700">
				<h4 class="text-sm font-medium mb-3">Upload File</h4>
				<div class="flex gap-3 items-end">
					<div class="flex-1">
						<label for="dataset-select" class="block text-xs font-medium mb-1">
							Select Dataset
						</label>
						<select
							id="dataset-select"
							bind:value={selectedDatasetId}
							class="w-full rounded-lg px-3 py-2 text-sm bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-700"
						>
							<option value="">-- Select Dataset --</option>
							{#each allDatasets as dataset}
								<option value={dataset.id}>{dataset.name}</option>
							{/each}
						</select>
					</div>
					<div class="flex-1">
						<label for="file-upload" class="block text-xs font-medium mb-1">
							Choose File
						</label>
						<input
							id="file-upload"
							type="file"
							on:change={handleFileUpload}
							disabled={uploadingFile || !selectedDatasetId}
							class="w-full text-sm file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 disabled:opacity-50 disabled:cursor-not-allowed"
						/>
					</div>
				</div>
				{#if uploadingFile}
					<div class="mt-3 flex items-center gap-2 text-sm text-blue-600">
						<div class="animate-spin rounded-full h-4 w-4 border-2 border-blue-600 border-t-transparent"></div>
						Uploading file...
					</div>
				{/if}
			</div>

			<!-- Files Grid -->
			{#if loadingFiles}
				<div class="flex items-center justify-center p-8">
					<div class="animate-spin rounded-full h-8 w-8 border-2 border-gray-500 border-t-transparent"></div>
					<span class="ml-3 text-sm">Loading files...</span>
				</div>
			{:else if allFiles.length === 0}
				<div class="p-8 text-center bg-gray-50 dark:bg-gray-850 rounded-lg">
					<p class="text-sm text-gray-500 mb-2">No files found.</p>
					<button
						on:click={loadAllFiles}
						class="text-xs text-blue-600 hover:text-blue-700"
					>
						Click here to load files
					</button>
				</div>
			{:else}
				<div class="mb-2 text-xs text-gray-500">
					Showing {allFiles.length} files
				</div>
				<div
					bind:this={filesGridContainer}
					class="{darkMode ? 'ag-theme-quartz-dark' : 'ag-theme-quartz'}"
					style="width: 100%; height: 500px;"
				/>
			{/if}
		</div>
	{/if}
</div>
