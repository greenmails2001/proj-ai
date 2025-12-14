/**
 * ImageGallery Extension for TipTap
 *
 * Auto-detects multiple consecutive images and displays them in a grid layout
 * Similar to TriliumNext's image gallery feature
 */
import { Node, mergeAttributes } from '@tiptap/core';

export interface ImageGalleryOptions {
	HTMLAttributes: Record<string, unknown>;
	columns: number;
}

declare module '@tiptap/core' {
	interface Commands<ReturnType> {
		imageGallery: {
			setImageGallery: (options: { images: { src: string; alt?: string }[] }) => ReturnType;
			toggleGalleryColumns: (columns: number) => ReturnType;
		};
	}
}

export const ImageGallery = Node.create<ImageGalleryOptions>({
	name: 'imageGallery',

	group: 'block',

	content: 'image+',

	defining: true,

	addOptions() {
		return {
			HTMLAttributes: {},
			columns: 3
		};
	},

	addAttributes() {
		return {
			columns: {
				default: 3,
				parseHTML: (element) => parseInt(element.getAttribute('data-columns') || '3'),
				renderHTML: (attributes) => ({
					'data-columns': attributes.columns
				})
			},
			layout: {
				default: 'grid',
				parseHTML: (element) => element.getAttribute('data-layout') || 'grid',
				renderHTML: (attributes) => ({
					'data-layout': attributes.layout
				})
			}
		};
	},

	parseHTML() {
		return [
			{
				tag: 'div[data-type="image-gallery"]'
			}
		];
	},

	renderHTML({ node, HTMLAttributes }) {
		const columns = node.attrs.columns || 3;
		const layout = node.attrs.layout || 'grid';

		return [
			'div',
			mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
				'data-type': 'image-gallery',
				'data-columns': columns,
				'data-layout': layout,
				class: `image-gallery image-gallery-${layout} columns-${columns}`
			}),
			0
		];
	},

	addCommands() {
		return {
			setImageGallery:
				({ images }) =>
				({ commands }) => {
					// Create gallery with images
					const content = images.map((img) => ({
						type: 'image',
						attrs: { src: img.src, alt: img.alt || '' }
					}));

					return commands.insertContent({
						type: this.name,
						attrs: { columns: Math.min(images.length, 4) },
						content
					});
				},

			toggleGalleryColumns:
				(columns) =>
				({ commands }) => {
					return commands.updateAttributes(this.name, { columns });
				}
		};
	}
});
