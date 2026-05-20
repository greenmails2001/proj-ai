/**
 * File Preview Plugin Registry
 *
 * Singleton registry for managing viewer plugins.
 * Supports dynamic registration, priority-based selection,
 * and persistent enable/disable state.
 */

import type {
	ViewerPlugin,
	IPluginRegistry,
	FileInfo,
	PluginOptions
} from './types';

const STORAGE_KEY = 'webui_plugin_options';

// Check if we're in browser
const isBrowser = typeof window !== 'undefined' && typeof localStorage !== 'undefined';

class PluginRegistry implements IPluginRegistry {
	private plugins: Map<string, ViewerPlugin> = new Map();
	private options: Map<string, PluginOptions> = new Map();
	private extensionIndex: Map<string, Set<string>> = new Map();

	constructor() {
		if (isBrowser) {
			this.loadOptions();
		}
	}

	/**
	 * Register a viewer plugin
	 */
	register(plugin: ViewerPlugin): void {
		const { id } = plugin.meta;

		if (this.plugins.has(id)) {
			console.warn(`Plugin "${id}" is already registered. Overwriting.`);
		}

		this.plugins.set(id, plugin);

		// Index by extensions for fast lookup
		for (const ext of plugin.meta.extensions) {
			const extLower = ext.toLowerCase();
			if (!this.extensionIndex.has(extLower)) {
				this.extensionIndex.set(extLower, new Set());
			}
			this.extensionIndex.get(extLower)!.add(id);
		}

		// Initialize options if not exists
		if (!this.options.has(id)) {
			this.options.set(id, { enabled: true });
		}

		console.debug(`Plugin registered: ${plugin.meta.name} v${plugin.meta.version}`);
	}

	/**
	 * Unregister a plugin by ID
	 */
	unregister(pluginId: string): void {
		const plugin = this.plugins.get(pluginId);
		if (!plugin) return;

		// Prevent unregistering built-in plugins
		if (plugin.meta.builtIn) {
			console.warn(`Cannot unregister built-in plugin: ${pluginId}`);
			return;
		}

		// Remove from extension index
		for (const ext of plugin.meta.extensions) {
			this.extensionIndex.get(ext.toLowerCase())?.delete(pluginId);
		}

		this.plugins.delete(pluginId);
		console.debug(`Plugin unregistered: ${pluginId}`);
	}

	/**
	 * Get plugin by ID
	 */
	get(pluginId: string): ViewerPlugin | undefined {
		return this.plugins.get(pluginId);
	}

	/**
	 * Get all registered plugins
	 */
	getAll(): ViewerPlugin[] {
		return Array.from(this.plugins.values());
	}

	/**
	 * Find the best plugin for a file
	 */
	findPlugin(file: FileInfo): ViewerPlugin | undefined {
		const candidates = this.getPluginsForExtension(file.extension);

		// Filter to enabled plugins that can handle the file
		const eligible = candidates.filter(
			(p) => this.isEnabled(p.meta.id) && p.canHandle(file)
		);

		if (eligible.length === 0) return undefined;

		// Sort by priority (descending) and return highest
		eligible.sort((a, b) => (b.priority ?? 0) - (a.priority ?? 0));
		return eligible[0];
	}

	/**
	 * Get plugins that support an extension
	 */
	getPluginsForExtension(extension: string): ViewerPlugin[] {
		const extLower = extension.toLowerCase();
		const pluginIds = this.extensionIndex.get(extLower);

		if (!pluginIds) return [];

		return Array.from(pluginIds)
			.map((id) => this.plugins.get(id))
			.filter((p): p is ViewerPlugin => p !== undefined);
	}

	/**
	 * Enable or disable a plugin
	 */
	setEnabled(pluginId: string, enabled: boolean): void {
		const options = this.options.get(pluginId) ?? { enabled: true };
		options.enabled = enabled;
		this.options.set(pluginId, options);
		this.saveOptions();
	}

	/**
	 * Check if plugin is enabled
	 */
	isEnabled(pluginId: string): boolean {
		return this.options.get(pluginId)?.enabled ?? true;
	}

	/**
	 * Get plugin options
	 */
	getOptions(pluginId: string): PluginOptions {
		return this.options.get(pluginId) ?? { enabled: true };
	}

	/**
	 * Set plugin options
	 */
	setOptions(pluginId: string, options: Partial<PluginOptions>): void {
		const current = this.options.get(pluginId) ?? { enabled: true };
		this.options.set(pluginId, { ...current, ...options });
		this.saveOptions();
	}

	/**
	 * Load options from localStorage
	 */
	private loadOptions(): void {
		if (!isBrowser) return;
		try {
			const stored = localStorage.getItem(STORAGE_KEY);
			if (stored) {
				const parsed = JSON.parse(stored) as Record<string, PluginOptions>;
				for (const [id, opts] of Object.entries(parsed)) {
					this.options.set(id, opts);
				}
			}
		} catch (e) {
			console.warn('Failed to load plugin options:', e);
		}
	}

	/**
	 * Save options to localStorage
	 */
	private saveOptions(): void {
		if (!isBrowser) return;
		try {
			const obj: Record<string, PluginOptions> = {};
			for (const [id, opts] of this.options) {
				obj[id] = opts;
			}
			localStorage.setItem(STORAGE_KEY, JSON.stringify(obj));
		} catch (e) {
			console.warn('Failed to save plugin options:', e);
		}
	}

	/**
	 * Get registry statistics
	 */
	getStats(): { total: number; enabled: number; extensions: number } {
		const enabled = Array.from(this.plugins.keys()).filter((id) =>
			this.isEnabled(id)
		).length;
		return {
			total: this.plugins.size,
			enabled,
			extensions: this.extensionIndex.size
		};
	}
}

// Singleton instance
let registryInstance: PluginRegistry | null = null;

/**
 * Get the plugin registry singleton
 */
export function getPluginRegistry(): PluginRegistry {
	if (!registryInstance) {
		registryInstance = new PluginRegistry();
	}
	return registryInstance;
}

/**
 * Register a plugin (convenience function)
 */
export function registerPlugin(plugin: ViewerPlugin): void {
	getPluginRegistry().register(plugin);
}

/**
 * Find plugin for file (convenience function)
 */
export function findPluginForFile(file: FileInfo): ViewerPlugin | undefined {
	return getPluginRegistry().findPlugin(file);
}

export default getPluginRegistry;
