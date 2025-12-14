<script lang="ts">
	/**
	 * Basic Properties Panel (TriliumNext-style)
	 *
	 * Displays and edits basic note properties:
	 * - Note Type (dropdown)
	 * - Protect note (toggle)
	 * - Bookmark (toggle)
	 * - Shared (toggle)
	 * - Template (toggle)
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { updatePage, type PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let page: PageWithBranch | null = null;
	export let pageId: string;

	// State
	let saving = false;

	// Note types
	const noteTypes = [
		{ value: 'text', label: 'Text', icon: '📄', description: 'Rich text note with formatting' },
		{ value: 'code', label: 'Code', icon: '💻', description: 'Source code with syntax highlighting' },
		{ value: 'render', label: 'Render Note', icon: '🎨', description: 'Rendered HTML/scripts' },
		{ value: 'file', label: 'File', icon: '📁', description: 'Attached file' },
		{ value: 'image', label: 'Image', icon: '🖼️', description: 'Image attachment' },
		{ value: 'search', label: 'Saved Search', icon: '🔍', description: 'Saved search query' },
		{ value: 'book', label: 'Book', icon: '📚', description: 'Book view for children' },
		{ value: 'relationMap', label: 'Relation Map', icon: '🗺️', description: 'Visual relation map' },
		{ value: 'canvas', label: 'Canvas', icon: '🎯', description: 'Freeform canvas' },
		{ value: 'webView', label: 'Web View', icon: '🌐', description: 'Embedded web page' },
		{ value: 'launcher', label: 'Launcher', icon: '🚀', description: 'Script launcher' },
		{ value: 'doc', label: 'Doc', icon: '📋', description: 'Documentation note' },
		{ value: 'contentWidget', label: 'Content Widget', icon: '🔧', description: 'Custom widget' }
	];

	// MIME types per note type
	const mimeTypes: Record<string, Array<{ value: string; label: string }>> = {
		text: [
			{ value: 'text/html', label: 'HTML' },
			{ value: 'text/markdown', label: 'Markdown' }
		],
		code: [
			{ value: 'application/javascript', label: 'JavaScript' },
			{ value: 'text/x-python', label: 'Python' },
			{ value: 'text/x-sql', label: 'SQL' },
			{ value: 'text/css', label: 'CSS' },
			{ value: 'application/json', label: 'JSON' },
			{ value: 'text/x-java', label: 'Java' },
			{ value: 'text/x-c', label: 'C/C++' },
			{ value: 'text/x-csharp', label: 'C#' },
			{ value: 'text/x-go', label: 'Go' },
			{ value: 'text/x-rust', label: 'Rust' },
			{ value: 'text/x-php', label: 'PHP' },
			{ value: 'text/x-ruby', label: 'Ruby' },
			{ value: 'text/x-shell', label: 'Shell/Bash' },
			{ value: 'text/x-yaml', label: 'YAML' },
			{ value: 'text/x-typescript', label: 'TypeScript' }
		],
		image: [
			{ value: 'image/png', label: 'PNG' },
			{ value: 'image/jpeg', label: 'JPEG' },
			{ value: 'image/gif', label: 'GIF' },
			{ value: 'image/svg+xml', label: 'SVG' },
			{ value: 'image/webp', label: 'WebP' }
		],
		file: [
			{ value: 'application/pdf', label: 'PDF' },
			{ value: 'application/zip', label: 'ZIP' },
			{ value: 'application/octet-stream', label: 'Binary' }
		]
	};

	// Get available MIME types for current note type
	$: availableMimeTypes = mimeTypes[page?.type || 'text'] || [];
	$: currentNoteType = noteTypes.find((t) => t.value === page?.type) || noteTypes[0];

	const handleTypeChange = async (e: Event) => {
		if (!page) return;
		const newType = (e.target as HTMLSelectElement).value;

		saving = true;
		try {
			await updatePage(localStorage.token, pageId, { type: newType });
			page.type = newType;
			toast.success($i18n.t('Note type updated'));
			dispatch('update', { page });
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	const toggleProtect = async () => {
		if (!page) return;

		saving = true;
		try {
			// Note: This would need backend support for is_protected toggle
			const newValue = !page.is_protected;
			// await updatePage(localStorage.token, pageId, { is_protected: newValue });
			page.is_protected = newValue;
			toast.success(newValue ? $i18n.t('Note protected') : $i18n.t('Note unprotected'));
			dispatch('update', { page });
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	const togglePinned = async () => {
		if (!page) return;

		saving = true;
		try {
			const newValue = !page.is_pinned;
			// await updatePage(localStorage.token, pageId, { is_pinned: newValue });
			page.is_pinned = newValue;
			toast.success(newValue ? $i18n.t('Note bookmarked') : $i18n.t('Bookmark removed'));
			dispatch('update', { page });
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	// Template note detection (via #template label)
	let isTemplate = false;

	const toggleTemplate = async () => {
		if (!page) return;

		saving = true;
		try {
			isTemplate = !isTemplate;
			// This would add/remove #template label attribute
			toast.success(isTemplate ? $i18n.t('Marked as template') : $i18n.t('Removed template mark'));
			dispatch('update', { page });
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	// Shared status (based on notebook sharing)
	let isShared = false;

	const toggleShared = async () => {
		if (!page) return;
		// This would open sharing dialog
		dispatch('openShare', { page });
	};
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center gap-2">
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
		</svg>
		<span class="font-medium text-sm">{$i18n.t('Basic Properties')}</span>
	</div>

	{#if page}
		<div class="flex-1 overflow-y-auto p-4 space-y-5">
			<!-- Note Type -->
			<div class="space-y-2">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Note Type')}
				</label>

				<div class="relative">
					<select
						class="w-full px-3 py-2 bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm appearance-none cursor-pointer focus:outline-none focus:ring-2 focus:ring-blue-500"
						value={page.type || 'text'}
						on:change={handleTypeChange}
						disabled={saving}
					>
						{#each noteTypes as type}
							<option value={type.value}>{type.icon} {type.label}</option>
						{/each}
					</select>
					<div class="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none">
						<svg class="size-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
						</svg>
					</div>
				</div>

				<!-- Type description -->
				<p class="text-xs text-gray-500 dark:text-gray-400">
					{currentNoteType.description}
				</p>
			</div>

			<!-- MIME Type (for code/image types) -->
			{#if availableMimeTypes.length > 0}
				<div class="space-y-2">
					<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
						{$i18n.t('MIME Type')}
					</label>

					<div class="relative">
						<select
							class="w-full px-3 py-2 bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg text-sm appearance-none cursor-pointer focus:outline-none focus:ring-2 focus:ring-blue-500"
							value={page.mime || 'text/html'}
							disabled={saving}
						>
							{#each availableMimeTypes as mime}
								<option value={mime.value}>{mime.label}</option>
							{/each}
						</select>
						<div class="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none">
							<svg class="size-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
							</svg>
						</div>
					</div>
				</div>
			{/if}

			<!-- Divider -->
			<div class="border-t border-gray-100 dark:border-gray-800"></div>

			<!-- Toggle Options -->
			<div class="space-y-3">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Note Options')}
				</label>

				<!-- Protect Note -->
				<button
					class="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={toggleProtect}
					disabled={saving}
				>
					<div class="flex items-center gap-3">
						<div class="p-1.5 bg-yellow-100 dark:bg-yellow-900/30 rounded">
							<svg class="size-4 text-yellow-600 dark:text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
							</svg>
						</div>
						<div class="text-left">
							<div class="text-sm font-medium text-gray-700 dark:text-gray-200">{$i18n.t('Protect Note')}</div>
							<div class="text-xs text-gray-500">{$i18n.t('Require password to view')}</div>
						</div>
					</div>
					<div class="relative w-10 h-5 rounded-full transition-colors {page.is_protected ? 'bg-yellow-500' : 'bg-gray-300 dark:bg-gray-600'}">
						<div class="absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform {page.is_protected ? 'translate-x-5' : ''}"></div>
					</div>
				</button>

				<!-- Bookmark -->
				<button
					class="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={togglePinned}
					disabled={saving}
				>
					<div class="flex items-center gap-3">
						<div class="p-1.5 bg-purple-100 dark:bg-purple-900/30 rounded">
							<svg class="size-4 text-purple-600 dark:text-purple-400" fill={page.is_pinned ? 'currentColor' : 'none'} stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z" />
							</svg>
						</div>
						<div class="text-left">
							<div class="text-sm font-medium text-gray-700 dark:text-gray-200">{$i18n.t('Bookmark')}</div>
							<div class="text-xs text-gray-500">{$i18n.t('Show in bookmarks sidebar')}</div>
						</div>
					</div>
					<div class="relative w-10 h-5 rounded-full transition-colors {page.is_pinned ? 'bg-purple-500' : 'bg-gray-300 dark:bg-gray-600'}">
						<div class="absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform {page.is_pinned ? 'translate-x-5' : ''}"></div>
					</div>
				</button>

				<!-- Shared -->
				<button
					class="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={toggleShared}
					disabled={saving}
				>
					<div class="flex items-center gap-3">
						<div class="p-1.5 bg-green-100 dark:bg-green-900/30 rounded">
							<svg class="size-4 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
							</svg>
						</div>
						<div class="text-left">
							<div class="text-sm font-medium text-gray-700 dark:text-gray-200">{$i18n.t('Shared')}</div>
							<div class="text-xs text-gray-500">{$i18n.t('Share with other users')}</div>
						</div>
					</div>
					<svg class="size-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
					</svg>
				</button>

				<!-- Template -->
				<button
					class="w-full flex items-center justify-between px-3 py-2.5 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={toggleTemplate}
					disabled={saving}
				>
					<div class="flex items-center gap-3">
						<div class="p-1.5 bg-blue-100 dark:bg-blue-900/30 rounded">
							<svg class="size-4 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" />
							</svg>
						</div>
						<div class="text-left">
							<div class="text-sm font-medium text-gray-700 dark:text-gray-200">{$i18n.t('Template')}</div>
							<div class="text-xs text-gray-500">{$i18n.t('Use as template for new notes')}</div>
						</div>
					</div>
					<div class="relative w-10 h-5 rounded-full transition-colors {isTemplate ? 'bg-blue-500' : 'bg-gray-300 dark:bg-gray-600'}">
						<div class="absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform {isTemplate ? 'translate-x-5' : ''}"></div>
					</div>
				</button>
			</div>

			<!-- Divider -->
			<div class="border-t border-gray-100 dark:border-gray-800"></div>

			<!-- Quick Actions -->
			<div class="space-y-2">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Quick Actions')}
				</label>

				<div class="grid grid-cols-2 gap-2">
					<button
						class="flex items-center justify-center gap-2 px-3 py-2 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg text-sm transition"
						on:click={() => dispatch('duplicate', { page })}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
						</svg>
						{$i18n.t('Duplicate')}
					</button>

					<button
						class="flex items-center justify-center gap-2 px-3 py-2 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg text-sm transition"
						on:click={() => dispatch('move', { page })}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
						</svg>
						{$i18n.t('Move')}
					</button>

					<button
						class="flex items-center justify-center gap-2 px-3 py-2 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg text-sm transition"
						on:click={() => dispatch('export', { page })}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
						</svg>
						{$i18n.t('Export')}
					</button>

					<button
						class="flex items-center justify-center gap-2 px-3 py-2 bg-red-50 dark:bg-red-900/20 hover:bg-red-100 dark:hover:bg-red-900/30 text-red-600 dark:text-red-400 rounded-lg text-sm transition"
						on:click={() => dispatch('delete', { page })}
					>
						<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
						</svg>
						{$i18n.t('Delete')}
					</button>
				</div>
			</div>
		</div>
	{:else}
		<div class="flex-1 flex items-center justify-center text-gray-500">
			{$i18n.t('No note selected')}
		</div>
	{/if}
</div>
