/**
 * UI Component Config Loader
 *
 * Fetches component configuration from database and provides
 * merged props for WebUIGrid and WebUITreeGrid components.
 *
 * @version 1.0.0
 */

import { writable, get, type Writable } from 'svelte/store';

// ==================== Types ====================

export interface UIComponentConfig {
	id: string;
	name: string;
	component_type: 'grid' | 'treegrid';
	version: string;
	description?: string;
	default_props: Record<string, any>;
	theme_config: Record<string, any>;
	feature_flags: Record<string, boolean>;
	props_schema: Array<{ name: string; type: string; default: any; description: string }>;
	events_schema: Array<{ name: string; description: string }>;
	enabled: boolean;
	is_system: boolean;
	created_at?: string;
	updated_at?: string;
}

export interface ConfigLoaderState {
	configs: Map<string, UIComponentConfig>;
	loading: boolean;
	error: string | null;
	lastFetch: number | null;
}

// ==================== Constants ====================

const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes
const API_BASE = '/api/v1/ui-components';

// ==================== Store ====================

const initialState: ConfigLoaderState = {
	configs: new Map(),
	loading: false,
	error: null,
	lastFetch: null
};

export const configStore: Writable<ConfigLoaderState> = writable(initialState);

// ==================== API Functions ====================

/**
 * Fetch all UI component configurations from the database
 */
export async function fetchAllConfigs(): Promise<UIComponentConfig[]> {
	const state = get(configStore);

	// Return cached if fresh enough
	if (state.lastFetch && Date.now() - state.lastFetch < CACHE_DURATION && state.configs.size > 0) {
		return Array.from(state.configs.values());
	}

	configStore.update((s) => ({ ...s, loading: true, error: null }));

	try {
		const response = await fetch(API_BASE, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			if (response.status === 401) {
				throw new Error('Authentication required');
			}
			throw new Error(`HTTP ${response.status}: ${response.statusText}`);
		}

		const configs: UIComponentConfig[] = await response.json();

		// Update store with new configs
		const configMap = new Map<string, UIComponentConfig>();
		configs.forEach((config) => {
			configMap.set(config.id, config);
			// Also index by component_type for easy lookup
			configMap.set(`type:${config.component_type}`, config);
		});

		configStore.update((s) => ({
			...s,
			configs: configMap,
			loading: false,
			lastFetch: Date.now()
		}));

		return configs;
	} catch (error) {
		const errorMsg = error instanceof Error ? error.message : 'Failed to fetch configs';
		configStore.update((s) => ({ ...s, loading: false, error: errorMsg }));
		console.warn('UIConfigLoader: Failed to fetch configs:', errorMsg);
		return [];
	}
}

/**
 * Fetch configuration for a specific component by ID
 */
export async function fetchConfigById(id: string): Promise<UIComponentConfig | null> {
	const state = get(configStore);

	// Return cached if available
	if (state.configs.has(id)) {
		return state.configs.get(id)!;
	}

	try {
		const response = await fetch(`${API_BASE}/${id}`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			if (response.status === 404) {
				return null;
			}
			throw new Error(`HTTP ${response.status}`);
		}

		const config: UIComponentConfig = await response.json();

		// Update store
		configStore.update((s) => {
			s.configs.set(config.id, config);
			s.configs.set(`type:${config.component_type}`, config);
			return s;
		});

		return config;
	} catch (error) {
		console.warn(`UIConfigLoader: Failed to fetch config ${id}:`, error);
		return null;
	}
}

/**
 * Fetch configuration by component type (grid or treegrid)
 */
export async function fetchConfigByType(
	componentType: 'grid' | 'treegrid'
): Promise<UIComponentConfig | null> {
	const state = get(configStore);

	// Return cached if available
	const cacheKey = `type:${componentType}`;
	if (state.configs.has(cacheKey)) {
		return state.configs.get(cacheKey)!;
	}

	try {
		const response = await fetch(`${API_BASE}/type/${componentType}`, {
			method: 'GET',
			headers: {
				'Content-Type': 'application/json'
			},
			credentials: 'include'
		});

		if (!response.ok) {
			if (response.status === 404) {
				return null;
			}
			throw new Error(`HTTP ${response.status}`);
		}

		const config: UIComponentConfig = await response.json();

		// Update store
		configStore.update((s) => {
			s.configs.set(config.id, config);
			s.configs.set(cacheKey, config);
			return s;
		});

		return config;
	} catch (error) {
		console.warn(`UIConfigLoader: Failed to fetch config for type ${componentType}:`, error);
		return null;
	}
}

// ==================== Prop Merging Utilities ====================

/**
 * Default props for WebUIGrid when database config is not available
 */
export const DEFAULT_GRID_PROPS = {
	rowHeight: 36,
	headerHeight: 40,
	height: '400px',
	rowSelection: 'single' as const,
	persistState: true,
	preserveState: true,
	scrollDebounce: 100,
	loading: false
};

/**
 * Default props for WebUITreeGrid when database config is not available
 */
export const DEFAULT_TREEGRID_PROPS = {
	rowHeight: 36,
	headerHeight: 40,
	height: '400px',
	indentSize: 24,
	defaultExpandLevel: 2,
	showIcons: true,
	useSvgIcons: false,
	persistState: true,
	rowSelection: 'single' as const,
	enableTypeAhead: true,
	typeAheadDelay: 300,
	showBreadcrumb: true,
	accentColor: '#3b82f6',
	loading: false
};

/**
 * Merge database config with component props
 * Props passed directly to component take precedence over database config
 */
export function mergeGridProps(
	dbConfig: UIComponentConfig | null,
	componentProps: Record<string, any>
): Record<string, any> {
	const defaults = DEFAULT_GRID_PROPS;
	const dbProps = dbConfig?.default_props || {};
	const themeConfig = dbConfig?.theme_config || {};
	const featureFlags = dbConfig?.feature_flags || {};

	// Merge order: defaults < dbConfig < componentProps
	return {
		...defaults,
		...dbProps,
		...componentProps,
		// Special handling for theme
		_themeConfig: themeConfig,
		_featureFlags: featureFlags,
		_configId: dbConfig?.id,
		_configVersion: dbConfig?.version
	};
}

/**
 * Merge database config with tree grid props
 */
export function mergeTreeGridProps(
	dbConfig: UIComponentConfig | null,
	componentProps: Record<string, any>
): Record<string, any> {
	const defaults = DEFAULT_TREEGRID_PROPS;
	const dbProps = dbConfig?.default_props || {};
	const themeConfig = dbConfig?.theme_config || {};
	const featureFlags = dbConfig?.feature_flags || {};

	return {
		...defaults,
		...dbProps,
		...componentProps,
		_themeConfig: themeConfig,
		_featureFlags: featureFlags,
		_configId: dbConfig?.id,
		_configVersion: dbConfig?.version
	};
}

// ==================== Cache Management ====================

/**
 * Clear the config cache (force re-fetch on next request)
 */
export function clearConfigCache(): void {
	configStore.update((s) => ({
		...s,
		configs: new Map(),
		lastFetch: null
	}));
}

/**
 * Invalidate cache for a specific config
 */
export function invalidateConfig(id: string): void {
	configStore.update((s) => {
		s.configs.delete(id);
		return s;
	});
}

// ==================== Config Update Broadcast ====================

/**
 * Store to broadcast config updates to all listening components.
 * Components using useDbConfig can subscribe to this to know when to refresh.
 */
export interface ConfigUpdateEvent {
	componentType: 'grid' | 'treegrid';
	configId: string;
	timestamp: number;
}

const configUpdateStore = writable<ConfigUpdateEvent | null>(null);

/**
 * Subscribe to config updates.
 * Components should call this to refresh when admin saves config.
 */
export const onConfigUpdate = {
	subscribe: configUpdateStore.subscribe
};

/**
 * Notify all components that a config has been updated.
 * Call this from Admin UI after saving config.
 */
export function notifyConfigUpdate(componentType: 'grid' | 'treegrid', configId: string): void {
	// Clear cache first
	clearConfigCache();

	// Broadcast update event
	configUpdateStore.set({
		componentType,
		configId,
		timestamp: Date.now()
	});
}

/**
 * Force refresh config and notify all components.
 * Returns the updated config.
 */
export async function refreshAndNotify(
	componentType: 'grid' | 'treegrid'
): Promise<UIComponentConfig | null> {
	clearConfigCache();
	const config = await fetchConfigByType(componentType);
	if (config) {
		configUpdateStore.set({
			componentType,
			configId: config.id,
			timestamp: Date.now()
		});
	}
	return config;
}

// ==================== Reactive Loading ====================

/**
 * Create a reactive config loader for a specific component type
 * Returns a derived store that auto-fetches config
 */
export function createConfigLoader(componentType: 'grid' | 'treegrid') {
	const loading = writable(true);
	const config = writable<UIComponentConfig | null>(null);
	const error = writable<string | null>(null);

	// Auto-fetch on creation
	fetchConfigByType(componentType)
		.then((cfg) => {
			config.set(cfg);
			loading.set(false);
		})
		.catch((err) => {
			error.set(err.message);
			loading.set(false);
		});

	return {
		loading,
		config,
		error,
		refresh: async () => {
			loading.set(true);
			clearConfigCache();
			const cfg = await fetchConfigByType(componentType);
			config.set(cfg);
			loading.set(false);
		}
	};
}
