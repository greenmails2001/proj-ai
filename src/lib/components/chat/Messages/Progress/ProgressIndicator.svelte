<script lang="ts">
	/**
	 * ProgressIndicator - Main container for Claude Code-style progress display
	 *
	 * Orchestrates display of:
	 * - Thinking time indicator (top)
	 * - List of tool calls (stacked in order)
	 *
	 * Features:
	 * - Auto-scroll to latest tool
	 * - Collapse when streaming completes
	 * - Smooth transitions
	 */

	import { onMount, onDestroy } from 'svelte';
	import { slide } from 'svelte/transition';
	import type { ProgressEvent, ToolCallState, ThinkingState } from '$lib/stores/progressEvents';
	import {
		getMessageToolCalls,
		getMessageThinking,
		hasActiveTools,
		completeAllActiveTools
	} from '$lib/stores/progressEvents';
	import ToolCallProgress from './ToolCallProgress.svelte';
	import ThinkingIndicator from './ThinkingIndicator.svelte';

	// Props
	export let messageId: string;
	export let events: ProgressEvent[] = [];
	export let isStreaming: boolean = false;
	export let autoCollapse: boolean = true; // Auto-collapse when streaming completes

	// State
	let isExpanded = true;
	let containerRef: HTMLDivElement;

	// Derived stores
	$: toolCallsStore = getMessageToolCalls(messageId);
	$: thinkingStore = getMessageThinking(messageId);
	$: hasActiveToolsStore = hasActiveTools(messageId);

	// Auto-collapse when streaming completes (with delay)
	$: if (!isStreaming && autoCollapse && $toolCallsStore.length > 0 && !$hasActiveToolsStore) {
		setTimeout(() => {
			isExpanded = false;
		}, 2000);
	}

	// Auto-expand when streaming starts
	$: if (isStreaming && !isExpanded) {
		isExpanded = true;
	}

	// Complete all active tools when streaming ends
	$: if (!isStreaming && messageId) {
		completeAllActiveTools(messageId);
	}

	// Auto-scroll to latest tool
	function scrollToLatest() {
		if (containerRef) {
			const lastTool = containerRef.querySelector('.tool-call-progress:last-child');
			if (lastTool) {
				lastTool.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
			}
		}
	}

	// Watch for new tool calls and scroll
	$: if ($toolCallsStore.length > 0 && isExpanded) {
		setTimeout(scrollToLatest, 100);
	}

	// Toggle expand/collapse
	function toggleExpanded() {
		isExpanded = !isExpanded;
	}

	// Get summary text
	function getSummaryText(
		toolCalls: ToolCallState[],
		thinking: ThinkingState | null,
		isStreaming: boolean
	): string {
		if (isStreaming) {
			return 'In progress...';
		}

		const completedTools = toolCalls.filter(t => !t.isActive).length;
		const totalTools = toolCalls.length;

		if (totalTools === 0 && thinking && thinking.totalMs > 0) {
			return thinking.formatted;
		}

		if (totalTools > 0) {
			return `${completedTools}/${totalTools} tools completed`;
		}

		return 'No progress events';
	}

	// Check if we should show the component
	$: shouldShow = isStreaming || $toolCallsStore.length > 0 || ($thinkingStore && $thinkingStore.totalMs > 0);
</script>

{#if shouldShow}
	<div class="progress-indicator mb-3" bind:this={containerRef}>
		<!-- Header Button (collapsible) -->
		<button
			type="button"
			class="w-full flex items-center gap-2 px-3 py-2
			       bg-gray-50 dark:bg-gray-800/50
			       hover:bg-gray-100 dark:hover:bg-gray-800
			       border border-gray-200 dark:border-gray-700
			       rounded-lg transition-colors text-left"
			on:click={toggleExpanded}
		>
			<!-- Expand/Collapse Icon -->
			<div class="flex-shrink-0 w-5 h-5 flex items-center justify-center">
				{#if isStreaming}
					<!-- Spinning icon during streaming -->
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
				Tool Execution Progress
			</span>

			<!-- Summary -->
			<span class="text-xs text-gray-500 dark:text-gray-400">
				{getSummaryText($toolCallsStore, $thinkingStore, isStreaming)}
			</span>

			<!-- Active indicator -->
			{#if $hasActiveToolsStore}
				<span class="flex items-center gap-1">
					<span class="inline-block w-1.5 h-1.5 bg-yellow-500 rounded-full animate-pulse"></span>
				</span>
			{/if}
		</button>

		<!-- Expanded Content -->
		{#if isExpanded}
			<div class="mt-2 ml-2" transition:slide={{ duration: 200 }}>
				<!-- Thinking Indicator (top) -->
				{#if $thinkingStore}
					<ThinkingIndicator
						thinkingState={$thinkingStore}
						isActive={$thinkingStore.isActive}
					/>
				{/if}

				<!-- Tool Calls List -->
				{#if $toolCallsStore.length > 0}
					<div class="tool-calls-container">
						{#each $toolCallsStore as toolCall (toolCall.id)}
							<ToolCallProgress {toolCall} isActive={toolCall.isActive} />
						{/each}
					</div>
				{:else if isStreaming}
					<!-- Default message when streaming but no tools yet -->
					<div class="py-2 pl-4 text-sm text-gray-500 dark:text-gray-400 shimmer">
						Initializing...
					</div>
				{/if}
			</div>
		{/if}
	</div>
{/if}

<style>
	.progress-indicator {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	.tool-calls-container {
		max-height: 400px;
		overflow-y: auto;
		scroll-behavior: smooth;
	}

	/* Scrollbar styling */
	.tool-calls-container::-webkit-scrollbar {
		width: 6px;
	}

	.tool-calls-container::-webkit-scrollbar-track {
		background: transparent;
	}

	.tool-calls-container::-webkit-scrollbar-thumb {
		background: rgba(156, 163, 175, 0.3);
		border-radius: 3px;
	}

	.tool-calls-container::-webkit-scrollbar-thumb:hover {
		background: rgba(156, 163, 175, 0.5);
	}

	/* Shimmer animation for loading */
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
		0% {
			background-position: 200% 0;
		}
		100% {
			background-position: -200% 0;
		}
	}
</style>
