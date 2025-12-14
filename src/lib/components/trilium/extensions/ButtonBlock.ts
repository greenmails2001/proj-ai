/**
 * Button Block Extension for TipTap
 *
 * Creates an interactive button block with form editor
 * like Ghost CMS button blocks
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface ButtonBlockOptions {
	HTMLAttributes: Record<string, any>;
}

export interface ButtonBlockAttrs {
	text: string;
	url: string;
	style: 'primary' | 'secondary' | 'outline' | 'text';
	align: 'left' | 'center' | 'right';
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		buttonBlock: {
			setButtonBlock: (attrs?: Partial<ButtonBlockAttrs>) => ReturnType;
			updateButtonBlock: (attrs: Partial<ButtonBlockAttrs>) => ReturnType;
		};
	}
}

export const ButtonBlock = Node.create<ButtonBlockOptions>({
	name: 'buttonBlock',

	group: 'block',

	atom: true, // Not editable inline

	addOptions() {
		return {
			HTMLAttributes: {},
		};
	},

	addAttributes() {
		return {
			text: {
				default: 'Click me',
			},
			url: {
				default: '#',
			},
			style: {
				default: 'primary',
			},
			align: {
				default: 'center',
			},
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="button-block"]',
			},
		];
	},

	renderHTML({ node, HTMLAttributes }) {
		const { text, url, style, align } = node.attrs;

		// Style classes for button variants
		const styleClasses: Record<string, string> = {
			primary: 'bg-blue-600 text-white hover:bg-blue-700',
			secondary: 'bg-gray-600 text-white hover:bg-gray-700',
			outline: 'border-2 border-blue-600 text-blue-600 hover:bg-blue-50',
			text: 'text-blue-600 hover:underline',
		};

		const alignClasses: Record<string, string> = {
			left: 'justify-start',
			center: 'justify-center',
			right: 'justify-end',
		};

		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'button-block',
				'data-text': text,
				'data-url': url,
				'data-style': style,
				'data-align': align,
				class: `button-block flex ${alignClasses[align] || 'justify-center'}`,
			}),
			['div', { class: 'button-block-wrapper relative group' },
				['a', {
					href: url,
					class: `button-block-btn px-6 py-3 rounded-lg font-medium transition-all ${styleClasses[style] || styleClasses.primary}`,
					target: '_blank',
					rel: 'noopener noreferrer',
				}, text],
				['button', {
					class: 'button-block-edit absolute -top-2 -right-2 p-1 bg-white dark:bg-gray-800 rounded-full shadow-lg opacity-0 group-hover:opacity-100 transition-opacity',
					'data-action': 'edit-button',
					type: 'button',
				},
					['svg', {
						class: 'w-4 h-4 text-gray-600 dark:text-gray-400',
						fill: 'none',
						stroke: 'currentColor',
						viewBox: '0 0 24 24',
					},
						['path', {
							'stroke-linecap': 'round',
							'stroke-linejoin': 'round',
							'stroke-width': '2',
							d: 'M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z',
						}],
					],
				],
			],
		];
	},

	addCommands() {
		return {
			setButtonBlock:
				(attrs = {}) =>
				({ commands }) => {
					return commands.insertContent({
						type: this.name,
						attrs: {
							text: 'Click me',
							url: '#',
							style: 'primary',
							align: 'center',
							...attrs,
						},
					});
				},
			updateButtonBlock:
				(attrs) =>
				({ tr, state }) => {
					const { selection } = state;
					const node = state.doc.nodeAt(selection.from);
					if (node?.type.name === this.name) {
						tr.setNodeMarkup(selection.from, undefined, {
							...node.attrs,
							...attrs,
						});
						return true;
					}
					return false;
				},
		};
	},

	addKeyboardShortcuts() {
		return {
			'Mod-Alt-b': () => this.editor.commands.setButtonBlock(),
		};
	},
});

export default ButtonBlock;
