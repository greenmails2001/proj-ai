<script lang="ts">
	/**
	 * ButtonRenderer - Display action buttons in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'actions',
	 *   cellRenderer: ButtonRenderer,
	 *   cellRendererParams: {
	 *     buttons: [
	 *       {
	 *         icon: 'edit',        // Icon name or emoji
	 *         label: 'Edit',       // Button label (optional)
	 *         tooltip: 'Edit row',
	 *         variant: 'ghost',    // 'primary' | 'secondary' | 'ghost' | 'danger'
	 *         onClick: (data, rowIndex) => handleEdit(data)
	 *       },
	 *       {
	 *         icon: 'delete',
	 *         tooltip: 'Delete',
	 *         variant: 'danger',
	 *         confirm: true,       // Show confirmation
	 *         confirmMessage: 'Are you sure?',
	 *         onClick: (data) => handleDelete(data)
	 *       }
	 *     ],
	 *     gap: 4,                  // Gap between buttons
	 *     align: 'center'         // 'left' | 'center' | 'right'
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	interface ButtonConfig {
		icon?: string;
		label?: string;
		tooltip?: string;
		variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
		disabled?: boolean | ((data: any) => boolean);
		hidden?: boolean | ((data: any) => boolean);
		confirm?: boolean;
		confirmMessage?: string;
		onClick: (data: any, rowIndex: number, event: MouseEvent) => void;
	}

	export let params: ICellRendererParams & {
		buttons?: ButtonConfig[];
		gap?: number;
		align?: 'left' | 'center' | 'right';
	};

	// Defaults
	$: buttons = params.buttons ?? [];
	$: gap = params.gap ?? 4;
	$: align = params.align ?? 'center';
	$: rowData = params.data;
	$: rowIndex = params.node?.rowIndex ?? 0;

	// Icon mappings
	const iconMap: Record<string, string> = {
		edit: '✏️',
		delete: '🗑️',
		view: '👁️',
		copy: '📋',
		download: '⬇️',
		upload: '⬆️',
		share: '🔗',
		settings: '⚙️',
		star: '⭐',
		heart: '❤️',
		check: '✓',
		close: '✕',
		add: '+',
		remove: '-',
		linkedin: 'in',
		email: '✉️',
		phone: '📞',
		refresh: '🔄',
		save: '💾',
		cancel: '✕'
	};

	function getIcon(icon: string): string {
		return iconMap[icon.toLowerCase()] ?? icon;
	}

	function isDisabled(btn: ButtonConfig): boolean {
		if (typeof btn.disabled === 'function') {
			return btn.disabled(rowData);
		}
		return btn.disabled ?? false;
	}

	function isHidden(btn: ButtonConfig): boolean {
		if (typeof btn.hidden === 'function') {
			return btn.hidden(rowData);
		}
		return btn.hidden ?? false;
	}

	function handleClick(btn: ButtonConfig, event: MouseEvent) {
		event.stopPropagation();

		if (isDisabled(btn)) return;

		if (btn.confirm) {
			const message = btn.confirmMessage ?? 'Are you sure you want to proceed?';
			if (!confirm(message)) return;
		}

		btn.onClick(rowData, rowIndex, event);
	}

	// Variant styles
	const variantClasses: Record<string, string> = {
		primary: 'btn-primary',
		secondary: 'btn-secondary',
		ghost: 'btn-ghost',
		danger: 'btn-danger'
	};
</script>

<div class="button-cell" style="gap: {gap}px; justify-content: {align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center'};">
	{#each buttons as btn}
		{#if !isHidden(btn)}
			<button
				type="button"
				class="action-btn {variantClasses[btn.variant ?? 'ghost']}"
				class:icon-only={!btn.label && btn.icon}
				class:with-label={btn.label}
				disabled={isDisabled(btn)}
				title={btn.tooltip ?? btn.label ?? ''}
				on:click={(e) => handleClick(btn, e)}
			>
				{#if btn.icon}
					<span class="btn-icon">{getIcon(btn.icon)}</span>
				{/if}
				{#if btn.label}
					<span class="btn-label">{btn.label}</span>
				{/if}
			</button>
		{/if}
	{/each}
</div>

<style>
	.button-cell {
		display: flex;
		align-items: center;
		height: 100%;
		padding: 0 4px;
	}

	.action-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 4px;
		border: none;
		cursor: pointer;
		font-size: 12px;
		font-weight: 500;
		transition: all 0.15s ease;
		border-radius: 4px;
		white-space: nowrap;
	}

	.action-btn:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.action-btn.icon-only {
		width: 28px;
		height: 28px;
		padding: 0;
	}

	.action-btn.with-label {
		padding: 4px 10px;
		height: 28px;
	}

	.btn-icon {
		font-size: 14px;
		line-height: 1;
	}

	.btn-label {
		line-height: 1;
	}

	/* Variants */
	.btn-primary {
		background: #D97706;
		color: white;
	}

	.btn-primary:hover:not(:disabled) {
		background: #B45309;
	}

	.btn-secondary {
		background: #E5E7EB;
		color: #374151;
	}

	.btn-secondary:hover:not(:disabled) {
		background: #D1D5DB;
	}

	.btn-ghost {
		background: transparent;
		color: #6B7280;
	}

	.btn-ghost:hover:not(:disabled) {
		background: #F3F4F6;
		color: #374151;
	}

	.btn-danger {
		background: transparent;
		color: #DC2626;
	}

	.btn-danger:hover:not(:disabled) {
		background: #FEE2E2;
	}

	/* Dark mode */
	:global(.ag-theme-quartz-dark) .btn-secondary {
		background: #374151;
		color: #E5E7EB;
	}

	:global(.ag-theme-quartz-dark) .btn-secondary:hover:not(:disabled) {
		background: #4B5563;
	}

	:global(.ag-theme-quartz-dark) .btn-ghost {
		color: #9CA3AF;
	}

	:global(.ag-theme-quartz-dark) .btn-ghost:hover:not(:disabled) {
		background: #374151;
		color: #E5E7EB;
	}

	:global(.ag-theme-quartz-dark) .btn-danger:hover:not(:disabled) {
		background: rgba(220, 38, 38, 0.2);
	}
</style>
