<script lang="ts">
	/**
	 * Page Context Menu (TriliumNext-style)
	 *
	 * Right-click context menu for page actions:
	 * - Open in new tab
	 * - Insert note after/Insert child note
	 * - Clone to another section
	 * - Cut/Copy/Paste
	 * - Export options
	 * - Import
	 * - Delete
	 * - Protect/Unprotect note
	 * - Edit branch prefix
	 * - Advanced options
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { fade, scale } from 'svelte/transition';
	import { goto } from '$app/navigation';

	import type { PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let show = false;
	export let page: PageWithBranch | null = null;
	export let x = 0;
	export let y = 0;
	export let notebookId = '';
	export let sectionId = '';

	// Submenu state
	let activeSubmenu: string | null = null;
	let submenuX = 0;
	let submenuY = 0;

	// Menu structure with submenus
	interface MenuItem {
		id: string;
		icon?: string;
		label: string;
		event?: string;
		shortcut?: string;
		divider?: boolean;
		danger?: boolean;
		submenu?: MenuItem[];
		disabled?: boolean;
	}

	const menuItems: MenuItem[] = [
		{ id: 'open-tab', icon: '↗️', label: 'Open in new tab', event: 'open-tab', shortcut: 'Ctrl+Click' },
		{ id: 'divider1', divider: true },
		{
			id: 'insert',
			icon: '➕',
			label: 'Insert note',
			submenu: [
				{ id: 'insert-after', icon: '↓', label: 'Insert note after', event: 'insert-after' },
				{ id: 'insert-child', icon: '↳', label: 'Insert child note', event: 'insert-child' }
			]
		},
		{ id: 'divider2', divider: true },
		{ id: 'cut', icon: '✂️', label: 'Cut', event: 'cut', shortcut: 'Ctrl+X' },
		{ id: 'copy', icon: '📋', label: 'Copy', event: 'copy', shortcut: 'Ctrl+C' },
		{ id: 'paste-into', icon: '📥', label: 'Paste into this note', event: 'paste-into', shortcut: 'Ctrl+V' },
		{ id: 'paste-after', icon: '📥', label: 'Paste after this note', event: 'paste-after' },
		{ id: 'divider3', divider: true },
		{
			id: 'export',
			icon: '📤',
			label: 'Export',
			submenu: [
				{ id: 'export-subtree', icon: '🗄️', label: 'Export subtree', event: 'export-subtree' },
				{ id: 'export-single', icon: '📄', label: 'Export single note', event: 'export-single' },
				{ id: 'divider', divider: true },
				{ id: 'export-pdf', icon: '📑', label: 'Export to PDF', event: 'export-pdf' },
				{ id: 'export-html', icon: '🌐', label: 'Export to HTML', event: 'export-html' },
				{ id: 'export-md', icon: '📝', label: 'Export to Markdown', event: 'export-md' }
			]
		},
		{ id: 'import', icon: '📥', label: 'Import into note', event: 'import' },
		{ id: 'divider4', divider: true },
		{
			id: 'protect',
			icon: '🔒',
			label: 'Protect note',
			event: 'protect',
			disabled: false
		},
		{ id: 'divider5', divider: true },
		{
			id: 'clone',
			icon: '🔗',
			label: 'Clone note to...',
			event: 'clone'
		},
		{
			id: 'move',
			icon: '📁',
			label: 'Move note to...',
			event: 'move'
		},
		{ id: 'divider6', divider: true },
		{ id: 'edit-prefix', icon: '🏷️', label: 'Edit branch prefix', event: 'edit-prefix' },
		{
			id: 'advanced',
			icon: '⚙️',
			label: 'Advanced',
			submenu: [
				{ id: 'collapse-tree', icon: '📁', label: 'Collapse subtree', event: 'collapse-tree' },
				{ id: 'force-reload', icon: '🔄', label: 'Force note reload', event: 'force-reload' },
				{ id: 'divider', divider: true },
				{ id: 'convert-text', icon: '📝', label: 'Convert to text note', event: 'convert-text' },
				{ id: 'convert-code', icon: '💻', label: 'Convert to code note', event: 'convert-code' },
				{ id: 'divider2', divider: true },
				{ id: 'sort-alpha', icon: '🔤', label: 'Sort children alphabetically', event: 'sort-alpha' },
				{ id: 'sort-date', icon: '📅', label: 'Sort children by date', event: 'sort-date' }
			]
		},
		{ id: 'divider7', divider: true },
		{ id: 'delete', icon: '🗑️', label: 'Delete note', event: 'delete', danger: true, shortcut: 'Del' }
	];

	const handleClick = (item: MenuItem) => {
		if (item.disabled) return;
		if (item.submenu) {
			// Toggle submenu
			activeSubmenu = activeSubmenu === item.id ? null : item.id;
			return;
		}
		if (item.event) {
			dispatch(item.event, { page, notebookId, sectionId });
			close();
		}
	};

	const handleSubmenuClick = (item: MenuItem) => {
		if (item.event) {
			dispatch(item.event, { page, notebookId, sectionId });
			close();
		}
	};

	const close = () => {
		show = false;
		activeSubmenu = null;
		dispatch('close');
	};

	// Close on click outside
	const handleClickOutside = (e: MouseEvent) => {
		close();
	};

	// Handle keyboard navigation
	const handleKeyDown = (e: KeyboardEvent) => {
		if (e.key === 'Escape') {
			if (activeSubmenu) {
				activeSubmenu = null;
			} else {
				close();
			}
		}
	};

	// Calculate submenu position
	const showSubmenu = (e: MouseEvent, itemId: string) => {
		const target = e.currentTarget as HTMLElement;
		const rect = target.getBoundingClientRect();
		submenuX = rect.right - 4;
		submenuY = rect.top;
		activeSubmenu = itemId;
	};

	// Adjust position to stay within viewport
	$: adjustedX = Math.min(x, (typeof window !== 'undefined' ? window.innerWidth : 1920) - 250);
	$: adjustedY = Math.min(y, (typeof window !== 'undefined' ? window.innerHeight : 1080) - 500);
	$: adjustedSubmenuX = Math.min(submenuX, (typeof window !== 'undefined' ? window.innerWidth : 1920) - 220);
</script>

<svelte:window on:click={handleClickOutside} on:keydown={handleKeyDown} />

{#if show && page}
	<!-- Main Menu -->
	<div
		class="fixed z-[60] bg-white dark:bg-gray-800 rounded-lg shadow-2xl border border-gray-200 dark:border-gray-700 py-1 min-w-[220px]"
		style="left: {adjustedX}px; top: {adjustedY}px"
		transition:scale={{ duration: 150, start: 0.95 }}
		on:click|stopPropagation
	>
		<!-- Page title header -->
		<div class="px-3 py-2 border-b border-gray-100 dark:border-gray-700 flex items-center gap-2">
			<span class="text-base">{page.icon || '📄'}</span>
			<div class="flex-1 min-w-0">
				<div class="text-xs text-gray-400 dark:text-gray-500">{$i18n.t('Note')}</div>
				<div class="font-medium text-sm truncate text-gray-900 dark:text-white">{page.title}</div>
			</div>
		</div>

		<!-- Menu items -->
		<div class="py-1 max-h-[60vh] overflow-y-auto">
			{#each menuItems as item (item.id)}
				{#if item.divider}
					<div class="my-1 border-t border-gray-100 dark:border-gray-700"></div>
				{:else}
					<button
						class="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-left transition relative
							{item.danger
								? 'text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20'
								: item.disabled
									? 'text-gray-400 dark:text-gray-600 cursor-not-allowed'
									: 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'}"
						on:click={() => handleClick(item)}
						on:mouseenter={(e) => item.submenu && showSubmenu(e, item.id)}
						disabled={item.disabled}
					>
						<span class="w-5 text-center">{item.icon || ''}</span>
						<span class="flex-1">{$i18n.t(item.label)}</span>
						{#if item.shortcut}
							<span class="text-xs text-gray-400 dark:text-gray-500">{item.shortcut}</span>
						{/if}
						{#if item.submenu}
							<svg class="w-3 h-3 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
							</svg>
						{/if}
					</button>

					<!-- Submenu -->
					{#if item.submenu && activeSubmenu === item.id}
						<div
							class="fixed z-[70] bg-white dark:bg-gray-800 rounded-lg shadow-2xl border border-gray-200 dark:border-gray-700 py-1 min-w-[200px]"
							style="left: {adjustedSubmenuX}px; top: {submenuY}px"
							transition:fade={{ duration: 100 }}
							on:click|stopPropagation
						>
							{#each item.submenu as subItem (subItem.id)}
								{#if subItem.divider}
									<div class="my-1 border-t border-gray-100 dark:border-gray-700"></div>
								{:else}
									<button
										class="w-full flex items-center gap-2 px-3 py-1.5 text-sm text-left transition
											text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
										on:click={() => handleSubmenuClick(subItem)}
									>
										<span class="w-5 text-center">{subItem.icon || ''}</span>
										<span class="flex-1">{$i18n.t(subItem.label)}</span>
									</button>
								{/if}
							{/each}
						</div>
					{/if}
				{/if}
			{/each}
		</div>

		<!-- Footer with note info -->
		<div class="px-3 py-1.5 border-t border-gray-100 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50">
			<div class="text-xs text-gray-400 dark:text-gray-500 flex items-center justify-between">
				<span>ID: {page.id.slice(0, 8)}...</span>
				<span>{page.type || 'text'}</span>
			</div>
		</div>
	</div>
{/if}
