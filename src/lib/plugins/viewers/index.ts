/**
 * Viewer Plugins Index
 *
 * Exports all built-in viewer plugins and registration function.
 */

import type { ViewerPlugin, FileInfo } from '../types';
import { registerPlugin } from '../registry';

// Import viewer components
import FallbackViewer from './FallbackViewer.svelte';
import ImageViewer from './ImageViewer.svelte';
import VideoViewer from './VideoViewer.svelte';
import MarkdownViewer from './MarkdownViewer.svelte';
import HtmlViewer from './HtmlViewer.svelte';
import PdfViewer from './PdfViewer.svelte';
import DocxViewer from './DocxViewer.svelte';
import XlsxViewer from './XlsxViewer.svelte';
import PptxViewer from './PptxViewer.svelte';
import CadViewer from './CadViewer.svelte';

// Export components for direct use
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
	CadViewer
};

/**
 * Built-in plugin definitions
 */
export const builtInPlugins: ViewerPlugin[] = [
	// Image Viewer
	{
		meta: {
			id: 'image-viewer',
			name: 'Image Viewer',
			version: '1.0.0',
			description: 'View images with zoom and pan',
			extensions: ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'bmp', 'ico'],
			mimeTypes: ['image/*'],
			icon: '🖼️',
			builtIn: true
		},
		component: ImageViewer as any,
		canHandle: (file: FileInfo) => {
			const imageExts = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'bmp', 'ico'];
			return imageExts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// Video Viewer
	{
		meta: {
			id: 'video-viewer',
			name: 'Video Player',
			version: '1.0.0',
			description: 'Play video files',
			extensions: ['mp4', 'webm', 'ogg', 'mov', 'avi', 'mkv'],
			mimeTypes: ['video/*'],
			icon: '🎬',
			builtIn: true
		},
		component: VideoViewer as any,
		canHandle: (file: FileInfo) => {
			const videoExts = ['mp4', 'webm', 'ogg', 'mov'];
			return videoExts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// Markdown Viewer
	{
		meta: {
			id: 'markdown-viewer',
			name: 'Markdown Viewer',
			version: '1.0.0',
			description: 'Render Markdown files',
			extensions: ['md', 'markdown', 'txt'],
			mimeTypes: ['text/markdown', 'text/plain'],
			icon: '📝',
			builtIn: true
		},
		component: MarkdownViewer as any,
		canHandle: (file: FileInfo) => {
			const mdExts = ['md', 'markdown'];
			return mdExts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// HTML Viewer
	{
		meta: {
			id: 'html-viewer',
			name: 'HTML Viewer',
			version: '1.0.0',
			description: 'Render HTML files in sandbox',
			extensions: ['html', 'htm'],
			mimeTypes: ['text/html'],
			icon: '🌐',
			builtIn: true
		},
		component: HtmlViewer as any,
		canHandle: (file: FileInfo) => {
			const htmlExts = ['html', 'htm'];
			return htmlExts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// PDF Viewer
	{
		meta: {
			id: 'pdf-viewer',
			name: 'PDF Viewer',
			version: '1.0.0',
			description: 'View PDF documents with navigation and zoom',
			extensions: ['pdf'],
			mimeTypes: ['application/pdf'],
			icon: '📕',
			builtIn: true
		},
		component: PdfViewer as any,
		canHandle: (file: FileInfo) => file.extension.toLowerCase() === 'pdf',
		priority: 100
	},

	// DOCX Viewer
	{
		meta: {
			id: 'docx-viewer',
			name: 'Word Document Viewer',
			version: '1.0.0',
			description: 'View Microsoft Word documents',
			extensions: ['docx'],
			mimeTypes: ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
			icon: '📘',
			builtIn: true
		},
		component: DocxViewer as any,
		canHandle: (file: FileInfo) => file.extension.toLowerCase() === 'docx',
		priority: 100
	},

	// XLSX Viewer
	{
		meta: {
			id: 'xlsx-viewer',
			name: 'Spreadsheet Viewer',
			version: '1.0.0',
			description: 'View Excel spreadsheets',
			extensions: ['xlsx', 'xls', 'csv'],
			mimeTypes: [
				'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
				'application/vnd.ms-excel',
				'text/csv'
			],
			icon: '📗',
			builtIn: true
		},
		component: XlsxViewer as any,
		canHandle: (file: FileInfo) => {
			const exts = ['xlsx', 'xls', 'csv'];
			return exts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// PPTX Viewer
	{
		meta: {
			id: 'pptx-viewer',
			name: 'Presentation Viewer',
			version: '1.0.0',
			description: 'View PowerPoint presentations',
			extensions: ['pptx', 'ppt'],
			mimeTypes: [
				'application/vnd.openxmlformats-officedocument.presentationml.presentation',
				'application/vnd.ms-powerpoint'
			],
			icon: '📙',
			builtIn: true
		},
		component: PptxViewer as any,
		canHandle: (file: FileInfo) => {
			const exts = ['pptx', 'ppt'];
			return exts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// CAD Viewer
	{
		meta: {
			id: 'cad-viewer',
			name: 'CAD Viewer',
			version: '1.0.0',
			description: 'View CAD files (DXF, DWG)',
			extensions: ['dxf', 'dwg', 'stl', 'obj'],
			mimeTypes: ['application/dxf', 'application/acad', 'model/stl'],
			icon: '📐',
			builtIn: true
		},
		component: CadViewer as any,
		canHandle: (file: FileInfo) => {
			const exts = ['dxf', 'stl', 'obj'];
			return exts.includes(file.extension.toLowerCase());
		},
		priority: 100
	},

	// Fallback Viewer (lowest priority)
	{
		meta: {
			id: 'fallback-viewer',
			name: 'Download Only',
			version: '1.0.0',
			description: 'Download files that cannot be previewed',
			extensions: ['*'],
			icon: '📄',
			builtIn: true
		},
		component: FallbackViewer as any,
		canHandle: () => true, // Matches everything as fallback
		priority: 0
	}
];

/**
 * Register all built-in plugins
 */
export function registerBuiltInPlugins(): void {
	for (const plugin of builtInPlugins) {
		registerPlugin(plugin);
	}
}

/**
 * Get viewer component by file extension
 */
export function getViewerByExtension(extension: string): typeof FallbackViewer {
	const ext = extension.toLowerCase();

	const mapping: Record<string, any> = {
		// Images
		png: ImageViewer,
		jpg: ImageViewer,
		jpeg: ImageViewer,
		gif: ImageViewer,
		webp: ImageViewer,
		svg: ImageViewer,

		// Video
		mp4: VideoViewer,
		webm: VideoViewer,
		ogg: VideoViewer,

		// Documents
		md: MarkdownViewer,
		markdown: MarkdownViewer,
		html: HtmlViewer,
		htm: HtmlViewer,
		pdf: PdfViewer,
		docx: DocxViewer,
		xlsx: XlsxViewer,
		xls: XlsxViewer,
		csv: XlsxViewer,
		pptx: PptxViewer,
		ppt: PptxViewer,

		// CAD
		dxf: CadViewer,
		stl: CadViewer,
		obj: CadViewer
	};

	return mapping[ext] || FallbackViewer;
}
