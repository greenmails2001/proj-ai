/**
 * Content Components Store
 *
 * Manages shared content renderer component configurations.
 * - Svelte store for reactive updates across all consumers
 * - Persistence via backend API (PostgreSQL) - table: ui_component_config
 * - Fallback to localStorage for offline/demo mode
 *
 * API Endpoints:
 * - GET /api/v1/ui-components/public/enabled - Get all enabled components (no auth)
 * - GET /api/v1/ui-components/public/type/{type} - Get by type (no auth)
 * - POST /api/v1/ui-components/{id} - Update component (admin auth)
 * - POST /api/v1/ui-components/{id}/toggle - Toggle enabled (admin auth)
 *
 * @version 2.0.0
 * @date 2025-12-14
 */
import { writable, derived, get } from 'svelte/store';

// ============================================================
// Content Category Type (matches types.ts)
// ============================================================

export type ContentCategory =
	| 'text'       // p, heading, blockquote
	| 'container'  // table, list, details
	| 'media'      // image, video, audio
	| 'code'       // code block, mermaid, math
	| 'inline'     // link, emphasis, code span
	| 'special';   // custom extensions

// ============================================================
// API Response Types (from backend UIComponentModel)
// ============================================================

export interface APIComponentResponse {
	id: string;
	name: string;
	component_type: string;
	description: string | null;
	version: string;
	svelte_file: string | null;
	default_props: Record<string, unknown>;
	theme_config: Record<string, unknown>;
	feature_flags: Record<string, boolean>;
	props_schema: Array<{ name: string; type: string; default: string; description: string }>;
	events_schema: Array<{ name: string; payload: string; description: string }>;
	enabled: boolean;
	is_system: boolean;
	display_order: number;
	updated_at: number;
	created_at: number;
}

// ============================================================
// Extended Types (Frontend)
// ============================================================

export interface ExtendedComponent {
	// Base fields (from ContentComponent)
	id: string;
	name: string;
	description: string;
	category: ContentCategory;
	enabled: boolean;
	order: number;
	config: Record<string, unknown>;
	createdAt?: Date;
	updatedAt?: Date;
	// Extended fields
	props?: Array<{ name: string; type: string; default: string; description: string }>;
	events?: Array<{ name: string; payload: string; description: string }>;
	features?: string[];
	usage?: string;
	svelteFile?: string;
	componentType?: string;
	version?: string;
	themeConfig?: Record<string, unknown>;
	featureFlags?: Record<string, boolean>;
	isSystem?: boolean;
}

// ============================================================
// Default Components
// ============================================================

const defaultComponents: ExtendedComponent[] = [
	{
		id: 'shared-table',
		name: 'SharedTable',
		description:
			'Unified table renderer for Trilium Notebook and Chat. Supports HTML table parsing, column sorting, CSV/JSON export, dark mode, and responsive scrolling.',
		category: 'container',
		enabled: true,
		order: 1,
		config: {
			striped: true,
			bordered: true,
			hoverable: true,
			compact: false,
			enableExport: true,
			stickyHeader: false,
			maxHeight: '400px'
		},
		props: [
			{ name: 'html', type: 'string', default: "''", description: 'Raw HTML table string to render' },
			{ name: 'config', type: 'TableConfig', default: '{}', description: 'Table configuration options' },
			{
				name: 'context',
				type: 'RenderContext',
				default: '{}',
				description: 'Rendering context (mode, theme, editable)'
			}
		],
		events: [
			{ name: 'export', payload: '{ format, data }', description: 'Fired when user exports table data' },
			{ name: 'sort', payload: '{ column, direction }', description: 'Fired when user clicks column header' },
			{ name: 'cellClick', payload: '{ row, col, value }', description: 'Fired when user clicks a cell' }
		],
		features: [
			'HTML table parsing with DOMParser',
			'Column sorting (asc/desc)',
			'Export to CSV, JSON, Excel',
			'Sticky header support',
			'Dark mode (automatic)',
			'Responsive horizontal scrolling',
			'Empty row removal',
			'Striped/bordered/hoverable styles'
		],
		usage: `<SharedTable
  html={tableHtml}
  config={{ striped: true, enableExport: true }}
  context={{ mode: 'chat', theme: 'dark' }}
  on:export={handleExport}
/>`,
		svelteFile: 'SharedTable.svelte',
		createdAt: new Date('2025-12-14'),
		updatedAt: new Date('2025-12-14')
	},
	{
		id: 'shared-codeblock',
		name: 'SharedCodeBlock',
		description:
			'Code block renderer with Shiki syntax highlighting, copy button, line numbers, code execution, and collapsible sections. Supports 100+ languages.',
		category: 'code',
		enabled: true,
		order: 2,
		config: {
			showLineNumbers: true,
			showCopyButton: true,
			showExecuteButton: false,
			collapsible: false,
			collapsed: false,
			maxHeight: '500px',
			highlightLines: []
		},
		props: [
			{ name: 'code', type: 'string', default: "''", description: 'Raw code content' },
			{
				name: 'language',
				type: 'SupportedLanguage',
				default: "'plaintext'",
				description: 'Programming language for highlighting'
			},
			{ name: 'config', type: 'CodeBlockConfig', default: '{}', description: 'Code block configuration' },
			{ name: 'context', type: 'RenderContext', default: '{}', description: 'Rendering context' }
		],
		events: [
			{ name: 'copy', payload: '{ code }', description: 'Fired when user copies code' },
			{ name: 'execute', payload: 'CodeExecutionResult', description: 'Fired after code execution (if enabled)' },
			{ name: 'toggle', payload: '{ collapsed }', description: 'Fired when collapse state changes' }
		],
		features: [
			'Shiki syntax highlighting (100+ languages)',
			'Copy to clipboard button',
			'Line numbers (optional)',
			'Line highlighting',
			'Code execution (JS/TS/Python)',
			'Collapsible blocks',
			'Dark/light theme support',
			'Language badge display',
			'Filename display'
		],
		usage: `<SharedCodeBlock
  code={codeString}
  language="typescript"
  config={{ showLineNumbers: true, highlightLines: [1, 5] }}
  context={{ mode: 'trilium', theme: 'dark' }}
  on:copy={handleCopy}
/>`,
		svelteFile: 'SharedCodeBlock.svelte',
		createdAt: new Date('2025-12-14'),
		updatedAt: new Date('2025-12-14')
	},
	{
		id: 'shared-blockquote',
		name: 'SharedBlockquote',
		description:
			'Blockquote renderer with GitHub-style alerts support. Automatically detects [!NOTE], [!TIP], [!IMPORTANT], [!WARNING], [!CAUTION] markers.',
		category: 'text',
		enabled: true,
		order: 3,
		config: {
			alertType: null,
			showIcon: true,
			showTitle: true
		},
		props: [
			{
				name: 'content',
				type: 'string',
				default: "''",
				description: 'Blockquote content (can include alert marker)'
			},
			{ name: 'config', type: 'BlockquoteConfig', default: '{}', description: 'Blockquote configuration' },
			{ name: 'context', type: 'RenderContext', default: '{}', description: 'Rendering context' }
		],
		events: [{ name: 'click', payload: '{ content }', description: 'Fired when blockquote is clicked' }],
		features: [
			'GitHub-style alerts (5 types)',
			'[!NOTE] - Blue informational',
			'[!TIP] - Green helpful tips',
			'[!IMPORTANT] - Purple important info',
			'[!WARNING] - Yellow warnings',
			'[!CAUTION] - Red critical warnings',
			'Auto-detect alert type from content',
			'Custom icons per alert type',
			'Dark mode support'
		],
		usage: `<SharedBlockquote
  content="[!WARNING] This is a warning message"
  config={{ showIcon: true }}
  context={{ theme: 'light' }}
/>`,
		svelteFile: 'SharedBlockquote.svelte',
		createdAt: new Date('2025-12-14'),
		updatedAt: new Date('2025-12-14')
	},
	{
		id: 'shared-list',
		name: 'SharedList',
		description:
			'List renderer supporting ordered lists, unordered lists, and GitHub-style task lists with interactive checkbox toggle.',
		category: 'container',
		enabled: true,
		order: 4,
		config: {
			ordered: false,
			taskList: false,
			startNumber: 1,
			nestingLevel: 0
		},
		props: [
			{ name: 'items', type: 'ListItem[] | TaskItem[]', default: '[]', description: 'Array of list items' },
			{ name: 'config', type: 'ListConfig', default: '{}', description: 'List configuration' },
			{ name: 'context', type: 'RenderContext', default: '{}', description: 'Rendering context' }
		],
		events: [
			{ name: 'toggle', payload: '{ index, checked }', description: 'Fired when task checkbox is toggled' },
			{ name: 'itemClick', payload: '{ index, item }', description: 'Fired when list item is clicked' }
		],
		features: [
			'Ordered lists (ol)',
			'Unordered lists (ul)',
			'Task lists with checkboxes',
			'Interactive checkbox toggle',
			'Nested list support',
			'Custom start number',
			'Strikethrough for completed tasks',
			'Dark mode support',
			'Keyboard navigation'
		],
		usage: `<SharedList
  items={[
    { text: 'Task 1', checked: true },
    { text: 'Task 2', checked: false }
  ]}
  config={{ taskList: true }}
  context={{ editable: true }}
  on:toggle={handleToggle}
/>`,
		svelteFile: 'SharedList.svelte',
		createdAt: new Date('2025-12-14'),
		updatedAt: new Date('2025-12-14')
	},
	{
		id: 'bpmn-artifact',
		name: 'BpmnArtifact',
		description:
			'BPMN 2.0 process diagram viewer with interactive node status visualization. Supports XML rendering, node coloring (green/yellow/red/gray), zoom controls, and export to PNG/SVG.',
		category: 'special',
		enabled: true,
		order: 5,
		config: {
			height: '500px',
			showControls: true,
			showMinimap: false
		},
		props: [
			{ name: 'bpmnXml', type: 'string', default: "''", description: 'BPMN 2.0 XML content' },
			{
				name: 'nodeStates',
				type: 'Record<string, NodeState>',
				default: '{}',
				description: 'Node state mapping for status coloring'
			},
			{ name: 'title', type: 'string', default: "'BPMN Process'", description: 'Diagram title' },
			{ name: 'height', type: 'string', default: "'500px'", description: 'Container height' },
			{ name: 'showControls', type: 'boolean', default: 'true', description: 'Show zoom/export controls' },
			{ name: 'showMinimap', type: 'boolean', default: 'false', description: 'Show minimap navigator' }
		],
		events: [
			{ name: 'loaded', payload: '{ viewer }', description: 'Fired when BPMN diagram loads successfully' },
			{ name: 'error', payload: '{ message }', description: 'Fired when rendering fails' }
		],
		features: [
			'BPMN 2.0 XML rendering via bpmn-js',
			'Node status coloring (green=success, yellow=pending, red=error, gray=unknown)',
			'Interactive tooltips on hover',
			'Zoom in/out/fit controls',
			'Export to SVG',
			'Export to PNG',
			'Dark mode support',
			'Responsive layout',
			'CDN-loaded bpmn-js (no build deps)'
		],
		usage: `<BpmnArtifact
  bpmnXml={xmlString}
  nodeStates={{
    Task_1: { status: 'Completed', color: 'green', tooltip: 'Done at 10:30 AM' },
    Task_2: { status: 'In Progress', color: 'yellow', tooltip: 'Processing...' }
  }}
  title="Approval Workflow"
  config={{ showControls: true }}
/>`,
		svelteFile: 'BpmnArtifact.svelte',
		componentType: 'bpmn-viewer',
		version: '1.0.0',
		themeConfig: {
			colors: {
				green: '#90EE90',
				yellow: '#FFD700',
				red: '#FF6B6B',
				gray: '#D3D3D3'
			}
		},
		featureFlags: {
			enableExport: true,
			enableTooltips: true,
			enableZoom: true
		},
		isSystem: false,
		createdAt: new Date('2025-12-25'),
		updatedAt: new Date('2025-12-25')
	}
];

// ============================================================
// Store
// ============================================================

const STORAGE_KEY = 'webui-content-components';
const API_BASE = '/api/v1/ui-components';

/**
 * Map API response to frontend ExtendedComponent format
 */
function mapApiToComponent(api: APIComponentResponse): ExtendedComponent {
	// Map component_type to ContentCategory
	const categoryMap: Record<string, ContentCategory> = {
		'content-table': 'container',
		'content-code': 'code',
		'content-blockquote': 'text',
		'content-list': 'container',
		'grid': 'container',
		'treegrid': 'container'
	};

	return {
		id: api.id,
		name: api.name,
		description: api.description || '',
		category: categoryMap[api.component_type] || 'text',
		enabled: api.enabled,
		order: api.display_order,
		config: api.default_props,
		props: api.props_schema,
		events: api.events_schema,
		svelteFile: api.svelte_file || undefined,
		componentType: api.component_type,
		version: api.version,
		themeConfig: api.theme_config,
		featureFlags: api.feature_flags,
		isSystem: api.is_system,
		createdAt: new Date(api.created_at * 1000),
		updatedAt: new Date(api.updated_at * 1000)
	};
}

/**
 * Map frontend component to API update format
 */
function mapComponentToApi(comp: ExtendedComponent): Partial<APIComponentResponse> {
	return {
		name: comp.name,
		description: comp.description,
		default_props: comp.config,
		theme_config: comp.themeConfig || {},
		feature_flags: comp.featureFlags || {},
		props_schema: comp.props || [],
		events_schema: comp.events || [],
		enabled: comp.enabled,
		display_order: comp.order
	};
}

function createContentComponentsStore() {
	const { subscribe, set, update } = writable<ExtendedComponent[]>([]);

	return {
		subscribe,

		/**
		 * Initialize store - load from API or localStorage
		 */
		async init() {
			try {
				// Try API first (public endpoint - no auth required)
				const response = await fetch(`${API_BASE}/public/enabled`);
				if (response.ok) {
					const data: APIComponentResponse[] = await response.json();
					if (data && data.length > 0) {
						// Filter only content-* components for this store
						const contentComponents = data
							.filter((c) => c.component_type.startsWith('content-'))
							.map(mapApiToComponent);

						if (contentComponents.length > 0) {
							set(contentComponents);
							console.log(`[contentComponents] Loaded ${contentComponents.length} components from API`);
							return;
						}
					}
				}
			} catch (e) {
				console.warn('[contentComponents] API not available, using localStorage fallback', e);
			}

			// Fallback to localStorage
			try {
				const stored = localStorage.getItem(STORAGE_KEY);
				if (stored) {
					const parsed = JSON.parse(stored);
					set(parsed);
					console.log(`[contentComponents] Loaded ${parsed.length} components from localStorage`);
				} else {
					set(defaultComponents);
					this.saveToStorage(defaultComponents);
					console.log('[contentComponents] Using default components');
				}
			} catch (e) {
				console.error('[contentComponents] Failed to load from localStorage:', e);
				set(defaultComponents);
			}
		},

		/**
		 * Refresh from API
		 */
		async refresh() {
			await this.init();
		},

		/**
		 * Save component to API (requires auth token)
		 */
		async saveToApi(id: string, updates: Partial<ExtendedComponent>, token?: string): Promise<boolean> {
			try {
				const headers: Record<string, string> = {
					'Content-Type': 'application/json'
				};
				if (token) {
					headers['Authorization'] = `Bearer ${token}`;
				}

				const response = await fetch(`${API_BASE}/${id}`, {
					method: 'PUT',
					headers,
					body: JSON.stringify(mapComponentToApi(updates as ExtendedComponent))
				});

				if (response.ok) {
					console.log(`[contentComponents] Saved component ${id} to API`);
					return true;
				} else {
					console.warn(`[contentComponents] API save failed: ${response.status}`);
					return false;
				}
			} catch (e) {
				console.error('[contentComponents] API save error:', e);
				return false;
			}
		},

		/**
		 * Save to localStorage only
		 */
		saveToStorage(components: ExtendedComponent[]) {
			try {
				localStorage.setItem(STORAGE_KEY, JSON.stringify(components));
			} catch (e) {
				console.error('[contentComponents] Failed to save to localStorage:', e);
			}
		},

		/**
		 * Toggle component enabled state via API
		 */
		async toggleEnabled(id: string, token?: string): Promise<boolean> {
			// Optimistic update
			let newEnabled = false;
			update((current) => {
				return current.map((c) => {
					if (c.id === id) {
						newEnabled = !c.enabled;
						return { ...c, enabled: newEnabled, updatedAt: new Date() };
					}
					return c;
				});
			});

			// Try API update
			try {
				const headers: Record<string, string> = {};
				if (token) {
					headers['Authorization'] = `Bearer ${token}`;
				}

				const response = await fetch(`${API_BASE}/${id}/toggle`, {
					method: 'POST',
					headers
				});

				if (response.ok) {
					console.log(`[contentComponents] Toggled ${id} to ${newEnabled}`);
					return true;
				}
			} catch (e) {
				console.warn('[contentComponents] API toggle failed, keeping local change');
			}

			// Save to localStorage as fallback
			const current = get({ subscribe });
			this.saveToStorage(current);
			return false;
		},

		/**
		 * Update a single component
		 */
		async updateComponent(id: string, updates: Partial<ExtendedComponent>, token?: string) {
			// Optimistic update
			update((current) => {
				return current.map((c) =>
					c.id === id ? { ...c, ...updates, updatedAt: new Date() } : c
				);
			});

			// Try API save
			await this.saveToApi(id, updates, token);

			// Always save to localStorage as backup
			const current = get({ subscribe });
			this.saveToStorage(current);
		},

		/**
		 * Update component config only
		 */
		async updateConfig(id: string, config: Record<string, unknown>, token?: string) {
			await this.updateComponent(id, { config }, token);
		},

		/**
		 * Add new component (requires API for DB persistence)
		 */
		async addComponent(component: ExtendedComponent, token?: string) {
			const newComponent = { ...component, createdAt: new Date(), updatedAt: new Date() };

			update((current) => [...current, newComponent]);

			// Save to localStorage
			const current = get({ subscribe });
			this.saveToStorage(current);

			console.log('[contentComponents] Added component locally. API creation requires admin action.');
		},

		/**
		 * Delete component (local only - DB requires admin)
		 */
		async deleteComponent(id: string) {
			update((current) => current.filter((c) => c.id !== id));

			const current = get({ subscribe });
			this.saveToStorage(current);

			console.log('[contentComponents] Deleted component locally. API deletion requires admin action.');
		},

		/**
		 * Reset to defaults (reload from API or use built-in defaults)
		 */
		async resetToDefaults() {
			// Try to reload from API first
			try {
				const response = await fetch(`${API_BASE}/public/enabled`);
				if (response.ok) {
					const data: APIComponentResponse[] = await response.json();
					const contentComponents = data
						.filter((c) => c.component_type.startsWith('content-'))
						.map(mapApiToComponent);

					if (contentComponents.length > 0) {
						set(contentComponents);
						this.saveToStorage(contentComponents);
						console.log('[contentComponents] Reset to API defaults');
						return;
					}
				}
			} catch (e) {
				console.warn('[contentComponents] Could not reload from API');
			}

			// Fall back to built-in defaults
			set(defaultComponents);
			this.saveToStorage(defaultComponents);
			console.log('[contentComponents] Reset to built-in defaults');
		},

		/**
		 * Get component by ID
		 */
		getById(id: string): ExtendedComponent | undefined {
			const current = get({ subscribe });
			return current.find((c) => c.id === id);
		},

		/**
		 * Get component by name
		 */
		getByName(name: string): ExtendedComponent | undefined {
			const current = get({ subscribe });
			return current.find((c) => c.name === name);
		},

		/**
		 * Get enabled components only
		 */
		getEnabled(): ExtendedComponent[] {
			const current = get({ subscribe });
			return current.filter((c) => c.enabled).sort((a, b) => a.order - b.order);
		},

		/**
		 * Get component config by name
		 */
		getConfig(name: string): Record<string, unknown> | undefined {
			const current = get({ subscribe });
			const component = current.find((c) => c.name === name && c.enabled);
			return component?.config;
		},

		/**
		 * Check if a feature is enabled for a component
		 */
		isFeatureEnabled(componentName: string, featureName: string): boolean {
			const component = this.getByName(componentName);
			return component?.featureFlags?.[featureName] ?? false;
		}
	};
}

export const contentComponents = createContentComponentsStore();

// ============================================================
// Derived Stores
// ============================================================

/**
 * Only enabled components, sorted by order
 */
export const enabledComponents = derived(contentComponents, ($components) =>
	$components.filter((c) => c.enabled).sort((a, b) => a.order - b.order)
);

/**
 * Component configs indexed by name
 */
export const componentConfigs = derived(contentComponents, ($components) => {
	const configs: Record<string, Record<string, unknown>> = {};
	$components
		.filter((c) => c.enabled)
		.forEach((c) => {
			configs[c.name] = c.config;
		});
	return configs;
});

/**
 * Table config specifically
 */
export const tableConfig = derived(contentComponents, ($components) => {
	const table = $components.find((c) => c.name === 'SharedTable' && c.enabled);
	return table?.config ?? {
		striped: true,
		bordered: true,
		hoverable: true,
		enableExport: true
	};
});

/**
 * CodeBlock config specifically
 */
export const codeBlockConfig = derived(contentComponents, ($components) => {
	const codeBlock = $components.find((c) => c.name === 'SharedCodeBlock' && c.enabled);
	return codeBlock?.config ?? {
		showLineNumbers: true,
		showCopyButton: true
	};
});

/**
 * Blockquote config specifically
 */
export const blockquoteConfig = derived(contentComponents, ($components) => {
	const blockquote = $components.find((c) => c.name === 'SharedBlockquote' && c.enabled);
	return blockquote?.config ?? {
		showIcon: true,
		showTitle: true
	};
});

/**
 * List config specifically
 */
export const listConfig = derived(contentComponents, ($components) => {
	const list = $components.find((c) => c.name === 'SharedList' && c.enabled);
	return list?.config ?? {
		ordered: false,
		taskList: false
	};
});
