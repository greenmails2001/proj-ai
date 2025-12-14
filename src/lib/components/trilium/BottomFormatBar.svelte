<script lang="ts">
	/**
	 * Bottom Format Bar (TriliumNext Style)
	 *
	 * Shows at the bottom of the editor when content is selected:
	 * - Quick formatting options
	 * - Link insertion
	 * - Text styling
	 * - Appears only when text is selected
	 */
	import { createEventDispatcher, getContext, onMount, onDestroy } from 'svelte';
	import { fade, fly } from 'svelte/transition';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	export let editor: any = null;

	// State
	let showBar = false;
	let hasSelection = false;

	// Track selection changes
	function checkSelection() {
		if (!editor) {
			showBar = false;
			return;
		}

		const { state } = editor;
		const { selection } = state;
		const { empty, from, to } = selection;

		// Show bar when there's a text selection
		hasSelection = !empty && to - from > 0;
		showBar = hasSelection;
	}

	// Editor event listeners
	$: if (editor) {
		editor.on('selectionUpdate', checkSelection);
		editor.on('update', checkSelection);
		checkSelection();
	}

	onDestroy(() => {
		if (editor) {
			editor.off('selectionUpdate', checkSelection);
			editor.off('update', checkSelection);
		}
	});

	// Format actions
	function toggleBold() {
		editor?.chain().focus().toggleBold().run();
	}

	function toggleItalic() {
		editor?.chain().focus().toggleItalic().run();
	}

	function toggleUnderline() {
		editor?.chain().focus().toggleUnderline().run();
	}

	function toggleStrike() {
		editor?.chain().focus().toggleStrike().run();
	}

	function toggleCode() {
		editor?.chain().focus().toggleCode().run();
	}

	function toggleHighlight() {
		editor?.chain().focus().toggleHighlight().run();
	}

	function insertLink() {
		const url = prompt($i18n.t('Enter URL:'));
		if (url) {
			editor?.chain().focus().setLink({ href: url }).run();
		}
	}

	function unsetLink() {
		editor?.chain().focus().unsetLink().run();
	}

	function setHeading(level: 1 | 2 | 3) {
		editor?.chain().focus().toggleHeading({ level }).run();
	}

	function toggleBulletList() {
		editor?.chain().focus().toggleBulletList().run();
	}

	function toggleOrderedList() {
		editor?.chain().focus().toggleOrderedList().run();
	}

	function toggleBlockquote() {
		editor?.chain().focus().toggleBlockquote().run();
	}

	// Check if format is active
	$: isBold = editor?.isActive('bold') ?? false;
	$: isItalic = editor?.isActive('italic') ?? false;
	$: isUnderline = editor?.isActive('underline') ?? false;
	$: isStrike = editor?.isActive('strike') ?? false;
	$: isCode = editor?.isActive('code') ?? false;
	$: isHighlight = editor?.isActive('highlight') ?? false;
	$: isLink = editor?.isActive('link') ?? false;
	$: isH1 = editor?.isActive('heading', { level: 1 }) ?? false;
	$: isH2 = editor?.isActive('heading', { level: 2 }) ?? false;
	$: isH3 = editor?.isActive('heading', { level: 3 }) ?? false;
	$: isBullet = editor?.isActive('bulletList') ?? false;
	$: isOrdered = editor?.isActive('orderedList') ?? false;
	$: isQuote = editor?.isActive('blockquote') ?? false;
</script>

{#if showBar}
	<div
		class="fixed bottom-4 left-1/2 -translate-x-1/2 z-50"
		transition:fly={{ y: 20, duration: 200 }}
	>
		<div class="bg-white dark:bg-gray-800 rounded-xl shadow-2xl border border-gray-200 dark:border-gray-700 px-2 py-1.5 flex items-center gap-1">
			<!-- Text Formatting -->
			<div class="flex items-center gap-0.5 pr-2 border-r border-gray-200 dark:border-gray-700">
				<button
					class="p-1.5 rounded-lg transition-all
						{isBold ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleBold}
					title={$i18n.t('Bold (Ctrl+B)')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2.5" viewBox="0 0 24 24">
						<path d="M6 4h8a4 4 0 014 4 4 4 0 01-4 4H6z M6 12h9a4 4 0 014 4 4 4 0 01-4 4H6z"/>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isItalic ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleItalic}
					title={$i18n.t('Italic (Ctrl+I)')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<line x1="19" y1="4" x2="10" y2="4"/><line x1="14" y1="20" x2="5" y2="20"/><line x1="15" y1="4" x2="9" y2="20"/>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isUnderline ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleUnderline}
					title={$i18n.t('Underline (Ctrl+U)')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<path d="M6 3v7a6 6 0 006 6 6 6 0 006-6V3"/><line x1="4" y1="21" x2="20" y2="21"/>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isStrike ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleStrike}
					title={$i18n.t('Strikethrough')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<line x1="4" y1="12" x2="20" y2="12"/><path d="M17.5 7.5A3.5 3.5 0 009 10a3.5 3.5 0 003.5 3.5h1A3.5 3.5 0 0117 17a3.5 3.5 0 01-8.5-2.5"/>
					</svg>
				</button>
			</div>

			<!-- Code & Highlight -->
			<div class="flex items-center gap-0.5 pr-2 border-r border-gray-200 dark:border-gray-700">
				<button
					class="p-1.5 rounded-lg transition-all
						{isCode ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleCode}
					title={$i18n.t('Inline Code')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isHighlight ? 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleHighlight}
					title={$i18n.t('Highlight')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<path d="M12 2L2 7l10 5 10-5-10-5z M2 17l10 5 10-5 M2 12l10 5 10-5"/>
					</svg>
				</button>
			</div>

			<!-- Link -->
			<div class="flex items-center gap-0.5 pr-2 border-r border-gray-200 dark:border-gray-700">
				{#if isLink}
					<button
						class="p-1.5 rounded-lg bg-blue-100 dark:bg-blue-900/30 text-blue-600"
						on:click={unsetLink}
						title={$i18n.t('Remove Link')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
							<path d="M18.84 12.25l1.72-1.71h-.02a5.004 5.004 0 00-.12-7.07 5.006 5.006 0 00-6.95 0l-1.72 1.71"/>
							<path d="M5.17 11.75l-1.71 1.71a5.004 5.004 0 00.12 7.07 5.006 5.006 0 006.95 0l1.71-1.71"/>
							<line x1="8" y1="2" x2="8" y2="5"/><line x1="2" y1="8" x2="5" y2="8"/>
							<line x1="16" y1="19" x2="16" y2="22"/><line x1="19" y1="16" x2="22" y2="16"/>
						</svg>
					</button>
				{:else}
					<button
						class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700"
						on:click={insertLink}
						title={$i18n.t('Insert Link (Ctrl+K)')}
					>
						<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
							<path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/>
							<path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/>
						</svg>
					</button>
				{/if}
			</div>

			<!-- Headings -->
			<div class="flex items-center gap-0.5 pr-2 border-r border-gray-200 dark:border-gray-700">
				<button
					class="px-2 py-1 rounded-lg text-sm font-bold transition-all
						{isH1 ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={() => setHeading(1)}
					title={$i18n.t('Heading 1')}
				>
					H1
				</button>
				<button
					class="px-2 py-1 rounded-lg text-sm font-bold transition-all
						{isH2 ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={() => setHeading(2)}
					title={$i18n.t('Heading 2')}
				>
					H2
				</button>
				<button
					class="px-2 py-1 rounded-lg text-sm font-bold transition-all
						{isH3 ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={() => setHeading(3)}
					title={$i18n.t('Heading 3')}
				>
					H3
				</button>
			</div>

			<!-- Lists & Quote -->
			<div class="flex items-center gap-0.5">
				<button
					class="p-1.5 rounded-lg transition-all
						{isBullet ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleBulletList}
					title={$i18n.t('Bullet List')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<line x1="9" y1="6" x2="20" y2="6"/><line x1="9" y1="12" x2="20" y2="12"/><line x1="9" y1="18" x2="20" y2="18"/>
						<circle cx="4" cy="6" r="1.5" fill="currentColor"/><circle cx="4" cy="12" r="1.5" fill="currentColor"/><circle cx="4" cy="18" r="1.5" fill="currentColor"/>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isOrdered ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleOrderedList}
					title={$i18n.t('Numbered List')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<line x1="10" y1="6" x2="21" y2="6"/><line x1="10" y1="12" x2="21" y2="12"/><line x1="10" y1="18" x2="21" y2="18"/>
						<text x="3" y="8" font-size="8" fill="currentColor" font-weight="bold">1</text>
						<text x="3" y="14" font-size="8" fill="currentColor" font-weight="bold">2</text>
						<text x="3" y="20" font-size="8" fill="currentColor" font-weight="bold">3</text>
					</svg>
				</button>

				<button
					class="p-1.5 rounded-lg transition-all
						{isQuote ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
					on:click={toggleBlockquote}
					title={$i18n.t('Quote')}
				>
					<svg class="size-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
						<path d="M3 21c3 0 7-1 7-8V5c0-1.25-.756-2.017-2-2H4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2 1 0 1 0 1 1v1c0 1-1 2-2 2s-1 .008-1 1.031V21z"/>
						<path d="M15 21c3 0 7-1 7-8V5c0-1.25-.757-2.017-2-2h-4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2h.75c0 2.25.25 4-2.75 4v3z"/>
					</svg>
				</button>
			</div>
		</div>
	</div>
{/if}
