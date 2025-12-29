<script lang="ts">
	/**
	 * CurrencyRenderer - Display formatted currency values in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'price',
	 *   cellRenderer: CurrencyRenderer,
	 *   cellRendererParams: {
	 *     currency: 'USD',       // Currency code
	 *     locale: 'en-US',       // Locale for formatting
	 *     showSymbol: true,      // Show currency symbol
	 *     decimals: 2,           // Decimal places
	 *     colorPositive: true,   // Green for positive
	 *     colorNegative: true,   // Red for negative
	 *     compact: false,        // Use compact notation (1K, 1M)
	 *     prefix: '',            // Custom prefix
	 *     suffix: ''             // Custom suffix
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	export let params: ICellRendererParams & {
		currency?: string;
		locale?: string;
		showSymbol?: boolean;
		decimals?: number;
		colorPositive?: boolean;
		colorNegative?: boolean;
		compact?: boolean;
		prefix?: string;
		suffix?: string;
	};

	// Defaults
	$: currency = params.currency ?? 'USD';
	$: locale = params.locale ?? 'en-US';
	$: showSymbol = params.showSymbol ?? true;
	$: decimals = params.decimals ?? 2;
	$: colorPositive = params.colorPositive ?? false;
	$: colorNegative = params.colorNegative ?? true;
	$: compact = params.compact ?? false;
	$: prefix = params.prefix ?? '';
	$: suffix = params.suffix ?? '';

	// Get value
	$: rawValue = typeof params.value === 'number' ? params.value : parseFloat(params.value);
	$: value = isNaN(rawValue) ? null : rawValue;

	// Currency symbols
	const currencySymbols: Record<string, string> = {
		USD: '$',
		EUR: '€',
		GBP: '£',
		JPY: '¥',
		VND: '₫',
		CNY: '¥',
		KRW: '₩',
		INR: '₹',
		BTC: '₿',
		ETH: 'Ξ'
	};

	$: symbol = showSymbol ? (currencySymbols[currency] ?? currency) : '';

	// Format value
	function formatValue(val: number): string {
		if (compact) {
			const formatter = new Intl.NumberFormat(locale, {
				notation: 'compact',
				compactDisplay: 'short',
				minimumFractionDigits: 0,
				maximumFractionDigits: 1
			});
			return formatter.format(val);
		}

		const formatter = new Intl.NumberFormat(locale, {
			minimumFractionDigits: decimals,
			maximumFractionDigits: decimals
		});
		return formatter.format(Math.abs(val));
	}

	$: formattedValue = value !== null ? formatValue(value) : '-';
	$: isPositive = value !== null && value > 0;
	$: isNegative = value !== null && value < 0;

	// Color classes
	$: colorClass = (isPositive && colorPositive) ? 'positive' :
	                (isNegative && colorNegative) ? 'negative' : '';
</script>

<span class="currency-cell {colorClass}">
	{#if value !== null}
		{#if isNegative}-{/if}{prefix}{symbol}{formattedValue}{suffix}
	{:else}
		<span class="currency-empty">-</span>
	{/if}
</span>

<style>
	.currency-cell {
		font-variant-numeric: tabular-nums;
		font-weight: 500;
		white-space: nowrap;
	}

	.currency-cell.positive {
		color: #10B981;
	}

	.currency-cell.negative {
		color: #EF4444;
	}

	.currency-empty {
		color: var(--ag-secondary-foreground-color, #9CA3AF);
	}

	/* Dark mode */
	:global(.ag-theme-quartz-dark) .currency-cell.positive {
		color: #34D399;
	}

	:global(.ag-theme-quartz-dark) .currency-cell.negative {
		color: #F87171;
	}
</style>
