<script lang="ts">
	/**
	 * TriliumNext-style Formatting Toolbar
	 *
	 * Full-featured rich text toolbar matching TriliumNext:
	 * - Undo/Redo
	 * - Text formatting (bold, italic, underline, strike, code)
	 * - Font/Heading dropdown
	 * - Text Color & Background/Highlight Color
	 * - Superscript/Subscript
	 * - Clear formatting
	 * - Lists (bullet, numbered, task)
	 * - Indentation (indent, outdent)
	 * - Alignment (left, center, right, justify)
	 * - Links & Images
	 * - Tables
	 * - Code blocks
	 * - Quotes & Horizontal Rules
	 */
	import { getContext } from 'svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');

	export let editor: any = null;
	export let compact = false; // Compact mode for bubble menu

	// Dropdown states
	let showHeadingMenu = false;
	let showTableMenu = false;
	let showAlignMenu = false;
	let showTextColorMenu = false;
	let showHighlightMenu = false;
	let showMoreMenu = false;
	let showInsertMenu = false;

	const textColors = [
		{ name: 'Default', color: null },
		{ name: 'Red', color: '#dc2626' },
		{ name: 'Orange', color: '#ea580c' },
		{ name: 'Yellow', color: '#ca8a04' },
		{ name: 'Green', color: '#16a34a' },
		{ name: 'Blue', color: '#2563eb' },
		{ name: 'Purple', color: '#9333ea' },
		{ name: 'Pink', color: '#db2777' },
		{ name: 'Gray', color: '#6b7280' }
	];

	const highlightColors = [
		{ name: 'No Highlight', color: null },
		{ name: 'Yellow', color: '#fef08a' },
		{ name: 'Green', color: '#bbf7d0' },
		{ name: 'Blue', color: '#bfdbfe' },
		{ name: 'Pink', color: '#fbcfe8' },
		{ name: 'Purple', color: '#ddd6fe' },
		{ name: 'Orange', color: '#fed7aa' },
		{ name: 'Red', color: '#fecaca' },
		{ name: 'Gray', color: '#e5e7eb' }
	];

	function closeAllMenus() {
		showHeadingMenu = false;
		showTableMenu = false;
		showAlignMenu = false;
		showTextColorMenu = false;
		showHighlightMenu = false;
		showMoreMenu = false;
		showInsertMenu = false;
	}

	function insertTable(rows: number, cols: number) {
		editor?.chain().focus().insertTable({ rows, cols, withHeaderRow: true }).run();
		closeAllMenus();
	}

	function insertLink() {
		const previousUrl = editor?.getAttributes('link')?.href || '';
		const url = prompt('Enter URL:', previousUrl);
		if (url === null) return;
		if (url === '') {
			editor?.chain().focus().extendMarkRange('link').unsetLink().run();
		} else {
			editor?.chain().focus().extendMarkRange('link').setLink({ href: url }).run();
		}
	}

	function insertImage() {
		const url = prompt('Enter image URL:');
		if (url) {
			editor?.chain().focus().setImage({ src: url }).run();
		}
	}
</script>

<svelte:window on:click={closeAllMenus} />

<div
	class="flex flex-wrap items-center gap-0.5 p-1.5 {compact ? '' : 'rounded-xl shadow-lg'} bg-white text-gray-800 dark:text-white dark:bg-gray-850 border border-gray-200 dark:border-gray-700"
	on:click|stopPropagation
>
	<!-- Undo/Redo -->
	{#if !compact}
		<Tooltip placement="top" content="{$i18n.t('Undo')} (Ctrl+Z)">
			<button
				on:click={() => editor?.chain().focus().undo().run()}
				disabled={!editor?.can().undo()}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M3 10h10a5 5 0 0 1 5 5v2M3 10l6 6M3 10l6-6"/>
				</svg>
			</button>
		</Tooltip>

		<Tooltip placement="top" content="{$i18n.t('Redo')} (Ctrl+Y)">
			<button
				on:click={() => editor?.chain().focus().redo().run()}
				disabled={!editor?.can().redo()}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all disabled:opacity-30 disabled:cursor-not-allowed"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M21 10h-10a5 5 0 0 0-5 5v2M21 10l-6 6M21 10l-6-6"/>
				</svg>
			</button>
		</Tooltip>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>
	{/if}

	<!-- Paragraph / Heading Dropdown -->
	{#if !compact}
		<div class="relative">
			<button
				class="text-xs px-2 py-1.5 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-750 cursor-pointer min-w-[100px] flex items-center justify-between gap-1"
				on:click|stopPropagation={() => {
					closeAllMenus();
					showHeadingMenu = !showHeadingMenu;
				}}
			>
				<span>
					{#if editor?.isActive('heading', { level: 1 })}
						{$i18n.t('Heading 1')}
					{:else if editor?.isActive('heading', { level: 2 })}
						{$i18n.t('Heading 2')}
					{:else if editor?.isActive('heading', { level: 3 })}
						{$i18n.t('Heading 3')}
					{:else if editor?.isActive('heading', { level: 4 })}
						{$i18n.t('Heading 4')}
					{:else}
						{$i18n.t('Paragraph')}
					{/if}
				</span>
				<svg class="w-3 h-3" fill="currentColor" viewBox="0 0 24 24"><path d="M7 10l5 5 5-5z"/></svg>
			</button>

			{#if showHeadingMenu}
				<div class="absolute top-full left-0 mt-1 py-1 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 z-50 min-w-[120px]">
					<button
						class="w-full px-3 py-1.5 text-left text-sm hover:bg-gray-100 dark:hover:bg-gray-700 {editor?.isActive('paragraph') ? 'bg-gray-100 dark:bg-gray-700' : ''}"
						on:click={() => { editor?.chain().focus().setParagraph().run(); closeAllMenus(); }}
					>
						{$i18n.t('Paragraph')}
					</button>
					<button
						class="w-full px-3 py-1.5 text-left text-lg font-bold hover:bg-gray-100 dark:hover:bg-gray-700 {editor?.isActive('heading', { level: 1 }) ? 'bg-gray-100 dark:bg-gray-700' : ''}"
						on:click={() => { editor?.chain().focus().toggleHeading({ level: 1 }).run(); closeAllMenus(); }}
					>
						{$i18n.t('Heading 1')}
					</button>
					<button
						class="w-full px-3 py-1.5 text-left text-base font-bold hover:bg-gray-100 dark:hover:bg-gray-700 {editor?.isActive('heading', { level: 2 }) ? 'bg-gray-100 dark:bg-gray-700' : ''}"
						on:click={() => { editor?.chain().focus().toggleHeading({ level: 2 }).run(); closeAllMenus(); }}
					>
						{$i18n.t('Heading 2')}
					</button>
					<button
						class="w-full px-3 py-1.5 text-left font-semibold hover:bg-gray-100 dark:hover:bg-gray-700 {editor?.isActive('heading', { level: 3 }) ? 'bg-gray-100 dark:bg-gray-700' : ''}"
						on:click={() => { editor?.chain().focus().toggleHeading({ level: 3 }).run(); closeAllMenus(); }}
					>
						{$i18n.t('Heading 3')}
					</button>
					<button
						class="w-full px-3 py-1.5 text-left text-sm font-semibold hover:bg-gray-100 dark:hover:bg-gray-700 {editor?.isActive('heading', { level: 4 }) ? 'bg-gray-100 dark:bg-gray-700' : ''}"
						on:click={() => { editor?.chain().focus().toggleHeading({ level: 4 }).run(); closeAllMenus(); }}
					>
						{$i18n.t('Heading 4')}
					</button>
				</div>
			{/if}
		</div>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>
	{/if}

	<!-- Text Formatting: Bold, Italic, Underline, Strike, Code -->
	<Tooltip placement="top" content="{$i18n.t('Bold')} (Ctrl+B)">
		<button
			on:click={() => editor?.chain().focus().toggleBold().run()}
			class="{editor?.isActive('bold')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
				<path d="M6 4h8a4 4 0 0 1 4 4 4 4 0 0 1-4 4H6z"/><path d="M6 12h9a4 4 0 0 1 4 4 4 4 0 0 1-4 4H6z"/>
			</svg>
		</button>
	</Tooltip>

	<Tooltip placement="top" content="{$i18n.t('Italic')} (Ctrl+I)">
		<button
			on:click={() => editor?.chain().focus().toggleItalic().run()}
			class="{editor?.isActive('italic')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<line x1="19" y1="4" x2="10" y2="4"/><line x1="14" y1="20" x2="5" y2="20"/><line x1="15" y1="4" x2="9" y2="20"/>
			</svg>
		</button>
	</Tooltip>

	<Tooltip placement="top" content="{$i18n.t('Underline')} (Ctrl+U)">
		<button
			on:click={() => editor?.chain().focus().toggleUnderline().run()}
			class="{editor?.isActive('underline')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<path d="M6 3v7a6 6 0 0 0 6 6 6 6 0 0 0 6-6V3"/><line x1="4" y1="21" x2="20" y2="21"/>
			</svg>
		</button>
	</Tooltip>

	<Tooltip placement="top" content="{$i18n.t('Strikethrough')} (Ctrl+Shift+S)">
		<button
			on:click={() => editor?.chain().focus().toggleStrike().run()}
			class="{editor?.isActive('strike')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<line x1="4" y1="12" x2="20" y2="12"/>
				<path d="M17.5 7.5c-.5-1.5-2-2.5-4-2.5-3 0-5 2-5 4 0 1 .5 2 1.5 2.5"/>
				<path d="M8.5 14c.5 1.5 2 2.5 4 2.5 3 0 5-2 5-4"/>
			</svg>
		</button>
	</Tooltip>

	{#if !compact}
		<Tooltip placement="top" content="{$i18n.t('Inline Code')} (Ctrl+E)">
			<button
				on:click={() => editor?.chain().focus().toggleCode().run()}
				class="{editor?.isActive('code')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<polyline points="16,18 22,12 16,6"/><polyline points="8,6 2,12 8,18"/>
				</svg>
			</button>
		</Tooltip>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>
	{/if}

	<!-- Text Color -->
	<div class="relative">
		<Tooltip placement="top" content={$i18n.t('Text Color')}>
			<button
				on:click|stopPropagation={() => {
					closeAllMenus();
					showTextColorMenu = !showTextColorMenu;
				}}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all flex items-center"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M4 20h16"/>
					<path d="M12 4l-5 12h10L12 4z"/>
				</svg>
				<svg class="w-2 h-2 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M7 10l5 5 5-5z"/></svg>
			</button>
		</Tooltip>

		{#if showTextColorMenu}
			<div class="absolute top-full left-0 mt-1 p-2 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 z-50 min-w-[140px]">
				<div class="text-xs text-gray-500 mb-1.5">{$i18n.t('Text Color')}</div>
				<div class="grid grid-cols-5 gap-1">
					{#each textColors as color}
						<button
							class="w-5 h-5 rounded border border-gray-200 dark:border-gray-600 hover:scale-110 transition flex items-center justify-center"
							style="background-color: {color.color || 'transparent'}"
							title={color.name}
							on:click={() => {
								if (color.color) {
									editor?.chain().focus().setColor(color.color).run();
								} else {
									editor?.chain().focus().unsetColor().run();
								}
								closeAllMenus();
							}}
						>
							{#if !color.color}
								<svg class="w-3 h-3 text-gray-400" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
									<path d="M18 6L6 18M6 6l12 12"/>
								</svg>
							{/if}
						</button>
					{/each}
				</div>
			</div>
		{/if}
	</div>

	<!-- Highlight Color -->
	<div class="relative">
		<Tooltip placement="top" content={$i18n.t('Highlight')}>
			<button
				on:click|stopPropagation={() => {
					closeAllMenus();
					showHighlightMenu = !showHighlightMenu;
				}}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all flex items-center"
				type="button"
			>
				<svg class="w-4 h-4" fill="currentColor" stroke="currentColor" stroke-width="0" viewBox="0 0 24 24">
					<path d="M15.2 3.3l5.5 5.5c.3.3.3.8 0 1.1l-8.5 8.5c-.3.3-.8.3-1.1 0l-5.5-5.5c-.3-.3-.3-.8 0-1.1l8.5-8.5c.3-.3.8-.3 1.1 0zM4 18h16v2H4v-2z"/>
				</svg>
				<svg class="w-2 h-2 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M7 10l5 5 5-5z"/></svg>
			</button>
		</Tooltip>

		{#if showHighlightMenu}
			<div class="absolute top-full left-0 mt-1 p-2 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 z-50 min-w-[140px]">
				<div class="text-xs text-gray-500 mb-1.5">{$i18n.t('Highlight Color')}</div>
				<div class="grid grid-cols-5 gap-1">
					{#each highlightColors as color}
						<button
							class="w-5 h-5 rounded border border-gray-200 dark:border-gray-600 hover:scale-110 transition flex items-center justify-center"
							style="background-color: {color.color || 'transparent'}"
							title={color.name}
							on:click={() => {
								if (color.color) {
									editor?.chain().focus().toggleHighlight({ color: color.color }).run();
								} else {
									editor?.chain().focus().unsetHighlight().run();
								}
								closeAllMenus();
							}}
						>
							{#if !color.color}
								<svg class="w-3 h-3 text-gray-400" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
									<path d="M18 6L6 18M6 6l12 12"/>
								</svg>
							{/if}
						</button>
					{/each}
				</div>
			</div>
		{/if}
	</div>

	{#if !compact}
		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

		<!-- Superscript / Subscript -->
		<Tooltip placement="top" content={$i18n.t('Superscript')}>
			<button
				on:click={() => editor?.chain().focus().toggleSuperscript().run()}
				class="{editor?.isActive('superscript')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all text-xs font-medium"
				type="button"
			>
				x<sup class="text-[10px]">2</sup>
			</button>
		</Tooltip>

		<Tooltip placement="top" content={$i18n.t('Subscript')}>
			<button
				on:click={() => editor?.chain().focus().toggleSubscript().run()}
				class="{editor?.isActive('subscript')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all text-xs font-medium"
				type="button"
			>
				x<sub class="text-[10px]">2</sub>
			</button>
		</Tooltip>

		<!-- Clear Formatting -->
		<Tooltip placement="top" content={$i18n.t('Clear Formatting')}>
			<button
				on:click={() => editor?.chain().focus().unsetAllMarks().clearNodes().run()}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M17 10L7.5 19.5M7 10l9.5 9.5M3 5h18"/>
				</svg>
			</button>
		</Tooltip>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>
	{/if}

	<!-- Lists -->
	<Tooltip placement="top" content={$i18n.t('Bullet List')}>
		<button
			on:click={() => editor?.chain().focus().toggleBulletList().run()}
			class="{editor?.isActive('bulletList')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<line x1="9" y1="6" x2="20" y2="6"/><line x1="9" y1="12" x2="20" y2="12"/><line x1="9" y1="18" x2="20" y2="18"/>
				<circle cx="4" cy="6" r="1.5" fill="currentColor"/><circle cx="4" cy="12" r="1.5" fill="currentColor"/><circle cx="4" cy="18" r="1.5" fill="currentColor"/>
			</svg>
		</button>
	</Tooltip>

	<Tooltip placement="top" content={$i18n.t('Numbered List')}>
		<button
			on:click={() => editor?.chain().focus().toggleOrderedList().run()}
			class="{editor?.isActive('orderedList')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<line x1="10" y1="6" x2="21" y2="6"/><line x1="10" y1="12" x2="21" y2="12"/><line x1="10" y1="18" x2="21" y2="18"/>
				<text x="2" y="8" font-size="7" fill="currentColor">1</text>
				<text x="2" y="14" font-size="7" fill="currentColor">2</text>
				<text x="2" y="20" font-size="7" fill="currentColor">3</text>
			</svg>
		</button>
	</Tooltip>

	<Tooltip placement="top" content={$i18n.t('Task List')}>
		<button
			on:click={() => editor?.chain().focus().toggleTaskList().run()}
			class="{editor?.isActive('taskList')
				? 'bg-gray-200 dark:bg-gray-700'
				: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
			type="button"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
				<rect x="3" y="5" width="6" height="6" rx="1"/><path d="M5 8l1 1 2-2"/>
				<line x1="12" y1="8" x2="21" y2="8"/>
				<rect x="3" y="13" width="6" height="6" rx="1"/>
				<line x1="12" y1="16" x2="21" y2="16"/>
			</svg>
		</button>
	</Tooltip>

	{#if !compact}
		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

		<!-- Indentation -->
		<Tooltip placement="top" content={$i18n.t('Decrease Indent')}>
			<button
				on:click={() => {
					if (editor?.isActive('bulletList') || editor?.isActive('orderedList')) {
						editor?.commands.liftListItem('listItem');
					} else if (editor?.isActive('taskList')) {
						editor?.commands.liftListItem('taskItem');
					}
				}}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M11 6h10M11 12h10M11 18h10"/>
					<path d="M3 8l4 4-4 4"/>
				</svg>
			</button>
		</Tooltip>

		<Tooltip placement="top" content={$i18n.t('Increase Indent')}>
			<button
				on:click={() => {
					if (editor?.isActive('bulletList') || editor?.isActive('orderedList')) {
						editor?.commands.sinkListItem('listItem');
					} else if (editor?.isActive('taskList')) {
						editor?.commands.sinkListItem('taskItem');
					}
				}}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M11 6h10M11 12h10M11 18h10"/>
					<path d="M7 8l-4 4 4 4"/>
				</svg>
			</button>
		</Tooltip>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

		<!-- Alignment -->
		<div class="relative">
			<Tooltip placement="top" content={$i18n.t('Text Alignment')}>
				<button
					on:click|stopPropagation={() => {
						closeAllMenus();
						showAlignMenu = !showAlignMenu;
					}}
					class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all flex items-center"
					type="button"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						{#if editor?.isActive({ textAlign: 'center' })}
							<line x1="3" y1="6" x2="21" y2="6"/><line x1="6" y1="12" x2="18" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
						{:else if editor?.isActive({ textAlign: 'right' })}
							<line x1="3" y1="6" x2="21" y2="6"/><line x1="9" y1="12" x2="21" y2="12"/><line x1="6" y1="18" x2="21" y2="18"/>
						{:else if editor?.isActive({ textAlign: 'justify' })}
							<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
						{:else}
							<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="15" y2="12"/><line x1="3" y1="18" x2="18" y2="18"/>
						{/if}
					</svg>
					<svg class="w-2 h-2 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M7 10l5 5 5-5z"/></svg>
				</button>
			</Tooltip>

			{#if showAlignMenu}
				<div class="absolute top-full left-0 mt-1 p-1 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 z-50 flex">
					<Tooltip placement="top" content={$i18n.t('Align Left')}>
						<button
							class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-700 rounded {editor?.isActive({ textAlign: 'left' }) ? 'bg-gray-200 dark:bg-gray-700' : ''}"
							on:click={() => { editor?.chain().focus().setTextAlign('left').run(); closeAllMenus(); }}
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
								<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="15" y2="12"/><line x1="3" y1="18" x2="18" y2="18"/>
							</svg>
						</button>
					</Tooltip>
					<Tooltip placement="top" content={$i18n.t('Align Center')}>
						<button
							class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-700 rounded {editor?.isActive({ textAlign: 'center' }) ? 'bg-gray-200 dark:bg-gray-700' : ''}"
							on:click={() => { editor?.chain().focus().setTextAlign('center').run(); closeAllMenus(); }}
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
								<line x1="3" y1="6" x2="21" y2="6"/><line x1="6" y1="12" x2="18" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
							</svg>
						</button>
					</Tooltip>
					<Tooltip placement="top" content={$i18n.t('Align Right')}>
						<button
							class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-700 rounded {editor?.isActive({ textAlign: 'right' }) ? 'bg-gray-200 dark:bg-gray-700' : ''}"
							on:click={() => { editor?.chain().focus().setTextAlign('right').run(); closeAllMenus(); }}
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
								<line x1="3" y1="6" x2="21" y2="6"/><line x1="9" y1="12" x2="21" y2="12"/><line x1="6" y1="18" x2="21" y2="18"/>
							</svg>
						</button>
					</Tooltip>
					<Tooltip placement="top" content={$i18n.t('Justify')}>
						<button
							class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-700 rounded {editor?.isActive({ textAlign: 'justify' }) ? 'bg-gray-200 dark:bg-gray-700' : ''}"
							on:click={() => { editor?.chain().focus().setTextAlign('justify').run(); closeAllMenus(); }}
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
								<line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
							</svg>
						</button>
					</Tooltip>
				</div>
			{/if}
		</div>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

		<!-- Link -->
		<Tooltip placement="top" content="{$i18n.t('Insert Link')} (Ctrl+K)">
			<button
				on:click={insertLink}
				class="{editor?.isActive('link')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>
					<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>
				</svg>
			</button>
		</Tooltip>

		<!-- Image -->
		<Tooltip placement="top" content={$i18n.t('Insert Image')}>
			<button
				on:click={insertImage}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>
				</svg>
			</button>
		</Tooltip>

		<!-- Table -->
		<div class="relative">
			<Tooltip placement="top" content={$i18n.t('Insert Table')}>
				<button
					on:click|stopPropagation={() => {
						closeAllMenus();
						showTableMenu = !showTableMenu;
					}}
					class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all flex items-center"
					type="button"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="9" y1="3" x2="9" y2="21"/><line x1="15" y1="3" x2="15" y2="21"/>
					</svg>
					<svg class="w-2 h-2 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M7 10l5 5 5-5z"/></svg>
				</button>
			</Tooltip>

			{#if showTableMenu}
				<div class="absolute top-full right-0 mt-1 p-2 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 z-50">
					<div class="text-xs text-gray-500 mb-2">{$i18n.t('Select table size')}</div>
					<div class="grid grid-cols-5 gap-1">
						{#each Array(5) as _, row}
							{#each Array(5) as _, col}
								<button
									class="w-5 h-5 border border-gray-300 dark:border-gray-600 hover:bg-blue-100 dark:hover:bg-blue-900/30 rounded-sm transition"
									on:click={() => insertTable(row + 1, col + 1)}
									on:mouseenter={(e) => {
										const buttons = e.currentTarget.parentElement?.querySelectorAll('button');
										buttons?.forEach((btn, idx) => {
											const btnRow = Math.floor(idx / 5);
											const btnCol = idx % 5;
											if (btnRow <= row && btnCol <= col) {
												btn.classList.add('bg-blue-200', 'dark:bg-blue-800');
											} else {
												btn.classList.remove('bg-blue-200', 'dark:bg-blue-800');
											}
										});
									}}
								/>
							{/each}
						{/each}
					</div>
					<div class="text-xs text-center text-gray-500 mt-2">{row + 1} x {col + 1}</div>
				</div>
			{/if}
		</div>

		<div class="w-px h-5 bg-gray-200 dark:bg-gray-700 mx-1"></div>

		<!-- Code Block -->
		<Tooltip placement="top" content={$i18n.t('Code Block')}>
			<button
				on:click={() => editor?.chain().focus().toggleCodeBlock().run()}
				class="{editor?.isActive('codeBlock')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<rect x="4" y="4" width="16" height="16" rx="2"/>
					<polyline points="9,9 7,12 9,15"/>
					<polyline points="15,9 17,12 15,15"/>
				</svg>
			</button>
		</Tooltip>

		<!-- Quote -->
		<Tooltip placement="top" content={$i18n.t('Blockquote')}>
			<button
				on:click={() => editor?.chain().focus().toggleBlockquote().run()}
				class="{editor?.isActive('blockquote')
					? 'bg-gray-200 dark:bg-gray-700'
					: ''} hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<path d="M6 17h3l2-4V7H5v6h3M13 17h3l2-4V7h-6v6h3"/>
				</svg>
			</button>
		</Tooltip>

		<!-- Horizontal Rule -->
		<Tooltip placement="top" content={$i18n.t('Horizontal Rule')}>
			<button
				on:click={() => editor?.chain().focus().setHorizontalRule().run()}
				class="hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg p-1.5 transition-all"
				type="button"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
					<line x1="3" y1="12" x2="21" y2="12"/>
				</svg>
			</button>
		</Tooltip>
	{/if}
</div>
