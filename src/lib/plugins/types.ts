/**
 * File Preview Plugin System - Type Definitions
 *
 * Reusable across:
 * - AI-Docs document preview
 * - LangGraph OSS workflow artifacts
 * - Chat file attachments
 */

import type { SvelteComponent } from 'svelte';

/**
 * File metadata for preview
 */
export interface FileInfo {
	/** Unique identifier */
	id?: string;
	/** Display filename */
	filename: string;
	/** File extension (without dot) */
	extension: string;
	/** MIME type */
	mimeType?: string;
	/** File size in bytes */
	size?: number;
	/** URL to fetch file content */
	url: string;
	/** Optional title override */
	title?: string;
}

/**
 * Plugin configuration options
 */
export interface PluginOptions {
	/** Enable/disable the plugin */
	enabled: boolean;
	/** Plugin-specific settings */
	settings?: Record<string, unknown>;
}

/**
 * Plugin metadata
 */
export interface PluginMeta {
	/** Unique plugin ID */
	id: string;
	/** Display name */
	name: string;
	/** Plugin version */
	version: string;
	/** Description */
	description: string;
	/** Author */
	author?: string;
	/** Supported file extensions (lowercase, without dot) */
	extensions: string[];
	/** Supported MIME types */
	mimeTypes?: string[];
	/** Icon (emoji or URL) */
	icon?: string;
	/** Whether plugin is built-in (cannot be uninstalled) */
	builtIn?: boolean;
}

/**
 * Props passed to viewer components
 */
export interface ViewerProps {
	/** File information */
	file: FileInfo;
	/** Plugin options */
	options?: PluginOptions;
	/** Readonly mode (default: true) */
	readonly?: boolean;
	/** Container height (CSS value) */
	height?: string;
	/** Show toolbar */
	showToolbar?: boolean;
	/** Callback when loading starts */
	onLoadStart?: () => void;
	/** Callback when loading completes */
	onLoadComplete?: () => void;
	/** Callback on error */
	onError?: (error: Error) => void;
}

/**
 * Viewer plugin definition
 */
export interface ViewerPlugin {
	/** Plugin metadata */
	meta: PluginMeta;
	/** Svelte component for rendering */
	component: typeof SvelteComponent;
	/** Check if plugin can handle this file */
	canHandle: (file: FileInfo) => boolean;
	/** Priority (higher = preferred when multiple plugins match) */
	priority?: number;
}

/**
 * Plugin registry interface
 */
export interface IPluginRegistry {
	/** Register a viewer plugin */
	register(plugin: ViewerPlugin): void;
	/** Unregister a plugin by ID */
	unregister(pluginId: string): void;
	/** Get plugin by ID */
	get(pluginId: string): ViewerPlugin | undefined;
	/** Get all registered plugins */
	getAll(): ViewerPlugin[];
	/** Find best plugin for a file */
	findPlugin(file: FileInfo): ViewerPlugin | undefined;
	/** Get plugins for an extension */
	getPluginsForExtension(extension: string): ViewerPlugin[];
	/** Enable/disable a plugin */
	setEnabled(pluginId: string, enabled: boolean): void;
	/** Check if plugin is enabled */
	isEnabled(pluginId: string): boolean;
	/** Get plugin options */
	getOptions(pluginId: string): PluginOptions;
	/** Set plugin options */
	setOptions(pluginId: string, options: Partial<PluginOptions>): void;
}

/**
 * Preview toolbar action
 */
export interface ToolbarAction {
	id: string;
	label: string;
	icon: string;
	onClick: () => void;
	disabled?: boolean;
	active?: boolean;
}

/**
 * Preview state
 */
export interface PreviewState {
	loading: boolean;
	error: string | null;
	progress: number;
	currentPage?: number;
	totalPages?: number;
	zoom?: number;
}

/**
 * Helper to extract extension from filename
 */
export function getExtension(filename: string): string {
	const parts = filename.split('.');
	return parts.length > 1 ? parts.pop()!.toLowerCase() : '';
}

/**
 * Helper to create FileInfo from URL
 */
export function createFileInfo(url: string, filename?: string): FileInfo {
	const name = filename || url.split('/').pop() || 'file';
	return {
		filename: name,
		extension: getExtension(name),
		url
	};
}
