<script lang="ts">
	/**
	 * TriliumNext Page Editor
	 *
	 * Full-featured rich text editor with TriliumNext-style toolbar:
	 * - Fixed toolbar at top (like TriliumNext)
	 * - TipTap/ProseMirror editor
	 * - Full formatting capabilities
	 */
	import { marked } from 'marked';
	marked.use({
		breaks: true,
		gfm: true,
		renderer: {
			list(body, ordered, start) {
				const isTaskList = body.includes('data-checked=');
				if (isTaskList) {
					return `<ul data-type="taskList">${body}</ul>`;
				}
				const type = ordered ? 'ol' : 'ul';
				const startatt = ordered && start !== 1 ? ` start="${start}"` : '';
				return `<${type}${startatt}>${body}</${type}>`;
			},
			listitem(text, task, checked) {
				if (task) {
					const checkedAttr = checked ? 'true' : 'false';
					return `<li data-type="taskItem" data-checked="${checkedAttr}">${text}</li>`;
				}
				return `<li>${text}</li>`;
			}
		}
	});

	import TurndownService from 'turndown';
	import { gfm } from '@joplin/turndown-plugin-gfm';
	const turndownService = new TurndownService({
		codeBlockStyle: 'fenced',
		headingStyle: 'atx'
	});
	turndownService.escape = (string) => string;
	turndownService.use(gfm);

	turndownService.addRule('taskListItems', {
		filter: (node) =>
			node.nodeName === 'LI' &&
			(node.getAttribute('data-checked') === 'true' ||
				node.getAttribute('data-checked') === 'false'),
		replacement: function (content, node) {
			const checked = node.getAttribute('data-checked') === 'true';
			content = content.replace(/^\s+/, '');
			return `- [${checked ? 'x' : ' '}] ${content}\n`;
		}
	});

	import { onMount, onDestroy, tick, getContext, createEventDispatcher } from 'svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	import { Editor, Extension, type Content } from '@tiptap/core';
	import { Plugin, PluginKey } from '@tiptap/pm/state';
	import StarterKit from '@tiptap/starter-kit';
	import { TableKit } from '@tiptap/extension-table';
	// NOTE: ListKit removed - StarterKit already includes BulletList, OrderedList, ListItem
	import { Placeholder, CharacterCount } from '@tiptap/extensions';
	import Typography from '@tiptap/extension-typography';
	import Highlight from '@tiptap/extension-highlight';
	import { TextStyle } from '@tiptap/extension-text-style';
	import { Color } from '@tiptap/extension-color';
	import { TextAlign } from '@tiptap/extension-text-align';
	import { Underline } from '@tiptap/extension-underline';
	import { Superscript } from '@tiptap/extension-superscript';
	import { Subscript } from '@tiptap/extension-subscript';
	import Link from '@tiptap/extension-link';
	import Image from '@tiptap/extension-image';
	import CodeBlockLowlight from '@tiptap/extension-code-block-lowlight';
	import { common, createLowlight } from 'lowlight';

	import TriliumFormattingToolbar from './TriliumFormattingToolbar.svelte';
	import BlockInserter from './BlockInserter.svelte';
	import BottomFormatBar from './BottomFormatBar.svelte';

	// Custom TriliumNext extensions
	import { MarkdownBlock } from './extensions/MarkdownBlock';
	import { HTMLBlock } from './extensions/HTMLBlock';
	import { ButtonBlock } from './extensions/ButtonBlock';
	// Layout extensions (TriliumNext multi-content support)
	import { ImageGallery } from './extensions/ImageGallery';
	import { ContentColumns, ContentColumn } from './extensions/ContentColumns';
	import { ContentCard } from './extensions/ContentCard';

	// Props
	export let id = 'trilium-editor';
	export let value = '';
	export let placeholder = '';
	export let className = '';
	export let onChange: (e: { html: string; md: string }) => void = () => {};

	// State
	let element: HTMLElement;
	let editor: Editor | null = null;

	// Track content update state to prevent loops
	let lastSetValue = '';
	let isInitialized = false;
	let isSettingContent = false; // Prevent loop when setting content

	// Create lowlight instance with common languages (js, ts, python, etc.)
	const lowlight = createLowlight(common);

	/**
	 * Remove empty rows from tables in HTML content.
	 * Empty row = all cells contain only whitespace, empty paragraphs, or br tags.
	 */
	function cleanEmptyTableRows(html: string): string {
		if (!html || !html.includes('<table')) return html;

		const parser = new DOMParser();
		const doc = parser.parseFromString(html, 'text/html');
		const tables = doc.querySelectorAll('table');

		tables.forEach(table => {
			const rows = table.querySelectorAll('tr');
			rows.forEach(row => {
				const cells = row.querySelectorAll('td, th');
				let allEmpty = true;

				cells.forEach(cell => {
					// Get text content, strip whitespace
					const text = cell.textContent?.trim() || '';
					if (text.length > 0) {
						allEmpty = false;
					}
				});

				// Remove completely empty rows
				if (allEmpty && cells.length > 0) {
					row.remove();
				}
			});
		});

		return doc.body.innerHTML;
	}

	/**
	 * Custom TipTap extension to clean empty table rows on paste
	 */
	const CleanTablePaste = Extension.create({
		name: 'cleanTablePaste',
		addProseMirrorPlugins() {
			return [
				new Plugin({
					key: new PluginKey('cleanTablePaste'),
					props: {
						transformPastedHTML(html) {
							return cleanEmptyTableRows(html);
						}
					}
				})
			];
		}
	});

	const initEditor = () => {
		if (!element) return;

		editor = new Editor({
			element,
			extensions: [
				StarterKit.configure({
					heading: {
						levels: [1, 2, 3, 4, 5, 6]
					},
					codeBlock: false // Use CodeBlockLowlight instead
				}),
				TableKit.configure({
					resizable: true,
					HTMLAttributes: {
						class: 'trilium-table'
					}
				}),
				// ListKit removed - StarterKit already includes list extensions (causes duplicate warning)
				Placeholder.configure({
					placeholder
				}),
				Typography,
				Highlight.configure({
					multicolor: true
				}),
				TextStyle,
				Color,
				TextAlign.configure({
					types: ['heading', 'paragraph']
				}),
				Underline,
				Superscript,
				Subscript,
				Link.configure({
					openOnClick: false,
					HTMLAttributes: {
						class: 'text-blue-500 hover:underline cursor-pointer'
					}
				}),
				Image.configure({
					inline: true,
					allowBase64: true
				}),
				CodeBlockLowlight.configure({
					lowlight,
					HTMLAttributes: {
						class: 'code-block'
					}
				}),
				// Custom TriliumNext block types
				MarkdownBlock,
				HTMLBlock,
				ButtonBlock,
				// Layout extensions (TriliumNext multi-content support)
				ImageGallery,
				ContentColumns,
				ContentColumn,
				ContentCard,
				// Clean empty table rows on paste
				CleanTablePaste
			],
			content: value ? marked.parse(value) : '',
			editorProps: {
				attributes: {
					class: `prose prose-sm dark:prose-invert max-w-none focus:outline-none ${className}`,
					spellcheck: 'true'
				}
			},
			onUpdate: ({ editor }) => {
				// Skip if we're programmatically setting content (prevents loop)
				if (isSettingContent) return;

				const html = editor.getHTML();
				const md = turndownService.turndown(html);
				onChange({ html, md });
			}
		});
	};

	onMount(() => {
		initEditor();
	});

	onDestroy(() => {
		if (editor) {
			editor.destroy();
		}
	});

	// Content size limit to prevent browser freeze (500KB)
	const MAX_CONTENT_SIZE = 500 * 1024;
	let contentTruncated = false;

	// Update content when value changes externally - SYNC version to avoid async loop issues
	$: if (editor && value !== undefined && !isSettingContent) {
		// Skip if this is the same value we already set
		if (!isInitialized || value !== lastSetValue) {
			lastSetValue = value;
			isInitialized = true;
			isSettingContent = true;

			try {
				// Empty content: set immediately
				if (!value) {
					editor.commands.setContent('');
					contentTruncated = false;
				} else {
					// Check content size - truncate if too large to prevent freeze
					let contentToRender = value;
					if (value.length > MAX_CONTENT_SIZE) {
						contentToRender = value.substring(0, MAX_CONTENT_SIZE) + '\n\n---\n\n**⚠️ Content truncated** (showing first 500KB of ' + Math.round(value.length / 1024) + 'KB)';
						contentTruncated = true;
						console.warn('[TriliumPageEditor] Content truncated from', value.length, 'to', MAX_CONTENT_SIZE, 'bytes');
					} else {
						contentTruncated = false;
					}

					// Parse markdown synchronously - marked is fast for reasonable sizes
					let html = marked.parse(contentToRender) as string;
					// Clean empty table rows before rendering
					html = cleanEmptyTableRows(html);
					editor.commands.setContent(html);
				}
			} finally {
				// Allow future updates after a tick
				setTimeout(() => {
					isSettingContent = false;
				}, 100);
			}
		}
	}
</script>

<div class="trilium-page-editor flex flex-col h-full">
	<!-- Fixed Toolbar -->
	<div class="trilium-toolbar sticky top-0 z-10" style="background-color: var(--color-bg-primary, white); border-bottom: 1px solid var(--color-border-light, #E8E4DF);">
		<TriliumFormattingToolbar {editor} />
	</div>

	<!-- Editor Content with Ghost-style Block Inserter -->
	<div class="flex-1 overflow-y-auto">
		<div class="relative">
			<!-- Ghost-style Block Inserter (positioned dynamically) -->
			<div class="absolute left-2 top-0 bottom-0 w-8 pointer-events-none">
				<div class="pointer-events-auto">
					<BlockInserter {editor} on:insert on:uploadFile />
				</div>
			</div>

			<!-- Editor -->
			<div
				{id}
				bind:this={element}
				class="trilium-editor-content pl-12 pr-4 py-4 min-h-[400px] {className}"
			/>
		</div>
	</div>

	<!-- Bottom Format Bar (shows when text is selected) -->
	<BottomFormatBar {editor} />
</div>

<style>
	:global(.trilium-page-editor .ProseMirror) {
		min-height: 400px;
		outline: none;
	}

	:global(.trilium-page-editor .ProseMirror p.is-editor-empty:first-child::before) {
		content: attr(data-placeholder);
		float: left;
		color: var(--color-text-tertiary, #adb5bd);
		pointer-events: none;
		height: 0;
	}

	/* Table wrapper for horizontal scrolling */
	:global(.trilium-page-editor .tableWrapper) {
		overflow-x: auto;
		margin: 1rem 0;
		max-width: 100%;
	}

	:global(.trilium-page-editor .trilium-table) {
		border-collapse: collapse;
		width: auto;
		min-width: 100%;
		max-width: none;
		table-layout: auto;
	}

	:global(.trilium-page-editor .trilium-table td,
	.trilium-page-editor .trilium-table th) {
		border: 1px solid var(--color-border-medium, #D4CDC5);
		padding: 0.125rem 0.25rem;
		min-width: 60px;
		max-width: 300px;
		word-wrap: break-word;
		overflow-wrap: break-word;
		font-size: 0.8125rem;
		line-height: 1.15;
	}

	:global(.dark .trilium-page-editor .trilium-table td,
	.dark .trilium-page-editor .trilium-table th) {
		border-color: var(--color-border-medium, #4A443D);
	}

	:global(.trilium-page-editor .trilium-table th) {
		background-color: var(--color-bg-tertiary, #EBE7DE);
		font-weight: 600;
		white-space: nowrap;
	}

	:global(.dark .trilium-page-editor .trilium-table th) {
		background-color: var(--color-bg-tertiary, #3A3530);
	}

	/* Compact table rows - force height reduction for ALL tables */
	:global(.trilium-page-editor table tr),
	:global(.trilium-page-editor .ProseMirror table tr) {
		height: auto !important;
	}

	/* Universal table cell compact styling - with ProseMirror specificity */
	:global(.trilium-page-editor table td),
	:global(.trilium-page-editor table th),
	:global(.trilium-page-editor .ProseMirror table td),
	:global(.trilium-page-editor .ProseMirror table th),
	:global(.ProseMirror table td),
	:global(.ProseMirror table th) {
		padding: 4px 6px !important;
		font-size: 13px !important;
		line-height: 1.2 !important;
		vertical-align: middle !important;
	}

	/* ProseMirror paragraph inside table cells */
	:global(.trilium-page-editor table td p),
	:global(.trilium-page-editor table th p),
	:global(.ProseMirror table td p),
	:global(.ProseMirror table th p) {
		margin: 0 !important;
		padding: 0 !important;
		line-height: 1.0 !important;
	}

	/* Scrollbar styling for table wrapper */
	:global(.trilium-page-editor .tableWrapper::-webkit-scrollbar) {
		height: 8px;
	}

	:global(.trilium-page-editor .tableWrapper::-webkit-scrollbar-track) {
		background: var(--color-bg-secondary, #F5F2EB);
		border-radius: 4px;
	}

	:global(.dark .trilium-page-editor .tableWrapper::-webkit-scrollbar-track) {
		background: var(--color-bg-secondary, #2B2725);
	}

	:global(.trilium-page-editor .tableWrapper::-webkit-scrollbar-thumb) {
		background: var(--color-border-medium, #D4CDC5);
		border-radius: 4px;
	}

	:global(.dark .trilium-page-editor .tableWrapper::-webkit-scrollbar-thumb) {
		background: var(--color-border-medium, #4A443D);
	}

	/* Regular HTML tables from markdown (not using TipTap TableKit) */
	:global(.trilium-page-editor table:not(.trilium-table)) {
		border-collapse: collapse;
		width: auto;
		min-width: 50%;
		max-width: 100%;
		margin: 1rem 0;
		font-size: 0.875rem;
		display: block;
		overflow-x: auto;
	}

	:global(.trilium-page-editor table:not(.trilium-table) td,
	.trilium-page-editor table:not(.trilium-table) th) {
		border: 1px solid var(--color-border-medium, #D4CDC5);
		padding: 0.125rem 0.25rem;
		min-width: 60px;
		max-width: 250px;
		word-wrap: break-word;
		overflow-wrap: break-word;
		line-height: 1.15;
	}

	:global(.dark .trilium-page-editor table:not(.trilium-table) td,
	.dark .trilium-page-editor table:not(.trilium-table) th) {
		border-color: var(--color-border-medium, #4A443D);
	}

	:global(.trilium-page-editor table:not(.trilium-table) th) {
		background-color: var(--color-bg-tertiary, #EBE7DE);
		font-weight: 600;
		white-space: nowrap;
	}

	:global(.dark .trilium-page-editor table:not(.trilium-table) th) {
		background-color: var(--color-bg-tertiary, #3A3530);
	}

	/* NOTE: code-block styles are defined below in the "Code Block Enhanced" section */

	:global(.trilium-page-editor blockquote) {
		border-left: 4px solid var(--color-accent-primary, #3b82f6);
		padding-left: 1rem;
		margin-left: 0;
		color: var(--color-text-secondary, #5C5856);
		font-style: italic;
	}

	:global(.dark .trilium-page-editor blockquote) {
		color: var(--color-text-secondary, #C9C5C0);
	}

	:global(.trilium-page-editor hr) {
		border: none;
		border-top: 2px solid var(--color-border-light, #E8E4DF);
		margin: 1.5rem 0;
	}

	:global(.dark .trilium-page-editor hr) {
		border-top-color: var(--color-border-light, #3A3530);
	}

	/* Task list styling */
	:global(.trilium-page-editor ul[data-type="taskList"]) {
		list-style: none;
		padding-left: 0;
	}

	:global(.trilium-page-editor ul[data-type="taskList"] li) {
		display: flex;
		align-items: flex-start;
		gap: 0.5rem;
	}

	:global(.trilium-page-editor ul[data-type="taskList"] li[data-checked="true"]) {
		text-decoration: line-through;
		color: var(--color-text-tertiary, #9ca3af);
	}

	/* ==================== */
	/* Markdown Block Style */
	/* Theme-aware: Uses WebUI theme CSS variables */
	/* Accent: Indigo (keeping brand identity) */
	/* ==================== */
	:global(.trilium-page-editor .markdown-block) {
		border: 2px solid #6366f1;
		border-radius: 0.5rem;
		margin: 1rem 0;
		overflow: hidden;
	}

	:global(.trilium-page-editor .markdown-block-header) {
		background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
		color: white;
		padding: 0.375rem 0.75rem;
		font-size: 0.75rem;
		font-weight: 600;
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	:global(.trilium-page-editor .markdown-block-icon) {
		font-family: var(--font-mono, monospace);
		font-size: 0.875rem;
	}

	:global(.trilium-page-editor .markdown-block-content) {
		padding: 1rem;
		background-color: var(--color-bg-secondary, #F5F2EB);
		color: var(--color-text-primary, #1A1818);
		font-family: var(--font-mono, 'Fira Code', 'Consolas', monospace);
		font-size: 0.875rem;
		white-space: pre-wrap;
	}

	:global(.dark .trilium-page-editor .markdown-block-content) {
		background-color: var(--color-bg-secondary, #2B2725);
		color: var(--color-text-primary, #F8F7F5);
	}

	/* ==================== */
	/* HTML Block Style     */
	/* Theme-aware: Uses WebUI theme CSS variables */
	/* ==================== */
	:global(.trilium-page-editor .html-block) {
		border: 2px solid var(--color-accent, #10b981);
		border-radius: 0.5rem;
		margin: 1rem 0;
		overflow: hidden;
	}

	:global(.trilium-page-editor .html-block-header) {
		background: linear-gradient(135deg, var(--color-accent, #10b981) 0%, var(--color-accent-dark, #059669) 100%);
		color: white;
		padding: 0.375rem 0.75rem;
		font-size: 0.75rem;
		font-weight: 600;
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	:global(.trilium-page-editor .html-block-icon) {
		font-family: var(--font-mono, monospace);
		font-size: 0.875rem;
	}

	:global(.trilium-page-editor .html-block-content) {
		padding: 1rem;
		background-color: var(--color-bg-secondary, #F5F2EB);
		color: var(--color-text-primary, #1A1818);
		font-family: var(--font-mono, 'Fira Code', 'Consolas', monospace);
		font-size: 0.875rem;
		white-space: pre-wrap;
	}

	:global(.dark .trilium-page-editor .html-block-content) {
		background-color: var(--color-bg-secondary, #2B2725);
		color: var(--color-text-primary, #F8F7F5);
	}

	/* ==================== */
	/* Button Block Style   */
	/* ==================== */
	:global(.trilium-page-editor .button-block) {
		margin: 1.5rem 0;
		padding: 1rem;
	}

	:global(.trilium-page-editor .button-block-wrapper) {
		display: inline-block;
		position: relative;
	}

	:global(.trilium-page-editor .button-block-btn) {
		display: inline-block;
		text-decoration: none;
		cursor: pointer;
	}

	:global(.trilium-page-editor .button-block-edit) {
		cursor: pointer;
		border: 1px solid var(--color-border-light, #E8E4DF);
	}

	:global(.trilium-page-editor .button-block-edit:hover) {
		background-color: var(--color-bg-tertiary, #EBE7DE);
	}

	:global(.dark .trilium-page-editor .button-block-edit) {
		border-color: var(--color-border-light, #3A3530);
	}

	:global(.dark .trilium-page-editor .button-block-edit:hover) {
		background-color: var(--color-bg-tertiary, #3A3530);
	}

	/* ==================== */
	/* Code Block Enhanced  */
	/* Theme-aware: Uses SHARED CSS variables from app.css */
	/* ==================== */
	:global(.trilium-page-editor .code-block) {
		position: relative;
		background-color: var(--code-block-bg, transparent);
		color: var(--color-text-primary, #1A1818);
		border: 1px solid var(--code-block-border, #d1d5db);
		padding: 1rem;
		padding-top: 2.5rem;
		border-radius: 0.5rem;
		font-family: var(--font-mono, 'SF Mono', 'Monaco', monospace);
		font-size: 0.875rem;
		overflow-x: auto;
		margin: 1rem 0;
	}

	:global(.dark .trilium-page-editor .code-block) {
		background-color: var(--code-block-bg, transparent);
		color: var(--color-text-primary, #F8F7F5);
		border-color: var(--code-block-border, #4b5563);
	}

	:global(.trilium-page-editor .code-block::before) {
		content: 'Code';
		position: absolute;
		top: 0;
		left: 0;
		right: 0;
		padding: 0.375rem 0.75rem;
		background-color: var(--code-block-header-bg, rgba(0, 0, 0, 0.03));
		color: var(--color-text-secondary, #5C5856);
		border-bottom: 1px solid var(--code-block-border, #d1d5db);
		font-size: 0.75rem;
		font-weight: 600;
		font-family: var(--font-sans, system-ui, -apple-system, sans-serif);
		border-radius: 0.5rem 0.5rem 0 0;
	}

	:global(.dark .trilium-page-editor .code-block::before) {
		background-color: var(--code-block-header-bg, rgba(255, 255, 255, 0.05));
		color: var(--color-text-secondary, #C9C5C0);
		border-bottom-color: var(--code-block-border, #4b5563);
	}

	:global(.trilium-page-editor .code-block[data-language]::before) {
		content: attr(data-language);
		text-transform: uppercase;
	}

	/* ==================== */
	/* Image Gallery Style  */
	/* Theme-aware: Uses WebUI theme CSS variables */
	/* ==================== */
	:global(.trilium-page-editor .image-gallery) {
		display: grid;
		gap: 0.5rem;
		margin: 1rem 0;
		padding: 0.5rem;
		background-color: var(--color-bg-secondary, #F5F2EB);
		border-radius: 0.5rem;
		border: 1px solid var(--color-border-light, #E8E4DF);
	}

	:global(.dark .trilium-page-editor .image-gallery) {
		background-color: var(--color-bg-secondary, #2B2725);
		border-color: var(--color-border-light, #3A3530);
	}

	:global(.trilium-page-editor .image-gallery.columns-2) {
		grid-template-columns: repeat(2, 1fr);
	}

	:global(.trilium-page-editor .image-gallery.columns-3) {
		grid-template-columns: repeat(3, 1fr);
	}

	:global(.trilium-page-editor .image-gallery.columns-4) {
		grid-template-columns: repeat(4, 1fr);
	}

	:global(.trilium-page-editor .image-gallery img) {
		width: 100%;
		height: auto;
		object-fit: cover;
		border-radius: 0.375rem;
		cursor: pointer;
		transition: transform 0.2s, box-shadow 0.2s;
	}

	:global(.trilium-page-editor .image-gallery img:hover) {
		transform: scale(1.02);
		box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
	}

	/* ==================== */
	/* Content Columns      */
	/* Theme-aware: Uses WebUI theme CSS variables */
	/* ==================== */
	:global(.trilium-page-editor .content-columns) {
		display: flex;
		gap: 1rem;
		margin: 1rem 0;
		padding: 0.5rem;
		border: 2px dashed var(--color-border-medium, #D4CDC5);
		border-radius: 0.5rem;
		min-height: 100px;
	}

	:global(.dark .trilium-page-editor .content-columns) {
		border-color: var(--color-border-medium, #4A443D);
	}

	:global(.trilium-page-editor .content-columns.columns-2 .content-column) {
		flex: 1 1 50%;
	}

	:global(.trilium-page-editor .content-columns.columns-3 .content-column) {
		flex: 1 1 33.333%;
	}

	:global(.trilium-page-editor .content-columns.columns-4 .content-column) {
		flex: 1 1 25%;
	}

	:global(.trilium-page-editor .content-column) {
		flex: 1;
		min-width: 0;
		padding: 0.5rem;
		background-color: var(--color-bg-secondary, #F5F2EB);
		border-radius: 0.375rem;
		border: 1px solid var(--color-border-light, #E8E4DF);
	}

	:global(.dark .trilium-page-editor .content-column) {
		background-color: var(--color-bg-secondary, #2B2725);
		border-color: var(--color-border-light, #3A3530);
	}

	/* ==================== */
	/* Content Card Style   */
	/* Theme-aware: Uses WebUI theme CSS variables */
	/* ==================== */
	:global(.trilium-page-editor .content-card) {
		margin: 1rem 0;
		border-radius: 0.5rem;
		border: 1px solid var(--color-border-light, #E8E4DF);
		overflow: hidden;
		background-color: var(--color-bg-primary, #FAF8F3);
	}

	:global(.dark .trilium-page-editor .content-card) {
		background-color: var(--color-bg-secondary, #2B2725);
		border-color: var(--color-border-light, #3A3530);
	}

	:global(.trilium-page-editor .content-card-header) {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 0.75rem;
		background-color: var(--color-bg-tertiary, #EBE7DE);
		border-bottom: 1px solid var(--color-border-light, #E8E4DF);
		font-weight: 500;
	}

	:global(.dark .trilium-page-editor .content-card-header) {
		background-color: var(--color-bg-tertiary, #3A3530);
		border-bottom-color: var(--color-border-light, #3A3530);
	}

	:global(.trilium-page-editor .content-card-icon) {
		font-size: 1rem;
	}

	:global(.trilium-page-editor .content-card-title) {
		flex: 1;
		font-size: 0.875rem;
	}

	:global(.trilium-page-editor .content-card-toggle) {
		padding: 0.125rem 0.375rem;
		border-radius: 0.25rem;
		background-color: transparent;
		border: 1px solid var(--color-border-medium, #D4CDC5);
		cursor: pointer;
		font-size: 0.75rem;
		color: var(--color-text-secondary, #5C5856);
	}

	:global(.dark .trilium-page-editor .content-card-toggle) {
		border-color: var(--color-border-medium, #4A443D);
		color: var(--color-text-secondary, #C9C5C0);
	}

	:global(.trilium-page-editor .content-card-body) {
		padding: 0.75rem;
	}

	:global(.trilium-page-editor .content-card-collapsed .content-card-body) {
		display: none;
	}

	/* Card color variants */
	:global(.trilium-page-editor .content-card-blue) {
		border-color: #3b82f6;
	}
	:global(.trilium-page-editor .content-card-blue .content-card-header) {
		background-color: #dbeafe;
		border-bottom-color: #93c5fd;
	}
	:global(.dark .trilium-page-editor .content-card-blue .content-card-header) {
		background-color: #1e3a5f;
		border-bottom-color: #2563eb;
	}

	:global(.trilium-page-editor .content-card-green) {
		border-color: #10b981;
	}
	:global(.trilium-page-editor .content-card-green .content-card-header) {
		background-color: #d1fae5;
		border-bottom-color: #6ee7b7;
	}
	:global(.dark .trilium-page-editor .content-card-green .content-card-header) {
		background-color: #064e3b;
		border-bottom-color: #059669;
	}

	:global(.trilium-page-editor .content-card-yellow) {
		border-color: #f59e0b;
	}
	:global(.trilium-page-editor .content-card-yellow .content-card-header) {
		background-color: #fef3c7;
		border-bottom-color: #fcd34d;
	}
	:global(.dark .trilium-page-editor .content-card-yellow .content-card-header) {
		background-color: #78350f;
		border-bottom-color: #d97706;
	}

	:global(.trilium-page-editor .content-card-red) {
		border-color: #ef4444;
	}
	:global(.trilium-page-editor .content-card-red .content-card-header) {
		background-color: #fee2e2;
		border-bottom-color: #fca5a5;
	}
	:global(.dark .trilium-page-editor .content-card-red .content-card-header) {
		background-color: #7f1d1d;
		border-bottom-color: #dc2626;
	}

	:global(.trilium-page-editor .content-card-purple) {
		border-color: #8b5cf6;
	}
	:global(.trilium-page-editor .content-card-purple .content-card-header) {
		background-color: #ede9fe;
		border-bottom-color: #c4b5fd;
	}
	:global(.dark .trilium-page-editor .content-card-purple .content-card-header) {
		background-color: #4c1d95;
		border-bottom-color: #7c3aed;
	}
</style>
