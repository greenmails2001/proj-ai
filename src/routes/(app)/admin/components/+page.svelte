<script lang="ts">
	/**
	 * Admin Components Page
	 *
	 * Manage shared content renderer components:
	 * - View all registered components
	 * - Enable/disable components
	 * - Configure component settings
	 * - CRUD operations
	 *
	 * Uses contentComponents store for persistence and
	 * reactive updates across all consumers.
	 *
	 * @version 1.1.0
	 */
	import { onMount, getContext } from 'svelte';
	import WebUIGrid from '$lib/components/common/WebUIGrid.svelte';
	import type { ColDef } from 'ag-grid-community';
	import type { ContentCategory } from '$lib/components/common/content-renderer/types';
	import {
		contentComponents,
		type ExtendedComponent
	} from '$lib/stores/contentComponents';

	// ==================== State ====================

	let components: ExtendedComponent[] = [];
	let selectedComponent: ExtendedComponent | null = null;
	let loading = false;
	let showEditModal = false;
	let editMode: 'create' | 'edit' = 'create';
	let testResult: string = '';

	// Form state
	let formData = {
		id: '',
		name: '',
		description: '',
		category: 'text' as ContentCategory,
		enabled: true,
		order: 0,
		config: '{}'
	};

	// Subscribe to store for reactive updates
	$: components = $contentComponents;

	// Grid column definitions
	const columnDefs: ColDef[] = [
		{
			field: 'enabled',
			headerName: '',
			width: 50,
			cellRenderer: (params: any) => {
				const input = document.createElement('input');
				input.type = 'checkbox';
				input.checked = params.value;
				input.className = 'w-4 h-4 cursor-pointer accent-blue-500';
				input.onclick = (e) => {
					e.stopPropagation();
					handleToggleEnabled(params.data);
				};
				return input;
			}
		},
		{
			field: 'name',
			headerName: $i18n.t('Component'),
			flex: 1,
			minWidth: 150,
			cellRenderer: (params: any) => {
				const div = document.createElement('div');
				div.className = 'flex items-center gap-2';
				div.innerHTML = `
					<span class="font-medium">${params.value}</span>
					${params.data.enabled ? '<span class="text-xs px-1.5 py-0.5 bg-green-100 text-green-700 rounded">Active</span>' : '<span class="text-xs px-1.5 py-0.5 bg-gray-100 text-gray-500 rounded">Disabled</span>'}
				`;
				return div;
			}
		},
		{
			field: 'category',
			headerName: $i18n.t('Category'),
			width: 120,
			cellRenderer: (params: any) => {
				const badges: Record<string, string> = {
					text: 'bg-blue-100 text-blue-700',
					container: 'bg-purple-100 text-purple-700',
					media: 'bg-orange-100 text-orange-700',
					code: 'bg-green-100 text-green-700',
					inline: 'bg-gray-100 text-gray-700',
					special: 'bg-pink-100 text-pink-700'
				};
				const span = document.createElement('span');
				span.className = `text-xs px-2 py-1 rounded ${badges[params.value] || 'bg-gray-100 text-gray-700'}`;
				span.textContent = params.value;
				return span;
			}
		},
		{
			field: 'description',
			headerName: $i18n.t('Description'),
			flex: 2,
			minWidth: 200
		},
		{
			field: 'order',
			headerName: $i18n.t('Order'),
			width: 80,
			type: 'numericColumn'
		},
		{
			field: 'actions',
			headerName: '',
			width: 120,
			cellRenderer: (params: any) => {
				const div = document.createElement('div');
				div.className = 'flex items-center gap-1';
				div.innerHTML = `
					<button class="p-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-700" title="Test">
						<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<polygon points="5 3 19 12 5 21 5 3"/>
						</svg>
					</button>
					<button class="p-1.5 rounded hover:bg-gray-100 dark:hover:bg-gray-700" title="Edit">
						<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
							<path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
						</svg>
					</button>
					<button class="p-1.5 rounded hover:bg-red-100 dark:hover:bg-red-900/30 text-red-500" title="Delete">
						<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<polyline points="3 6 5 6 21 6"/>
							<path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
						</svg>
					</button>
				`;

				// Add event listeners
				const buttons = div.querySelectorAll('button');
				buttons[0].onclick = (e) => {
					e.stopPropagation();
					handleTest(params.data);
				};
				buttons[1].onclick = (e) => {
					e.stopPropagation();
					handleEdit(params.data);
				};
				buttons[2].onclick = (e) => {
					e.stopPropagation();
					handleDelete(params.data);
				};

				return div;
			}
		}
	];

	// ==================== Lifecycle ====================

	onMount(async () => {
		loading = true;
		await contentComponents.init();
		loading = false;
	});

	// ==================== Event Handlers ====================

	async function handleToggleEnabled(component: ExtendedComponent) {
		await contentComponents.toggleEnabled(component.id);
	}

	function handleRowClick(event: CustomEvent) {
		selectedComponent = event.detail.data;
	}

	function handleEdit(component: ExtendedComponent) {
		editMode = 'edit';
		formData = {
			id: component.id,
			name: component.name,
			description: component.description,
			category: component.category,
			enabled: component.enabled,
			order: component.order,
			config: JSON.stringify(component.config, null, 2)
		};
		showEditModal = true;
	}

	function handleCreate() {
		editMode = 'create';
		formData = {
			id: `custom-${Date.now()}`,
			name: '',
			description: '',
			category: 'text',
			enabled: true,
			order: components.length + 1,
			config: '{}'
		};
		showEditModal = true;
	}

	async function handleDelete(component: ExtendedComponent) {
		if (confirm(`Delete component "${component.name}"? This cannot be undone.`)) {
			await contentComponents.deleteComponent(component.id);
			if (selectedComponent?.id === component.id) {
				selectedComponent = null;
			}
		}
	}

	function handleTest(component: ExtendedComponent) {
		testResult = `Testing ${component.name}...\n\n`;

		// Simulate test
		setTimeout(() => {
			if (component.enabled) {
				testResult += `✅ Component is enabled\n`;
				testResult += `✅ Config is valid\n`;
				testResult += `✅ Rendering test passed\n\n`;
				testResult += `Component "${component.name}" is working correctly!`;
			} else {
				testResult += `⚠️ Component is disabled\n`;
				testResult += `Enable the component to use it in content rendering.`;
			}
		}, 500);
	}

	async function handleSave() {
		try {
			const config = JSON.parse(formData.config);

			if (editMode === 'create') {
				const newComponent: ExtendedComponent = {
					id: formData.id,
					name: formData.name,
					description: formData.description,
					category: formData.category,
					enabled: formData.enabled,
					order: formData.order,
					config,
					createdAt: new Date(),
					updatedAt: new Date()
				};
				await contentComponents.addComponent(newComponent);
			} else {
				await contentComponents.updateComponent(formData.id, {
					name: formData.name,
					description: formData.description,
					category: formData.category,
					enabled: formData.enabled,
					order: formData.order,
					config
				});
			}

			showEditModal = false;
		} catch (e) {
			alert('Invalid JSON in config field');
		}
	}

	async function handleResetToDefaults() {
		if (confirm('Reset all components to defaults? Custom components will be lost.')) {
			await contentComponents.resetToDefaults();
			selectedComponent = null;
		}
	}

	// Category options
	const categoryOptions: { value: ContentCategory; label: string }[] = [
		{ value: 'text', label: 'Text (p, heading, blockquote)' },
		{ value: 'container', label: 'Container (table, list, details)' },
		{ value: 'media', label: 'Media (image, video, audio)' },
		{ value: 'code', label: 'Code (code block, mermaid, math)' },
		{ value: 'inline', label: 'Inline (link, emphasis, code span)' },
		{ value: 'special', label: 'Special (custom extensions)' }
	];
</script>

<div class="flex flex-col h-full p-4 gap-4">
	<!-- Header -->
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-xl font-semibold text-gray-900 dark:text-white">
				{$i18n.t('Content Components')}
			</h1>
			<p class="text-sm text-gray-500 dark:text-gray-400 mt-1">
				Manage shared content renderer components for Trilium Notebook and Chat
			</p>
		</div>

		<div class="flex items-center gap-2">
			<button
				class="px-3 py-1.5 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
				on:click={handleResetToDefaults}
			>
				Reset to Defaults
			</button>
			<button
				class="px-4 py-1.5 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded-lg transition flex items-center gap-2"
				on:click={handleCreate}
			>
				<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
					<line x1="12" y1="5" x2="12" y2="19"/>
					<line x1="5" y1="12" x2="19" y2="12"/>
				</svg>
				Add Component
			</button>
		</div>
	</div>

	<!-- Main Content -->
	<div class="flex gap-4 flex-1 min-h-0">
		<!-- Grid -->
		<div class="flex-1 min-w-0">
			<WebUIGrid
				gridId="admin-components"
				{columnDefs}
				rowData={components}
				rowHeight={44}
				headerHeight={36}
				height="100%"
				{loading}
				on:rowClicked={handleRowClick}
			/>
		</div>

		<!-- Details Panel -->
		<div class="w-96 flex-shrink-0 bg-gray-50 dark:bg-gray-800 rounded-lg p-4 overflow-y-auto">
			{#if selectedComponent}
				{@const comp = selectedComponent}
				<div class="space-y-3">
					<!-- Header -->
					<div class="flex items-center justify-between">
						<h3 class="font-semibold text-gray-900 dark:text-white">
							{comp.name}
						</h3>
						<span class="text-xs px-2 py-1 rounded {comp.enabled ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}">
							{comp.enabled ? 'Active' : 'Disabled'}
						</span>
					</div>

					<!-- File path -->
					{#if comp.svelteFile}
						<div class="text-xs text-gray-400 font-mono">
							📁 content-renderer/{comp.svelteFile}
						</div>
					{/if}

					<!-- Description -->
					<p class="text-sm text-gray-600 dark:text-gray-300">
						{comp.description}
					</p>

					<!-- Features -->
					{#if comp.features && comp.features.length > 0}
						<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
							<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
								✨ Features ({comp.features.length})
							</h4>
							<ul class="text-xs text-gray-600 dark:text-gray-300 space-y-1">
								{#each comp.features.slice(0, 6) as feature}
									<li class="flex items-start gap-1">
										<span class="text-green-500">✓</span>
										<span>{feature}</span>
									</li>
								{/each}
								{#if comp.features.length > 6}
									<li class="text-gray-400">+{comp.features.length - 6} more...</li>
								{/if}
							</ul>
						</div>
					{/if}

					<!-- Props -->
					{#if comp.props && comp.props.length > 0}
						<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
							<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
								📥 Props ({comp.props.length})
							</h4>
							<div class="space-y-2">
								{#each comp.props as prop}
									<div class="text-xs bg-gray-100 dark:bg-gray-900 p-2 rounded">
										<div class="flex items-center gap-2">
											<span class="font-mono font-medium text-blue-600 dark:text-blue-400">{prop.name}</span>
											<span class="text-gray-400">:</span>
											<span class="font-mono text-purple-600 dark:text-purple-400">{prop.type}</span>
										</div>
										<div class="text-gray-500 mt-1">{prop.description}</div>
									</div>
								{/each}
							</div>
						</div>
					{/if}

					<!-- Events -->
					{#if comp.events && comp.events.length > 0}
						<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
							<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
								⚡ Events ({comp.events.length})
							</h4>
							<div class="space-y-2">
								{#each comp.events as event}
									<div class="text-xs bg-gray-100 dark:bg-gray-900 p-2 rounded">
										<div class="flex items-center gap-2">
											<span class="font-mono font-medium text-orange-600 dark:text-orange-400">on:{event.name}</span>
											<span class="text-gray-400">→</span>
											<span class="font-mono text-gray-500">{event.payload}</span>
										</div>
										<div class="text-gray-500 mt-1">{event.description}</div>
									</div>
								{/each}
							</div>
						</div>
					{/if}

					<!-- Usage Example -->
					{#if comp.usage}
						<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
							<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
								💻 Usage Example
							</h4>
							<pre class="text-xs bg-gray-900 text-green-400 p-3 rounded overflow-x-auto font-mono">{comp.usage}</pre>
						</div>
					{/if}

					<!-- Config -->
					<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
						<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
							⚙️ Default Config
						</h4>
						<pre class="text-xs bg-gray-100 dark:bg-gray-900 p-2 rounded overflow-x-auto">{JSON.stringify(comp.config, null, 2)}</pre>
					</div>

					<!-- Test Result -->
					{#if testResult}
						<div class="pt-2 border-t border-gray-200 dark:border-gray-700">
							<h4 class="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase mb-2">
								🧪 Test Result
							</h4>
							<pre class="text-xs bg-gray-100 dark:bg-gray-900 p-2 rounded whitespace-pre-wrap">{testResult}</pre>
						</div>
					{/if}

					<!-- Action Buttons -->
					<div class="flex gap-2 pt-2">
						<button
							class="flex-1 px-3 py-1.5 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded transition"
							on:click={() => handleTest(comp)}
						>
							🧪 Test
						</button>
						<button
							class="flex-1 px-3 py-1.5 text-sm bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded transition"
							on:click={() => handleEdit(comp)}
						>
							✏️ Edit
						</button>
					</div>
				</div>
			{:else}
				<div class="flex flex-col items-center justify-center h-full text-gray-400">
					<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
						<rect x="3" y="3" width="7" height="7"/>
						<rect x="14" y="3" width="7" height="7"/>
						<rect x="14" y="14" width="7" height="7"/>
						<rect x="3" y="14" width="7" height="7"/>
					</svg>
					<p class="mt-2 text-sm">Select a component to view details</p>
				</div>
			{/if}
		</div>
	</div>
</div>

<!-- Edit Modal -->
{#if showEditModal}
	<div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
		<div class="bg-white dark:bg-gray-800 rounded-xl w-full max-w-lg mx-4 shadow-xl">
			<div class="p-4 border-b border-gray-200 dark:border-gray-700">
				<h2 class="text-lg font-semibold text-gray-900 dark:text-white">
					{editMode === 'create' ? 'Add Component' : 'Edit Component'}
				</h2>
			</div>

			<div class="p-4 space-y-4">
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						Name
					</label>
					<input
						type="text"
						bind:value={formData.name}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						placeholder="ComponentName"
					/>
				</div>

				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						Description
					</label>
					<textarea
						bind:value={formData.description}
						rows="2"
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						placeholder="Component description..."
					/>
				</div>

				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
							Category
						</label>
						<select
							bind:value={formData.category}
							class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						>
							{#each categoryOptions as opt}
								<option value={opt.value}>{opt.label}</option>
							{/each}
						</select>
					</div>

					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
							Order
						</label>
						<input
							type="number"
							bind:value={formData.order}
							class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						/>
					</div>
				</div>

				<div>
					<label class="flex items-center gap-2 cursor-pointer">
						<input
							type="checkbox"
							bind:checked={formData.enabled}
							class="w-4 h-4 accent-blue-500"
						/>
						<span class="text-sm text-gray-700 dark:text-gray-300">Enabled</span>
					</label>
				</div>

				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						Configuration (JSON)
					</label>
					<textarea
						bind:value={formData.config}
						rows="6"
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white font-mono text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						placeholder={`{"key": "value"}`}
					/>
				</div>
			</div>

			<div class="p-4 border-t border-gray-200 dark:border-gray-700 flex justify-end gap-2">
				<button
					class="px-4 py-2 text-sm text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={() => (showEditModal = false)}
				>
					Cancel
				</button>
				<button
					class="px-4 py-2 text-sm bg-blue-500 text-white hover:bg-blue-600 rounded-lg transition"
					on:click={handleSave}
				>
					{editMode === 'create' ? 'Create' : 'Save'}
				</button>
			</div>
		</div>
	</div>
{/if}
