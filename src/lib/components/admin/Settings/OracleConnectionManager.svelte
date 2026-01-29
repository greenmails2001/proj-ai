<script>
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';

	// Use Open WebUI backend proxy to avoid CORS/network issues
	// Browser → Open WebUI Backend → LangGraph (internal Docker network)
	const LANGGRAPH_API = '/api/langgraph';

	// Get user token for authenticated requests
	const i18n = getContext('i18n');
	let token = localStorage.getItem('token') || '';

	// State
	let connections = [];
	let loading = true;
	let testingId = null;
	let scanningId = null;
	let showAddModal = false;
	let editingConnection = null;

	// Dashboard stats
	let dashboard = {
		connections: { total: 0, active: 0, online: 0, offline: 0, error: 0 },
		tools: { total: 0, active: 0, inactive: 0, by_connection: {}, by_type: {} }
	};

	// New connection form
	let newConnection = {
		name: '',
		description: '',
		host: '',
		port: 1521,
		service_name: '',
		username: '',
		password: '',
		connection_mode: 'normal',
		is_active: true,
		is_default: false
	};

	onMount(async () => {
		await loadData();
	});

	// Auth headers for API calls
	const getHeaders = () => ({
		'Content-Type': 'application/json',
		'Authorization': `Bearer ${token}`
	});

	async function loadData() {
		loading = true;
		try {
			// Load dashboard and connections in parallel
			const [dashRes, connRes] = await Promise.all([
				fetch(`${LANGGRAPH_API}/admin/oracle/dashboard`, { headers: getHeaders() }),
				fetch(`${LANGGRAPH_API}/admin/oracle/connections`, { headers: getHeaders() })
			]);

			if (dashRes.ok) {
				dashboard = await dashRes.json();
			}
			if (connRes.ok) {
				const data = await connRes.json();
				connections = data.connections || [];
			}
		} catch (err) {
			console.error('Load error:', err);
			toast.error('Không thể tải dữ liệu Oracle connections');
		}
		loading = false;
	}

	async function testConnection(id) {
		testingId = id;
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}/test`, {
				method: 'POST',
				headers: getHeaders()
			});
			const result = await res.json();
			if (result.success) {
				toast.success(`Kết nối thành công! (${result.response_time_ms}ms)`);
			} else {
				toast.error(`Kết nối thất bại: ${result.message}`);
			}
			await loadData();
		} catch (err) {
			toast.error('Lỗi test connection');
		}
		testingId = null;
	}

	async function scanSchemas(id) {
		scanningId = id;
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}/scan`, {
				method: 'POST',
				headers: getHeaders(),
				body: JSON.stringify({ connection_id: id, scan_type: 'full' })
			});
			const result = await res.json();
			if (result.status === 'completed') {
				toast.success(`Scan hoàn tất! Tìm thấy ${result.tables_found} tables, tạo ${result.tools_generated} tools`);
			} else {
				toast.error(`Scan thất bại: ${result.errors?.join(', ') || 'Unknown error'}`);
			}
			await loadData();
		} catch (err) {
			toast.error('Lỗi scan schemas');
		}
		scanningId = null;
	}

	async function toggleConnection(id, activate) {
		try {
			const endpoint = activate ? 'activate' : 'deactivate';
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}/${endpoint}`, {
				method: 'POST',
				headers: getHeaders()
			});
			if (res.ok) {
				toast.success(activate ? 'Đã kích hoạt connection' : 'Đã vô hiệu hóa connection');
				await loadData();
			}
		} catch (err) {
			toast.error('Lỗi cập nhật trạng thái');
		}
	}

	async function setDefault(id) {
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}/set-default`, {
				method: 'POST',
				headers: getHeaders()
			});
			if (res.ok) {
				toast.success('Đã đặt làm connection mặc định');
				await loadData();
			}
		} catch (err) {
			toast.error('Lỗi đặt default');
		}
	}

	async function createConnection() {
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections`, {
				method: 'POST',
				headers: getHeaders(),
				body: JSON.stringify(newConnection)
			});
			if (res.ok) {
				toast.success('Tạo connection thành công!');
				showAddModal = false;
				resetForm();
				await loadData();
			} else {
				const err = await res.json();
				toast.error(`Lỗi: ${err.detail || 'Unknown error'}`);
			}
		} catch (err) {
			toast.error('Lỗi tạo connection');
		}
	}

	async function deleteConnection(id, name) {
		if (!confirm(`Xóa connection "${name}"? Tất cả schemas và tools sẽ bị xóa!`)) return;
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}`, {
				method: 'DELETE',
				headers: getHeaders()
			});
			if (res.ok) {
				toast.success('Đã xóa connection');
				await loadData();
			}
		} catch (err) {
			toast.error('Lỗi xóa connection');
		}
	}

	function resetForm() {
		newConnection = {
			name: '',
			description: '',
			host: '',
			port: 1521,
			service_name: '',
			username: '',
			password: '',
			connection_mode: 'normal',
			is_active: true,
			is_default: false
		};
	}

	function getHealthBadge(status) {
		const badges = {
			online: { class: 'bg-green-500', text: '🟢 Online' },
			offline: { class: 'bg-gray-500', text: '⚫ Offline' },
			error: { class: 'bg-red-500', text: '🔴 Error' },
			unknown: { class: 'bg-yellow-500', text: '🟡 Unknown' }
		};
		return badges[status] || badges.unknown;
	}
</script>

<div class="space-y-6">
	<!-- Header -->
	<div class="flex items-center justify-between">
		<div>
			<h2 class="text-xl font-bold dark:text-white">🗄️ Oracle ERP Connections</h2>
			<p class="text-sm text-gray-500 dark:text-gray-400">
				Quản lý kết nối Oracle database và MCP tools
			</p>
		</div>
		<button
			class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
			on:click={() => (showAddModal = true)}
		>
			➕ Thêm Connection
		</button>
	</div>

	<!-- Dashboard Stats -->
	<div class="grid grid-cols-2 md:grid-cols-4 gap-4">
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-blue-600">{dashboard.connections.total}</div>
			<div class="text-sm text-gray-500">Total Connections</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-green-600">{dashboard.connections.online}</div>
			<div class="text-sm text-gray-500">Online</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-purple-600">{dashboard.tools.total}</div>
			<div class="text-sm text-gray-500">MCP Tools</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-orange-600">{dashboard.tools.active}</div>
			<div class="text-sm text-gray-500">Active Tools</div>
		</div>
	</div>

	<!-- Connection List -->
	{#if loading}
		<div class="flex justify-center py-8">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else if connections.length === 0}
		<div class="text-center py-8 text-gray-500">
			Chưa có connection nào. Nhấn "Thêm Connection" để bắt đầu.
		</div>
	{:else}
		<div class="space-y-4">
			{#each connections as conn}
				<div
					class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow border-l-4 {conn.is_active
						? 'border-green-500'
						: 'border-gray-400'}"
				>
					<div class="flex items-start justify-between">
						<div class="flex-1">
							<div class="flex items-center gap-2">
								<h3 class="font-bold text-lg dark:text-white">{conn.name}</h3>
								{#if conn.is_default}
									<span class="px-2 py-0.5 text-xs bg-blue-100 text-blue-800 rounded">Default</span>
								{/if}
								<span
									class="px-2 py-0.5 text-xs text-white rounded {getHealthBadge(conn.health_status)
										.class}"
								>
									{getHealthBadge(conn.health_status).text}
								</span>
							</div>
							<div class="text-sm text-gray-500 dark:text-gray-400 mt-1">
								{conn.username}@{conn.host}:{conn.port}/{conn.service_name}
							</div>
							<div class="flex gap-4 mt-2 text-sm">
								<span class="text-gray-600 dark:text-gray-300">
									📊 {conn.schema_count || 0} schemas
								</span>
								<span class="text-gray-600 dark:text-gray-300">
									🔧 {conn.tool_count || 0} tools
								</span>
								{#if conn.last_health_check}
									<span class="text-gray-500">
										Last check: {new Date(conn.last_health_check).toLocaleString('vi-VN')}
									</span>
								{/if}
							</div>
						</div>

						<!-- Actions -->
						<div class="flex gap-2">
							<button
								class="px-3 py-1 text-sm bg-green-100 text-green-700 rounded hover:bg-green-200 disabled:opacity-50"
								disabled={testingId === conn.id}
								on:click={() => testConnection(conn.id)}
							>
								{testingId === conn.id ? '⏳' : '🔌'} Test
							</button>
							<button
								class="px-3 py-1 text-sm bg-purple-100 text-purple-700 rounded hover:bg-purple-200 disabled:opacity-50"
								disabled={scanningId === conn.id || !conn.is_active}
								on:click={() => scanSchemas(conn.id)}
							>
								{scanningId === conn.id ? '⏳' : '🔍'} Scan
							</button>
							<button
								class="px-3 py-1 text-sm rounded {conn.is_active
									? 'bg-yellow-100 text-yellow-700 hover:bg-yellow-200'
									: 'bg-green-100 text-green-700 hover:bg-green-200'}"
								on:click={() => toggleConnection(conn.id, !conn.is_active)}
							>
								{conn.is_active ? '⏸️ Disable' : '▶️ Enable'}
							</button>
							{#if !conn.is_default && conn.is_active}
								<button
									class="px-3 py-1 text-sm bg-blue-100 text-blue-700 rounded hover:bg-blue-200"
									on:click={() => setDefault(conn.id)}
								>
									⭐ Default
								</button>
							{/if}
							<button
								class="px-3 py-1 text-sm bg-red-100 text-red-700 rounded hover:bg-red-200"
								on:click={() => deleteConnection(conn.id, conn.name)}
							>
								🗑️
							</button>
						</div>
					</div>
				</div>
			{/each}
		</div>
	{/if}

	<!-- Quick Actions -->
	<div class="flex gap-4">
		<button
			class="px-4 py-2 bg-gray-200 dark:bg-gray-700 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-600"
			on:click={loadData}
		>
			🔄 Refresh
		</button>
	</div>
</div>

<!-- Add Connection Modal -->
{#if showAddModal}
	<div
		class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
		on:click|self={() => (showAddModal = false)}
	>
		<div class="bg-white dark:bg-gray-800 rounded-lg p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
			<h3 class="text-lg font-bold mb-4 dark:text-white">➕ Thêm Oracle Connection</h3>

			<div class="space-y-4">
				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300">Tên Connection *</label>
					<input
						type="text"
						bind:value={newConnection.name}
						placeholder="ERP Production"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
					/>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300">Mô tả</label>
					<input
						type="text"
						bind:value={newConnection.description}
						placeholder="Oracle ERP Production Database"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300">Host *</label>
						<input
							type="text"
							bind:value={newConnection.host}
							placeholder="192.168.1.243"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300">Port</label>
						<input
							type="number"
							bind:value={newConnection.port}
							placeholder="1521"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300">Service Name *</label>
					<input
						type="text"
						bind:value={newConnection.service_name}
						placeholder="pdb21c.metatensor.com"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300">Username *</label>
						<input
							type="text"
							bind:value={newConnection.username}
							placeholder="sys"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300">Password *</label>
						<input
							type="password"
							bind:value={newConnection.password}
							placeholder="••••••••"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300">Connection Mode</label>
					<select
						bind:value={newConnection.connection_mode}
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white"
					>
						<option value="normal">Normal</option>
						<option value="sysdba">SYSDBA</option>
						<option value="sysoper">SYSOPER</option>
					</select>
				</div>

				<div class="flex gap-4">
					<label class="flex items-center gap-2 dark:text-gray-300">
						<input type="checkbox" bind:checked={newConnection.is_active} />
						Active
					</label>
					<label class="flex items-center gap-2 dark:text-gray-300">
						<input type="checkbox" bind:checked={newConnection.is_default} />
						Default
					</label>
				</div>
			</div>

			<div class="flex justify-end gap-2 mt-6">
				<button
					class="px-4 py-2 bg-gray-200 dark:bg-gray-600 rounded-lg hover:bg-gray-300"
					on:click={() => {
						showAddModal = false;
						resetForm();
					}}
				>
					Hủy
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
					on:click={createConnection}
				>
					Tạo Connection
				</button>
			</div>
		</div>
	</div>
{/if}
