<script lang="ts">
	/**
	 * StepTimeline - Vertical Timeline with Dots & Connecting Lines
	 *
	 * Design: Similar to NeurIPS 2025 reasoning progress
	 * - Vertical line connecting steps
	 * - Dots indicating step status (pending/active/completed)
	 * - Minimal, elegant dark theme design
	 *
	 * Usage:
	 * <StepTimeline steps={[
	 *   { id: '1', title: 'Analyzing query', status: 'completed' },
	 *   { id: '2', title: 'Generating SQL', status: 'in_progress' },
	 *   { id: '3', title: 'Executing query', status: 'pending' }
	 * ]} />
	 */
	import { fade, slide } from 'svelte/transition';
	import { flip } from 'svelte/animate';

	// Types
	export interface TimelineStep {
		id: string;
		title: string;
		description?: string;
		status: 'pending' | 'in_progress' | 'completed' | 'failed';
		agent?: string;  // Agent name (e.g., "Planner", "DataAgent")
		duration?: number;  // Duration in ms
		timestamp?: string;
	}

	// Props
	export let steps: TimelineStep[] = [];
	export let compact: boolean = false;  // Compact mode for sidebar
	export let showTimestamp: boolean = false;
	export let animated: boolean = true;

	// Reactive
	$: activeIndex = steps.findIndex(s => s.status === 'in_progress');
	$: completedCount = steps.filter(s => s.status === 'completed').length;
	$: totalSteps = steps.length;

	// Get dot color based on status
	function getDotColor(status: TimelineStep['status'], isActive: boolean): string {
		if (isActive) return 'bg-green-500 shadow-lg shadow-green-500/50';
		switch (status) {
			case 'completed': return 'bg-green-500';
			case 'in_progress': return 'bg-green-500 animate-pulse shadow-lg shadow-green-500/50';
			case 'failed': return 'bg-red-500';
			default: return 'bg-gray-600';
		}
	}

	// Get line color (connecting line between dots)
	function getLineColor(currentStatus: TimelineStep['status'], nextStatus?: TimelineStep['status']): string {
		if (currentStatus === 'completed') {
			return 'bg-green-500/60';
		}
		return 'bg-gray-700';
	}

	// Format duration
	function formatDuration(ms: number): string {
		if (ms < 1000) return `${ms}ms`;
		return `${(ms / 1000).toFixed(1)}s`;
	}
</script>

{#if steps.length > 0}
	<div
		class="step-timeline relative {compact ? 'py-2' : 'py-4'}"
		class:compact
	>
		<!-- Timeline Container -->
		<div class="relative flex flex-col">
			{#each steps as step, index (step.id)}
				<div
					class="timeline-item relative flex items-start {compact ? 'mb-3' : 'mb-6'}"
					class:last={index === steps.length - 1}
					animate:flip={{ duration: animated ? 300 : 0 }}
				>
					<!-- Dot & Line Column -->
					<div class="flex flex-col items-center mr-3 relative">
						<!-- Dot -->
						<div
							class="timeline-dot w-3 h-3 rounded-full z-10 transition-all duration-300
							       {getDotColor(step.status, activeIndex === index)}"
							class:ring-2={step.status === 'in_progress'}
							class:ring-green-500/30={step.status === 'in_progress'}
						>
							{#if step.status === 'in_progress'}
								<!-- Pulse ring for active step -->
								<div class="absolute inset-0 rounded-full bg-green-500 animate-ping opacity-40"></div>
							{/if}
						</div>

						<!-- Connecting Line (not for last item) -->
						{#if index < steps.length - 1}
							<div
								class="timeline-line w-0.5 flex-1 min-h-[24px] mt-1 transition-colors duration-300
								       {getLineColor(step.status, steps[index + 1]?.status)}"
							></div>
						{/if}
					</div>

					<!-- Content Column -->
					<div class="flex-1 min-w-0 {compact ? '-mt-0.5' : '-mt-1'}">
						<!-- Title Row -->
						<div class="flex items-center gap-2 flex-wrap">
							<!-- Agent Badge (optional) -->
							{#if step.agent && !compact}
								<span class="text-[10px] px-1.5 py-0.5 rounded bg-gray-800 text-gray-400 font-mono">
									{step.agent}
								</span>
							{/if}

							<!-- Title -->
							<span
								class="text-sm font-medium transition-colors duration-200
								       {step.status === 'completed' ? 'text-green-400' : ''}
								       {step.status === 'in_progress' ? 'text-white' : ''}
								       {step.status === 'pending' ? 'text-gray-500' : ''}
								       {step.status === 'failed' ? 'text-red-400' : ''}"
							>
								{step.title}
							</span>

							<!-- Duration Badge -->
							{#if step.duration && step.status === 'completed'}
								<span class="text-[10px] text-gray-500">
									{formatDuration(step.duration)}
								</span>
							{/if}

							<!-- Status indicator for in_progress -->
							{#if step.status === 'in_progress'}
								<span class="flex items-center gap-1 text-[10px] text-green-400">
									<span class="inline-block w-1 h-1 bg-green-400 rounded-full animate-pulse"></span>
									running
								</span>
							{/if}
						</div>

						<!-- Description (if not compact) -->
						{#if step.description && !compact}
							<p
								class="text-xs text-gray-500 mt-1 leading-relaxed"
								transition:slide={{ duration: 150 }}
							>
								{step.description}
							</p>
						{/if}

						<!-- Timestamp -->
						{#if showTimestamp && step.timestamp}
							<span class="text-[10px] text-gray-600 mt-0.5 block">
								{step.timestamp}
							</span>
						{/if}
					</div>
				</div>
			{/each}
		</div>

		<!-- Progress Summary (optional, shown at bottom) -->
		{#if !compact && totalSteps > 0}
			<div class="mt-2 pt-2 border-t border-gray-800 flex items-center justify-between text-[10px] text-gray-500">
				<span>{completedCount}/{totalSteps} completed</span>
				{#if activeIndex >= 0}
					<span class="text-green-400">Step {activeIndex + 1} active</span>
				{/if}
			</div>
		{/if}
	</div>
{/if}

<style>
	.step-timeline {
		/* Dark theme optimized */
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	.timeline-dot {
		position: relative;
		flex-shrink: 0;
	}

	.timeline-line {
		/* Smooth gradient for line */
	}

	/* Compact mode adjustments */
	.step-timeline.compact .timeline-item {
		margin-bottom: 0.5rem;
	}

	.step-timeline.compact .timeline-dot {
		width: 8px;
		height: 8px;
	}

	.step-timeline.compact .timeline-line {
		min-height: 16px;
	}

	/* Animation for new steps */
	@keyframes step-appear {
		from {
			opacity: 0;
			transform: translateX(-10px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	.timeline-item {
		animation: step-appear 0.3s ease-out;
	}
</style>
