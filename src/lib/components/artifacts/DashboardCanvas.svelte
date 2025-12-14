<script lang="ts">
	/**
	 * Dashboard Canvas - Chart.js Renderer
	 *
	 * Purpose: Render dashboard artifacts (JSON → Chart.js)
	 * Location: /u01/apps/n9/sources/webui-source/src/lib/components/artifacts/DashboardCanvas.svelte
	 *
	 * Features:
	 * - Parse JSON dashboard config
	 * - Render Chart.js charts (bar, line, pie, doughnut, radar)
	 * - Responsive charts
	 * - Custom styling
	 */

	import { onMount } from 'svelte';
	import type { Artifact } from '$lib/utils/artifacts';
	import { Chart, registerables } from 'chart.js';

	export let artifact: Artifact;

	let canvasElement: HTMLCanvasElement;
	let chartInstance: Chart | null = null;

	interface DashboardConfig {
		chart: 'bar' | 'line' | 'pie' | 'doughnut' | 'radar' | 'polarArea';
		title?: string;
		labels: string[];
		datasets: {
			label: string;
			data: number[];
			color?: string;
			backgroundColor?: string | string[];
			borderColor?: string;
			borderWidth?: number;
		}[];
		options?: any;
	}

	function parseConfig(content: string): DashboardConfig | null {
		try {
			const config = JSON.parse(content);

			// Validate required fields
			if (!config.chart || !config.labels || !config.datasets) {
				console.error('Invalid dashboard config: missing required fields');
				return null;
			}

			return config as DashboardConfig;
		} catch (error) {
			console.error('Failed to parse dashboard config:', error);
			return null;
		}
	}

	function buildChartConfig(config: DashboardConfig): any {
		// Default colors for multiple datasets
		const defaultColors = [
			'rgb(59, 130, 246)', // Blue
			'rgb(34, 197, 94)', // Green
			'rgb(245, 158, 11)', // Orange
			'rgb(239, 68, 68)', // Red
			'rgb(168, 85, 247)', // Purple
			'rgb(236, 72, 153)', // Pink
			'rgb(6, 182, 212)', // Cyan
			'rgb(107, 114, 128)' // Gray
		];

		const datasets = config.datasets.map((dataset, index) => {
			const color = dataset.color || dataset.backgroundColor || defaultColors[index % defaultColors.length];

			return {
				label: dataset.label,
				data: dataset.data,
				backgroundColor:
					dataset.backgroundColor ||
					(config.chart === 'pie' || config.chart === 'doughnut'
						? defaultColors
						: color),
				borderColor: dataset.borderColor || color,
				borderWidth: dataset.borderWidth || 1
			};
		});

		return {
			type: config.chart,
			data: {
				labels: config.labels,
				datasets: datasets
			},
			options: {
				responsive: true,
				maintainAspectRatio: true,
				plugins: {
					title: {
						display: !!config.title,
						text: config.title || ''
					},
					legend: {
						position: 'top'
					}
				},
				...(config.options || {})
			}
		};
	}

	function renderChart() {
		if (!canvasElement) return;

		const config = parseConfig(artifact.content);
		if (!config) {
			console.error('Invalid dashboard config');
			return;
		}

		// Destroy existing chart
		if (chartInstance) {
			chartInstance.destroy();
		}

		// Register Chart.js components
		Chart.register(...registerables);

		// Create new chart
		const chartConfig = buildChartConfig(config);
		chartInstance = new Chart(canvasElement, chartConfig);
	}

	onMount(() => {
		renderChart();

		return () => {
			if (chartInstance) {
				chartInstance.destroy();
			}
		};
	});

	// Re-render on content change
	$: if (artifact && canvasElement) {
		renderChart();
	}
</script>

<div class="dashboard-canvas-container w-full p-4">
	<canvas bind:this={canvasElement}></canvas>
</div>

<style>
	.dashboard-canvas-container {
		min-height: 300px;
		background: white;
		border-radius: 8px;
	}

	:global(.dark) .dashboard-canvas-container {
		background: rgb(31, 41, 55);
	}

	canvas {
		max-width: 100%;
		height: auto;
	}
</style>
