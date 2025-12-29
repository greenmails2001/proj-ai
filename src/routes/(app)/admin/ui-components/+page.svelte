<script lang="ts">
	/**
	 * Admin UI Components - WebUI Shared Library Management
	 *
	 * Manages WebUIGrid and WebUITreeGrid components:
	 * - Load/save configuration from database
	 * - Edit default props, theme, features
	 * - Live preview with sample data
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
	import WebUITreeGrid from '$lib/components/common/WebUITreeGrid.svelte';
	import { notifyConfigUpdate } from '$lib/ui';
	import type { ColDef } from 'ag-grid-community';

	const i18n = getContext('i18n');

	// ==================== Types ====================
	interface UIComponentConfig {
		id: string;
		name: string;
		component_type: string;
		description: string | null;
		version: string;
		svelte_file: string | null;
		default_props: Record<string, any>;
		theme_config: Record<string, any>;
		feature_flags: Record<string, any>;
		props_schema: Array<{name: string; type: string; default: string; description: string; options?: string[]}>;
		events_schema: Array<{name: string; payload: string; description: string}>;
		enabled: boolean;
		is_system: boolean;
		display_order: number;
		updated_at: number;
		created_at: number;
	}

	// ==================== State ====================
	let components: UIComponentConfig[] = [];
	let selectedComponent: UIComponentConfig | null = null;
	let loading = true;
	let saving = false;
	let showEditModal = false;
	let activeTab: 'props' | 'theme' | 'features' = 'props';
	let showDemo = true;

	// Edit form state
	let editProps: Record<string, any> = {};
	let editTheme: Record<string, any> = {};
	let editFeatures: Record<string, any> = {};

	// Demo grid key - increments on each config change to force re-render
	let demoGridKey = 0;

	// ==================== Demo Data ====================
	const gridDemoColumnDefs: ColDef[] = [
		{ field: 'id', headerName: 'ID', width: 80 },
		{ field: 'name', headerName: 'Name', flex: 1 },
		{ field: 'type', headerName: 'Type', width: 120 },
		{ field: 'status', headerName: 'Status', width: 100 }
	];

	const gridDemoRowData = [
		{ id: 1, name: 'Project Alpha', type: 'Development', status: 'Active' },
		{ id: 2, name: 'Project Beta', type: 'Research', status: 'Pending' },
		{ id: 3, name: 'Project Gamma', type: 'Testing', status: 'Complete' }
	];

	const treeDemoColumnDefs: ColDef[] = [
		{ field: 'name', headerName: 'Name', flex: 1 },
		{ field: 'type', headerName: 'Type', width: 120 }
	];

	const treeDemoRowData = [
		{ id: '1', parent_id: null, name: 'Documents', type: 'Folder' },
		{ id: '1.1', parent_id: '1', name: 'Reports', type: 'Folder' },
		{ id: '1.1.1', parent_id: '1.1', name: 'Q1 Report.pdf', type: 'PDF' },
		{ id: '2', parent_id: null, name: 'Images', type: 'Folder' },
		{ id: '2.1', parent_id: '2', name: 'Logo.png', type: 'Image' }
	];

	// ==================== API Functions ====================
	async function fetchComponents() {
		loading = true;
		try {
			const response = await fetch('/api/v1/ui-components/', {
				headers: { 'Content-Type': 'application/json' }
			});
			if (response.ok) {
				components = await response.json();
				if (components.length > 0 && !selectedComponent) {
					selectedComponent = components[0];
				}
			} else if (response.status === 401) {
				toast.error('Authentication required');
			} else {
				toast.error('Failed to load components');
			}
		} catch (e) {
			console.error('Error fetching components:', e);
			toast.error('Error loading components');
		} finally {
			loading = false;
		}
	}

	async function saveComponentProps(id: string, props: Record<string, any>) {
		saving = true;
		try {
			const response = await fetch(`/api/v1/ui-components/${id}/props`, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(props)
			});
			if (response.ok) {
				const updated = await response.json();
				components = components.map(c => c.id === id ? updated : c);
				selectedComponent = updated;

				// Notify all components using this config to refresh
				notifyConfigUpdate(updated.component_type as 'grid' | 'treegrid', updated.id);

				toast.success('Props saved successfully. All pages using this component will update.');
				showEditModal = false;
			} else {
				const error = await response.json();
				toast.error(error.detail || 'Failed to save props');
			}
		} catch (e) {
			console.error('Error saving props:', e);
			toast.error('Error saving props');
		} finally {
			saving = false;
		}
	}

	async function saveComponentTheme(id: string, theme: Record<string, any>) {
		saving = true;
		try {
			const response = await fetch(`/api/v1/ui-components/${id}/theme`, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(theme)
			});
			if (response.ok) {
				const updated = await response.json();
				components = components.map(c => c.id === id ? updated : c);
				selectedComponent = updated;

				// Notify all components using this config to refresh
				notifyConfigUpdate(updated.component_type as 'grid' | 'treegrid', updated.id);

				toast.success('Theme saved successfully. All pages using this component will update.');
				showEditModal = false;
			} else {
				const error = await response.json();
				toast.error(error.detail || 'Failed to save theme');
			}
		} catch (e) {
			console.error('Error saving theme:', e);
			toast.error('Error saving theme');
		} finally {
			saving = false;
		}
	}

	async function toggleComponent(id: string) {
		try {
			const response = await fetch(`/api/v1/ui-components/${id}/toggle`, {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' }
			});
			if (response.ok) {
				const updated = await response.json();
				components = components.map(c => c.id === id ? updated : c);
				if (selectedComponent?.id === id) {
					selectedComponent = updated;
				}
				toast.success(`Component ${updated.enabled ? 'enabled' : 'disabled'}`);
			}
		} catch (e) {
			console.error('Error toggling component:', e);
			toast.error('Error toggling component');
		}
	}

	// ==================== UI Handlers ====================
	function selectComponent(comp: UIComponentConfig) {
		selectedComponent = comp;
		clearUndoStack(); // Clear undo history when switching components
	}

	function openEditModal() {
		if (!selectedComponent) return;
		editProps = { ...selectedComponent.default_props };
		editTheme = { ...selectedComponent.theme_config };
		editFeatures = { ...selectedComponent.feature_flags };
		activeTab = 'props';
		showEditModal = true;
	}

	function handleSave() {
		if (!selectedComponent) return;
		if (activeTab === 'props') {
			saveComponentProps(selectedComponent.id, editProps);
		} else if (activeTab === 'theme') {
			saveComponentTheme(selectedComponent.id, editTheme);
		}
	}

	// ==================== Inline Edit Handlers ====================
	let inlineEditingProp: string | null = null;
	let inlineEditValue: string = '';
	let inlineEditOriginalValue: string = ''; // Track original value to detect changes

	// Undo history: stores { propName, oldValue, newValue } for each change
	interface UndoEntry {
		propName: string;
		oldValue: any;
		newValue: any;
		timestamp: number;
	}
	let undoStack: UndoEntry[] = [];
	const MAX_UNDO_STACK = 20;

	function startInlineEdit(propName: string, currentValue: any) {
		inlineEditingProp = propName;
		const valueStr = String(currentValue ?? '');
		inlineEditValue = valueStr;
		inlineEditOriginalValue = valueStr; // Save original for comparison
	}

	function cancelInlineEdit() {
		inlineEditingProp = null;
		inlineEditValue = '';
		inlineEditOriginalValue = '';
	}

	async function saveInlineEdit(propName: string, propType: string) {
		if (!selectedComponent) {
			cancelInlineEdit();
			return;
		}

		// Don't save if value hasn't changed
		if (inlineEditValue === inlineEditOriginalValue) {
			cancelInlineEdit();
			return;
		}

		// Don't save empty strings for required fields
		if (inlineEditValue.trim() === '' && propType !== 'string') {
			toast.error('Value cannot be empty');
			cancelInlineEdit();
			return;
		}

		// Convert value based on type
		let convertedValue: any = inlineEditValue;
		if (propType === 'number') {
			convertedValue = parseInt(inlineEditValue) || 0;
		} else if (propType === 'boolean') {
			convertedValue = inlineEditValue === 'true';
		}

		// Update local state immediately for responsiveness
		const updatedProps = { ...selectedComponent.default_props, [propName]: convertedValue };

		// Save to database
		saving = true;
		try {
			const response = await fetch(`/api/v1/ui-components/${selectedComponent.id}/props`, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(updatedProps)
			});
			if (response.ok) {
				const updated = await response.json();

				// Push to undo stack (convert original value to match type)
				let originalValue: any = inlineEditOriginalValue;
				if (propType === 'number') {
					originalValue = parseInt(inlineEditOriginalValue) || 0;
				} else if (propType === 'boolean') {
					originalValue = inlineEditOriginalValue === 'true';
				}
				undoStack.push({
					propName,
					oldValue: originalValue,
					newValue: convertedValue,
					timestamp: Date.now()
				});
				// Limit stack size
				if (undoStack.length > MAX_UNDO_STACK) {
					undoStack = undoStack.slice(-MAX_UNDO_STACK);
				}
				undoStack = [...undoStack]; // Trigger reactivity

				components = components.map(c => c.id === updated.id ? updated : c);
				selectedComponent = updated;
				demoGridKey++; // Force demo grid to re-render
				notifyConfigUpdate(updated.component_type as 'grid' | 'treegrid', updated.id);
				toast.success(`Saved ${propName} = ${convertedValue}`);
			} else {
				const error = await response.json();
				toast.error(error.detail || 'Failed to save');
			}
		} catch (e) {
			console.error('Error saving inline edit:', e);
			toast.error('Error saving');
		} finally {
			saving = false;
			inlineEditingProp = null;
			inlineEditValue = '';
			inlineEditOriginalValue = '';
		}
	}

	function handleInlineKeydown(e: KeyboardEvent, propName: string, propType: string) {
		if (e.key === 'Enter') {
			e.preventDefault();
			saveInlineEdit(propName, propType);
		} else if (e.key === 'Escape') {
			cancelInlineEdit();
		}
	}

	function getPropsValue(propName: string, defaultValue: string): any {
		if (!selectedComponent) return defaultValue;
		return selectedComponent.default_props[propName] ?? defaultValue;
	}

	// Undo last change
	async function undoLastChange() {
		if (undoStack.length === 0 || !selectedComponent) return;

		const lastChange = undoStack.pop();
		if (!lastChange) return;

		// Restore old value
		const updatedProps = { ...selectedComponent.default_props, [lastChange.propName]: lastChange.oldValue };

		saving = true;
		try {
			const response = await fetch(`/api/v1/ui-components/${selectedComponent.id}/props`, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(updatedProps)
			});
			if (response.ok) {
				const updated = await response.json();
				components = components.map(c => c.id === updated.id ? updated : c);
				selectedComponent = updated;
				demoGridKey++;
				notifyConfigUpdate(updated.component_type as 'grid' | 'treegrid', updated.id);
				toast.success(`Undo: ${lastChange.propName} = ${lastChange.oldValue}`);
				// Force reactivity update for undoStack
				undoStack = [...undoStack];
			} else {
				// Restore the entry if failed
				undoStack.push(lastChange);
				undoStack = [...undoStack];
				toast.error('Failed to undo');
			}
		} catch (e) {
			undoStack.push(lastChange);
			undoStack = [...undoStack];
			toast.error('Error undoing change');
		} finally {
			saving = false;
		}
	}

	// Clear undo history when switching components
	function clearUndoStack() {
		undoStack = [];
	}

	function formatDate(timestamp: number): string {
		return new Date(timestamp * 1000).toLocaleDateString();
	}

	// ==================== Lifecycle ====================
	onMount(() => {
		fetchComponents();
	});
</script>

<div class="flex flex-col h-full p-4 gap-4 overflow-y-auto">
	<!-- Header -->
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-2xl font-bold dark:text-white flex items-center gap-2">
				<span class="text-2xl">🧱</span>
				{$i18n.t('UI Components')}
			</h1>
			<p class="text-gray-500 dark:text-gray-400 mt-1">
				Manage WebUIGrid and WebUITreeGrid default configurations
			</p>
		</div>
		<div class="flex items-center gap-3">
			<label class="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-300">
				<input type="checkbox" bind:checked={showDemo} class="rounded" />
				Show Demo
			</label>
			<button
				class="px-3 py-1.5 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded-lg transition disabled:opacity-50"
				on:click={fetchComponents}
				disabled={loading}
			>
				{loading ? 'Loading...' : 'Refresh'}
			</button>
		</div>
	</div>

	{#if loading}
		<div class="flex items-center justify-center h-64">
			<div class="animate-spin w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full"></div>
		</div>
	{:else}
		<!-- Component Cards -->
		<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
			{#each components as comp}
				<button
					class="text-left p-4 rounded-lg border transition {selectedComponent?.id === comp.id
						? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
						: 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 bg-white dark:bg-gray-800'}"
					on:click={() => selectComponent(comp)}
				>
					<div class="flex items-start justify-between">
						<div>
							<h3 class="font-semibold dark:text-white flex items-center gap-2">
								{comp.name}
								<span class="text-xs px-2 py-0.5 rounded {comp.enabled ? 'bg-green-100 text-green-700 dark:bg-green-900/50 dark:text-green-300' : 'bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-400'}">
									{comp.enabled ? 'Active' : 'Disabled'}
								</span>
							</h3>
							<p class="text-sm text-gray-500 dark:text-gray-400 mt-1">{comp.description}</p>
						</div>
						<span class="text-xs bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 px-2 py-0.5 rounded">
							v{comp.version}
						</span>
					</div>
					<div class="flex items-center gap-4 mt-3 text-xs text-gray-400">
						<span>Type: {comp.component_type}</span>
						<span>Updated: {formatDate(comp.updated_at)}</span>
					</div>
				</button>
			{/each}
		</div>

		{#if selectedComponent}
			<!-- Selected Component Details -->
			<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
				<div class="flex items-center justify-between mb-4">
					<h2 class="text-lg font-semibold dark:text-white">{selectedComponent.name} Configuration</h2>
					<div class="flex gap-2">
						<button
							class="px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-600 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
							on:click={() => toggleComponent(selectedComponent.id)}
						>
							{selectedComponent.enabled ? 'Disable' : 'Enable'}
						</button>
						<button
							class="px-3 py-1.5 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded-lg transition"
							on:click={openEditModal}
						>
							Edit Settings
						</button>
					</div>
				</div>

				<!-- Theme Config -->
				<div class="mb-4">
					<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Theme Config</h3>
					<div class="bg-gray-50 dark:bg-gray-900 rounded-lg p-3 overflow-x-auto">
						<pre class="text-xs text-gray-700 dark:text-gray-300">{JSON.stringify(selectedComponent.theme_config, null, 2)}</pre>
					</div>
				</div>

				<!-- Feature Flags -->
				<div class="mb-4">
					<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">Feature Flags</h3>
					<div class="flex flex-wrap gap-2">
						{#each Object.entries(selectedComponent.feature_flags) as [key, value]}
							<span class="text-xs px-2 py-1 rounded {value ? 'bg-green-100 text-green-700 dark:bg-green-900/50 dark:text-green-300' : 'bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-400'}">
								{key}: {value ? 'ON' : 'OFF'}
							</span>
						{/each}
					</div>
				</div>

				<!-- Props Schema Table - INLINE EDITABLE -->
				<div class="mb-4">
					<div class="flex items-center justify-between mb-2">
						<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
							Props Schema
							<span class="text-xs text-gray-400 font-normal">(click value để edit trực tiếp)</span>
							{#if saving}
								<span class="text-xs text-blue-500 animate-pulse">Saving...</span>
							{/if}
						</h3>
						<!-- Undo Button -->
						{#if undoStack.length > 0}
							<button
								class="flex items-center gap-1 px-2 py-1 text-xs bg-orange-100 hover:bg-orange-200 dark:bg-orange-900/50 dark:hover:bg-orange-800/50 text-orange-700 dark:text-orange-300 rounded transition disabled:opacity-50"
								on:click={undoLastChange}
								disabled={saving}
								title="Undo last change"
							>
								<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6" />
								</svg>
								Undo ({undoStack.length})
							</button>
						{/if}
					</div>
					<div class="overflow-x-auto">
						<table class="w-full text-sm">
							<thead>
								<tr class="border-b border-gray-200 dark:border-gray-700">
									<th class="text-left py-2 px-2 text-gray-600 dark:text-gray-400 uppercase text-xs">Name</th>
									<th class="text-left py-2 px-2 text-gray-600 dark:text-gray-400 uppercase text-xs">Type</th>
									<th class="text-left py-2 px-2 text-gray-600 dark:text-gray-400 uppercase text-xs">Current Value</th>
									<th class="text-left py-2 px-2 text-gray-600 dark:text-gray-400 uppercase text-xs">Description</th>
								</tr>
							</thead>
							<tbody>
								{#each selectedComponent.props_schema as prop}
									{@const currentValue = selectedComponent.default_props[prop.name] ?? prop.default}
									<tr class="border-b border-gray-100 dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-700/30">
										<td class="py-2 px-2"><code class="text-blue-600 dark:text-blue-400">{prop.name}</code></td>
										<td class="py-2 px-2"><code class="text-xs bg-gray-100 dark:bg-gray-700 px-1 rounded">{prop.type}</code></td>
										<td class="py-2 px-2">
											{#if inlineEditingProp === prop.name}
												<!-- Inline Edit Mode -->
												{#if prop.type === 'boolean'}
													<select
														class="w-full px-2 py-1 text-sm border border-blue-500 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
														value={inlineEditValue}
														on:change={(e) => { inlineEditValue = e.currentTarget.value; saveInlineEdit(prop.name, prop.type); }}
														on:blur={() => cancelInlineEdit()}
													>
														<option value="true">true</option>
														<option value="false">false</option>
													</select>
												{:else if prop.options}
													<select
														class="w-full px-2 py-1 text-sm border border-blue-500 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
														value={inlineEditValue}
														on:change={(e) => { inlineEditValue = e.currentTarget.value; saveInlineEdit(prop.name, prop.type); }}
														on:blur={() => cancelInlineEdit()}
													>
														{#each prop.options as opt}
															<option value={opt}>{opt}</option>
														{/each}
													</select>
												{:else if prop.type === 'number'}
													<input
														type="number"
														class="w-full px-2 py-1 text-sm border border-blue-500 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
														bind:value={inlineEditValue}
														on:keydown={(e) => handleInlineKeydown(e, prop.name, prop.type)}
														on:blur={() => saveInlineEdit(prop.name, prop.type)}
														autofocus
													/>
												{:else}
													<input
														type="text"
														class="w-full px-2 py-1 text-sm border border-blue-500 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
														bind:value={inlineEditValue}
														on:keydown={(e) => handleInlineKeydown(e, prop.name, prop.type)}
														on:blur={() => saveInlineEdit(prop.name, prop.type)}
														autofocus
													/>
												{/if}
											{:else}
												<!-- Display Mode - Click to edit -->
												<button
													class="text-left w-full px-2 py-1 rounded hover:bg-blue-100 dark:hover:bg-blue-900/30 transition cursor-pointer group"
													on:click={() => startInlineEdit(prop.name, currentValue)}
													title="Click to edit"
												>
													<code class="text-orange-600 dark:text-orange-400 group-hover:text-blue-600 dark:group-hover:text-blue-400">
														{currentValue}
													</code>
													<span class="ml-1 text-gray-400 opacity-0 group-hover:opacity-100 text-xs">✏️</span>
												</button>
											{/if}
										</td>
										<td class="py-2 px-2 text-gray-600 dark:text-gray-400">{prop.description}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			</div>

			<!-- Live Demo -->
			{#if showDemo}
				<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
					<h3 class="text-lg font-semibold dark:text-white mb-3">
						Live Demo
						<span class="text-xs bg-purple-100 dark:bg-purple-900 text-purple-700 dark:text-purple-300 px-2 py-0.5 rounded ml-2">
							Using current settings
						</span>
					</h3>

					{#key demoGridKey}
						{#if selectedComponent.component_type === 'grid'}
							<WebUIGrid
								gridId="demo-admin-grid-{demoGridKey}"
								columnDefs={gridDemoColumnDefs}
								rowData={gridDemoRowData}
								height={selectedComponent.default_props.height || '250px'}
								rowHeight={selectedComponent.default_props.rowHeight || 36}
								headerHeight={selectedComponent.default_props.headerHeight || 40}
							/>
						{:else if selectedComponent.component_type === 'treegrid'}
							<WebUITreeGrid
								gridId="demo-admin-tree-{demoGridKey}"
								columnDefs={treeDemoColumnDefs}
								rowData={treeDemoRowData}
								height={selectedComponent.default_props.height || '300px'}
								rowHeight={selectedComponent.default_props.rowHeight || 36}
								indentSize={selectedComponent.default_props.indentSize || 24}
								defaultExpandLevel={selectedComponent.default_props.defaultExpandLevel || 2}
							/>
						{/if}
					{/key}
				</div>
			{/if}
		{/if}
	{/if}
</div>

<!-- Edit Modal -->
{#if showEditModal && selectedComponent}
	<div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" on:click|self={() => (showEditModal = false)}>
		<div class="bg-white dark:bg-gray-800 rounded-lg shadow-xl w-full max-w-2xl max-h-[80vh] overflow-hidden">
			<div class="p-4 border-b border-gray-200 dark:border-gray-700">
				<h2 class="text-lg font-semibold dark:text-white">Edit {selectedComponent.name}</h2>
			</div>

			<!-- Tabs -->
			<div class="flex border-b border-gray-200 dark:border-gray-700">
				<button
					class="px-4 py-2 text-sm font-medium {activeTab === 'props' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'}"
					on:click={() => (activeTab = 'props')}
				>
					Default Props
				</button>
				<button
					class="px-4 py-2 text-sm font-medium {activeTab === 'theme' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'}"
					on:click={() => (activeTab = 'theme')}
				>
					Theme
				</button>
				<button
					class="px-4 py-2 text-sm font-medium {activeTab === 'features' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'}"
					on:click={() => (activeTab = 'features')}
				>
					Features
				</button>
			</div>

			<!-- Tab Content -->
			<div class="p-4 overflow-y-auto max-h-[50vh]">
				{#if activeTab === 'props'}
					<div class="space-y-3">
						{#each selectedComponent.props_schema as prop}
							<div>
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
									{prop.name}
									<span class="text-xs text-gray-400 ml-1">({prop.type})</span>
								</label>
								{#if prop.type === 'boolean'}
									<label class="flex items-center gap-2">
										<input
											type="checkbox"
											checked={editProps[prop.name] ?? (prop.default === 'true')}
											on:change={(e) => (editProps[prop.name] = e.currentTarget.checked)}
											class="rounded"
										/>
										<span class="text-sm text-gray-600 dark:text-gray-400">{prop.description}</span>
									</label>
								{:else if prop.type === 'number'}
									<input
										type="number"
										value={editProps[prop.name] ?? prop.default}
										on:input={(e) => (editProps[prop.name] = parseInt(e.currentTarget.value))}
										class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
									/>
								{:else if prop.options}
									<select
										value={editProps[prop.name] ?? prop.default}
										on:change={(e) => (editProps[prop.name] = e.currentTarget.value)}
										class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
									>
										{#each prop.options as opt}
											<option value={opt}>{opt}</option>
										{/each}
									</select>
								{:else}
									<input
										type="text"
										value={editProps[prop.name] ?? prop.default}
										on:input={(e) => (editProps[prop.name] = e.currentTarget.value)}
										class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
									/>
								{/if}
								<p class="text-xs text-gray-500 mt-1">{prop.description}</p>
							</div>
						{/each}
					</div>
				{:else if activeTab === 'theme'}
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
							Theme Configuration (JSON)
						</label>
						<textarea
							value={JSON.stringify(editTheme, null, 2)}
							on:input={(e) => {
								try {
									editTheme = JSON.parse(e.currentTarget.value);
								} catch {}
							}}
							rows="10"
							class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white font-mono text-sm"
						></textarea>
					</div>
				{:else if activeTab === 'features'}
					<div class="space-y-3">
						{#each Object.entries(editFeatures) as [key, value]}
							<label class="flex items-center gap-3">
								<input
									type="checkbox"
									checked={value}
									on:change={(e) => (editFeatures[key] = e.currentTarget.checked)}
									class="rounded"
								/>
								<span class="text-sm text-gray-700 dark:text-gray-300">{key}</span>
							</label>
						{/each}
					</div>
				{/if}
			</div>

			<!-- Footer -->
			<div class="p-4 border-t border-gray-200 dark:border-gray-700 flex justify-end gap-2">
				<button
					class="px-4 py-2 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={() => (showEditModal = false)}
				>
					Cancel
				</button>
				<button
					class="px-4 py-2 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded-lg transition disabled:opacity-50"
					on:click={handleSave}
					disabled={saving}
				>
					{saving ? 'Saving...' : 'Save'}
				</button>
			</div>
		</div>
	</div>
{/if}
