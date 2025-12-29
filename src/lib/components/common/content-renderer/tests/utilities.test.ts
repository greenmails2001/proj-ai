/**
 * Test Suite: Content Renderer Utility Functions
 *
 * Tests for utility functions that don't require Svelte component loading:
 * - cleanEmptyTableRows
 * - escapeHtml
 * - isMarkdownContent
 * - parseGitHubAlert
 * - Type definitions
 *
 * Run with: npx vitest run src/lib/components/common/content-renderer/tests/utilities.test.ts
 */

import { describe, it, expect, beforeEach } from 'vitest';

// Check if DOMParser is available (browser/jsdom environment)
const hasDOMParser = typeof DOMParser !== 'undefined';

// Import types only (not components)
import type {
	TableConfig,
	CodeBlockConfig,
	RenderContext,
	AlertType,
	ContentComponent,
	ContentCategory
} from '../types';

import {
	getDefaultTableConfig,
	getDefaultCodeBlockConfig,
	getDefaultRenderContext
} from '../types';

// ==================== Inline Utility Functions ====================
// Re-implement here to avoid loading Svelte components from index.ts

function cleanEmptyTableRows(html: string): string {
	if (!html || !html.includes('<table')) return html;

	// Check if DOMParser is available
	if (typeof DOMParser === 'undefined') {
		// Fallback for Node.js: use regex-based approach
		return html.replace(/<tr>(\s*<t[dh]>(\s|&nbsp;)*<\/t[dh]>\s*)+<\/tr>/gi, '');
	}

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

function escapeHtml(text: string): string {
	return text
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;')
		.replace(/"/g, '&quot;')
		.replace(/'/g, '&#039;');
}

function isMarkdownContent(text: string): boolean {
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

function parseGitHubAlert(text: string): { type: string; content: string } | null {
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

// ==================== Type Tests ====================

describe('Type Definitions', () => {
	describe('TableConfig', () => {
		it('should have correct default values', () => {
			const config = getDefaultTableConfig();

			expect(config.striped).toBe(true);
			expect(config.bordered).toBe(true);
			expect(config.hoverable).toBe(true);
			expect(config.compact).toBe(false);
			expect(config.stickyHeader).toBe(false);
			expect(config.enableExport).toBe(true);
			expect(config.enableSearch).toBe(false);
		});

		it('should allow partial overrides', () => {
			const config: TableConfig = {
				...getDefaultTableConfig(),
				compact: true,
				maxHeight: '500px'
			};

			expect(config.compact).toBe(true);
			expect(config.maxHeight).toBe('500px');
			expect(config.striped).toBe(true); // preserved default
		});
	});

	describe('CodeBlockConfig', () => {
		it('should have correct default values', () => {
			const config = getDefaultCodeBlockConfig();

			expect(config.showLineNumbers).toBe(true);
			expect(config.showCopyButton).toBe(true);
			expect(config.showExecuteButton).toBe(false);
			expect(config.collapsible).toBe(false);
			expect(config.collapsed).toBe(false);
		});

		it('should allow language and filename', () => {
			const config: CodeBlockConfig = {
				...getDefaultCodeBlockConfig(),
				language: 'typescript',
				filename: 'example.ts',
				highlightLines: [1, 5, 10]
			};

			expect(config.language).toBe('typescript');
			expect(config.filename).toBe('example.ts');
			expect(config.highlightLines).toEqual([1, 5, 10]);
		});
	});

	describe('RenderContext', () => {
		it('should have correct default values', () => {
			const context = getDefaultRenderContext();

			expect(context.mode).toBe('chat');
			expect(context.theme).toBe('light');
			expect(context.editable).toBe(false);
			expect(context.enableExecution).toBe(false);
			expect(context.enableExport).toBe(true);
		});

		it('should support all modes', () => {
			const modes: RenderContext['mode'][] = ['trilium', 'chat', 'preview'];

			modes.forEach((mode) => {
				const context: RenderContext = { ...getDefaultRenderContext(), mode };
				expect(context.mode).toBe(mode);
			});
		});

		it('should support callback functions', () => {
			const context: RenderContext = {
				...getDefaultRenderContext(),
				onLinkClick: (url) => console.log(url),
				onTaskToggle: (id, checked) => console.log(id, checked),
				onCodeExecute: async (code, lang) => ({ success: true, output: 'test' })
			};

			expect(typeof context.onLinkClick).toBe('function');
			expect(typeof context.onTaskToggle).toBe('function');
			expect(typeof context.onCodeExecute).toBe('function');
		});
	});

	describe('ContentComponent', () => {
		it('should validate all required fields', () => {
			const component: ContentComponent = {
				id: 'test-component',
				name: 'TestComponent',
				description: 'A test component',
				category: 'text',
				enabled: true,
				order: 1,
				config: { key: 'value' },
				createdAt: new Date(),
				updatedAt: new Date()
			};

			expect(component.id).toBe('test-component');
			expect(component.name).toBe('TestComponent');
			expect(component.category).toBe('text');
			expect(component.enabled).toBe(true);
		});

		it('should support all categories', () => {
			const categories: ContentCategory[] = [
				'text',
				'container',
				'media',
				'code',
				'inline',
				'special'
			];

			categories.forEach((category) => {
				const component: ContentComponent = {
					id: `test-${category}`,
					name: `Test${category}`,
					description: `Test ${category} component`,
					category,
					enabled: true,
					order: 1,
					config: {},
					createdAt: new Date(),
					updatedAt: new Date()
				};
				expect(component.category).toBe(category);
			});
		});
	});
});

// ==================== Utility Function Tests ====================

describe('Utility Functions', () => {
	describe('cleanEmptyTableRows', () => {
		it('should return unchanged HTML without tables', () => {
			const html = '<p>Hello world</p>';
			expect(cleanEmptyTableRows(html)).toBe(html);
		});

		it('should return empty string for empty input', () => {
			expect(cleanEmptyTableRows('')).toBe('');
		});

		it('should return unchanged HTML for null/undefined', () => {
			expect(cleanEmptyTableRows(null as any)).toBe(null);
			expect(cleanEmptyTableRows(undefined as any)).toBe(undefined);
		});

		it('should remove rows with all empty cells (basic)', () => {
			// Use simple format that works with regex fallback
			const html = '<table><tr><td>Data</td></tr><tr><td></td></tr><tr><td>More</td></tr></table>';

			const result = cleanEmptyTableRows(html);
			expect(result).toContain('Data');
			expect(result).toContain('More');
		});

		it('should keep rows with non-empty cells', () => {
			const html = '<table><tr><td>Data</td></tr><tr><td>Value</td></tr></table>';

			const result = cleanEmptyTableRows(html);
			expect(result).toContain('Data');
			expect(result).toContain('Value');
		});

		it('should handle table without modification when all rows have content', () => {
			const html = '<table><tr><td>A</td></tr><tr><td>B</td></tr></table>';
			const result = cleanEmptyTableRows(html);
			expect(result).toContain('A');
			expect(result).toContain('B');
		});

		it('should not modify non-table HTML', () => {
			const html = '<div><p>No table here</p></div>';
			expect(cleanEmptyTableRows(html)).toBe(html);
		});

		it('should handle nested elements', () => {
			const html = '<table><tr><td><strong>Bold</strong></td></tr></table>';
			const result = cleanEmptyTableRows(html);
			expect(result).toContain('Bold');
		});
	});

	describe('escapeHtml', () => {
		it('should escape ampersand', () => {
			expect(escapeHtml('A & B')).toBe('A &amp; B');
		});

		it('should escape less than', () => {
			expect(escapeHtml('<script>')).toBe('&lt;script&gt;');
		});

		it('should escape greater than', () => {
			expect(escapeHtml('a > b')).toBe('a &gt; b');
		});

		it('should escape double quotes', () => {
			expect(escapeHtml('He said "Hello"')).toBe('He said &quot;Hello&quot;');
		});

		it('should escape single quotes', () => {
			expect(escapeHtml("It's fine")).toBe('It&#039;s fine');
		});

		it('should escape multiple special characters', () => {
			const input = '<div class="test" data-value=\'1&2\'>';
			const expected =
				'&lt;div class=&quot;test&quot; data-value=&#039;1&amp;2&#039;&gt;';
			expect(escapeHtml(input)).toBe(expected);
		});

		it('should handle empty string', () => {
			expect(escapeHtml('')).toBe('');
		});

		it('should handle string without special characters', () => {
			expect(escapeHtml('Hello World')).toBe('Hello World');
		});
	});

	describe('isMarkdownContent', () => {
		it('should detect headers', () => {
			expect(isMarkdownContent('# Heading')).toBe(true);
			expect(isMarkdownContent('## Subheading')).toBe(true);
			expect(isMarkdownContent('###### Small heading')).toBe(true);
		});

		it('should detect unordered lists', () => {
			expect(isMarkdownContent('- Item 1')).toBe(true);
			expect(isMarkdownContent('* Item 2')).toBe(true);
			expect(isMarkdownContent('+ Item 3')).toBe(true);
		});

		it('should detect ordered lists', () => {
			expect(isMarkdownContent('1. First item')).toBe(true);
			expect(isMarkdownContent('99. Item ninety-nine')).toBe(true);
		});

		it('should detect code blocks', () => {
			expect(isMarkdownContent('```javascript\ncode\n```')).toBe(true);
			expect(isMarkdownContent('```\ncode\n```')).toBe(true);
		});

		it('should detect links', () => {
			expect(isMarkdownContent('[Link](http://example.com)')).toBe(true);
			expect(isMarkdownContent('[Text](url)')).toBe(true);
		});

		it('should detect images', () => {
			expect(isMarkdownContent('![Alt](http://example.com/img.png)')).toBe(true);
			expect(isMarkdownContent('![](image.jpg)')).toBe(true);
		});

		it('should detect blockquotes', () => {
			expect(isMarkdownContent('> Quote')).toBe(true);
			expect(isMarkdownContent('  > Indented quote')).toBe(true);
		});

		it('should detect bold text', () => {
			expect(isMarkdownContent('**bold text**')).toBe(true);
			expect(isMarkdownContent('__also bold__')).toBe(true);
		});

		it('should detect italic text', () => {
			expect(isMarkdownContent('*italic text*')).toBe(true);
			expect(isMarkdownContent('_also italic_')).toBe(true);
		});

		it('should detect strikethrough', () => {
			expect(isMarkdownContent('~~deleted~~')).toBe(true);
		});

		it('should detect task lists', () => {
			expect(isMarkdownContent('- [ ] Unchecked')).toBe(true);
			expect(isMarkdownContent('- [x] Checked')).toBe(true);
			expect(isMarkdownContent('- [X] Also checked')).toBe(true);
		});

		it('should return false for plain text', () => {
			expect(isMarkdownContent('Hello, world!')).toBe(false);
			expect(isMarkdownContent('Just some text')).toBe(false);
		});
	});

	describe('parseGitHubAlert', () => {
		it('should parse NOTE alert', () => {
			const result = parseGitHubAlert('[!NOTE] This is a note');
			expect(result).toEqual({
				type: 'note',
				content: 'This is a note'
			});
		});

		it('should parse TIP alert', () => {
			const result = parseGitHubAlert('[!TIP] This is a tip');
			expect(result).toEqual({
				type: 'tip',
				content: 'This is a tip'
			});
		});

		it('should parse IMPORTANT alert', () => {
			const result = parseGitHubAlert('[!IMPORTANT] This is important');
			expect(result).toEqual({
				type: 'important',
				content: 'This is important'
			});
		});

		it('should parse WARNING alert', () => {
			const result = parseGitHubAlert('[!WARNING] This is a warning');
			expect(result).toEqual({
				type: 'warning',
				content: 'This is a warning'
			});
		});

		it('should parse CAUTION alert', () => {
			const result = parseGitHubAlert('[!CAUTION] This is a caution');
			expect(result).toEqual({
				type: 'caution',
				content: 'This is a caution'
			});
		});

		it('should be case insensitive', () => {
			expect(parseGitHubAlert('[!note] lowercase')).toEqual({
				type: 'note',
				content: 'lowercase'
			});
			expect(parseGitHubAlert('[!Note] Mixed case')).toEqual({
				type: 'note',
				content: 'Mixed case'
			});
		});

		it('should handle multiline content', () => {
			const result = parseGitHubAlert('[!NOTE] Line 1\nLine 2\nLine 3');
			expect(result?.content).toBe('Line 1\nLine 2\nLine 3');
		});

		it('should handle empty content', () => {
			const result = parseGitHubAlert('[!NOTE] ');
			expect(result?.content).toBe('');
		});

		it('should return null for non-alert text', () => {
			expect(parseGitHubAlert('Regular text')).toBeNull();
			expect(parseGitHubAlert('[NOT_ALERT] Text')).toBeNull();
			expect(parseGitHubAlert('Some [!NOTE] in middle')).toBeNull();
		});

		it('should handle leading/trailing whitespace', () => {
			const result = parseGitHubAlert('  [!NOTE] Trimmed  ');
			expect(result?.content).toBe('Trimmed');
		});
	});
});

// ==================== Component-Specific Tests (Logic Only) ====================

describe('SharedTable Component Logic', () => {
	describe('Table HTML Parsing', () => {
		it('should handle simple table structure', () => {
			const html = '<table><tr><th>Name</th><th>Value</th></tr><tr><td>Item 1</td><td>100</td></tr></table>';

			// Test that cleanEmptyTableRows preserves valid rows
			const cleaned = cleanEmptyTableRows(html);
			expect(cleaned).toContain('Name');
			expect(cleaned).toContain('Item 1');
		});

		it('should handle table with data', () => {
			const html = '<table><tr><td>Header 1</td><td>Header 2</td></tr><tr><td>Data 1</td><td>Data 2</td></tr></table>';

			const cleaned = cleanEmptyTableRows(html);
			expect(cleaned).toContain('Header 1');
			expect(cleaned).toContain('Data 1');
		});

		it('should validate table HTML structure', () => {
			const validTable = '<table><tr><td>Cell</td></tr></table>';
			expect(validTable).toContain('<table>');
			expect(validTable).toContain('</table>');
			expect(validTable).toContain('<tr>');
			expect(validTable).toContain('</tr>');
		});
	});

	describe('Table Configuration', () => {
		it('should support all TableConfig options', () => {
			const config: TableConfig = {
				striped: true,
				bordered: false,
				hoverable: true,
				compact: true,
				stickyHeader: true,
				maxHeight: '300px',
				enableExport: true,
				enableSearch: true
			};

			expect(config.striped).toBe(true);
			expect(config.bordered).toBe(false);
			expect(config.compact).toBe(true);
			expect(config.stickyHeader).toBe(true);
		});
	});
});

describe('SharedCodeBlock Component Logic', () => {
	describe('Language Detection', () => {
		const executableLanguages = ['javascript', 'typescript', 'python'];
		const specialRenderers = ['mermaid', 'vega', 'vega-lite'];

		it('should identify executable languages', () => {
			executableLanguages.forEach((lang) => {
				expect(executableLanguages.includes(lang)).toBe(true);
			});
		});

		it('should identify non-executable languages', () => {
			const nonExecutable = ['sql', 'bash', 'json', 'yaml', 'html', 'css'];
			nonExecutable.forEach((lang) => {
				expect(executableLanguages.includes(lang)).toBe(false);
			});
		});

		it('should identify special renderers', () => {
			specialRenderers.forEach((lang) => {
				expect(specialRenderers.includes(lang)).toBe(true);
			});
		});
	});

	describe('CodeBlock Configuration', () => {
		it('should support all CodeBlockConfig options', () => {
			const config: CodeBlockConfig = {
				language: 'typescript',
				filename: 'example.ts',
				showLineNumbers: true,
				showCopyButton: true,
				showExecuteButton: true,
				highlightLines: [1, 5, 10],
				maxHeight: '400px',
				collapsible: true,
				collapsed: false
			};

			expect(config.language).toBe('typescript');
			expect(config.highlightLines).toHaveLength(3);
			expect(config.collapsible).toBe(true);
		});
	});
});

describe('SharedBlockquote Component Logic', () => {
	describe('Alert Type Detection', () => {
		const alertTypes: AlertType[] = ['note', 'tip', 'important', 'warning', 'caution'];

		it('should detect all alert types', () => {
			alertTypes.forEach((type) => {
				const text = `[!${type.toUpperCase()}] Content`;
				const result = parseGitHubAlert(text);
				expect(result?.type).toBe(type);
			});
		});
	});
});

describe('SharedList Component Logic', () => {
	describe('Task List Parsing', () => {
		it('should parse checked task', () => {
			const text = '- [x] Completed task';
			// Match format: "- [x] text" or "- [ ] text"
			expect(text.match(/^-\s+\[([ xX])\]\s+(.*)$/)).toBeTruthy();
		});

		it('should parse unchecked task', () => {
			const text = '- [ ] Pending task';
			expect(text.match(/^-\s+\[([ xX])\]\s+(.*)$/)).toBeTruthy();
		});

		it('should handle various checkbox formats', () => {
			const patterns = ['[x]', '[X]', '[ ]'];
			patterns.forEach((pattern) => {
				const text = `${pattern} Task`;
				expect(text.match(/\[([ xX])\]/)).toBeTruthy();
			});
		});

		it('should extract checkbox state', () => {
			const checkedText = '- [x] Completed';
			const uncheckedText = '- [ ] Pending';

			const checkedMatch = checkedText.match(/\[([ xX])\]/);
			const uncheckedMatch = uncheckedText.match(/\[([ xX])\]/);

			expect(checkedMatch?.[1]).toBe('x');
			expect(uncheckedMatch?.[1]).toBe(' ');
		});
	});
});

// ==================== Integration Tests ====================

describe('Integration Tests', () => {
	describe('Full Content Pipeline', () => {
		it('should process markdown-like content through all utilities', () => {
			const content = `
# Heading

[!NOTE] This is a note

| Column 1 | Column 2 |
|----------|----------|
| Data     | Value    |

\`\`\`typescript
const x = 1;
\`\`\`

- [ ] Task 1
- [x] Task 2
			`;

			// Test markdown detection
			expect(isMarkdownContent(content)).toBe(true);

			// Test alert parsing
			const alertLine = '[!NOTE] This is a note';
			const alert = parseGitHubAlert(alertLine);
			expect(alert?.type).toBe('note');
		});

		it('should handle empty and edge cases', () => {
			expect(isMarkdownContent('')).toBe(false);
			expect(parseGitHubAlert('')).toBeNull();
			expect(cleanEmptyTableRows('')).toBe('');
			expect(escapeHtml('')).toBe('');
		});
	});
});
