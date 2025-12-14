<script lang="ts">
	/**
	 * ThoughtProcess - Claude.ai style thinking/streaming display
	 *
	 * Features:
	 * - Collapsible thought process header with expand/collapse toggle
	 * - Blue spinning icon during processing
	 * - Step-by-step display with icons
	 * - Time elapsed indicator
	 * - Timeline view option (vertical dots + connecting lines)
	 */
	import { onMount, onDestroy } from 'svelte';
	import { slide } from 'svelte/transition';

	// Props
	export let steps: Array<{
		id: string;
		description: string;
		status: 'pending' | 'in_progress' | 'completed' | 'failed';
		duration_ms?: number;
		agent?: string;  // Agent name for timeline view
	}> = [];
	export let isProcessing = false;
	export let startTime: number | null = null;
	export let title = 'Thought process';
	export let viewMode: 'list' | 'timeline' = 'timeline';  // NEW: View mode option

	// State
	let isExpanded = true; // Default expanded during processing
	let elapsedSeconds = 0;
	let elapsedInterval: number | null = null;

	// Auto-collapse when processing completes
	$: if (!isProcessing && steps.length > 0) {
		// Delay collapse for user to see final state
		setTimeout(() => {
			isExpanded = false;
		}, 2000);
	}

	// Timer for elapsed time
	$: if (isProcessing && startTime) {
		startElapsedTimer();
	} else {
		stopElapsedTimer();
	}

	function startElapsedTimer() {
		stopElapsedTimer();
		elapsedInterval = setInterval(() => {
			if (startTime) {
				elapsedSeconds = Math.floor((Date.now() - startTime) / 1000);
			}
		}, 1000) as unknown as number;
	}

	function stopElapsedTimer() {
		if (elapsedInterval) {
			clearInterval(elapsedInterval);
			elapsedInterval = null;
		}
	}

	onDestroy(() => {
		stopElapsedTimer();
	});

	function formatElapsed(seconds: number): string {
		if (seconds < 60) return `${seconds}s`;
		const mins = Math.floor(seconds / 60);
		const secs = seconds % 60;
		return `${mins}m ${secs}s`;
	}

	function getStepIcon(status: string): string {
		switch (status) {
			case 'completed': return '✓';
			case 'in_progress': return '●';
			case 'failed': return '✕';
			default: return '○';
		}
	}

	function getStepColor(status: string): string {
		switch (status) {
			case 'completed': return 'text-green-600 dark:text-green-400';
			case 'in_progress': return 'text-blue-600 dark:text-blue-400';
			case 'failed': return 'text-red-600 dark:text-red-400';
			default: return 'text-gray-400 dark:text-gray-500';
		}
	}
</script>

<!-- Thought Process Container -->
<div class="thought-process mb-3">
	<!-- Header - Always visible -->
	<button
		type="button"
		class="w-full flex items-center gap-2 px-3 py-2
		       bg-gray-50 dark:bg-gray-800/50
		       hover:bg-gray-100 dark:hover:bg-gray-800
		       border border-gray-200 dark:border-gray-700
		       rounded-lg transition-colors text-left"
		on:click={() => isExpanded = !isExpanded}
	>
		<!-- Expand/Collapse Icon -->
		<div class="flex-shrink-0 w-5 h-5 flex items-center justify-center">
			{#if isProcessing}
				<!-- Blue spinning icon (Claude.ai style) -->
				<svg
					class="animate-spin h-4 w-4 text-blue-500"
					xmlns="http://www.w3.org/2000/svg"
					fill="none"
					viewBox="0 0 24 24"
				>
					<circle
						class="opacity-25"
						cx="12"
						cy="12"
						r="10"
						stroke="currentColor"
						stroke-width="4"
					></circle>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					></path>
				</svg>
			{:else}
				<!-- Chevron icon -->
				<svg
					class="h-4 w-4 text-gray-500 dark:text-gray-400 transition-transform duration-200
					       {isExpanded ? 'rotate-90' : ''}"
					xmlns="http://www.w3.org/2000/svg"
					fill="none"
					viewBox="0 0 24 24"
					stroke="currentColor"
					stroke-width="2"
				>
					<path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
				</svg>
			{/if}
		</div>

		<!-- Title -->
		<span class="flex-1 text-sm font-medium text-gray-700 dark:text-gray-300">
			{title}
		</span>

		<!-- Elapsed time / Step count -->
		<span class="text-xs text-gray-500 dark:text-gray-400">
			{#if isProcessing}
				{formatElapsed(elapsedSeconds)}
			{:else if steps.length > 0}
				{steps.filter(s => s.status === 'completed').length}/{steps.length} steps
			{/if}
		</span>
	</button>

	<!-- Expanded Content -->
	{#if isExpanded}
		<div
			class="mt-1 ml-2"
			transition:slide={{ duration: 200 }}
		>
			{#if steps.length > 0}
				<!-- TIMELINE VIEW (New - vertical dots with lines) -->
				{#if viewMode === 'timeline'}
					<div class="timeline-view py-2 pl-1">
						{#each steps as step, idx}
							<div class="timeline-item relative flex items-start mb-4 last:mb-0">
								<!-- Dot & Line Column -->
								<div class="flex flex-col items-center mr-3 relative">
									<!-- Dot -->
									<div
										class="w-2.5 h-2.5 rounded-full z-10 transition-all duration-300 flex-shrink-0
										       {step.status === 'completed' ? 'bg-green-500' : ''}
										       {step.status === 'in_progress' ? 'bg-green-500 ring-4 ring-green-500/20' : ''}
										       {step.status === 'pending' ? 'bg-gray-600' : ''}
										       {step.status === 'failed' ? 'bg-red-500' : ''}"
									>
										{#if step.status === 'in_progress'}
											<div class="absolute inset-0 rounded-full bg-green-500 animate-ping opacity-40"></div>
										{/if}
									</div>

									<!-- Connecting Line (not for last item) -->
									{#if idx < steps.length - 1}
										<div
											class="w-0.5 flex-1 min-h-[20px] mt-1 transition-colors duration-300
											       {step.status === 'completed' ? 'bg-green-500/50' : 'bg-gray-700'}"
										></div>
									{/if}
								</div>

								<!-- Content Column -->
								<div class="flex-1 min-w-0 -mt-0.5">
									<div class="flex items-center gap-2 flex-wrap">
										<!-- Agent Badge (optional) -->
										{#if step.agent}
											<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-800 text-gray-400 font-mono">
												{step.agent}
											</span>
										{/if}

										<!-- Description -->
										<span
											class="text-sm transition-colors duration-200
											       {step.status === 'completed' ? 'text-green-400' : ''}
											       {step.status === 'in_progress' ? 'text-white font-medium' : ''}
											       {step.status === 'pending' ? 'text-gray-500' : ''}
											       {step.status === 'failed' ? 'text-red-400' : ''}"
										>
											{step.description}
										</span>

										<!-- Duration Badge -->
										{#if step.duration_ms && step.status === 'completed'}
											<span class="text-[10px] text-gray-500">
												{step.duration_ms < 1000 ? `${step.duration_ms}ms` : `${(step.duration_ms / 1000).toFixed(1)}s`}
											</span>
										{/if}

										<!-- Running indicator -->
										{#if step.status === 'in_progress'}
											<span class="flex items-center gap-1 text-[10px] text-green-400">
												<span class="inline-block w-1 h-1 bg-green-400 rounded-full animate-pulse"></span>
												running
											</span>
										{/if}
									</div>
								</div>
							</div>
						{/each}
					</div>

				<!-- LIST VIEW (Original) -->
				{:else}
					<div class="pl-4 border-l-2 border-gray-200 dark:border-gray-700">
						{#each steps as step, idx}
							<div class="flex items-start gap-2 py-1.5 text-sm">
								<!-- Step icon -->
								<span class="flex-shrink-0 w-4 text-center {getStepColor(step.status)}">
									{#if step.status === 'in_progress'}
										<span class="inline-block animate-pulse">●</span>
									{:else}
										{getStepIcon(step.status)}
									{/if}
								</span>

								<!-- Step description -->
								<span class="flex-1 text-gray-600 dark:text-gray-400
								            {step.status === 'in_progress' ? 'shimmer font-medium' : ''}">
									{step.description}
								</span>

								<!-- Duration if completed -->
								{#if step.duration_ms && step.status === 'completed'}
									<span class="text-xs text-gray-400 dark:text-gray-500">
										{step.duration_ms < 1000
											? `${step.duration_ms}ms`
											: `${(step.duration_ms / 1000).toFixed(1)}s`}
									</span>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			{:else if isProcessing}
				<!-- Default thinking message -->
				<div class="py-2 pl-4 text-sm text-gray-500 dark:text-gray-400 shimmer">
					Đang suy nghĩ...
				</div>
			{/if}
		</div>
	{/if}
</div>

<style>
	.shimmer {
		animation: shimmer 2s infinite;
		background: linear-gradient(
			90deg,
			currentColor 0%,
			rgba(156, 163, 175, 0.5) 50%,
			currentColor 100%
		);
		background-size: 200% 100%;
		-webkit-background-clip: text;
		background-clip: text;
	}

	@keyframes shimmer {
		0% { background-position: 200% 0; }
		100% { background-position: -200% 0; }
	}

	/* Timeline view styles */
	.timeline-view {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	.timeline-item {
		animation: step-appear 0.3s ease-out;
	}

	.timeline-item:last-child {
		margin-bottom: 0;
	}

	@keyframes step-appear {
		from {
			opacity: 0;
			transform: translateX(-8px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}
</style>
