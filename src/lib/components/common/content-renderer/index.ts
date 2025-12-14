/**
 * Shared Content Renderer - Main Entry Point
 *
 * Unified content rendering components for:
 * - Trilium Notebook (TriliumPageEditor)
 * - Chat Messages (Markdown/MarkdownTokens)
 *
 * @version 1.0.0
 * @date 2025-12-14
 */

// ============================================================
// Components
// ============================================================

export { default as SharedTable } from './SharedTable.svelte';
export { default as SharedCodeBlock } from './SharedCodeBlock.svelte';
export { default as SharedBlockquote } from './SharedBlockquote.svelte';
export { default as SharedList } from './SharedList.svelte';

// ============================================================
// Types
// ============================================================

export type {
	// Table types
	TableColumn,
	TableExportOptions,
	TableConfig,

	// Code block types
	CodeBlockConfig,
	CodeExecutionResult,
	SupportedLanguage,

	// Blockquote types
	AlertType,
	BlockquoteConfig,

	// List types
	ListConfig,
	TaskItem,

	// Image types
	ImageConfig,

	// Link types
	LinkConfig,

	// Heading types
	HeadingConfig,

	// Special renderers
	MermaidConfig,
	MathConfig,

	// Registry
	ContentComponent,
	ContentCategory,
	ContentComponentRegistry,

	// Theme
	ContentTheme,

	// Context
	RenderContext
} from './types';

// ============================================================
// Default Factories
// ============================================================

export {
	getDefaultTableConfig,
	getDefaultCodeBlockConfig,
	getDefaultRenderContext
} from './types';

// ============================================================
// CSS Theme Variables (for injection)
// ============================================================

export const contentRendererCSSVariables = `
/* Shared Content Renderer CSS Variables */
:root {
	/* Text colors */
	--color-text-primary: #111827;
	--color-text-secondary: #4b5563;
	--color-text-muted: #9ca3af;

	/* Backgrounds */
	--color-bg-primary: #ffffff;
	--color-bg-secondary: #f9fafb;
	--color-bg-code: #f8f9fa;
	--color-bg-code-header: #f3f4f6;
	--color-bg-blockquote: #f9fafb;
	--color-bg-table-header: #f3f4f6;
	--color-bg-table-stripe: #f9fafb;
	--color-bg-hover: #e5e7eb;
	--color-bg-highlight: rgba(255, 235, 59, 0.2);
	--color-bg-badge: #e5e7eb;
	--color-bg-line-numbers: #f3f4f6;

	/* Borders */
	--color-border-light: #e5e7eb;
	--color-border-table: #d1d5db;
	--color-border-blockquote: #d1d5db;

	/* Primary colors */
	--color-primary: #3b82f6;
	--color-primary-light: #60a5fa;

	/* Scrollbar */
	--color-scrollbar-thumb: #9ca3af;
	--color-scrollbar-track: #f3f4f6;

	/* Alert colors */
	--color-alert-note-border: #93c5fd;
	--color-alert-note-bg: #eff6ff;
	--color-alert-note-header: #dbeafe;
	--color-alert-note-text: #1d4ed8;
	--color-alert-note-content: #1e40af;

	--color-alert-tip-border: #86efac;
	--color-alert-tip-bg: #f0fdf4;
	--color-alert-tip-header: #dcfce7;
	--color-alert-tip-text: #15803d;
	--color-alert-tip-content: #166534;

	--color-alert-important-border: #c4b5fd;
	--color-alert-important-bg: #f5f3ff;
	--color-alert-important-header: #ede9fe;
	--color-alert-important-text: #7c3aed;
	--color-alert-important-content: #6d28d9;

	--color-alert-warning-border: #fcd34d;
	--color-alert-warning-bg: #fffbeb;
	--color-alert-warning-header: #fef3c7;
	--color-alert-warning-text: #b45309;
	--color-alert-warning-content: #92400e;

	--color-alert-caution-border: #fca5a5;
	--color-alert-caution-bg: #fef2f2;
	--color-alert-caution-header: #fee2e2;
	--color-alert-caution-text: #dc2626;
	--color-alert-caution-content: #b91c1c;
}

/* Dark theme overrides */
.dark, [data-theme="dark"] {
	--color-text-primary: #f9fafb;
	--color-text-secondary: #9ca3af;
	--color-text-muted: #6b7280;

	--color-bg-primary: #111827;
	--color-bg-secondary: #1f2937;
	--color-bg-code: #111827;
	--color-bg-code-header: #1f2937;
	--color-bg-blockquote: #1f2937;
	--color-bg-table-header: #374151;
	--color-bg-table-stripe: #1f2937;
	--color-bg-hover: #374151;
	--color-bg-badge: #374151;
	--color-bg-line-numbers: #1f2937;

	--color-border-light: #374151;
	--color-border-table: #4b5563;
	--color-border-blockquote: #4b5563;

	--color-primary: #60a5fa;
	--color-primary-light: #93c5fd;

	--color-scrollbar-thumb: #4b5563;
	--color-scrollbar-track: #1f2937;
}
`;

// ============================================================
// Utility Functions
// ============================================================

/**
 * Inject CSS variables for content renderer
 */
export function injectContentRendererStyles(): void {
	const styleId = 'shared-content-renderer-styles';
	if (typeof document === 'undefined') return;
	if (document.getElementById(styleId)) return;

	const style = document.createElement('style');
	style.id = styleId;
	style.textContent = contentRendererCSSVariables;
	document.head.appendChild(style);
}

/**
 * Clean empty table rows from HTML
 * Removes rows where all cells are empty
 */
export function cleanEmptyTableRows(html: string): string {
	if (!html || !html.includes('<table')) return html;

	const parser = new DOMParser();
	const doc = parser.parseFromString(html, 'text/html');
	const tables = doc.querySelectorAll('table');

	tables.forEach((table) => {
		const rows = table.querySelectorAll('tr');
		rows.forEach((row) => {
			const cells = row.querySelectorAll('td, th');
			let allEmpty = true;
			cells.forEach((cell) => {
				const text = cell.textContent?.trim() || '';
				if (text.length > 0) {
					allEmpty = false;
				}
			});
			if (allEmpty && cells.length > 0) {
				row.remove();
			}
		});
	});

	return doc.body.innerHTML;
}

/**
 * Escape HTML entities
 */
export function escapeHtml(text: string): string {
	return text
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;')
		.replace(/"/g, '&quot;')
		.replace(/'/g, '&#039;');
}

/**
 * Detect if content is likely markdown
 */
export function isMarkdownContent(text: string): boolean {
	const markdownPatterns = [
		/^#{1,6}\s/m, // Headers
		/^\s*[-*+]\s/m, // Unordered lists
		/^\s*\d+\.\s/m, // Ordered lists
		/```[\s\S]*?```/m, // Code blocks
		/\[.+?\]\(.+?\)/, // Links
		/!\[.*?\]\(.+?\)/, // Images
		/^\s*>\s/m, // Blockquotes
		/\*\*[\s\S]+?\*\*/, // Bold
		/__[\s\S]+?__/, // Bold alt
		/\*[\s\S]+?\*/, // Italic
		/_[\s\S]+?_/, // Italic alt
		/~~[\s\S]+?~~/, // Strikethrough
		/^\s*\[([ xX])\]\s/m // Task lists
	];

	return markdownPatterns.some((pattern) => pattern.test(text));
}

/**
 * Parse GitHub-style alert from text
 */
export function parseGitHubAlert(text: string): { type: string; content: string } | null {
	const alertPattern = /^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*([\s\S]*)$/i;
	const match = text.trim().match(alertPattern);

	if (match) {
		return {
			type: match[1].toLowerCase(),
			content: match[2].trim()
		};
	}

	return null;
}
