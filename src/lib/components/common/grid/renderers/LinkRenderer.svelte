<script lang="ts">
	/**
	 * LinkRenderer - Display clickable links in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'website',
	 *   cellRenderer: LinkRenderer,
	 *   cellRendererParams: {
	 *     hrefField: 'url',       // Field containing URL (default: use value)
	 *     labelField: 'title',    // Field for display text (default: use value)
	 *     target: '_blank',       // Link target
	 *     icon: 'external',       // 'external' | 'link' | 'none' | custom
	 *     truncate: true,         // Truncate long text
	 *     maxLength: 30,          // Max characters before truncate
	 *     onClick: (url, data) => {} // Custom click handler (prevents default navigation)
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	export let params: ICellRendererParams & {
		hrefField?: string;
		labelField?: string;
		target?: string;
		icon?: 'external' | 'link' | 'none' | string;
		truncate?: boolean;
		maxLength?: number;
		onClick?: (url: string, data: any, event: MouseEvent) => void;
	};

	// Defaults
	$: hrefField = params.hrefField;
	$: labelField = params.labelField;
	$: target = params.target ?? '_blank';
	$: icon = params.icon ?? 'external';
	$: truncate = params.truncate ?? true;
	$: maxLength = params.maxLength ?? 40;
	$: onClick = params.onClick;

	// Get values
	$: href = hrefField ? params.data?.[hrefField] : params.value;
	$: rawLabel = labelField ? params.data?.[labelField] : params.value;
	$: label = String(rawLabel ?? '');

	// Truncate label
	function truncateText(text: string, max: number): string {
		if (!truncate || text.length <= max) return text;
		return text.substring(0, max - 3) + '...';
	}

	$: displayLabel = truncateText(label, maxLength);

	// Icon SVGs
	const icons = {
		external: `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
			<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
			<polyline points="15 3 21 3 21 9"></polyline>
			<line x1="10" y1="14" x2="21" y2="3"></line>
		</svg>`,
		link: `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
			<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>
			<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>
		</svg>`
	};

	function handleClick(event: MouseEvent) {
		if (onClick) {
			event.preventDefault();
			onClick(href, params.data, event);
		}
	}

	$: iconSvg = icon === 'none' ? '' : (icons[icon as keyof typeof icons] ?? icon);
</script>

{#if href}
	<a
		{href}
		{target}
		class="link-cell"
		rel={target === '_blank' ? 'noopener noreferrer' : undefined}
		title={label}
		on:click={handleClick}
	>
		<span class="link-text">{displayLabel}</span>
		{#if iconSvg}
			<span class="link-icon">{@html iconSvg}</span>
		{/if}
	</a>
{:else}
	<span class="link-empty">-</span>
{/if}

<style>
	.link-cell {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		color: #2563EB;
		text-decoration: none;
		transition: color 0.15s ease;
	}

	.link-cell:hover {
		color: #1D4ED8;
		text-decoration: underline;
	}

	.link-text {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.link-icon {
		display: inline-flex;
		align-items: center;
		opacity: 0.7;
		flex-shrink: 0;
	}

	.link-cell:hover .link-icon {
		opacity: 1;
	}

	.link-empty {
		color: var(--ag-secondary-foreground-color, #9CA3AF);
	}

	/* Dark mode */
	:global(.ag-theme-quartz-dark) .link-cell {
		color: #60A5FA;
	}

	:global(.ag-theme-quartz-dark) .link-cell:hover {
		color: #93C5FD;
	}
</style>
