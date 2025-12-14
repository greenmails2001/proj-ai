<script lang="ts">
	/**
	 * Claude-style Streaming Skeleton
	 *
	 * Displays a beautiful loading indicator during message streaming.
	 * Features bouncing dots with gradient glow in Claude theme colors.
	 */
	export let size: 'xs' | 'sm' | 'md' | 'lg' = 'md';
	export let variant: 'dots' | 'pulse' | 'thinking' = 'dots';
	export let label: string = '';
</script>

{#if variant === 'dots'}
	<!-- Claude-style bouncing dots -->
	<div class="claude-streaming-indicator flex items-center gap-1.5 my-2 {size === 'sm' ? 'scale-75' : size === 'lg' ? 'scale-125' : size === 'xs' ? 'scale-50' : ''}">
		{#if label}
			<span class="text-xs text-gray-500 dark:text-gray-400 mr-2 animate-pulse">{label}</span>
		{/if}
		<span class="dot dot-1"></span>
		<span class="dot dot-2"></span>
		<span class="dot dot-3"></span>
	</div>

{:else if variant === 'pulse'}
	<!-- Pulsing glow indicator -->
	<div class="claude-pulse-indicator my-2 {size === 'sm' ? 'w-2 h-2' : size === 'lg' ? 'w-4 h-4' : size === 'xs' ? 'w-1.5 h-1.5' : 'w-3 h-3'}">
		<span class="pulse-ring"></span>
		<span class="pulse-core"></span>
	</div>

{:else if variant === 'thinking'}
	<!-- Thinking indicator with text -->
	<div class="claude-thinking-indicator flex items-center gap-2 my-2">
		<div class="thinking-dots flex items-center gap-1">
			<span class="dot dot-1"></span>
			<span class="dot dot-2"></span>
			<span class="dot dot-3"></span>
		</div>
		<span class="thinking-text text-xs text-gray-500 dark:text-gray-400">Thinking</span>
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

	/* Pulsing glow indicator */
	.claude-pulse-indicator {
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

	/* Thinking indicator */
	.claude-thinking-indicator .dot {
		width: 6px;
		height: 6px;
	}

	.thinking-text {
		animation: text-fade 2s ease-in-out infinite;
	}

	@keyframes text-fade {
		0%, 100% { opacity: 0.5; }
		50% { opacity: 1; }
	}

	/* Claude theme colors */
	:global(.theme-claude) .dot {
		background: linear-gradient(135deg, #D97706 0%, #EA580C 50%, #F59E0B 100%);
		box-shadow: 0 0 10px rgba(217, 119, 6, 0.5);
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

	/* Dark mode adjustments */
	:global(.dark) .dot {
		box-shadow: 0 0 15px rgba(99, 102, 241, 0.6);
	}

	:global(.dark.theme-claude) .dot {
		box-shadow: 0 0 15px rgba(217, 119, 6, 0.6);
	}
</style>
