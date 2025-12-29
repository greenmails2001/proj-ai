<script lang="ts">
	/**
	 * AG Grid Community Edition Demo - Enterprise-like Features
	 *
	 * Demonstrates all custom components that simulate AG Grid Enterprise features
	 * using the free Community edition.
	 */
	// Removed ag-grid-svelte - using WebUIGrid instead
	import type { GridApi, ColDef, GridReadyEvent, RowClickedEvent } from 'ag-grid-community';
	import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';

	// Import our custom library
	import {
		// JS Function Renderers (compatible with AG Grid Community)
		AvatarRenderer,
		BadgeRenderer,
		IconRenderer,
		ProgressRenderer,
		RatingRenderer,
		CurrencyRenderer,
		LinkRenderer,
		CheckboxRenderer,
		DateRenderer,
		ActionsRenderer,
		// Column utilities from JS renderers
		createRowNumberColumnJS,
		createCheckboxColumnJS,
		createActionsColumnJS,
		// Features (Svelte components)
		QuickFilter,
		Pagination,
		StatusBar,
		ColumnsPanel,
		ContextMenu,
		// Utilities
		exportToExcel,
		type ExcelExportOptions
	} from '$lib/components/common/grid';
	import '$lib/components/common/grid/themes/webui-grid-theme.css';

	// Grid state
	let gridApi: GridApi | null = null;
	let detailGridApi: GridApi | null = null;
	let selectedRows: any[] = [];
	let currentPage: number = 1;
	let pageSize: number = 10;
	let quickFilterText: string = '';
	let expandedRowId: string | null = null;
	let showColumnsPanel: boolean = false;
	let isDarkMode: boolean = false;

	// Demo data
	const employeeData = [
		{
			id: '1',
			name: 'John Smith',
			email: 'john.smith@company.com',
			avatar: null,
			department: 'Engineering',
			country: 'US',
			status: 'active',
			progress: 85,
			rating: 4.5,
			salary: 95000,
			joinDate: '2021-03-15',
			isManager: true,
			linkedin: 'https://linkedin.com/in/johnsmith',
			tasks: [
				{ id: 't1', title: 'Code Review', status: 'completed', dueDate: '2024-01-10' },
				{ id: 't2', title: 'Feature Development', status: 'in_progress', dueDate: '2024-01-20' },
				{ id: 't3', title: 'Documentation', status: 'pending', dueDate: '2024-01-25' }
			]
		},
		{
			id: '2',
			name: 'Sarah Johnson',
			email: 'sarah.j@company.com',
			avatar: null,
			department: 'Marketing',
			country: 'UK',
			status: 'active',
			progress: 72,
			rating: 4.8,
			salary: 78000,
			joinDate: '2020-08-22',
			isManager: true,
			linkedin: 'https://linkedin.com/in/sarahjohnson',
			tasks: [
				{ id: 't4', title: 'Campaign Planning', status: 'in_progress', dueDate: '2024-01-15' }
			]
		},
		{
			id: '3',
			name: 'Nguyễn Văn An',
			email: 'nguyen.an@company.com',
			avatar: null,
			department: 'Engineering',
			country: 'VN',
			status: 'active',
			progress: 91,
			rating: 4.9,
			salary: 45000,
			joinDate: '2022-01-10',
			isManager: false,
			linkedin: 'https://linkedin.com/in/nguyenan',
			tasks: [
				{ id: 't5', title: 'Bug Fixing', status: 'completed', dueDate: '2024-01-08' },
				{ id: 't6', title: 'Testing', status: 'completed', dueDate: '2024-01-12' }
			]
		},
		{
			id: '4',
			name: 'Maria Garcia',
			email: 'maria.g@company.com',
			avatar: null,
			department: 'Sales',
			country: 'ES',
			status: 'inactive',
			progress: 45,
			rating: 3.5,
			salary: 62000,
			joinDate: '2019-05-30',
			isManager: false,
			linkedin: null,
			tasks: []
		},
		{
			id: '5',
			name: 'Tanaka Yuki',
			email: 'tanaka.y@company.com',
			avatar: null,
			department: 'Engineering',
			country: 'JP',
			status: 'active',
			progress: 88,
			rating: 4.7,
			salary: 85000,
			joinDate: '2021-11-01',
			isManager: false,
			linkedin: 'https://linkedin.com/in/tanakayuki',
			tasks: [
				{ id: 't7', title: 'API Integration', status: 'in_progress', dueDate: '2024-01-18' }
			]
		},
		{
			id: '6',
			name: 'Kim Ji-won',
			email: 'kim.jw@company.com',
			avatar: null,
			department: 'Design',
			country: 'KR',
			status: 'active',
			progress: 67,
			rating: 4.2,
			salary: 72000,
			joinDate: '2022-06-15',
			isManager: false,
			linkedin: 'https://linkedin.com/in/kimjiwon',
			tasks: [
				{ id: 't8', title: 'UI Redesign', status: 'in_progress', dueDate: '2024-01-22' }
			]
		},
		{
			id: '7',
			name: 'Hans Mueller',
			email: 'hans.m@company.com',
			avatar: null,
			department: 'Finance',
			country: 'DE',
			status: 'active',
			progress: 95,
			rating: 4.6,
			salary: 92000,
			joinDate: '2018-09-10',
			isManager: true,
			linkedin: 'https://linkedin.com/in/hansmueller',
			tasks: [
				{ id: 't9', title: 'Budget Review', status: 'completed', dueDate: '2024-01-05' }
			]
		},
		{
			id: '8',
			name: 'Emma Wilson',
			email: 'emma.w@company.com',
			avatar: null,
			department: 'HR',
			country: 'AU',
			status: 'pending',
			progress: 30,
			rating: 4.0,
			salary: 68000,
			joinDate: '2023-02-01',
			isManager: false,
			linkedin: null,
			tasks: [
				{ id: 't10', title: 'Onboarding', status: 'pending', dueDate: '2024-01-30' }
			]
		},
		{
			id: '9',
			name: 'Pierre Dubois',
			email: 'pierre.d@company.com',
			avatar: null,
			department: 'Engineering',
			country: 'FR',
			status: 'active',
			progress: 78,
			rating: 4.3,
			salary: 82000,
			joinDate: '2020-04-18',
			isManager: false,
			linkedin: 'https://linkedin.com/in/pierredubois',
			tasks: [
				{ id: 't11', title: 'Code Refactoring', status: 'in_progress', dueDate: '2024-01-20' }
			]
		},
		{
			id: '10',
			name: 'Lisa Chen',
			email: 'lisa.c@company.com',
			avatar: null,
			department: 'Marketing',
			country: 'CN',
			status: 'active',
			progress: 82,
			rating: 4.4,
			salary: 75000,
			joinDate: '2021-07-22',
			isManager: false,
			linkedin: 'https://linkedin.com/in/lisachen',
			tasks: [
				{ id: 't12', title: 'Social Media Strategy', status: 'in_progress', dueDate: '2024-01-15' }
			]
		},
		{
			id: '11',
			name: 'Roberto Silva',
			email: 'roberto.s@company.com',
			avatar: null,
			department: 'Sales',
			country: 'BR',
			status: 'active',
			progress: 60,
			rating: 3.9,
			salary: 58000,
			joinDate: '2022-09-05',
			isManager: false,
			linkedin: 'https://linkedin.com/in/robertosilva',
			tasks: []
		},
		{
			id: '12',
			name: 'Anna Kowalski',
			email: 'anna.k@company.com',
			avatar: null,
			department: 'Design',
			country: 'PL',
			status: 'active',
			progress: 89,
			rating: 4.8,
			salary: 70000,
			joinDate: '2020-11-12',
			isManager: false,
			linkedin: 'https://linkedin.com/in/annakowalski',
			tasks: [
				{ id: 't13', title: 'Brand Guidelines', status: 'completed', dueDate: '2024-01-08' }
			]
		}
	];

	// Detail grid columns for tasks
	const taskColumns: ColDef[] = [
		{ field: 'id', headerName: 'Task ID', width: 100 },
		{ field: 'title', headerName: 'Title', flex: 1 },
		{
			field: 'status',
			headerName: 'Status',
			width: 130,
			cellRenderer: BadgeRenderer,
			cellRendererParams: {
				colorMap: {
					'completed': 'success',
					'in_progress': 'warning',
					'pending': 'neutral'
				}
			}
		},
		{
			field: 'dueDate',
			headerName: 'Due Date',
			width: 120,
			cellRenderer: DateRenderer,
			cellRendererParams: { format: 'MMM dd, yyyy' }
		}
	];

	// Main grid columns
	const columnDefs: ColDef[] = [
		createRowNumberColumnJS(),
		createCheckboxColumnJS(),
		{
			field: '__expand',
			headerName: '',
			width: 50,
			pinned: 'left',
			sortable: false,
			filter: false,
			cellRenderer: (params: any) => {
				const hasDetails = params.data?.tasks?.length > 0;
				if (!hasDetails) return '';
				const isExpanded = expandedRowId === params.data.id;
				return `<button class="expand-button" data-row-id="${params.data.id}" style="width: 32px; height: 32px; border: none; background: transparent; cursor: pointer; display: flex; align-items: center; justify-content: center; border-radius: 4px; transition: background 0.15s ease; font-size: 12px; color: #6B7280;">
					<span style="transform: rotate(${isExpanded ? '90deg' : '0deg'}); transition: transform 0.2s ease; display: block;">▶</span>
				</button>`;
			},
			cellStyle: { padding: '2px', display: 'flex', alignItems: 'center', justifyContent: 'center' }
		},
		{
			field: 'name',
			headerName: 'Employee',
			width: 200,
			pinned: 'left',
			cellRenderer: AvatarRenderer,
			cellRendererParams: {
				nameField: 'name',
				emailField: 'email',
				showName: true,
				showEmail: true,
				size: 36
			}
		},
		{
			field: 'country',
			headerName: 'Country',
			width: 130,
			cellRenderer: IconRenderer,
			cellRendererParams: {
				type: 'flag',
				showLabel: true,
				labelField: 'country',
				size: 16 // Reduced from 20 to fit better
			}
		},
		{
			field: 'department',
			headerName: 'Department',
			width: 130,
			filter: 'agSetColumnFilter',
			floatingFilter: true,
			filterParams: {
				values: ['Engineering', 'Marketing', 'Sales', 'Design', 'Finance', 'HR'],
				buttons: ['apply', 'reset'],
				suppressSelectAll: false,
				suppressMiniFilter: false
			},
			cellRenderer: BadgeRenderer,
			cellRendererParams: {
				variant: 'soft',
				colorMap: {
					'Engineering': 'primary',
					'Marketing': 'success',
					'Sales': 'warning',
					'Design': 'info',
					'Finance': 'primary',
					'HR': 'neutral'
				}
			}
		},
		{
			field: 'status',
			headerName: 'Status',
			width: 110,
			filter: 'agSetColumnFilter',
			floatingFilter: true,
			filterParams: {
				values: ['active', 'inactive', 'pending'],
				buttons: ['apply', 'reset'],
				suppressSelectAll: false,
				suppressMiniFilter: false
			},
			cellRenderer: BadgeRenderer,
			cellRendererParams: {
				colorMap: {
					'active': 'success',
					'inactive': 'error',
					'pending': 'warning'
				}
			}
		},
		{
			field: 'progress',
			headerName: 'Progress',
			width: 160,
			cellRenderer: ProgressRenderer,
			cellRendererParams: {
				type: 'bar',
				showValue: true,
				height: 8,
				colorThresholds: [
					{ value: 40, color: '#EF4444' },
					{ value: 70, color: '#F59E0B' },
					{ value: 100, color: '#10B981' }
				]
			}
		},
		{
			field: 'rating',
			headerName: 'Rating',
			width: 130,
			cellRenderer: RatingRenderer,
			cellRendererParams: {
				maxStars: 5,
				color: '#D97706',
				size: 14, // Reduced from 16 to fit better
				showValue: true
			}
		},
		{
			field: 'salary',
			headerName: 'Salary',
			width: 120,
			cellRenderer: CurrencyRenderer,
			cellRendererParams: {
				currency: 'USD',
				colorPositive: false,
				colorNegative: false
			}
		},
		{
			field: 'joinDate',
			headerName: 'Join Date',
			width: 130,
			cellRenderer: DateRenderer,
			cellRendererParams: {
				format: 'MMM dd, yyyy'
			}
		},
		{
			field: 'isManager',
			headerName: 'Manager',
			width: 90,
			cellRenderer: CheckboxRenderer
		},
		{
			field: 'linkedin',
			headerName: 'LinkedIn',
			width: 100,
			cellRenderer: LinkRenderer,
			cellRendererParams: {
				label: 'Profile',
				target: '_blank',
				showIcon: true
			}
		},
		createActionsColumnJS({
			buttons: [
				{
					icon: 'view',
					tooltip: 'View Details',
					onClick: (data: any) => alert(`Viewing: ${data.name}`)
				},
				{
					icon: 'edit',
					tooltip: 'Edit',
					onClick: (data: any) => alert(`Editing: ${data.name}`)
				},
				{
					icon: 'delete',
					tooltip: 'Delete',
					variant: 'danger',
					confirm: true,
					confirmMessage: 'Are you sure you want to delete this employee?',
					onClick: (data: any) => alert(`Deleting: ${data.name}`)
				}
			]
		})
	];

	// Custom context menu items
	const contextMenuItems = [
		{
			id: 'viewDetails',
			label: 'View Details',
			icon: '👁️',
			action: (params: any) => alert(`Viewing: ${params.rowData?.name}`)
		},
		{
			id: 'sendEmail',
			label: 'Send Email',
			icon: '✉️',
			action: (params: any) => {
				if (params.rowData?.email) {
					window.location.href = `mailto:${params.rowData.email}`;
				}
			}
		},
		{ id: 'sep1', label: '', separator: true }
	];

	// Grid options
	const defaultColDef: ColDef = {
		sortable: true,
		filter: true,
		resizable: true,
		minWidth: 80,
		editable: false, // Default to non-editable, enable per column
		wrapText: true, // Enable text wrapping
		autoHeight: false, // Fixed row height for performance
		cellStyle: { 'line-height': '20px', 'padding': '8px 6px' }, // Better alignment
		floatingFilter: false // Disable by default, enable per column
	};

	// Enable/disable inline editing mode
	let inlineEditingEnabled: boolean = false;

	function toggleInlineEditing() {
		inlineEditingEnabled = !inlineEditingEnabled;
		if (gridApi) {
			// Update column definitions to make them editable
			const updatedColumnDefs = columnDefs.map(col => {
				const field = col.field;
				// Only make text/number fields editable (not badges, avatars, etc.)
				if (field && ['name', 'email', 'salary', 'joinDate'].includes(field)) {
					return { ...col, editable: inlineEditingEnabled };
				}
				return col;
			});

			// Apply updated column definitions
			gridApi.setGridOption('columnDefs', updatedColumnDefs);
		}
	}

	// Event handlers
	function onGridReady(params: GridReadyEvent) {
		gridApi = params.api;
	}

	function onDetailGridReady(params: GridReadyEvent) {
		detailGridApi = params.api;
	}

	function onSelectionChanged() {
		if (gridApi) {
			selectedRows = gridApi.getSelectedRows();
		}
	}

	function onRowClicked(event: RowClickedEvent) {
		// Check if clicked on expand button
		const target = event.event?.target as HTMLElement | null;

		// Check if target or any parent is the expand button
		let expandButton: HTMLElement | null = null;
		if (target) {
			expandButton = target.closest('.expand-button') ||
			               (target.classList.contains('expand-button') ? target : null);
		}

		if (expandButton) {
			event.event?.stopPropagation();
			const rowId = expandButton.getAttribute('data-row-id');
			const data = event.data;

			console.log('Expand clicked:', { rowId, hasData: !!data, hasTasks: !!data?.tasks, tasksLength: data?.tasks?.length });

			if (data?.tasks?.length > 0 && data.id === rowId) {
				if (expandedRowId === data.id) {
					expandedRowId = null;
					console.log('Collapsed row:', data.id);
				} else {
					expandedRowId = data.id;
					console.log('Expanded row:', data.id);
				}
				// Refresh cells to update expand icon rotation
				gridApi?.refreshCells({ columns: ['__expand'], force: true });
			}
		}
	}

	function handleQuickFilter(event: CustomEvent) {
		quickFilterText = event.detail.text;
		if (gridApi) {
			gridApi.setGridOption('quickFilterText', quickFilterText);
		}
	}

	function handlePageChange(event: CustomEvent) {
		currentPage = event.detail.page;
		// Client-side pagination
	}

	function handlePageSizeChange(event: CustomEvent) {
		pageSize = event.detail.pageSize;
		currentPage = 1;
	}

	function toggleDarkMode() {
		isDarkMode = !isDarkMode;
		document.body.classList.toggle('dark', isDarkMode);
	}

	function exportToCsv() {
		if (gridApi) {
			gridApi.exportDataAsCsv({
				fileName: 'employees.csv'
			});
		}
	}

	async function handleExportExcel() {
		if (!gridApi) return;

		try {
			await exportToExcel(gridApi, {
				fileName: 'employees.xlsx',
				sheetName: 'Employees',
				includeHeaders: true,
				autoWidth: true,
				styleHeaders: true,
				headerBgColor: '#D97706', // Claude orange
				headerFontColor: '#FFFFFF',
				includeFilters: true
			});
		} catch (error) {
			alert('Excel export failed: ' + error);
		}
	}

	// Computed values
	$: totalRows = employeeData.length;
	$: totalPages = Math.ceil(totalRows / pageSize);
	$: paginatedData = employeeData.slice((currentPage - 1) * pageSize, currentPage * pageSize);
	$: expandedRowData = expandedRowId ? employeeData.find(e => e.id === expandedRowId) : null;
	$: detailData = expandedRowData?.tasks || [];
	$: themeClass = isDarkMode ? 'ag-theme-quartz-dark' : 'ag-theme-quartz';
</script>

<svelte:head>
	<title>AG Grid Demo - Enterprise Features</title>
</svelte:head>

<div class="demo-page" class:dark={isDarkMode}>
	<header class="demo-header">
		<div class="header-left">
			<h1>AG Grid Community - Enterprise-like Features</h1>
			<p class="subtitle">Custom components simulating AG Grid Enterprise ($1,895/dev) for free!</p>
		</div>
		<div class="header-actions">
			<button class="btn btn-secondary" on:click={toggleDarkMode}>
				{isDarkMode ? '☀️ Light' : '🌙 Dark'}
			</button>
			<button
				class="btn {inlineEditingEnabled ? 'btn-primary' : 'btn-secondary'}"
				on:click={toggleInlineEditing}
				title="Toggle inline editing mode"
			>
				{inlineEditingEnabled ? '✏️ Editing' : '✏️ Edit Mode'}
			</button>
			<button class="btn btn-secondary" on:click={() => showColumnsPanel = !showColumnsPanel}>
				📊 Columns
			</button>
			<button class="btn btn-primary" on:click={exportToCsv}>
				⬇️ CSV
			</button>
			<button class="btn btn-primary" on:click={handleExportExcel}>
				📊 Excel
			</button>
		</div>
	</header>

	<div class="demo-toolbar">
		{#if gridApi}
			<QuickFilter
				{gridApi}
				placeholder="Search employees..."
				debounceMs={300}
				showClear={true}
				on:filter={handleQuickFilter}
			/>
		{:else}
			<div class="filter-placeholder">Loading search...</div>
		{/if}

		<div class="toolbar-info">
			<span class="selected-count">
				{selectedRows.length} of {totalRows} selected
			</span>
		</div>
	</div>

	<div class="demo-content">
		<div class="grid-container">
			{#if showColumnsPanel}
				<aside class="columns-panel-container">
					<ColumnsPanel
						{gridApi}
						showSearch={true}
						showSelectAll={true}
						showPinning={true}
						showReorder={true}
					/>
				</aside>
			{/if}

			<div class="grid-wrapper">
				<!-- Master Grid -->
				<div class="master-grid {themeClass} webui-grid-theme" style="height: {expandedRowId ? '60%' : '100%'};">
					<WebUIGrid
						gridId="grid-demo-master"
						rowData={paginatedData}
						{columnDefs}
						rowSelection="multiple"
						rowHeight={42}
						height="100%"
						gridOptions={{
							defaultColDef,
							suppressRowClickSelection: true,
							animateRows: true,
							getRowId: (params) => params.data.id,
							allowContextMenuWithControlKey: true, // Enable context menu
							preventDefaultOnContextMenu: false, // Allow custom context menu
							onCellClicked: (event) => {
								// Additional logging
								console.log('Cell clicked:', event);
							}
						}}
						on:gridReady={onGridReady}
						on:selectionChanged={onSelectionChanged}
						on:rowClicked={onRowClicked}
					/>
				</div>

				<!-- Detail Panel (Master-Detail simulation) -->
				{#if expandedRowId && expandedRowData}
					<div class="detail-panel">
						<div class="detail-header">
							<h3>Tasks for {expandedRowData.name}</h3>
							<button class="close-btn" on:click={() => expandedRowId = null}>✕</button>
						</div>
						<div class="detail-grid {themeClass} webui-grid-theme">
							<WebUIGrid
								gridId="grid-demo-detail"
								rowData={detailData}
								columnDefs={taskColumns}
								height="200px"
								gridOptions={{
									defaultColDef: { sortable: true, resizable: true },
									domLayout: 'autoHeight'
								}}
								on:gridReady={onDetailGridReady}
							/>
						</div>
					</div>
				{/if}
			</div>
		</div>
	</div>

	<div class="demo-footer">
		{#if gridApi}
			<StatusBar
				{gridApi}
				showRowCount={true}
				showSelectionCount={true}
				showFilteredCount={true}
			/>

			<Pagination
				{gridApi}
				pageSizeOptions={[5, 10, 20, 50]}
				defaultPageSize={pageSize}
				showRowCount={true}
				showPageSizeSelector={true}
				on:pageChange={handlePageChange}
				on:pageSizeChange={handlePageSizeChange}
			/>
		{:else}
			<div class="footer-placeholder">Loading grid controls...</div>
		{/if}
	</div>

	{#if gridApi}
		<ContextMenu
			{gridApi}
			items={contextMenuItems}
			defaultItems={true}
		/>
	{/if}

	<!-- Feature Highlights -->
	<div class="feature-section">
		<div class="feature-header">
			<h2>✨ Implemented Enterprise-like Features</h2>
			<a
				href="/docs/AG_GRID_COMMUNITY_ENTERPRISE_FEATURES_GUIDE.md"
				target="_blank"
				class="dev-guide-link"
			>
				📖 Developer Guide
			</a>
		</div>
		<p class="feature-description">
			All features below are implemented using <strong>AG Grid Community (free)</strong> with custom components.
			No Enterprise license required ($1,895/dev saved)!
		</p>
		<div class="feature-grid">
			<div class="feature-card">
				<span class="feature-icon">👤</span>
				<h3>Avatar Renderer</h3>
				<p>Profile photos with initials fallback, colored backgrounds</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">🏷️</span>
				<h3>Badge Renderer</h3>
				<p>Status badges with filled, outlined, and soft variants</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📊</span>
				<h3>Progress Renderer</h3>
				<p>Progress bars, sparklines, and circle progress indicators</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">⭐</span>
				<h3>Rating Renderer</h3>
				<p>Star ratings with half-star support and custom colors</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">🏴</span>
				<h3>Icon/Flag Renderer</h3>
				<p>Country flags from ISO codes, emoji support</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">💰</span>
				<h3>Currency Renderer</h3>
				<p>Formatted currency with localization and symbols</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📅</span>
				<h3>Date Renderer</h3>
				<p>Flexible date formatting with relative dates</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">🔍</span>
				<h3>Quick Filter</h3>
				<p>Search all columns with debounce</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📋</span>
				<h3>Context Menu</h3>
				<p>Right-click menu with submenus and shortcuts</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📑</span>
				<h3>Columns Panel</h3>
				<p>Show/hide columns, pinning, reorder</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📄</span>
				<h3>Master-Detail</h3>
				<p>Expandable rows with nested grids</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">🎨</span>
				<h3>Custom Theme</h3>
				<p>AG Grid Enterprise style with Claude colors</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">🔽</span>
				<h3>Set Filter</h3>
				<p>Multi-select filter with search (click filter icon on Department/Status)</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">📊</span>
				<h3>Excel Export</h3>
				<p>Export to .xlsx with styling, auto-width, and filters</p>
			</div>
			<div class="feature-card">
				<span class="feature-icon">✏️</span>
				<h3>Inline Editing</h3>
				<p>Toggle edit mode to modify cells directly in the grid</p>
			</div>
		</div>
	</div>
</div>

<style>
	.demo-page {
		display: flex;
		flex-direction: column;
		min-height: 100vh;
		background: #F9FAFB;
		color: #111827;
	}

	.demo-page.dark {
		background: #111827;
		color: #F3F4F6;
	}

	.demo-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 24px;
		background: white;
		border-bottom: 1px solid #E5E7EB;
	}

	.demo-page.dark .demo-header {
		background: #1F2937;
		border-bottom-color: #374151;
	}

	.header-left h1 {
		margin: 0;
		font-size: 20px;
		font-weight: 600;
		color: #111827;
	}

	.demo-page.dark .header-left h1 {
		color: #F3F4F6;
	}

	.subtitle {
		margin: 4px 0 0;
		font-size: 13px;
		color: #6B7280;
	}

	.header-actions {
		display: flex;
		gap: 8px;
	}

	.btn {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		padding: 8px 16px;
		border: none;
		border-radius: 6px;
		font-size: 13px;
		font-weight: 500;
		cursor: pointer;
		transition: all 0.15s ease;
	}

	.btn-primary {
		background: #D97706;
		color: white;
	}

	.btn-primary:hover {
		background: #B45309;
	}

	.btn-secondary {
		background: #E5E7EB;
		color: #374151;
	}

	.btn-secondary:hover {
		background: #D1D5DB;
	}

	.demo-page.dark .btn-secondary {
		background: #374151;
		color: #E5E7EB;
	}

	.demo-page.dark .btn-secondary:hover {
		background: #4B5563;
	}

	.demo-toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 12px 24px;
		background: white;
		border-bottom: 1px solid #E5E7EB;
	}

	.demo-page.dark .demo-toolbar {
		background: #1F2937;
		border-bottom-color: #374151;
	}

	.toolbar-info {
		font-size: 13px;
		color: #6B7280;
	}

	.selected-count {
		padding: 4px 12px;
		background: #F3F4F6;
		border-radius: 12px;
	}

	.demo-page.dark .selected-count {
		background: #374151;
	}

	.filter-placeholder, .footer-placeholder {
		padding: 8px 12px;
		color: #9CA3AF;
		font-size: 13px;
	}

	.demo-content {
		flex: 1;
		overflow: hidden;
		padding: 16px 24px;
	}

	.grid-container {
		display: flex;
		height: 500px;
		gap: 16px;
	}

	.columns-panel-container {
		width: 260px;
		flex-shrink: 0;
	}

	.grid-wrapper {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		background: white;
		border-radius: 8px;
		overflow: hidden;
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
	}

	.demo-page.dark .grid-wrapper {
		background: #1F2937;
	}

	.master-grid {
		flex: 1;
		min-height: 200px;
		transition: height 0.3s ease;
	}

	.detail-panel {
		border-top: 2px solid #D97706;
		background: #FFFBEB;
	}

	.demo-page.dark .detail-panel {
		background: #78350F;
		border-top-color: #F59E0B;
	}

	.detail-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 8px 16px;
		background: #FEF3C7;
		border-bottom: 1px solid #FDE68A;
	}

	.demo-page.dark .detail-header {
		background: #92400E;
		border-bottom-color: #D97706;
	}

	.detail-header h3 {
		margin: 0;
		font-size: 14px;
		font-weight: 600;
		color: #92400E;
	}

	.demo-page.dark .detail-header h3 {
		color: #FEF3C7;
	}

	.close-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 24px;
		height: 24px;
		border: none;
		background: transparent;
		color: #92400E;
		font-size: 14px;
		cursor: pointer;
		border-radius: 4px;
	}

	.close-btn:hover {
		background: rgba(0, 0, 0, 0.1);
	}

	.demo-page.dark .close-btn {
		color: #FEF3C7;
	}

	.detail-grid {
		padding: 8px;
	}

	.demo-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 12px 24px;
		background: white;
		border-top: 1px solid #E5E7EB;
	}

	.demo-page.dark .demo-footer {
		background: #1F2937;
		border-top-color: #374151;
	}

	/* Expand button */
	:global(.expand-button:hover) {
		background: #F3F4F6 !important;
	}

	:global(.demo-page.dark .expand-button:hover) {
		background: #374151 !important;
	}

	/* Force emoji/icon size in AG Grid cells */
	:global(.ag-cell) {
		font-size: inherit !important;
	}

	:global(.ag-cell span) {
		font-size: inherit !important;
		line-height: inherit !important;
	}

	/* Feature Section */
	.feature-section {
		padding: 24px;
		background: white;
		border-top: 1px solid #E5E7EB;
	}

	.demo-page.dark .feature-section {
		background: #1F2937;
		border-top-color: #374151;
	}

	.feature-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 12px;
	}

	.feature-section h2 {
		margin: 0;
		font-size: 18px;
		font-weight: 600;
	}

	.dev-guide-link {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		padding: 8px 16px;
		background: #D97706;
		color: white;
		text-decoration: none;
		border-radius: 6px;
		font-size: 13px;
		font-weight: 500;
		transition: background 0.15s ease;
	}

	.dev-guide-link:hover {
		background: #B45309;
	}

	.feature-description {
		margin: 0 0 20px;
		font-size: 14px;
		color: #6B7280;
	}

	.demo-page.dark .feature-description {
		color: #9CA3AF;
	}

	.feature-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: 16px;
	}

	.feature-card {
		padding: 16px;
		background: #F9FAFB;
		border-radius: 8px;
		border: 1px solid #E5E7EB;
		transition: all 0.15s ease;
	}

	.feature-card:hover {
		border-color: #D97706;
		box-shadow: 0 2px 8px rgba(217, 119, 6, 0.15);
	}

	.demo-page.dark .feature-card {
		background: #374151;
		border-color: #4B5563;
	}

	.demo-page.dark .feature-card:hover {
		border-color: #F59E0B;
	}

	.feature-icon {
		font-size: 24px;
		display: block;
		margin-bottom: 8px;
	}

	.feature-card h3 {
		margin: 0 0 4px;
		font-size: 14px;
		font-weight: 600;
	}

	.feature-card p {
		margin: 0;
		font-size: 12px;
		color: #6B7280;
	}
</style>
