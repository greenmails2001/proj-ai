<script lang="ts">
	/**
	 * ThinkingIndicator - Claude Code-style thinking/cogitation time display
	 *
	 * Display format:
	 * ✻ Cogitated for 2m 15s
	 *
	 * Features:
	 * - Shimmer animation while thinking
	 * - Format time as "Xs" or "Xm Ys"
	 * - Auto-hide when inactive and time is 0
	 */

	import type { ThinkingState } from '$lib/stores/progressEvents';

	// Props
	export let thinkingState: ThinkingState | null = null;
	export let isActive: boolean = false;

	// Format thinking time
	function formatThinkingTime(ms: number): string {
		const seconds = Math.floor(ms / 1000);
		if (seconds < 60) {
			return `${seconds}s`;
		}
		const minutes = Math.floor(seconds / 60);
		const remainingSeconds = seconds % 60;
		return `${minutes}m ${remainingSeconds}s`;
	}

	// Get formatted text
	$: formattedText = thinkingState?.formatted ||
		(thinkingState?.totalMs ? `✻ Cogitated for ${formatThinkingTime(thinkingState.totalMs)}` : '');

	// Show if active or has time
	$: shouldShow = isActive || (thinkingState && thinkingState.totalMs > 0);
</script>

{#if shouldShow}
	<div class="thinking-indicator mb-2">
		<div
			class="inline-flex items-center gap-2 px-3 py-1.5
			       bg-purple-50 dark:bg-purple-900/20
			       border border-purple-200 dark:border-purple-800
			       rounded-lg"
		>
			<!-- Thinking Icon -->
			<span
				class="flex-shrink-0 text-purple-600 dark:text-purple-400
				       {isActive ? 'thinking-pulse' : ''}"
			>
				✻
			</span>

			<!-- Thinking Text -->
			<span
				class="text-sm font-medium text-purple-700 dark:text-purple-300
				       {isActive ? 'shimmer' : ''}"
			>
				{#if isActive}
					Cogitating...
				{:else}
					{formattedText}
				{/if}
			</span>

			<!-- Active indicator -->
			{#if isActive}
				<span class="flex items-center gap-1">
					<span class="inline-block w-1.5 h-1.5 bg-purple-500 rounded-full animate-pulse"></span>
				</span>
			{/if}
		</div>
	</div>
{/if}

<style>
	.thinking-indicator {
		animation: thinking-appear 0.3s ease-out;
	}

	@keyframes thinking-appear {
		from {
			opacity: 0;
			transform: translateY(-4px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	/* Shimmer animation for active thinking */
	.shimmer {
		animation: shimmer 2s infinite;
		background: linear-gradient(
			90deg,
			currentColor 0%,
			rgba(147, 51, 234, 0.5) 50%,
			currentColor 100%
		);
		background-size: 200% 100%;
		-webkit-background-clip: text;
		background-clip: text;
	}

	@keyframes shimmer {
		0% {
			background-position: 200% 0;
		}
		100% {
			background-position: -200% 0;
		}
	}

	/* Pulse animation for thinking icon */
	.thinking-pulse {
		animation: thinking-pulse 2s infinite;
	}

	@keyframes thinking-pulse {
		0%,
		100% {
			opacity: 1;
			transform: scale(1);
		}
		50% {
			opacity: 0.6;
			transform: scale(1.1);
		}
	}
</style>
