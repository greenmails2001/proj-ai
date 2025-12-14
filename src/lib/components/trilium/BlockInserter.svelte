<script lang="ts">
	/**
	 * Block Inserter (Ghost/Notion Style)
	 *
	 * Shows "+" button only when cursor is on an empty line:
	 * - Tracks editor selection changes
	 * - Positions button next to empty paragraph
	 * - Hidden when line has content
	 */
	import { createEventDispatcher, getContext, onMount, onDestroy, tick } from 'svelte';
	import { fade, slide } from 'svelte/transition';

	const i18n = getContext('i18n');

	// Click outside handler (inline implementation)
	function clickOutside(node: HTMLElement) {
		const handleClick = (event: MouseEvent) => {
			if (node && !node.contains(event.target as Node) && !event.defaultPrevented) {
				node.dispatchEvent(new CustomEvent('clickOutside', { detail: event }));
			}
		};

		document.addEventListener('click', handleClick, true);

		return {
			destroy() {
				document.removeEventListener('click', handleClick, true);
			}
		};
	}
	const dispatch = createEventDispatcher();

	export let editor: any = null;

	// State
	let showButton = false;
	let showMenu = false;
	let buttonTop = 0;
	let editorElement: HTMLElement | null = null;

	interface BlockType {
		id: string;
		name: string;
		icon: string;
		description?: string;
		category: 'primary' | 'media' | 'embed' | 'layout' | 'advanced';
		action: () => void;
	}

	const blocks: BlockType[] = [
		// Primary blocks
		{
			id: 'image',
			name: 'Image',
			icon: '🖼️',
			description: 'Upload or embed an image',
			category: 'primary',
			action: () => insertImage()
		},
		{
			id: 'markdown',
			name: 'Markdown',
			icon: 'M↓',
			description: 'Write in Markdown syntax',
			category: 'primary',
			action: () => insertMarkdownBlock()
		},
		{
			id: 'html',
			name: 'HTML',
			icon: '<>',
			description: 'Raw HTML content',
			category: 'primary',
			action: () => insertHtmlBlock()
		},
		{
			id: 'gallery',
			name: 'Gallery',
			icon: '🖼️',
			description: 'Image gallery layout',
			category: 'primary',
			action: () => insertGallery()
		},
		{
			id: 'divider',
			name: 'Divider',
			icon: '—',
			description: 'Horizontal rule',
			category: 'primary',
			action: () => editor?.chain().focus().setHorizontalRule().run()
		},
		{
			id: 'bookmark',
			name: 'Bookmark',
			icon: '🔖',
			description: 'Link with preview',
			category: 'primary',
			action: () => insertBookmark()
		},

		// Media blocks
		{
			id: 'video',
			name: 'Video',
			icon: '▷',
			description: 'Embed video from URL',
			category: 'media',
			action: () => insertVideo()
		},
		{
			id: 'audio',
			name: 'Audio',
			icon: '♪',
			description: 'Embed audio file',
			category: 'media',
			action: () => insertAudio()
		},
		{
			id: 'file',
			name: 'File',
			icon: '📎',
			description: 'Attach a file',
			category: 'media',
			action: () => insertFile()
		},

		// Advanced blocks
		{
			id: 'callout',
			name: 'Callout',
			icon: '💡',
			description: 'Highlighted note box',
			category: 'advanced',
			action: () => insertCallout()
		},
		{
			id: 'toggle',
			name: 'Toggle',
			icon: '▸',
			description: 'Collapsible content',
			category: 'advanced',
			action: () => insertToggle()
		},
		{
			id: 'button',
			name: 'Button',
			icon: '⬜',
			description: 'Clickable button',
			category: 'advanced',
			action: () => insertButton()
		},
		{
			id: 'header',
			name: 'Header',
			icon: 'H',
			description: 'Full-width header',
			category: 'advanced',
			action: () => insertHeader()
		},
		{
			id: 'quote',
			name: 'Quote',
			icon: '"',
			description: 'Block quote',
			category: 'advanced',
			action: () => editor?.chain().focus().setBlockquote().run()
		},
		{
			id: 'code',
			name: 'Code Block',
			icon: '{ }',
			description: 'Syntax highlighted code',
			category: 'advanced',
			action: () => editor?.chain().focus().setCodeBlock().run()
		},
		{
			id: 'table',
			name: 'Table',
			icon: '▦',
			description: 'Data table',
			category: 'advanced',
			action: () => editor?.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()
		},

		// Layout blocks (TriliumNext-style multi-content)
		{
			id: 'columns-2',
			name: '2 Columns',
			icon: '▐▌',
			description: 'Split content into 2 columns',
			category: 'layout',
			action: () => insertColumns(2)
		},
		{
			id: 'columns-3',
			name: '3 Columns',
			icon: '▐│▌',
			description: 'Split content into 3 columns',
			category: 'layout',
			action: () => insertColumns(3)
		},
		{
			id: 'columns-4',
			name: '4 Columns',
			icon: '▐││▌',
			description: 'Split content into 4 columns',
			category: 'layout',
			action: () => insertColumns(4)
		},
		{
			id: 'card',
			name: 'Content Card',
			icon: '🗂️',
			description: 'Card container with title',
			category: 'layout',
			action: () => insertContentCard()
		},
		{
			id: 'image-gallery',
			name: 'Image Gallery',
			icon: '🖼️',
			description: 'Grid layout for images',
			category: 'layout',
			action: () => insertImageGallery()
		}
	];

	// Filter blocks by search
	let searchQuery = '';
	$: filteredBlocks = searchQuery
		? blocks.filter(b =>
			b.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
			b.description?.toLowerCase().includes(searchQuery.toLowerCase())
		)
		: blocks;

	// Group blocks by category
	$: primaryBlocks = filteredBlocks.filter(b => b.category === 'primary');
	$: mediaBlocks = filteredBlocks.filter(b => b.category === 'media');
	$: layoutBlocks = filteredBlocks.filter(b => b.category === 'layout');
	$: advancedBlocks = filteredBlocks.filter(b => b.category === 'advanced');

	// Check if current line is empty (Ghost-style behavior)
	function checkCurrentLine() {
		if (!editor) {
			showButton = false;
			return;
		}

		const { state } = editor;
		const { selection } = state;
		const { $anchor } = selection;

		// Get the current node (paragraph, heading, etc.)
		const node = $anchor.parent;

		// Check if it's an empty paragraph
		const isEmpty = node.type.name === 'paragraph' && node.content.size === 0;

		if (isEmpty) {
			// Calculate position relative to editor
			const coords = editor.view.coordsAtPos($anchor.pos);
			if (editorElement) {
				const editorRect = editorElement.getBoundingClientRect();
				buttonTop = coords.top - editorRect.top;
			}
			showButton = true;
		} else {
			showButton = false;
			showMenu = false;
		}
	}

	// Set up editor event listeners
	$: if (editor) {
		// Find the editor DOM element
		editorElement = editor.view?.dom?.closest('.trilium-editor-content') || editor.view?.dom?.parentElement;

		// Listen for selection changes
		editor.on('selectionUpdate', checkCurrentLine);
		editor.on('update', checkCurrentLine);
		editor.on('focus', checkCurrentLine);

		// Initial check
		checkCurrentLine();
	}

	onDestroy(() => {
		if (editor) {
			editor.off('selectionUpdate', checkCurrentLine);
			editor.off('update', checkCurrentLine);
			editor.off('focus', checkCurrentLine);
		}
	});

	function toggleMenu(event: MouseEvent) {
		event.stopPropagation();
		showMenu = !showMenu;
		if (showMenu) {
			searchQuery = '';
		}
	}

	function closeMenu() {
		showMenu = false;
		searchQuery = '';
	}

	function handleBlockClick(block: BlockType) {
		block.action();
		closeMenu();
		dispatch('insert', { type: block.id });
	}

	// Block insertion functions
	function insertImage() {
		const url = prompt('Enter image URL:');
		if (url) {
			editor?.chain().focus().setImage({ src: url }).run();
		}
	}

	function insertMarkdownBlock() {
		// Use custom MarkdownBlock extension
		if (editor?.commands.setMarkdownBlock) {
			editor.chain().focus().setMarkdownBlock().run();
		} else {
			// Fallback to code block
			editor?.chain().focus().setCodeBlock({ language: 'markdown' }).run();
		}
	}

	function insertHtmlBlock() {
		// Use custom HTMLBlock extension
		if (editor?.commands.setHtmlBlock) {
			editor.chain().focus().setHtmlBlock().run();
		} else {
			// Fallback to code block
			editor?.chain().focus().setCodeBlock({ language: 'html' }).run();
		}
	}

	function insertGallery() {
		// Insert a placeholder for gallery
		const html = `<div class="gallery-block" contenteditable="false">
			<div class="gallery-placeholder">📷 Click to add images to gallery</div>
		</div>`;
		editor?.chain().focus().insertContent(html).run();
	}

	function insertBookmark() {
		const url = prompt('Enter URL for bookmark:');
		if (url) {
			editor?.chain().focus().setLink({ href: url }).insertContent(url).run();
		}
	}

	function insertVideo() {
		const url = prompt('Enter video URL (YouTube, Vimeo, etc.):');
		if (url) {
			// Simple embed for now
			const html = `<div class="video-embed" data-url="${url}">
				<iframe src="${convertToEmbedUrl(url)}" frameborder="0" allowfullscreen></iframe>
			</div>`;
			editor?.chain().focus().insertContent(html).run();
		}
	}

	function insertAudio() {
		const url = prompt('Enter audio URL:');
		if (url) {
			const html = `<audio controls src="${url}"></audio>`;
			editor?.chain().focus().insertContent(html).run();
		}
	}

	function insertFile() {
		// Trigger file upload dialog
		dispatch('uploadFile');
	}

	function insertCallout() {
		const html = `<div class="callout-block">
			<span class="callout-icon">💡</span>
			<div class="callout-content">Enter your callout text here...</div>
		</div>`;
		editor?.chain().focus().insertContent(html).run();
	}

	function insertToggle() {
		const html = `<details class="toggle-block">
			<summary>Click to expand...</summary>
			<div class="toggle-content">Hidden content here</div>
		</details>`;
		editor?.chain().focus().insertContent(html).run();
	}

	function insertButton() {
		// Use custom ButtonBlock extension with form editor
		if (editor?.commands.setButtonBlock) {
			editor.chain().focus().setButtonBlock({
				text: 'Click me',
				url: '#',
				style: 'primary',
				align: 'center'
			}).run();
		} else {
			// Fallback to simple prompt-based button
			const label = prompt('Button label:', 'Click me');
			const url = prompt('Button URL:');
			if (label) {
				const html = url
					? `<a href="${url}" class="button-block">${label}</a>`
					: `<button class="button-block">${label}</button>`;
				editor?.chain().focus().insertContent(html).run();
			}
		}
	}

	function insertHeader() {
		editor?.chain().focus().setHeading({ level: 1 }).run();
	}

	// Layout block insertion functions
	function insertColumns(numColumns: number) {
		// Use ContentColumns extension if available
		if (editor?.commands.setColumns) {
			editor.chain().focus().setColumns({ columns: numColumns }).run();
		} else {
			// Fallback to HTML-based columns
			const columnsHtml = Array(numColumns)
				.fill('<div class="content-column"><p>Column content</p></div>')
				.join('');
			const html = `<div class="content-columns columns-${numColumns}" data-columns="${numColumns}">${columnsHtml}</div>`;
			editor?.chain().focus().insertContent(html).run();
		}
	}

	function insertContentCard() {
		// Use ContentCard extension if available
		if (editor?.commands.setContentCard) {
			editor.chain().focus().setContentCard({
				title: 'Card Title',
				icon: '📋',
				color: 'default'
			}).run();
		} else {
			// Fallback to HTML-based card
			const html = `<div class="content-card" data-color="default">
				<div class="content-card-header">
					<span class="card-icon">📋</span>
					<span class="card-title">Card Title</span>
				</div>
				<div class="content-card-body"><p>Card content here...</p></div>
			</div>`;
			editor?.chain().focus().insertContent(html).run();
		}
	}

	function insertImageGallery() {
		// Use ImageGallery extension if available
		if (editor?.commands.setImageGallery) {
			editor.chain().focus().setImageGallery({ columns: 3 }).run();
		} else {
			// Fallback to HTML-based gallery placeholder
			const html = `<div class="image-gallery" data-columns="3">
				<div class="gallery-placeholder">
					<span class="gallery-icon">🖼️</span>
					<span>Click to add images</span>
				</div>
			</div>`;
			editor?.chain().focus().insertContent(html).run();
		}
	}

	function convertToEmbedUrl(url: string): string {
		// Convert YouTube URLs to embed format
		if (url.includes('youtube.com/watch?v=')) {
			const videoId = url.split('v=')[1]?.split('&')[0];
			return `https://www.youtube.com/embed/${videoId}`;
		}
		if (url.includes('youtu.be/')) {
			const videoId = url.split('youtu.be/')[1]?.split('?')[0];
			return `https://www.youtube.com/embed/${videoId}`;
		}
		// Vimeo
		if (url.includes('vimeo.com/')) {
			const videoId = url.split('vimeo.com/')[1]?.split('?')[0];
			return `https://player.vimeo.com/video/${videoId}`;
		}
		return url;
	}
</script>

<!-- Ghost-style Block Inserter: Only shows on empty lines -->
{#if showButton}
	<div
		class="block-inserter absolute left-0 z-20 transition-all duration-150"
		style="top: {buttonTop}px; transform: translateY(-50%);"
		transition:fade={{ duration: 100 }}
	>
		<!-- Plus Button -->
		<button
			class="inserter-button w-7 h-7 flex items-center justify-center rounded-full
				border border-gray-300 dark:border-gray-600
				hover:border-gray-400 dark:hover:border-gray-500 hover:bg-gray-50 dark:hover:bg-gray-800
				text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-all duration-200
				opacity-60 hover:opacity-100"
			on:click={toggleMenu}
			title={$i18n.t('Add block')}
		>
			<svg class="w-4 h-4 transition-transform {showMenu ? 'rotate-45' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
			</svg>
		</button>

		<!-- Dropdown Menu -->
		{#if showMenu}
			<div
				class="inserter-menu absolute left-8 top-0 w-72 max-h-80 overflow-y-auto bg-white dark:bg-gray-850
					rounded-xl shadow-xl border border-gray-200 dark:border-gray-700 z-50"
				transition:slide={{ duration: 150 }}
				use:clickOutside
				on:clickOutside={closeMenu}
			>
				<!-- Search -->
				<div class="p-2 border-b border-gray-100 dark:border-gray-700">
					<input
						type="text"
						bind:value={searchQuery}
						placeholder={$i18n.t('Search blocks...')}
						class="w-full px-3 py-1.5 text-sm bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700
							rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
						autofocus
					/>
				</div>

				<!-- Primary -->
				{#if primaryBlocks.length > 0}
					<div class="p-1">
						<div class="px-3 py-1 text-xs font-medium text-gray-500 uppercase tracking-wider">
							Primary
						</div>
						{#each primaryBlocks as block (block.id)}
							<button
								class="w-full flex items-center gap-3 px-3 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg transition text-left"
								on:click={() => handleBlockClick(block)}
							>
								<span class="w-7 h-7 flex items-center justify-center bg-gray-100 dark:bg-gray-700 rounded-lg text-sm">
									{block.icon}
								</span>
								<div class="flex-1 min-w-0">
									<div class="font-medium text-sm text-gray-900 dark:text-white">{block.name}</div>
									{#if block.description}
										<div class="text-xs text-gray-500 truncate">{block.description}</div>
									{/if}
								</div>
							</button>
						{/each}
					</div>
				{/if}

				<!-- Media -->
				{#if mediaBlocks.length > 0}
					<div class="p-1 border-t border-gray-100 dark:border-gray-700">
						<div class="px-3 py-1 text-xs font-medium text-gray-500 uppercase tracking-wider">Media</div>
						{#each mediaBlocks as block (block.id)}
							<button
								class="w-full flex items-center gap-3 px-3 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg transition text-left"
								on:click={() => handleBlockClick(block)}
							>
								<span class="w-7 h-7 flex items-center justify-center bg-gray-100 dark:bg-gray-700 rounded-lg text-sm">
									{block.icon}
								</span>
								<div class="flex-1 min-w-0">
									<div class="font-medium text-sm text-gray-900 dark:text-white">{block.name}</div>
									{#if block.description}
										<div class="text-xs text-gray-500 truncate">{block.description}</div>
									{/if}
								</div>
							</button>
						{/each}
					</div>
				{/if}

				<!-- Layout (TriliumNext-style multi-content) -->
				{#if layoutBlocks.length > 0}
					<div class="p-1 border-t border-gray-100 dark:border-gray-700">
						<div class="px-3 py-1 text-xs font-medium text-gray-500 uppercase tracking-wider">Layout</div>
						{#each layoutBlocks as block (block.id)}
							<button
								class="w-full flex items-center gap-3 px-3 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg transition text-left"
								on:click={() => handleBlockClick(block)}
							>
								<span class="w-7 h-7 flex items-center justify-center bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 rounded-lg text-sm font-mono">
									{block.icon}
								</span>
								<div class="flex-1 min-w-0">
									<div class="font-medium text-sm text-gray-900 dark:text-white">{block.name}</div>
									{#if block.description}
										<div class="text-xs text-gray-500 truncate">{block.description}</div>
									{/if}
								</div>
							</button>
						{/each}
					</div>
				{/if}

				<!-- Advanced -->
				{#if advancedBlocks.length > 0}
					<div class="p-1 border-t border-gray-100 dark:border-gray-700">
						<div class="px-3 py-1 text-xs font-medium text-gray-500 uppercase tracking-wider">Advanced</div>
						{#each advancedBlocks as block (block.id)}
							<button
								class="w-full flex items-center gap-3 px-3 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg transition text-left"
								on:click={() => handleBlockClick(block)}
							>
								<span class="w-7 h-7 flex items-center justify-center bg-gray-100 dark:bg-gray-700 rounded-lg text-sm">
									{block.icon}
								</span>
								<div class="flex-1 min-w-0">
									<div class="font-medium text-sm text-gray-900 dark:text-white">{block.name}</div>
									{#if block.description}
										<div class="text-xs text-gray-500 truncate">{block.description}</div>
									{/if}
								</div>
							</button>
						{/each}
					</div>
				{/if}

				<!-- No results -->
				{#if filteredBlocks.length === 0}
					<div class="p-4 text-center text-gray-500 text-sm">
						{$i18n.t('No blocks found')}
					</div>
				{/if}
			</div>
		{/if}
	</div>
{/if}

<style>
	/* Custom scrollbar for menu */
	.inserter-menu::-webkit-scrollbar {
		width: 6px;
	}

	.inserter-menu::-webkit-scrollbar-track {
		background: transparent;
	}

	.inserter-menu::-webkit-scrollbar-thumb {
		background-color: rgba(0, 0, 0, 0.1);
		border-radius: 3px;
	}

	:global(.dark) .inserter-menu::-webkit-scrollbar-thumb {
		background-color: rgba(255, 255, 255, 0.1);
	}
</style>
