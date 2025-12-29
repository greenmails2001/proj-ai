/**
 * Shared Content Renderer - Type Definitions
 *
 * Common types for content rendering components used by both:
 * - Trilium Notebook (TriliumPageEditor)
 * - Chat Messages (Markdown/MarkdownTokens)
 *
 * @version 1.0.0
 * @date 2025-12-14
 */

// ============================================================
// Table Types
// ============================================================

export interface TableColumn {
	name: string;
	type: 'string' | 'number' | 'date' | 'boolean';
	width?: string;
}

export interface TableExportOptions {
	filename?: string;
	format: 'csv' | 'json' | 'excel';
	includeHeaders?: boolean;
}

export interface TableConfig {
	striped?: boolean;
	bordered?: boolean;
	hoverable?: boolean;
	compact?: boolean;
	stickyHeader?: boolean;
	maxHeight?: string;
	enableExport?: boolean;
	enableSearch?: boolean;
}

// ============================================================
// Code Block Types
// ============================================================

export interface CodeBlockConfig {
	language?: string;
	filename?: string;
	showLineNumbers?: boolean;
	showCopyButton?: boolean;
	showExecuteButton?: boolean;
	showSaveButton?: boolean;
	highlightLines?: number[];
	maxHeight?: string;
	collapsible?: boolean;
	collapsed?: boolean;
}

export interface CodeExecutionResult {
	success: boolean;
	output?: string;
	error?: string;
	executionTime?: number;
}

export type SupportedLanguage =
	| 'javascript' | 'typescript' | 'python' | 'py' | 'sql' | 'bash' | 'shell'
	| 'json' | 'yaml' | 'xml' | 'html' | 'css' | 'scss'
	| 'java' | 'c' | 'cpp' | 'csharp' | 'go' | 'rust' | 'ruby' | 'php'
	| 'markdown' | 'mermaid' | 'vega' | 'vega-lite' | 'plaintext'
	| 'svg' | string; // Allow any string for flexibility

// ============================================================
// Blockquote Types
// ============================================================

export type AlertType = 'note' | 'tip' | 'important' | 'warning' | 'caution';

export interface BlockquoteConfig {
	alertType?: AlertType;
	collapsible?: boolean;
	collapsed?: boolean;
	title?: string;
}

// ============================================================
// List Types
// ============================================================

export interface ListConfig {
	ordered?: boolean;
	startNumber?: number;
	taskList?: boolean;
	nested?: boolean;
}

export interface TaskItem {
	text: string;
	checked: boolean;
	id?: string;
}

// ============================================================
// Image Types
// ============================================================

export interface ImageConfig {
	alt?: string;
	title?: string;
	width?: string;
	height?: string;
	lazy?: boolean;
	lightbox?: boolean;
	caption?: string;
}

// ============================================================
// Link Types
// ============================================================

export interface LinkConfig {
	external?: boolean;
	newTab?: boolean;
	showFavicon?: boolean;
	showPreview?: boolean;
}

// ============================================================
// Heading Types
// ============================================================

export interface HeadingConfig {
	level: 1 | 2 | 3 | 4 | 5 | 6;
	id?: string;
	showAnchor?: boolean;
}

// ============================================================
// Special Renderers
// ============================================================

export interface MermaidConfig {
	theme?: 'default' | 'dark' | 'forest' | 'neutral';
	width?: string;
	height?: string;
}

export interface MathConfig {
	displayMode?: boolean;
	throwOnError?: boolean;
}

// ============================================================
// Content Component Registry
// ============================================================

export interface ContentComponent {
	id: string;
	name: string;
	description: string;
	category: ContentCategory;
	enabled: boolean;
	order: number;
	config: Record<string, any>;
	createdAt: Date;
	updatedAt: Date;
}

export type ContentCategory =
	| 'text'       // p, heading, blockquote
	| 'container'  // table, list, details
	| 'media'      // image, video, audio
	| 'code'       // code block, mermaid, math
	| 'inline'     // link, emphasis, code span
	| 'special';   // custom extensions

export interface ContentComponentRegistry {
	components: ContentComponent[];
	version: string;
	lastSync: Date;
}

// ============================================================
// Theme Integration
// ============================================================

export interface ContentTheme {
	// Text colors
	textPrimary: string;
	textSecondary: string;
	textMuted: string;

	// Backgrounds
	bgPrimary: string;
	bgSecondary: string;
	bgCode: string;
	bgBlockquote: string;
	bgTableHeader: string;
	bgTableStripe: string;

	// Borders
	borderDefault: string;
	borderLight: string;
	borderTable: string;

	// Accents
	linkColor: string;
	linkHoverColor: string;
	codeText: string;

	// Alert colors
	alertNote: string;
	alertTip: string;
	alertWarning: string;
	alertCaution: string;
	alertImportant: string;
}

// ============================================================
// Render Context
// ============================================================

export interface RenderContext {
	mode: 'trilium' | 'chat' | 'preview';
	theme: 'light' | 'dark';
	editable: boolean;
	enableExecution?: boolean;
	enableExport?: boolean;
	onLinkClick?: (url: string) => void;
	onTaskToggle?: (id: string, checked: boolean) => void;
	onCodeExecute?: (code: string, lang: string) => Promise<CodeExecutionResult>;
}

// ============================================================
// Export Helpers
// ============================================================

export function getDefaultTableConfig(): TableConfig {
	return {
		striped: true,
		bordered: true,
		hoverable: true,
		compact: false,
		stickyHeader: false,
		enableExport: true,
		enableSearch: false
	};
}

export function getDefaultCodeBlockConfig(): CodeBlockConfig {
	return {
		showLineNumbers: true,
		showCopyButton: true,
		showExecuteButton: false,
		collapsible: false,
		collapsed: false
	};
}

export function getDefaultRenderContext(): RenderContext {
	return {
		mode: 'chat',
		theme: 'light',
		editable: false,
		enableExecution: false,
		enableExport: true
	};
}
