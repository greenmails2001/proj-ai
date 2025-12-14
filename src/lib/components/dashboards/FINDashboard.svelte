<script lang="ts">
	/**
	 * FIN Dashboard - Finance & Budget Management
	 *
	 * AI-powered dashboard for financial oversight
	 * Shows budget tracking, cost analysis, cash flow, and AI insights
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { fade } from 'svelte/transition';
	import { selectedProject } from '$lib/stores/hbcai-commands';
	import { sendChatMessage, getProjects, type LangGraphProject } from '$lib/apis/langgraph';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// State
	let loading = true;
	let projects: LangGraphProject[] = [];
	let dashboardData: FinanceDashboardData | null = null;
	let aiInsight: string = '';
	let aiLoading = false;
	let activeTab: 'overview' | 'budget' | 'cashflow' | 'insights' = 'overview';

	interface BudgetItem {
		id: number;
		projectName: string;
		category: string;
		planned: number;
		actual: number;
		variance: number;
		variancePercent: number;
	}

	interface CashFlowItem {
		month: string;
		inflow: number;
		outflow: number;
		balance: number;
	}

	interface FinanceDashboardData {
		totalBudget: number;
		totalSpent: number;
		totalCommitted: number;
		remainingBudget: number;
		budgetUtilization: number;
		costVariance: number;
		costVariancePercent: number;
		totalContracts: number;
		pendingPayments: number;
		overduPayments: number;
		budgetItems: BudgetItem[];
		cashFlow: CashFlowItem[];
	}

	onMount(async () => {
		await loadDashboard();
	});

	async function loadDashboard() {
		loading = true;
		try {
			projects = await getProjects(localStorage.token);
			dashboardData = generateFinanceData(projects);
		} catch (e) {
			console.error('Failed to load dashboard:', e);
		} finally {
			loading = false;
		}
	}

	function generateFinanceData(projects: LangGraphProject[]): FinanceDashboardData {
		const budgetItems: BudgetItem[] = [];
		const categories = ['Nhân công', 'Vật tư', 'Máy móc', 'Thầu phụ', 'Chi phí chung'];

		projects.forEach((p, i) => {
			categories.forEach((cat, j) => {
				const planned = Math.floor(Math.random() * 5 + 1) * 1000000000;
				const actual = Math.floor(planned * (0.7 + Math.random() * 0.5));
				budgetItems.push({
					id: i * 10 + j,
					projectName: p.name,
					category: cat,
					planned,
					actual,
					variance: planned - actual,
					variancePercent: parseFloat((((planned - actual) / planned) * 100).toFixed(1))
				});
			});
		});

		const totalBudget = budgetItems.reduce((sum, b) => sum + b.planned, 0);
		const totalSpent = budgetItems.reduce((sum, b) => sum + b.actual, 0);
		const totalCommitted = totalSpent + Math.floor(totalBudget * 0.15);

		// Generate cash flow for last 6 months
		const months = ['T7', 'T8', 'T9', 'T10', 'T11', 'T12'];
		let runningBalance = 50000000000; // 50 tỷ initial
		const cashFlow: CashFlowItem[] = months.map((month) => {
			const inflow = Math.floor(Math.random() * 30 + 20) * 1000000000;
			const outflow = Math.floor(Math.random() * 25 + 18) * 1000000000;
			runningBalance = runningBalance + inflow - outflow;
			return { month, inflow, outflow, balance: runningBalance };
		});

		return {
			totalBudget,
			totalSpent,
			totalCommitted,
			remainingBudget: totalBudget - totalCommitted,
			budgetUtilization: parseFloat(((totalSpent / totalBudget) * 100).toFixed(1)),
			costVariance: totalBudget - totalSpent,
			costVariancePercent: parseFloat((((totalBudget - totalSpent) / totalBudget) * 100).toFixed(1)),
			totalContracts: Math.floor(Math.random() * 30 + 20),
			pendingPayments: Math.floor(Math.random() * 10 + 5),
			overduPayments: Math.floor(Math.random() * 5),
			budgetItems,
			cashFlow
		};
	}

	async function getAIInsight(query: string) {
		aiLoading = true;
		try {
			const response = await sendChatMessage(query, 'hbcg', localStorage.token);
			aiInsight = response.choices?.[0]?.message?.content || 'Không có phản hồi';
		} catch (e) {
			aiInsight = 'Lỗi khi lấy phân tích AI: ' + (e as Error).message;
		} finally {
			aiLoading = false;
		}
	}

	function formatCurrency(value: number): string {
		if (value >= 1e9) return (value / 1e9).toFixed(1) + ' tỷ';
		if (value >= 1e6) return (value / 1e6).toFixed(1) + ' triệu';
		return value.toLocaleString('vi-VN');
	}

	// AI Insight prompts
	const insightPrompts = [
		{
			icon: '💰',
			label: 'Phân tích ngân sách',
			query: 'Phân tích tình hình sử dụng ngân sách các dự án, xác định các hạng mục vượt dự toán'
		},
		{
			icon: '📊',
			label: 'Dự báo chi phí',
			query: 'Dự báo chi phí hoàn thành (EAC) dựa trên tiến độ thực tế và CPI'
		},
		{
			icon: '💵',
			label: 'Dòng tiền',
			query: 'Phân tích dòng tiền 6 tháng tới, dự báo nhu cầu vốn lưu động'
		},
		{
			icon: '📋',
			label: 'Thanh toán',
			query: 'Báo cáo các khoản thanh toán quá hạn và đề xuất xử lý'
		}
	];
</script>

<div class="h-full flex flex-col bg-gray-50 dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-6 py-4 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-3">
			<span class="text-2xl">💰</span>
			<div>
				<h1 class="text-xl font-bold text-gray-900 dark:text-white">Finance Dashboard</h1>
				<p class="text-sm text-gray-500">Quản lý Tài chính & Ngân sách</p>
			</div>
		</div>

		<!-- Tabs -->
		<div class="flex gap-1 bg-gray-100 dark:bg-gray-700 p-1 rounded-lg">
			{#each [
				{ id: 'overview', label: 'Tổng quan', icon: '📊' },
				{ id: 'budget', label: 'Ngân sách', icon: '💵' },
				{ id: 'cashflow', label: 'Dòng tiền', icon: '📈' },
				{ id: 'insights', label: 'AI Insights', icon: '🤖' }
			] as tab}
				<button
					type="button"
					class="px-4 py-2 text-sm font-medium rounded-md transition-colors
						{activeTab === tab.id
						? 'bg-white dark:bg-gray-600 text-blue-600 dark:text-blue-400 shadow-sm'
						: 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
					on:click={() => (activeTab = tab.id)}
				>
					{tab.icon} {tab.label}
				</button>
			{/each}
		</div>

		<!-- Refresh -->
		<button
			type="button"
			class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-500"
			on:click={loadDashboard}
		>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
			</svg>
		</button>
	</div>

	<!-- Content -->
	<div class="flex-1 overflow-auto p-6">
		{#if loading}
			<div class="flex items-center justify-center h-64">
				<Spinner className="size-8" />
				<span class="ml-3 text-gray-500">Đang tải dữ liệu...</span>
			</div>
		{:else if dashboardData}
			{#if activeTab === 'overview'}
				<!-- KPI Cards -->
				<div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6" in:fade>
					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Tổng ngân sách</div>
						<div class="text-2xl font-bold text-gray-900 dark:text-white">{formatCurrency(dashboardData.totalBudget)}</div>
						<div class="text-xs text-gray-400 mt-1">Tất cả dự án</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Đã chi tiêu</div>
						<div class="text-2xl font-bold text-blue-600">{formatCurrency(dashboardData.totalSpent)}</div>
						<div class="text-xs text-blue-500 mt-1">{dashboardData.budgetUtilization}% ngân sách</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Ngân sách còn lại</div>
						<div class="text-2xl font-bold text-green-600">{formatCurrency(dashboardData.remainingBudget)}</div>
						<div class="text-xs text-gray-400 mt-1">Sau cam kết</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Chênh lệch chi phí</div>
						<div class="text-2xl font-bold {dashboardData.costVariance >= 0 ? 'text-green-600' : 'text-red-600'}">
							{dashboardData.costVariance >= 0 ? '+' : ''}{formatCurrency(dashboardData.costVariance)}
						</div>
						<div class="text-xs text-gray-400 mt-1">{dashboardData.costVariancePercent}%</div>
					</div>
				</div>

				<!-- Contract & Payment Summary -->
				<div class="grid grid-cols-3 gap-4 mb-6">
					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<div class="flex items-center justify-between">
							<div>
								<div class="text-sm text-gray-500">Tổng hợp đồng</div>
								<div class="text-3xl font-bold text-gray-900 dark:text-white">{dashboardData.totalContracts}</div>
							</div>
							<span class="text-3xl">📋</span>
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<div class="flex items-center justify-between">
							<div>
								<div class="text-sm text-gray-500">Thanh toán chờ</div>
								<div class="text-3xl font-bold text-orange-600">{dashboardData.pendingPayments}</div>
							</div>
							<span class="text-3xl">⏳</span>
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<div class="flex items-center justify-between">
							<div>
								<div class="text-sm text-gray-500">Quá hạn</div>
								<div class="text-3xl font-bold text-red-600">{dashboardData.overduPayments}</div>
							</div>
							<span class="text-3xl">⚠️</span>
						</div>
					</div>
				</div>

				<!-- Budget by Category -->
				<div class="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
					<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white">Ngân sách theo Hạng mục</h3>
					</div>
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Hạng mục</th>
									<th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Dự toán</th>
									<th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Thực chi</th>
									<th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Chênh lệch</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.budgetItems.slice(0, 10) as item}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-6 py-3 text-sm text-gray-900 dark:text-white">{item.projectName}</td>
										<td class="px-6 py-3 text-sm text-gray-600 dark:text-gray-400">{item.category}</td>
										<td class="px-6 py-3 text-sm text-right text-gray-900 dark:text-white">{formatCurrency(item.planned)}</td>
										<td class="px-6 py-3 text-sm text-right text-gray-600 dark:text-gray-400">{formatCurrency(item.actual)}</td>
										<td class="px-6 py-3 text-sm text-right {item.variance >= 0 ? 'text-green-600' : 'text-red-600'}">
											{item.variance >= 0 ? '+' : ''}{formatCurrency(item.variance)} ({item.variancePercent}%)
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'budget'}
				<!-- Budget Detail -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">💵 Chi tiết Ngân sách</h3>

					<!-- Budget Utilization Bar -->
					<div class="mb-8">
						<div class="flex justify-between text-sm mb-2">
							<span class="text-gray-500">Sử dụng ngân sách</span>
							<span class="font-medium">{dashboardData.budgetUtilization}%</span>
						</div>
						<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-4">
							<div
								class="h-4 rounded-full transition-all {dashboardData.budgetUtilization > 90 ? 'bg-red-500' : dashboardData.budgetUtilization > 70 ? 'bg-yellow-500' : 'bg-green-500'}"
								style="width: {dashboardData.budgetUtilization}%"
							></div>
						</div>
						<div class="flex justify-between text-xs mt-1">
							<span class="text-gray-400">Đã chi: {formatCurrency(dashboardData.totalSpent)}</span>
							<span class="text-gray-400">Tổng: {formatCurrency(dashboardData.totalBudget)}</span>
						</div>
					</div>

					<!-- Budget Table -->
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Hạng mục</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Dự toán</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Thực chi</th>
									<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Tỷ lệ</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Chênh lệch</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.budgetItems as item}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-4 py-3 text-sm font-medium text-gray-900 dark:text-white">{item.projectName}</td>
										<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">{item.category}</td>
										<td class="px-4 py-3 text-sm text-right">{formatCurrency(item.planned)}</td>
										<td class="px-4 py-3 text-sm text-right">{formatCurrency(item.actual)}</td>
										<td class="px-4 py-3">
											<div class="w-full bg-gray-200 dark:bg-gray-600 rounded-full h-2">
												<div
													class="h-2 rounded-full {(item.actual / item.planned) > 1 ? 'bg-red-500' : 'bg-blue-500'}"
													style="width: {Math.min((item.actual / item.planned) * 100, 100)}%"
												></div>
											</div>
										</td>
										<td class="px-4 py-3 text-sm text-right {item.variance >= 0 ? 'text-green-600' : 'text-red-600'}">
											{item.variance >= 0 ? '+' : ''}{formatCurrency(item.variance)}
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'cashflow'}
				<!-- Cash Flow -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">📈 Dòng tiền 6 tháng</h3>

					<!-- Cash Flow Chart (Simple bar representation) -->
					<div class="grid grid-cols-6 gap-4 mb-8">
						{#each dashboardData.cashFlow as cf}
							<div class="text-center">
								<div class="h-40 flex flex-col justify-end gap-1 mb-2">
									<div
										class="bg-green-500 rounded-t"
										style="height: {(cf.inflow / 50000000000) * 100}%"
										title="Thu: {formatCurrency(cf.inflow)}"
									></div>
									<div
										class="bg-red-400 rounded-b"
										style="height: {(cf.outflow / 50000000000) * 100}%"
										title="Chi: {formatCurrency(cf.outflow)}"
									></div>
								</div>
								<div class="text-sm font-medium">{cf.month}</div>
								<div class="text-xs text-gray-500">{formatCurrency(cf.balance)}</div>
							</div>
						{/each}
					</div>

					<!-- Legend -->
					<div class="flex justify-center gap-6 text-sm">
						<div class="flex items-center gap-2">
							<div class="w-4 h-4 bg-green-500 rounded"></div>
							<span class="text-gray-600 dark:text-gray-400">Thu</span>
						</div>
						<div class="flex items-center gap-2">
							<div class="w-4 h-4 bg-red-400 rounded"></div>
							<span class="text-gray-600 dark:text-gray-400">Chi</span>
						</div>
					</div>

					<!-- Cash Flow Table -->
					<div class="mt-6 overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Tháng</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Thu</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Chi</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Ròng</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Số dư</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.cashFlow as cf, i}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-4 py-3 text-sm font-medium">{cf.month}/2024</td>
										<td class="px-4 py-3 text-sm text-right text-green-600">{formatCurrency(cf.inflow)}</td>
										<td class="px-4 py-3 text-sm text-right text-red-600">{formatCurrency(cf.outflow)}</td>
										<td class="px-4 py-3 text-sm text-right {cf.inflow - cf.outflow >= 0 ? 'text-green-600' : 'text-red-600'}">
											{cf.inflow - cf.outflow >= 0 ? '+' : ''}{formatCurrency(cf.inflow - cf.outflow)}
										</td>
										<td class="px-4 py-3 text-sm text-right font-medium">{formatCurrency(cf.balance)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'insights'}
				<!-- AI Insights -->
				<div class="space-y-6" in:fade>
					<!-- Quick Insight Buttons -->
					<div class="grid grid-cols-2 md:grid-cols-4 gap-4">
						{#each insightPrompts as prompt}
							<button
								type="button"
								class="p-4 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700
									hover:border-blue-500 hover:shadow-md transition-all text-left group"
								on:click={() => {
									dispatch('query', { query: prompt.query });
									getAIInsight(prompt.query);
								}}
								disabled={aiLoading}
							>
								<span class="text-2xl">{prompt.icon}</span>
								<div class="mt-2 font-medium text-gray-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400">
									{prompt.label}
								</div>
							</button>
						{/each}
					</div>

					<!-- AI Response -->
					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
							<span>🤖</span>
							<span>AI Financial Insights</span>
						</h3>

						{#if aiLoading}
							<div class="flex items-center gap-3 py-8">
								<Spinner className="size-5" />
								<span class="text-gray-500">Đang phân tích dữ liệu tài chính...</span>
							</div>
						{:else if aiInsight}
							<div class="prose dark:prose-invert max-w-none">
								{@html aiInsight.replace(/\n/g, '<br>')}
							</div>
						{:else}
							<div class="text-gray-500 py-8 text-center">
								<p>Chọn một loại phân tích ở trên để xem AI insights về tài chính</p>
							</div>
						{/if}
					</div>
				</div>
			{/if}
		{:else}
			<div class="text-center py-12 text-gray-500">
				<p>Không có dữ liệu dashboard</p>
			</div>
		{/if}
	</div>
</div>
