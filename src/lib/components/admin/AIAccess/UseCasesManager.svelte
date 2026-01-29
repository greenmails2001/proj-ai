<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';
	import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
	import type { ColDef } from 'ag-grid-community';

	interface UseCase {
		id: string;
		code: string;
		name: string;
		name_vi: string;
		category_id: string;
		description: string;
		query_template: string;
		domain: string;
		status: string;
		is_public: boolean;
		is_popular: boolean;
		required_tools: string[];
		usage_count: number;
		icon?: string;
		parent_id?: string | null;
	}

	const getAuthToken = (): string => typeof localStorage !== 'undefined' ? localStorage.getItem('token') || '' : '';
	const getAuthHeaders = (): HeadersInit => ({
		Accept: 'application/json',
		'Content-Type': 'application/json',
		Authorization: `Bearer ${getAuthToken()}`
	});

	let usecases: UseCase[] = [];
	let treeData: UseCase[] = [];
	let loading = false;
	let searchQuery = '';
	let filterDomain = '';
	let filterStatus = '';

	let showModal = false;
	let modalMode: 'create' | 'edit' = 'create';
	let selectedUseCase: UseCase | null = null;
	let treeGridRef: WebUITreeGrid;

	let formData = {
		id: '',
		code: '',
		name: '',
		name_vi: '',
		category_id: '',
		description: '',
		query_template: '',
		domain: 'general',
		status: 'active',
		is_public: false,
		is_popular: false,
		required_tools: [] as string[]
	};

	// Build parent-child relationships from code
	// Code format: A1 (parent), A1.1 (child of A1), A1.1.1 (child of A1.1), etc.
	function buildTreeData(flatData: UseCase[]): UseCase[] {
		// Sort by code to ensure parents come before children
		const sorted = [...flatData].sort((a, b) => a.code.localeCompare(b.code));

		// Build a map of code -> id for quick lookup
		const codeToId = new Map<string, string>();
		sorted.forEach(item => {
			codeToId.set(item.code, item.id);
		});

		// Assign parent_id based on code hierarchy
		return sorted.map(item => {
			const code = item.code;
			let parentCode: string | null = null;

			// Find parent code by removing the last segment
			// e.g., "A1.2.3" -> "A1.2", "A1.2" -> "A1", "A1" -> null
			if (code.includes('.')) {
				const parts = code.split('.');
				parts.pop(); // Remove last segment
				parentCode = parts.join('.');
			}

			return {
				...item,
				parent_id: parentCode ? codeToId.get(parentCode) || null : null
			};
		});
	}

	// Filter tree data
	$: {
		let filtered = usecases;
		if (searchQuery) {
			const query = searchQuery.toLowerCase();
			filtered = filtered.filter(u =>
				u.name.toLowerCase().includes(query) ||
				u.code.toLowerCase().includes(query) ||
				(u.name_vi && u.name_vi.toLowerCase().includes(query))
			);
		}
		if (filterDomain) {
			filtered = filtered.filter(u => u.domain === filterDomain);
		}
		if (filterStatus) {
			filtered = filtered.filter(u => u.status === filterStatus);
		}
		treeData = buildTreeData(filtered);
	}

	// Column definitions for TreeGrid
	const columnDefs: ColDef[] = [
		{
			field: 'name',
			headerName: 'Name',
			flex: 2,
			minWidth: 250,
			cellRenderer: (params: any) => {
				const data = params.data;
				if (!data) return '';
				const icon = data.icon || '📋';
				const nameVi = data.name_vi ? `<div class="text-xs text-gray-500 dark:text-gray-400">${data.name_vi}</div>` : '';
				return `<div class="flex flex-col py-1">
					<div class="flex items-center gap-1">
						<span>${icon}</span>
						<span class="font-medium">${data.name}</span>
					</div>
					${nameVi}
				</div>`;
			}
		},
		{
			field: 'code',
			headerName: 'Code',
			width: 100,
			cellClass: 'font-mono text-gray-500'
		},
		{
			field: 'description',
			headerName: 'Description / AI Benefit',
			flex: 2,
			minWidth: 250,
			cellRenderer: (params: any) => {
				const value = params.value || params.data?.query_template || '';
				if (!value) return '<span class="text-gray-400">-</span>';

				const text = String(value);
				const maxLen = 60;
				const needsTooltip = text.length > maxLen;

				if (needsTooltip) {
					const displayText = text.substring(0, maxLen) + '...';
					// Escape HTML and preserve line breaks in tooltip
					const tooltipText = text.replace(/"/g, '&quot;').replace(/\n/g, '&#10;');
					return `<span class="truncate cursor-help text-gray-600 dark:text-gray-400 text-sm" title="${tooltipText}">${displayText}</span>`;
				}
				return `<span class="text-gray-600 dark:text-gray-400 text-sm">${text}</span>`;
			}
		},
		{
			field: 'domain',
			headerName: 'Domain',
			width: 120,
			cellRenderer: (params: any) => {
				const domain = params.value || 'construction';
				const colors: Record<string, string> = {
					bim: 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400',
					pm: 'bg-purple-100 text-purple-800 dark:bg-purple-900/20 dark:text-purple-400',
					construction: 'bg-orange-100 text-orange-800 dark:bg-orange-900/20 dark:text-orange-400',
					finance: 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400',
					forecasting: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/20 dark:text-indigo-400',
					reports: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/20 dark:text-cyan-400',
					documents: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400',
					workflow: 'bg-teal-100 text-teal-800 dark:bg-teal-900/20 dark:text-teal-400',
					erp: 'bg-rose-100 text-rose-800 dark:bg-rose-900/20 dark:text-rose-400',
					chatbot: 'bg-violet-100 text-violet-800 dark:bg-violet-900/20 dark:text-violet-400',
					procurement: 'bg-amber-100 text-amber-800 dark:bg-amber-900/20 dark:text-amber-400',
					safety: 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400',
					contract: 'bg-slate-100 text-slate-800 dark:bg-slate-900/20 dark:text-slate-400',
					resource: 'bg-lime-100 text-lime-800 dark:bg-lime-900/20 dark:text-lime-400',
					inventory_val: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/20 dark:text-emerald-400',
					tender_cost: 'bg-fuchsia-100 text-fuchsia-800 dark:bg-fuchsia-900/20 dark:text-fuchsia-400',
				};
				const colorClass = colors[domain] || 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300';
				return `<span class="px-2 py-1 text-xs rounded ${colorClass}">${domain}</span>`;
			}
		},
		{
			field: 'status',
			headerName: 'Status',
			width: 100,
			cellRenderer: (params: any) => {
				const status = params.value || 'active';
				const isActive = status === 'active';
				const colorClass = isActive
					? 'bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400'
					: 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400';
				return `<span class="px-2 py-1 text-xs rounded ${colorClass}">${status}</span>`;
			}
		},
		{
			field: 'usage_count',
			headerName: 'Usage',
			width: 80,
			cellClass: 'text-center text-gray-500'
		},
		{
			field: 'actions',
			headerName: 'Actions',
			width: 150,
			sortable: false,
			filter: false,
			cellRenderer: (params: any) => {
				const data = params.data;
				if (!data) return '';
				return `<div class="flex gap-2">
					<button class="action-edit px-2 py-1 text-xs bg-blue-600 text-white rounded hover:bg-blue-700" data-id="${data.id}">Edit</button>
					<button class="action-delete px-2 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700" data-id="${data.id}">Delete</button>
				</div>`;
			}
		}
	];

	async function loadUseCases() {
		loading = true;
		try {
			// Load all use cases - we have ~5000+ records with 120 groups
			const response = await fetch('/api/v1/aiaccess/usecases?limit=10000', { headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to load usecases: ${response.statusText}`);
			usecases = await response.json();
		} catch (error) {
			console.error('Error loading usecases:', error);
			toast.error('Failed to load use cases');
		} finally {
			loading = false;
		}
	}

	async function saveUseCase() {
		try {
			const url = modalMode === 'create' ? '/api/v1/aiaccess/usecases' : `/api/v1/aiaccess/usecases/${selectedUseCase?.id}`;
			const method = modalMode === 'create' ? 'POST' : 'PUT';
			const response = await fetch(url, { method, headers: getAuthHeaders(), body: JSON.stringify(formData) });
			if (!response.ok) throw new Error(`Failed to save usecase: ${response.statusText}`);
			toast.success(`Use case ${modalMode === 'create' ? 'created' : 'updated'} successfully`);
			showModal = false;
			await loadUseCases();
		} catch (error) {
			console.error('Error saving usecase:', error);
			toast.error('Failed to save use case');
		}
	}

	async function deleteUseCase(id: string) {
		if (!confirm('Are you sure you want to delete this use case?')) return;
		try {
			const response = await fetch(`/api/v1/aiaccess/usecases/${id}`, { method: 'DELETE', headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to delete usecase: ${response.statusText}`);
			toast.success('Use case deleted successfully');
			await loadUseCases();
		} catch (error) {
			console.error('Error deleting usecase:', error);
			toast.error('Failed to delete use case');
		}
	}

	async function syncFromTemplates() {
		loading = true;
		try {
			const response = await fetch('/api/v1/aiaccess/usecases/sync', { method: 'POST', headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to sync usecases: ${response.statusText}`);
			const result = await response.json();
			toast.success(`Synced ${result.created} created, ${result.updated} updated use cases from TEMPLATE_TREE`);
			await loadUseCases();
		} catch (error) {
			console.error('Error syncing usecases:', error);
			toast.error('Failed to sync use cases');
		} finally {
			loading = false;
		}
	}

	function openCreateModal() {
		modalMode = 'create';
		selectedUseCase = null;
		formData = { id: '', code: '', name: '', name_vi: '', category_id: '', description: '', query_template: '', domain: 'general', status: 'active', is_public: false, is_popular: false, required_tools: [] };
		showModal = true;
	}

	function openEditModal(usecase: UseCase) {
		modalMode = 'edit';
		selectedUseCase = usecase;
		formData = { ...usecase, required_tools: usecase.required_tools || [] };
		showModal = true;
	}

	function handleCellClicked(event: CustomEvent) {
		const cellEvent = event.detail;
		const target = cellEvent.event?.target as HTMLElement;

		// Handle action buttons
		if (target?.classList.contains('action-edit')) {
			const id = target.getAttribute('data-id');
			const usecase = usecases.find(u => u.id === id);
			if (usecase) openEditModal(usecase);
		} else if (target?.classList.contains('action-delete')) {
			const id = target.getAttribute('data-id');
			if (id) deleteUseCase(id);
		}
	}

	function handleNodeSelected(event: CustomEvent) {
		const { data } = event.detail;
		if (data) {
			// Could show detail panel or do something with selection
			console.log('Selected:', data.name, data.code);
		}
	}

	onMount(() => loadUseCases());
</script>

<div class="flex flex-col gap-4 py-4 h-full">
	<div class="flex justify-between items-center flex-wrap gap-2">
		<div>
			<h2 class="text-2xl font-bold text-gray-900 dark:text-white">Use Cases Management</h2>
			<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">Manage {usecases.length} use case templates ({treeData.length} visible)</p>
		</div>
		<div class="flex gap-2">
			<button on:click={() => treeGridRef?.expandAll()} class="px-3 py-2 text-sm border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition" title="Expand All">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path d="M3.75 3.5a.75.75 0 0 0 0 1.5h8.5a.75.75 0 0 0 0-1.5h-8.5ZM3.75 7.25a.75.75 0 0 0 0 1.5h5.5a.75.75 0 0 0 0-1.5h-5.5ZM3.75 11a.75.75 0 0 0 0 1.5h8.5a.75.75 0 0 0 0-1.5h-8.5Z"/>
				</svg>
			</button>
			<button on:click={() => treeGridRef?.collapseAll()} class="px-3 py-2 text-sm border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition" title="Collapse All">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path d="M3.75 3.5a.75.75 0 0 0 0 1.5h8.5a.75.75 0 0 0 0-1.5h-8.5ZM3.75 7.25a.75.75 0 0 0 0 1.5h2.5a.75.75 0 0 0 0-1.5h-2.5ZM3.75 11a.75.75 0 0 0 0 1.5h8.5a.75.75 0 0 0 0-1.5h-8.5Z"/>
				</svg>
			</button>
			<button on:click={syncFromTemplates} class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M13.836 2.477a.75.75 0 0 1 .75.75v3.182a.75.75 0 0 1-.75.75h-3.182a.75.75 0 0 1 0-1.5h1.37l-.84-.841a4.5 4.5 0 0 0-7.08.932.75.75 0 0 1-1.3-.75 6 6 0 0 1 9.44-1.242l.842.84V3.227a.75.75 0 0 1 .75-.75Z" clip-rule="evenodd"/>
				</svg>
				Sync from Templates
			</button>
			<button on:click={openCreateModal} class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path d="M8.75 3.75a.75.75 0 0 0-1.5 0v3.5h-3.5a.75.75 0 0 0 0 1.5h3.5v3.5a.75.75 0 0 0 1.5 0v-3.5h3.5a.75.75 0 0 0 0-1.5h-3.5v-3.5Z"/>
				</svg>
				Add Use Case
			</button>
		</div>
	</div>

	<div class="flex gap-4 flex-wrap">
		<input type="text" bind:value={searchQuery} placeholder="Search use cases..." class="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white w-64"/>
		<div class="relative">
			<select bind:value={filterDomain} class="appearance-none pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
				<option value="">All Domains</option>
				<option value="bim">BIM & 3D Modeling</option>
				<option value="pm">Project Management</option>
				<option value="construction">Construction</option>
				<option value="forecasting">Forecasting & Analysis</option>
				<option value="reports">Reports & Dashboard</option>
				<option value="documents">Documents</option>
				<option value="workflow">Workflow & Automation</option>
				<option value="erp">ERP Integration</option>
				<option value="finance">Finance & Accounting</option>
				<option value="chatbot">Chatbot</option>
				<option value="procurement">Procurement</option>
				<option value="safety">Safety & HSE</option>
				<option value="inventory_val">Inventory</option>
				<option value="contract">Contract</option>
				<option value="tender_cost">Tendering</option>
				<option value="resource">Resource Planning</option>
			</select>
			<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
			</svg>
		</div>
		<div class="relative">
			<select bind:value={filterStatus} class="appearance-none pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
				<option value="">All Status</option>
				<option value="active">Active</option>
				<option value="disabled">Disabled</option>
			</select>
			<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
				<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
			</svg>
		</div>
	</div>

	<div class="flex-1 min-h-0">
		<WebUITreeGrid
			bind:this={treeGridRef}
			gridId="usecases-tree-grid"
			ariaLabel="Use Cases Tree"
			{columnDefs}
			rowData={treeData}
			nodeIdField="id"
			parentIdField="parent_id"
			labelField="name"
			height="100%"
			rowHeight={48}
			headerHeight={40}
			indentSize={24}
			defaultExpandLevel={1}
			showIcons={true}
			useSvgIcons={true}
			persistState={true}
			showBreadcrumb={true}
			showTotalRows={true}
			showChildCount={true}
			tooltipMaxLength={60}
			{loading}
			on:cellClicked={handleCellClicked}
			on:nodeSelected={handleNodeSelected}
		/>
	</div>
</div>

{#if showModal}
	<Modal bind:show={showModal}>
		<div class="p-6 max-w-2xl">
			<h3 class="text-xl font-bold text-gray-900 dark:text-white mb-4">{modalMode === 'create' ? 'Create New Use Case' : 'Edit Use Case'}</h3>
			<form on:submit|preventDefault={saveUseCase} class="space-y-4">
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">ID</label>
						<input type="text" bind:value={formData.id} required disabled={modalMode === 'edit'} class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 disabled:opacity-50"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Code</label>
						<input type="text" bind:value={formData.code} required placeholder="A1.1.1" class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
				</div>
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (EN)</label>
						<input type="text" bind:value={formData.name} required class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (VI)</label>
						<input type="text" bind:value={formData.name_vi} class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
				</div>
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Query Template</label>
					<textarea bind:value={formData.query_template} rows="3" placeholder="Use {placeholder} for variables" class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 font-mono text-sm"></textarea>
				</div>
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Domain</label>
						<div class="relative">
							<select bind:value={formData.domain} class="appearance-none w-full pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
								<option value="construction">Construction</option>
								<option value="bim">BIM & 3D Modeling</option>
								<option value="pm">Project Management</option>
								<option value="forecasting">Forecasting</option>
								<option value="reports">Reports</option>
								<option value="documents">Documents</option>
								<option value="workflow">Workflow</option>
								<option value="erp">ERP</option>
								<option value="finance">Finance</option>
								<option value="chatbot">Chatbot</option>
								<option value="procurement">Procurement</option>
								<option value="safety">Safety</option>
								<option value="contract">Contract</option>
								<option value="resource">Resource</option>
							</select>
							<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
								<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
							</svg>
						</div>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Status</label>
						<div class="relative">
							<select bind:value={formData.status} class="appearance-none w-full pl-3 pr-8 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white cursor-pointer">
								<option value="active">Active</option>
								<option value="disabled">Disabled</option>
							</select>
							<svg class="absolute right-2 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
								<path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd"/>
							</svg>
						</div>
					</div>
				</div>
				<div class="flex gap-4">
					<label class="flex items-center gap-2"><input type="checkbox" bind:checked={formData.is_public} class="w-4 h-4"/> Public</label>
					<label class="flex items-center gap-2"><input type="checkbox" bind:checked={formData.is_popular} class="w-4 h-4"/> Popular</label>
				</div>
				<div class="flex justify-end gap-2 pt-4">
					<button type="button" on:click={() => showModal = false} class="px-4 py-2 border rounded-lg">Cancel</button>
					<button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">{modalMode === 'create' ? 'Create' : 'Save'}</button>
				</div>
			</form>
		</div>
	</Modal>
{/if}
