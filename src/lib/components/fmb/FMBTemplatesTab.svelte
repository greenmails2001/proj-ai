<script lang="ts">
	/**
	 * FMBTemplatesTab Component
	 *
	 * View and manage extracted SQL templates.
	 * Features:
	 * - List templates with pagination
	 * - Filter by approved status
	 * - View template details
	 * - Approve/reject templates
	 * - Delete templates
	 */

	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { LANGGRAPH_API_BASE_URL } from '$lib/apis/langgraph';

	const API_BASE = `${LANGGRAPH_API_BASE_URL}/api/fmb`;

	// State
	interface Template {
		id: number;
		name: string;
		description: string;
		sql_template: string;
		source_form: string;
		source_plsql_unit: string;
		extraction_confidence: number;
		approved: boolean;
		created_at: string;
	}

	let templates: Template[] = [];
	let totalTemplates = 0;
	let loading = false;
	let page = 1;
	let pageSize = 20;
	let approvedOnly = false;

	// Detail modal state
	let selectedTemplate: Template | null = null;
	let showDetailModal = false;

	// Selection for bulk operations
	let selectedIds: number[] = [];

	// Fetch templates
	async function fetchTemplates() {
		loading = true;
		try {
			const params = new URLSearchParams({
				page: page.toString(),
				page_size: pageSize.toString(),
				approved_only: approvedOnly.toString()
			});

			const response = await fetch(`${API_BASE}/templates?${params}`);
			if (response.ok) {
				const data = await response.json();
				templates = data.templates || [];
				totalTemplates = data.total || 0;
			} else {
				const error = await response.json();
				toast.error(`Failed to fetch templates: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error fetching templates:', error);
			toast.error('Failed to connect to API');
		} finally {
			loading = false;
		}
	}

	// Approve selected templates
	async function approveSelected() {
		if (selectedIds.length === 0) {
			toast.warning('Please select templates to approve');
			return;
		}

		try {
			const response = await fetch(`${API_BASE}/templates/approve`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ template_ids: selectedIds })
			});

			if (response.ok) {
				const result = await response.json();
				toast.success(`Approved ${result.approved} template(s)`);
				selectedIds = [];
				await fetchTemplates();
			} else {
				const error = await response.json();
				toast.error(`Failed to approve: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error approving templates:', error);
			toast.error('Failed to approve templates');
		}
	}

	// Delete a template
	async function deleteTemplate(id: number) {
		if (!confirm('Are you sure you want to delete this template?')) return;

		try {
			const response = await fetch(`${API_BASE}/templates/${id}`, {
				method: 'DELETE'
			});

			if (response.ok) {
				toast.success('Template deleted');
				await fetchTemplates();
			} else {
				const error = await response.json();
				toast.error(`Failed to delete: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error deleting template:', error);
			toast.error('Failed to delete template');
		}
	}

	// Toggle selection
	function toggleSelection(id: number) {
		if (selectedIds.includes(id)) {
			selectedIds = selectedIds.filter((i) => i !== id);
		} else {
			selectedIds = [...selectedIds, id];
		}
	}

	// Select all on current page
	function toggleSelectAll() {
		if (selectedIds.length === templates.length) {
			selectedIds = [];
		} else {
			selectedIds = templates.map((t) => t.id);
		}
	}

	// View template details
	function viewDetails(template: Template) {
		selectedTemplate = template;
		showDetailModal = true;
	}

	// Close detail modal
	function closeModal() {
		showDetailModal = false;
		selectedTemplate = null;
	}

	// Format confidence as percentage
	function formatConfidence(confidence: number): string {
		return `${Math.round(confidence * 100)}%`;
	}

	// Format date
	function formatDate(dateStr: string): string {
		if (!dateStr) return '-';
		const date = new Date(dateStr);
		return date.toLocaleDateString('vi-VN', {
			year: 'numeric',
			month: '2-digit',
			day: '2-digit',
			hour: '2-digit',
			minute: '2-digit'
		});
	}

	// Pagination
	function nextPage() {
		if (page * pageSize < totalTemplates) {
			page++;
			fetchTemplates();
		}
	}

	function prevPage() {
		if (page > 1) {
			page--;
			fetchTemplates();
		}
	}

	// Handle filter change
	function handleFilterChange() {
		page = 1;
		fetchTemplates();
	}

	onMount(() => {
		fetchTemplates();
	});
</script>

<div class="fmb-templates-tab p-4 space-y-4">
	<!-- Header with filters -->
	<div class="flex flex-wrap items-center justify-between gap-4">
		<div class="flex items-center gap-4">
			<h2 class="text-xl font-bold text-gray-900 dark:text-white">SQL Templates</h2>
			<span class="text-sm text-gray-500 dark:text-gray-400">
				{totalTemplates} total
			</span>
		</div>

		<div class="flex items-center gap-4">
			<!-- Filter -->
			<label class="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
				<input
					type="checkbox"
					bind:checked={approvedOnly}
					on:change={handleFilterChange}
					class="rounded border-gray-300 dark:border-gray-600"
				/>
				Approved only
			</label>

			<!-- Refresh button -->
			<button
				on:click={fetchTemplates}
				disabled={loading}
				class="px-3 py-2 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition-colors text-sm flex items-center gap-2"
			>
				{#if loading}
					<span class="animate-spin">⏳</span>
				{:else}
					🔄
				{/if}
				Refresh
			</button>
		</div>
	</div>

	<!-- Bulk actions -->
	{#if selectedIds.length > 0}
		<div class="flex items-center gap-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
			<span class="text-sm text-blue-700 dark:text-blue-300">
				{selectedIds.length} template(s) selected
			</span>
			<button
				on:click={approveSelected}
				class="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition-colors"
			>
				✓ Approve Selected
			</button>
			<button
				on:click={() => (selectedIds = [])}
				class="px-3 py-1.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 text-sm rounded-lg transition-colors"
			>
				Clear Selection
			</button>
		</div>
	{/if}

	<!-- Templates table -->
	<div class="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden border border-gray-200 dark:border-gray-700">
		{#if loading}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				<span class="animate-spin inline-block text-2xl">⏳</span>
				<p class="mt-2">Loading templates...</p>
			</div>
		{:else if templates.length === 0}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				<div class="text-4xl mb-4">📭</div>
				<p>No templates found</p>
				<p class="text-sm mt-2">Process some FMB documents to extract SQL templates</p>
			</div>
		{:else}
			<div class="overflow-x-auto">
				<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
					<thead class="bg-gray-50 dark:bg-gray-900">
						<tr>
							<th class="px-4 py-3 text-left w-10">
								<input
									type="checkbox"
									checked={selectedIds.length === templates.length && templates.length > 0}
									on:change={toggleSelectAll}
									class="rounded border-gray-300 dark:border-gray-600"
								/>
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Template
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Source
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Confidence
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Status
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Created
							</th>
							<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
								Actions
							</th>
						</tr>
					</thead>
					<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
						{#each templates as template}
							<tr class="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
								<td class="px-4 py-3">
									<input
										type="checkbox"
										checked={selectedIds.includes(template.id)}
										on:change={() => toggleSelection(template.id)}
										class="rounded border-gray-300 dark:border-gray-600"
									/>
								</td>
								<td class="px-4 py-3">
									<div class="max-w-xs">
										<div
											class="text-sm font-medium text-gray-900 dark:text-white truncate cursor-pointer hover:text-blue-600 dark:hover:text-blue-400"
											on:click={() => viewDetails(template)}
											on:keydown={(e) => e.key === 'Enter' && viewDetails(template)}
											role="button"
											tabindex="0"
											title={template.name}
										>
											{template.name}
										</div>
										<div class="text-xs text-gray-500 dark:text-gray-400 truncate" title={template.description}>
											{template.description || '-'}
										</div>
									</div>
								</td>
								<td class="px-4 py-3">
									<div class="text-sm text-gray-900 dark:text-white">
										{template.source_form || '-'}
									</div>
									<div class="text-xs text-gray-500 dark:text-gray-400">
										{template.source_plsql_unit || '-'}
									</div>
								</td>
								<td class="px-4 py-3">
									<div class="flex items-center gap-2">
										<div class="w-16 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
											<div
												class="h-2 rounded-full {template.extraction_confidence >= 0.8
													? 'bg-green-500'
													: template.extraction_confidence >= 0.5
														? 'bg-yellow-500'
														: 'bg-red-500'}"
												style="width: {template.extraction_confidence * 100}%"
											></div>
										</div>
										<span class="text-xs text-gray-600 dark:text-gray-400">
											{formatConfidence(template.extraction_confidence)}
										</span>
									</div>
								</td>
								<td class="px-4 py-3">
									{#if template.approved}
										<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400">
											✓ Approved
										</span>
									{:else}
										<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400">
											Pending
										</span>
									{/if}
								</td>
								<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
									{formatDate(template.created_at)}
								</td>
								<td class="px-4 py-3">
									<div class="flex items-center gap-2">
										<button
											on:click={() => viewDetails(template)}
											class="p-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
											title="View details"
										>
											👁️
										</button>
										<button
											on:click={() => deleteTemplate(template.id)}
											class="p-1.5 rounded hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors text-red-600 dark:text-red-400"
											title="Delete"
										>
											🗑️
										</button>
									</div>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>

			<!-- Pagination -->
			<div class="px-4 py-3 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
				<div class="text-sm text-gray-600 dark:text-gray-400">
					Showing {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, totalTemplates)} of {totalTemplates}
				</div>
				<div class="flex items-center gap-2">
					<button
						on:click={prevPage}
						disabled={page <= 1}
						class="px-3 py-1.5 rounded border border-gray-300 dark:border-gray-600 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
					>
						← Previous
					</button>
					<span class="text-sm text-gray-600 dark:text-gray-400">
						Page {page} of {Math.ceil(totalTemplates / pageSize) || 1}
					</span>
					<button
						on:click={nextPage}
						disabled={page * pageSize >= totalTemplates}
						class="px-3 py-1.5 rounded border border-gray-300 dark:border-gray-600 text-sm disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
					>
						Next →
					</button>
				</div>
			</div>
		{/if}
	</div>
</div>

<!-- Detail Modal -->
{#if showDetailModal && selectedTemplate}
	<div
		class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
		on:click={closeModal}
		on:keydown={(e) => e.key === 'Escape' && closeModal()}
		role="dialog"
		tabindex="-1"
	>
		<div
			class="bg-white dark:bg-gray-800 rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden"
			on:click|stopPropagation
			on:keydown|stopPropagation
			role="document"
		>
			<!-- Modal Header -->
			<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
				<div>
					<h3 class="text-lg font-bold text-gray-900 dark:text-white">Template Details</h3>
					<p class="text-sm text-gray-500 dark:text-gray-400">ID: {selectedTemplate.id}</p>
				</div>
				<button
					on:click={closeModal}
					class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Modal Content -->
			<div class="p-6 overflow-y-auto max-h-[calc(90vh-140px)] space-y-6">
				<!-- Template Name -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Template Name</label>
					<div class="text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-900 rounded-lg p-3 text-sm break-all">
						{selectedTemplate.name}
					</div>
				</div>

				<!-- Description -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Description</label>
					<div class="text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-900 rounded-lg p-3 text-sm">
						{selectedTemplate.description || 'No description'}
					</div>
				</div>

				<!-- SQL Template -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">SQL Template</label>
					<pre class="text-gray-900 dark:text-white bg-gray-900 dark:bg-gray-950 rounded-lg p-4 text-sm overflow-x-auto font-mono text-green-400">{selectedTemplate.sql_template}</pre>
				</div>

				<!-- Metadata Grid -->
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Source Form</label>
						<div class="text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-900 rounded-lg p-3 text-sm">
							{selectedTemplate.source_form || '-'}
						</div>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Source PL/SQL Unit</label>
						<div class="text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-900 rounded-lg p-3 text-sm">
							{selectedTemplate.source_plsql_unit || '-'}
						</div>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Extraction Confidence</label>
						<div class="flex items-center gap-3 bg-gray-50 dark:bg-gray-900 rounded-lg p-3">
							<div class="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-3">
								<div
									class="h-3 rounded-full {selectedTemplate.extraction_confidence >= 0.8
										? 'bg-green-500'
										: selectedTemplate.extraction_confidence >= 0.5
											? 'bg-yellow-500'
											: 'bg-red-500'}"
									style="width: {selectedTemplate.extraction_confidence * 100}%"
								></div>
							</div>
							<span class="text-sm font-medium text-gray-900 dark:text-white">
								{formatConfidence(selectedTemplate.extraction_confidence)}
							</span>
						</div>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Status</label>
						<div class="bg-gray-50 dark:bg-gray-900 rounded-lg p-3">
							{#if selectedTemplate.approved}
								<span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400">
									✓ Approved
								</span>
							{:else}
								<span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400">
									⏳ Pending Review
								</span>
							{/if}
						</div>
					</div>
				</div>

				<!-- Created At -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Created At</label>
					<div class="text-gray-900 dark:text-white bg-gray-50 dark:bg-gray-900 rounded-lg p-3 text-sm">
						{formatDate(selectedTemplate.created_at)}
					</div>
				</div>
			</div>

			<!-- Modal Footer -->
			<div class="px-6 py-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-end gap-3">
				{#if !selectedTemplate.approved}
					<button
						on:click={async () => {
							selectedIds = [selectedTemplate.id];
							await approveSelected();
							closeModal();
						}}
						class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg transition-colors"
					>
						✓ Approve Template
					</button>
				{/if}
				<button
					on:click={closeModal}
					class="px-4 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 font-medium rounded-lg transition-colors"
				>
					Close
				</button>
			</div>
		</div>
	</div>
{/if}
