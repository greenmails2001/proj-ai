<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { marked } from 'marked';
	import { ModuleRegistry, AllCommunityModule, createGrid } from 'ag-grid-community';
	import type { GridOptions } from 'ag-grid-community';
	import 'ag-grid-community/styles/ag-grid.css';
	import 'ag-grid-community/styles/ag-theme-quartz.css';

	// Register AG Grid modules
	ModuleRegistry.registerModules([AllCommunityModule]);

	// Get dark mode store
	let darkMode = false;
	if (typeof window !== 'undefined') {
		darkMode = document.documentElement.classList.contains('dark');
		// Watch for dark mode changes
		const observer = new MutationObserver(() => {
			darkMode = document.documentElement.classList.contains('dark');
		});
		observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
	}

	// VannaAI Query Tester Component
	// Test SQL generation and Oracle query execution via LangGraph

	interface QueryResult {
		sql_generated: string;
		columns: string[];
		rows: any[][];
		row_count: number;
		execution_time_ms: number;
		schema: string;
		// Performance metrics
		vanna_generation_time_ms?: number;
		total_time_ms?: number;
		sql_complexity?: string;
	}

	interface QueryHistory {
		query: string;
		timestamp: Date;
		success: boolean;
		result?: QueryResult;
		error?: string;
	}

	interface QueryTemplate {
		id: string;
		name: string;
		query: string;
		schema: string;
		createdAt: Date;
	}

	// State
	let query = '';
	let schema = 'TEST'; // Default schema
	let maxRows = 100;
	let isLoading = false;
	let currentResult: QueryResult | null = null;
	let errorMessage = '';
	let history: QueryHistory[] = [];

	// Performance tracking
	let queryStartTime: number = 0;
	let queryEndTime: number = 0;

	// UI State
	let showSqlOnly = false;
	let showHistory = false;
	let showTemplates = false;
	let sortColumn: number | null = null;
	let sortDirection: 'asc' | 'desc' = 'asc';

	// Templates
	let templates: QueryTemplate[] = [];
	let templateName = '';

	// AG Grid
	let gridContainer: HTMLDivElement;
	let gridApi: any = null;

	// Available schemas (loaded from backend)
	let availableSchemas: string[] = ['TEST']; // Default fallback
	let defaultSchema = 'TEST';

	// Sample queries
	const sampleQueries = [
		'Có bao nhiêu nhân viên?',
		'Liệt kê 10 khách hàng có doanh thu cao nhất',
		'Tổng doanh thu theo tháng trong năm nay',
		'Danh sách tài khoản kế toán chưa sử dụng',
		'Top 5 sản phẩm bán chạy nhất tháng này'
	];

	onMount(async () => {
		// Load available schemas from backend (via proxy)
		try {
			const response = await fetch('/api/vanna/schemas');
			if (response.ok) {
				const data = await response.json();
				availableSchemas = data.schemas || ['TEST'];
				defaultSchema = data.default || 'TEST';
				schema = defaultSchema; // Set initial schema to default
				console.log('✅ Loaded schemas:', availableSchemas);
			} else {
				console.warn('⚠️ Failed to load schemas, using fallback');
			}
		} catch (e) {
			console.error('❌ Error loading schemas:', e);
		}

		// Load history from localStorage
		const saved = localStorage.getItem('vanna_query_history');
		if (saved) {
			try {
				history = JSON.parse(saved).map((h: any) => ({
					...h,
					timestamp: new Date(h.timestamp)
				}));
			} catch (e) {
				console.error('Failed to load query history', e);
			}
		}

		// Load templates from localStorage
		const savedTemplates = localStorage.getItem('vanna_query_templates');
		if (savedTemplates) {
			try {
				templates = JSON.parse(savedTemplates).map((t: any) => ({
					...t,
					createdAt: new Date(t.createdAt)
				}));
			} catch (e) {
				console.error('Failed to load templates', e);
			}
		}
	});

	async function executeQuery() {
		if (!query.trim()) {
			toast.error('Vui lòng nhập câu hỏi');
			return;
		}

		// Validate query for safety
		const validation = validateQuery(query);
		if (!validation.valid) {
			const warningMsg = validation.warnings.join('\n• ');
			const confirmed = confirm(`⚠️ Cảnh báo bảo mật:\n\n• ${warningMsg}\n\nVẫn muốn tiếp tục?`);
			if (!confirmed) {
				return;
			}
		}

		isLoading = true;
		errorMessage = '';
		currentResult = null;
		queryStartTime = Date.now(); // Start performance tracking

		try {
			// Call LangGraph data_analysis workflow via Open WebUI proxy
			const response = await fetch('/api/vanna/langgraph/runs/invoke', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify({
					assistant_id: 'data_analysis',
					input: {
						query: query,
						schema: schema,
						max_rows: maxRows,
						user_id: 'webui_test',
						pattern: 'data_analysis'
					},
					config: {
						configurable: {
							thread_id: generateUUID()
						}
					}
				})
			});

			if (!response.ok) {
				throw new Error(`API error: ${response.statusText}`);
			}

			const data = await response.json();

			// Extract VannaAI result from workflow output
			const dataResults = data.output?.data_results;

			// Debug log
			console.log('LangGraph response:', data);
			console.log('Data results:', dataResults);

			if (dataResults) {
				// Check if there's an error field
				if (dataResults.error) {
					throw new Error(dataResults.error);
				}

				// Extract data_sample and convert to rows/columns format
				const dataSample = dataResults.data_sample || [];
				const columns =
					dataSample.length > 0
						? Object.keys(dataSample[0]).map((key) => ({ name: key, type: 'string' }))
						: [];
				const rows = dataSample.map((item) => Object.values(item));

				// If SQL-only mode, don't show data rows
				if (showSqlOnly) {
					currentResult = {
						sql_generated: dataResults.sql_generated || 'N/A',
						columns: [],
						rows: [],
						row_count: 0,
						execution_time_ms: dataResults.execution_time_ms || 0,
						schema: dataResults.schema || schema
					};

					toast.success(`✅ SQL generated successfully!`);
				} else {
					queryEndTime = Date.now(); // End performance tracking
					const totalTime = queryEndTime - queryStartTime;

					// Calculate SQL complexity (simple heuristic)
					const sqlComplexity = calculateSQLComplexity(dataResults.sql_generated || '');

					currentResult = {
						sql_generated: dataResults.sql_generated || 'N/A',
						columns: columns,
						rows: rows,
						row_count: dataSample.length, // Use actual sample size, not rows_returned
						execution_time_ms: dataResults.execution_time_ms || 0,
						schema: dataResults.schema || schema,
						// Performance metrics
						vanna_generation_time_ms: dataResults.vanna_generation_time_ms || 0,
						total_time_ms: totalTime,
						sql_complexity: sqlComplexity
					};

					// Show actual returned rows vs total available
					const totalRows = dataResults.rows_returned || dataSample.length;
					const displayedRows = dataSample.length;
					toast.success(
						`✅ Query thành công! Hiển thị ${displayedRows}/${totalRows} rows`
					);
				}

				// Add to history
				const historyEntry: QueryHistory = {
					query: query,
					timestamp: new Date(),
					success: true,
					result: currentResult
				};

				history = [historyEntry, ...history].slice(0, 20); // Keep last 20
				saveHistory();
			} else {
				throw new Error('No data_results in response');
			}
		} catch (error: any) {
			errorMessage = error.message || 'Unknown error';

			// Add to history
			const historyEntry: QueryHistory = {
				query: query,
				timestamp: new Date(),
				success: false,
				error: errorMessage
			};

			history = [historyEntry, ...history].slice(0, 20);
			saveHistory();

			toast.error(`❌ Lỗi: ${errorMessage}`);
		} finally {
			isLoading = false;

			// Initialize AG Grid after data is loaded
			if (currentResult && currentResult.rows.length > 0 && !showSqlOnly) {
				setTimeout(() => initializeGrid(), 100);
			}
		}
	}

	function saveHistory() {
		try {
			localStorage.setItem('vanna_query_history', JSON.stringify(history));
		} catch (e) {
			console.error('Failed to save query history', e);
		}
	}

	function clearHistory() {
		if (confirm('Xóa toàn bộ lịch sử truy vấn?')) {
			history = [];
			localStorage.removeItem('vanna_query_history');
			toast.success('Đã xóa lịch sử');
		}
	}

	function loadSampleQuery(sample: string) {
		query = sample;
	}

	function loadHistoryQuery(entry: QueryHistory) {
		query = entry.query;
		schema = entry.result?.schema || schema;
		showHistory = false;
	}

	// Template management functions
	function saveAsTemplate() {
		if (!query.trim()) {
			toast.error('Câu hỏi trống');
			return;
		}
		if (!templateName.trim()) {
			toast.error('Vui lòng nhập tên template');
			return;
		}

		const template: QueryTemplate = {
			id: generateUUID(),
			name: templateName,
			query: query,
			schema: schema,
			createdAt: new Date()
		};

		templates = [template, ...templates];
		localStorage.setItem('vanna_query_templates', JSON.stringify(templates));
		templateName = '';
		toast.success(`✅ Đã lưu template "${template.name}"`);
	}

	function loadTemplate(template: QueryTemplate) {
		query = template.query;
		schema = template.schema;
		showTemplates = false;
		toast.success(`✅ Đã tải template: ${template.name}`);
	}

	function deleteTemplate(id: string) {
		if (confirm('Xóa template này?')) {
			templates = templates.filter((t) => t.id !== id);
			localStorage.setItem('vanna_query_templates', JSON.stringify(templates));
			toast.success('✅ Đã xóa template');
		}
	}

	function clearTemplates() {
		if (confirm('Xóa toàn bộ templates?')) {
			templates = [];
			localStorage.removeItem('vanna_query_templates');
			toast.success('✅ Đã xóa tất cả templates');
		}
	}

	function handleKeyPress(event: KeyboardEvent) {
		if (event.key === 'Enter' && event.ctrlKey) {
			event.preventDefault();
			executeQuery();
		}
	}

	// Query validation (safety checks)
	function validateQuery(queryText: string): { valid: boolean; warnings: string[] } {
		const warnings: string[] = [];
		const lowerQuery = queryText.toLowerCase();

		// Check for SQL injection patterns
		const dangerousPatterns = [
			{ pattern: /;\s*(drop|delete|truncate|alter)\s+/i, message: 'Phát hiện lệnh nguy hiểm (DROP/DELETE/TRUNCATE/ALTER)' },
			{ pattern: /union\s+select/i, message: 'Phát hiện UNION SELECT (có thể là SQL injection)' },
			{ pattern: /--/g, message: 'Phát hiện SQL comment (--) - có thể nguy hiểm' },
			{ pattern: /\/\*/g, message: 'Phát hiện SQL comment (/* */) - có thể nguy hiểm' },
			{ pattern: /exec\s*\(/i, message: 'Phát hiện EXEC() - có thể nguy hiểm' },
			{ pattern: /xp_/i, message: 'Phát hiện extended stored procedure (xp_)' }
		];

		for (const { pattern, message } of dangerousPatterns) {
			if (pattern.test(queryText)) {
				warnings.push(message);
			}
		}

		// Check query length (very long queries might be suspicious)
		if (queryText.length > 500) {
			warnings.push(`Câu hỏi quá dài (${queryText.length} ký tự). Nên ngắn gọn hơn.`);
		}

		// Check if contains Vietnamese characters (expected)
		const hasVietnamese = /[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]/i.test(queryText);
		if (!hasVietnamese && queryText.length > 20) {
			warnings.push('Câu hỏi nên dùng tiếng Việt để VannaAI hiểu tốt hơn');
		}

		return {
			valid: warnings.length === 0,
			warnings
		};
	}

	// Calculate SQL complexity based on SQL features used
	function calculateSQLComplexity(sql: string): string {
		const lowerSQL = sql.toLowerCase();
		let score = 0;

		// Basic query: 1 point
		if (lowerSQL.includes('select')) score += 1;

		// Joins: +2 points each
		const joinCount = (lowerSQL.match(/join/g) || []).length;
		score += joinCount * 2;

		// Subqueries: +3 points each
		const subqueryCount = (lowerSQL.match(/select.*from.*where.*select/g) || []).length;
		score += subqueryCount * 3;

		// Aggregations: +1 point each
		const aggregations = ['sum', 'avg', 'count', 'max', 'min', 'group by'];
		aggregations.forEach((agg) => {
			if (lowerSQL.includes(agg)) score += 1;
		});

		// Window functions: +3 points
		if (lowerSQL.includes('over(') || lowerSQL.includes('partition by')) score += 3;

		// CTE (WITH clause): +2 points
		if (lowerSQL.match(/^with\s+/i)) score += 2;

		// Return complexity level
		if (score <= 2) return 'Simple';
		if (score <= 6) return 'Medium';
		if (score <= 12) return 'Complex';
		return 'Very Complex';
	}

	// Generate UUID v4 (compatible with all browsers)
	function generateUUID(): string {
		return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
			const r = Math.random() * 16 | 0;
			const v = c === 'x' ? r : (r & 0x3 | 0x8);
			return v.toString(16);
		});
	}

	// Sort table by column
	function sortTable(columnIndex: number) {
		if (!currentResult) return;

		// Toggle direction if same column
		if (sortColumn === columnIndex) {
			sortDirection = sortDirection === 'asc' ? 'desc' : 'asc';
		} else {
			sortColumn = columnIndex;
			sortDirection = 'asc';
		}

		// Sort rows
		currentResult.rows = [...currentResult.rows].sort((a, b) => {
			const aVal = a[columnIndex];
			const bVal = b[columnIndex];

			// Handle nulls
			if (aVal === null) return 1;
			if (bVal === null) return -1;

			// Compare values
			let comparison = 0;
			if (typeof aVal === 'number' && typeof bVal === 'number') {
				comparison = aVal - bVal;
			} else {
				comparison = String(aVal).localeCompare(String(bVal));
			}

			return sortDirection === 'asc' ? comparison : -comparison;
		});
	}

	// Copy SQL to clipboard
	function copySqlToClipboard() {
		if (!currentResult) return;
		navigator.clipboard
			.writeText(currentResult.sql_generated)
			.then(() => toast.success('✅ SQL copied to clipboard!'))
			.catch(() => toast.error('❌ Failed to copy'));
	}

	// Export to CSV
	function exportToCSV() {
		if (gridApi) {
			// Use AG Grid's built-in CSV export
			gridApi.exportDataAsCsv({
				fileName: `vanna_query_${Date.now()}.csv`
			});
			toast.success('✅ Exported to CSV!');
		} else if (currentResult && currentResult.rows.length > 0) {
			// Fallback for non-AG Grid mode
			const headers = currentResult.columns.map((col) => col.name).join(',');
			const rows = currentResult.rows.map((row) => row.join(',')).join('\n');
			const csv = `${headers}\n${rows}`;

			const blob = new Blob([csv], { type: 'text/csv' });
			const url = URL.createObjectURL(blob);
			const a = document.createElement('a');
			a.href = url;
			a.download = `vanna_query_${Date.now()}.csv`;
			a.click();
			URL.revokeObjectURL(url);

			toast.success('✅ Exported to CSV!');
		}
	}

	function exportToJSON() {
		if (!currentResult || currentResult.rows.length === 0) {
			toast.error('Không có dữ liệu để export');
			return;
		}

		// Convert to array of objects
		const data = currentResult.rows.map((row) => {
			const obj: any = {};
			currentResult.columns.forEach((col, idx) => {
				obj[col.name] = row[idx];
			});
			return obj;
		});

		const json = JSON.stringify(data, null, 2);
		const blob = new Blob([json], { type: 'application/json' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `vanna_query_${Date.now()}.json`;
		a.click();
		URL.revokeObjectURL(url);

		toast.success('✅ Exported to JSON!');
	}

	function exportToExcel() {
		if (!currentResult || currentResult.rows.length === 0) {
			toast.error('Không có dữ liệu để export');
			return;
		}

		// Create Excel-compatible HTML table
		const headers = currentResult.columns.map((col) => col.name).join('</th><th>');
		const rows = currentResult.rows
			.map((row) => `<tr><td>${row.join('</td><td>')}</td></tr>`)
			.join('');

		const html = `
			<html xmlns:x="urn:schemas-microsoft-com:office:excel">
			<head>
				<meta charset="UTF-8">
				<xml>
					<x:ExcelWorkbook>
						<x:ExcelWorksheets>
							<x:ExcelWorksheet>
								<x:Name>VannaAI Query</x:Name>
								<x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions>
							</x:ExcelWorksheet>
						</x:ExcelWorksheets>
					</x:ExcelWorkbook>
				</xml>
			</head>
			<body>
				<table>
					<thead><tr><th>${headers}</th></tr></thead>
					<tbody>${rows}</tbody>
				</table>
			</body>
			</html>
		`;

		const blob = new Blob([html], { type: 'application/vnd.ms-excel' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `vanna_query_${Date.now()}.xls`;
		a.click();
		URL.revokeObjectURL(url);

		toast.success('✅ Exported to Excel!');
	}

	// Initialize AG Grid with data
	function initializeGrid() {
		if (!currentResult || !gridContainer || currentResult.rows.length === 0) return;

		// Convert data to AG Grid format
		const rowData = currentResult.rows.map((row, idx) => {
			const rowObj: any = { id: idx + 1 };
			currentResult.columns.forEach((col, colIdx) => {
				rowObj[col.name] = row[colIdx];
			});
			return rowObj;
		});

		// Define columns
		const columnDefs = [
			{
				field: 'id',
				headerName: '#',
				width: 70,
				pinned: 'left',
				cellClass: 'font-medium text-gray-500'
			},
			...currentResult.columns.map((col) => ({
				field: col.name,
				headerName: col.name,
				sortable: true,
				filter: true,
				resizable: true,
				flex: 1,
				minWidth: 100
			}))
		];

		// Grid options
		const gridOptions: GridOptions = {
			theme: 'legacy',  // Use legacy CSS themes
			columnDefs: columnDefs,
			rowData: rowData,
			defaultColDef: {
				sortable: true,
				filter: true,
				resizable: true
			},
			enableCellTextSelection: true,
			ensureDomOrder: true,
			animateRows: true,
			pagination: true,
			paginationPageSize: 20,
			paginationPageSizeSelector: [10, 20, 50, 100],
			domLayout: 'autoHeight'
		};

		// Clear existing grid
		if (gridApi) {
			gridApi.destroy();
		}

		// Create new grid
		gridApi = createGrid(gridContainer, gridOptions);
	}
</script>

<div class="vanna-query-tester space-y-4">
	<!-- Header -->
	<div>
		<div class="mb-2 text-sm font-medium flex items-center justify-between">
			<div class="flex items-center gap-2">
				<span>🔍 VannaAI Query Tester</span>
				<span class="text-xs text-gray-500 dark:text-gray-400">(Text-to-SQL)</span>
			</div>
			<button
				on:click={() => (showHistory = !showHistory)}
				class="text-xs px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 transition"
			>
				{showHistory ? '🔽 Ẩn' : '📜'} Lịch sử ({history.length})
			</button>
			<button
				on:click={() => (showTemplates = !showTemplates)}
				class="text-xs px-2 py-1 rounded bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 transition"
			>
				{showTemplates ? '🔽 Ẩn' : '📋'} Templates ({templates.length})
			</button>
		</div>
		<div class="text-xs text-gray-500 dark:text-gray-400">
			Test VannaAI text-to-SQL generation với Oracle database (schema TEST)
		</div>
	</div>

	<hr class="border-gray-100 dark:border-gray-800" />

	<!-- History Panel -->
	{#if showHistory}
		<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 space-y-2">
			<div class="flex items-center justify-between mb-2">
				<span class="text-sm font-medium">📜 Lịch sử truy vấn</span>
				{#if history.length > 0}
					<button
						on:click={clearHistory}
						class="text-xs text-red-500 hover:text-red-600"
					>
						Xóa tất cả
					</button>
				{/if}
			</div>

			{#if history.length === 0}
				<div class="text-xs text-gray-500 text-center py-4">Chưa có lịch sử</div>
			{:else}
				<div class="space-y-1 max-h-48 overflow-y-auto">
					{#each history as entry}
						<button
							on:click={() => loadHistoryQuery(entry)}
							class="w-full text-left text-xs p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 transition"
						>
							<div class="flex items-center justify-between">
								<span class="font-medium truncate flex-1">
									{entry.success ? '✅' : '❌'} {entry.query}
								</span>
								<span class="text-gray-500 ml-2">
									{entry.timestamp.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
								</span>
							</div>
							{#if entry.success && entry.result}
								<div class="text-gray-500 mt-1">
									{entry.result.row_count} rows • {entry.result.execution_time_ms}ms
								</div>
							{:else if entry.error}
								<div class="text-red-500 mt-1 truncate">
									{entry.error}
								</div>
							{/if}
						</button>
					{/each}
				</div>
			{/if}
		</div>
	{/if}

	<!-- Templates Panel -->
	{#if showTemplates}
		<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 space-y-2">
			<div class="flex items-center justify-between mb-2">
				<span class="text-sm font-medium">📋 Query Templates</span>
				{#if templates.length > 0}
					<button
						on:click={clearTemplates}
						class="text-xs text-red-500 hover:text-red-600"
					>
						Xóa tất cả
					</button>
				{/if}
			</div>

			<!-- Save current query as template -->
			<div class="flex gap-2">
				<input
					type="text"
					bind:value={templateName}
					placeholder="Tên template..."
					class="flex-1 text-xs rounded px-2 py-1 bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-700"
				/>
				<button
					on:click={saveAsTemplate}
					disabled={!query.trim() || !templateName.trim()}
					class="text-xs px-3 py-1 rounded bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
				>
					💾 Lưu
				</button>
			</div>

			{#if templates.length === 0}
				<div class="text-xs text-gray-500 text-center py-4">Chưa có template</div>
			{:else}
				<div class="space-y-1 max-h-48 overflow-y-auto">
					{#each templates as template}
						<div class="flex items-center gap-2 p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700">
							<button
								on:click={() => loadTemplate(template)}
								class="flex-1 text-left text-xs"
							>
								<div class="font-medium truncate">
									📋 {template.name}
								</div>
								<div class="text-gray-500 mt-1 truncate">
									{template.query}
								</div>
								<div class="text-gray-400 text-[10px] mt-1">
									Schema: {template.schema} • {template.createdAt.toLocaleDateString('vi-VN')}
								</div>
							</button>
							<button
								on:click={() => deleteTemplate(template.id)}
								class="text-xs text-red-500 hover:text-red-600 px-2"
								title="Xóa template"
							>
								🗑️
							</button>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	{/if}

	<!-- Query Input -->
	<div>
		<label for="vanna-query" class="block text-xs font-medium mb-2">
			Câu hỏi (Vietnamese)
			<span class="text-red-500">*</span>
		</label>

		<textarea
			id="vanna-query"
			bind:value={query}
			on:keydown={handleKeyPress}
			placeholder="VD: Có bao nhiêu nhân viên trong phòng IT?"
			rows="3"
			class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none resize-none"
			disabled={isLoading}
		/>

		<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">
			Nhập câu hỏi bằng tiếng Việt, VannaAI sẽ tự động sinh SQL • Ctrl+Enter để chạy
		</div>

		<!-- Sample Queries -->
		<div class="mt-2 flex flex-wrap gap-1">
			<span class="text-xs text-gray-500 mr-2">Mẫu:</span>
			{#each sampleQueries as sample}
				<button
					on:click={() => loadSampleQuery(sample)}
					class="text-xs px-2 py-1 rounded bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 hover:bg-blue-200 dark:hover:bg-blue-800 transition"
				>
					{sample}
				</button>
			{/each}
		</div>
	</div>

	<!-- Configuration -->
	<div class="grid grid-cols-2 gap-3">
		<div>
			<label for="vanna-schema" class="block text-xs font-medium mb-1">
				Oracle Schema
			</label>
			<select
				id="vanna-schema"
				bind:value={schema}
				class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
				disabled={isLoading}
			>
				{#each availableSchemas as s}
					<option value={s}>{s}</option>
				{/each}
			</select>
		</div>

		<div>
			<label for="vanna-max-rows" class="block text-xs font-medium mb-1">
				Max Rows
			</label>
			<input
				id="vanna-max-rows"
				type="number"
				bind:value={maxRows}
				min="1"
				max="10000"
				class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
				disabled={isLoading}
			/>
		</div>
	</div>

	<!-- Options -->
	<div class="flex items-center gap-4">
		<label class="flex items-center gap-2 text-xs cursor-pointer">
			<input type="checkbox" bind:checked={showSqlOnly} class="rounded" />
			<span>Chỉ hiển thị SQL (không execute)</span>
		</label>
	</div>

	<!-- Execute Button -->
	<div>
		<button
			on:click={executeQuery}
			disabled={isLoading || !query.trim()}
			class="w-full px-4 py-3 bg-primary-600 hover:bg-primary-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition"
		>
			{#if isLoading}
				<div class="flex items-center justify-center gap-2">
					<div class="animate-spin rounded-full h-4 w-4 border-2 border-white border-t-transparent"></div>
					<span>Đang xử lý...</span>
				</div>
			{:else}
				🚀 Chạy Query (Ctrl+Enter)
			{/if}
		</button>
	</div>

	<!-- Results -->
	{#if currentResult}
		<div class="bg-green-50 dark:bg-green-900/20 rounded-lg p-4 space-y-3">
			<div class="flex items-center justify-between">
				<span class="text-sm font-medium text-green-700 dark:text-green-400">
					✅ Query thành công
				</span>
				<div class="text-xs text-gray-500 flex items-center gap-3">
					<span>{currentResult.row_count} rows</span>
					<span>•</span>
					<span>{currentResult.execution_time_ms}ms</span>
					<span>•</span>
					<span>Schema: {currentResult.schema}</span>
				</div>
			</div>

			<!-- Generated SQL -->
			<div>
				<div class="flex items-center justify-between mb-1">
					<div class="text-xs font-medium text-gray-700 dark:text-gray-300">
						📝 Generated SQL:
					</div>
					<button
						on:click={copySqlToClipboard}
						class="text-xs px-2 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white transition"
					>
						📋 Copy SQL
					</button>
				</div>
				<pre
					class="bg-gray-900 text-green-400 rounded-lg p-3 text-xs overflow-x-auto">{currentResult.sql_generated}</pre>
			</div>

			<!-- Performance Metrics -->
			{#if currentResult.total_time_ms || currentResult.sql_complexity}
				<div class="bg-gradient-to-r from-blue-50 to-purple-50 dark:from-blue-900/20 dark:to-purple-900/20 rounded-lg p-3">
					<div class="text-xs font-medium text-gray-700 dark:text-gray-300 mb-2">
						⚡ Performance Metrics:
					</div>
					<div class="grid grid-cols-2 md:grid-cols-4 gap-3">
						{#if currentResult.total_time_ms}
							<div class="bg-white dark:bg-gray-800 rounded-lg p-2">
								<div class="text-[10px] text-gray-500 dark:text-gray-400 mb-1">Total Time</div>
								<div class="text-sm font-semibold text-blue-600 dark:text-blue-400">
									{currentResult.total_time_ms}ms
								</div>
							</div>
						{/if}
						{#if currentResult.vanna_generation_time_ms}
							<div class="bg-white dark:bg-gray-800 rounded-lg p-2">
								<div class="text-[10px] text-gray-500 dark:text-gray-400 mb-1">SQL Generation</div>
								<div class="text-sm font-semibold text-purple-600 dark:text-purple-400">
									{currentResult.vanna_generation_time_ms}ms
								</div>
							</div>
						{/if}
						{#if currentResult.execution_time_ms}
							<div class="bg-white dark:bg-gray-800 rounded-lg p-2">
								<div class="text-[10px] text-gray-500 dark:text-gray-400 mb-1">DB Execution</div>
								<div class="text-sm font-semibold text-green-600 dark:text-green-400">
									{currentResult.execution_time_ms}ms
								</div>
							</div>
						{/if}
						{#if currentResult.sql_complexity}
							<div class="bg-white dark:bg-gray-800 rounded-lg p-2">
								<div class="text-[10px] text-gray-500 dark:text-gray-400 mb-1">SQL Complexity</div>
								<div class="text-sm font-semibold {
									currentResult.sql_complexity === 'Simple' ? 'text-green-600 dark:text-green-400' :
									currentResult.sql_complexity === 'Medium' ? 'text-yellow-600 dark:text-yellow-400' :
									currentResult.sql_complexity === 'Complex' ? 'text-orange-600 dark:text-orange-400' :
									'text-red-600 dark:text-red-400'
								}">
									{currentResult.sql_complexity}
								</div>
							</div>
						{/if}
					</div>
				</div>
			{/if}

			<!-- Data Table - AG Grid -->
			{#if currentResult.rows.length > 0}
				<div>
					<div class="flex items-center justify-between mb-2">
						<div class="text-xs font-medium text-gray-700 dark:text-gray-300">
							📊 Results ({currentResult.row_count} rows):
						</div>
						<div class="flex gap-2">
							<button
								on:click={exportToCSV}
								class="text-xs px-2 py-1 rounded bg-green-600 hover:bg-green-700 text-white transition"
								title="Export to CSV"
							>
								💾 CSV
							</button>
							<button
								on:click={exportToJSON}
								class="text-xs px-2 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white transition"
								title="Export to JSON"
							>
								📄 JSON
							</button>
							<button
								on:click={exportToExcel}
								class="text-xs px-2 py-1 rounded bg-orange-600 hover:bg-orange-700 text-white transition"
								title="Export to Excel"
							>
								📊 Excel
							</button>
						</div>
					</div>
					<!-- AG Grid Container -->
					<div
						bind:this={gridContainer}
						class="{darkMode ? 'ag-theme-quartz-dark' : 'ag-theme-quartz'}"
						style="width: 100%; height: 400px;"
					/>
				</div>
			{:else}
				<div class="text-xs text-gray-500 text-center py-4">
					Query thành công nhưng không có dữ liệu
				</div>
			{/if}
		</div>
	{/if}

	<!-- Error Message -->
	{#if errorMessage}
		<div class="bg-red-50 dark:bg-red-900/20 rounded-lg p-4">
			<div class="text-sm font-medium text-red-700 dark:text-red-400 mb-2">
				❌ Lỗi truy vấn
			</div>
			<pre class="text-xs text-red-600 dark:text-red-400 whitespace-pre-wrap">
				{errorMessage}
			</pre>
		</div>
	{/if}

	<!-- Help Text -->
	<div class="text-xs text-gray-500 dark:text-gray-400 bg-blue-50 dark:bg-blue-900/20 rounded-lg p-3">
		<div class="font-medium mb-1">💡 Hướng dẫn sử dụng:</div>
		<ul class="list-disc list-inside space-y-1">
			<li>Nhập câu hỏi bằng tiếng Việt về dữ liệu trong Oracle database</li>
			<li>VannaAI sẽ tự động sinh SQL query từ câu hỏi của bạn</li>
			<li>Chọn schema (TEST, APPFIN, etc.) phù hợp với dữ liệu cần query</li>
			<li>Kết quả hiển thị dạng AG Grid: sort, filter, resize columns, pagination</li>
			<li>Click column header để sort, dùng filter icon để lọc dữ liệu</li>
			<li>Lịch sử query được lưu trong localStorage (max 20 items)</li>
			<li>💾 Templates: Lưu câu hỏi hay dùng để tái sử dụng (localStorage)</li>
		</ul>
	</div>
</div>

<style>
	/* Override AG Grid background colors - use default theme colors */
	:global(.ag-theme-quartz) {
		--ag-background-color: #ffffff;
		--ag-header-background-color: #f8f9fa;
		--ag-odd-row-background-color: #ffffff;
		--ag-row-hover-color: #f8f9fa;
	}

	:global(.ag-theme-quartz-dark) {
		--ag-background-color: #1e293b;
		--ag-header-background-color: #0f172a;
		--ag-odd-row-background-color: #1e293b;
		--ag-row-hover-color: #334155;
	}

	/* Custom scrollbar for history */
	.vanna-query-tester ::-webkit-scrollbar {
		width: 6px;
		height: 6px;
	}

	.vanna-query-tester ::-webkit-scrollbar-track {
		background: transparent;
	}

	.vanna-query-tester ::-webkit-scrollbar-thumb {
		background: rgba(0, 0, 0, 0.2);
		border-radius: 3px;
	}

	.vanna-query-tester ::-webkit-scrollbar-thumb:hover {
		background: rgba(0, 0, 0, 0.3);
	}
</style>
