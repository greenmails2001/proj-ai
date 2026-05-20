<script lang="ts">
	/**
	 * SSE Progress Demo - Phase 11D Integration Example
	 * ==================================================
	 *
	 * Demo component showing how to integrate SSE v2 streaming
	 * with the ProgressPanel for Claude Code-style display.
	 *
	 * Usage in ResponseMessage.svelte:
	 * ```svelte
	 * <SSEProgressDemo
	 *   messageId={message.id}
	 *   query={message.content}
	 *   isStreaming={streamingMessageId === message.id}
	 *   langgraphUrl={$LANGGRAPH_API_URL}
	 * />
	 * ```
	 *
	 * Author: N9 AI Team
	 * Version: 1.0.0
	 * Created: 2026-01-29
	 * Phase: 11D - Frontend ProgressPanel
	 */

	import { onMount, onDestroy } from 'svelte';
	import { createSSEStreamService, streamState, type StreamMetrics } from '$lib/services/SSEStreamService';
	import ProgressPanel from './ProgressPanel.svelte';

	// Props
	export let messageId: string;
	export let query: string = '';
	export let isStreaming: boolean = false;
	export let langgraphUrl: string = 'https://localhost:8100';
	export let threadId: string | undefined = undefined;
	export let enablePersistence: boolean = false;
	export let autoStart: boolean = false;

	// State
	let sseService: ReturnType<typeof createSSEStreamService> | null = null;
	let metrics: StreamMetrics | null = null;
	let error: string | null = null;

	// Create SSE service
	function initService() {
		sseService = createSSEStreamService(messageId, {
			langgraphUrl,
			threadId,
			enablePersistence,
			includeThinking: true,
			onEvent: (event) => {
				console.log('[SSE Demo] Event:', event.type);
			},
			onError: (err) => {
				console.error('[SSE Demo] Error:', err);
				error = err.message;
			},
			onComplete: (m) => {
				console.log('[SSE Demo] Complete:', m);
				metrics = m;
			}
		});
	}

	// Start streaming
	async function startStream() {
		if (!sseService) initService();

		error = null;
		metrics = null;

		try {
			await sseService!.startStream({
				query,
				pattern: 'general'
			});
		} catch (e: any) {
			error = e.message;
		}
	}

	// Stop streaming
	function stopStream() {
		sseService?.stop();
	}

	// Auto-start if enabled
	onMount(() => {
		if (autoStart && query) {
			startStream();
		}
	});

	// Cleanup
	onDestroy(() => {
		sseService?.stop();
	});

	// Reactive: Start when isStreaming becomes true
	$: if (isStreaming && query && !$streamState.isStreaming) {
		startStream();
	}
</script>

<div class="sse-progress-demo">
	<!-- Progress Panel -->
	<ProgressPanel
		{messageId}
		isStreaming={$streamState.isStreaming}
		showReact={true}
		showTokens={true}
		autoCollapse={true}
	/>

	<!-- Demo Controls (optional - for testing) -->
	{#if !autoStart}
		<div class="demo-controls mt-3 flex items-center gap-2">
			{#if !$streamState.isStreaming}
				<button
					class="px-3 py-1.5 text-sm font-medium text-white bg-purple-600 hover:bg-purple-700
                           rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
					on:click={startStream}
					disabled={!query}
				>
					Start Stream
				</button>
			{:else}
				<button
					class="px-3 py-1.5 text-sm font-medium text-white bg-red-600 hover:bg-red-700
                           rounded-lg transition-colors"
					on:click={stopStream}
				>
					Stop
				</button>
			{/if}

			<input
				type="text"
				class="flex-1 px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-600
                       rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100"
				placeholder="Enter query..."
				bind:value={query}
				disabled={$streamState.isStreaming}
			/>
		</div>
	{/if}

	<!-- Status Display -->
	{#if $streamState.threadId}
		<div class="mt-2 text-xs text-gray-500 dark:text-gray-400 flex items-center gap-2">
			<span>Thread: <code class="text-purple-600 dark:text-purple-400">{$streamState.threadId?.slice(0, 8)}...</code></span>
			{#if $streamState.pattern}
				<span>Pattern: <code class="text-green-600 dark:text-green-400">{$streamState.pattern}</code></span>
			{/if}
			<span>Events: <code>{$streamState.eventCount}</code></span>
		</div>
	{/if}

	<!-- Metrics Display (after completion) -->
	{#if metrics}
		<div class="mt-2 p-2 bg-gray-50 dark:bg-gray-800/50 rounded-lg text-xs">
			<div class="font-medium text-gray-700 dark:text-gray-300 mb-1">Stream Metrics</div>
			<div class="grid grid-cols-2 gap-2 text-gray-600 dark:text-gray-400">
				<span>Events: <strong>{metrics.events_sent}</strong></span>
				<span>Tokens: <strong>{metrics.tokens_streamed}</strong></span>
				<span>Tools: <strong>{metrics.tools_executed}</strong></span>
				<span>Duration: <strong>{metrics.total_duration_ms}ms</strong></span>
				{#if metrics.first_token_latency_ms}
					<span>TTFT: <strong>{metrics.first_token_latency_ms}ms</strong></span>
				{/if}
			</div>
		</div>
	{/if}

	<!-- Error Display -->
	{#if error}
		<div class="mt-2 p-2 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800
                    rounded-lg text-sm text-red-600 dark:text-red-400">
			<span class="font-medium">Error:</span> {error}
		</div>
	{/if}
</div>

<style>
	.sse-progress-demo {
		font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
	}

	code {
		font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
		font-size: 0.85em;
	}
</style>
