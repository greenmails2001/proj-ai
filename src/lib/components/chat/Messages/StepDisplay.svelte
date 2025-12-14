<script context="module" lang="ts">
	/**
	 * StepDisplay - N-Step expand/collapse display with Timeline (NeurIPS 2025 style)
	 *
	 * Features:
	 * - Shows step count badge (e.g., "9-Step Analysis Steps")
	 * - Click to expand/collapse step details
	 * - Timeline with dots + connecting lines
	 * - Claude-style spinner for in_progress steps
	 * - Smooth animations
	 */

	// Types - exported for use in other components
	export interface Step {
		id: string;
		number: number;
		title: string;
		description?: string;
		status?: 'pending' | 'in_progress' | 'completed' | 'failed';
		icon?: string;
	}
</script>

<script lang="ts">
	import { slide } from 'svelte/transition';
	import ClaudeSpinner from '$lib/components/icons/ClaudeSpinner.svelte';

	// Props
	export let steps: Step[] = [];
	export let title = 'Steps';

	// State
	let isExpanded = false;

	// Reactive: count completed steps
	$: completedCount = steps.filter(s => s.status === 'completed').length;
	$: inProgressCount = steps.filter(s => s.status === 'in_progress').length;

	// Get dot color based on status
	function getDotClass(status: Step['status']): string {
		switch (status) {
			case 'completed': return 'bg-green-500';
			case 'in_progress': return 'bg-green-500 ring-2 ring-green-500/30';
			case 'failed': return 'bg-red-500';
			default: return 'bg-gray-400 dark:bg-gray-500';
		}
	}

	// Get line color (connecting line between dots)
	function getLineClass(status: Step['status']): string {
		if (status === 'completed') {
			return 'bg-green-500/40';
		}
		return 'bg-gray-300 dark:bg-gray-600';
	}

	// Status colors for text
	function getStatusColor(status: Step['status']): string {
		switch (status) {
			case 'completed': return 'text-green-600 dark:text-green-400';
			case 'in_progress': return 'text-green-600 dark:text-green-400';
			case 'failed': return 'text-red-600 dark:text-red-400';
			default: return 'text-gray-400 dark:text-gray-500';
		}
	}

	// Status icons
	function getStatusIcon(status: Step['status']): string {
		switch (status) {
			case 'completed': return '✓';
			case 'in_progress': return '●';
			case 'failed': return '✕';
			default: return '○';
		}
	}
</script>

{#if steps.length > 0}
	<div class="step-display mb-2">
		<!-- Header Button -->
		<button
			type="button"
			class="flex items-center gap-2 px-3 py-1.5 text-sm
			       bg-gray-50 dark:bg-gray-800/50 hover:bg-gray-100 dark:hover:bg-gray-800
			       border border-gray-200 dark:border-gray-700
			       rounded-lg transition-colors cursor-pointer"
			on:click={() => isExpanded = !isExpanded}
		>
			<!-- Expand/Collapse Icon -->
			<svg
				class="w-3.5 h-3.5 text-gray-500 dark:text-gray-400 transition-transform duration-200
				       {isExpanded ? 'rotate-90' : ''}"
				xmlns="http://www.w3.org/2000/svg"
				fill="none"
				viewBox="0 0 24 24"
				stroke="currentColor"
				stroke-width="2"
			>
				<path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
			</svg>

			<!-- Step Badge -->
			<span class="px-2 py-0.5 bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300 rounded-full text-xs font-medium">
				{steps.length}-Step
			</span>

			<!-- Title -->
			<span class="text-gray-700 dark:text-gray-300 font-medium">
				{title}
			</span>

			<!-- Completion status -->
			<span class="text-xs text-gray-500 dark:text-gray-500">
				({completedCount}/{steps.length})
			</span>

			<!-- In progress indicator - Claude-style spinner -->
			{#if inProgressCount > 0}
				<span class="flex items-center justify-center w-4 h-4">
					<ClaudeSpinner size="16px" color="#D97757" />
				</span>
			{/if}
		</button>

		<!-- Expanded Content with Timeline -->
		{#if isExpanded}
			<div
				class="mt-2 timeline-container"
				transition:slide={{ duration: 200 }}
			>
				{#each steps as step, idx}
					<div class="timeline-item flex items-stretch gap-2 {idx !== steps.length - 1 ? 'mb-1' : ''}">
						<!-- Dot & Line Column -->
						<div class="flex flex-col items-center">
							<!-- Dot or Claude Spinner -->
							<div class="pt-1.5 px-1">
								{#if step.status === 'in_progress'}
									<!-- Claude-style spinner for active step -->
									<span class="flex items-center justify-center w-4 h-4">
										<ClaudeSpinner size="16px" color="#D97757" />
									</span>
								{:else}
									<!-- Static dot for completed/pending/failed -->
									<span class="relative flex size-2.5 rounded-full justify-center items-center">
										<span
											class="relative inline-flex size-2.5 rounded-full transition-colors duration-300 {getDotClass(step.status)}"
										></span>
									</span>
								{/if}
							</div>

							<!-- Connecting Line (not for last item) -->
							{#if idx < steps.length - 1}
								<div
									class="w-[1px] flex-1 min-h-[16px] transition-colors duration-300 {getLineClass(step.status)}"
								></div>
							{/if}
						</div>

						<!-- Content Column -->
						<div class="flex-1 min-w-0 pb-1">
							<div class="flex items-center gap-2">
								<!-- Step Number Badge -->
								<span class="flex-shrink-0 w-5 h-5 flex items-center justify-center text-[10px] font-medium rounded bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
									{step.number}
								</span>

								<!-- Step Title -->
								<span class="text-sm font-medium {getStatusColor(step.status)}">
									{step.title}
								</span>

								<!-- Status Icon -->
								<span class="{getStatusColor(step.status)} text-xs">
									{getStatusIcon(step.status)}
								</span>
							</div>

							<!-- Step Description -->
							{#if step.description}
								<p class="text-xs text-gray-500 dark:text-gray-400 mt-0.5 ml-7 leading-relaxed">
									{step.description}
								</p>
							{/if}
						</div>
					</div>
				{/each}
			</div>
		{/if}
	</div>
{/if}

<style>
	.step-display {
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
</style>
