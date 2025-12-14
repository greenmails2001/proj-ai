<script lang="ts">
	/**
	 * Claude-style Streaming Indicator
	 *
	 * Beautiful typing animation with:
	 * - 3 bouncing dots
	 * - Gradient glow effect
	 * - Smooth pulsing animation
	 */

	export let variant: 'dots' | 'bar' | 'pulse' = 'dots';
	export let size: 'sm' | 'md' | 'lg' = 'md';
	export let label: string = '';
</script>

{#if variant === 'dots'}
	<!-- Claude-style bouncing dots -->
	<div class="claude-streaming-dots flex items-center gap-1.5 {size === 'sm' ? 'scale-75' : size === 'lg' ? 'scale-125' : ''}">
		{#if label}
			<span class="text-xs text-gray-500 dark:text-gray-400 mr-2 animate-pulse">{label}</span>
		{/if}
		<span class="dot dot-1"></span>
		<span class="dot dot-2"></span>
		<span class="dot dot-3"></span>
	</div>

{:else if variant === 'bar'}
	<!-- Streaming progress bar -->
	<div class="claude-streaming-bar w-full h-1 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
		<div class="streaming-progress"></div>
	</div>

{:else if variant === 'pulse'}
	<!-- Pulsing glow indicator -->
	<div class="claude-streaming-pulse {size === 'sm' ? 'w-2 h-2' : size === 'lg' ? 'w-4 h-4' : 'w-3 h-3'}">
		<span class="pulse-ring"></span>
		<span class="pulse-core"></span>
	</div>
{/if}

<style>
	/* Bouncing dots animation */
	.dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
		box-shadow: 0 0 10px rgba(99, 102, 241, 0.5);
		animation: bounce 1.4s ease-in-out infinite;
	}

	.dot-1 { animation-delay: 0s; }
	.dot-2 { animation-delay: 0.2s; }
	.dot-3 { animation-delay: 0.4s; }

	@keyframes bounce {
		0%, 60%, 100% {
			transform: translateY(0);
			opacity: 1;
		}
		30% {
			transform: translateY(-12px);
			opacity: 0.7;
		}
	}

	/* Streaming progress bar */
	.streaming-progress {
		height: 100%;
		width: 30%;
		background: linear-gradient(90deg,
			transparent 0%,
			#6366f1 25%,
			#8b5cf6 50%,
			#6366f1 75%,
			transparent 100%
		);
		border-radius: 9999px;
		animation: stream-slide 1.5s ease-in-out infinite;
	}

	@keyframes stream-slide {
		0% {
			transform: translateX(-100%);
		}
		100% {
			transform: translateX(400%);
		}
	}

	/* Pulsing glow indicator */
	.claude-streaming-pulse {
		position: relative;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.pulse-ring {
		position: absolute;
		width: 100%;
		height: 100%;
		border-radius: 50%;
		background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
		opacity: 0.3;
		animation: pulse-expand 2s ease-out infinite;
	}

	.pulse-core {
		position: relative;
		width: 60%;
		height: 60%;
		border-radius: 50%;
		background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
		box-shadow: 0 0 15px rgba(99, 102, 241, 0.6);
		animation: pulse-glow 1.5s ease-in-out infinite alternate;
	}

	@keyframes pulse-expand {
		0% {
			transform: scale(1);
			opacity: 0.4;
		}
		100% {
			transform: scale(2);
			opacity: 0;
		}
	}

	@keyframes pulse-glow {
		0% {
			box-shadow: 0 0 10px rgba(99, 102, 241, 0.4);
			transform: scale(0.9);
		}
		100% {
			box-shadow: 0 0 25px rgba(139, 92, 246, 0.8);
			transform: scale(1.1);
		}
	}

	/* Theme-aware colors */
	:global(.theme-claude) .dot {
		background: linear-gradient(135deg, #D97706 0%, #EA580C 50%, #F59E0B 100%);
		box-shadow: 0 0 10px rgba(217, 119, 6, 0.5);
	}

	:global(.theme-claude) .streaming-progress {
		background: linear-gradient(90deg,
			transparent 0%,
			#D97706 25%,
			#EA580C 50%,
			#D97706 75%,
			transparent 100%
		);
	}

	:global(.theme-claude) .pulse-ring {
		background: linear-gradient(135deg, #D97706 0%, #EA580C 100%);
	}

	:global(.theme-claude) .pulse-core {
		background: linear-gradient(135deg, #D97706 0%, #EA580C 50%, #F59E0B 100%);
		box-shadow: 0 0 15px rgba(217, 119, 6, 0.6);
	}

	:global(.theme-claude) .pulse-core {
		animation: pulse-glow-claude 1.5s ease-in-out infinite alternate;
	}

	@keyframes pulse-glow-claude {
		0% {
			box-shadow: 0 0 10px rgba(217, 119, 6, 0.4);
			transform: scale(0.9);
		}
		100% {
			box-shadow: 0 0 25px rgba(234, 88, 12, 0.8);
			transform: scale(1.1);
		}
	}
</style>
