<script lang="ts">
	/**
	 * VannaAI Training Admin Page
	 *
	 * Admin panel for monitoring and controlling VannaAI training
	 * Two main tabs:
	 * - Dashboard: Schema-based DDL training with real-time progress
	 * - Q&A Manager: Manage Q&A training pairs
	 */

	import VannaTrainingDashboard from '$lib/components/vanna/VannaTrainingDashboard.svelte';
	import VannaQAManager from '$lib/components/vanna/VannaQAManager.svelte';

	type TabType = 'dashboard' | 'qa-manager';
	let activeTab: TabType = 'qa-manager';
</script>

<svelte:head>
	<title>VannaAI Training - Open WebUI</title>
</svelte:head>

<div class="vanna-admin-container max-w-7xl mx-auto">
	<!-- Header -->
	<div class="p-6 pb-0">
		<h1 class="text-2xl font-bold text-gray-900 dark:text-white mb-2">VannaAI Training</h1>
		<p class="text-gray-600 dark:text-gray-400 mb-4">
			Train VannaAI for natural language to SQL generation
		</p>
	</div>

	<!-- Tab Navigation -->
	<div class="px-6">
		<div class="border-b border-gray-200 dark:border-gray-700">
			<nav class="flex gap-4" aria-label="Tabs">
				<button
					on:click={() => (activeTab = 'qa-manager')}
					class="py-3 px-4 font-medium text-sm transition-colors relative {activeTab === 'qa-manager'
						? 'text-blue-600 dark:text-blue-400'
						: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
				>
					<span class="flex items-center gap-2">
						📝 Q&A Manager
					</span>
					{#if activeTab === 'qa-manager'}
						<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 dark:bg-blue-400"></div>
					{/if}
				</button>

				<button
					on:click={() => (activeTab = 'dashboard')}
					class="py-3 px-4 font-medium text-sm transition-colors relative {activeTab === 'dashboard'
						? 'text-blue-600 dark:text-blue-400'
						: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
				>
					<span class="flex items-center gap-2">
						📊 Training Dashboard
					</span>
					{#if activeTab === 'dashboard'}
						<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 dark:bg-blue-400"></div>
					{/if}
				</button>
			</nav>
		</div>
	</div>

	<!-- Tab Content -->
	<div class="tab-content">
		{#if activeTab === 'qa-manager'}
			<VannaQAManager />
		{:else if activeTab === 'dashboard'}
			<VannaTrainingDashboard />
		{/if}
	</div>
</div>

<style>
	.vanna-admin-container {
		min-height: calc(100vh - 100px);
	}
</style>
