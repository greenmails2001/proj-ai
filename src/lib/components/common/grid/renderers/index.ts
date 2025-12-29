/**
 * AG Grid Cell Renderers
 *
 * Custom cell renderers for WebUIGrid and WebUITreeGrid.
 * These renderers provide Enterprise-like functionality using Community Edition.
 */

// Import renderers
import AvatarRenderer from './AvatarRenderer.svelte';
import BadgeRenderer from './BadgeRenderer.svelte';
import ButtonRenderer from './ButtonRenderer.svelte';
import IconRenderer from './IconRenderer.svelte';
import ProgressRenderer from './ProgressRenderer.svelte';
import RatingRenderer from './RatingRenderer.svelte';
import CurrencyRenderer from './CurrencyRenderer.svelte';
import LinkRenderer from './LinkRenderer.svelte';
import CheckboxRenderer from './CheckboxRenderer.svelte';
import DateRenderer from './DateRenderer.svelte';

// Export all renderers
export {
	AvatarRenderer,
	BadgeRenderer,
	ButtonRenderer,
	IconRenderer,
	ProgressRenderer,
	RatingRenderer,
	CurrencyRenderer,
	LinkRenderer,
	CheckboxRenderer,
	DateRenderer
};

/**
 * Register renderers with AG Grid
 *
 * Usage:
 * ```ts
 * import { registerRenderers } from '$lib/components/common/grid/renderers';
 *
 * const gridOptions = {
 *   components: registerRenderers()
 * };
 * ```
 *
 * Then use in columnDef:
 * {
 *   field: 'avatar',
 *   cellRenderer: 'avatarRenderer'
 * }
 */
export function registerRenderers() {
	return {
		avatarRenderer: AvatarRenderer,
		badgeRenderer: BadgeRenderer,
		buttonRenderer: ButtonRenderer,
		iconRenderer: IconRenderer,
		progressRenderer: ProgressRenderer,
		ratingRenderer: RatingRenderer,
		currencyRenderer: CurrencyRenderer,
		linkRenderer: LinkRenderer,
		checkboxRenderer: CheckboxRenderer,
		dateRenderer: DateRenderer
	};
}

/**
 * Renderer type definitions for TypeScript
 */
export type RendererName =
	| 'avatarRenderer'
	| 'badgeRenderer'
	| 'buttonRenderer'
	| 'iconRenderer'
	| 'progressRenderer'
	| 'ratingRenderer'
	| 'currencyRenderer'
	| 'linkRenderer'
	| 'checkboxRenderer'
	| 'dateRenderer';
