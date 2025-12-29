<script lang="ts">
	/**
	 * VannaQAManager Component
	 *
	 * Manages VannaAI Q&A training pairs:
	 * - View training statistics
	 * - List/filter Q&A pairs with pagination
	 * - Add new Q&A pairs (single or batch)
	 * - Delete Q&A pairs
	 * - Load predefined business Q&A pairs
	 * - Test SQL generation
	 */

	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import VannaStatusBadge from './VannaStatusBadge.svelte';
	import VannaProgressBar from './VannaProgressBar.svelte';

	// State
	let trainingStats: any = null;
	let trainingData: any[] = [];
	let totalItems = 0;
	let currentPage = 1;
	let pageSize = 20;
	let filterType: string | null = null;
	let loading = false;
	let loadingStats = false;
	let loadingBusinessQA = false;

	// Form state
	let showAddForm = false;
	let newQuestion = '';
	let newSQL = '';
	let addingPair = false;

	// SQL Generator state
	let testQuestion = '';
	let generatedSQL = '';
	let generating = false;
	let selectedSchema = 'TEST';

	// Fetch training stats
	async function fetchStats() {
		loadingStats = true;
		try {
			const response = await fetch('/api/vanna/train/status');
			if (response.ok) {
				trainingStats = await response.json();
			}
		} catch (error) {
			console.error('Failed to fetch stats:', error);
			toast.error('Failed to fetch training statistics');
		} finally {
			loadingStats = false;
		}
	}

	// Fetch training data
	async function fetchData() {
		loading = true;
		try {
			let url = `/api/vanna/train/data?page=${currentPage}&page_size=${pageSize}`;
			if (filterType) {
				url += `&training_type=${filterType}`;
			}

			const response = await fetch(url);
			if (response.ok) {
				const data = await response.json();
				trainingData = data.items || [];
				totalItems = data.total || 0;
			}
		} catch (error) {
			console.error('Failed to fetch data:', error);
			toast.error('Failed to fetch training data');
		} finally {
			loading = false;
		}
	}

	// Add Q&A pair
	async function addQAPair() {
		if (!newQuestion.trim() || !newSQL.trim()) {
			toast.error('Please enter both question and SQL');
			return;
		}

		addingPair = true;
		try {
			const response = await fetch('/api/vanna/train/qa', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					question: newQuestion.trim(),
					sql: newSQL.trim()
				})
			});

			if (response.ok) {
				toast.success('Q&A pair added successfully');
				newQuestion = '';
				newSQL = '';
				showAddForm = false;
				await fetchStats();
				await fetchData();
			} else {
				const error = await response.json();
				toast.error(`Failed to add Q&A pair: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error adding Q&A pair:', error);
			toast.error('Failed to add Q&A pair');
		} finally {
			addingPair = false;
		}
	}

	// Delete training item
	async function deleteItem(id: string) {
		if (!confirm('Are you sure you want to delete this training item?')) {
			return;
		}

		try {
			const response = await fetch(`/api/vanna/train/${id}`, {
				method: 'DELETE'
			});

			if (response.ok) {
				toast.success('Training item deleted');
				await fetchStats();
				await fetchData();
			} else {
				const error = await response.json();
				toast.error(`Failed to delete: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error deleting item:', error);
			toast.error('Failed to delete training item');
		}
	}

	// Load business Q&A pairs
	async function loadBusinessQA() {
		if (!confirm('Load 49 Vietnamese ERP business Q&A pairs? This may take a moment.')) {
			return;
		}

		loadingBusinessQA = true;
		try {
			const response = await fetch('/api/vanna/train/business-qa', {
				method: 'POST'
			});

			if (response.ok) {
				const result = await response.json();
				toast.success(`Loaded ${result.added || 0} business Q&A pairs`);
				await fetchStats();
				await fetchData();
			} else {
				const error = await response.json();
				toast.error(`Failed to load business Q&A: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error loading business Q&A:', error);
			toast.error('Failed to load business Q&A pairs');
		} finally {
			loadingBusinessQA = false;
		}
	}

	// Generate SQL from question
	async function generateSQL() {
		if (!testQuestion.trim()) {
			toast.error('Please enter a question');
			return;
		}

		generating = true;
		generatedSQL = '';
		try {
			const response = await fetch('/api/vanna/generate', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					question: testQuestion.trim(),
					schema: selectedSchema
				})
			});

			if (response.ok) {
				const result = await response.json();
				generatedSQL = result.sql || result.generated_sql || 'No SQL generated';
				if (result.error) {
					toast.warning(result.error);
				}
			} else {
				const error = await response.json();
				toast.error(`Generation failed: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error generating SQL:', error);
			toast.error('Failed to generate SQL');
		} finally {
			generating = false;
		}
	}

	// Pagination (1-based)
	function nextPage() {
		if (currentPage * pageSize < totalItems) {
			currentPage++;
			fetchData();
		}
	}

	function prevPage() {
		if (currentPage > 1) {
			currentPage--;
			fetchData();
		}
	}

	// Filter change
	function setFilter(type: string | null) {
		filterType = type;
		currentPage = 1;
		fetchData();
	}

	onMount(() => {
		fetchStats();
		fetchData();
	});
</script>

<div class="vanna-qa-manager p-4 space-y-6">
	<!-- Stats Cards -->
	<div class="grid grid-cols-1 md:grid-cols-4 gap-4">
		<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Total Items</span>
				<span class="text-2xl">📊</span>
			</div>
			<div class="text-2xl font-bold text-gray-900 dark:text-white mt-2">
				{loadingStats ? '...' : (trainingStats?.total_items || 0)}
			</div>
		</div>

		<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">DDL Tables</span>
				<span class="text-2xl">🗃️</span>
			</div>
			<div class="text-2xl font-bold text-blue-600 dark:text-blue-400 mt-2">
				{loadingStats ? '...' : (trainingStats?.ddl_count || 0)}
			</div>
		</div>

		<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">SQL Examples</span>
				<span class="text-2xl">📝</span>
			</div>
			<div class="text-2xl font-bold text-green-600 dark:text-green-400 mt-2">
				{loadingStats ? '...' : (trainingStats?.sql_count || trainingStats?.sql_examples_count || 0)}
			</div>
		</div>

		<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between">
				<span class="text-gray-600 dark:text-gray-400 text-sm">Schema</span>
				<span class="text-2xl">🏛️</span>
			</div>
			<div class="text-2xl font-bold text-purple-600 dark:text-purple-400 mt-2">
				{loadingStats ? '...' : (trainingStats?.schema || 'TEST')}
			</div>
		</div>
	</div>

	<!-- Action Buttons -->
	<div class="flex flex-wrap gap-3">
		<button
			on:click={() => (showAddForm = !showAddForm)}
			class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors flex items-center gap-2"
		>
			{showAddForm ? '✕ Cancel' : '➕ Add Q&A Pair'}
		</button>

		<button
			on:click={loadBusinessQA}
			disabled={loadingBusinessQA}
			class="px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors flex items-center gap-2"
		>
			{#if loadingBusinessQA}
				<span class="animate-spin">⏳</span> Loading...
			{:else}
				🇻🇳 Load Business Q&A (49)
			{/if}
		</button>

		<button
			on:click={() => { fetchStats(); fetchData(); }}
			disabled={loading || loadingStats}
			class="px-4 py-2 bg-gray-600 hover:bg-gray-700 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors flex items-center gap-2"
		>
			🔄 Refresh
		</button>
	</div>

	<!-- Add Q&A Form -->
	{#if showAddForm}
		<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6 border border-gray-200 dark:border-gray-700">
			<h3 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">Add New Q&A Pair</h3>

			<div class="space-y-4">
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						Question (Vietnamese)
					</label>
					<input
						type="text"
						bind:value={newQuestion}
						placeholder="Danh sách các dự án đang hoạt động"
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						SQL Query
					</label>
					<textarea
						bind:value={newSQL}
						placeholder="SELECT * FROM PROJECTS WHERE STATUS = 'ACTIVE'"
						rows="4"
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white font-mono text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					></textarea>
				</div>

				<button
					on:click={addQAPair}
					disabled={addingPair || !newQuestion.trim() || !newSQL.trim()}
					class="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors"
				>
					{addingPair ? 'Adding...' : 'Add Q&A Pair'}
				</button>
			</div>
		</div>
	{/if}

	<!-- SQL Generator Test -->
	<div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6 border border-gray-200 dark:border-gray-700">
		<h3 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">🧪 Test SQL Generation</h3>

		<div class="space-y-4">
			<div class="flex gap-4">
				<div class="flex-1">
					<input
						type="text"
						bind:value={testQuestion}
						placeholder="Enter a question in Vietnamese..."
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>
				<select
					bind:value={selectedSchema}
					class="px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
				>
					<option value="TEST">TEST</option>
					<option value="APPFIN">APPFIN</option>
				</select>
				<button
					on:click={generateSQL}
					disabled={generating || !testQuestion.trim()}
					class="px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors"
				>
					{generating ? '⏳ Generating...' : '⚡ Generate SQL'}
				</button>
			</div>

			{#if generatedSQL}
				<div class="bg-gray-50 dark:bg-gray-900 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
					<div class="flex items-center justify-between mb-2">
						<span class="text-sm font-medium text-gray-600 dark:text-gray-400">Generated SQL:</span>
						<button
							on:click={() => navigator.clipboard.writeText(generatedSQL)}
							class="text-xs px-2 py-1 bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600"
						>
							📋 Copy
						</button>
					</div>
					<pre class="text-sm text-gray-900 dark:text-white font-mono whitespace-pre-wrap overflow-x-auto">{generatedSQL}</pre>
				</div>
			{/if}
		</div>
	</div>

	<!-- Filter Tabs -->
	<div class="flex gap-2 border-b border-gray-200 dark:border-gray-700">
		<button
			on:click={() => setFilter(null)}
			class="px-4 py-2 font-medium transition-colors {filterType === null
				? 'text-blue-600 border-b-2 border-blue-600'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
		>
			All ({totalItems})
		</button>
		<button
			on:click={() => setFilter('ddl')}
			class="px-4 py-2 font-medium transition-colors {filterType === 'ddl'
				? 'text-blue-600 border-b-2 border-blue-600'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
		>
			DDL
		</button>
		<button
			on:click={() => setFilter('sql')}
			class="px-4 py-2 font-medium transition-colors {filterType === 'sql'
				? 'text-blue-600 border-b-2 border-blue-600'
				: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
		>
			SQL/Q&A
		</button>
	</div>

	<!-- Training Data Table -->
	<div class="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden">
		{#if loading}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				<span class="animate-spin inline-block">⏳</span> Loading training data...
			</div>
		{:else if trainingData.length === 0}
			<div class="p-8 text-center text-gray-500 dark:text-gray-400">
				No training data found.
			</div>
		{:else}
			<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
				<thead class="bg-gray-50 dark:bg-gray-900">
					<tr>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">ID</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Type</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Question/Content</th>
						<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">Actions</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
					{#each trainingData as item}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
							<td class="px-4 py-3 text-sm font-mono text-gray-600 dark:text-gray-400">
								{item.id?.substring(0, 8) || '-'}...
							</td>
							<td class="px-4 py-3">
								<VannaStatusBadge status={item.training_data_type || item.type || 'unknown'} />
							</td>
							<td class="px-4 py-3 text-sm text-gray-900 dark:text-white max-w-md">
								<div class="truncate" title={item.question || item.content || '-'}>
									{item.question || item.content?.substring(0, 100) || '-'}
								</div>
							</td>
							<td class="px-4 py-3">
								<button
									on:click={() => deleteItem(item.id)}
									class="text-red-600 hover:text-red-800 dark:text-red-400 dark:hover:text-red-300 text-sm font-medium"
								>
									🗑️ Delete
								</button>
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		{/if}

		<!-- Pagination -->
		<div class="px-4 py-3 bg-gray-50 dark:bg-gray-900 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
			<div class="text-sm text-gray-600 dark:text-gray-400">
				Showing {(currentPage - 1) * pageSize + 1} - {Math.min(currentPage * pageSize, totalItems)} of {totalItems}
			</div>
			<div class="flex gap-2">
				<button
					on:click={prevPage}
					disabled={currentPage <= 1}
					class="px-3 py-1 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded disabled:opacity-50 hover:bg-gray-300 dark:hover:bg-gray-600"
				>
					← Prev
				</button>
				<button
					on:click={nextPage}
					disabled={currentPage * pageSize >= totalItems}
					class="px-3 py-1 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded disabled:opacity-50 hover:bg-gray-300 dark:hover:bg-gray-600"
				>
					Next →
				</button>
			</div>
		</div>
	</div>
</div>
