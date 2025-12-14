/**
 * Markdown Block Extension for TipTap
 *
 * Creates a distinct visual block for Markdown content
 * with syntax highlighting and live preview
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface MarkdownBlockOptions {
	HTMLAttributes: Record<string, any>;
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		markdownBlock: {
			setMarkdownBlock: () => ReturnType;
		};
	}
}

export const MarkdownBlock = Node.create<MarkdownBlockOptions>({
	name: 'markdownBlock',

	group: 'block',

	content: 'text*',

	marks: '',

	defining: true,

	addOptions() {
		return {
			HTMLAttributes: {},
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="markdown-block"]',
			},
		];
	},

	renderHTML({ HTMLAttributes }) {
		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'markdown-block',
				class: 'markdown-block',
			}),
			['div', { class: 'markdown-block-header' },
				['span', { class: 'markdown-block-icon' }, 'M↓'],
				['span', { class: 'markdown-block-label' }, 'Markdown'],
			],
			['div', { class: 'markdown-block-content' }, 0],
		];
	},

	addCommands() {
		return {
			setMarkdownBlock:
				() =>
				({ commands }) => {
					return commands.insertContent({
						type: this.name,
						content: [{ type: 'text', text: '' }],
					});
				},
		};
	},

	addKeyboardShortcuts() {
		return {
			'Mod-Alt-m': () => this.editor.commands.setMarkdownBlock(),
		};
	},
});

export default MarkdownBlock;
