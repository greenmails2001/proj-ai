<script lang="ts">
	/**
	 * ProgressPanel - Phase 11D Enhanced Progress Display
	 * =====================================================
	 *
	 * Comprehensive progress panel with:
	 * - Tool execution progress (Claude Code style)
	 * - LLM token streaming
	 * - ReAct pattern display (Thought/Action/Observation)
	 * - Step progress tracking
	 * - Thinking time indicator
	 * - Error display
	 *
	 * Author: N9 AI Team
	 * Version: 1.0.0
	 * Created: 2026-01-29
	 * Phase: 11D - Frontend ProgressPanel
	 */

	import { onMount, onDestroy } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import { streamState, tokenBuffer, reactEvents } from '$lib/services/SSEStreamService';
	import {
		getMessageToolCalls,
		getMessageThinking,
		hasActiveTools,
		completeAllActiveTools
	} from '$lib/stores/progressEvents';
	import ToolCallProgress from './ToolCallProgress.svelte';
	import ThinkingIndicator from './ThinkingIndicator.svelte';
	import ClaudeStreamingIndicator from '../ClaudeStreamingIndicator.svelte';

	// Props
	export let messageId: string;
	export let isStreaming: boolean = false;
	export let autoCollapse: boolean = true;
	export let showReact: boolean = true;
	export let showTokens: boolean = true;
	export let compact: boolean = false;

	// State
	let isExpanded = true;
	let activeTab: 'progress' | 'react' | 'tokens' = 'progress';
	let containerRef: HTMLDivElement;

	// Derived stores
	$: toolCallsStore = getMessageToolCalls(messageId);
	$: thinkingStore = getMessageThinking(messageId);
	$: hasActiveToolsStore = hasActiveTools(messageId);

	// Auto-collapse when streaming completes (with delay)
	$: if (!isStreaming && autoCollapse && $toolCallsStore.length > 0 && !$hasActiveToolsStore) {
		setTimeout(() => {
			isExpanded = false;
		}, 3000);
	}

	// Auto-expand when streaming starts
	$: if (isStreaming && !isExpanded) {
		isExpanded = true;
	}

	// Complete all active tools when streaming ends
	$: if (!isStreaming && messageId) {
		completeAllActiveTools(messageId);
	}

	// Format duration
	function formatDuration(ms: number): string {
		if (ms < 1000) return `${ms}ms`;
		if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
		const min = Math.floor(ms / 60000);
		const sec = Math.floor((ms % 60000) / 1000);
		return `${min}m ${sec}s`;
	}

	// Get summary stats
	function getStats(
		toolCalls: any[],
		thinking: any,
		state: any
	): { tools: number; tokens: number; duration: string } {
		const completedTools = toolCalls.filter((t) => !t.isActive).length;
		const totalDuration = state.eventCount > 0 ? Date.now() - (toolCalls[0]?.startTime || Date.now()) : 0;

		return {
			tools: completedTools,
			tokens: state.tokensReceived || 0,
			duration: totalDuration > 0 ? formatDuration(totalDuration) : '--'
		};
	}

	// Toggle expand/collapse
	function toggleExpanded() {
		isExpanded = !isExpanded;
	}

	// Check if we should show the component
	$: shouldShow =
		isStreaming ||
		$toolCallsStore.length > 0 ||
		($thinkingStore && $thinkingStore.totalMs > 0) ||
		$reactEvents.length > 0 ||
		$tokenBuffer.length > 0;

	// Get stats
	$: stats = getStats($toolCallsStore, $thinkingStore, $streamState);

	// Tab counts
	$: toolCount = $toolCallsStore.length;
	$: reactCount = $reactEvents.length;
	$: tokenCount = $tokenBuffer.length;
</script>

{#if shouldShow}
	<div class="progress-panel mb-4" bind:this={containerRef} transition:fade={{ duration: 200 }}>
		<!-- Header -->
		<div
			class="panel-header flex items-center gap-2 px-3 py-2
                   bg-gradient-to-r from-gray-50 to-gray-100
                   dark:from-gray-800/60 dark:to-gray-800/40
                   border border-gray-200 dark:border-gray-700
                   {isExpanded ? 'rounded-t-lg border-b-0' : 'rounded-lg'}
                   cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-800
                   transition-all"
			on:click={toggleExpanded}
			on:keypress={(e) => e.key === 'Enter' && toggleExpanded()}
			role="button"
			tabindex="0"
		>
			<!-- Status Icon -->
			<div class="flex-shrink-0 w-6 h-6 flex items-center justify-center">
				{#if isStreaming || $hasActiveToolsStore}
					<ClaudeStreamingIndicator variant="pulse" size="sm" />
				{:else}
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
				{#if $streamState.pattern}
					<span class="text-purple-600 dark:text-purple-400">{$streamState.pattern}</span>
				{:else}
					Progress
				{/if}
			</span>

			<!-- Quick Stats -->
			<div class="flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400">
				{#if stats.tools > 0}
					<span class="flex items-center gap-1">
						<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
							/>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
							/>
						</svg>
						{stats.tools}
					</span>
				{/if}

				{#if stats.tokens > 0}
					<span class="flex items-center gap-1">
						<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M7 8h10M7 12h4m1 8l-4-4H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-3l-4 4z"
							/>
						</svg>
						{stats.tokens}
					</span>
				{/if}

				<span class="text-gray-400 dark:text-gray-500">{stats.duration}</span>
			</div>

			<!-- Active indicator -->
			{#if $hasActiveToolsStore || isStreaming}
				<span
					class="inline-block w-2 h-2 bg-green-500 rounded-full animate-pulse"
					title="Active"
				></span>
			{/if}
		</div>

		<!-- Expanded Content -->
		{#if isExpanded}
			<div
				class="panel-content border border-t-0 border-gray-200 dark:border-gray-700
                       rounded-b-lg bg-white dark:bg-gray-900/50"
				transition:slide={{ duration: 200 }}
			>
				<!-- Tabs (if multiple content types) -->
				{#if (showReact && reactCount > 0) || (showTokens && tokenCount > 0)}
					<div class="tab-bar flex border-b border-gray-200 dark:border-gray-700">
						<button
							class="tab px-4 py-2 text-xs font-medium transition-colors
                                   {activeTab === 'progress'
								? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500'
								: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
							on:click={() => (activeTab = 'progress')}
						>
							Progress {#if toolCount > 0}<span class="ml-1 text-gray-400">({toolCount})</span>{/if}
						</button>

						{#if showReact && reactCount > 0}
							<button
								class="tab px-4 py-2 text-xs font-medium transition-colors
                                       {activeTab === 'react'
									? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500'
									: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
								on:click={() => (activeTab = 'react')}
							>
								ReAct <span class="ml-1 text-gray-400">({reactCount})</span>
							</button>
						{/if}

						{#if showTokens && tokenCount > 0}
							<button
								class="tab px-4 py-2 text-xs font-medium transition-colors
                                       {activeTab === 'tokens'
									? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500'
									: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
								on:click={() => (activeTab = 'tokens')}
							>
								Tokens <span class="ml-1 text-gray-400">({tokenCount})</span>
							</button>
						{/if}
					</div>
				{/if}

				<!-- Tab Content -->
				<div class="tab-content p-3 max-h-80 overflow-y-auto">
					<!-- Progress Tab -->
					{#if activeTab === 'progress'}
						<!-- Thinking Indicator -->
						{#if $thinkingStore}
							<ThinkingIndicator thinkingState={$thinkingStore} isActive={$thinkingStore.isActive} />
						{/if}

						<!-- Tool Calls -->
						{#if $toolCallsStore.length > 0}
							<div class="tool-calls-list space-y-1">
								{#each $toolCallsStore as toolCall (toolCall.id)}
									<ToolCallProgress {toolCall} isActive={toolCall.isActive} />
								{/each}
							</div>
						{:else if isStreaming}
							<div class="text-sm text-gray-500 dark:text-gray-400 py-2 animate-pulse">
								Initializing workflow...
							</div>
						{:else}
							<div class="text-sm text-gray-400 dark:text-gray-500 py-2">No progress events</div>
						{/if}

						<!-- Error Display -->
						{#if $streamState.error}
							<div
								class="mt-3 p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded text-sm text-red-600 dark:text-red-400"
							>
								<span class="font-medium">Error:</span>
								{$streamState.error}
							</div>
						{/if}
					{/if}

					<!-- ReAct Tab -->
					{#if activeTab === 'react'}
						<div class="react-events space-y-2">
							{#each $reactEvents as event, idx (idx)}
								<div
									class="react-event p-2 rounded-lg text-sm
                                           {event.type === 'thought'
										? 'bg-blue-50 dark:bg-blue-900/20 border-l-4 border-blue-400'
										: event.type === 'action'
											? 'bg-green-50 dark:bg-green-900/20 border-l-4 border-green-400'
											: 'bg-yellow-50 dark:bg-yellow-900/20 border-l-4 border-yellow-400'}"
									transition:slide={{ duration: 150 }}
								>
									<div class="flex items-center gap-2 mb-1">
										<span
											class="font-medium text-xs uppercase tracking-wide
                                                   {event.type === 'thought'
												? 'text-blue-600 dark:text-blue-400'
												: event.type === 'action'
													? 'text-green-600 dark:text-green-400'
													: 'text-yellow-600 dark:text-yellow-400'}"
										>
											{#if event.type === 'thought'}
												💭 Thought
											{:else if event.type === 'action'}
												⚡ Action
											{:else}
												👁 Observation
											{/if}
											{#if event.iteration}
												<span class="text-gray-400 ml-1">#{event.iteration}</span>
											{/if}
										</span>
									</div>
									<div class="text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
										{event.content}
									</div>
								</div>
							{/each}
						</div>
					{/if}

					<!-- Tokens Tab -->
					{#if activeTab === 'tokens'}
						<div class="token-stream font-mono text-sm text-gray-700 dark:text-gray-300">
							{#if $tokenBuffer.length > 0}
								<div class="whitespace-pre-wrap">
									{$tokenBuffer.join('')}
									{#if isStreaming}
										<span class="inline-block w-2 h-4 bg-purple-500 animate-pulse ml-0.5"></span>
									{/if}
								</div>
							{:else}
								<div class="text-gray-400 dark:text-gray-500">No tokens received</div>
							{/if}
						</div>
					{/if}
				</div>
			</div>
		{/if}
	</div>
{/if}

<style>
	.progress-panel {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	/* Scrollbar styling */
	.tab-content::-webkit-scrollbar {
		width: 6px;
	}

	.tab-content::-webkit-scrollbar-track {
		background: transparent;
	}

	.tab-content::-webkit-scrollbar-thumb {
		background: rgba(156, 163, 175, 0.3);
		border-radius: 3px;
	}

	.tab-content::-webkit-scrollbar-thumb:hover {
		background: rgba(156, 163, 175, 0.5);
	}

	/* Tab transitions */
	.tab {
		position: relative;
	}

	.tab::after {
		content: '';
		position: absolute;
		bottom: 0;
		left: 0;
		right: 0;
		height: 2px;
		background: transparent;
		transition: background-color 0.2s ease;
	}

	/* Token cursor animation */
	@keyframes cursor-blink {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0;
		}
	}

	/* React event entrance animation */
	.react-event {
		animation: react-appear 0.3s ease-out;
	}

	@keyframes react-appear {
		from {
			opacity: 0;
			transform: translateX(-10px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}
</style>
