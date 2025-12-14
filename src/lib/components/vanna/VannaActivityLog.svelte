<script lang="ts">
	/**
	 * VannaActivityLog Component
	 *
	 * Displays recent training events in a scrollable log
	 */

	import { onMount } from 'svelte';

	export let events: Array<{
		timestamp: string;
		stage: string;
		schema?: string;
		level: string;
		message: string;
	}> = [];

	export let maxEvents: number = 10;
	export let autoScroll: boolean = true;

	let logContainer: HTMLDivElement;

	// Auto-scroll to bottom when new events arrive
	$: if (autoScroll && logContainer) {
		setTimeout(() => {
			logContainer.scrollTop = logContainer.scrollHeight;
		}, 100);
	}

	// Event level icons and colors
	const levelConfig = {
		info: { icon: 'ℹ️', color: 'text-blue-600 dark:text-blue-400' },
		success: { icon: '✅', color: 'text-green-600 dark:text-green-400' },
		warning: { icon: '⚠️', color: 'text-yellow-600 dark:text-yellow-400' },
		error: { icon: '❌', color: 'text-red-600 dark:text-red-400' }
	};

	// Format timestamp
	function formatTime(timestamp: string): string {
		const date = new Date(timestamp);
		return date.toLocaleTimeString('en-US', {
			hour: '2-digit',
			minute: '2-digit',
			second: '2-digit'
		});
	}

	// Get recent events (last N)
	$: recentEvents = events.slice(-maxEvents).reverse();
</script>

<div class="vanna-activity-log">
	<div
		class="bg-white dark:bg-gray-800 rounded-lg shadow-md border border-gray-200 dark:border-gray-700"
	>
		<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
			<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300">Recent Activity</h3>
		</div>

		<div bind:this={logContainer} class="overflow-y-auto max-h-64 p-4 space-y-2">
			{#if recentEvents.length === 0}
				<div class="text-center text-gray-500 dark:text-gray-400 py-8">
					<p>No events yet</p>
				</div>
			{:else}
				{#each recentEvents as event}
					<div class="flex items-start gap-2 text-sm">
						<span class="text-xs text-gray-500 dark:text-gray-400 font-mono whitespace-nowrap">
							{formatTime(event.timestamp)}
						</span>

						<span class="flex-shrink-0">
							{levelConfig[event.level]?.icon || '•'}
						</span>

						<span class={levelConfig[event.level]?.color || 'text-gray-700 dark:text-gray-300'}>
							{#if event.schema}
								<span class="font-semibold">[{event.schema}]</span>
							{/if}
							{event.message}
						</span>
					</div>
				{/each}
			{/if}
		</div>

		{#if events.length > maxEvents}
			<div class="px-4 py-2 border-t border-gray-200 dark:border-gray-700 text-center">
				<span class="text-xs text-gray-500 dark:text-gray-400">
					Showing {maxEvents} of {events.length} events
				</span>
			</div>
		{/if}
	</div>
</div>

<style>
	.overflow-y-auto {
		scrollbar-width: thin;
		scrollbar-color: rgba(156, 163, 175, 0.5) transparent;
	}

	.overflow-y-auto::-webkit-scrollbar {
		width: 6px;
	}

	.overflow-y-auto::-webkit-scrollbar-track {
		background: transparent;
	}

	.overflow-y-auto::-webkit-scrollbar-thumb {
		background-color: rgba(156, 163, 175, 0.5);
		border-radius: 3px;
	}
</style>
