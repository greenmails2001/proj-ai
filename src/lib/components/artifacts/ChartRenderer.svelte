<script lang="ts">
	/**
	 * Chart Renderer - Renders chart/visualization artifacts
	 * Supports JSON data for charts (Chart.js compatible format)
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { onMount, onDestroy } from 'svelte';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let chartContainer: HTMLDivElement;
	let chartInstance: any = null;
	let error: string | null = null;
	let parsedData: any = null;

	// Parse chart data from artifact content
	$: {
		try {
			parsedData = JSON.parse(artifact.content);
			error = null;
		} catch (e) {
			error = 'Invalid chart data format';
			parsedData = null;
		}
	}

	onMount(async () => {
		if (parsedData && chartContainer) {
			await renderChart();
		}
	});

	onDestroy(() => {
		if (chartInstance) {
			chartInstance.destroy?.();
		}
	});

	async function renderChart() {
		// For now, render as a styled table/data view
		// In production, integrate with Chart.js or similar
		if (!parsedData) return;
	}

	// Render data as a simple visualization
	function renderDataTable(data: any): string {
		if (Array.isArray(data)) {
			return data.map((item, i) => `${i + 1}. ${JSON.stringify(item)}`).join('\n');
		}
		return JSON.stringify(data, null, 2);
	}
</script>

<div class="chart-renderer h-full flex flex-col bg-white dark:bg-gray-900 rounded-lg overflow-hidden">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-blue-500 to-purple-600 text-white">
		<div class="flex items-center gap-2">
			<span class="text-lg">📊</span>
			<span class="font-medium">{artifact.title || 'Chart Visualization'}</span>
		</div>
		<span class="text-xs opacity-75">
			{artifact.type}
		</span>
	</div>

	<!-- Content -->
	<div class="flex-1 p-4 overflow-auto" bind:this={chartContainer}>
		{#if error}
			<div class="flex items-center justify-center h-full">
				<div class="text-center text-red-500 dark:text-red-400">
					<span class="text-4xl mb-2 block">⚠️</span>
					<p>{error}</p>
				</div>
			</div>
		{:else if parsedData}
			<!-- Data visualization preview -->
			<div class="space-y-4">
				<!-- Chart placeholder (integrate with Chart.js for full functionality) -->
				<div class="aspect-video bg-gradient-to-br from-blue-50 to-purple-50 dark:from-gray-800 dark:to-gray-700
				           rounded-xl flex items-center justify-center border-2 border-dashed border-gray-300 dark:border-gray-600">
					<div class="text-center text-gray-500 dark:text-gray-400">
						<span class="text-5xl mb-3 block">📈</span>
						<p class="font-medium">Chart Visualization</p>
						<p class="text-sm mt-1">Data loaded successfully</p>
					</div>
				</div>

				<!-- Data preview -->
				<div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
					<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Data Preview</h4>
					<pre class="text-xs font-mono text-gray-600 dark:text-gray-400 overflow-auto max-h-48">{JSON.stringify(parsedData, null, 2)}</pre>
				</div>
			</div>
		{:else}
			<div class="flex items-center justify-center h-full text-gray-500">
				<p>No chart data available</p>
			</div>
		{/if}
	</div>
</div>

<style>
	.chart-renderer {
		min-height: 300px;
	}
</style>
