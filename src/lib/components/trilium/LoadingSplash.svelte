<script lang="ts">
	/**
	 * Loading Splash Component
	 *
	 * Shows a loading indicator when switching between pages
	 * with progress animation and optional message
	 */
	import { fade, scale } from 'svelte/transition';
	import { quintOut } from 'svelte/easing';

	export let show = false;
	export let message = 'Loading...';
	export let progress: number | null = null; // 0-100, null for indeterminate
	export let showSpinner = true;
	export let variant: 'overlay' | 'inline' | 'minimal' = 'overlay';
</script>

{#if show}
	{#if variant === 'overlay'}
		<!-- Full overlay splash -->
		<div
			class="fixed inset-0 z-50 flex items-center justify-center bg-white/80 dark:bg-gray-900/80 backdrop-blur-sm"
			transition:fade={{ duration: 200 }}
		>
			<div
				class="flex flex-col items-center gap-4 p-8 rounded-2xl bg-white dark:bg-gray-800 shadow-2xl border border-gray-200 dark:border-gray-700"
				transition:scale={{ duration: 300, easing: quintOut, start: 0.9 }}
			>
				{#if showSpinner}
					<div class="relative">
						<!-- Outer ring -->
						<div class="w-16 h-16 rounded-full border-4 border-gray-200 dark:border-gray-700"></div>
						<!-- Spinning arc -->
						<div class="absolute inset-0 w-16 h-16 rounded-full border-4 border-transparent border-t-blue-500 animate-spin"></div>
						<!-- Inner pulse -->
						<div class="absolute inset-2 w-12 h-12 rounded-full bg-blue-500/10 animate-pulse"></div>
						<!-- Center icon -->
						<div class="absolute inset-0 flex items-center justify-center">
							<svg class="w-6 h-6 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
							</svg>
						</div>
					</div>
				{/if}

				<div class="text-center">
					<p class="text-sm font-medium text-gray-700 dark:text-gray-200">{message}</p>

					{#if progress !== null}
						<div class="mt-3 w-48">
							<div class="h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
								<div
									class="h-full bg-blue-500 rounded-full transition-all duration-300"
									style="width: {progress}%"
								></div>
							</div>
							<p class="mt-1 text-xs text-gray-500">{progress}%</p>
						</div>
					{/if}
				</div>
			</div>
		</div>
	{:else if variant === 'inline'}
		<!-- Inline loading (replaces content) -->
		<div
			class="flex flex-col items-center justify-center gap-3 py-12"
			transition:fade={{ duration: 150 }}
		>
			{#if showSpinner}
				<div class="w-10 h-10 rounded-full border-3 border-gray-200 dark:border-gray-700 border-t-blue-500 animate-spin"></div>
			{/if}
			<p class="text-sm text-gray-500 dark:text-gray-400">{message}</p>

			{#if progress !== null}
				<div class="w-32">
					<div class="h-1 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
						<div
							class="h-full bg-blue-500 rounded-full transition-all duration-300"
							style="width: {progress}%"
						></div>
					</div>
				</div>
			{/if}
		</div>
	{:else}
		<!-- Minimal loading (small indicator) -->
		<div
			class="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-gray-800"
			transition:fade={{ duration: 100 }}
		>
			<div class="w-4 h-4 rounded-full border-2 border-gray-300 dark:border-gray-600 border-t-blue-500 animate-spin"></div>
			<span class="text-xs text-gray-600 dark:text-gray-400">{message}</span>
		</div>
	{/if}
{/if}

<style>
	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.animate-spin {
		animation: spin 1s linear infinite;
	}

	.animate-pulse {
		animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
	}

	@keyframes pulse {
		0%, 100% {
			opacity: 1;
		}
		50% {
			opacity: 0.5;
		}
	}
</style>
