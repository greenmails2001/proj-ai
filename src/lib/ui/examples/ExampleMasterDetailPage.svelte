<script lang="ts">
	/**
	 * Example: How to create a master-detail page
	 *
	 * Common use case: Orders -> Order Items, Departments -> Employees, etc.
	 * Copy this file and modify for your use case.
	 */
	import { onMount } from 'svelte';
	import MasterDetail from '$lib/ui/patterns/MasterDetail.svelte';
	import { getTheme } from '$lib/ui';

	// ==================== Data & State ====================

	let masterDetail: MasterDetail;
	let loading = true;
	let orders: any[] = [];

	// Theme (auto-detect from document)
	$: isDarkMode = typeof document !== 'undefined' && document.documentElement.classList.contains('dark');
	$: theme = isDarkMode ? 'dark' : 'light';

	// ==================== Column Definitions ====================

	// Master grid: Orders
	const masterColumns = [
		{
			field: 'order_id',
			headerName: 'Order #',
			width: 100,
			sort: 'desc'
		},
		{
			field: 'customer_name',
			headerName: 'Customer',
			flex: 1,
			minWidth: 150
		},
		{
			field: 'order_date',
			headerName: 'Date',
			width: 120,
			valueFormatter: (params: any) => {
				if (!params.value) return '';
				return new Date(params.value).toLocaleDateString('vi-VN');
			}
		},
		{
			field: 'total',
			headerName: 'Total',
			width: 120,
			type: 'numericColumn',
			valueFormatter: (params: any) => {
				if (!params.value) return '';
				return new Intl.NumberFormat('vi-VN', {
					style: 'currency',
					currency: 'VND'
				}).format(params.value);
			}
		},
		{
			field: 'status',
			headerName: 'Status',
			width: 100,
			cellRenderer: (params: any) => {
				const colors: Record<string, string> = {
					pending: '#f59e0b',
					confirmed: '#3b82f6',
					shipped: '#8b5cf6',
					delivered: '#10b981',
					cancelled: '#ef4444'
				};
				const color = colors[params.value] || '#6b7280';
				return `<span style="color: ${color}; font-weight: 500;">${params.value}</span>`;
			}
		}
	];

	// Detail grid: Order Items
	const detailColumns = [
		{
			field: 'item_id',
			headerName: 'Item #',
			width: 80
		},
		{
			field: 'product_name',
			headerName: 'Product',
			flex: 1,
			minWidth: 200
		},
		{
			field: 'quantity',
			headerName: 'Qty',
			width: 80,
			type: 'numericColumn'
		},
		{
			field: 'unit_price',
			headerName: 'Unit Price',
			width: 120,
			type: 'numericColumn',
			valueFormatter: (params: any) => {
				if (!params.value) return '';
				return new Intl.NumberFormat('vi-VN').format(params.value) + ' ₫';
			}
		},
		{
			field: 'subtotal',
			headerName: 'Subtotal',
			width: 120,
			type: 'numericColumn',
			valueFormatter: (params: any) => {
				if (!params.value) return '';
				return new Intl.NumberFormat('vi-VN').format(params.value) + ' ₫';
			}
		}
	];

	// ==================== Data Loading ====================

	async function loadOrders() {
		loading = true;
		try {
			// Replace with your API call
			// const response = await fetch('/api/orders');
			// orders = await response.json();

			// Example data
			orders = [
				{
					order_id: 'ORD-001',
					customer_name: 'Nguyễn Văn A',
					order_date: '2025-01-10',
					total: 2500000,
					status: 'delivered'
				},
				{
					order_id: 'ORD-002',
					customer_name: 'Trần Thị B',
					order_date: '2025-01-11',
					total: 1800000,
					status: 'shipped'
				},
				{
					order_id: 'ORD-003',
					customer_name: 'Lê Văn C',
					order_date: '2025-01-12',
					total: 3200000,
					status: 'confirmed'
				},
				{
					order_id: 'ORD-004',
					customer_name: 'Phạm Thị D',
					order_date: '2025-01-13',
					total: 950000,
					status: 'pending'
				}
			];
		} catch (error) {
			console.error('Failed to load orders:', error);
		} finally {
			loading = false;
		}
	}

	/**
	 * Function to load detail data based on master row
	 * This is called when a master row is selected
	 */
	async function loadOrderItems(masterRow: any): Promise<any[]> {
		// Replace with your API call
		// const response = await fetch(`/api/orders/${masterRow.order_id}/items`);
		// return response.json();

		// Simulate API delay
		await new Promise((resolve) => setTimeout(resolve, 300));

		// Example data based on order
		const itemsMap: Record<string, any[]> = {
			'ORD-001': [
				{ item_id: 1, product_name: 'Laptop Dell XPS 15', quantity: 1, unit_price: 2000000, subtotal: 2000000 },
				{ item_id: 2, product_name: 'Chuột Logitech MX Master', quantity: 1, unit_price: 500000, subtotal: 500000 }
			],
			'ORD-002': [
				{ item_id: 1, product_name: 'Bàn phím cơ Keychron K2', quantity: 2, unit_price: 900000, subtotal: 1800000 }
			],
			'ORD-003': [
				{ item_id: 1, product_name: 'Màn hình LG 27"', quantity: 1, unit_price: 2500000, subtotal: 2500000 },
				{ item_id: 2, product_name: 'Webcam Logitech C920', quantity: 1, unit_price: 500000, subtotal: 500000 },
				{ item_id: 3, product_name: 'USB-C Hub', quantity: 1, unit_price: 200000, subtotal: 200000 }
			],
			'ORD-004': [
				{ item_id: 1, product_name: 'Tai nghe Sony WH-1000XM4', quantity: 1, unit_price: 950000, subtotal: 950000 }
			]
		};

		return itemsMap[masterRow.order_id] || [];
	}

	// ==================== Event Handlers ====================

	function handleMasterSelectionChanged(event: CustomEvent) {
		const { selectedRow, detailData } = event.detail;
		console.log('Order selected:', selectedRow?.order_id);
		console.log('Items count:', detailData?.length || 0);
	}

	function handleDetailSelectionChanged(event: CustomEvent) {
		const { masterRow, selectedDetailRows } = event.detail;
		console.log('Selected items:', selectedDetailRows.map((r: any) => r.product_name));
	}

	function handleExportMaster() {
		masterDetail?.exportMasterToCsv('orders.csv');
	}

	function handleExportDetail() {
		masterDetail?.exportDetailToCsv('order-items.csv');
	}

	// ==================== Lifecycle ====================

	onMount(() => {
		loadOrders();
	});
</script>

<div class="page-container" class:dark={isDarkMode}>
	<!-- Page Header -->
	<div class="page-header">
		<h1>Order Management</h1>
		<p class="subtitle">Select an order to view its items</p>
	</div>

	<!-- Toolbar -->
	<div class="toolbar">
		<div class="left-actions">
			<button on:click={loadOrders}>
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
					<path d="M23 4v6h-6M1 20v-6h6M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
				</svg>
				Refresh
			</button>
		</div>

		<div class="right-actions">
			<button on:click={handleExportMaster}>Export Orders</button>
			<button on:click={handleExportDetail}>Export Items</button>
		</div>
	</div>

	<!-- Master-Detail Grid -->
	<div class="grid-section">
		{#if loading}
			<div class="loading">
				<div class="spinner"></div>
				<span>Loading orders...</span>
			</div>
		{:else}
			<MasterDetail
				bind:this={masterDetail}
				masterGridId="orders-master"
				detailGridId="orders-detail"
				masterColumnDefs={masterColumns}
				detailColumnDefs={detailColumns}
				masterData={orders}
				detailDataFn={loadOrderItems}
				linkField="order_id"
				masterTitle="Orders"
				detailTitle="Order Items"
				masterHeight="280px"
				detailHeight="250px"
				{theme}
				persistState={true}
				detailPlaceholderText="Select an order above to view items"
				on:masterSelectionChanged={handleMasterSelectionChanged}
				on:detailSelectionChanged={handleDetailSelectionChanged}
			>
				<!-- Custom actions slot for master grid -->
				<div slot="master-actions" class="grid-actions">
					<button class="small-btn" title="Add new order">+ New</button>
				</div>

				<!-- Custom actions slot for detail grid -->
				<div slot="detail-actions" class="grid-actions">
					<button class="small-btn" title="Add item">+ Add Item</button>
				</div>
			</MasterDetail>
		{/if}
	</div>

	<!-- Status Bar -->
	<div class="status-bar">
		<span>Total orders: {orders.length}</span>
		<span>|</span>
		<span>Last updated: {new Date().toLocaleTimeString('vi-VN')}</span>
	</div>
</div>

<style>
	.page-container {
		padding: 24px;
		max-width: 1400px;
		margin: 0 auto;
	}

	.page-header {
		margin-bottom: 20px;
	}

	.page-header h1 {
		margin: 0 0 4px 0;
		font-size: 22px;
		font-weight: 600;
		color: #111827;
	}

	.dark .page-header h1 {
		color: #f9fafb;
	}

	.subtitle {
		margin: 0;
		font-size: 14px;
		color: #6b7280;
	}

	.dark .subtitle {
		color: #9ca3af;
	}

	.toolbar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 16px;
		gap: 16px;
	}

	.left-actions,
	.right-actions {
		display: flex;
		gap: 8px;
	}

	button {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		padding: 8px 14px;
		border: 1px solid #d1d5db;
		border-radius: 6px;
		background: white;
		font-size: 13px;
		cursor: pointer;
		transition: all 0.15s;
	}

	button:hover {
		background: #f3f4f6;
		border-color: #9ca3af;
	}

	.dark button {
		background: #374151;
		border-color: #4b5563;
		color: #f9fafb;
	}

	.dark button:hover {
		background: #4b5563;
	}

	.grid-section {
		background: white;
		border: 1px solid #e5e7eb;
		border-radius: 8px;
		padding: 16px;
		min-height: 600px;
	}

	.dark .grid-section {
		background: #1f2937;
		border-color: #374151;
	}

	.loading {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		height: 400px;
		gap: 12px;
		color: #6b7280;
	}

	.spinner {
		width: 32px;
		height: 32px;
		border: 3px solid #e5e7eb;
		border-top-color: #3b82f6;
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.grid-actions {
		display: flex;
		gap: 8px;
	}

	.small-btn {
		padding: 4px 10px;
		font-size: 12px;
	}

	.status-bar {
		display: flex;
		gap: 8px;
		margin-top: 12px;
		padding: 8px 12px;
		background: #f9fafb;
		border-radius: 4px;
		font-size: 12px;
		color: #6b7280;
	}

	.dark .status-bar {
		background: #111827;
		color: #9ca3af;
	}
</style>
