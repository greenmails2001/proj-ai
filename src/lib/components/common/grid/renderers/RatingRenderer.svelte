<script lang="ts">
	/**
	 * RatingRenderer - Display star rating in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'rating',
	 *   cellRenderer: RatingRenderer,
	 *   cellRendererParams: {
	 *     max: 5,              // Maximum rating
	 *     icon: '★',          // Icon to use
	 *     emptyIcon: '☆',     // Empty icon
	 *     color: '#F59E0B',   // Filled color
	 *     emptyColor: '#D1D5DB', // Empty color
	 *     size: 14,           // Icon size
	 *     showValue: false,   // Show numeric value
	 *     editable: false,    // Allow editing by clicking
	 *     onChange: (value) => {} // Callback when changed
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	export let params: ICellRendererParams & {
		max?: number;
		icon?: string;
		emptyIcon?: string;
		color?: string;
		emptyColor?: string;
		size?: number;
		showValue?: boolean;
		editable?: boolean;
		onChange?: (value: number, data: any) => void;
	};

	// Defaults
	$: max = params.max ?? 5;
	$: icon = params.icon ?? '★';
	$: emptyIcon = params.emptyIcon ?? '☆';
	$: color = params.color ?? '#F59E0B';
	$: emptyColor = params.emptyColor ?? '#D1D5DB';
	$: size = params.size ?? 14;
	$: showValue = params.showValue ?? false;
	$: editable = params.editable ?? false;
	$: onChange = params.onChange;

	// Get value (support decimal like 3.5)
	$: value = typeof params.value === 'number' ? params.value : parseFloat(params.value) || 0;
	$: fullStars = Math.floor(value);
	$: hasHalf = value % 1 >= 0.5;
	$: emptyStars = Math.max(0, max - fullStars - (hasHalf ? 1 : 0));

	// Generate star array
	$: stars = [
		...Array(fullStars).fill('full'),
		...(hasHalf ? ['half'] : []),
		...Array(emptyStars).fill('empty')
	];

	let hoverValue: number | null = null;

	function handleClick(index: number) {
		if (!editable) return;
		const newValue = index + 1;
		if (onChange) {
			onChange(newValue, params.data);
		}
	}

	function handleHover(index: number | null) {
		if (!editable) return;
		hoverValue = index !== null ? index + 1 : null;
	}
</script>

<div class="rating-cell" class:editable>
	<div class="stars" on:mouseleave={() => handleHover(null)} role="presentation">
		{#each stars as type, i}
			{@const isActive = hoverValue !== null ? i < hoverValue : type !== 'empty'}
			<span
				class="star"
				class:active={isActive}
				class:half={type === 'half' && hoverValue === null}
				style="font-size: {size}px; color: {isActive ? color : emptyColor};"
				on:click={() => handleClick(i)}
				on:mouseenter={() => handleHover(i)}
				on:keypress={(e) => e.key === 'Enter' && handleClick(i)}
				role={editable ? 'button' : 'presentation'}
				tabindex={editable ? 0 : -1}
			>
				{isActive ? icon : emptyIcon}
			</span>
		{/each}
	</div>

	{#if showValue}
		<span class="rating-value" style="font-size: {size - 2}px;">
			{value.toFixed(1)}
		</span>
	{/if}
</div>

<style>
	.rating-cell {
		display: flex;
		align-items: center;
		height: 100%;
		gap: 6px;
	}

	.stars {
		display: flex;
		align-items: center;
		gap: 1px;
	}

	.star {
		line-height: 1;
		transition: color 0.1s ease, transform 0.1s ease;
	}

	.editable .star {
		cursor: pointer;
	}

	.editable .star:hover {
		transform: scale(1.2);
	}

	.rating-value {
		color: var(--ag-secondary-foreground-color, #6B7280);
		font-weight: 500;
	}
</style>
