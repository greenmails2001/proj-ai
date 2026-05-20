<script lang="ts">
	/**
	 * OracleConnectionManager - Oracle ERP Connection Manager with Tree Grid
	 *
	 * Features:
	 * - AG Grid tree hierarchy (connections → schemas → tools)
	 * - Collapse/expand support
	 * - Full CRUD operations
	 * - Follows Open WebUI theme standards
	 *
	 * @author HBC AI Team
	 * @version 2.0.0
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';

	// Use Open WebUI backend proxy to avoid CORS/network issues
	const LANGGRAPH_API = '/api/langgraph';

	// Get user token for authenticated requests
	const i18n = getContext('i18n');
	let token = localStorage.getItem('token') || '';

	// State
	let connections: any[] = [];
	let treeData: any[] = [];
	let loading = true;
	let testingId: number | null = null;
	let scanningId: number | null = null;
	let showAddModal = false;
	let showEditModal = false;
	let selectedConnection: any = null;
	let treeGridRef: WebUITreeGrid;

	// Dashboard stats
	let dashboard = {
		connections: { total: 0, active: 0, online: 0, offline: 0, error: 0 },
		tools: { total: 0, active: 0, inactive: 0, by_connection: {}, by_type: {} }
	};

	// Column definitions for tree grid
	const columnDefs = [
		{
			field: 'name',
			headerName: 'Tên / Thông tin',
			flex: 2,
			minWidth: 250
		},
		{
			field: 'type',
			headerName: 'Loại',
			width: 140,
			cellRenderer: (params: any) => {
				const type = params.value;
				const rowId = params.data?.id || '';

				// Inline type config
				const types: Record<string, { label: string; bg: string; text: string }> = {
					connection: { label: 'Connection', bg: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200', text: 'text-blue-600 dark:text-blue-400' },
					schema: { label: 'Schema', bg: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200', text: 'text-purple-600 dark:text-purple-400' },
					tool: { label: 'Tool', bg: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200', text: 'text-green-600 dark:text-green-400' },
					info: { label: 'Info', bg: 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300', text: 'text-gray-500 dark:text-gray-400' }
				};

				const current = types[type] || types.info;

				// Type colors map for inline styles
				const typeColors: Record<string, string> = {
					connection: '#2563eb',
					schema: '#9333ea',
					tool: '#16a34a',
					info: '#6b7280'
				};

				// Build dropdown list HTML with inline styles (Tailwind may not compile JS strings)
				let listHtml = '';
				for (const [key, cfg] of Object.entries(types)) {
					const isCurrent = key === type;
					const color = typeColors[key] || '#6b7280';
					const fontWeight = isCurrent ? 'font-weight:600;' : '';
					listHtml += `<div class="dropdown-option" data-value="${key}" data-disabled="true" style="padding:4px 8px;font-size:11px;color:${color};${fontWeight}cursor:default;">${cfg.label}${isCurrent ? ' ✓' : ''}</div>`;
				}

				return `<div class="cell-dropdown" data-field="type" data-row-id="${rowId}" data-editable="false" style="position:relative;display:inline-block;">
					<button type="button" class="dropdown-trigger" style="all:unset;display:inline-flex;align-items:center;gap:4px;padding:2px 6px;font-size:11px;cursor:pointer;color:${typeColors[type] || '#6b7280'};font-weight:500;">
						<span>${current.label}</span>
						<span style="font-size:10px;opacity:0.5;">▼</span>
					</button>
				</div>`;
			}
		},
		{
			field: 'status',
			headerName: 'Trạng thái',
			width: 150,
			cellRenderer: (params: any) => {
				const status = params.value;
				const rowId = params.data?.id || '';
				const rowType = params.data?.type;

				if (!status) return '<span class="text-gray-400 text-xs">-</span>';

				// Connection statuses
				const connStatus: Record<string, { label: string; bg: string; text: string }> = {
					online: { label: 'Online', bg: 'bg-green-500 text-white', text: 'text-green-600 dark:text-green-400' },
					offline: { label: 'Offline', bg: 'bg-gray-500 text-white', text: 'text-gray-500 dark:text-gray-400' },
					error: { label: 'Error', bg: 'bg-red-500 text-white', text: 'text-red-600 dark:text-red-400' }
				};

				// Item statuses (schema/tool)
				const itemStatus: Record<string, { label: string; bg: string; text: string }> = {
					active: { label: 'Active', bg: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200', text: 'text-green-600 dark:text-green-400' },
					inactive: { label: 'Inactive', bg: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300', text: 'text-gray-500 dark:text-gray-400' }
				};

				// Status color map - text colors for transparent background
				const statusColors: Record<string, { bg: string; text: string }> = {
					online: { bg: '#22c55e', text: '#16a34a' },
					offline: { bg: '#6b7280', text: '#6b7280' },
					error: { bg: '#ef4444', text: '#dc2626' },
					active: { bg: '#dcfce7', text: '#16a34a' },
					inactive: { bg: '#f3f4f6', text: '#6b7280' }
				};

				const statusMap = rowType === 'connection' ? connStatus : itemStatus;
				const current = statusMap[status] || { label: status, bg: 'bg-gray-100 text-gray-600', text: 'text-gray-500' };
				const currentColors = statusColors[status] || { bg: '#f3f4f6', text: '#6b7280' };
				const isEditable = rowType === 'connection' || rowType === 'schema' || rowType === 'tool';

				// Build dropdown list HTML with inline styles
				let listHtml = '';
				for (const [key, cfg] of Object.entries(statusMap)) {
					const isCurrent = key === status;
					const colors = statusColors[key] || { bg: '#f3f4f6', text: '#6b7280' };
					const disabled = !isEditable || isCurrent ? 'data-disabled="true"' : '';
					const cursorStyle = isEditable && !isCurrent ? 'cursor:pointer;' : 'cursor:default;';
					const fontWeight = isCurrent ? 'font-weight:600;' : '';
					const hoverBg = isEditable && !isCurrent ? 'onmouseover="this.style.background=\'#f3f4f6\'" onmouseout="this.style.background=\'transparent\'"' : '';
					listHtml += `<div class="dropdown-option" data-value="${key}" ${disabled} style="padding:4px 8px;font-size:11px;color:${colors.text.startsWith('#') ? colors.text : statusColors[key]?.text || '#6b7280'};${fontWeight}${cursorStyle}" ${hoverBg}>${cfg.label}${isCurrent ? ' ✓' : ''}</div>`;
				}

				return `<div class="cell-dropdown" data-field="status" data-row-id="${rowId}" data-editable="${isEditable}" style="position:relative;display:inline-block;">
					<button type="button" class="dropdown-trigger" style="all:unset;display:inline-flex;align-items:center;gap:4px;padding:2px 6px;font-size:11px;cursor:pointer;color:${statusColors[status]?.text || '#6b7280'};font-weight:500;">
						<span>${current.label}</span>
						<span style="font-size:10px;opacity:0.5;">▼</span>
					</button>
				</div>`;
			}
		},
		{
			field: 'info',
			headerName: 'Chi tiết',
			flex: 1,
			minWidth: 200,
			cellRenderer: (params: any) => {
				const value = params.value;
				if (!value) return '<span class="text-gray-400">-</span>';
				return `<span class="text-xs text-gray-600 dark:text-gray-400">${value}</span>`;
			}
		},
		{
			field: 'actions',
			headerName: 'Thao tác',
			width: 280,
			sortable: false,
			filter: false,
			cellRenderer: (params: any) => {
				const data = params.data;
				if (data?.type !== 'connection') return '';

				const connId = data.conn_id;
				const isActive = data.is_active;
				const isDefault = data.is_default;

				return `
					<div class="flex gap-1 items-center justify-start h-full" style="display:flex;align-items:center;height:100%;">
						<button class="action-btn test-btn px-2 py-1 text-xs bg-green-100 text-green-700 rounded hover:bg-green-200 dark:bg-green-900 dark:text-green-200" data-action="test" data-id="${connId}">
							🔌 Test
						</button>
						<button class="action-btn scan-btn px-2 py-1 text-xs bg-purple-100 text-purple-700 rounded hover:bg-purple-200 dark:bg-purple-900 dark:text-purple-200 ${!isActive ? 'opacity-50 cursor-not-allowed' : ''}" data-action="scan" data-id="${connId}" ${!isActive ? 'disabled' : ''}>
							🔍 Scan
						</button>
						<button class="action-btn toggle-btn px-2 py-1 text-xs rounded ${isActive ? 'bg-yellow-100 text-yellow-700 hover:bg-yellow-200 dark:bg-yellow-900 dark:text-yellow-200' : 'bg-green-100 text-green-700 hover:bg-green-200 dark:bg-green-900 dark:text-green-200'}" data-action="toggle" data-id="${connId}" data-active="${isActive}">
							${isActive ? '⏸️' : '▶️'}
						</button>
						${!isDefault && isActive ? `
							<button class="action-btn default-btn px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded hover:bg-blue-200 dark:bg-blue-900 dark:text-blue-200" data-action="default" data-id="${connId}">
								⭐
							</button>
						` : ''}
						<button class="action-btn edit-btn px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200 dark:bg-gray-700 dark:text-gray-200" data-action="edit" data-id="${connId}">
							✏️
						</button>
						<button class="action-btn delete-btn px-2 py-1 text-xs bg-red-100 text-red-700 rounded hover:bg-red-200 dark:bg-red-900 dark:text-red-200" data-action="delete" data-id="${connId}" data-name="${data.name}">
							🗑️
						</button>
					</div>
				`;
			}
		}
	];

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

	let containerEl: HTMLElement;
	let floatingDropdown: HTMLDivElement | null = null;
	let currentTrigger: HTMLElement | null = null; // Track which trigger opened the dropdown

	onMount(async () => {
		await loadData();

		// Setup action button and dropdown click handlers on container (not document)
		// This ensures proper event capture within AG Grid cells
		setTimeout(() => {
			if (containerEl) {
				containerEl.addEventListener('click', handleGlobalClick, true); // Use capture phase
				console.log('[onMount] Container click handler attached');
			}
		}, 100);

		// Also attach to document for clicks outside dropdowns
		document.addEventListener('click', handleOutsideClick);

		// Close dropdown on scroll or resize
		window.addEventListener('scroll', closeFloatingDropdown, true);
		window.addEventListener('resize', closeFloatingDropdown);

		return () => {
			if (containerEl) {
				containerEl.removeEventListener('click', handleGlobalClick, true);
			}
			document.removeEventListener('click', handleOutsideClick);
			window.removeEventListener('scroll', closeFloatingDropdown, true);
			window.removeEventListener('resize', closeFloatingDropdown);
			// Cleanup floating dropdown
			if (floatingDropdown && floatingDropdown.parentNode) {
				floatingDropdown.parentNode.removeChild(floatingDropdown);
			}
		};
	});

	function handleOutsideClick(e: MouseEvent) {
		const target = e.target as HTMLElement;
		// If clicking outside any dropdown and floating dropdown, close all
		if (!target.closest('.cell-dropdown') && !target.closest('.floating-dropdown')) {
			closeFloatingDropdown();
		}
	}

	// Close floating dropdown
	function closeFloatingDropdown() {
		if (floatingDropdown && floatingDropdown.parentNode) {
			floatingDropdown.parentNode.removeChild(floatingDropdown);
			floatingDropdown = null;
		}
		currentTrigger = null;
	}

	// Create floating dropdown portal
	function showFloatingDropdown(trigger: HTMLElement, options: Array<{key: string; label: string; color: string; disabled: boolean; current: boolean}>, field: string, rowId: string) {
		// Close existing
		closeFloatingDropdown();

		// Track the trigger for toggle behavior
		currentTrigger = trigger;

		const rect = trigger.getBoundingClientRect();

		// Detect dark mode
		const isDarkMode = document.documentElement.classList.contains('dark');
		const bgColor = isDarkMode ? '#1f2937' : '#ffffff';
		const borderColor = isDarkMode ? '#374151' : '#d1d5db';
		const hoverBgColor = isDarkMode ? '#374151' : '#f3f4f6';

		// Create dropdown element - use individual style properties for reliability
		floatingDropdown = document.createElement('div');
		floatingDropdown.className = 'floating-dropdown';
		floatingDropdown.id = 'oracle-floating-dropdown-' + Date.now();
		floatingDropdown.dataset.darkMode = isDarkMode ? 'true' : 'false';

		// Set styles individually - use 'all: initial' to reset inherited styles
		const ddStyle = floatingDropdown.style;
		ddStyle.setProperty('all', 'initial', 'important'); // Reset all inherited styles
		ddStyle.setProperty('display', 'block', 'important');
		ddStyle.setProperty('position', 'fixed', 'important');
		ddStyle.setProperty('top', `${rect.bottom + 4}px`, 'important');
		ddStyle.setProperty('left', `${rect.left}px`, 'important');
		ddStyle.setProperty('z-index', '999999', 'important');
		ddStyle.setProperty('min-width', '130px', 'important');
		ddStyle.setProperty('background-color', bgColor, 'important');
		ddStyle.setProperty('background', bgColor, 'important');
		ddStyle.setProperty('border', `1px solid ${borderColor}`, 'important');
		ddStyle.setProperty('border-radius', '6px', 'important');
		ddStyle.setProperty('box-shadow', `0 4px 16px rgba(0, 0, 0, ${isDarkMode ? '0.4' : '0.2'})`, 'important');
		ddStyle.setProperty('padding', '4px 0', 'important');
		ddStyle.setProperty('font-family', '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', 'important');
		ddStyle.setProperty('font-size', '11px', 'important');
		ddStyle.setProperty('color', isDarkMode ? '#e5e7eb' : '#374151', 'important');

		// Add options
		options.forEach(opt => {
			const item = document.createElement('div');
			item.className = 'floating-dropdown-item';
			item.dataset.value = opt.key;
			item.dataset.field = field;
			item.dataset.rowId = rowId;

			// Set item styles individually - reset inherited styles first
			const itemStyle = item.style;
			itemStyle.setProperty('all', 'initial', 'important'); // Reset inherited
			itemStyle.setProperty('display', 'block', 'important');
			itemStyle.setProperty('padding', '6px 12px', 'important');
			itemStyle.setProperty('font-size', '11px', 'important');
			itemStyle.setProperty('font-family', '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', 'important');
			itemStyle.setProperty('color', opt.color, 'important');
			itemStyle.setProperty('cursor', opt.disabled ? 'default' : 'pointer', 'important');
			itemStyle.setProperty('font-weight', opt.current ? '600' : '400', 'important');
			itemStyle.setProperty('background-color', 'transparent', 'important');
			itemStyle.setProperty('background', 'transparent', 'important');
			itemStyle.setProperty('transition', 'background-color 0.1s', 'important');
			itemStyle.setProperty('white-space', 'nowrap', 'important');

			item.textContent = opt.label + (opt.current ? ' ✓' : '');

			if (!opt.disabled) {
				item.addEventListener('mouseenter', () => {
					item.style.setProperty('background-color', hoverBgColor, 'important');
					item.style.setProperty('background', hoverBgColor, 'important');
				});
				item.addEventListener('mouseleave', () => {
					item.style.setProperty('background-color', 'transparent', 'important');
					item.style.setProperty('background', 'transparent', 'important');
				});
				item.addEventListener('click', (e) => {
					e.stopPropagation();
					handleDropdownChange(field, rowId, opt.key);
					closeFloatingDropdown();
				});
			}

			floatingDropdown!.appendChild(item);
		});

		document.body.appendChild(floatingDropdown);
		console.log('[Dropdown] Floating dropdown created at:', rect.bottom + 4, rect.left, 'isDarkMode:', isDarkMode, 'bgColor:', bgColor);
	}

	function handleGlobalClick(e: MouseEvent) {
		const target = e.target as HTMLElement;

		// Handle dropdown trigger clicks (button or elements inside button)
		const dropdownTrigger = target.closest('.dropdown-trigger') as HTMLElement;
		if (dropdownTrigger) {
			console.log('[Dropdown] Found trigger button');
			e.stopPropagation();
			e.preventDefault();

			// If clicking on the same trigger that's already open, close it (toggle behavior)
			if (currentTrigger === dropdownTrigger && floatingDropdown) {
				console.log('[Dropdown] Toggle close - same trigger clicked');
				closeFloatingDropdown();
				return;
			}

			const dropdown = dropdownTrigger.closest('.cell-dropdown') as HTMLElement;
			if (!dropdown) {
				console.log('[Dropdown] ERROR: No .cell-dropdown parent found');
				return;
			}

			const field = dropdown.dataset.field;
			const rowId = dropdown.dataset.rowId;
			const isEditable = dropdown.dataset.editable === 'true';

			console.log('[Dropdown] Field:', field, 'RowId:', rowId, 'Editable:', isEditable);

			// Build options based on field type
			let options: Array<{key: string; label: string; color: string; disabled: boolean; current: boolean}> = [];

			if (field === 'type') {
				const currentType = dropdownTrigger.querySelector('span')?.textContent?.trim() || '';
				const typeColors: Record<string, string> = {
					connection: '#2563eb',
					schema: '#9333ea',
					tool: '#16a34a',
					info: '#6b7280'
				};
				options = [
					{ key: 'connection', label: 'Connection', color: typeColors.connection, disabled: true, current: currentType === 'Connection' },
					{ key: 'schema', label: 'Schema', color: typeColors.schema, disabled: true, current: currentType === 'Schema' },
					{ key: 'tool', label: 'Tool', color: typeColors.tool, disabled: true, current: currentType === 'Tool' },
					{ key: 'info', label: 'Info', color: typeColors.info, disabled: true, current: currentType === 'Info' }
				];
			} else if (field === 'status') {
				const currentStatus = dropdownTrigger.querySelector('span')?.textContent?.trim() || '';
				// Determine if connection or item status based on rowId
				const isConnection = rowId?.startsWith('conn-');

				if (isConnection) {
					options = [
						{ key: 'online', label: 'Online', color: '#16a34a', disabled: !isEditable || currentStatus === 'Online', current: currentStatus === 'Online' },
						{ key: 'offline', label: 'Offline', color: '#6b7280', disabled: !isEditable || currentStatus === 'Offline', current: currentStatus === 'Offline' },
						{ key: 'error', label: 'Error', color: '#dc2626', disabled: true, current: currentStatus === 'Error' }
					];
				} else {
					options = [
						{ key: 'active', label: 'Active', color: '#16a34a', disabled: !isEditable || currentStatus === 'Active', current: currentStatus === 'Active' },
						{ key: 'inactive', label: 'Inactive', color: '#6b7280', disabled: !isEditable || currentStatus === 'Inactive', current: currentStatus === 'Inactive' }
					];
				}
			}

			if (options.length > 0 && field && rowId) {
				showFloatingDropdown(dropdownTrigger, options, field, rowId);
			}
			return;
		}

		// Handle action button clicks
		const btn = target.closest('.action-btn') as HTMLElement;
		if (btn) {
			console.log('[Dropdown] Action button clicked:', btn.dataset.action);
			handleActionClick(btn);
			return;
		}

		// Close floating dropdown if clicking elsewhere
		closeFloatingDropdown();
	}

	function handleActionClick(btn: HTMLElement) {
		const action = btn.dataset.action;
		const id = parseInt(btn.dataset.id || '0');
		const name = btn.dataset.name;
		const isActive = btn.dataset.active === 'true';

		switch (action) {
			case 'test':
				testConnection(id);
				break;
			case 'scan':
				scanSchemas(id);
				break;
			case 'toggle':
				toggleConnection(id, !isActive);
				break;
			case 'default':
				setDefault(id);
				break;
			case 'edit':
				openEditModal(id);
				break;
			case 'delete':
				deleteConnection(id, name || '');
				break;
		}
	}

	async function handleDropdownChange(field: string, rowId: string, newValue: string) {
		// Find the item type from rowId
		const [itemType, ...idParts] = rowId.split('-');
		const itemId = idParts.join('-');

		console.log(`Dropdown change: ${field} = ${newValue} for ${rowId}`);

		// Handle status changes for different item types
		if (field === 'status') {
			if (itemType === 'conn') {
				const connId = parseInt(itemId);
				if (newValue === 'active' || newValue === 'online') {
					await toggleConnection(connId, true);
				} else if (newValue === 'inactive' || newValue === 'offline') {
					await toggleConnection(connId, false);
				}
			} else if (itemType === 'schema') {
				// TODO: Implement schema status toggle API
				toast.info(`Schema status change to ${newValue} - API not implemented yet`);
			} else if (itemType === 'tool') {
				// TODO: Implement tool status toggle API
				toast.info(`Tool status change to ${newValue} - API not implemented yet`);
			}
		} else if (field === 'type') {
			// Type changes are typically read-only (informational)
			toast.info(`Type field is read-only`);
		}
	}

	// Auth headers for API calls
	const getHeaders = () => ({
		'Content-Type': 'application/json',
		Authorization: `Bearer ${token}`
	});

	async function loadData() {
		loading = true;
		try {
			// Load dashboard, connections, and tools in parallel
			const [dashRes, connRes, toolsRes] = await Promise.all([
				fetch(`${LANGGRAPH_API}/admin/oracle/dashboard`, { headers: getHeaders() }),
				fetch(`${LANGGRAPH_API}/admin/oracle/connections`, { headers: getHeaders() }),
				fetch(`${LANGGRAPH_API}/admin/oracle/tools?active_only=false`, { headers: getHeaders() })
			]);

			if (dashRes.ok) {
				dashboard = await dashRes.json();
			}

			let allTools: any[] = [];
			if (toolsRes.ok) {
				const toolsData = await toolsRes.json();
				allTools = toolsData.tools || [];
			}

			if (connRes.ok) {
				const data = await connRes.json();
				connections = data.connections || [];

				// Load schemas for each connection
				const schemasPromises = connections.map(async (conn: any) => {
					try {
						const schemaRes = await fetch(
							`${LANGGRAPH_API}/admin/oracle/connections/${conn.id}/schemas?active_only=false`,
							{ headers: getHeaders() }
						);
						if (schemaRes.ok) {
							return { connId: conn.id, schemas: await schemaRes.json() };
						}
					} catch (e) {
						console.warn(`Failed to load schemas for connection ${conn.id}`);
					}
					return { connId: conn.id, schemas: [] };
				});

				const schemasResults = await Promise.all(schemasPromises);

				// Attach schemas to connections and tools to schemas
				const schemasMap = new Map(schemasResults.map(r => [r.connId, r.schemas]));

				// Track which tools have been matched
				const matchedToolIds = new Set<number>();

				// Build schema name to schema map for matching
				const allSchemaNames: Map<string, { connId: number; schema: any }> = new Map();
				for (const [connId, schemas] of schemasMap.entries()) {
					for (const schema of schemas as any[]) {
						const schemaName = (schema.schema_name || schema.name || '').toLowerCase();
						allSchemaNames.set(schemaName, { connId, schema });
					}
				}

				connections = connections.map((conn: any) => {
					const connSchemas = schemasMap.get(conn.id) || [];

					const schemasWithTools = connSchemas.map((schema: any) => {
						const schemaName = (schema.schema_name || schema.name || '').toLowerCase();
						// Match tools by schema_id OR by tool_name pattern
						const matchedTools = allTools.filter((t: any) => {
							// Direct match by schema_id
							if (t.schema_id === schema.id) {
								matchedToolIds.add(t.id);
								return true;
							}
							// Fallback: match by tool name pattern (mcp_query_SCHEMANAME_*)
							const toolName = (t.tool_name || '').toLowerCase();
							// Pattern: mcp_query_schemaname_tablename
							const isMatch =
								toolName.startsWith(`mcp_query_${schemaName}_`) ||
								toolName.includes(`_${schemaName}_`);
							if (isMatch) matchedToolIds.add(t.id);
							return isMatch;
						});
						return {
							...schema,
							tools: matchedTools
						};
					});

					// Unmatched tools for this connection - show at connection level
					const unmatchedTools = allTools.filter((t: any) => !matchedToolIds.has(t.id));
					if (unmatchedTools.length > 0 && conn.id === connections[0]?.id) {
						// Only add to first connection to avoid duplicates
						schemasWithTools.push({
							id: `unassigned-${conn.id}`,
							schema_name: '📦 Unassigned Tools',
							is_active: true,
							tools: unmatchedTools
						});
					}

					return {
						...conn,
						schemas: schemasWithTools
					};
				});

				buildTreeData();
			}
		} catch (err) {
			console.error('Load error:', err);
			toast.error('Không thể tải dữ liệu Oracle connections');
		}
		loading = false;
	}

	function buildTreeData() {
		// Build hierarchical tree data from connections
		// Structure: Connection → Schemas → Tools
		const tree: any[] = [];

		for (const conn of connections) {
			// Connection node (parent)
			const connNodeId = `conn-${conn.id}`;
			const schemas = conn.schemas || [];
			const totalTools = schemas.reduce((sum: number, s: any) => sum + (s.tools?.length || 0), 0);

			tree.push({
				id: connNodeId,
				parent_id: null,
				conn_id: conn.id,
				name: conn.name + (conn.is_default ? ' ⭐' : ''),
				type: 'connection',
				status: conn.health_status || 'unknown',
				info: `${conn.username}@${conn.host}:${conn.port}/${conn.service_name}`,
				is_active: conn.is_active,
				is_default: conn.is_default,
				schema_count: schemas.length || conn.schema_count || 0,
				tool_count: totalTools || conn.tool_count || 0,
				last_health_check: conn.last_health_check
			});

			// Schemas as children
			if (schemas.length > 0) {
				for (const schema of schemas) {
					const schemaNodeId = `schema-${conn.id}-${schema.id}`;
					const schemaTools = schema.tools || [];

					tree.push({
						id: schemaNodeId,
						parent_id: connNodeId,
						schema_id: schema.id,
						name: schema.schema_name || schema.name,
						type: 'schema',
						status: schema.is_active ? 'active' : 'inactive',
						info: `${schemaTools.length} tools, ${schema.table_count || 0} tables`,
						is_active: schema.is_active
					});

					// Tools under schema
					for (const tool of schemaTools) {
						tree.push({
							id: `tool-${tool.id}`,
							parent_id: schemaNodeId,
							tool_id: tool.id,
							name: tool.tool_name,
							type: 'tool',
							status: tool.is_active ? 'active' : 'inactive',
							info: tool.target_table ? `Table: ${tool.target_table}` : (tool.description || '-'),
							is_active: tool.is_active
						});
					}
				}
			} else if (conn.schema_count > 0 || conn.tool_count > 0) {
				// Show placeholder if we have counts but no schema details loaded
				tree.push({
					id: `info-${conn.id}`,
					parent_id: connNodeId,
					name: `📊 ${conn.schema_count || 0} schemas, 🔧 ${conn.tool_count || 0} tools`,
					type: 'info',
					status: null,
					info: 'Click "Scan" để load chi tiết'
				});
			}
		}

		treeData = tree;
	}

	async function testConnection(id: number) {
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

	async function scanSchemas(id: number) {
		scanningId = id;
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${id}/scan`, {
				method: 'POST',
				headers: getHeaders(),
				body: JSON.stringify({ connection_id: id, scan_type: 'full' })
			});
			const result = await res.json();
			if (result.status === 'completed') {
				toast.success(
					`Scan hoàn tất! Tìm thấy ${result.tables_found} tables, tạo ${result.tools_generated} tools`
				);
			} else {
				toast.error(`Scan thất bại: ${result.errors?.join(', ') || 'Unknown error'}`);
			}
			await loadData();
		} catch (err) {
			toast.error('Lỗi scan schemas');
		}
		scanningId = null;
	}

	async function toggleConnection(id: number, activate: boolean) {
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

	async function setDefault(id: number) {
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

	async function updateConnection() {
		if (!selectedConnection) return;
		try {
			const res = await fetch(`${LANGGRAPH_API}/admin/oracle/connections/${selectedConnection.id}`, {
				method: 'PUT',
				headers: getHeaders(),
				body: JSON.stringify(newConnection)
			});
			if (res.ok) {
				toast.success('Cập nhật connection thành công!');
				showEditModal = false;
				resetForm();
				await loadData();
			} else {
				const err = await res.json();
				toast.error(`Lỗi: ${err.detail || 'Unknown error'}`);
			}
		} catch (err) {
			toast.error('Lỗi cập nhật connection');
		}
	}

	function openEditModal(id: number) {
		const conn = connections.find((c) => c.id === id);
		if (!conn) return;

		selectedConnection = conn;
		newConnection = {
			name: conn.name,
			description: conn.description || '',
			host: conn.host,
			port: conn.port,
			service_name: conn.service_name,
			username: conn.username,
			password: '', // Don't show password
			connection_mode: conn.connection_mode || 'normal',
			is_active: conn.is_active,
			is_default: conn.is_default
		};
		showEditModal = true;
	}

	async function deleteConnection(id: number, name: string) {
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
		selectedConnection = null;
	}

	function handleNodeSelected(event: CustomEvent) {
		const { nodeId, data } = event.detail;
		// Could show details panel here
		console.log('Selected:', nodeId, data);
	}

	function handleExpandAll() {
		treeGridRef?.expandAll();
	}

	function handleCollapseAll() {
		treeGridRef?.collapseAll();
	}
</script>

<div class="oracle-connection-manager space-y-4" bind:this={containerEl}>
	<!-- Header -->
	<div class="mb-3">
		<h2 class="text-xl font-bold dark:text-white">🗄️ Oracle ERP Connections</h2>
		<p class="text-sm text-gray-500 dark:text-gray-400">
			Quản lý kết nối Oracle database, schemas và MCP tools
		</p>
	</div>

	<!-- Dashboard Stats -->
	<div class="grid grid-cols-2 md:grid-cols-4 gap-4">
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-blue-600 dark:text-blue-400">
				{dashboard.connections.total}
			</div>
			<div class="text-sm text-gray-500 dark:text-gray-400">Total Connections</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-green-600 dark:text-green-400">
				{dashboard.connections.online}
			</div>
			<div class="text-sm text-gray-500 dark:text-gray-400">Online</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-purple-600 dark:text-purple-400">
				{dashboard.tools.total}
			</div>
			<div class="text-sm text-gray-500 dark:text-gray-400">MCP Tools</div>
		</div>
		<div class="p-4 bg-white dark:bg-gray-800 rounded-lg shadow">
			<div class="text-2xl font-bold text-orange-600 dark:text-orange-400">
				{dashboard.tools.active}
			</div>
			<div class="text-sm text-gray-500 dark:text-gray-400">Active Tools</div>
		</div>
	</div>

	<!-- Grid Controls - left aligned, close to grid -->
	<div class="flex gap-1.5 mb-1">
		<button
			class="px-2 py-0.5 text-xs bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded hover:bg-gray-300 dark:hover:bg-gray-600 transition"
			on:click={handleExpandAll}
		>
			📂 Mở rộng
		</button>
		<button
			class="px-2 py-0.5 text-xs bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded hover:bg-gray-300 dark:hover:bg-gray-600 transition"
			on:click={handleCollapseAll}
		>
			📁 Thu gọn
		</button>
		<button
			class="px-2 py-0.5 text-xs bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded hover:bg-gray-300 dark:hover:bg-gray-600 transition"
			on:click={loadData}
		>
			🔄 Refresh
		</button>
		<button
			class="px-2 py-0.5 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 transition"
			on:click={() => (showAddModal = true)}
		>
			➕ Thêm Connection
		</button>
	</div>

	<!-- Tree Grid -->
	<div class="bg-white dark:bg-gray-800 rounded-lg shadow">
		{#if loading}
			<div class="flex justify-center items-center py-12">
				<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
				<span class="ml-3 text-gray-500 dark:text-gray-400">Đang tải...</span>
			</div>
		{:else if treeData.length === 0}
			<div class="text-center py-12 text-gray-500 dark:text-gray-400">
				<div class="text-4xl mb-3">🗄️</div>
				<p>Chưa có connection nào. Nhấn "Thêm Connection" để bắt đầu.</p>
			</div>
		{:else}
			<WebUITreeGrid
				bind:this={treeGridRef}
				gridId="oracle-connections-tree"
				ariaLabel="Oracle Connections Tree"
				{columnDefs}
				rowData={treeData}
				nodeIdField="id"
				parentIdField="parent_id"
				labelField="name"
				height="500px"
				rowHeight={36}
				headerHeight={32}
				defaultExpandLevel={1}
				showIcons={true}
				useSvgIcons={true}
				persistState={true}
				rowSelection="single"
				showBreadcrumb={true}
				showTotalRows={true}
				showChildCount={true}
				on:nodeSelected={handleNodeSelected}
			/>
		{/if}
	</div>
</div>

<!-- Add Connection Modal -->
{#if showAddModal}
	<div
		class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
		on:click|self={() => (showAddModal = false)}
		on:keydown={(e) => e.key === 'Escape' && (showAddModal = false)}
		role="dialog"
		aria-modal="true"
		aria-labelledby="add-modal-title"
	>
		<div
			class="bg-white dark:bg-gray-800 rounded-lg p-6 w-full max-w-md max-h-[90vh] overflow-y-auto shadow-xl"
		>
			<h3 id="add-modal-title" class="text-lg font-bold mb-4 dark:text-white">
				➕ Thêm Oracle Connection
			</h3>

			<div class="space-y-4">
				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-name">
						Tên Connection *
					</label>
					<input
						id="conn-name"
						type="text"
						bind:value={newConnection.name}
						placeholder="ERP Production"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-desc">
						Mô tả
					</label>
					<input
						id="conn-desc"
						type="text"
						bind:value={newConnection.description}
						placeholder="Oracle ERP Production Database"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-host">
							Host *
						</label>
						<input
							id="conn-host"
							type="text"
							bind:value={newConnection.host}
							placeholder="192.168.1.243"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-port">
							Port
						</label>
						<input
							id="conn-port"
							type="number"
							bind:value={newConnection.port}
							placeholder="1521"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-service">
						Service Name *
					</label>
					<input
						id="conn-service"
						type="text"
						bind:value={newConnection.service_name}
						placeholder="pdb21c.metatensor.com"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-user">
							Username *
						</label>
						<input
							id="conn-user"
							type="text"
							bind:value={newConnection.username}
							placeholder="sys"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-pass">
							Password *
						</label>
						<input
							id="conn-pass"
							type="password"
							bind:value={newConnection.password}
							placeholder="••••••••"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="conn-mode">
						Connection Mode
					</label>
					<select
						id="conn-mode"
						bind:value={newConnection.connection_mode}
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					>
						<option value="normal">Normal</option>
						<option value="sysdba">SYSDBA</option>
						<option value="sysoper">SYSOPER</option>
					</select>
				</div>

				<div class="flex gap-4">
					<label class="flex items-center gap-2 dark:text-gray-300 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={newConnection.is_active}
							class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
						/>
						<span>Active</span>
					</label>
					<label class="flex items-center gap-2 dark:text-gray-300 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={newConnection.is_default}
							class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
						/>
						<span>Default</span>
					</label>
				</div>
			</div>

			<div class="flex justify-end gap-2 mt-6">
				<button
					class="px-4 py-2 bg-gray-200 dark:bg-gray-600 dark:text-gray-200 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-500 transition"
					on:click={() => {
						showAddModal = false;
						resetForm();
					}}
				>
					Hủy
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
					on:click={createConnection}
				>
					Tạo Connection
				</button>
			</div>
		</div>
	</div>
{/if}

<!-- Edit Connection Modal -->
{#if showEditModal}
	<div
		class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
		on:click|self={() => (showEditModal = false)}
		on:keydown={(e) => e.key === 'Escape' && (showEditModal = false)}
		role="dialog"
		aria-modal="true"
		aria-labelledby="edit-modal-title"
	>
		<div
			class="bg-white dark:bg-gray-800 rounded-lg p-6 w-full max-w-md max-h-[90vh] overflow-y-auto shadow-xl"
		>
			<h3 id="edit-modal-title" class="text-lg font-bold mb-4 dark:text-white">
				✏️ Sửa Connection: {selectedConnection?.name}
			</h3>

			<div class="space-y-4">
				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-name">
						Tên Connection *
					</label>
					<input
						id="edit-conn-name"
						type="text"
						bind:value={newConnection.name}
						placeholder="ERP Production"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-desc">
						Mô tả
					</label>
					<input
						id="edit-conn-desc"
						type="text"
						bind:value={newConnection.description}
						placeholder="Oracle ERP Production Database"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-host">
							Host *
						</label>
						<input
							id="edit-conn-host"
							type="text"
							bind:value={newConnection.host}
							placeholder="192.168.1.243"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-port">
							Port
						</label>
						<input
							id="edit-conn-port"
							type="number"
							bind:value={newConnection.port}
							placeholder="1521"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-service">
						Service Name *
					</label>
					<input
						id="edit-conn-service"
						type="text"
						bind:value={newConnection.service_name}
						placeholder="pdb21c.metatensor.com"
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-user">
							Username *
						</label>
						<input
							id="edit-conn-user"
							type="text"
							bind:value={newConnection.username}
							placeholder="sys"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
					<div>
						<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-pass">
							Password
						</label>
						<input
							id="edit-conn-pass"
							type="password"
							bind:value={newConnection.password}
							placeholder="Để trống nếu không đổi"
							class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
						/>
					</div>
				</div>

				<div>
					<label class="block text-sm font-medium mb-1 dark:text-gray-300" for="edit-conn-mode">
						Connection Mode
					</label>
					<select
						id="edit-conn-mode"
						bind:value={newConnection.connection_mode}
						class="w-full px-3 py-2 border rounded-lg dark:bg-gray-700 dark:border-gray-600 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
					>
						<option value="normal">Normal</option>
						<option value="sysdba">SYSDBA</option>
						<option value="sysoper">SYSOPER</option>
					</select>
				</div>

				<div class="flex gap-4">
					<label class="flex items-center gap-2 dark:text-gray-300 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={newConnection.is_active}
							class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
						/>
						<span>Active</span>
					</label>
					<label class="flex items-center gap-2 dark:text-gray-300 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={newConnection.is_default}
							class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
						/>
						<span>Default</span>
					</label>
				</div>
			</div>

			<div class="flex justify-end gap-2 mt-6">
				<button
					class="px-4 py-2 bg-gray-200 dark:bg-gray-600 dark:text-gray-200 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-500 transition"
					on:click={() => {
						showEditModal = false;
						resetForm();
					}}
				>
					Hủy
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
					on:click={updateConnection}
				>
					Cập nhật
				</button>
			</div>
		</div>
	</div>
{/if}

<style>
	.oracle-connection-manager {
		/* Use Open WebUI CSS variables for theme consistency */
		--oracle-accent: var(--color-primary, #3b82f6);
	}

	/* Action buttons in grid */
	:global(.oracle-connection-manager .action-btn) {
		font-size: 11px;
		padding: 2px 6px;
		transition: all 0.15s ease;
	}

	:global(.oracle-connection-manager .action-btn:hover:not(:disabled)) {
		transform: translateY(-1px);
		box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
	}

	:global(.oracle-connection-manager .action-btn:disabled) {
		cursor: not-allowed;
	}

	/* Cell Dropdown Styling */
	:global(.oracle-connection-manager .cell-dropdown) {
		position: relative;
		display: inline-block;
	}

	/* NOTE: Dropdown now uses floating portal (appended to body), no need for overflow:visible */

	:global(.oracle-connection-manager .dropdown-trigger) {
		cursor: pointer;
		display: inline-flex;
		align-items: center;
		gap: 4px;
		transition: all 0.15s ease;
	}

	:global(.oracle-connection-manager .dropdown-trigger:hover) {
		opacity: 0.85;
	}

	:global(.oracle-connection-manager .dropdown-arrow) {
		transition: transform 0.15s ease;
	}

	:global(.oracle-connection-manager .cell-dropdown:has(.dropdown-menu:not(.hidden)) .dropdown-arrow) {
		transform: rotate(180deg);
	}

	/* Floating dropdown styles are applied inline via JavaScript */
</style>
