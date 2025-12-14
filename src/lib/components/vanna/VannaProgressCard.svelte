<script lang="ts">
	/**
	 * VannaProgressCard Component
	 *
	 * Summary card showing title, value, total, and progress
	 */

	import VannaProgressBar from './VannaProgressBar.svelte';

	export let title: string;
	export let value: number = 0;
	export let total: number = 0;
	export let progress: number = 0;
	export let icon: string = '';
	export let status: string = 'info';

	$: displayValue = total > 0 ? `${value}/${total}` : value.toString();
</script>

<div class="vanna-progress-card">
	<div
		class="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 border border-gray-200 dark:border-gray-700 hover:shadow-lg transition-shadow"
	>
		<div class="flex items-center justify-between mb-4">
			<h3 class="text-sm font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wide">
				{title}
			</h3>
			{#if icon}
				<span class="text-2xl">{icon}</span>
			{/if}
		</div>

		<div class="mb-4">
			<div class="text-3xl font-bold text-gray-900 dark:text-white">
				{displayValue}
			</div>
		</div>

		<VannaProgressBar {progress} {status} showPercentage={true} animated={progress > 0 && progress < 100} />
	</div>
</div>
