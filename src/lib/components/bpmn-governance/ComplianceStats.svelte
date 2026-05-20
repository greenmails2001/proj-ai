<script lang="ts">
	/**
	 * ComplianceStats Component
	 *
	 * Displays compliance statistics with interactive charts:
	 * - Donut chart for gap status distribution
	 * - Bar chart for compliance trends
	 * - Progress bars for key metrics
	 * - Summary cards with key indicators
	 */

	import { onMount } from 'svelte';

	export let policies: any[] = [];
	export let gaps: any[] = [];
	export let auditEntries: any[] = [];

	// Computed stats
	$: gapStats = {
		total: gaps.length,
		pending: gaps.filter(g => g.status === 'pending').length,
		inReview: gaps.filter(g => g.status === 'in_review').length,
		resolved: gaps.filter(g => g.status === 'resolved').length,
		critical: gaps.filter(g => g.severity === 'critical').length,
		high: gaps.filter(g => g.severity === 'high').length,
		medium: gaps.filter(g => g.severity === 'medium').length,
		low: gaps.filter(g => g.severity === 'low').length
	};

	$: auditStats = {
		total: auditEntries.length,
		compliant: auditEntries.filter(a => a.compliance_status === 'compliant').length,
		gap: auditEntries.filter(a => a.compliance_status === 'gap').length,
		violation: auditEntries.filter(a => a.compliance_status === 'violation').length,
		escalated: auditEntries.filter(a => a.compliance_status === 'escalated').length
	};

	$: complianceRate = auditStats.total > 0
		? Math.round((auditStats.compliant / auditStats.total) * 100)
		: 100;

	$: resolutionRate = gapStats.total > 0
		? Math.round((gapStats.resolved / gapStats.total) * 100)
		: 100;

	// Donut chart calculations for gap status
	$: gapDonutSegments = calculateDonutSegments([
		{ value: gapStats.pending, color: '#fbbf24', label: 'Pending' },
		{ value: gapStats.inReview, color: '#60a5fa', label: 'In Review' },
		{ value: gapStats.resolved, color: '#22c55e', label: 'Resolved' }
	]);

	// Donut chart calculations for severity
	$: severityDonutSegments = calculateDonutSegments([
		{ value: gapStats.critical, color: '#ef4444', label: 'Critical' },
		{ value: gapStats.high, color: '#f97316', label: 'High' },
		{ value: gapStats.medium, color: '#fbbf24', label: 'Medium' },
		{ value: gapStats.low, color: '#22c55e', label: 'Low' }
	]);

	// Audit status bar data
	$: auditBarData = [
		{ label: 'Compliant', value: auditStats.compliant, color: '#22c55e', percent: auditStats.total > 0 ? (auditStats.compliant / auditStats.total) * 100 : 0 },
		{ label: 'Gap', value: auditStats.gap, color: '#fbbf24', percent: auditStats.total > 0 ? (auditStats.gap / auditStats.total) * 100 : 0 },
		{ label: 'Violation', value: auditStats.violation, color: '#ef4444', percent: auditStats.total > 0 ? (auditStats.violation / auditStats.total) * 100 : 0 },
		{ label: 'Escalated', value: auditStats.escalated, color: '#f97316', percent: auditStats.total > 0 ? (auditStats.escalated / auditStats.total) * 100 : 0 }
	];

	function calculateDonutSegments(data: { value: number; color: string; label: string }[]) {
		const total = data.reduce((sum, d) => sum + d.value, 0);
		if (total === 0) return [];

		let currentAngle = -90; // Start from top
		return data.filter(d => d.value > 0).map(d => {
			const percent = (d.value / total) * 100;
			const angle = (d.value / total) * 360;
			const segment = {
				...d,
				percent,
				startAngle: currentAngle,
				endAngle: currentAngle + angle,
				largeArc: angle > 180 ? 1 : 0
			};
			currentAngle += angle;
			return segment;
		});
	}

	function describeArc(cx: number, cy: number, r: number, startAngle: number, endAngle: number) {
		const start = polarToCartesian(cx, cy, r, endAngle);
		const end = polarToCartesian(cx, cy, r, startAngle);
		const largeArcFlag = endAngle - startAngle <= 180 ? 0 : 1;
		return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArcFlag} 0 ${end.x} ${end.y}`;
	}

	function polarToCartesian(cx: number, cy: number, r: number, angle: number) {
		const radians = (angle * Math.PI) / 180;
		return {
			x: cx + r * Math.cos(radians),
			y: cy + r * Math.sin(radians)
		};
	}
</script>

<div class="compliance-stats">
	<!-- Summary Cards -->
	<div class="summary-cards">
		<div class="summary-card">
			<div class="card-icon policies">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
					<path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
					<path fill-rule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z" clip-rule="evenodd" />
				</svg>
			</div>
			<div class="card-content">
				<span class="card-value">{policies.length}</span>
				<span class="card-label">Total Policies</span>
			</div>
		</div>

		<div class="summary-card">
			<div class="card-icon gaps">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
				</svg>
			</div>
			<div class="card-content">
				<span class="card-value">{gapStats.total}</span>
				<span class="card-label">Total Gaps</span>
				{#if gapStats.pending > 0}
					<span class="card-badge pending">{gapStats.pending} pending</span>
				{/if}
			</div>
		</div>

		<div class="summary-card">
			<div class="card-icon compliance" class:good={complianceRate >= 80} class:warning={complianceRate >= 50 && complianceRate < 80} class:bad={complianceRate < 50}>
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
				</svg>
			</div>
			<div class="card-content">
				<span class="card-value">{complianceRate}%</span>
				<span class="card-label">Compliance Rate</span>
			</div>
		</div>

		<div class="summary-card">
			<div class="card-icon resolution" class:good={resolutionRate >= 70} class:warning={resolutionRate >= 40 && resolutionRate < 70} class:bad={resolutionRate < 40}>
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
					<path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
					<path fill-rule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm9.707 5.707a1 1 0 00-1.414-1.414L9 12.586l-1.293-1.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
				</svg>
			</div>
			<div class="card-content">
				<span class="card-value">{resolutionRate}%</span>
				<span class="card-label">Resolution Rate</span>
			</div>
		</div>
	</div>

	<!-- Charts Row -->
	<div class="charts-row">
		<!-- Gap Status Donut Chart -->
		<div class="chart-card">
			<h3 class="chart-title">Gap Status Distribution</h3>
			<div class="donut-chart-container">
				{#if gapStats.total > 0}
					<svg viewBox="0 0 100 100" class="donut-chart">
						{#each gapDonutSegments as segment, i}
							<path
								d={describeArc(50, 50, 35, segment.startAngle, segment.endAngle)}
								fill="none"
								stroke={segment.color}
								stroke-width="12"
								class="donut-segment"
							/>
						{/each}
						<text x="50" y="46" text-anchor="middle" class="donut-value">{gapStats.total}</text>
						<text x="50" y="58" text-anchor="middle" class="donut-label">Total</text>
					</svg>
					<div class="donut-legend">
						{#each gapDonutSegments as segment}
							<div class="legend-item">
								<span class="legend-color" style="background: {segment.color}"></span>
								<span class="legend-label">{segment.label}</span>
								<span class="legend-value">{segment.value} ({Math.round(segment.percent)}%)</span>
							</div>
						{/each}
					</div>
				{:else}
					<div class="no-data">
						<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
							<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
						</svg>
						<span>No gaps detected</span>
					</div>
				{/if}
			</div>
		</div>

		<!-- Severity Distribution Donut Chart -->
		<div class="chart-card">
			<h3 class="chart-title">Gap Severity</h3>
			<div class="donut-chart-container">
				{#if gapStats.total > 0}
					<svg viewBox="0 0 100 100" class="donut-chart">
						{#each severityDonutSegments as segment, i}
							<path
								d={describeArc(50, 50, 35, segment.startAngle, segment.endAngle)}
								fill="none"
								stroke={segment.color}
								stroke-width="12"
								class="donut-segment"
							/>
						{/each}
						<text x="50" y="46" text-anchor="middle" class="donut-value">{gapStats.critical + gapStats.high}</text>
						<text x="50" y="58" text-anchor="middle" class="donut-label">High+</text>
					</svg>
					<div class="donut-legend">
						{#each severityDonutSegments as segment}
							<div class="legend-item">
								<span class="legend-color" style="background: {segment.color}"></span>
								<span class="legend-label">{segment.label}</span>
								<span class="legend-value">{segment.value}</span>
							</div>
						{/each}
					</div>
				{:else}
					<div class="no-data">
						<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
							<path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
						</svg>
						<span>No gaps detected</span>
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- Audit Status Bar Chart -->
	<div class="chart-card full-width">
		<h3 class="chart-title">Audit Results Distribution</h3>
		{#if auditStats.total > 0}
			<div class="bar-chart">
				{#each auditBarData as bar}
					<div class="bar-row">
						<span class="bar-label">{bar.label}</span>
						<div class="bar-track">
							<div
								class="bar-fill"
								style="width: {bar.percent}%; background: {bar.color}"
							></div>
						</div>
						<span class="bar-value">{bar.value}</span>
					</div>
				{/each}
			</div>

			<!-- Stacked Progress Bar -->
			<div class="stacked-bar-container">
				<div class="stacked-bar">
					{#each auditBarData.filter(b => b.value > 0) as bar}
						<div
							class="stacked-segment"
							style="width: {bar.percent}%; background: {bar.color}"
							title="{bar.label}: {bar.value} ({Math.round(bar.percent)}%)"
						></div>
					{/each}
				</div>
				<div class="stacked-legend">
					{#each auditBarData as bar}
						<div class="legend-item">
							<span class="legend-color" style="background: {bar.color}"></span>
							<span>{bar.label}: {Math.round(bar.percent)}%</span>
						</div>
					{/each}
				</div>
			</div>
		{:else}
			<div class="no-data centered">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4zm2 6a1 1 0 011-1h6a1 1 0 110 2H7a1 1 0 01-1-1zm1 3a1 1 0 100 2h6a1 1 0 100-2H7z" clip-rule="evenodd" />
				</svg>
				<span>No audit entries yet</span>
			</div>
		{/if}
	</div>

	<!-- Key Metrics Progress Bars -->
	<div class="metrics-section">
		<h3 class="section-title">Key Performance Indicators</h3>
		<div class="metrics-grid">
			<div class="metric-card">
				<div class="metric-header">
					<span class="metric-label">Policy Coverage</span>
					<span class="metric-value">{policies.length > 0 ? 100 : 0}%</span>
				</div>
				<div class="progress-bar">
					<div class="progress-fill good" style="width: {policies.length > 0 ? 100 : 0}%"></div>
				</div>
				<span class="metric-hint">{policies.length} policies registered</span>
			</div>

			<div class="metric-card">
				<div class="metric-header">
					<span class="metric-label">Gap Resolution</span>
					<span class="metric-value">{resolutionRate}%</span>
				</div>
				<div class="progress-bar">
					<div
						class="progress-fill"
						class:good={resolutionRate >= 70}
						class:warning={resolutionRate >= 40 && resolutionRate < 70}
						class:bad={resolutionRate < 40}
						style="width: {resolutionRate}%"
					></div>
				</div>
				<span class="metric-hint">{gapStats.resolved} of {gapStats.total} gaps resolved</span>
			</div>

			<div class="metric-card">
				<div class="metric-header">
					<span class="metric-label">Compliance Score</span>
					<span class="metric-value">{complianceRate}%</span>
				</div>
				<div class="progress-bar">
					<div
						class="progress-fill"
						class:good={complianceRate >= 80}
						class:warning={complianceRate >= 50 && complianceRate < 80}
						class:bad={complianceRate < 50}
						style="width: {complianceRate}%"
					></div>
				</div>
				<span class="metric-hint">{auditStats.compliant} compliant checks</span>
			</div>

			<div class="metric-card">
				<div class="metric-header">
					<span class="metric-label">Critical Issues</span>
					<span class="metric-value {gapStats.critical > 0 ? 'critical' : ''}">{gapStats.critical}</span>
				</div>
				<div class="progress-bar">
					<div
						class="progress-fill"
						class:bad={gapStats.critical > 0}
						class:good={gapStats.critical === 0}
						style="width: {gapStats.total > 0 ? (gapStats.critical / gapStats.total) * 100 : 0}%"
					></div>
				</div>
				<span class="metric-hint">{gapStats.critical > 0 ? 'Requires immediate attention' : 'No critical issues'}</span>
			</div>
		</div>
	</div>
</div>

<style>
	.compliance-stats {
		display: flex;
		flex-direction: column;
		gap: 1.5rem;
	}

	/* Summary Cards */
	.summary-cards {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
		gap: 1rem;
	}

	.summary-card {
		display: flex;
		align-items: center;
		gap: 1rem;
		padding: 1.25rem;
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.75rem;
		transition: transform 0.2s ease, box-shadow 0.2s ease;
	}

	.summary-card:hover {
		transform: translateY(-2px);
		box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
	}

	.card-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 3rem;
		height: 3rem;
		border-radius: 0.75rem;
		flex-shrink: 0;
	}

	.card-icon svg {
		width: 1.5rem;
		height: 1.5rem;
	}

	.card-icon.policies { background: rgba(79, 70, 229, 0.2); color: #818cf8; }
	.card-icon.gaps { background: rgba(251, 191, 36, 0.2); color: #fbbf24; }
	.card-icon.compliance { background: rgba(34, 197, 94, 0.2); color: #22c55e; }
	.card-icon.compliance.good { background: rgba(34, 197, 94, 0.2); color: #22c55e; }
	.card-icon.compliance.warning { background: rgba(251, 191, 36, 0.2); color: #fbbf24; }
	.card-icon.compliance.bad { background: rgba(239, 68, 68, 0.2); color: #ef4444; }
	.card-icon.resolution { background: rgba(96, 165, 250, 0.2); color: #60a5fa; }
	.card-icon.resolution.good { background: rgba(34, 197, 94, 0.2); color: #22c55e; }
	.card-icon.resolution.warning { background: rgba(251, 191, 36, 0.2); color: #fbbf24; }
	.card-icon.resolution.bad { background: rgba(239, 68, 68, 0.2); color: #ef4444; }

	.card-content {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
	}

	.card-value {
		font-size: 1.75rem;
		font-weight: 700;
		color: var(--color-text-primary, #fff);
		line-height: 1;
	}

	.card-label {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.card-badge {
		display: inline-block;
		padding: 0.125rem 0.5rem;
		border-radius: 1rem;
		font-size: 0.625rem;
		font-weight: 500;
		margin-top: 0.25rem;
		width: fit-content;
	}

	.card-badge.pending {
		background: rgba(251, 191, 36, 0.2);
		color: #fbbf24;
	}

	/* Charts Row */
	.charts-row {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
		gap: 1rem;
	}

	.chart-card {
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.75rem;
		padding: 1.25rem;
	}

	.chart-card.full-width {
		grid-column: 1 / -1;
	}

	.chart-title {
		margin: 0 0 1rem;
		font-size: 0.875rem;
		font-weight: 600;
		color: var(--color-text-primary, #fff);
	}

	/* Donut Chart */
	.donut-chart-container {
		display: flex;
		align-items: center;
		gap: 1.5rem;
	}

	.donut-chart {
		width: 120px;
		height: 120px;
		flex-shrink: 0;
	}

	.donut-segment {
		transition: opacity 0.2s ease;
	}

	.donut-segment:hover {
		opacity: 0.8;
	}

	.donut-value {
		font-size: 16px;
		font-weight: 700;
		fill: var(--color-text-primary, #fff);
	}

	.donut-label {
		font-size: 8px;
		fill: var(--color-text-secondary, #888);
		text-transform: uppercase;
	}

	.donut-legend {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.legend-item {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.75rem;
	}

	.legend-color {
		width: 0.75rem;
		height: 0.75rem;
		border-radius: 0.25rem;
		flex-shrink: 0;
	}

	.legend-label {
		color: var(--color-text-secondary, #888);
	}

	.legend-value {
		color: var(--color-text-primary, #fff);
		font-weight: 500;
		margin-left: auto;
	}

	/* Bar Chart */
	.bar-chart {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.bar-row {
		display: flex;
		align-items: center;
		gap: 0.75rem;
	}

	.bar-label {
		width: 80px;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
		flex-shrink: 0;
	}

	.bar-track {
		flex: 1;
		height: 1.25rem;
		background: var(--color-surface-elevated, #252545);
		border-radius: 0.25rem;
		overflow: hidden;
	}

	.bar-fill {
		height: 100%;
		border-radius: 0.25rem;
		transition: width 0.5s ease;
	}

	.bar-value {
		width: 40px;
		text-align: right;
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-text-primary, #fff);
	}

	/* Stacked Bar */
	.stacked-bar-container {
		margin-top: 1.5rem;
	}

	.stacked-bar {
		display: flex;
		height: 2rem;
		border-radius: 0.5rem;
		overflow: hidden;
	}

	.stacked-segment {
		transition: width 0.5s ease;
	}

	.stacked-legend {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem;
		margin-top: 0.75rem;
	}

	.stacked-legend .legend-item {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.stacked-legend .legend-color {
		width: 0.625rem;
		height: 0.625rem;
		border-radius: 0.125rem;
	}

	/* Metrics Section */
	.metrics-section {
		background: var(--color-surface, #16213e);
		border: 1px solid var(--color-border, #2a2a4a);
		border-radius: 0.75rem;
		padding: 1.25rem;
	}

	.section-title {
		margin: 0 0 1rem;
		font-size: 0.875rem;
		font-weight: 600;
		color: var(--color-text-primary, #fff);
	}

	.metrics-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
		gap: 1rem;
	}

	.metric-card {
		padding: 1rem;
		background: var(--color-surface-elevated, #252545);
		border-radius: 0.5rem;
	}

	.metric-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 0.5rem;
	}

	.metric-label {
		font-size: 0.75rem;
		color: var(--color-text-secondary, #888);
	}

	.metric-value {
		font-size: 1.25rem;
		font-weight: 600;
		color: var(--color-text-primary, #fff);
	}

	.metric-value.critical {
		color: #ef4444;
	}

	.progress-bar {
		height: 0.5rem;
		background: var(--color-background, #1a1a2e);
		border-radius: 0.25rem;
		overflow: hidden;
	}

	.progress-fill {
		height: 100%;
		border-radius: 0.25rem;
		transition: width 0.5s ease;
	}

	.progress-fill.good { background: #22c55e; }
	.progress-fill.warning { background: #fbbf24; }
	.progress-fill.bad { background: #ef4444; }

	.metric-hint {
		display: block;
		margin-top: 0.5rem;
		font-size: 0.625rem;
		color: var(--color-text-secondary, #888);
	}

	/* No Data State */
	.no-data {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 2rem;
		color: var(--color-text-secondary, #888);
		gap: 0.5rem;
	}

	.no-data.centered {
		min-height: 150px;
	}

	.no-data svg {
		width: 2rem;
		height: 2rem;
		color: #22c55e;
	}

	.no-data span {
		font-size: 0.875rem;
	}
</style>
