<script lang="ts">
	/**
	 * IconRenderer - Display icons (flags, emojis, SVG) in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'country',
	 *   cellRenderer: IconRenderer,
	 *   cellRendererParams: {
	 *     type: 'flag',           // 'flag' | 'emoji' | 'svg' | 'image'
	 *     showLabel: true,        // Show text label after icon
	 *     labelField: 'countryName', // Field for label (default: same as value)
	 *     size: 20,               // Icon size in pixels
	 *     iconMap: {              // Custom icon mapping (for emoji/svg)
	 *       'US': '🇺🇸',
	 *       'UK': '🇬🇧'
	 *     }
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	type IconType = 'flag' | 'emoji' | 'svg' | 'image';

	export let params: ICellRendererParams & {
		type?: IconType;
		showLabel?: boolean;
		labelField?: string;
		size?: number;
		iconMap?: Record<string, string>;
		gap?: number;
	};

	// Defaults
	$: type = params.type ?? 'emoji';
	$: showLabel = params.showLabel ?? true;
	$: labelField = params.labelField;
	$: size = params.size ?? 18;
	$: iconMap = params.iconMap ?? {};
	$: gap = params.gap ?? 8;

	// Get values
	$: value = params.value ?? '';
	$: label = labelField ? params.data?.[labelField] : value;

	// Country code to flag emoji
	function countryCodeToFlag(code: string): string {
		if (!code || code.length !== 2) return '';
		const codePoints = code
			.toUpperCase()
			.split('')
			.map((char) => 127397 + char.charCodeAt(0));
		return String.fromCodePoint(...codePoints);
	}

	// Get icon based on type
	function getIcon(value: string): string {
		if (!value) return '';

		// Check custom iconMap first
		if (iconMap[value]) {
			return iconMap[value];
		}

		switch (type) {
			case 'flag':
				return countryCodeToFlag(value);
			case 'emoji':
				return value;
			default:
				return value;
		}
	}

	$: icon = getIcon(value);
	$: isImage = type === 'image' || type === 'svg';
</script>

<div class="icon-cell" style="gap: {gap}px;">
	{#if icon}
		{#if isImage}
			<img
				src={icon}
				alt={String(label)}
				class="icon-image"
				style="width: {size}px; height: {size}px;"
			/>
		{:else}
			<span class="icon-emoji" style="font-size: {size}px; line-height: 1;">
				{icon}
			</span>
		{/if}
	{/if}

	{#if showLabel && label}
		<span class="icon-label">{label}</span>
	{/if}
</div>

<style>
	.icon-cell {
		display: flex;
		align-items: center;
		height: 100%;
	}

	.icon-emoji {
		display: inline-flex;
		align-items: center;
		justify-content: center;
	}

	.icon-image {
		object-fit: contain;
		flex-shrink: 0;
	}

	.icon-label {
		font-size: 13px;
		color: var(--ag-foreground-color, #111827);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
</style>
