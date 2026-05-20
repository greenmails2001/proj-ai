<script lang="ts">
	/**
	 * Chart Renderer - Renders chart/visualization artifacts using Chart.js
	 * Supports: bar, line, pie, doughnut, radar, polarArea, scatter, bubble
	 *
	 * Artifact Format:
	 * {
	 *   "type": "bar" | "line" | "pie" | "doughnut" | "radar" | "polarArea" | "scatter" | "bubble",
	 *   "data": {
	 *     "labels": ["Label1", "Label2", ...],
	 *     "datasets": [{
	 *       "label": "Dataset 1",
	 *       "data": [10, 20, 30, ...],
	 *       "backgroundColor": "rgba(54, 162, 235, 0.5)",
	 *       "borderColor": "rgba(54, 162, 235, 1)"
	 *     }]
	 *   },
	 *   "options": { ... } // Optional Chart.js options
	 * }
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { onMount, onDestroy, afterUpdate } from 'svelte';
	import {
		Chart,
		CategoryScale,
		LinearScale,
		BarController,
		BarElement,
		LineController,
		LineElement,
		PointElement,
		PieController,
		DoughnutController,
		ArcElement,
		RadarController,
		RadialLinearScale,
		PolarAreaController,
		ScatterController,
		BubbleController,
		Title,
		Tooltip,
		Legend,
		Filler
	} from 'chart.js';

	// Register Chart.js components
	Chart.register(
		CategoryScale,
		LinearScale,
		BarController,
		BarElement,
		LineController,
		LineElement,
		PointElement,
		PieController,
		DoughnutController,
		ArcElement,
		RadarController,
		RadialLinearScale,
		PolarAreaController,
		ScatterController,
		BubbleController,
		Title,
		Tooltip,
		Legend,
		Filler
	);

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let canvas: HTMLCanvasElement;
	let chartInstance: Chart | null = null;
	let error: string | null = null;
	let parsedData: any = null;
	let showDataPreview = false;

	// Color palettes
	const lightColors = [
		'rgba(54, 162, 235, 0.7)',   // Blue
		'rgba(255, 99, 132, 0.7)',   // Red
		'rgba(75, 192, 192, 0.7)',   // Teal
		'rgba(255, 206, 86, 0.7)',   // Yellow
		'rgba(153, 102, 255, 0.7)',  // Purple
		'rgba(255, 159, 64, 0.7)',   // Orange
		'rgba(46, 204, 113, 0.7)',   // Green
		'rgba(142, 68, 173, 0.7)',   // Violet
	];

	const borderColors = [
		'rgba(54, 162, 235, 1)',
		'rgba(255, 99, 132, 1)',
		'rgba(75, 192, 192, 1)',
		'rgba(255, 206, 86, 1)',
		'rgba(153, 102, 255, 1)',
		'rgba(255, 159, 64, 1)',
		'rgba(46, 204, 113, 1)',
		'rgba(142, 68, 173, 1)',
	];

	// Parse chart data from artifact content
	$: {
		try {
			const content = typeof artifact.content === 'string'
				? JSON.parse(artifact.content)
				: artifact.content;
			parsedData = normalizeChartData(content);
			error = null;
		} catch (e) {
			console.error('Chart parse error:', e);
			error = `Invalid chart data format: ${e instanceof Error ? e.message : 'Unknown error'}`;
			parsedData = null;
		}
	}

	// Normalize chart data to Chart.js format
	function normalizeChartData(data: any): any {
		if (!data) return null;

		// If already in Chart.js format
		if (data.type && data.data) {
			return enhanceChartData(data);
		}

		// Simple format: { labels: [...], values: [...] }
		if (data.labels && data.values) {
			return enhanceChartData({
				type: 'bar',
				data: {
					labels: data.labels,
					datasets: [{
						label: data.title || 'Data',
						data: data.values
					}]
				}
			});
		}

		// Array of objects format: [{ name: 'A', value: 10 }, ...]
		if (Array.isArray(data) && data.length > 0 && typeof data[0] === 'object') {
			const keys = Object.keys(data[0]);
			const labelKey = keys.find(k => typeof data[0][k] === 'string') || keys[0];
			const valueKeys = keys.filter(k => typeof data[0][k] === 'number');

			return enhanceChartData({
				type: 'bar',
				data: {
					labels: data.map(item => item[labelKey]),
					datasets: valueKeys.map((key, i) => ({
						label: key,
						data: data.map(item => item[key])
					}))
				}
			});
		}

		// Simple array: [10, 20, 30]
		if (Array.isArray(data) && data.every(item => typeof item === 'number')) {
			return enhanceChartData({
				type: 'bar',
				data: {
					labels: data.map((_, i) => `Item ${i + 1}`),
					datasets: [{
						label: 'Values',
						data: data
					}]
				}
			});
		}

		throw new Error('Unrecognized data format');
	}

	// Enhance chart data with colors and styling
	function enhanceChartData(chartData: any): any {
		const enhanced = { ...chartData };

		if (enhanced.data?.datasets) {
			enhanced.data.datasets = enhanced.data.datasets.map((dataset: any, i: number) => ({
				...dataset,
				backgroundColor: dataset.backgroundColor || (
					['pie', 'doughnut', 'polarArea'].includes(enhanced.type)
						? lightColors
						: lightColors[i % lightColors.length]
				),
				borderColor: dataset.borderColor || (
					['pie', 'doughnut', 'polarArea'].includes(enhanced.type)
						? borderColors
						: borderColors[i % borderColors.length]
				),
				borderWidth: dataset.borderWidth ?? 2,
				tension: dataset.tension ?? 0.3,
				fill: dataset.fill ?? (enhanced.type === 'line' ? false : undefined)
			}));
		}

		return enhanced;
	}

	// Get default options based on chart type
	function getDefaultOptions(chartType: string, customOptions: any = {}): any {
		const baseOptions: any = {
			responsive: true,
			maintainAspectRatio: false,
			plugins: {
				legend: {
					position: 'top' as const,
					labels: {
						color: darkMode ? '#e5e7eb' : '#374151',
						font: { size: 12 }
					}
				},
				title: {
					display: !!artifact.title,
					text: artifact.title || '',
					color: darkMode ? '#f3f4f6' : '#111827',
					font: { size: 16, weight: 'bold' as const }
				},
				tooltip: {
					backgroundColor: darkMode ? '#374151' : '#ffffff',
					titleColor: darkMode ? '#f3f4f6' : '#111827',
					bodyColor: darkMode ? '#d1d5db' : '#4b5563',
					borderColor: darkMode ? '#4b5563' : '#e5e7eb',
					borderWidth: 1,
					padding: 12,
					displayColors: true
				}
			}
		};

		// Add scales for non-circular charts
		if (!['pie', 'doughnut', 'polarArea', 'radar'].includes(chartType)) {
			baseOptions.scales = {
				x: {
					grid: { color: darkMode ? '#374151' : '#e5e7eb' },
					ticks: { color: darkMode ? '#9ca3af' : '#6b7280' }
				},
				y: {
					grid: { color: darkMode ? '#374151' : '#e5e7eb' },
					ticks: { color: darkMode ? '#9ca3af' : '#6b7280' },
					beginAtZero: true
				}
			};
		}

		// Merge with custom options
		return deepMerge(baseOptions, customOptions);
	}

	// Deep merge helper
	function deepMerge(target: any, source: any): any {
		const output = { ...target };
		for (const key of Object.keys(source)) {
			if (source[key] && typeof source[key] === 'object' && !Array.isArray(source[key])) {
				output[key] = deepMerge(target[key] || {}, source[key]);
			} else {
				output[key] = source[key];
			}
		}
		return output;
	}

	// Render chart
	async function renderChart() {
		if (!parsedData || !canvas) return;

		// Destroy existing chart
		if (chartInstance) {
			chartInstance.destroy();
			chartInstance = null;
		}

		try {
			const ctx = canvas.getContext('2d');
			if (!ctx) throw new Error('Cannot get canvas context');

			chartInstance = new Chart(ctx, {
				type: parsedData.type || 'bar',
				data: parsedData.data,
				options: getDefaultOptions(parsedData.type, parsedData.options)
			});
		} catch (e) {
			console.error('Chart render error:', e);
			error = `Failed to render chart: ${e instanceof Error ? e.message : 'Unknown error'}`;
		}
	}

	onMount(() => {
		if (parsedData && canvas) {
			renderChart();
		}
	});

	afterUpdate(() => {
		if (parsedData && canvas) {
			renderChart();
		}
	});

	onDestroy(() => {
		if (chartInstance) {
			chartInstance.destroy();
			chartInstance = null;
		}
	});

	// Get chart type icon
	function getChartIcon(type: string): string {
		const icons: Record<string, string> = {
			bar: '📊',
			line: '📈',
			pie: '🥧',
			doughnut: '🍩',
			radar: '🕸️',
			polarArea: '🎯',
			scatter: '⚬',
			bubble: '🫧'
		};
		return icons[type] || '📊';
	}

	// Export chart as PNG image
	function exportChartAsPNG(): void {
		if (!chartInstance || !canvas) return;

		try {
			// Create a temporary link and trigger download
			const link = document.createElement('a');
			link.download = `${artifact.title || 'chart'}-${Date.now()}.png`;
			link.href = canvas.toDataURL('image/png', 1.0);
			document.body.appendChild(link);
			link.click();
			document.body.removeChild(link);
		} catch (e) {
			console.error('Failed to export chart:', e);
		}
	}
</script>

<div class="chart-renderer h-full flex flex-col bg-white dark:bg-gray-900 rounded-lg overflow-hidden">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-blue-500 to-purple-600 text-white">
		<div class="flex items-center gap-2">
			<span class="text-lg">{parsedData ? getChartIcon(parsedData.type) : '📊'}</span>
			<span class="font-medium">{artifact.title || 'Chart Visualization'}</span>
		</div>
		<div class="flex items-center gap-2">
			{#if parsedData}
				<span class="text-xs bg-white/20 px-2 py-0.5 rounded-full">
					{parsedData.type || 'bar'}
				</span>
			{/if}
			{#if chartInstance && !showDataPreview}
				<button
					class="text-xs bg-white/20 hover:bg-white/30 px-2 py-0.5 rounded-full transition-colors"
					on:click={exportChartAsPNG}
					title="Download as PNG"
					aria-label="Download chart as PNG image"
				>
					📥 PNG
				</button>
			{/if}
			<button
				class="text-xs bg-white/20 hover:bg-white/30 px-2 py-0.5 rounded-full transition-colors"
				on:click={() => showDataPreview = !showDataPreview}
				aria-label={showDataPreview ? 'Show chart view' : 'Show data preview'}
			>
				{showDataPreview ? '📊 Chart' : '📋 Data'}
			</button>
		</div>
	</div>

	<!-- Content -->
	<div class="flex-1 p-4 overflow-auto min-h-0">
		{#if error}
			<div class="flex items-center justify-center h-full">
				<div class="text-center text-red-500 dark:text-red-400 p-4">
					<span class="text-4xl mb-2 block">⚠️</span>
					<p class="font-medium">Chart Error</p>
					<p class="text-sm mt-1 opacity-75">{error}</p>
				</div>
			</div>
		{:else if showDataPreview && parsedData}
			<!-- Data Preview -->
			<div class="h-full flex flex-col">
				<div class="flex items-center gap-2 mb-3">
					<span class="text-sm font-medium text-gray-700 dark:text-gray-300">📋 Data Preview</span>
					<span class="text-xs text-gray-500 dark:text-gray-400">
						({parsedData.data?.labels?.length || 0} items, {parsedData.data?.datasets?.length || 0} datasets)
					</span>
				</div>
				<div class="flex-1 bg-gray-50 dark:bg-gray-800 rounded-lg p-4 overflow-auto">
					<pre class="text-xs font-mono text-gray-600 dark:text-gray-400 whitespace-pre-wrap">{JSON.stringify(parsedData, null, 2)}</pre>
				</div>
			</div>
		{:else if parsedData}
			<!-- Chart Canvas -->
			<div class="h-full min-h-[300px] relative">
				<canvas bind:this={canvas} class="w-full h-full"></canvas>
			</div>
		{:else}
			<div class="flex items-center justify-center h-full text-gray-500 dark:text-gray-400">
				<div class="text-center">
					<span class="text-4xl mb-2 block">📊</span>
					<p>No chart data available</p>
				</div>
			</div>
		{/if}
	</div>

	<!-- Footer with stats -->
	{#if parsedData && !error && !showDataPreview}
		<div class="px-4 py-2 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800">
			<div class="flex items-center justify-between text-xs text-gray-500 dark:text-gray-400">
				<span>
					{parsedData.data?.datasets?.length || 0} dataset(s) • {parsedData.data?.labels?.length || 0} labels
				</span>
				<span class="font-mono">
					Chart.js v4
				</span>
			</div>
		</div>
	{/if}
</div>

<style>
	.chart-renderer {
		min-height: 350px;
	}

	canvas {
		max-width: 100%;
	}
</style>
