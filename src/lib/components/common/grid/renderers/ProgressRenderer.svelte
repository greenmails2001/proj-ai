<script lang="ts">
	/**
	 * ProgressRenderer - Display progress bar or sparkline in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'progress',
	 *   cellRenderer: ProgressRenderer,
	 *   cellRendererParams: {
	 *     type: 'bar',           // 'bar' | 'sparkline' | 'circle'
	 *     min: 0,                // Minimum value
	 *     max: 100,              // Maximum value
	 *     showValue: true,       // Show percentage/value text
	 *     colorThresholds: [     // Color based on value
	 *       { value: 30, color: '#EF4444' },
	 *       { value: 70, color: '#F59E0B' },
	 *       { value: 100, color: '#10B981' }
	 *     ],
	 *     height: 8,             // Bar height
	 *     width: 100,            // Bar width (null for auto)
	 *     sparklineData: 'history' // Field containing array of values for sparkline
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	interface ColorThreshold {
		value: number;
		color: string;
	}

	type ProgressType = 'bar' | 'sparkline' | 'circle';

	export let params: ICellRendererParams & {
		type?: ProgressType;
		min?: number;
		max?: number;
		showValue?: boolean;
		colorThresholds?: ColorThreshold[];
		height?: number;
		width?: number | null;
		sparklineData?: string;
		valueFormat?: (value: number) => string;
	};

	// Defaults
	$: type = params.type ?? 'bar';
	$: min = params.min ?? 0;
	$: max = params.max ?? 100;
	$: showValue = params.showValue ?? true;
	$: height = params.height ?? 8;
	$: width = params.width ?? null;
	$: sparklineField = params.sparklineData;
	$: valueFormat = params.valueFormat ?? ((v: number) => `${Math.round(v)}%`);

	// Default color thresholds
	$: colorThresholds = params.colorThresholds ?? [
		{ value: 30, color: '#EF4444' },
		{ value: 70, color: '#F59E0B' },
		{ value: 100, color: '#10B981' }
	];

	// Get value
	$: value = typeof params.value === 'number' ? params.value : parseFloat(params.value) || 0;
	$: percentage = Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));

	// Sparkline data
	$: sparklineData = sparklineField ? params.data?.[sparklineField] : null;

	// Get color based on value
	function getColor(val: number): string {
		for (const threshold of colorThresholds) {
			if (val <= threshold.value) {
				return threshold.color;
			}
		}
		return colorThresholds[colorThresholds.length - 1]?.color ?? '#10B981';
	}

	$: color = getColor(value);

	// Sparkline SVG generation
	function generateSparklinePath(data: number[]): string {
		if (!data || data.length < 2) return '';

		const dataMin = Math.min(...data);
		const dataMax = Math.max(...data);
		const range = dataMax - dataMin || 1;

		const points = data.map((val, i) => {
			const x = (i / (data.length - 1)) * 100;
			const y = 100 - ((val - dataMin) / range) * 100;
			return `${x},${y}`;
		});

		return `M ${points.join(' L ')}`;
	}

	$: sparklinePath = sparklineData ? generateSparklinePath(sparklineData) : '';
</script>

<div class="progress-cell">
	{#if type === 'bar'}
		<div class="progress-bar-container" style="height: {height}px; {width ? `width: ${width}px;` : 'flex: 1;'}">
			<div class="progress-bar-bg">
				<div
					class="progress-bar-fill"
					style="width: {percentage}%; background-color: {color};"
				></div>
			</div>
		</div>
		{#if showValue}
			<span class="progress-value">{valueFormat(value)}</span>
		{/if}

	{:else if type === 'sparkline' && sparklineData}
		<svg
			class="sparkline"
			viewBox="0 0 100 30"
			preserveAspectRatio="none"
			style="width: {width ?? 80}px; height: {height * 3}px;"
		>
			<path
				d={sparklinePath}
				fill="none"
				stroke={color}
				stroke-width="2"
				stroke-linecap="round"
				stroke-linejoin="round"
			/>
		</svg>
		{#if showValue}
			<span class="progress-value">{valueFormat(value)}</span>
		{/if}

	{:else if type === 'circle'}
		{@const circumference = 2 * Math.PI * 14}
		{@const strokeDashoffset = circumference - (percentage / 100) * circumference}
		<svg class="progress-circle" width="{height * 4}" height="{height * 4}" viewBox="0 0 36 36">
			<circle
				class="progress-circle-bg"
				cx="18"
				cy="18"
				r="14"
				fill="none"
				stroke="#E5E7EB"
				stroke-width="3"
			/>
			<circle
				class="progress-circle-fill"
				cx="18"
				cy="18"
				r="14"
				fill="none"
				stroke={color}
				stroke-width="3"
				stroke-linecap="round"
				stroke-dasharray={circumference}
				stroke-dashoffset={strokeDashoffset}
				transform="rotate(-90 18 18)"
			/>
			{#if showValue}
				<text
					x="18"
					y="18"
					class="progress-circle-text"
					text-anchor="middle"
					dominant-baseline="central"
					font-size="8"
					fill={color}
				>
					{Math.round(percentage)}
				</text>
			{/if}
		</svg>
	{/if}
</div>

<style>
	.progress-cell {
		display: flex;
		align-items: center;
		height: 100%;
		gap: 8px;
		padding: 0 4px;
	}

	.progress-bar-container {
		display: flex;
		align-items: center;
	}

	.progress-bar-bg {
		width: 100%;
		height: 100%;
		background: #E5E7EB;
		border-radius: 9999px;
		overflow: hidden;
	}

	.progress-bar-fill {
		height: 100%;
		border-radius: 9999px;
		transition: width 0.3s ease;
	}

	.progress-value {
		font-size: 12px;
		font-weight: 500;
		color: var(--ag-foreground-color, #374151);
		white-space: nowrap;
		min-width: 36px;
		text-align: right;
	}

	.sparkline {
		display: block;
	}

	.progress-circle {
		display: block;
	}

	.progress-circle-fill {
		transition: stroke-dashoffset 0.3s ease;
	}

	/* Dark mode */
	:global(.ag-theme-quartz-dark) .progress-bar-bg {
		background: #374151;
	}

	:global(.ag-theme-quartz-dark) .progress-circle-bg {
		stroke: #374151;
	}
</style>
