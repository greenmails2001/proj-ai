/**
 * ContentColumns Extension for TipTap
 *
 * Creates multi-column layouts for content, similar to TriliumNext's auto-layout
 * Supports 2, 3, or 4 column layouts with equal or custom widths
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface ContentColumnsOptions {
	HTMLAttributes: Record<string, unknown>;
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		contentColumns: {
			setColumns: (columns: number) => ReturnType;
			insertColumn: () => ReturnType;
			deleteColumn: () => ReturnType;
			splitToColumns: (columns: number) => ReturnType;
		};
	}
}

// Column wrapper node
export const ContentColumns = Node.create<ContentColumnsOptions>({
	name: 'contentColumns',

	group: 'block',

	content: 'contentColumn+',

	defining: true,

	addOptions() {
		return {
			HTMLAttributes: {}
		};
	},

	addAttributes() {
		return {
			columns: {
				default: 2,
				parseHTML: (element) => parseInt(element.getAttribute('data-columns') || '2'),
				renderHTML: (attributes) => ({
					'data-columns': attributes.columns
				})
			},
			layout: {
				default: 'equal', // equal, 1-2, 2-1, 1-1-2, etc.
				parseHTML: (element) => element.getAttribute('data-layout') || 'equal',
				renderHTML: (attributes) => ({
					'data-layout': attributes.layout
				})
			}
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="content-columns"]'
			}
		];
	},

	renderHTML({ node, HTMLAttributes }) {
		const columns = node.attrs.columns || 2;
		const layout = node.attrs.layout || 'equal';

		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'content-columns',
				'data-columns': columns,
				'data-layout': layout,
				class: `content-columns columns-${columns} layout-${layout}`
			}),
			0
		];
	},

	addCommands() {
		return {
			setColumns:
				(columns) =>
				({ commands }) => {
					return commands.updateAttributes(this.name, { columns });
				},

			insertColumn:
				() =>
				({ commands }) => {
					return commands.insertContent({
						type: 'contentColumn',
						content: [{ type: 'paragraph' }]
					});
				},

			deleteColumn:
				() =>
				({ commands, state }) => {
					// Delete the current column
					return commands.deleteNode('contentColumn');
				},

			splitToColumns:
				(columns) =>
				({ commands, state }) => {
					// Split current selection into N columns
					const columnContent = [];
					for (let i = 0; i < columns; i++) {
						columnContent.push({
							type: 'contentColumn',
							content: [{ type: 'paragraph', content: [] }]
						});
					}

					return commands.insertContent({
						type: this.name,
						attrs: { columns },
						content: columnContent
					});
				}
		};
	}
});

// Individual column node
export const ContentColumn = Node.create({
	name: 'contentColumn',

	group: 'block',

	content: 'block+',

	defining: true,

	addAttributes() {
		return {
			width: {
				default: null, // null = auto (equal distribution)
				parseHTML: (element) => element.getAttribute('data-width'),
				renderHTML: (attributes) => {
					if (!attributes.width) return {};
					return { 'data-width': attributes.width, style: `flex: 0 0 ${attributes.width}` };
				}
			}
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="content-column"]'
			}
		];
	},

	renderHTML({ HTMLAttributes }) {
		return [
			'div',
			mergeAttributes(HTMLAttributes, {
				'data-type': 'content-column',
				class: 'content-column'
			}),
			0
		];
	}
});
