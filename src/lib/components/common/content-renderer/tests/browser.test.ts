/**
 * Browser-Specific Tests for Content Renderer Components
 *
 * These tests run in jsdom environment where DOMParser is available.
 *
 * Run with: npx vitest run src/lib/components/common/content-renderer/tests/browser.test.ts
 *
 * @vitest-environment jsdom
 */

import { describe, it, expect } from 'vitest';

describe('Browser-Specific: cleanEmptyTableRows with DOMParser', () => {
	function cleanEmptyTableRows(html: string): string {
		if (!html || !html.includes('<table')) return html;

		if (typeof DOMParser === 'undefined') {
			throw new Error('DOMParser not available');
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

	it('should remove rows with all empty cells', () => {
		const html = `
			<table>
				<tr><td>Data</td><td>Value</td></tr>
				<tr><td></td><td></td></tr>
				<tr><td>More</td><td>Data</td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result).toContain('Data');
		expect(result).toContain('More');
		// Empty row should be removed - count <tr> tags
		expect(result.match(/<tr>/g)?.length).toBe(2);
	});

	it('should keep rows with at least one non-empty cell', () => {
		const html = `
			<table>
				<tr><td>Data</td><td></td></tr>
				<tr><td></td><td>Value</td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result.match(/<tr>/g)?.length).toBe(2);
	});

	it('should handle whitespace-only cells as empty', () => {
		const html = `
			<table>
				<tr><td>   </td><td>	</td></tr>
				<tr><td>Data</td><td>Value</td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result.match(/<tr>/g)?.length).toBe(1);
	});

	it('should handle multiple tables', () => {
		const html = `
			<table>
				<tr><td></td></tr>
				<tr><td>Table 1</td></tr>
			</table>
			<table>
				<tr><td></td></tr>
				<tr><td>Table 2</td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result).toContain('Table 1');
		expect(result).toContain('Table 2');
		expect(result.match(/<tr>/g)?.length).toBe(2);
	});

	it('should handle header rows (th elements)', () => {
		const html = `
			<table>
				<tr><th></th><th></th></tr>
				<tr><th>Header 1</th><th>Header 2</th></tr>
				<tr><td>Data</td><td>Value</td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result).toContain('Header 1');
		expect(result).toContain('Data');
	});

	it('should handle complex nested elements', () => {
		const html = `
			<table>
				<tr>
					<td><strong>Bold</strong> text</td>
					<td><a href="#">Link</a></td>
				</tr>
				<tr><td></td><td></td></tr>
			</table>
		`;

		const result = cleanEmptyTableRows(html);
		expect(result).toContain('Bold');
		expect(result).toContain('Link');
		expect(result.match(/<tr>/g)?.length).toBe(1);
	});
});

describe('Browser-Specific: DOM Manipulation', () => {
	it('should parse HTML correctly', () => {
		const parser = new DOMParser();
		const doc = parser.parseFromString('<div>Test</div>', 'text/html');
		expect(doc.body.innerHTML).toContain('Test');
	});

	it('should query elements', () => {
		const parser = new DOMParser();
		const doc = parser.parseFromString(
			'<table><tr><td>Cell 1</td><td>Cell 2</td></tr></table>',
			'text/html'
		);

		const cells = doc.querySelectorAll('td');
		expect(cells.length).toBe(2);
	});

	it('should remove elements', () => {
		const parser = new DOMParser();
		const doc = parser.parseFromString(
			'<div><p id="keep">Keep</p><p id="remove">Remove</p></div>',
			'text/html'
		);

		const toRemove = doc.getElementById('remove');
		toRemove?.remove();

		expect(doc.body.innerHTML).toContain('Keep');
		expect(doc.body.innerHTML).not.toContain('Remove');
	});
});

describe('Browser-Specific: Table Export Functions', () => {
	it('should extract table data for CSV export', () => {
		const parser = new DOMParser();
		const doc = parser.parseFromString(
			'<table><tr><th>Name</th><th>Value</th></tr><tr><td>Item</td><td>100</td></tr></table>',
			'text/html'
		);

		const rows = doc.querySelectorAll('tr');
		const data: string[][] = [];

		rows.forEach((row) => {
			const cells = row.querySelectorAll('td, th');
			const rowData: string[] = [];
			cells.forEach((cell) => {
				rowData.push(cell.textContent?.trim() || '');
			});
			data.push(rowData);
		});

		expect(data).toEqual([
			['Name', 'Value'],
			['Item', '100']
		]);
	});

	it('should generate CSV string', () => {
		const data = [
			['Name', 'Value'],
			['Item', '100']
		];

		const csv = data.map((row) => row.join(',')).join('\n');
		expect(csv).toBe('Name,Value\nItem,100');
	});

	it('should escape CSV values with quotes', () => {
		const escapeCSV = (value: string): string => {
			if (value.includes(',') || value.includes('"') || value.includes('\n')) {
				return `"${value.replace(/"/g, '""')}"`;
			}
			return value;
		};

		expect(escapeCSV('Normal')).toBe('Normal');
		expect(escapeCSV('Has, comma')).toBe('"Has, comma"');
		expect(escapeCSV('Has "quote"')).toBe('"Has ""quote"""');
		expect(escapeCSV('Has\nnewline')).toBe('"Has\nnewline"');
	});
});

describe('Browser-Specific: Code Syntax Highlighting', () => {
	it('should create highlighted code structure', () => {
		// Simulating what shiki would produce
		const highlightedCode = '<pre><code class="language-javascript"><span class="token keyword">const</span> x = 1;</code></pre>';

		const parser = new DOMParser();
		const doc = parser.parseFromString(highlightedCode, 'text/html');

		expect(doc.querySelector('pre')).not.toBeNull();
		expect(doc.querySelector('code')).not.toBeNull();
		expect(doc.querySelector('.token')).not.toBeNull();
	});
});
