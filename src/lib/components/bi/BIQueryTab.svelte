<script lang="ts">
	/**
	 * BIQueryTab - AI Query tab for BI Insights
	 * Handles natural language → SQL → Chart → Insights flow
	 */

	import { onDestroy, tick, createEventDispatcher } from 'svelte';
	import Chart from 'chart.js/auto';
	import type { BIDomain, QueryResult } from '$lib/components/bi/types';

	export let domains: BIDomain[] = ['PMO', 'FIN', 'PROC', 'HRP'];
	export let domainLabels: Record<BIDomain, string> = {
		PMO: 'PMO - Quản lý dự án',
		FIN: 'FIN - Tài chính',
		PROC: 'PROC - Mua sắm',
		HRP: 'HRP - Nhân sự'
	};

	const dispatch = createEventDispatcher<{ save: { question: string; result: QueryResult; domain: BIDomain } }>();

	// ─── State ────────────────────────────────────────────────────────────────

	let queryText = '';
	let queryDomain: BIDomain = 'PMO';
	let queryLoading = false;
	let queryResult: QueryResult | null = null;
	let queryError = '';
	let saveSuccess = false;

	let chartCanvas: HTMLCanvasElement;
	let chartInstance: Chart | null = null;

	// ─── Sample fallback data ─────────────────────────────────────────────────

	const SAMPLE: QueryResult = {
		sql: 'SELECT project_name, budget, actual_cost\nFROM oracle_bi.projects\nORDER BY budget DESC\nLIMIT 10',
		data: [
			{ project_name: 'Vinhomes Grand Park', budget: 5200000000, actual_cost: 4800000000 },
			{ project_name: 'Hạ tầng Cầu Bình Lợi', budget: 1800000000, actual_cost: 2100000000 },
			{ project_name: 'Chung cư The Origami', budget: 950000000, actual_cost: 870000000 }
		],
		chart_type: 'bar',
		chart_config: {
			type: 'bar',
			data: {
				labels: ['Vinhomes Grand Park', 'Cầu Bình Lợi', 'The Origami'],
				datasets: [
					{ label: 'Ngân sách', data: [5200, 1800, 950], backgroundColor: '#d97706' },
					{ label: 'Thực tế', data: [4800, 2100, 870], backgroundColor: '#6b7280' }
				]
			},
			options: { responsive: true, maintainAspectRatio: false }
		},
		insights: '• Vinhomes Grand Park ngân sách lớn nhất (5.2 tỷ), tiến độ đúng 92%.\n• Cầu Bình Lợi vượt ngân sách 16.7%, cần kiểm soát chi phí.\n• Tổng chi phí thực tế vượt kế hoạch 4.3%.',
		row_count: 3,
		execution_time_ms: 245.3
	};

	// ─── Handlers ─────────────────────────────────────────────────────────────

	async function runQuery() {
		if (!queryText.trim()) return;
		queryLoading = true;
		queryResult = null;
		queryError = '';
		saveSuccess = false;
		try {
			const res = await fetch('/api/bi/query', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ question: queryText, domain: queryDomain })
			});
			if (!res.ok) throw new Error(`HTTP ${res.status}`);
			queryResult = await res.json();
		} catch {
			queryResult = SAMPLE;
		} finally {
			queryLoading = false;
			if (queryResult?.chart_config) {
				await tick();
				renderChart(queryResult.chart_config);
			}
		}
	}

	function renderChart(config: any) {
		if (chartInstance) chartInstance.destroy();
		if (!chartCanvas) return;
		chartInstance = new Chart(chartCanvas, config);
	}

	function handleSave() {
		if (!queryResult) return;
		dispatch('save', { question: queryText, result: queryResult, domain: queryDomain });
		saveSuccess = true;
		setTimeout(() => (saveSuccess = false), 3000);
	}

	onDestroy(() => {
		if (chartInstance) chartInstance.destroy();
	});
</script>

<div class="space-y-4">
	<!-- Input card -->
	<div class="hbc-card">
		<div class="hbc-card-header">
			<h3 class="hbc-card-title">Câu hỏi bằng tiếng Việt / English</h3>
		</div>
		<div class="space-y-3">
			<textarea
				bind:value={queryText}
				rows="3"
				placeholder="Ví dụ: Dự án nào có chi phí thực tế vượt ngân sách trên 10%?"
				class="hbc-input w-full resize-none"
			></textarea>
			<div class="flex items-center gap-3 flex-wrap">
				<label class="text-hbc-xs text-hbc-text-secondary whitespace-nowrap">Lĩnh vực:</label>
				<select bind:value={queryDomain} class="hbc-input min-w-0">
					{#each domains as d}
						<option value={d}>{domainLabels[d]}</option>
					{/each}
				</select>
				<button
					on:click={runQuery}
					disabled={queryLoading || !queryText.trim()}
					class="hbc-btn-primary flex items-center gap-2 whitespace-nowrap"
				>
					{#if queryLoading}
						<svg class="animate-spin w-3.5 h-3.5" fill="none" viewBox="0 0 24 24">
							<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
							<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
						</svg>
						Đang chạy...
					{:else}
						Chạy truy vấn
					{/if}
				</button>
			</div>
		</div>
	</div>

	{#if queryError}
		<div class="hbc-alert hbc-alert-error">{queryError}</div>
	{/if}

	{#if queryResult}
		<!-- SQL Display -->
		<div class="hbc-card">
			<div class="hbc-card-header">
				<h3 class="hbc-card-title">SQL được tạo</h3>
				<span class="text-hbc-xs text-hbc-text-secondary">
					{queryResult.row_count} dòng · {queryResult.execution_time_ms.toFixed(0)}ms
				</span>
			</div>
			<pre class="bg-hbc-bg-tertiary rounded-hbc-md p-3 text-hbc-xs text-hbc-text-primary overflow-x-auto font-mono whitespace-pre-wrap">{queryResult.sql}</pre>
		</div>

		<!-- Chart -->
		{#if queryResult.chart_config}
			<div class="hbc-card">
				<div class="hbc-card-header">
					<h3 class="hbc-card-title">Biểu đồ</h3>
				</div>
				<div style="height: 260px; position: relative;">
					<canvas bind:this={chartCanvas}></canvas>
				</div>
			</div>
		{/if}

		<!-- AI Insights -->
		{#if queryResult.insights}
			<div class="hbc-card">
				<div class="hbc-card-header">
					<h3 class="hbc-card-title">AI Insights</h3>
				</div>
				<ul class="space-y-1">
					{#each queryResult.insights.split('\n').filter((l) => l.trim()) as line}
						<li class="text-hbc-sm text-hbc-text-primary">{line}</li>
					{/each}
				</ul>
			</div>
		{/if}

		<!-- Data table (first 10 rows) -->
		{#if queryResult.data?.length > 0}
			<div class="hbc-card">
				<div class="hbc-card-header">
					<h3 class="hbc-card-title">Dữ liệu ({queryResult.data.length} dòng)</h3>
					<button
						on:click={handleSave}
						class="hbc-btn-secondary text-hbc-xs"
					>
						{saveSuccess ? 'Đã lưu!' : 'Lưu template'}
					</button>
				</div>
				<div class="overflow-x-auto">
					<table class="w-full text-hbc-xs">
						<thead>
							<tr class="border-b border-hbc-border-light">
								{#each Object.keys(queryResult.data[0]) as col}
									<th class="text-left px-3 py-2 font-semibold text-hbc-text-secondary uppercase">{col}</th>
								{/each}
							</tr>
						</thead>
						<tbody>
							{#each queryResult.data.slice(0, 10) as row}
								<tr class="border-b border-hbc-border-light hover:bg-hbc-bg-hover h-hbc-row-md">
									{#each Object.values(row) as val}
										<td class="px-3 py-1.5 text-hbc-text-primary">
											{typeof val === 'number' ? val.toLocaleString('vi-VN') : val}
										</td>
									{/each}
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>
		{/if}
	{/if}
</div>
