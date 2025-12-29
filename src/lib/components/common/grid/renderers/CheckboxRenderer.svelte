<script lang="ts">
	/**
	 * CheckboxRenderer - Display checkbox for boolean values in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'active',
	 *   cellRenderer: CheckboxRenderer,
	 *   cellRendererParams: {
	 *     editable: true,         // Allow clicking to toggle
	 *     disabled: false,        // Disable checkbox
	 *     disabledField: 'locked', // Field to check for disabled state
	 *     onChange: (value, data) => {}, // Callback when changed
	 *     labelTrue: 'Yes',       // Label when true (optional)
	 *     labelFalse: 'No',       // Label when false (optional)
	 *     showLabel: false        // Show label next to checkbox
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	export let params: ICellRendererParams & {
		editable?: boolean;
		disabled?: boolean;
		disabledField?: string;
		onChange?: (value: boolean, data: any) => void;
		labelTrue?: string;
		labelFalse?: string;
		showLabel?: boolean;
	};

	// Defaults
	$: editable = params.editable ?? false;
	$: disabledProp = params.disabled ?? false;
	$: disabledField = params.disabledField;
	$: onChange = params.onChange;
	$: labelTrue = params.labelTrue ?? 'Yes';
	$: labelFalse = params.labelFalse ?? 'No';
	$: showLabel = params.showLabel ?? false;

	// Get value
	$: value = params.value === true || params.value === 'true' || params.value === 1;

	// Disabled state
	$: isDisabled = disabledProp || (disabledField ? params.data?.[disabledField] : false);

	function handleChange(event: Event) {
		if (!editable || isDisabled) return;

		event.stopPropagation();
		const newValue = !value;

		if (onChange) {
			onChange(newValue, params.data);
		}

		// Update cell value via AG Grid API if available
		if (params.node && params.column) {
			params.node.setDataValue(params.column.getColId(), newValue);
		}
	}

	function handleKeyDown(event: KeyboardEvent) {
		if (event.key === ' ' || event.key === 'Enter') {
			event.preventDefault();
			handleChange(event as unknown as Event);
		}
	}
</script>

<div
	class="checkbox-cell"
	class:editable
	class:disabled={isDisabled}
	on:click={handleChange}
	on:keydown={handleKeyDown}
	role={editable ? 'checkbox' : 'presentation'}
	aria-checked={value}
	aria-disabled={isDisabled}
	tabindex={editable && !isDisabled ? 0 : -1}
>
	<span class="checkbox" class:checked={value}>
		{#if value}
			<svg class="check-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
				<polyline points="20 6 9 17 4 12"></polyline>
			</svg>
		{/if}
	</span>

	{#if showLabel}
		<span class="checkbox-label">{value ? labelTrue : labelFalse}</span>
	{/if}
</div>

<style>
	.checkbox-cell {
		display: flex;
		align-items: center;
		height: 100%;
		gap: 8px;
		user-select: none;
	}

	.checkbox-cell.editable:not(.disabled) {
		cursor: pointer;
	}

	.checkbox-cell.disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.checkbox {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 18px;
		height: 18px;
		border: 2px solid #D1D5DB;
		border-radius: 4px;
		background: white;
		transition: all 0.15s ease;
		flex-shrink: 0;
	}

	.checkbox.checked {
		background: #D97706;
		border-color: #D97706;
	}

	.check-icon {
		width: 12px;
		height: 12px;
		color: white;
	}

	.editable:not(.disabled):hover .checkbox:not(.checked) {
		border-color: #9CA3AF;
		background: #F9FAFB;
	}

	.editable:not(.disabled):hover .checkbox.checked {
		background: #B45309;
		border-color: #B45309;
	}

	.checkbox-label {
		font-size: 13px;
		color: var(--ag-foreground-color, #374151);
	}

	/* Dark mode */
	:global(.ag-theme-quartz-dark) .checkbox {
		background: #374151;
		border-color: #4B5563;
	}

	:global(.ag-theme-quartz-dark) .checkbox.checked {
		background: #D97706;
		border-color: #D97706;
	}

	:global(.ag-theme-quartz-dark) .editable:not(.disabled):hover .checkbox:not(.checked) {
		background: #4B5563;
		border-color: #6B7280;
	}
</style>
