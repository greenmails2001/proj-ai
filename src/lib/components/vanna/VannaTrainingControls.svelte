<script lang="ts">
	/**
	 * VannaTrainingControls Component
	 *
	 * Control buttons for training (start/pause/resume/stop)
	 */

	import { createEventDispatcher } from 'svelte';

	export let jobId: string | null = null;
	export let status: string = 'idle'; // 'idle', 'running', 'paused', 'stopped', 'completed', 'error'

	const dispatch = createEventDispatcher();

	function handleStart() {
		dispatch('start');
	}

	function handlePause() {
		dispatch('pause');
	}

	function handleResume() {
		dispatch('resume');
	}

	function handleStop() {
		dispatch('stop');
	}

	function handleViewLogs() {
		dispatch('viewLogs');
	}

	// Button states
	$: canStart = !jobId || ['stopped', 'completed', 'error', 'idle'].includes(status);
	$: canPause = status === 'running';
	$: canResume = status === 'paused';
	$: canStop = ['running', 'paused'].includes(status);
	$: canViewLogs = jobId !== null;
</script>

<div class="vanna-training-controls">
	<div class="flex flex-wrap gap-3">
		{#if canStart}
			<button
				on:click={handleStart}
				class="inline-flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg shadow-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
			>
				<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
					<path
						d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z"
					/>
				</svg>
				Start Training
			</button>
		{/if}

		{#if canPause}
			<button
				on:click={handlePause}
				class="inline-flex items-center gap-2 px-4 py-2 bg-yellow-600 hover:bg-yellow-700 text-white font-medium rounded-lg shadow-sm transition-colors"
			>
				<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
					<path d="M5 4a2 2 0 012-2h1a2 2 0 012 2v12a2 2 0 01-2 2H7a2 2 0 01-2-2V4zm7 0a2 2 0 012-2h1a2 2 0 012 2v12a2 2 0 01-2 2h-1a2 2 0 01-2-2V4z" />
				</svg>
				Pause
			</button>
		{/if}

		{#if canResume}
			<button
				on:click={handleResume}
				class="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg shadow-sm transition-colors"
			>
				<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
					<path
						d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z"
					/>
				</svg>
				Resume
			</button>
		{/if}

		{#if canStop}
			<button
				on:click={handleStop}
				class="inline-flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white font-medium rounded-lg shadow-sm transition-colors"
			>
				<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
					<path
						fill-rule="evenodd"
						d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z"
						clip-rule="evenodd"
					/>
				</svg>
				Stop
			</button>
		{/if}

		{#if canViewLogs}
			<button
				on:click={handleViewLogs}
				class="inline-flex items-center gap-2 px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white font-medium rounded-lg shadow-sm transition-colors"
			>
				<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
					<path
						fill-rule="evenodd"
						d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z"
						clip-rule="evenodd"
					/>
				</svg>
				View Logs
			</button>
		{/if}
	</div>

	{#if status === 'running'}
		<div class="mt-2 text-sm text-gray-600 dark:text-gray-400">
			<span class="inline-flex items-center gap-1">
				<svg class="animate-spin h-4 w-4" fill="none" viewBox="0 0 24 24">
					<circle
						class="opacity-25"
						cx="12"
						cy="12"
						r="10"
						stroke="currentColor"
						stroke-width="4"
					/>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					/>
				</svg>
				Training in progress...
			</span>
		</div>
	{/if}
</div>
