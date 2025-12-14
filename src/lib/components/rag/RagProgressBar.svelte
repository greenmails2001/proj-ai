<script lang="ts">
	/**
	 * RAG Progress Bar Component
	 *
	 * Displays upload/chunking progress with status-based colors.
	 * Follows N9 UI standards for RAG document management.
	 */

	export let label: string = 'Progress';
	export let progress: number = 0; // 0-100
	export let status: string = 'pending'; // pending, uploading, chunking, complete, failed
	export let showPercentage: boolean = true;
	export let animated: boolean = true;

	// Status-based colors
	const statusColors: Record<string, string> = {
		pending: 'bg-gray-400',
		uploading: 'bg-blue-500',
		uploaded: 'bg-cyan-500',
		parsing: 'bg-yellow-500',
		chunking: 'bg-orange-500',
		complete: 'bg-green-500',
		failed: 'bg-red-500'
	};

	// Status icons
	const statusIcons: Record<string, string> = {
		pending: '⏳',
		uploading: '⬆️',
		uploaded: '✅',
		parsing: '📄',
		chunking: '🧩',
		complete: '✔️',
		failed: '❌'
	};

	$: barColor = statusColors[status] || statusColors.pending;
	$: statusIcon = statusIcons[status] || statusIcons.pending;
	$: progressClamped = Math.min(100, Math.max(0, progress));
</script>

<div class="rag-progress-bar">
	<div class="flex items-center justify-between mb-1">
		<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
			{statusIcon}
			{label}
		</span>
		{#if showPercentage}
			<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
				{progressClamped.toFixed(0)}%
			</span>
		{/if}
	</div>

	<div class="w-full bg-gray-200 rounded-full h-2.5 dark:bg-gray-700">
		<div
			class="h-2.5 rounded-full {barColor} {animated ? 'transition-all duration-300' : ''}"
			style="width: {progressClamped}%"
		/>
	</div>
</div>

<style>
	.rag-progress-bar {
		width: 100%;
	}
</style>
