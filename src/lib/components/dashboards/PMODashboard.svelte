<script lang="ts">
	/**
	 * PMO Dashboard - Project Management Office
	 *
	 * AI-powered dashboard for project oversight
	 * Shows KPIs, EVM metrics, risks, and AI insights
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { fade, slide } from 'svelte/transition';
	import { selectedProject } from '$lib/stores/hbcai-commands';
	import { sendChatMessage, getProjects, type LangGraphProject } from '$lib/apis/langgraph';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// State
	let loading = true;
	let projects: LangGraphProject[] = [];
	let dashboardData: DashboardData | null = null;
	let aiInsight: string = '';
	let aiLoading = false;
	let activeTab: 'overview' | 'evm' | 'risks' | 'insights' = 'overview';

	interface ProjectKPI {
		id: number;
		name: string;
		progress: number;
		budget: number;
		spent: number;
		spi: number;
		cpi: number;
		status: 'on-track' | 'at-risk' | 'delayed' | 'completed';
		risksCount: number;
		issuesCount: number;
	}

	interface DashboardData {
		totalProjects: number;
		activeProjects: number;
		completedProjects: number;
		totalBudget: number;
		totalSpent: number;
		avgProgress: number;
		avgSPI: number;
		avgCPI: number;
		projectsAtRisk: number;
		openRisks: number;
		openIssues: number;
		projects: ProjectKPI[];
	}

	onMount(async () => {
		await loadDashboard();
	});

	async function loadDashboard() {
		loading = true;
		try {
			// Load projects
			projects = await getProjects(localStorage.token);

			// Generate mock dashboard data based on projects
			// In production, this would come from LangGraph tools
			dashboardData = generateDashboardData(projects);
		} catch (e) {
			console.error('Failed to load dashboard:', e);
		} finally {
			loading = false;
		}
	}

	function generateDashboardData(projects: LangGraphProject[]): DashboardData {
		// Generate realistic mock data
		const projectKPIs: ProjectKPI[] = projects.map((p, i) => {
			const progress = Math.floor(Math.random() * 80) + 10;
			const budget = Math.floor(Math.random() * 50 + 10) * 1000000000; // VND
			const spent = Math.floor(budget * (progress / 100) * (0.8 + Math.random() * 0.4));
			const spi = 0.7 + Math.random() * 0.6;
			const cpi = 0.75 + Math.random() * 0.5;

			let status: ProjectKPI['status'] = 'on-track';
			if (progress === 100) status = 'completed';
			else if (spi < 0.9 || cpi < 0.9) status = 'at-risk';
			else if (spi < 0.8 || cpi < 0.8) status = 'delayed';

			return {
				id: p.id,
				name: p.name,
				progress,
				budget,
				spent,
				spi: parseFloat(spi.toFixed(2)),
				cpi: parseFloat(cpi.toFixed(2)),
				status,
				risksCount: Math.floor(Math.random() * 8),
				issuesCount: Math.floor(Math.random() * 12)
			};
		});

		const totalBudget = projectKPIs.reduce((sum, p) => sum + p.budget, 0);
		const totalSpent = projectKPIs.reduce((sum, p) => sum + p.spent, 0);

		return {
			totalProjects: projects.length,
			activeProjects: projectKPIs.filter((p) => p.status !== 'completed').length,
			completedProjects: projectKPIs.filter((p) => p.status === 'completed').length,
			totalBudget,
			totalSpent,
			avgProgress: Math.round(projectKPIs.reduce((sum, p) => sum + p.progress, 0) / projects.length),
			avgSPI: parseFloat((projectKPIs.reduce((sum, p) => sum + p.spi, 0) / projects.length).toFixed(2)),
			avgCPI: parseFloat((projectKPIs.reduce((sum, p) => sum + p.cpi, 0) / projects.length).toFixed(2)),
			projectsAtRisk: projectKPIs.filter((p) => p.status === 'at-risk' || p.status === 'delayed').length,
			openRisks: projectKPIs.reduce((sum, p) => sum + p.risksCount, 0),
			openIssues: projectKPIs.reduce((sum, p) => sum + p.issuesCount, 0),
			projects: projectKPIs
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

	function getStatusColor(status: ProjectKPI['status']): string {
		switch (status) {
			case 'on-track':
				return 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400';
			case 'at-risk':
				return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400';
			case 'delayed':
				return 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400';
			case 'completed':
				return 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400';
		}
	}

	function getStatusLabel(status: ProjectKPI['status']): string {
		switch (status) {
			case 'on-track':
				return 'Đúng tiến độ';
			case 'at-risk':
				return 'Có rủi ro';
			case 'delayed':
				return 'Chậm tiến độ';
			case 'completed':
				return 'Hoàn thành';
		}
	}

	function selectProject(project: ProjectKPI) {
		selectedProject.set({ id: project.id, name: project.name });
		dispatch('selectProject', project);
	}

	// AI Insight prompts
	const insightPrompts = [
		{
			icon: '📊',
			label: 'Phân tích EVM tổng hợp',
			query: 'Phân tích EVM tổng hợp tất cả dự án đang thực hiện, đánh giá SPI, CPI và đề xuất giải pháp'
		},
		{
			icon: '⚠️',
			label: 'Đánh giá rủi ro',
			query: 'Đánh giá các rủi ro chính của các dự án đang triển khai và đề xuất biện pháp giảm thiểu'
		},
		{
			icon: '💰',
			label: 'Dự báo ngân sách',
			query: 'Dự báo chi phí hoàn thành (EAC) các dự án dựa trên tiến độ và CPI hiện tại'
		},
		{
			icon: '📅',
			label: 'Phân tích tiến độ',
			query: 'Phân tích tiến độ các dự án, xác định các công việc trên đường găng cần ưu tiên'
		}
	];
</script>

<div class="h-full flex flex-col bg-gray-50 dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-6 py-4 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-3">
			<span class="text-2xl">🏗️</span>
			<div>
				<h1 class="text-xl font-bold text-gray-900 dark:text-white">PMO Dashboard</h1>
				<p class="text-sm text-gray-500">Project Management Office</p>
			</div>
		</div>

		<!-- Tabs -->
		<div class="flex gap-1 bg-gray-100 dark:bg-gray-700 p-1 rounded-lg">
			{#each [
				{ id: 'overview', label: 'Tổng quan', icon: '📊' },
				{ id: 'evm', label: 'EVM', icon: '📈' },
				{ id: 'risks', label: 'Rủi ro', icon: '⚠️' },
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
						<div class="text-sm text-gray-500 mb-1">Tổng dự án</div>
						<div class="text-2xl font-bold text-gray-900 dark:text-white">{dashboardData.totalProjects}</div>
						<div class="text-xs text-green-600 mt-1">{dashboardData.activeProjects} đang thực hiện</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Tiến độ TB</div>
						<div class="text-2xl font-bold text-blue-600">{dashboardData.avgProgress}%</div>
						<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 mt-2">
							<div class="bg-blue-600 h-2 rounded-full" style="width: {dashboardData.avgProgress}%"></div>
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Ngân sách</div>
						<div class="text-2xl font-bold text-gray-900 dark:text-white">{formatCurrency(dashboardData.totalBudget)}</div>
						<div class="text-xs text-gray-500 mt-1">Đã chi: {formatCurrency(dashboardData.totalSpent)}</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Dự án có rủi ro</div>
						<div class="text-2xl font-bold text-orange-600">{dashboardData.projectsAtRisk}</div>
						<div class="text-xs text-red-500 mt-1">{dashboardData.openRisks} rủi ro mở</div>
					</div>
				</div>

				<!-- EVM Summary -->
				<div class="grid grid-cols-2 gap-4 mb-6">
					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white mb-4">📈 Chỉ số EVM Trung bình</h3>
						<div class="grid grid-cols-2 gap-4">
							<div>
								<div class="text-sm text-gray-500">SPI (Tiến độ)</div>
								<div class="text-3xl font-bold {dashboardData.avgSPI >= 1 ? 'text-green-600' : 'text-red-600'}">
									{dashboardData.avgSPI}
								</div>
								<div class="text-xs text-gray-400">{dashboardData.avgSPI >= 1 ? 'Đúng tiến độ' : 'Chậm tiến độ'}</div>
							</div>
							<div>
								<div class="text-sm text-gray-500">CPI (Chi phí)</div>
								<div class="text-3xl font-bold {dashboardData.avgCPI >= 1 ? 'text-green-600' : 'text-red-600'}">
									{dashboardData.avgCPI}
								</div>
								<div class="text-xs text-gray-400">{dashboardData.avgCPI >= 1 ? 'Trong ngân sách' : 'Vượt ngân sách'}</div>
							</div>
						</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white mb-4">⚠️ Issues & Risks</h3>
						<div class="grid grid-cols-2 gap-4">
							<div>
								<div class="text-sm text-gray-500">Rủi ro mở</div>
								<div class="text-3xl font-bold text-orange-600">{dashboardData.openRisks}</div>
							</div>
							<div>
								<div class="text-sm text-gray-500">Issues mở</div>
								<div class="text-3xl font-bold text-red-600">{dashboardData.openIssues}</div>
							</div>
						</div>
					</div>
				</div>

				<!-- Projects Table -->
				<div class="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
					<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
						<h3 class="font-semibold text-gray-900 dark:text-white">Danh sách Dự án</h3>
					</div>
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Tiến độ</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">SPI</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">CPI</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Ngân sách</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Trạng thái</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Rủi ro</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.projects as project}
									<tr
										class="hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer transition-colors"
										on:click={() => selectProject(project)}
									>
										<td class="px-6 py-4">
											<div class="font-medium text-gray-900 dark:text-white">{project.name}</div>
										</td>
										<td class="px-6 py-4">
											<div class="flex items-center gap-2">
												<div class="flex-1 bg-gray-200 dark:bg-gray-600 rounded-full h-2">
													<div
														class="bg-blue-600 h-2 rounded-full"
														style="width: {project.progress}%"
													></div>
												</div>
												<span class="text-sm text-gray-600 dark:text-gray-400">{project.progress}%</span>
											</div>
										</td>
										<td class="px-6 py-4 text-center">
											<span class="{project.spi >= 1 ? 'text-green-600' : 'text-red-600'} font-medium">
												{project.spi}
											</span>
										</td>
										<td class="px-6 py-4 text-center">
											<span class="{project.cpi >= 1 ? 'text-green-600' : 'text-red-600'} font-medium">
												{project.cpi}
											</span>
										</td>
										<td class="px-6 py-4 text-center text-sm text-gray-600 dark:text-gray-400">
											{formatCurrency(project.budget)}
										</td>
										<td class="px-6 py-4 text-center">
											<span class="px-2 py-1 text-xs rounded-full {getStatusColor(project.status)}">
												{getStatusLabel(project.status)}
											</span>
										</td>
										<td class="px-6 py-4 text-center">
											{#if project.risksCount > 0}
												<span class="text-orange-600 font-medium">{project.risksCount}</span>
											{:else}
												<span class="text-gray-400">0</span>
											{/if}
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'evm'}
				<!-- EVM Detail View -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">📈 Phân tích EVM Chi tiết</h3>

					<div class="space-y-4">
						{#each dashboardData.projects as project}
							<div class="p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:border-blue-500 transition-colors">
								<div class="flex items-center justify-between mb-3">
									<div class="font-medium text-gray-900 dark:text-white">{project.name}</div>
									<span class="px-2 py-1 text-xs rounded-full {getStatusColor(project.status)}">
										{getStatusLabel(project.status)}
									</span>
								</div>
								<div class="grid grid-cols-4 gap-4 text-sm">
									<div>
										<span class="text-gray-500">PV (Kế hoạch):</span>
										<span class="ml-2 font-medium">{formatCurrency(project.budget * project.progress / 100)}</span>
									</div>
									<div>
										<span class="text-gray-500">EV (Thực hiện):</span>
										<span class="ml-2 font-medium">{formatCurrency(project.budget * project.progress / 100 * project.spi)}</span>
									</div>
									<div>
										<span class="text-gray-500">AC (Thực chi):</span>
										<span class="ml-2 font-medium">{formatCurrency(project.spent)}</span>
									</div>
									<div>
										<span class="text-gray-500">EAC (Dự báo):</span>
										<span class="ml-2 font-medium">{formatCurrency(project.budget / project.cpi)}</span>
									</div>
								</div>
								<div class="mt-3 flex gap-4">
									<div class="flex items-center gap-2">
										<span class="text-sm text-gray-500">SPI:</span>
										<span class="font-bold {project.spi >= 1 ? 'text-green-600' : 'text-red-600'}">{project.spi}</span>
									</div>
									<div class="flex items-center gap-2">
										<span class="text-sm text-gray-500">CPI:</span>
										<span class="font-bold {project.cpi >= 1 ? 'text-green-600' : 'text-red-600'}">{project.cpi}</span>
									</div>
									<div class="flex items-center gap-2">
										<span class="text-sm text-gray-500">CV:</span>
										<span class="font-bold {project.cpi >= 1 ? 'text-green-600' : 'text-red-600'}">
											{formatCurrency((project.budget * project.progress / 100 * project.spi) - project.spent)}
										</span>
									</div>
								</div>
							</div>
						{/each}
					</div>
				</div>
			{:else if activeTab === 'risks'}
				<!-- Risks View -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">⚠️ Quản lý Rủi ro</h3>

					<div class="grid grid-cols-3 gap-4 mb-6">
						<div class="bg-red-50 dark:bg-red-900/20 rounded-lg p-4 text-center">
							<div class="text-3xl font-bold text-red-600">{dashboardData.projects.filter(p => p.status === 'delayed').length}</div>
							<div class="text-sm text-red-700 dark:text-red-400">Dự án chậm tiến độ</div>
						</div>
						<div class="bg-orange-50 dark:bg-orange-900/20 rounded-lg p-4 text-center">
							<div class="text-3xl font-bold text-orange-600">{dashboardData.openRisks}</div>
							<div class="text-sm text-orange-700 dark:text-orange-400">Rủi ro mở</div>
						</div>
						<div class="bg-yellow-50 dark:bg-yellow-900/20 rounded-lg p-4 text-center">
							<div class="text-3xl font-bold text-yellow-600">{dashboardData.openIssues}</div>
							<div class="text-sm text-yellow-700 dark:text-yellow-400">Issues mở</div>
						</div>
					</div>

					<div class="space-y-3">
						{#each dashboardData.projects.filter(p => p.risksCount > 0 || p.status !== 'on-track') as project}
							<div class="flex items-center justify-between p-4 rounded-lg border border-gray-200 dark:border-gray-700">
								<div>
									<div class="font-medium text-gray-900 dark:text-white">{project.name}</div>
									<div class="text-sm text-gray-500">{project.risksCount} rủi ro • {project.issuesCount} issues</div>
								</div>
								<span class="px-2 py-1 text-xs rounded-full {getStatusColor(project.status)}">
									{getStatusLabel(project.status)}
								</span>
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
									// Dispatch query event to parent (for navigation to chat)
									dispatch('query', { query: prompt.query });
									// Also load AI insight inline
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
							<span>AI Insights</span>
						</h3>

						{#if aiLoading}
							<div class="flex items-center gap-3 py-8">
								<Spinner className="size-5" />
								<span class="text-gray-500">Đang phân tích dữ liệu...</span>
							</div>
						{:else if aiInsight}
							<div class="prose dark:prose-invert max-w-none">
								{@html aiInsight.replace(/\n/g, '<br>')}
							</div>
						{:else}
							<div class="text-gray-500 py-8 text-center">
								<p>Chọn một loại phân tích ở trên để xem AI insights</p>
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
