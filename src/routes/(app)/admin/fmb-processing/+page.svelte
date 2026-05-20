<script lang="ts">
	/**
	 * FMB Processing Admin Page
	 *
	 * Admin panel for Oracle Forms Builder XML processing pipeline.
	 * Features:
	 * - Upload XML files to RAGFlow
	 * - Browse and select documents
	 * - Start SQL extraction pipeline
	 * - View and approve extracted templates
	 */

	import FMBUploadTab from '$lib/components/fmb/FMBUploadTab.svelte';
	import FMBTemplatesTab from '$lib/components/fmb/FMBTemplatesTab.svelte';
	import FMBJobsTab from '$lib/components/fmb/FMBJobsTab.svelte';

	type TabType = 'upload' | 'templates' | 'jobs';
	let activeTab: TabType = 'upload';
</script>

<svelte:head>
	<title>FMB Processing - Open WebUI</title>
</svelte:head>

<div class="fmb-admin-container max-w-7xl mx-auto">
	<!-- Header -->
	<div class="p-6 pb-0">
		<h1 class="text-2xl font-bold text-gray-900 dark:text-white mb-2">FMB Processing Pipeline</h1>
		<p class="text-gray-600 dark:text-gray-400 mb-4">
			Extract SQL templates from Oracle Forms Builder XML files
		</p>
	</div>

	<!-- Tab Navigation -->
	<div class="px-6">
		<div class="border-b border-gray-200 dark:border-gray-700">
			<nav class="flex gap-4" aria-label="Tabs">
				<button
					on:click={() => (activeTab = 'upload')}
					class="py-3 px-4 font-medium text-sm transition-colors relative {activeTab === 'upload'
						? 'text-blue-600 dark:text-blue-400'
						: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
				>
					<span class="flex items-center gap-2">
						📤 Upload & Process
					</span>
					{#if activeTab === 'upload'}
						<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 dark:bg-blue-400"></div>
					{/if}
				</button>

				<button
					on:click={() => (activeTab = 'templates')}
					class="py-3 px-4 font-medium text-sm transition-colors relative {activeTab === 'templates'
						? 'text-blue-600 dark:text-blue-400'
						: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
				>
					<span class="flex items-center gap-2">
						📝 SQL Templates
					</span>
					{#if activeTab === 'templates'}
						<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 dark:bg-blue-400"></div>
					{/if}
				</button>

				<button
					on:click={() => (activeTab = 'jobs')}
					class="py-3 px-4 font-medium text-sm transition-colors relative {activeTab === 'jobs'
						? 'text-blue-600 dark:text-blue-400'
						: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
				>
					<span class="flex items-center gap-2">
						⚙️ Processing Jobs
					</span>
					{#if activeTab === 'jobs'}
						<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 dark:bg-blue-400"></div>
					{/if}
				</button>
			</nav>
		</div>
	</div>

	<!-- Tab Content -->
	<div class="tab-content">
		{#if activeTab === 'upload'}
			<FMBUploadTab />
		{:else if activeTab === 'templates'}
			<FMBTemplatesTab />
		{:else if activeTab === 'jobs'}
			<FMBJobsTab />
		{/if}
	</div>
</div>

<style>
	.fmb-admin-container {
		min-height: calc(100vh - 100px);
	}
</style>
