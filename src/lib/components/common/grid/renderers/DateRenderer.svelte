<script lang="ts">
	/**
	 * DateRenderer - Display formatted dates in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'createdAt',
	 *   cellRenderer: DateRenderer,
	 *   cellRendererParams: {
	 *     format: 'short',        // 'short' | 'medium' | 'long' | 'full' | 'relative' | 'custom'
	 *     customFormat: 'yyyy-MM-dd', // Custom format string (when format='custom')
	 *     locale: 'en-US',        // Locale for formatting
	 *     showTime: true,         // Include time
	 *     showSeconds: false,     // Include seconds in time
	 *     timezone: 'local',      // Timezone
	 *     relativeThreshold: 7,   // Days before switching from relative to absolute
	 *     emptyText: '-'          // Text when no date
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	type DateFormat = 'short' | 'medium' | 'long' | 'full' | 'relative' | 'custom';

	export let params: ICellRendererParams & {
		format?: DateFormat;
		customFormat?: string;
		locale?: string;
		showTime?: boolean;
		showSeconds?: boolean;
		timezone?: string;
		relativeThreshold?: number;
		emptyText?: string;
	};

	// Defaults
	$: format = params.format ?? 'medium';
	$: customFormat = params.customFormat ?? 'yyyy-MM-dd';
	$: locale = params.locale ?? 'en-US';
	$: showTime = params.showTime ?? false;
	$: showSeconds = params.showSeconds ?? false;
	$: relativeThreshold = params.relativeThreshold ?? 7;
	$: emptyText = params.emptyText ?? '-';

	// Parse date value
	function parseDate(value: any): Date | null {
		if (!value) return null;
		if (value instanceof Date) return value;
		if (typeof value === 'number') {
			// Handle Unix timestamp (seconds or milliseconds)
			if (value < 10000000000) return new Date(value * 1000);
			return new Date(value);
		}
		if (typeof value === 'string') {
			const parsed = new Date(value);
			return isNaN(parsed.getTime()) ? null : parsed;
		}
		return null;
	}

	$: date = parseDate(params.value);

	// Relative time formatting
	function getRelativeTime(date: Date): string {
		const now = new Date();
		const diffMs = now.getTime() - date.getTime();
		const diffSecs = Math.floor(diffMs / 1000);
		const diffMins = Math.floor(diffSecs / 60);
		const diffHours = Math.floor(diffMins / 60);
		const diffDays = Math.floor(diffHours / 24);

		if (diffSecs < 60) return 'just now';
		if (diffMins < 60) return `${diffMins}m ago`;
		if (diffHours < 24) return `${diffHours}h ago`;
		if (diffDays === 1) return 'yesterday';
		if (diffDays < relativeThreshold) return `${diffDays}d ago`;
		return null; // Fall back to absolute
	}

	// Format date based on settings
	function formatDate(date: Date): string {
		if (format === 'relative') {
			const relative = getRelativeTime(date);
			if (relative) return relative;
			// Fall back to short format for older dates
		}

		const dateOptions: Intl.DateTimeFormatOptions = {};
		const timeOptions: Intl.DateTimeFormatOptions = {};

		// Date format options
		switch (format) {
			case 'short':
				dateOptions.year = 'numeric';
				dateOptions.month = '2-digit';
				dateOptions.day = '2-digit';
				break;
			case 'medium':
				dateOptions.year = 'numeric';
				dateOptions.month = 'short';
				dateOptions.day = 'numeric';
				break;
			case 'long':
				dateOptions.year = 'numeric';
				dateOptions.month = 'long';
				dateOptions.day = 'numeric';
				dateOptions.weekday = 'short';
				break;
			case 'full':
				dateOptions.year = 'numeric';
				dateOptions.month = 'long';
				dateOptions.day = 'numeric';
				dateOptions.weekday = 'long';
				break;
			case 'custom':
				return formatCustom(date, customFormat);
			default:
				dateOptions.year = 'numeric';
				dateOptions.month = 'short';
				dateOptions.day = 'numeric';
		}

		// Time options
		if (showTime) {
			timeOptions.hour = '2-digit';
			timeOptions.minute = '2-digit';
			if (showSeconds) {
				timeOptions.second = '2-digit';
			}
		}

		const options = { ...dateOptions, ...timeOptions };
		return new Intl.DateTimeFormat(locale, options).format(date);
	}

	// Custom format (simple implementation)
	function formatCustom(date: Date, format: string): string {
		const pad = (n: number) => n.toString().padStart(2, '0');

		return format
			.replace('yyyy', date.getFullYear().toString())
			.replace('yy', date.getFullYear().toString().slice(-2))
			.replace('MM', pad(date.getMonth() + 1))
			.replace('M', (date.getMonth() + 1).toString())
			.replace('dd', pad(date.getDate()))
			.replace('d', date.getDate().toString())
			.replace('HH', pad(date.getHours()))
			.replace('H', date.getHours().toString())
			.replace('hh', pad(date.getHours() % 12 || 12))
			.replace('h', (date.getHours() % 12 || 12).toString())
			.replace('mm', pad(date.getMinutes()))
			.replace('m', date.getMinutes().toString())
			.replace('ss', pad(date.getSeconds()))
			.replace('s', date.getSeconds().toString())
			.replace('a', date.getHours() < 12 ? 'AM' : 'PM');
	}

	$: formattedDate = date ? formatDate(date) : emptyText;
	$: isRelative = format === 'relative' && date && getRelativeTime(date) !== null;
</script>

<span class="date-cell" class:relative={isRelative} title={date?.toISOString()}>
	{formattedDate}
</span>

<style>
	.date-cell {
		white-space: nowrap;
		color: var(--ag-foreground-color, #374151);
	}

	.date-cell.relative {
		color: var(--ag-secondary-foreground-color, #6B7280);
		font-style: italic;
	}
</style>
