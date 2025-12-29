<script context="module" lang="ts">
	import type { GridApi } from 'ag-grid-community';

	// Types - exported for external use
	export interface ContextMenuItem {
		id: string;
		label: string;
		icon?: string;
		shortcut?: string;
		disabled?: boolean | ((params: MenuParams) => boolean);
		hidden?: boolean | ((params: MenuParams) => boolean);
		separator?: boolean;
		subMenu?: ContextMenuItem[];
		action?: (params: MenuParams) => void;
	}

	export interface MenuParams {
		rowData: any;
		rowIndex: number;
		colId: string;
		value: any;
		api: GridApi;
	}
</script>

<script lang="ts">
	/**
	 * ContextMenu - Custom right-click context menu for AG Grid
	 *
	 * Simulates AG Grid Enterprise Context Menu feature.
	 * Shows custom menu items on right-click.
	 *
	 * Usage:
	 * <ContextMenu
	 *   gridApi={gridApi}
	 *   items={menuItems}
	 *   onItemClick={handleMenuClick}
	 * />
	 */
	import type { CellContextMenuEvent } from 'ag-grid-community';
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { fade, scale } from 'svelte/transition';

	const dispatch = createEventDispatcher();

	// Props
	export let gridApi: GridApi | null = null;
	export let items: ContextMenuItem[] = [];
	export let defaultItems: boolean = true; // Include default copy/export items
	export let className: string = '';

	// State
	let visible: boolean = false;
	let x: number = 0;
	let y: number = 0;
	let menuParams: MenuParams | null = null;
	let activeSubMenu: string | null = null;
	let menuElement: HTMLElement;

	// Default menu items
	const defaultMenuItems: ContextMenuItem[] = [
		{
			id: 'copy',
			label: 'Copy',
			icon: '📋',
			shortcut: 'Ctrl+C',
			action: (params) => {
				if (params.value !== undefined) {
					navigator.clipboard.writeText(String(params.value));
				}
			}
		},
		{
			id: 'copyRow',
			label: 'Copy Row',
			icon: '📄',
			action: (params) => {
				if (params.rowData) {
					navigator.clipboard.writeText(JSON.stringify(params.rowData, null, 2));
				}
			}
		},
		{ id: 'sep1', label: '', separator: true },
		{
			id: 'export',
			label: 'Export',
			icon: '⬇️',
			subMenu: [
				{
					id: 'exportCsv',
					label: 'Export as CSV',
					action: (params) => {
						params.api.exportDataAsCsv();
					}
				},
				{
					id: 'exportSelected',
					label: 'Export Selected',
					action: (params) => {
						params.api.exportDataAsCsv({ onlySelected: true });
					},
					disabled: (params) => params.api.getSelectedRows().length === 0
				}
			]
		}
	];

	// Merge items
	$: allItems = defaultItems ? [...items, ...defaultMenuItems] : items;

	// Show menu
	function showMenu(event: CellContextMenuEvent) {
		const e = event.event as MouseEvent;
		if (!e) return;

		e.preventDefault();

		menuParams = {
			rowData: event.data,
			rowIndex: event.rowIndex ?? -1,
			colId: event.column?.getColId() ?? '',
			value: event.value,
			api: event.api
		};

		// Calculate position
		x = e.clientX;
		y = e.clientY;

		// Adjust if menu would go off screen
		requestAnimationFrame(() => {
			if (menuElement) {
				const rect = menuElement.getBoundingClientRect();
				const viewportWidth = window.innerWidth;
				const viewportHeight = window.innerHeight;

				if (x + rect.width > viewportWidth) {
					x = viewportWidth - rect.width - 10;
				}
				if (y + rect.height > viewportHeight) {
					y = viewportHeight - rect.height - 10;
				}
			}
		});

		visible = true;
		activeSubMenu = null;

		dispatch('open', { params: menuParams, x, y });
	}

	// Hide menu
	function hideMenu() {
		if (!visible) return;
		visible = false;
		activeSubMenu = null;
		dispatch('close');
	}

	// Handle item click
	function handleItemClick(item: ContextMenuItem) {
		if (!menuParams) return;

		const isDisabled = typeof item.disabled === 'function'
			? item.disabled(menuParams)
			: item.disabled;

		if (isDisabled || item.separator || item.subMenu) return;

		if (item.action) {
			item.action(menuParams);
		}

		dispatch('itemClick', { item, params: menuParams });
		hideMenu();
	}

	// Handle submenu hover
	function handleSubMenuEnter(itemId: string) {
		activeSubMenu = itemId;
	}

	function handleSubMenuLeave() {
		activeSubMenu = null;
	}

	// Check if item should be hidden
	function isHidden(item: ContextMenuItem): boolean {
		if (!menuParams) return false;
		if (typeof item.hidden === 'function') {
			return item.hidden(menuParams);
		}
		return item.hidden ?? false;
	}

	// Check if item is disabled
	function isDisabled(item: ContextMenuItem): boolean {
		if (!menuParams) return false;
		if (typeof item.disabled === 'function') {
			return item.disabled(menuParams);
		}
		return item.disabled ?? false;
	}

	// Handle click outside
	function handleClickOutside(event: MouseEvent) {
		if (visible && menuElement && !menuElement.contains(event.target as Node)) {
			hideMenu();
		}
	}

	// Handle escape key
	function handleKeyDown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			hideMenu();
		}
	}

	// Setup event listeners
	onMount(() => {
		if (gridApi) {
			gridApi.addEventListener('cellContextMenu', showMenu);
		}
		document.addEventListener('click', handleClickOutside);
		document.addEventListener('keydown', handleKeyDown);
	});

	onDestroy(() => {
		if (gridApi) {
			gridApi.removeEventListener('cellContextMenu', showMenu);
		}
		document.removeEventListener('click', handleClickOutside);
		document.removeEventListener('keydown', handleKeyDown);
	});

	// Watch for grid API changes
	$: if (gridApi) {
		gridApi.addEventListener('cellContextMenu', showMenu);
	}
</script>

{#if visible}
	<div
		bind:this={menuElement}
		class="context-menu {className}"
		style="left: {x}px; top: {y}px;"
		transition:scale={{ duration: 150, start: 0.95 }}
		role="menu"
	>
		{#each allItems as item}
			{#if !isHidden(item)}
				{#if item.separator}
					<div class="menu-separator"></div>
				{:else}
					<div
						class="menu-item"
						class:disabled={isDisabled(item)}
						class:has-submenu={item.subMenu}
						on:click={() => handleItemClick(item)}
						on:mouseenter={() => item.subMenu && handleSubMenuEnter(item.id)}
						on:mouseleave={handleSubMenuLeave}
						on:keypress={(e) => e.key === 'Enter' && handleItemClick(item)}
						role="menuitem"
						tabindex={isDisabled(item) ? -1 : 0}
					>
						{#if item.icon}
							<span class="menu-icon">{item.icon}</span>
						{:else}
							<span class="menu-icon-placeholder"></span>
						{/if}

						<span class="menu-label">{item.label}</span>

						{#if item.shortcut}
							<span class="menu-shortcut">{item.shortcut}</span>
						{/if}

						{#if item.subMenu}
							<span class="submenu-arrow">▶</span>

							{#if activeSubMenu === item.id}
								<div class="submenu" transition:fade={{ duration: 100 }}>
									{#each item.subMenu as subItem}
										{#if !isHidden(subItem)}
											{#if subItem.separator}
												<div class="menu-separator"></div>
											{:else}
												<div
													class="menu-item"
													class:disabled={isDisabled(subItem)}
													on:click|stopPropagation={() => handleItemClick(subItem)}
													on:keypress={(e) => e.key === 'Enter' && handleItemClick(subItem)}
													role="menuitem"
													tabindex={isDisabled(subItem) ? -1 : 0}
												>
													{#if subItem.icon}
														<span class="menu-icon">{subItem.icon}</span>
													{:else}
														<span class="menu-icon-placeholder"></span>
													{/if}
													<span class="menu-label">{subItem.label}</span>
												</div>
											{/if}
										{/if}
									{/each}
								</div>
							{/if}
						{/if}
					</div>
				{/if}
			{/if}
		{/each}
	</div>
{/if}

<style>
	.context-menu {
		position: fixed;
		z-index: 10000;
		min-width: 180px;
		max-width: 280px;
		background: white;
		border: 1px solid #E5E7EB;
		border-radius: 6px;
		box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
		padding: 4px 0;
		font-size: 13px;
	}

	.menu-item {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 8px 12px;
		cursor: pointer;
		transition: background 0.1s ease;
		position: relative;
	}

	.menu-item:hover:not(.disabled) {
		background: #F3F4F6;
	}

	.menu-item.disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.menu-icon {
		width: 16px;
		text-align: center;
		font-size: 14px;
	}

	.menu-icon-placeholder {
		width: 16px;
	}

	.menu-label {
		flex: 1;
		color: #374151;
	}

	.menu-shortcut {
		font-size: 11px;
		color: #9CA3AF;
		margin-left: auto;
	}

	.submenu-arrow {
		font-size: 8px;
		color: #9CA3AF;
		margin-left: 8px;
	}

	.menu-separator {
		height: 1px;
		background: #E5E7EB;
		margin: 4px 0;
	}

	.submenu {
		position: absolute;
		left: 100%;
		top: 0;
		min-width: 160px;
		background: white;
		border: 1px solid #E5E7EB;
		border-radius: 6px;
		box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
		padding: 4px 0;
		margin-left: 4px;
	}

	/* Dark mode */
	:global(.dark) .context-menu {
		background: #1F2937;
		border-color: #374151;
	}

	:global(.dark) .menu-item:hover:not(.disabled) {
		background: #374151;
	}

	:global(.dark) .menu-label {
		color: #E5E7EB;
	}

	:global(.dark) .menu-shortcut {
		color: #6B7280;
	}

	:global(.dark) .menu-separator {
		background: #374151;
	}

	:global(.dark) .submenu {
		background: #1F2937;
		border-color: #374151;
	}
</style>
