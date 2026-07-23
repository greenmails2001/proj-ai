<script>
	/**
	 * StatusHistory - Enhanced Timeline View for LangGraph Agent Steps
	 *
	 * Features:
	 * - Vertical dots with connecting lines (NeurIPS 2025 style)
	 * - Green dot for completed, pulsing for in_progress, gray for pending
	 * - Agent name badges
	 * - Duration display
	 * - Smooth animations
	 */
	import { getContext } from 'svelte';
	import { slide } from 'svelte/transition';
	import equal from 'fast-deep-equal';
	const i18n = getContext('i18n');

	import StatusItem from './StatusHistory/StatusItem.svelte';

	export let statusHistory = [];
	export let expand = false;

	let showHistory = true;

	$: if (expand) {
		showHistory = true;
	} else {
		showHistory = false;
	}

	let history = [];
	let status = null;

	$: if (history && history.length > 0) {
		status = history.at(-1);
	}

	$: if (!equal(statusHistory, history)) {
		history = statusHistory;
	}

	// Check if currently processing (not done)
	$: isProcessing = status && status.done === false;

	// Get dot color based on status
	function getDotClass(item, isLast) {
		if (item?.done === false) {
			return 'bg-green-500 ring-2 ring-green-500/30';
		}
		if (item?.done === true) {
			return 'bg-green-500';
		}
		return 'bg-gray-500 dark:bg-gray-400';
	}

	// Get line color
	function getLineClass(item) {
		if (item?.done === true) {
			return 'bg-green-500/40';
		}
		return 'bg-gray-300 dark:bg-gray-700';
	}
</script>

{#if history && history.length > 0}
	{#if status?.hidden !== true}
		<div class="status-timeline text-sm flex flex-col w-full">
			{#if showHistory}
				<!-- Timeline View -->
				<div class="timeline-container" transition:slide={{ duration: 200 }}>
					{#each history as item, idx}
						<div class="timeline-item flex items-stretch gap-2 {idx !== history.length - 1 ? 'mb-1' : ''}">
							<!-- Dot & Line Column -->
							<div class="flex flex-col items-center">
								<!-- Dot -->
								<div class="pt-2.5 px-1">
									<span class="relative flex size-2 rounded-full justify-center items-center">
										{#if item?.done === false}
											<!-- Ping animation for active step -->
											<span
												class="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-500 opacity-60"
											></span>
										{/if}
										<span
											class="relative inline-flex size-2 rounded-full transition-colors duration-300 {getDotClass(item, idx === history.length - 1)}"
										></span>
									</span>
								</div>

								<!-- Connecting Line (not for last item) -->
								{#if idx < history.length - 1}
									<div
										class="w-[1px] ml-[0px] flex-1 min-h-[12px] transition-colors duration-300 {getLineClass(item)}"
									></div>
								{/if}
							</div>

							<!-- Content Column -->
							<div class="flex-1 min-w-0 pb-1">
								<StatusItem status={item} done={item?.done ?? true} />
							</div>
						</div>
					{/each}
				</div>
			{:else}
				<!-- Collapsed: Show only current status with toggle -->
				<button
					class="w-full text-left"
					on:click={() => showHistory = true}
				>
					<div class="flex items-start gap-2">
						{#if history.length > 1}
							<div class="pt-2.5 px-1">
								<span class="relative flex size-2 rounded-full justify-center items-center">
									{#if status?.done === false}
										<span
											class="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-500 opacity-60"
										></span>
									{/if}
									<span
										class="relative inline-flex size-2 rounded-full {getDotClass(status, true)}"
									></span>
								</span>
							</div>
						{/if}
						<div class="flex-1">
							<StatusItem {status} />
							{#if history.length > 1}
								<span class="text-xs text-gray-500 dark:text-gray-400 ml-1">
									(+{history.length - 1} more)
								</span>
							{/if}
						</div>
					</div>
				</button>
			{/if}

			<!-- Toggle Button (when expanded) -->
			{#if showHistory && history.length > 1}
				<button
					class="mt-1 text-xs text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 transition-colors"
					on:click={() => showHistory = false}
				>
					Collapse
				</button>
			{/if}
		</div>
	{/if}
{:else if expand}
	<!-- Claude-style thinking animation when no status history but content is empty -->
	<div class="flex items-center gap-3 py-2 text-sm">
		<!-- Green pulsing dot -->
		<div class="relative">
			<span class="relative flex size-2.5 rounded-full justify-center items-center">
				<span
					class="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-500 opacity-60"
				></span>
				<span
					class="relative inline-flex size-2.5 rounded-full bg-green-500"
				></span>
			</span>
		</div>
		<!-- Shimmer text -->
		<div class="shimmer text-gray-600 dark:text-gray-400">
			Đang suy nghĩ...
		</div>
	</div>
{/if}

<style>
	.status-timeline {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	.timeline-item {
		animation: timeline-appear 0.25s ease-out;
	}

	@keyframes timeline-appear {
		from {
			opacity: 0;
			transform: translateX(-6px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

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
</style>
