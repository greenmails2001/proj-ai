<script lang="ts">
	/**
	 * VannaProgressBar Component
	 *
	 * Displays a progress bar with percentage and optional label
	 */

	export let label: string = '';
	export let progress: number = 0; // 0-100
	export let showPercentage: boolean = true;
	export let animated: boolean = false;
	export let status: string = 'info'; // 'info', 'success', 'warning', 'error'

	// Ensure progress is in valid range
	$: safeProgress = Math.min(100, Math.max(0, progress));

	// Status colors
	$: statusColor = {
		info: 'bg-blue-500',
		success: 'bg-green-500',
		warning: 'bg-yellow-500',
		error: 'bg-red-500'
	}[status] || 'bg-blue-500';
</script>

<div class="vanna-progress-bar">
	{#if label}
		<div class="flex justify-between mb-1">
			<span class="text-sm font-medium text-gray-700 dark:text-gray-300">{label}</span>
			{#if showPercentage}
				<span class="text-sm font-medium text-gray-700 dark:text-gray-300">{safeProgress}%</span>
			{/if}
		</div>
	{/if}

	<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2.5">
		<div
			class="h-2.5 rounded-full transition-all duration-500 {statusColor} {animated
				? 'progress-animated'
				: ''}"
			style="width: {safeProgress}%"
		/>
	</div>
</div>

<style>
	@keyframes progress-shimmer {
		0% {
			background-position: -200% 0;
		}
		100% {
			background-position: 200% 0;
		}
	}

	.progress-animated {
		background-size: 200% 100%;
		background-image: linear-gradient(
			90deg,
			currentColor 0%,
			rgba(255, 255, 255, 0.3) 50%,
			currentColor 100%
		);
		animation: progress-shimmer 2s infinite;
	}
</style>
