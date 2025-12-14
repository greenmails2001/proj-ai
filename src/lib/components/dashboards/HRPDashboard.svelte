<script lang="ts">
	/**
	 * HRP Dashboard - Human Resources & Productivity
	 *
	 * AI-powered dashboard for workforce management
	 * Shows workforce stats, attendance, productivity, and AI insights
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { fade } from 'svelte/transition';
	import { sendChatMessage, getProjects, type LangGraphProject } from '$lib/apis/langgraph';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// State
	let loading = true;
	let dashboardData: HRPDashboardData | null = null;
	let aiInsight: string = '';
	let aiLoading = false;
	let activeTab: 'overview' | 'workforce' | 'productivity' | 'insights' = 'overview';

	interface WorkforceItem {
		projectName: string;
		planned: number;
		actual: number;
		variance: number;
		productivity: number;
	}

	interface AttendanceRecord {
		date: string;
		present: number;
		absent: number;
		late: number;
		overtime: number;
	}

	interface SkillCategory {
		name: string;
		count: number;
		avgProductivity: number;
	}

	interface HRPDashboardData {
		totalWorkers: number;
		activeToday: number;
		absentToday: number;
		overtimeToday: number;
		avgProductivity: number;
		productivityTrend: number;
		totalMandays: number;
		plannedMandays: number;
		laborCost: number;
		laborBudget: number;
		workforce: WorkforceItem[];
		attendance: AttendanceRecord[];
		skills: SkillCategory[];
	}

	onMount(async () => {
		await loadDashboard();
	});

	async function loadDashboard() {
		loading = true;
		try {
			const projects = await getProjects(localStorage.token);
			dashboardData = generateHRPData(projects);
		} catch (e) {
			console.error('Failed to load dashboard:', e);
		} finally {
			loading = false;
		}
	}

	function generateHRPData(projects: LangGraphProject[]): HRPDashboardData {
		const workforce: WorkforceItem[] = projects.map((p) => {
			const planned = Math.floor(Math.random() * 100 + 50);
			const actual = Math.floor(planned * (0.8 + Math.random() * 0.3));
			return {
				projectName: p.name,
				planned,
				actual,
				variance: actual - planned,
				productivity: parseFloat((70 + Math.random() * 30).toFixed(1))
			};
		});

		const days = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
		const attendance: AttendanceRecord[] = days.map((date, i) => {
			const total = 450 + Math.floor(Math.random() * 100);
			const present = Math.floor(total * (0.85 + Math.random() * 0.1));
			const absent = Math.floor((total - present) * 0.6);
			const late = total - present - absent;
			return {
				date,
				present,
				absent,
				late,
				overtime: i < 5 ? Math.floor(Math.random() * 50 + 20) : 0
			};
		});

		const skills: SkillCategory[] = [
			{ name: 'Thợ xây', count: 120, avgProductivity: 85 },
			{ name: 'Thợ sắt', count: 80, avgProductivity: 82 },
			{ name: 'Thợ mộc', count: 45, avgProductivity: 78 },
			{ name: 'Thợ điện', count: 35, avgProductivity: 88 },
			{ name: 'Thợ nước', count: 30, avgProductivity: 80 },
			{ name: 'Kỹ sư', count: 55, avgProductivity: 92 },
			{ name: 'Giám sát', count: 25, avgProductivity: 95 }
		];

		const totalWorkers = skills.reduce((sum, s) => sum + s.count, 0);
		const totalMandays = workforce.reduce((sum, w) => sum + w.actual * 22, 0);
		const plannedMandays = workforce.reduce((sum, w) => sum + w.planned * 22, 0);

		return {
			totalWorkers,
			activeToday: Math.floor(totalWorkers * 0.92),
			absentToday: Math.floor(totalWorkers * 0.05),
			overtimeToday: Math.floor(totalWorkers * 0.15),
			avgProductivity: parseFloat(
				(workforce.reduce((sum, w) => sum + w.productivity, 0) / workforce.length).toFixed(1)
			),
			productivityTrend: 2.5,
			totalMandays,
			plannedMandays,
			laborCost: totalMandays * 450000,
			laborBudget: plannedMandays * 450000,
			workforce,
			attendance,
			skills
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

	function formatNumber(value: number): string {
		return value.toLocaleString('vi-VN');
	}

	// AI Insight prompts
	const insightPrompts = [
		{
			icon: '👷',
			label: 'Phân tích nhân lực',
			query: 'Phân tích tình hình nhân lực các dự án, xác định thiếu hụt và đề xuất điều phối'
		},
		{
			icon: '📊',
			label: 'Năng suất lao động',
			query: 'Phân tích năng suất lao động theo nhóm công việc, so sánh với định mức'
		},
		{
			icon: '💰',
			label: 'Chi phí nhân công',
			query: 'Phân tích chi phí nhân công so với dự toán, dự báo chi phí hoàn thành'
		},
		{
			icon: '📅',
			label: 'Chấm công',
			query: 'Báo cáo tình hình chấm công tuần này, xác định các vấn đề nghỉ phép đột xuất'
		}
	];
</script>

<div class="h-full flex flex-col bg-gray-50 dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-6 py-4 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-3">
			<span class="text-2xl">👷</span>
			<div>
				<h1 class="text-xl font-bold text-gray-900 dark:text-white">HR & Productivity Dashboard</h1>
				<p class="text-sm text-gray-500">Quản lý Nhân sự & Năng suất</p>
			</div>
		</div>

		<!-- Tabs -->
		<div class="flex gap-1 bg-gray-100 dark:bg-gray-700 p-1 rounded-lg">
			{#each [
				{ id: 'overview', label: 'Tổng quan', icon: '📊' },
				{ id: 'workforce', label: 'Nhân lực', icon: '👷' },
				{ id: 'productivity', label: 'Năng suất', icon: '📈' },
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
						<div class="text-sm text-gray-500 mb-1">Tổng nhân sự</div>
						<div class="text-2xl font-bold text-gray-900 dark:text-white">{formatNumber(dashboardData.totalWorkers)}</div>
						<div class="text-xs text-green-500 mt-1">{dashboardData.activeToday} đang làm việc</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Vắng mặt hôm nay</div>
						<div class="text-2xl font-bold text-orange-600">{dashboardData.absentToday}</div>
						<div class="text-xs text-gray-400 mt-1">{((dashboardData.absentToday / dashboardData.totalWorkers) * 100).toFixed(1)}%</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Năng suất TB</div>
						<div class="text-2xl font-bold text-blue-600">{dashboardData.avgProductivity}%</div>
						<div class="text-xs {dashboardData.productivityTrend >= 0 ? 'text-green-500' : 'text-red-500'} mt-1">
							{dashboardData.productivityTrend >= 0 ? '↑' : '↓'} {Math.abs(dashboardData.productivityTrend)}% vs tuần trước
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Chi phí nhân công</div>
						<div class="text-2xl font-bold text-green-600">{formatCurrency(dashboardData.laborCost)}</div>
						<div class="text-xs text-gray-400 mt-1">/ {formatCurrency(dashboardData.laborBudget)}</div>
					</div>
				</div>

				<!-- Attendance Chart -->
				<div class="grid grid-cols-2 gap-6 mb-6">
					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white mb-4">📅 Chấm công tuần này</h3>
						<div class="grid grid-cols-7 gap-2">
							{#each dashboardData.attendance as day}
								<div class="text-center">
									<div class="h-24 flex flex-col justify-end gap-0.5 mb-2">
										<div
											class="bg-green-500 rounded-t"
											style="height: {(day.present / 550) * 100}%"
											title="Có mặt: {day.present}"
										></div>
										<div
											class="bg-red-400"
											style="height: {(day.absent / 550) * 100}%"
											title="Vắng: {day.absent}"
										></div>
										<div
											class="bg-yellow-400 rounded-b"
											style="height: {(day.late / 550) * 100}%"
											title="Đi muộn: {day.late}"
										></div>
									</div>
									<div class="text-xs font-medium">{day.date}</div>
								</div>
							{/each}
						</div>
						<div class="flex justify-center gap-4 mt-4 text-xs">
							<div class="flex items-center gap-1">
								<div class="w-3 h-3 bg-green-500 rounded"></div>
								<span>Có mặt</span>
							</div>
							<div class="flex items-center gap-1">
								<div class="w-3 h-3 bg-red-400 rounded"></div>
								<span>Vắng</span>
							</div>
							<div class="flex items-center gap-1">
								<div class="w-3 h-3 bg-yellow-400 rounded"></div>
								<span>Đi muộn</span>
							</div>
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white mb-4">🔧 Phân bố kỹ năng</h3>
						<div class="space-y-3">
							{#each dashboardData.skills as skill}
								<div class="flex items-center gap-3">
									<div class="w-20 text-sm text-gray-600 dark:text-gray-400">{skill.name}</div>
									<div class="flex-1 bg-gray-200 dark:bg-gray-700 rounded-full h-3">
										<div
											class="bg-blue-500 h-3 rounded-full"
											style="width: {(skill.count / dashboardData.totalWorkers) * 100}%"
										></div>
									</div>
									<div class="w-10 text-sm font-medium text-right">{skill.count}</div>
								</div>
							{/each}
						</div>
					</div>
				</div>

				<!-- Workforce by Project -->
				<div class="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
					<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white">Nhân lực theo Dự án</h3>
					</div>
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Kế hoạch</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Thực tế</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Chênh lệch</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Năng suất</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.workforce as wf}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-6 py-3 text-sm font-medium text-gray-900 dark:text-white">{wf.projectName}</td>
										<td class="px-6 py-3 text-sm text-center">{wf.planned}</td>
										<td class="px-6 py-3 text-sm text-center">{wf.actual}</td>
										<td class="px-6 py-3 text-sm text-center {wf.variance >= 0 ? 'text-green-600' : 'text-red-600'}">
											{wf.variance >= 0 ? '+' : ''}{wf.variance}
										</td>
										<td class="px-6 py-3 text-center">
											<span class="px-2 py-1 text-xs rounded-full {wf.productivity >= 80 ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400' : wf.productivity >= 60 ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400' : 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400'}">
												{wf.productivity}%
											</span>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'workforce'}
				<!-- Workforce Detail -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">👷 Chi tiết Nhân lực</h3>

					<!-- Mandays Progress -->
					<div class="mb-8">
						<div class="flex justify-between text-sm mb-2">
							<span class="text-gray-500">Ngày công thực tế / Kế hoạch</span>
							<span class="font-medium">{((dashboardData.totalMandays / dashboardData.plannedMandays) * 100).toFixed(1)}%</span>
						</div>
						<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-4">
							<div
								class="h-4 rounded-full bg-blue-500"
								style="width: {Math.min((dashboardData.totalMandays / dashboardData.plannedMandays) * 100, 100)}%"
							></div>
						</div>
						<div class="flex justify-between text-xs mt-1">
							<span class="text-gray-400">Thực tế: {formatNumber(dashboardData.totalMandays)} ngày công</span>
							<span class="text-gray-400">Kế hoạch: {formatNumber(dashboardData.plannedMandays)} ngày công</span>
						</div>
					</div>

					<!-- Skills Distribution -->
					<h4 class="font-medium text-gray-900 dark:text-white mb-4">Phân bố theo Kỹ năng</h4>
					<div class="grid grid-cols-2 md:grid-cols-4 gap-4">
						{#each dashboardData.skills as skill}
							<div class="p-4 rounded-lg border border-gray-200 dark:border-gray-700 text-center">
								<div class="text-2xl font-bold text-gray-900 dark:text-white">{skill.count}</div>
								<div class="text-sm text-gray-500">{skill.name}</div>
								<div class="text-xs text-blue-500 mt-1">NS: {skill.avgProductivity}%</div>
							</div>
						{/each}
					</div>
				</div>
			{:else if activeTab === 'productivity'}
				<!-- Productivity -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">📈 Phân tích Năng suất</h3>

					<!-- Productivity by Project -->
					<div class="space-y-4">
						{#each dashboardData.workforce as wf}
							<div class="p-4 rounded-lg border border-gray-200 dark:border-gray-700">
								<div class="flex justify-between items-center mb-2">
									<span class="font-medium text-gray-900 dark:text-white">{wf.projectName}</span>
									<span class="text-lg font-bold {wf.productivity >= 80 ? 'text-green-600' : wf.productivity >= 60 ? 'text-yellow-600' : 'text-red-600'}">
										{wf.productivity}%
									</span>
								</div>
								<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-3">
									<div
										class="h-3 rounded-full {wf.productivity >= 80 ? 'bg-green-500' : wf.productivity >= 60 ? 'bg-yellow-500' : 'bg-red-500'}"
										style="width: {wf.productivity}%"
									></div>
								</div>
								<div class="flex justify-between text-xs mt-2 text-gray-500">
									<span>Nhân lực: {wf.actual}/{wf.planned}</span>
									<span class="{wf.variance >= 0 ? 'text-green-500' : 'text-red-500'}">
										{wf.variance >= 0 ? '+' : ''}{wf.variance} người
									</span>
								</div>
							</div>
						{/each}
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
							<span>AI HR Insights</span>
						</h3>

						{#if aiLoading}
							<div class="flex items-center gap-3 py-8">
								<Spinner className="size-5" />
								<span class="text-gray-500">Đang phân tích dữ liệu nhân sự...</span>
							</div>
						{:else if aiInsight}
							<div class="prose dark:prose-invert max-w-none">
								{@html aiInsight.replace(/\n/g, '<br>')}
							</div>
						{:else}
							<div class="text-gray-500 py-8 text-center">
								<p>Chọn một loại phân tích ở trên để xem AI insights về nhân sự</p>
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
