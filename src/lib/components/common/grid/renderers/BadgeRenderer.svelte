<script lang="ts">
	/**
	 * BadgeRenderer - Display status badge in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'status',
	 *   cellRenderer: BadgeRenderer,
	 *   cellRendererParams: {
	 *     colorMap: {
	 *       'Active': 'success',
	 *       'Pending': 'warning',
	 *       'Inactive': 'error',
	 *       'Draft': 'info',
	 *       'default': 'neutral'
	 *     },
	 *     variant: 'filled', // 'filled' | 'outlined' | 'soft'
	 *     size: 'sm',        // 'xs' | 'sm' | 'md'
	 *     dot: false,        // Show dot indicator
	 *     icon: null         // Optional icon before text
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	type ColorType = 'success' | 'warning' | 'error' | 'info' | 'neutral' | 'primary';
	type VariantType = 'filled' | 'outlined' | 'soft';
	type SizeType = 'xs' | 'sm' | 'md';

	export let params: ICellRendererParams & {
		colorMap?: Record<string, ColorType>;
		variant?: VariantType;
		size?: SizeType;
		dot?: boolean;
		icon?: string;
	};

	// Defaults
	$: colorMap = (params.colorMap ?? { default: 'neutral' }) as Record<string, ColorType>;
	$: variant = params.variant ?? 'soft';
	$: size = params.size ?? 'sm';
	$: showDot = params.dot ?? false;
	$: icon = params.icon;

	// Get value and color
	$: value = params.value ?? '';
	$: displayValue = String(value);
	$: color = (colorMap[displayValue] ?? colorMap['default'] ?? 'neutral') as ColorType;

	// Color definitions
	const colors: Record<ColorType, { bg: string; text: string; border: string; dot: string }> = {
		success: {
			bg: 'rgba(16, 185, 129, 0.1)',
			text: '#059669',
			border: '#10B981',
			dot: '#10B981'
		},
		warning: {
			bg: 'rgba(245, 158, 11, 0.1)',
			text: '#D97706',
			border: '#F59E0B',
			dot: '#F59E0B'
		},
		error: {
			bg: 'rgba(239, 68, 68, 0.1)',
			text: '#DC2626',
			border: '#EF4444',
			dot: '#EF4444'
		},
		info: {
			bg: 'rgba(59, 130, 246, 0.1)',
			text: '#2563EB',
			border: '#3B82F6',
			dot: '#3B82F6'
		},
		neutral: {
			bg: 'rgba(107, 114, 128, 0.1)',
			text: '#4B5563',
			border: '#9CA3AF',
			dot: '#9CA3AF'
		},
		primary: {
			bg: 'rgba(217, 119, 6, 0.1)',
			text: '#B45309',
			border: '#D97706',
			dot: '#D97706'
		}
	};

	$: colorDef = colors[color] || colors.neutral;

	// Size definitions
	const sizes: Record<SizeType, { fontSize: string; padding: string; height: string }> = {
		xs: { fontSize: '10px', padding: '2px 6px', height: '18px' },
		sm: { fontSize: '11px', padding: '3px 8px', height: '22px' },
		md: { fontSize: '12px', padding: '4px 10px', height: '26px' }
	};

	$: sizeDef = sizes[size] || sizes.sm;

	// Variant styles
	function getVariantStyle(variant: VariantType, colorDef: typeof colors.neutral): string {
		switch (variant) {
			case 'filled':
				return `background: ${colorDef.border}; color: white;`;
			case 'outlined':
				return `background: transparent; color: ${colorDef.text}; border: 1px solid ${colorDef.border};`;
			case 'soft':
			default:
				return `background: ${colorDef.bg}; color: ${colorDef.text};`;
		}
	}

	$: variantStyle = getVariantStyle(variant, colorDef);
</script>

{#if displayValue}
	<span
		class="badge"
		class:has-dot={showDot}
		class:has-icon={icon}
		style="{variantStyle} font-size: {sizeDef.fontSize}; padding: {sizeDef.padding}; height: {sizeDef.height};"
	>
		{#if showDot}
			<span class="badge-dot" style="background: {colorDef.dot};"></span>
		{/if}
		{#if icon}
			<span class="badge-icon">{icon}</span>
		{/if}
		<span class="badge-text">{displayValue}</span>
	</span>
{/if}

<style>
	.badge {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 5px;
		border-radius: 9999px;
		font-weight: 500;
		white-space: nowrap;
		line-height: 1;
		vertical-align: middle;
	}

	.badge-dot {
		width: 6px;
		height: 6px;
		border-radius: 50%;
		flex-shrink: 0;
	}

	.badge-icon {
		font-size: 1em;
		line-height: 1;
	}

	.badge-text {
		line-height: 1;
	}

	/* Dark mode adjustments */
	:global(.ag-theme-quartz-dark) .badge {
		filter: brightness(1.1);
	}
</style>
