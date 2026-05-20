<script lang="ts">
	/**
	 * ToolCallProgress - Claude Code-style tool call display
	 *
	 * Display format:
	 * ● vanna_generate_sql("Show employees...")
	 *  ⎿ SELECT * FROM employees WHERE dept_id = 10 in 2.3s
	 *
	 * Features:
	 * - Spinning indicator while active
	 * - Show input preview (truncated)
	 * - Show result and duration when complete
	 * - Green checkmark for success, red X for error
	 */

	import type { ToolCallState } from '$lib/stores/progressEvents';

	// Props
	export let toolCall: ToolCallState;
	export let isActive: boolean = true;

	// Format duration for display
	function formatDuration(ms: number | undefined): string {
		if (!ms) return '';
		if (ms < 1000) return `${ms}ms`;
		return `${(ms / 1000).toFixed(1)}s`;
	}

	// Get status color
	function getStatusColor(success: boolean | undefined): string {
		if (success === true) return 'text-green-500 dark:text-green-400';
		if (success === false) return 'text-red-500 dark:text-red-400';
		return 'text-yellow-500 dark:text-yellow-400';
	}

	// Get status icon
	function getStatusIcon(success: boolean | undefined, isActive: boolean): string {
		if (isActive) return '●';
		if (success === true) return '✓';
		if (success === false) return '✕';
		return '○';
	}
</script>

<div class="tool-call-progress font-mono text-sm mb-1">
	<!-- Tool Start Line -->
	<div class="flex items-start gap-2">
		<!-- Status Icon -->
		<span
			class="flex-shrink-0 w-4 flex items-center justify-center {getStatusColor(toolCall.success)}"
		>
			{#if toolCall.isActive}
				<!-- Spinning indicator -->
				<span class="inline-block animate-pulse">●</span>
			{:else}
				{getStatusIcon(toolCall.success, toolCall.isActive)}
			{/if}
		</span>

		<!-- Tool Name & Input -->
		<span class="flex-1 text-gray-700 dark:text-gray-300">
			<span class="font-semibold">{toolCall.name}</span>
			{#if toolCall.inputPreview}
				<span class="text-gray-500 dark:text-gray-400">("{toolCall.inputPreview}")</span>
			{/if}
		</span>

		<!-- Active indicator -->
		{#if toolCall.isActive}
			<span class="flex items-center gap-1 text-xs text-yellow-500 dark:text-yellow-400">
				<span class="inline-block w-1.5 h-1.5 bg-yellow-500 rounded-full animate-pulse"></span>
				running
			</span>
		{/if}
	</div>

	<!-- Tool Result Line (when completed) -->
	{#if !toolCall.isActive && (toolCall.outputSummary || toolCall.error)}
		<div class="flex items-start gap-2 mt-0.5 ml-4">
			<!-- Corner connector -->
			<span class="flex-shrink-0 w-4 text-gray-400 dark:text-gray-600">⎿</span>

			<!-- Output Summary -->
			<div class="flex-1">
				{#if toolCall.error}
					<!-- Error message -->
					<span class="text-red-500 dark:text-red-400 text-xs">
						Error: {toolCall.error}
					</span>
				{:else if toolCall.outputSummary}
					<!-- Success output -->
					<span class="text-gray-600 dark:text-gray-400">
						{toolCall.outputSummary}
					</span>
					{#if toolCall.durationMs}
						<span class="text-gray-500 dark:text-gray-500 text-xs ml-2">
							in {formatDuration(toolCall.durationMs)}
						</span>
					{/if}
				{/if}
			</div>
		</div>
	{/if}
</div>

<style>
	.tool-call-progress {
		animation: tool-appear 0.2s ease-out;
	}

	@keyframes tool-appear {
		from {
			opacity: 0;
			transform: translateX(-4px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	/* Smooth color transitions */
	.tool-call-progress span {
		transition: color 0.2s ease;
	}
</style>
