/**
 * HTML Block Extension for TipTap
 *
 * Creates a distinct visual block for HTML content
 * with green border styling like TriliumNext
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface HTMLBlockOptions {
	HTMLAttributes: Record<string, any>;
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		htmlBlock: {
			setHtmlBlock: () => ReturnType;
		};
	}
}

export const HTMLBlock = Node.create<HTMLBlockOptions>({
	name: 'htmlBlock',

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
				tag: 'div[data-type="html-block"]',
			},
		];
	},

	renderHTML({ HTMLAttributes }) {
		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'html-block',
				class: 'html-block',
			}),
			['div', { class: 'html-block-header' },
				['span', { class: 'html-block-icon' }, '</>' ],
				['span', { class: 'html-block-label' }, 'HTML'],
			],
			['div', { class: 'html-block-content' }, 0],
		];
	},

	addCommands() {
		return {
			setHtmlBlock:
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
			'Mod-Alt-h': () => this.editor.commands.setHtmlBlock(),
		};
	},
});

export default HTMLBlock;
