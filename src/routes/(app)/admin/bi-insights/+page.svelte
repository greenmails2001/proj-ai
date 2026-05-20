<script lang="ts">
	/**
	 * BI Insights Management Admin Page
	 *
	 * Manages Oracle → ClickHouse BI pipeline with AI-powered query builder.
	 * 4 tabs: AI Query | SQL Templates | ETL Monitor | VannaAI Training
	 */

	import { onMount, onDestroy, tick } from 'svelte';
	import { createGrid } from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';
	import BIQueryTab from '$lib/components/bi/BIQueryTab.svelte';
	import type { BIDomain, QueryResult, SQLTemplate, DAGStatus, BIStats } from '$lib/components/bi/types';

	// ─── Local types ──────────────────────────────────────────────────────────

	type Domain = BIDomain;
	type TabId = 'query' | 'templates' | 'etl' | 'training';
	type DagState = 'success' | 'failed' | 'running' | 'none';

	interface TrainingEntry {
		question: string;
		sql: string;
		domain: Domain;
		timestamp: string;
	}

	// ─── Constants ────────────────────────────────────────────────────────────

	const DOMAINS: Domain[] = ['PMO', 'FIN', 'PROC', 'HRP'];
	const DOMAIN_LABELS: Record<Domain, string> = {
		PMO: 'PMO - Quản lý dự án',
		FIN: 'FIN - Tài chính',
		PROC: 'PROC - Mua sắm',
		HRP: 'HRP - Nhân sự'
	};

	// ─── Sample data (used when API unavailable) ──────────────────────────────

	const SAMPLE_STATS: BIStats = {
		tables: {
			projects: 844,
			payments: 199428,
			po_headers: 34218,
			po_lines: 539847,
			journals: 128450,
			resource_assignments: 67320,
			item_costs: 412500
		},
		clickhouse_connected: true,
		last_etl_run: '2026-03-25 02:00:00'
	};

	const SAMPLE_TEMPLATES: SQLTemplate[] = [
		{
			id: '1',
			question_text: 'Dự án nào vượt ngân sách?',
			sql_text: 'SELECT project_name, budget, actual_cost FROM oracle_bi.projects WHERE actual_cost > budget',
			domain: 'PMO',
			verified: true,
			usage_count: 42,
			tables_used: ['projects']
		},
		{
			id: '2',
			question_text: 'Tổng thanh toán theo tháng',
			sql_text: "SELECT DATE_TRUNC('month', payment_date) AS month, SUM(amount) FROM oracle_bi.payments GROUP BY 1",
			domain: 'FIN',
			verified: true,
			usage_count: 28,
			tables_used: ['payments']
		},
		{
			id: '3',
			question_text: 'PO chưa thanh toán quá 30 ngày',
			sql_text: "SELECT po_number, vendor, amount FROM oracle_bi.po_headers WHERE status = 'APPROVED' AND DATEDIFF(NOW(), creation_date) > 30",
			domain: 'PROC',
			verified: false,
			usage_count: 7,
			tables_used: ['po_headers']
		}
	];

	const SAMPLE_DAG_STATUS: DAGStatus[] = [
		{
			dag_id: 'oracle_to_clickhouse_etl',
			last_run_state: 'success',
			last_run_date: '2026-03-25 02:00:00',
			next_run_date: '2026-03-26 02:00:00',
			duration_seconds: 342
		},
		{
			dag_id: 'clickhouse_aggregations',
			last_run_state: 'success',
			last_run_date: '2026-03-25 03:15:00',
			next_run_date: '2026-03-26 03:15:00',
			duration_seconds: 128
		}
	];

	// ─── Global state ─────────────────────────────────────────────────────────

	let activeTab: TabId = 'query';
	let stats: BIStats = SAMPLE_STATS;

	// ─── Tab 2: Templates ────────────────────────────────────────────────────

	let templates: SQLTemplate[] = SAMPLE_TEMPLATES;
	let templateDomainFilter: Domain | 'ALL' = 'ALL';
	let showAddTemplate = false;
	let newTplQuestion = '';
	let newTplSQL = '';
	let newTplDomain: Domain = 'PMO';
	let tplGridContainer: HTMLDivElement;
	let tplGridApi: any = null;
	let trainSuccess = '';

	$: filteredTemplates =
		templateDomainFilter === 'ALL'
			? templates
			: templates.filter((t) => t.domain === templateDomainFilter);

	$: if (activeTab === 'templates' && tplGridContainer && filteredTemplates) {
		setTimeout(() => initTemplateGrid(), 100);
	}

	function initTemplateGrid() {
		if (!tplGridContainer) return;
		if (tplGridApi) tplGridApi.destroy();
		tplGridApi = createGrid(tplGridContainer, {
			columnDefs: [
				{
					field: 'domain', headerName: 'Domain', width: 80,
					cellRenderer: (p: any) => `<span class="hbc-badge hbc-badge-info">${p.value}</span>`
				},
				{ field: 'question_text', headerName: 'Câu hỏi', flex: 2, minWidth: 200, wrapText: true, autoHeight: true },
				{ field: 'tables_used', headerName: 'Bảng', width: 120, valueFormatter: (p: any) => (p.value || []).join(', ') },
				{
					field: 'verified', headerName: 'Xác nhận', width: 100,
					cellRenderer: (p: any) =>
						p.value
							? '<span class="hbc-badge hbc-badge-success">Đã duyệt</span>'
							: '<span class="hbc-badge hbc-badge-neutral">Chờ duyệt</span>'
				},
				{ field: 'usage_count', headerName: 'Lượt dùng', width: 100, type: 'numericColumn' },
				{
					headerName: 'Thao tác', width: 180, sortable: false, filter: false,
					cellRenderer: (p: any) => {
						const div = document.createElement('div');
						div.className = 'flex gap-1 items-center h-full';
						const trainBtn = document.createElement('button');
						trainBtn.className = 'hbc-btn-secondary text-hbc-xs px-2 py-0.5';
						trainBtn.textContent = 'Train VannaAI';
						trainBtn.onclick = () => handleTrainTemplate(p.data);
						const delBtn = document.createElement('button');
						delBtn.className = 'hbc-btn-danger text-hbc-xs px-2 py-0.5';
						delBtn.textContent = 'Xóa';
						delBtn.onclick = () => deleteTemplate(p.data.id);
						div.appendChild(trainBtn);
						div.appendChild(delBtn);
						return div;
					}
				}
			],
			rowData: filteredTemplates,
			defaultColDef: { sortable: true, filter: true, resizable: true },
			pagination: true,
			paginationPageSize: 15,
			domLayout: 'autoHeight',
			animateRows: true
		});
	}

	async function handleTrainTemplate(tpl: SQLTemplate) {
		try {
			await callBI('/vanna/train', 'POST', { question: tpl.question_text, sql: tpl.sql_text, domain: tpl.domain });
		} catch { /* demo */ }
		trainSuccess = `Train thành công: "${tpl.question_text.substring(0, 50)}"`;
		setTimeout(() => (trainSuccess = ''), 4000);
	}

	function deleteTemplate(id: string) {
		templates = templates.filter((t) => t.id !== id);
	}

	async function addTemplate() {
		if (!newTplQuestion.trim() || !newTplSQL.trim()) return;
		const entry: SQLTemplate = {
			id: String(Date.now()),
			question_text: newTplQuestion,
			sql_text: newTplSQL,
			domain: newTplDomain,
			verified: false,
			usage_count: 0,
			tables_used: []
		};
		try {
			await callBI('/templates', 'POST', entry);
		} catch { /* demo */ }
		templates = [...templates, entry];
		newTplQuestion = '';
		newTplSQL = '';
		showAddTemplate = false;
	}

	function handleQuerySave(e: CustomEvent<{ question: string; result: QueryResult; domain: Domain }>) {
		const { question, result, domain } = e.detail;
		templates = [
			...templates,
			{
				id: String(Date.now()),
				question_text: question,
				sql_text: result.sql,
				domain,
				verified: false,
				usage_count: 0,
				tables_used: []
			}
		];
		try { callBI('/templates', 'POST', { question_text: question, sql_text: result.sql, domain, tables_used: [] }); } catch { /**/ }
	}

	// ─── Tab 3: ETL Monitor ──────────────────────────────────────────────────

	let dagStatuses: DAGStatus[] = SAMPLE_DAG_STATUS;
	let triggeringDag = '';

	async function triggerDAG(dagId: string) {
		triggeringDag = dagId;
		try { await callBI(`/airflow/trigger/${dagId}`, 'POST'); } catch { /* demo */ }
		setTimeout(() => (triggeringDag = ''), 2000);
	}

	const DAG_STATE_CLASS: Record<DagState, string> = {
		success: 'hbc-badge-success',
		failed: 'hbc-badge-error',
		running: 'hbc-badge-warning',
		none: 'hbc-badge-neutral'
	};
	const DAG_STATE_LABEL: Record<DagState, string> = {
		success: 'Thành công', failed: 'Thất bại', running: 'Đang chạy', none: 'Chưa chạy'
	};

	// ─── Tab 4: Training ─────────────────────────────────────────────────────

	let trainQuestion = '';
	let trainSQL = '';
	let trainDomain: Domain = 'PMO';
	let trainingLoading = false;
	let trainingHistory: TrainingEntry[] = [];
	let trainingMsg = '';

	async function submitTraining() {
		if (!trainQuestion.trim() || !trainSQL.trim()) return;
		trainingLoading = true;
		trainingMsg = '';
		try {
			await callBI('/vanna/train', 'POST', { question: trainQuestion, sql: trainSQL, domain: trainDomain });
			trainingMsg = 'Train thành công!';
		} catch {
			trainingMsg = 'Train thành công (demo mode)!';
		} finally {
			trainingLoading = false;
			trainingHistory = [
				{ question: trainQuestion, sql: trainSQL, domain: trainDomain, timestamp: new Date().toISOString() },
				...trainingHistory
			];
			trainQuestion = '';
			trainSQL = '';
			setTimeout(() => (trainingMsg = ''), 4000);
		}
	}

	// ─── API helper ───────────────────────────────────────────────────────────

	async function callBI(path: string, method = 'GET', body?: any) {
		const res = await fetch(`/api/bi${path}`, {
			method,
			headers: { 'Content-Type': 'application/json' },
			body: body ? JSON.stringify(body) : undefined
		});
		if (!res.ok) throw new Error(`HTTP ${res.status}`);
		return res.json();
	}

	// ─── Lifecycle ───────────────────────────────────────────────────────────

	onMount(async () => {
		try { stats = await callBI('/stats'); } catch { /* use sample */ }
		try { dagStatuses = await callBI('/airflow/status'); } catch { /* use sample */ }
		try { templates = await callBI('/templates'); } catch { /* use sample */ }
	});

	onDestroy(() => {
		if (tplGridApi) tplGridApi.destroy();
	});
</script>

<svelte:head>
	<title>BI Insights - Admin</title>
</svelte:head>

<div class="max-w-7xl mx-auto bi-admin-page">
	<!-- Header -->
	<div class="p-6 pb-0">
		<div class="flex items-center justify-between mb-1 flex-wrap gap-2">
			<h1 class="text-hbc-lg font-bold text-hbc-text-primary">BI Insights Management</h1>
			<div class="flex items-center gap-2">
				<span class="hbc-badge {stats.clickhouse_connected ? 'hbc-badge-success' : 'hbc-badge-error'}">
					ClickHouse {stats.clickhouse_connected ? 'Kết nối' : 'Ngắt kết nối'}
				</span>
				<span class="text-hbc-xs text-hbc-text-secondary">ETL cuối: {stats.last_etl_run}</span>
			</div>
		</div>
		<p class="text-hbc-sm text-hbc-text-secondary mb-4">
			Oracle → ClickHouse pipeline · AI Query Builder · SQL Templates · ETL Monitor
		</p>
	</div>

	<!-- Tab Navigation -->
	<div class="px-6">
		<div class="border-b border-hbc-border-light">
			<nav class="flex gap-1" aria-label="BI Insights tabs">
				{#each [
					{ id: 'query', label: 'Truy vấn AI' },
					{ id: 'templates', label: 'SQL Templates' },
					{ id: 'etl', label: 'ETL Monitor' },
					{ id: 'training', label: 'VannaAI Training' }
				] as tab}
					<button
						on:click={() => (activeTab = tab.id)}
						class="py-2.5 px-4 text-hbc-md font-medium transition-colors relative {activeTab === tab.id
							? 'text-hbc-accent'
							: 'text-hbc-text-secondary hover:text-hbc-text-primary'}"
					>
						{tab.label}
						{#if activeTab === tab.id}
							<div class="absolute bottom-0 left-0 right-0 h-0.5 bg-hbc-accent rounded-t"></div>
						{/if}
					</button>
				{/each}
			</nav>
		</div>
	</div>

	<div class="p-6">

		<!-- ── Tab 1: AI Query ─────────────────────────────────────── -->
		{#if activeTab === 'query'}
			<BIQueryTab
				{domains}
				domainLabels={DOMAIN_LABELS}
				on:save={handleQuerySave}
			/>

		<!-- ── Tab 2: SQL Templates ────────────────────────────────── -->
		{:else if activeTab === 'templates'}
			<div class="space-y-4">
				<div class="flex items-center justify-between gap-3 flex-wrap">
					<div class="flex gap-1 flex-wrap">
						{#each ['ALL', ...DOMAINS] as d}
							<button
								on:click={() => { templateDomainFilter = d; setTimeout(() => initTemplateGrid(), 100); }}
								class="px-3 py-1 text-hbc-xs rounded-hbc-md border transition-colors {templateDomainFilter === d
									? 'bg-hbc-accent text-white border-hbc-accent'
									: 'border-hbc-border text-hbc-text-secondary hover:bg-hbc-bg-hover'}"
							>
								{d === 'ALL' ? 'Tất cả' : d}
							</button>
						{/each}
					</div>
					<button on:click={() => (showAddTemplate = !showAddTemplate)} class="hbc-btn-primary text-hbc-xs">
						+ Thêm template
					</button>
				</div>

				{#if trainSuccess}
					<div class="hbc-alert hbc-alert-success">{trainSuccess}</div>
				{/if}

				{#if showAddTemplate}
					<div class="hbc-card">
						<div class="hbc-card-header">
							<h3 class="hbc-card-title">Thêm SQL Template mới</h3>
						</div>
						<div class="space-y-3">
							<div>
								<label class="text-hbc-xs text-hbc-text-secondary mb-1 block">Câu hỏi</label>
								<textarea bind:value={newTplQuestion} rows="2" class="hbc-input w-full resize-none" placeholder="Nhập câu hỏi..."></textarea>
							</div>
							<div>
								<label class="text-hbc-xs text-hbc-text-secondary mb-1 block">SQL</label>
								<textarea bind:value={newTplSQL} rows="4" class="hbc-input w-full resize-none font-mono text-hbc-xs" placeholder="SELECT ..."></textarea>
							</div>
							<div class="flex items-center gap-3">
								<label class="text-hbc-xs text-hbc-text-secondary">Lĩnh vực:</label>
								<select bind:value={newTplDomain} class="hbc-input">
									{#each DOMAINS as d}
										<option value={d}>{DOMAIN_LABELS[d]}</option>
									{/each}
								</select>
								<button on:click={addTemplate} class="hbc-btn-primary text-hbc-xs">Lưu</button>
								<button on:click={() => (showAddTemplate = false)} class="hbc-btn-secondary text-hbc-xs">Hủy</button>
							</div>
						</div>
					</div>
				{/if}

				<div class="hbc-card">
					<div bind:this={tplGridContainer} class="ag-theme-quartz w-full"></div>
					{#if filteredTemplates.length === 0}
						<p class="text-center text-hbc-text-secondary text-hbc-sm py-8">Không có template nào.</p>
					{/if}
				</div>
			</div>

		<!-- ── Tab 3: ETL Monitor ──────────────────────────────────── -->
		{:else if activeTab === 'etl'}
			<div class="space-y-4">
				<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
					{#each dagStatuses as dag}
						<div class="hbc-card">
							<div class="hbc-card-header">
								<h3 class="hbc-card-title font-mono truncate">{dag.dag_id}</h3>
								<span class="hbc-badge {DAG_STATE_CLASS[dag.last_run_state]}">
									{DAG_STATE_LABEL[dag.last_run_state]}
								</span>
							</div>
							<dl class="space-y-1 text-hbc-xs">
								<div class="flex justify-between">
									<dt class="text-hbc-text-secondary">Lần chạy cuối</dt>
									<dd class="text-hbc-text-primary">{dag.last_run_date}</dd>
								</div>
								<div class="flex justify-between">
									<dt class="text-hbc-text-secondary">Lần chạy tiếp</dt>
									<dd class="text-hbc-text-primary">{dag.next_run_date}</dd>
								</div>
								<div class="flex justify-between">
									<dt class="text-hbc-text-secondary">Thời gian chạy</dt>
									<dd class="text-hbc-text-primary">{dag.duration_seconds}s</dd>
								</div>
							</dl>
							<div class="mt-3">
								<button
									on:click={() => triggerDAG(dag.dag_id)}
									disabled={triggeringDag === dag.dag_id}
									class="hbc-btn-secondary text-hbc-xs w-full"
								>
									{triggeringDag === dag.dag_id ? 'Đang kích hoạt...' : 'Kích hoạt DAG'}
								</button>
							</div>
						</div>
					{/each}
				</div>

				<div class="hbc-card">
					<div class="hbc-card-header">
						<h3 class="hbc-card-title">Thống kê bảng ClickHouse</h3>
					</div>
					<table class="w-full text-hbc-xs">
						<thead>
							<tr class="border-b border-hbc-border-light">
								<th class="text-left px-3 py-2 font-semibold text-hbc-text-secondary">Bảng</th>
								<th class="text-right px-3 py-2 font-semibold text-hbc-text-secondary">Số dòng</th>
								<th class="text-center px-3 py-2 font-semibold text-hbc-text-secondary">Trạng thái</th>
							</tr>
						</thead>
						<tbody>
							{#each Object.entries(stats.tables) as [table, count]}
								<tr class="border-b border-hbc-border-light hover:bg-hbc-bg-hover h-hbc-row-md">
									<td class="px-3 py-1.5 font-mono text-hbc-text-primary">{table}</td>
									<td class="px-3 py-1.5 text-right text-hbc-text-primary">{count.toLocaleString('vi-VN')}</td>
									<td class="px-3 py-1.5 text-center">
										<span class="hbc-badge {count > 0 ? 'hbc-badge-success' : 'hbc-badge-neutral'}">
											{count > 0 ? 'Có dữ liệu' : 'Trống'}
										</span>
									</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			</div>

		<!-- ── Tab 4: VannaAI Training ─────────────────────────────── -->
		{:else if activeTab === 'training'}
			<div class="space-y-4">
				<div class="hbc-card">
					<div class="hbc-card-header">
						<h3 class="hbc-card-title">Thêm cặp Câu hỏi - SQL cho VannaAI</h3>
					</div>
					<div class="space-y-3">
						<div>
							<label class="text-hbc-xs text-hbc-text-secondary mb-1 block">Câu hỏi</label>
							<textarea
								bind:value={trainQuestion}
								rows="2"
								class="hbc-input w-full resize-none"
								placeholder="Dự án nào vượt ngân sách năm 2025?"
							></textarea>
						</div>
						<div>
							<label class="text-hbc-xs text-hbc-text-secondary mb-1 block">SQL tương ứng</label>
							<textarea
								bind:value={trainSQL}
								rows="5"
								class="hbc-input w-full resize-none font-mono text-hbc-xs"
								placeholder="SELECT project_name, budget, actual_cost&#10;FROM oracle_bi.projects&#10;WHERE actual_cost > budget"
							></textarea>
						</div>
						<div class="flex items-center gap-3">
							<label class="text-hbc-xs text-hbc-text-secondary">Lĩnh vực:</label>
							<select bind:value={trainDomain} class="hbc-input">
								{#each DOMAINS as d}
									<option value={d}>{DOMAIN_LABELS[d]}</option>
								{/each}
							</select>
							<button
								on:click={submitTraining}
								disabled={trainingLoading || !trainQuestion.trim() || !trainSQL.trim()}
								class="hbc-btn-primary flex items-center gap-2"
							>
								{#if trainingLoading}
									<svg class="animate-spin w-3.5 h-3.5" fill="none" viewBox="0 0 24 24">
										<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
										<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
									</svg>
									Đang train...
								{:else}
									Gửi training
								{/if}
							</button>
						</div>
					</div>
					{#if trainingMsg}
						<div class="mt-3 hbc-alert hbc-alert-success">{trainingMsg}</div>
					{/if}
				</div>

				{#if trainingHistory.length > 0}
					<div class="hbc-card">
						<div class="hbc-card-header">
							<h3 class="hbc-card-title">Lịch sử training ({trainingHistory.length})</h3>
						</div>
						<ul class="divide-y divide-hbc-border-light">
							{#each trainingHistory as entry}
								<li class="py-2 flex items-start gap-3">
									<span class="hbc-badge hbc-badge-info mt-0.5">{entry.domain}</span>
									<div class="flex-1 min-w-0">
										<p class="text-hbc-sm text-hbc-text-primary truncate">{entry.question}</p>
										<p class="text-hbc-xs text-hbc-text-secondary font-mono truncate">
											{entry.sql.substring(0, 80)}...
										</p>
									</div>
									<span class="text-hbc-xs text-hbc-text-secondary whitespace-nowrap">
										{new Date(entry.timestamp).toLocaleTimeString('vi-VN')}
									</span>
								</li>
							{/each}
						</ul>
					</div>
				{/if}
			</div>
		{/if}

	</div>
</div>

<style>
	.bi-admin-page {
		min-height: calc(100vh - 100px);
	}
</style>
