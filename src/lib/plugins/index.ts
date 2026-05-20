/**
 * File Preview Plugin System
 *
 * A reusable plugin-based file preview system for Open WebUI.
 *
 * Usage in Svelte components:
 *
 * ```svelte
 * <script>
 *   import { FilePreview } from '$lib/plugins';
 * </script>
 *
 * <FilePreview url={fileUrl} filename="document.pdf" height="600px" />
 * ```
 *
 * Usage for LangGraph artifacts:
 *
 * ```svelte
 * <script>
 *   import { FilePreview } from '$lib/plugins';
 *
 *   // From LangGraph workflow output
 *   const artifact = { url: '/api/artifacts/123', name: 'report.xlsx' };
 * </script>
 *
 * <FilePreview url={artifact.url} filename={artifact.name} />
 * ```
 *
 * Registering custom plugins:
 *
 * ```typescript
 * import { registerPlugin } from '$lib/plugins';
 * import CustomViewer from './CustomViewer.svelte';
 *
 * registerPlugin({
 *   meta: {
 *     id: 'custom-viewer',
 *     name: 'Custom Viewer',
 *     version: '1.0.0',
 *     description: 'View custom file format',
 *     extensions: ['custom'],
 *     icon: '🔧'
 *   },
 *   component: CustomViewer,
 *   canHandle: (file) => file.extension === 'custom',
 *   priority: 100
 * });
 * ```
 */

// Main component
export { default as FilePreview } from './FilePreview.svelte';

// Types
export type {
	FileInfo,
	PluginOptions,
	PluginMeta,
	ViewerProps,
	ViewerPlugin,
	IPluginRegistry,
	ToolbarAction,
	PreviewState
} from './types';

// Type helpers
export { getExtension, createFileInfo } from './types';

// Registry
export { getPluginRegistry, registerPlugin, findPluginForFile } from './registry';

// Built-in viewers
export {
	FallbackViewer,
	ImageViewer,
	VideoViewer,
	MarkdownViewer,
	HtmlViewer,
	PdfViewer,
	DocxViewer,
	XlsxViewer,
	PptxViewer,
	CadViewer,
	builtInPlugins,
	registerBuiltInPlugins,
	getViewerByExtension
} from './viewers';
