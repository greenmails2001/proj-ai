<script lang="ts">
	/**
	 * PROC Dashboard - Procurement Management
	 *
	 * AI-powered dashboard for procurement oversight
	 * Shows purchase orders, vendors, contracts, and AI insights
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { fade } from 'svelte/transition';
	import { sendChatMessage, getProjects, type LangGraphProject } from '$lib/apis/langgraph';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// State
	let loading = true;
	let dashboardData: ProcurementDashboardData | null = null;
	let aiInsight: string = '';
	let aiLoading = false;
	let activeTab: 'overview' | 'orders' | 'vendors' | 'insights' = 'overview';

	interface PurchaseOrder {
		id: string;
		poNumber: string;
		vendor: string;
		project: string;
		amount: number;
		status: 'draft' | 'pending' | 'approved' | 'delivered' | 'completed';
		createdDate: string;
		deliveryDate: string;
	}

	interface Vendor {
		id: number;
		name: string;
		category: string;
		totalOrders: number;
		totalValue: number;
		avgDeliveryDays: number;
		rating: number;
		status: 'active' | 'inactive' | 'blacklisted';
	}

	interface ProcurementDashboardData {
		totalPOs: number;
		pendingPOs: number;
		approvedPOs: number;
		totalValue: number;
		pendingValue: number;
		totalVendors: number;
		activeVendors: number;
		avgLeadTime: number;
		onTimeDelivery: number;
		purchaseOrders: PurchaseOrder[];
		vendors: Vendor[];
	}

	onMount(async () => {
		await loadDashboard();
	});

	async function loadDashboard() {
		loading = true;
		try {
			const projects = await getProjects(localStorage.token);
			dashboardData = generateProcurementData(projects);
		} catch (e) {
			console.error('Failed to load dashboard:', e);
		} finally {
			loading = false;
		}
	}

	function generateProcurementData(projects: LangGraphProject[]): ProcurementDashboardData {
		const vendors: Vendor[] = [
			{ id: 1, name: 'Công ty TNHH Xây dựng ABC', category: 'Thầu phụ', totalOrders: 45, totalValue: 125000000000, avgDeliveryDays: 3, rating: 4.5, status: 'active' },
			{ id: 2, name: 'CTCP Vật tư Xây dựng DEF', category: 'Vật tư', totalOrders: 120, totalValue: 85000000000, avgDeliveryDays: 5, rating: 4.2, status: 'active' },
			{ id: 3, name: 'Nhà máy Bê tông XYZ', category: 'Bê tông', totalOrders: 80, totalValue: 45000000000, avgDeliveryDays: 1, rating: 4.8, status: 'active' },
			{ id: 4, name: 'Công ty CP Thép Việt', category: 'Thép', totalOrders: 55, totalValue: 92000000000, avgDeliveryDays: 7, rating: 4.0, status: 'active' },
			{ id: 5, name: 'DN Cơ khí Minh Phát', category: 'Cơ khí', totalOrders: 30, totalValue: 28000000000, avgDeliveryDays: 14, rating: 3.8, status: 'inactive' }
		];

		const statuses: PurchaseOrder['status'][] = ['draft', 'pending', 'approved', 'delivered', 'completed'];
		const purchaseOrders: PurchaseOrder[] = [];

		for (let i = 0; i < 20; i++) {
			const vendor = vendors[Math.floor(Math.random() * vendors.length)];
			const project = projects[Math.floor(Math.random() * projects.length)];
			const status = statuses[Math.floor(Math.random() * statuses.length)];
			const amount = Math.floor(Math.random() * 5 + 0.5) * 1000000000;

			purchaseOrders.push({
				id: `po-${i}`,
				poNumber: `PO-2024-${(1000 + i).toString()}`,
				vendor: vendor.name,
				project: project.name,
				amount,
				status,
				createdDate: `2024-${Math.floor(Math.random() * 3 + 10)}-${Math.floor(Math.random() * 28 + 1).toString().padStart(2, '0')}`,
				deliveryDate: `2024-12-${Math.floor(Math.random() * 20 + 5).toString().padStart(2, '0')}`
			});
		}

		const totalValue = purchaseOrders.reduce((sum, po) => sum + po.amount, 0);
		const pendingPOs = purchaseOrders.filter((po) => po.status === 'pending').length;
		const pendingValue = purchaseOrders.filter((po) => po.status === 'pending').reduce((sum, po) => sum + po.amount, 0);

		return {
			totalPOs: purchaseOrders.length,
			pendingPOs,
			approvedPOs: purchaseOrders.filter((po) => po.status === 'approved').length,
			totalValue,
			pendingValue,
			totalVendors: vendors.length,
			activeVendors: vendors.filter((v) => v.status === 'active').length,
			avgLeadTime: 6,
			onTimeDelivery: 87,
			purchaseOrders,
			vendors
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

	function getStatusColor(status: PurchaseOrder['status']): string {
		switch (status) {
			case 'draft': return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300';
			case 'pending': return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400';
			case 'approved': return 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400';
			case 'delivered': return 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400';
			case 'completed': return 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400';
		}
	}

	function getStatusLabel(status: PurchaseOrder['status']): string {
		switch (status) {
			case 'draft': return 'Nháp';
			case 'pending': return 'Chờ duyệt';
			case 'approved': return 'Đã duyệt';
			case 'delivered': return 'Đã giao';
			case 'completed': return 'Hoàn thành';
		}
	}

	// AI Insight prompts
	const insightPrompts = [
		{
			icon: '📦',
			label: 'Phân tích đơn hàng',
			query: 'Phân tích tình trạng các đơn đặt hàng, xác định các đơn chậm tiến độ'
		},
		{
			icon: '🏭',
			label: 'Đánh giá nhà cung cấp',
			query: 'Đánh giá hiệu suất các nhà cung cấp dựa trên thời gian giao hàng và chất lượng'
		},
		{
			icon: '💡',
			label: 'Tối ưu mua sắm',
			query: 'Đề xuất tối ưu hóa quy trình mua sắm và giảm chi phí'
		},
		{
			icon: '📊',
			label: 'Dự báo vật tư',
			query: 'Dự báo nhu cầu vật tư tháng tới dựa trên tiến độ dự án'
		}
	];
</script>

<div class="h-full flex flex-col bg-gray-50 dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-6 py-4 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-3">
			<span class="text-2xl">📦</span>
			<div>
				<h1 class="text-xl font-bold text-gray-900 dark:text-white">Procurement Dashboard</h1>
				<p class="text-sm text-gray-500">Quản lý Mua sắm & Nhà cung cấp</p>
			</div>
		</div>

		<!-- Tabs -->
		<div class="flex gap-1 bg-gray-100 dark:bg-gray-700 p-1 rounded-lg">
			{#each [
				{ id: 'overview', label: 'Tổng quan', icon: '📊' },
				{ id: 'orders', label: 'Đơn hàng', icon: '📋' },
				{ id: 'vendors', label: 'NCC', icon: '🏭' },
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
						<div class="text-sm text-gray-500 mb-1">Tổng đơn hàng</div>
						<div class="text-2xl font-bold text-gray-900 dark:text-white">{dashboardData.totalPOs}</div>
						<div class="text-xs text-orange-500 mt-1">{dashboardData.pendingPOs} chờ duyệt</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Giá trị PO</div>
						<div class="text-2xl font-bold text-blue-600">{formatCurrency(dashboardData.totalValue)}</div>
						<div class="text-xs text-gray-400 mt-1">Chờ: {formatCurrency(dashboardData.pendingValue)}</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Nhà cung cấp</div>
						<div class="text-2xl font-bold text-green-600">{dashboardData.activeVendors}/{dashboardData.totalVendors}</div>
						<div class="text-xs text-gray-400 mt-1">đang hoạt động</div>
					</div>

					<div class="bg-white dark:bg-gray-800 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
						<div class="text-sm text-gray-500 mb-1">Giao hàng đúng hạn</div>
						<div class="text-2xl font-bold text-purple-600">{dashboardData.onTimeDelivery}%</div>
						<div class="text-xs text-gray-400 mt-1">TB: {dashboardData.avgLeadTime} ngày</div>
					</div>
				</div>

				<!-- Recent Orders -->
				<div class="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
					<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
						<h3 class="font-semibold text-gray-900 dark:text-white">Đơn hàng gần đây</h3>
						<button
							type="button"
							class="text-sm text-blue-600 hover:text-blue-700"
							on:click={() => (activeTab = 'orders')}
						>
							Xem tất cả →
						</button>
					</div>
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Mã PO</th>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">NCC</th>
									<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Giá trị</th>
									<th class="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase">Trạng thái</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.purchaseOrders.slice(0, 8) as po}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-6 py-3 text-sm font-mono text-blue-600">{po.poNumber}</td>
										<td class="px-6 py-3 text-sm text-gray-900 dark:text-white">{po.vendor}</td>
										<td class="px-6 py-3 text-sm text-gray-600 dark:text-gray-400">{po.project}</td>
										<td class="px-6 py-3 text-sm text-right">{formatCurrency(po.amount)}</td>
										<td class="px-6 py-3 text-center">
											<span class="px-2 py-1 text-xs rounded-full {getStatusColor(po.status)}">
												{getStatusLabel(po.status)}
											</span>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'orders'}
				<!-- All Orders -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<div class="flex justify-between items-center mb-6">
						<h3 class="font-semibold text-gray-900 dark:text-white">📋 Danh sách Đơn hàng</h3>
						<div class="flex gap-2">
							{#each ['pending', 'approved', 'delivered'] as status}
								<span class="px-2 py-1 text-xs rounded-full {getStatusColor(status)}">
									{getStatusLabel(status)}: {dashboardData.purchaseOrders.filter(po => po.status === status).length}
								</span>
							{/each}
						</div>
					</div>

					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-gray-50 dark:bg-gray-700">
								<tr>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Mã PO</th>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Nhà cung cấp</th>
									<th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Dự án</th>
									<th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">Giá trị</th>
									<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Ngày tạo</th>
									<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Giao hàng</th>
									<th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Trạng thái</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-gray-200 dark:divide-gray-700">
								{#each dashboardData.purchaseOrders as po}
									<tr class="hover:bg-gray-50 dark:hover:bg-gray-700">
										<td class="px-4 py-3 text-sm font-mono text-blue-600">{po.poNumber}</td>
										<td class="px-4 py-3 text-sm text-gray-900 dark:text-white">{po.vendor}</td>
										<td class="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">{po.project}</td>
										<td class="px-4 py-3 text-sm text-right font-medium">{formatCurrency(po.amount)}</td>
										<td class="px-4 py-3 text-sm text-center text-gray-500">{po.createdDate}</td>
										<td class="px-4 py-3 text-sm text-center text-gray-500">{po.deliveryDate}</td>
										<td class="px-4 py-3 text-center">
											<span class="px-2 py-1 text-xs rounded-full {getStatusColor(po.status)}">
												{getStatusLabel(po.status)}
											</span>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{:else if activeTab === 'vendors'}
				<!-- Vendors -->
				<div class="bg-white dark:bg-gray-800 rounded-xl p-6 border border-gray-200 dark:border-gray-700" in:fade>
					<h3 class="font-semibold text-gray-900 dark:text-white mb-6">🏭 Danh sách Nhà cung cấp</h3>

					<div class="grid gap-4">
						{#each dashboardData.vendors as vendor}
							<div class="p-4 rounded-lg border border-gray-200 dark:border-gray-700 hover:border-blue-500 transition-colors">
								<div class="flex items-start justify-between">
									<div>
										<div class="font-medium text-gray-900 dark:text-white">{vendor.name}</div>
										<div class="text-sm text-gray-500">{vendor.category}</div>
									</div>
									<span class="px-2 py-1 text-xs rounded-full {vendor.status === 'active' ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400' : 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-400'}">
										{vendor.status === 'active' ? 'Hoạt động' : 'Ngừng'}
									</span>
								</div>
								<div class="mt-3 grid grid-cols-4 gap-4 text-sm">
									<div>
										<span class="text-gray-500">Đơn hàng:</span>
										<span class="ml-1 font-medium">{vendor.totalOrders}</span>
									</div>
									<div>
										<span class="text-gray-500">Giá trị:</span>
										<span class="ml-1 font-medium">{formatCurrency(vendor.totalValue)}</span>
									</div>
									<div>
										<span class="text-gray-500">TB giao:</span>
										<span class="ml-1 font-medium">{vendor.avgDeliveryDays} ngày</span>
									</div>
									<div>
										<span class="text-gray-500">Đánh giá:</span>
										<span class="ml-1 font-medium text-yellow-500">{'★'.repeat(Math.round(vendor.rating))}</span>
										<span class="text-gray-400">{vendor.rating}</span>
									</div>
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
							<span>AI Procurement Insights</span>
						</h3>

						{#if aiLoading}
							<div class="flex items-center gap-3 py-8">
								<Spinner className="size-5" />
								<span class="text-gray-500">Đang phân tích dữ liệu mua sắm...</span>
							</div>
						{:else if aiInsight}
							<div class="prose dark:prose-invert max-w-none">
								{@html aiInsight.replace(/\n/g, '<br>')}
							</div>
						{:else}
							<div class="text-gray-500 py-8 text-center">
								<p>Chọn một loại phân tích ở trên để xem AI insights về mua sắm</p>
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
