<script lang="ts">
	/**
	 * FMB Jobs Tab
	 *
	 * Displays processing job history and status monitoring.
	 * Features:
	 * - List all processing jobs with status
	 * - Filter by status (pending, running, completed, failed)
	 * - Auto-refresh running jobs
	 * - Job detail modal
	 * - Cancel running jobs
	 */

	import { onMount, onDestroy } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { LANGGRAPH_API_BASE_URL } from '$lib/apis/langgraph';

	const API_BASE = `${LANGGRAPH_API_BASE_URL}/api/fmb`;

	// State
	interface Job {
		id: string;
		status: string;
		progress: number;
		current_stage: string;
		document_ids: string[];
		total_documents: number;
		processed_documents: number;
		templates_extracted: number;
		templates_saved: number;
		templates_skipped: number;
		errors: string[];
		created_at: string;
		started_at: string | null;
		completed_at: string | null;
	}

	let jobs: Job[] = [];
	let totalJobs = 0;
	let loading = false;
	let page = 1;
	let pageSize = 10;
	let statusFilter = '';
	let selectedJob: Job | null = null;
	let showDetailModal = false;
	let autoRefresh = true;
	let refreshInterval: ReturnType<typeof setInterval> | null = null;

	// Status badge colors
	const statusColors: Record<string, string> = {
		pending: 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300',
		running: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
		completed: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
		failed: 'bg-red-100 text-red-700 dark:bg-red-900 dark:text-red-300',
		cancelled: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300'
	};

	// Stage display names
	const stageNames: Record<string, string> = {
		initializing: 'Initializing',
		download: 'Downloading',
		parse_xml: 'Parsing XML',
		extract_sql: 'Extracting SQL',
		parameterize: 'Parameterizing',
		generate_embeddings: 'Generating Embeddings',
		save_templates: 'Saving Templates',
		completed: 'Completed',
		failed: 'Failed'
	};

	// Fetch jobs
	async function fetchJobs() {
		loading = true;
		try {
			const params = new URLSearchParams({
				page: page.toString(),
				page_size: pageSize.toString()
			});
			if (statusFilter) {
				params.append('status', statusFilter);
			}

			const response = await fetch(`${API_BASE}/jobs?${params}`);
			if (response.ok) {
				const data = await response.json();
				jobs = data.jobs || [];
				totalJobs = data.total || 0;
			} else {
				const error = await response.json();
				toast.error(`Failed to fetch jobs: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error fetching jobs:', error);
			toast.error('Failed to connect to API');
		} finally {
			loading = false;
		}
	}

	// Cancel a running job
	async function cancelJob(jobId: string) {
		try {
			const response = await fetch(`${API_BASE}/jobs/${jobId}`, {
				method: 'DELETE'
			});
			if (response.ok) {
				toast.success('Job cancelled');
				await fetchJobs();
			} else {
				const error = await response.json();
				toast.error(`Failed to cancel job: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error cancelling job:', error);
			toast.error('Failed to cancel job');
		}
	}

	// View job details
	function viewJobDetails(job: Job) {
		selectedJob = job;
		showDetailModal = true;
	}

	// Format date
	function formatDate(isoString: string | null): string {
		if (!isoString) return '-';
		const date = new Date(isoString);
		return date.toLocaleString('vi-VN', {
			day: '2-digit',
			month: '2-digit',
			year: 'numeric',
			hour: '2-digit',
			minute: '2-digit',
			second: '2-digit'
		});
	}

	// Format duration
	function formatDuration(startStr: string | null, endStr: string | null): string {
		if (!startStr) return '-';
		const start = new Date(startStr);
		const end = endStr ? new Date(endStr) : new Date();
		const diffMs = end.getTime() - start.getTime();
		const seconds = Math.floor(diffMs / 1000);
		if (seconds < 60) return `${seconds}s`;
		const minutes = Math.floor(seconds / 60);
		const remainingSeconds = seconds % 60;
		if (minutes < 60) return `${minutes}m ${remainingSeconds}s`;
		const hours = Math.floor(minutes / 60);
		const remainingMinutes = minutes % 60;
		return `${hours}h ${remainingMinutes}m`;
	}

	// Setup auto-refresh
	function setupAutoRefresh() {
		if (refreshInterval) {
			clearInterval(refreshInterval);
		}
		if (autoRefresh) {
			refreshInterval = setInterval(() => {
				// Only refresh if there are running jobs
				const hasRunning = jobs.some((j) => j.status === 'running' || j.status === 'pending');
				if (hasRunning) {
					fetchJobs();
				}
			}, 3000);
		}
	}

	// Pagination
	function nextPage() {
		if (page * pageSize < totalJobs) {
			page++;
			fetchJobs();
		}
	}

	function prevPage() {
		if (page > 1) {
			page--;
			fetchJobs();
		}
	}

	// Reactive statements
	$: if (statusFilter !== undefined) {
		page = 1;
		fetchJobs();
	}

	$: setupAutoRefresh();

	onMount(() => {
		fetchJobs();
	});

	onDestroy(() => {
		if (refreshInterval) {
			clearInterval(refreshInterval);
		}
	});
</script>

<div class="p-6">
	<!-- Header with filters -->
	<div class="flex flex-wrap items-center justify-between gap-4 mb-6">
		<div class="flex items-center gap-4">
			<h2 class="text-lg font-semibold text-gray-900 dark:text-white">Processing Jobs</h2>
			<span class="text-sm text-gray-500 dark:text-gray-400">
				{totalJobs} job{totalJobs !== 1 ? 's' : ''}
			</span>
		</div>

		<div class="flex items-center gap-4">
			<!-- Status filter -->
			<select
				bind:value={statusFilter}
				class="px-3 py-2 text-sm border border-gray-300 dark:border-gray-600 rounded-lg
					   bg-white dark:bg-gray-800 text-gray-900 dark:text-white
					   focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
			>
				<option value="">All Status</option>
				<option value="pending">Pending</option>
				<option value="running">Running</option>
				<option value="completed">Completed</option>
				<option value="failed">Failed</option>
				<option value="cancelled">Cancelled</option>
			</select>

			<!-- Auto-refresh toggle -->
			<label class="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
				<input
					type="checkbox"
					bind:checked={autoRefresh}
					class="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
				/>
				Auto-refresh
			</label>

			<!-- Manual refresh -->
			<button
				on:click={fetchJobs}
				disabled={loading}
				class="px-3 py-2 text-sm font-medium text-gray-700 dark:text-gray-200
					   bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600
					   rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700
					   disabled:opacity-50 transition-colors"
			>
				{loading ? 'Loading...' : 'Refresh'}
			</button>
		</div>
	</div>

	<!-- Jobs table -->
	{#if loading && jobs.length === 0}
		<div class="flex items-center justify-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else if jobs.length === 0}
		<div class="text-center py-12 text-gray-500 dark:text-gray-400">
			<div class="text-4xl mb-4">📋</div>
			<p>No processing jobs found</p>
			<p class="text-sm mt-2">Jobs will appear here when you process documents</p>
		</div>
	{:else}
		<div class="overflow-x-auto">
			<table class="w-full text-sm">
				<thead>
					<tr class="border-b border-gray-200 dark:border-gray-700">
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Status</th>
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Progress</th>
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Documents</th>
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Templates</th>
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Created</th>
						<th class="text-left py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Duration</th>
						<th class="text-right py-3 px-4 font-medium text-gray-600 dark:text-gray-400">Actions</th>
					</tr>
				</thead>
				<tbody>
					{#each jobs as job (job.id)}
						<tr class="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50">
							<!-- Status -->
							<td class="py-3 px-4">
								<div class="flex flex-col gap-1">
									<span
										class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium
												{statusColors[job.status] || statusColors.pending}"
									>
										{job.status.charAt(0).toUpperCase() + job.status.slice(1)}
									</span>
									{#if job.status === 'running'}
										<span class="text-xs text-gray-500 dark:text-gray-400">
											{stageNames[job.current_stage] || job.current_stage}
										</span>
									{/if}
								</div>
							</td>

							<!-- Progress -->
							<td class="py-3 px-4">
								<div class="flex items-center gap-2">
									<div class="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
										<div
											class="h-full transition-all duration-300
													{job.status === 'completed' ? 'bg-green-500' :
													 job.status === 'failed' ? 'bg-red-500' :
													 job.status === 'cancelled' ? 'bg-yellow-500' : 'bg-blue-500'}"
											style="width: {job.progress}%"
										></div>
									</div>
									<span class="text-xs text-gray-600 dark:text-gray-400">
										{Math.round(job.progress)}%
									</span>
								</div>
							</td>

							<!-- Documents -->
							<td class="py-3 px-4">
								<span class="text-gray-900 dark:text-white">
									{job.processed_documents}/{job.total_documents}
								</span>
							</td>

							<!-- Templates -->
							<td class="py-3 px-4">
								<div class="flex flex-col">
									<span class="text-gray-900 dark:text-white">
										{job.templates_extracted} extracted
									</span>
									{#if job.templates_saved > 0}
										<span class="text-xs text-green-600 dark:text-green-400">
											{job.templates_saved} saved
										</span>
									{/if}
								</div>
							</td>

							<!-- Created -->
							<td class="py-3 px-4 text-gray-600 dark:text-gray-400">
								{formatDate(job.created_at)}
							</td>

							<!-- Duration -->
							<td class="py-3 px-4 text-gray-600 dark:text-gray-400">
								{formatDuration(job.started_at, job.completed_at)}
							</td>

							<!-- Actions -->
							<td class="py-3 px-4 text-right">
								<div class="flex items-center justify-end gap-2">
									<button
										on:click={() => viewJobDetails(job)}
										class="px-2 py-1 text-xs font-medium text-blue-600 dark:text-blue-400
											   hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded transition-colors"
									>
										Details
									</button>
									{#if job.status === 'running' || job.status === 'pending'}
										<button
											on:click={() => cancelJob(job.id)}
											class="px-2 py-1 text-xs font-medium text-red-600 dark:text-red-400
												   hover:bg-red-50 dark:hover:bg-red-900/30 rounded transition-colors"
										>
											Cancel
										</button>
									{/if}
								</div>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>

		<!-- Pagination -->
		{#if totalJobs > pageSize}
			<div class="flex items-center justify-between mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
				<span class="text-sm text-gray-600 dark:text-gray-400">
					Showing {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, totalJobs)} of {totalJobs}
				</span>
				<div class="flex gap-2">
					<button
						on:click={prevPage}
						disabled={page === 1}
						class="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded
							   hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50
							   text-gray-700 dark:text-gray-200 transition-colors"
					>
						Previous
					</button>
					<button
						on:click={nextPage}
						disabled={page * pageSize >= totalJobs}
						class="px-3 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded
							   hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50
							   text-gray-700 dark:text-gray-200 transition-colors"
					>
						Next
					</button>
				</div>
			</div>
		{/if}
	{/if}
</div>

<!-- Job Detail Modal -->
{#if showDetailModal && selectedJob}
	<div
		class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
		on:click={() => (showDetailModal = false)}
		on:keydown={(e) => e.key === 'Escape' && (showDetailModal = false)}
		role="dialog"
		tabindex="-1"
	>
		<div
			class="bg-white dark:bg-gray-900 rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] overflow-hidden"
			on:click|stopPropagation
			on:keydown|stopPropagation
			role="document"
		>
			<!-- Modal Header -->
			<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
				<div>
					<h3 class="text-lg font-semibold text-gray-900 dark:text-white">Job Details</h3>
					<p class="text-sm text-gray-500 dark:text-gray-400 font-mono">{selectedJob.id}</p>
				</div>
				<button
					on:click={() => (showDetailModal = false)}
					class="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Modal Content -->
			<div class="p-4 overflow-y-auto max-h-[60vh]">
				<!-- Status & Progress -->
				<div class="grid grid-cols-2 gap-4 mb-6">
					<div class="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Status</div>
						<span
							class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium
									{statusColors[selectedJob.status] || statusColors.pending}"
						>
							{selectedJob.status.charAt(0).toUpperCase() + selectedJob.status.slice(1)}
						</span>
					</div>
					<div class="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Progress</div>
						<div class="flex items-center gap-2">
							<div class="flex-1 h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
								<div
									class="h-full bg-blue-500 transition-all"
									style="width: {selectedJob.progress}%"
								></div>
							</div>
							<span class="text-sm font-medium text-gray-900 dark:text-white">
								{Math.round(selectedJob.progress)}%
							</span>
						</div>
					</div>
				</div>

				<!-- Statistics -->
				<div class="grid grid-cols-3 gap-4 mb-6">
					<div class="text-center p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-2xl font-bold text-gray-900 dark:text-white">
							{selectedJob.processed_documents}/{selectedJob.total_documents}
						</div>
						<div class="text-sm text-gray-500 dark:text-gray-400">Documents</div>
					</div>
					<div class="text-center p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-2xl font-bold text-gray-900 dark:text-white">
							{selectedJob.templates_extracted}
						</div>
						<div class="text-sm text-gray-500 dark:text-gray-400">Extracted</div>
					</div>
					<div class="text-center p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
						<div class="text-2xl font-bold text-green-600 dark:text-green-400">
							{selectedJob.templates_saved}
						</div>
						<div class="text-sm text-gray-500 dark:text-gray-400">Saved</div>
					</div>
				</div>

				<!-- Timestamps -->
				<div class="space-y-2 mb-6">
					<div class="flex justify-between text-sm">
						<span class="text-gray-500 dark:text-gray-400">Created:</span>
						<span class="text-gray-900 dark:text-white">{formatDate(selectedJob.created_at)}</span>
					</div>
					<div class="flex justify-between text-sm">
						<span class="text-gray-500 dark:text-gray-400">Started:</span>
						<span class="text-gray-900 dark:text-white">{formatDate(selectedJob.started_at)}</span>
					</div>
					<div class="flex justify-between text-sm">
						<span class="text-gray-500 dark:text-gray-400">Completed:</span>
						<span class="text-gray-900 dark:text-white">{formatDate(selectedJob.completed_at)}</span>
					</div>
					<div class="flex justify-between text-sm">
						<span class="text-gray-500 dark:text-gray-400">Duration:</span>
						<span class="text-gray-900 dark:text-white">
							{formatDuration(selectedJob.started_at, selectedJob.completed_at)}
						</span>
					</div>
				</div>

				<!-- Current Stage (if running) -->
				{#if selectedJob.status === 'running'}
					<div class="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg mb-6">
						<div class="text-sm text-blue-700 dark:text-blue-300">
							Current Stage: <strong>{stageNames[selectedJob.current_stage] || selectedJob.current_stage}</strong>
						</div>
					</div>
				{/if}

				<!-- Errors -->
				{#if selectedJob.errors && selectedJob.errors.length > 0}
					<div class="mt-4">
						<div class="text-sm font-medium text-red-600 dark:text-red-400 mb-2">
							Errors ({selectedJob.errors.length})
						</div>
						<div class="bg-red-50 dark:bg-red-900/20 rounded-lg p-3 max-h-32 overflow-y-auto">
							{#each selectedJob.errors as error}
								<div class="text-sm text-red-700 dark:text-red-300 mb-1">{error}</div>
							{/each}
						</div>
					</div>
				{/if}

				<!-- Document IDs -->
				<div class="mt-4">
					<div class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
						Document IDs ({selectedJob.document_ids.length})
					</div>
					<div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 max-h-32 overflow-y-auto">
						{#each selectedJob.document_ids as docId}
							<div class="text-xs font-mono text-gray-600 dark:text-gray-400 mb-1">{docId}</div>
						{/each}
					</div>
				</div>
			</div>

			<!-- Modal Footer -->
			<div class="flex justify-end gap-2 p-4 border-t border-gray-200 dark:border-gray-700">
				{#if selectedJob.status === 'running' || selectedJob.status === 'pending'}
					<button
						on:click={() => {
							cancelJob(selectedJob.id);
							showDetailModal = false;
						}}
						class="px-4 py-2 text-sm font-medium text-white bg-red-600 hover:bg-red-700
							   rounded-lg transition-colors"
					>
						Cancel Job
					</button>
				{/if}
				<button
					on:click={() => (showDetailModal = false)}
					class="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-200
						   bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700
						   rounded-lg transition-colors"
				>
					Close
				</button>
			</div>
		</div>
	</div>
{/if}
