/**
 * ContentCard Extension for TipTap
 *
 * Creates card-style containers for content blocks
 * Similar to TriliumNext's card layout for grouped content
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface ContentCardOptions {
	HTMLAttributes: Record<string, unknown>;
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		contentCard: {
			setContentCard: (options?: { title?: string; icon?: string; color?: string }) => ReturnType;
			updateCardTitle: (title: string) => ReturnType;
			updateCardColor: (color: string) => ReturnType;
		};
	}
}

export const ContentCard = Node.create<ContentCardOptions>({
	name: 'contentCard',

	group: 'block',

	content: 'block+',

	defining: true,

	addOptions() {
		return {
			HTMLAttributes: {}
		};
	},

	addAttributes() {
		return {
			title: {
				default: '',
				parseHTML: (element) => element.getAttribute('data-title') || '',
				renderHTML: (attributes) => ({
					'data-title': attributes.title
				})
			},
			icon: {
				default: '',
				parseHTML: (element) => element.getAttribute('data-icon') || '',
				renderHTML: (attributes) => ({
					'data-icon': attributes.icon
				})
			},
			color: {
				default: 'default', // default, blue, green, yellow, red, purple
				parseHTML: (element) => element.getAttribute('data-color') || 'default',
				renderHTML: (attributes) => ({
					'data-color': attributes.color
				})
			},
			collapsible: {
				default: false,
				parseHTML: (element) => element.getAttribute('data-collapsible') === 'true',
				renderHTML: (attributes) => ({
					'data-collapsible': attributes.collapsible ? 'true' : 'false'
				})
			},
			collapsed: {
				default: false,
				parseHTML: (element) => element.getAttribute('data-collapsed') === 'true',
				renderHTML: (attributes) => ({
					'data-collapsed': attributes.collapsed ? 'true' : 'false'
				})
			}
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="content-card"]'
			}
		];
	},

	renderHTML({ node, HTMLAttributes }) {
		const { title, icon, color, collapsible, collapsed } = node.attrs;

		const headerContent = [];
		if (icon) {
			headerContent.push(['span', { class: 'content-card-icon' }, icon]);
		}
		if (title) {
			headerContent.push(['span', { class: 'content-card-title' }, title]);
		}
		if (collapsible) {
			headerContent.push([
				'button',
				{ class: 'content-card-toggle', type: 'button' },
				collapsed ? '+' : '-'
			]);
		}

		const cardClasses = ['content-card', `content-card-${color}`];
		if (collapsed) cardClasses.push('content-card-collapsed');

		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'content-card',
				class: cardClasses.join(' ')
			}),
			title || icon
				? ['div', { class: 'content-card-header' }, ...headerContent]
				: '',
			['div', { class: 'content-card-body' }, 0]
		];
	},

	addCommands() {
		return {
			setContentCard:
				(options = {}) =>
				({ commands }) => {
					return commands.wrapIn(this.name, {
						title: options.title || '',
						icon: options.icon || '',
						color: options.color || 'default'
					});
				},

			updateCardTitle:
				(title) =>
				({ commands }) => {
					return commands.updateAttributes(this.name, { title });
				},

			updateCardColor:
				(color) =>
				({ commands }) => {
					return commands.updateAttributes(this.name, { color });
				}
		};
	}
});
