<script lang="ts">
	/**
	 * Note Info Panel (TriliumNext-style)
	 *
	 * Displays detailed information about a note:
	 * - Note ID (with copy functionality)
	 * - Created date/time
	 * - Modified date/time
	 * - Note Type
	 * - Content Size (with calculate button)
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import type { PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let page: PageWithBranch | null = null;

	// State
	let calculatingSize = false;
	let contentSize: number | null = null;
	let subTreeSize: { notes: number; size: number } | null = null;

	// Note type display mapping
	const noteTypeLabels: Record<string, string> = {
		text: 'Text',
		code: 'Code',
		render: 'Render Note',
		file: 'File',
		image: 'Image',
		search: 'Saved Search',
		book: 'Book',
		relationMap: 'Relation Map',
		canvas: 'Canvas',
		webView: 'Web View',
		launcher: 'Launcher',
		doc: 'Doc',
		contentWidget: 'Content Widget'
	};

	// MIME type display mapping
	const mimeTypeLabels: Record<string, string> = {
		'text/html': 'HTML',
		'text/markdown': 'Markdown',
		'text/plain': 'Plain Text',
		'application/json': 'JSON',
		'application/javascript': 'JavaScript',
		'text/x-python': 'Python',
		'text/x-sql': 'SQL',
		'text/css': 'CSS',
		'image/png': 'PNG Image',
		'image/jpeg': 'JPEG Image',
		'image/svg+xml': 'SVG Image',
		'application/pdf': 'PDF Document'
	};

	const formatDate = (timestamp: number) => {
		const date = new Date(timestamp * 1000);
		return date.toLocaleString('vi-VN', {
			year: 'numeric',
			month: '2-digit',
			day: '2-digit',
			hour: '2-digit',
			minute: '2-digit',
			second: '2-digit'
		});
	};

	const formatRelativeTime = (timestamp: number) => {
		const now = Date.now();
		const diff = now - timestamp * 1000;
		const seconds = Math.floor(diff / 1000);
		const minutes = Math.floor(seconds / 60);
		const hours = Math.floor(minutes / 60);
		const days = Math.floor(hours / 24);

		if (days > 0) return `${days} ${$i18n.t('days ago')}`;
		if (hours > 0) return `${hours} ${$i18n.t('hours ago')}`;
		if (minutes > 0) return `${minutes} ${$i18n.t('minutes ago')}`;
		return $i18n.t('Just now');
	};

	const formatSize = (bytes: number) => {
		if (bytes === 0) return '0 B';
		const k = 1024;
		const sizes = ['B', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
	};

	const copyToClipboard = async (text: string, label: string) => {
		try {
			await navigator.clipboard.writeText(text);
			toast.success($i18n.t('{{label}} copied to clipboard', { label }));
		} catch (error) {
			toast.error($i18n.t('Failed to copy'));
		}
	};

	const calculateSize = async () => {
		if (!page) return;
		calculatingSize = true;

		try {
			// Calculate content size from HTML/MD
			const htmlSize = new Blob([page.content?.content_html || '']).size;
			const mdSize = new Blob([page.content?.content_md || '']).size;
			contentSize = Math.max(htmlSize, mdSize);

			// TODO: Call API to get subtree size if available
			// For now, simulate subtree calculation
			if (page.children && page.children.length > 0) {
				let totalNotes = page.children.length;
				let totalSize = contentSize;

				const countChildren = (children: PageWithBranch[]) => {
					for (const child of children) {
						totalNotes++;
						if (child.content) {
							totalSize += new Blob([child.content.content_html || '']).size;
						}
						if (child.children) {
							countChildren(child.children);
						}
					}
				};
				countChildren(page.children);

				subTreeSize = { notes: totalNotes, size: totalSize };
			}

			toast.success($i18n.t('Size calculated'));
		} catch (error) {
			toast.error($i18n.t('Failed to calculate size'));
		} finally {
			calculatingSize = false;
		}
	};

	$: noteType = page?.type || 'text';
	$: noteTypeLabel = noteTypeLabels[noteType] || noteType;
	$: mimeType = page?.mime || 'text/html';
	$: mimeTypeLabel = mimeTypeLabels[mimeType] || mimeType;
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center gap-2">
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
		</svg>
		<span class="font-medium text-sm">{$i18n.t('Note Info')}</span>
	</div>

	{#if page}
		<div class="flex-1 overflow-y-auto p-4 space-y-4">
			<!-- Note ID -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Note ID')}
				</label>
				<div class="flex items-center gap-2">
					<code class="flex-1 px-2 py-1.5 bg-gray-100 dark:bg-gray-800 rounded text-xs font-mono text-gray-700 dark:text-gray-300 truncate">
						{page.id}
					</code>
					<button
						class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition"
						on:click={() => copyToClipboard(page.id, 'Note ID')}
						title={$i18n.t('Copy Note ID')}
					>
						<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
						</svg>
					</button>
				</div>
			</div>

			<!-- Branch ID (if available) -->
			{#if page.branch?.id}
				<div class="space-y-1">
					<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
						{$i18n.t('Branch ID')}
					</label>
					<div class="flex items-center gap-2">
						<code class="flex-1 px-2 py-1.5 bg-gray-100 dark:bg-gray-800 rounded text-xs font-mono text-gray-700 dark:text-gray-300 truncate">
							{page.branch.id}
						</code>
						<button
							class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition"
							on:click={() => copyToClipboard(page.branch?.id || '', 'Branch ID')}
							title={$i18n.t('Copy Branch ID')}
						>
							<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
							</svg>
						</button>
					</div>
				</div>
			{/if}

			<!-- Divider -->
			<div class="border-t border-gray-100 dark:border-gray-800"></div>

			<!-- Type -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Type')}
				</label>
				<div class="flex items-center gap-2">
					<span class="px-2 py-1 bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 rounded text-sm font-medium">
						{noteTypeLabel}
					</span>
					<span class="text-xs text-gray-500">({mimeTypeLabel})</span>
				</div>
			</div>

			<!-- Created -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Created')}
				</label>
				<div class="text-sm text-gray-700 dark:text-gray-300">
					{formatDate(page.created_at)}
					<span class="text-xs text-gray-500 ml-2">({formatRelativeTime(page.created_at)})</span>
				</div>
			</div>

			<!-- Modified -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Modified')}
				</label>
				<div class="text-sm text-gray-700 dark:text-gray-300">
					{formatDate(page.updated_at)}
					<span class="text-xs text-gray-500 ml-2">({formatRelativeTime(page.updated_at)})</span>
				</div>
			</div>

			<!-- Divider -->
			<div class="border-t border-gray-100 dark:border-gray-800"></div>

			<!-- Content Size -->
			<div class="space-y-2">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Note Size')}
				</label>

				{#if contentSize !== null}
					<div class="space-y-2">
						<div class="flex items-center justify-between text-sm">
							<span class="text-gray-600 dark:text-gray-400">{$i18n.t('Content')}:</span>
							<span class="font-medium text-gray-800 dark:text-gray-200">{formatSize(contentSize)}</span>
						</div>

						{#if subTreeSize}
							<div class="flex items-center justify-between text-sm">
								<span class="text-gray-600 dark:text-gray-400">{$i18n.t('Subtree')} ({subTreeSize.notes} {$i18n.t('notes')}):</span>
								<span class="font-medium text-gray-800 dark:text-gray-200">{formatSize(subTreeSize.size)}</span>
							</div>
						{/if}
					</div>
				{:else}
					<button
						class="w-full px-3 py-2 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg text-sm font-medium transition flex items-center justify-center gap-2 disabled:opacity-50"
						on:click={calculateSize}
						disabled={calculatingSize}
					>
						{#if calculatingSize}
							<svg class="animate-spin size-4" fill="none" viewBox="0 0 24 24">
								<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
								<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
							</svg>
							{$i18n.t('Calculating...')}
						{:else}
							<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
							</svg>
							{$i18n.t('Calculate')}
						{/if}
					</button>
				{/if}
			</div>

			<!-- Divider -->
			<div class="border-t border-gray-100 dark:border-gray-800"></div>

			<!-- Protection Status -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Protection')}
				</label>
				<div class="flex items-center gap-2">
					{#if page.is_protected}
						<span class="flex items-center gap-1.5 px-2 py-1 bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-300 rounded text-sm">
							<svg class="size-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
							</svg>
							{$i18n.t('Protected')}
						</span>
					{:else}
						<span class="flex items-center gap-1.5 px-2 py-1 bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 rounded text-sm">
							<svg class="size-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 11V7a4 4 0 118 0m-4 8v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2z" />
							</svg>
							{$i18n.t('Unprotected')}
						</span>
					{/if}
				</div>
			</div>

			<!-- Pinned Status -->
			<div class="space-y-1">
				<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
					{$i18n.t('Pinned')}
				</label>
				<div class="flex items-center gap-2">
					{#if page.is_pinned}
						<span class="flex items-center gap-1.5 px-2 py-1 bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 rounded text-sm">
							<svg class="size-3.5" fill="currentColor" viewBox="0 0 20 20">
								<path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7z" />
							</svg>
							{$i18n.t('Pinned')}
						</span>
					{:else}
						<span class="text-sm text-gray-500">{$i18n.t('Not pinned')}</span>
					{/if}
				</div>
			</div>

			<!-- Created By -->
			{#if page.created_by}
				<div class="space-y-1">
					<label class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
						{$i18n.t('Created By')}
					</label>
					<div class="text-sm text-gray-700 dark:text-gray-300">
						{page.created_by}
					</div>
				</div>
			{/if}
		</div>
	{:else}
		<div class="flex-1 flex items-center justify-center text-gray-500">
			{$i18n.t('No note selected')}
		</div>
	{/if}
</div>
