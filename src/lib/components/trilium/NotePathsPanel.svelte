<script lang="ts">
	/**
	 * Note Paths Panel (TriliumNext-style)
	 *
	 * Displays all paths/locations where this note exists:
	 * - Primary path (original location)
	 * - Clone paths (where note is cloned to)
	 * - Click to navigate to that location
	 * - Shows full breadcrumb path
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { goto } from '$app/navigation';
	import { fade } from 'svelte/transition';
	import type { PageWithBranch } from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let notebookId: string;
	export let sectionId: string;
	export let page: PageWithBranch | null = null;

	// Path information
	interface NotePath {
		branchId: string;
		notebookId: string;
		notebookTitle: string;
		notebookIcon?: string;
		sectionId: string;
		sectionTitle: string;
		sectionIcon?: string;
		parentPages: Array<{
			id: string;
			title: string;
			icon?: string;
		}>;
		isPrimary: boolean;
		prefix?: string;
	}

	// State
	let paths: NotePath[] = [];
	let loading = true;

	const loadPaths = async () => {
		loading = true;
		try {
			// In a real implementation, we'd call an API to get all branches for this page
			// For now, create mock data based on current location

			const currentPath: NotePath = {
				branchId: page?.branch?.id || '',
				notebookId: notebookId,
				notebookTitle: 'Current Notebook', // Would come from API
				notebookIcon: '📓',
				sectionId: sectionId,
				sectionTitle: 'Current Section', // Would come from API
				sectionIcon: '📑',
				parentPages: page?.branch?.parent_id
					? [{ id: page.branch.parent_id, title: 'Parent Note', icon: '📄' }]
					: [],
				isPrimary: true,
				prefix: page?.branch?.prefix
			};

			paths = [currentPath];

			// TODO: Fetch additional clone paths from API
			// const clonePaths = await getPagePaths(localStorage.token, pageId);
			// paths = clonePaths;
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			loading = false;
		}
	};

	const navigateToPath = (path: NotePath) => {
		const parentId = path.parentPages.length > 0 ? path.parentPages[path.parentPages.length - 1].id : '';
		goto(`/trilium/${path.notebookId}/${path.sectionId}/${pageId}`);
	};

	const copyPathToClipboard = async (path: NotePath) => {
		const pathString = [
			path.notebookTitle,
			path.sectionTitle,
			...path.parentPages.map((p) => p.title),
			page?.title || ''
		].join(' / ');

		try {
			await navigator.clipboard.writeText(pathString);
			toast.success($i18n.t('Path copied to clipboard'));
		} catch (error) {
			toast.error($i18n.t('Failed to copy path'));
		}
	};

	onMount(() => {
		loadPaths();
	});
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center gap-2">
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
		</svg>
		<span class="font-medium text-sm">{$i18n.t('Note Paths')}</span>
		<span class="text-xs text-gray-400">({paths.length})</span>
	</div>

	<div class="flex-1 overflow-y-auto">
		{#if loading}
			<div class="flex items-center justify-center p-8">
				<svg class="animate-spin size-5 text-gray-400" fill="none" viewBox="0 0 24 24">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
					<path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
				</svg>
			</div>
		{:else}
			<div class="p-4 space-y-3">
				<!-- Info about clones -->
				{#if paths.length > 1}
					<div class="bg-purple-50 dark:bg-purple-900/20 rounded-lg p-3">
						<div class="flex items-start gap-2">
							<svg class="size-4 text-purple-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
							</svg>
							<p class="text-xs text-purple-700 dark:text-purple-300">
								{$i18n.t('This note appears in {{count}} locations. Changes made to this note will be reflected in all locations.', { count: paths.length })}
							</p>
						</div>
					</div>
				{/if}

				<!-- Paths list -->
				{#each paths as path, index (path.branchId)}
					<div
						class="bg-gray-50 dark:bg-gray-800 rounded-lg overflow-hidden"
						transition:fade={{ duration: 150 }}
					>
						<!-- Path header -->
						<div class="px-3 py-2 border-b border-gray-100 dark:border-gray-700 flex items-center justify-between">
							<div class="flex items-center gap-2">
								{#if path.isPrimary}
									<span class="px-1.5 py-0.5 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 text-xs font-medium rounded">
										{$i18n.t('Primary')}
									</span>
								{:else}
									<span class="px-1.5 py-0.5 bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300 text-xs font-medium rounded">
										{$i18n.t('Clone')} #{index}
									</span>
								{/if}

								{#if path.prefix}
									<span class="text-xs text-gray-500">
										{$i18n.t('prefix')}: <code class="bg-gray-200 dark:bg-gray-700 px-1 rounded">{path.prefix}</code>
									</span>
								{/if}
							</div>

							<button
								class="p-1 hover:bg-gray-200 dark:hover:bg-gray-700 rounded transition"
								on:click={() => copyPathToClipboard(path)}
								title={$i18n.t('Copy path')}
							>
								<svg class="size-3.5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
								</svg>
							</button>
						</div>

						<!-- Breadcrumb path -->
						<button
							class="w-full px-3 py-2 text-left hover:bg-gray-100 dark:hover:bg-gray-700 transition"
							on:click={() => navigateToPath(path)}
						>
							<div class="flex items-center gap-1 text-sm flex-wrap">
								<!-- Notebook -->
								<span class="flex items-center gap-1 text-orange-600 dark:text-orange-400">
									<span>{path.notebookIcon || '📓'}</span>
									<span>{path.notebookTitle}</span>
								</span>

								<svg class="size-3 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
								</svg>

								<!-- Section -->
								<span class="flex items-center gap-1 text-blue-600 dark:text-blue-400">
									<span>{path.sectionIcon || '📑'}</span>
									<span>{path.sectionTitle}</span>
								</span>

								<!-- Parent pages -->
								{#each path.parentPages as parent}
									<svg class="size-3 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
									</svg>
									<span class="flex items-center gap-1 text-gray-600 dark:text-gray-400">
										<span>{parent.icon || '📄'}</span>
										<span>{parent.title}</span>
									</span>
								{/each}

								<svg class="size-3 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
								</svg>

								<!-- Current note -->
								<span class="flex items-center gap-1 font-medium text-gray-800 dark:text-gray-200">
									<span>{page?.icon || '📄'}</span>
									<span>{page?.title || ''}</span>
								</span>
							</div>
						</button>
					</div>
				{/each}

				<!-- Clone action -->
				<button
					class="w-full flex items-center justify-center gap-2 px-3 py-3 border-2 border-dashed border-gray-200 dark:border-gray-700 hover:border-purple-300 dark:hover:border-purple-700 hover:bg-purple-50 dark:hover:bg-purple-900/10 rounded-lg text-gray-500 hover:text-purple-600 dark:hover:text-purple-400 transition"
					on:click={() => dispatch('clone', { pageId })}
				>
					<svg class="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
					</svg>
					<span class="text-sm font-medium">{$i18n.t('Clone to another location')}</span>
				</button>

				<!-- Explanation -->
				<div class="border-t border-gray-100 dark:border-gray-800 pt-4 mt-4">
					<div class="text-xs text-gray-500 dark:text-gray-400 space-y-2">
						<p>
							<strong>{$i18n.t('Cloning')}</strong> {$i18n.t('allows a note to appear in multiple places in the tree. All clones share the same content - editing one updates all.')}
						</p>
						<p class="flex items-start gap-2">
							<span class="text-green-500">●</span>
							<span><strong>{$i18n.t('Primary')}</strong> - {$i18n.t('Original location of the note')}</span>
						</p>
						<p class="flex items-start gap-2">
							<span class="text-purple-500">●</span>
							<span><strong>{$i18n.t('Clone')}</strong> - {$i18n.t('Additional location (branch)')}</span>
						</p>
					</div>
				</div>
			</div>
		{/if}
	</div>
</div>
