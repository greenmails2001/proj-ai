<script lang="ts">
	/**
	 * Clone Page Modal
	 *
	 * Modal to clone a page to another section.
	 * Cloning creates a new branch pointing to the same page content.
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	import {
		getNotebooks,
		getNotebook,
		clonePage,
		type Notebook,
		type NotebookWithSections,
		type Section,
		type PageWithBranch
	} from '$lib/apis/trilium';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import ChevronRight from '$lib/components/icons/ChevronRight.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let show = false;
	export let page: PageWithBranch;
	export let currentSectionId: string;

	// State
	let notebooks: Notebook[] = [];
	let selectedNotebook: NotebookWithSections | null = null;
	let selectedSectionId: string | null = null;
	let prefix = '';
	let loading = false;
	let cloning = false;
	let expandedNotebooks: Set<string> = new Set();

	const loadNotebooks = async () => {
		loading = true;
		try {
			notebooks = await getNotebooks(localStorage.token);
		} catch (error) {
			toast.error($i18n.t('Failed to load notebooks'));
		} finally {
			loading = false;
		}
	};

	const loadNotebookSections = async (notebookId: string) => {
		try {
			selectedNotebook = await getNotebook(localStorage.token, notebookId);
		} catch (error) {
			console.error('Failed to load notebook:', error);
		}
	};

	const toggleNotebook = async (notebookId: string) => {
		if (expandedNotebooks.has(notebookId)) {
			expandedNotebooks.delete(notebookId);
		} else {
			expandedNotebooks.add(notebookId);
			await loadNotebookSections(notebookId);
		}
		expandedNotebooks = expandedNotebooks;
	};

	const handleClone = async () => {
		if (!selectedSectionId) {
			toast.error($i18n.t('Please select a target section'));
			return;
		}

		if (selectedSectionId === currentSectionId) {
			toast.error($i18n.t('Cannot clone to the same section'));
			return;
		}

		cloning = true;
		try {
			await clonePage(localStorage.token, {
				page_id: page.id,
				target_section_id: selectedSectionId,
				prefix: prefix.trim() || undefined
			});
			toast.success($i18n.t('Page cloned successfully'));
			dispatch('cloned');
			close();
		} catch (error) {
			toast.error($i18n.t('Failed to clone page: {{error}}', { error: `${error}` }));
		} finally {
			cloning = false;
		}
	};

	const close = () => {
		show = false;
		selectedSectionId = null;
		prefix = '';
		dispatch('close');
	};

	$: if (show) {
		loadNotebooks();
	}
</script>

{#if show}
	<!-- Backdrop -->
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
		on:click={close}
		on:keydown={(e) => e.key === 'Escape' && close()}
		role="dialog"
		tabindex="-1"
	>
		<!-- Modal -->
		<div
			class="bg-white dark:bg-gray-900 rounded-2xl p-6 w-[500px] max-h-[80vh] shadow-xl flex flex-col"
			on:click|stopPropagation
		>
			<!-- Header -->
			<div class="flex items-center justify-between mb-4">
				<h3 class="text-lg font-semibold">
					{$i18n.t('Clone Page')}
				</h3>
				<button
					class="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
					on:click={close}
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Page being cloned -->
			<div class="mb-4 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
				<div class="text-sm text-gray-500 mb-1">{$i18n.t('Cloning page')}:</div>
				<div class="font-medium">{page.title}</div>
			</div>

			<!-- Prefix (optional) -->
			<div class="mb-4">
				<label class="block text-sm font-medium mb-1">{$i18n.t('Prefix (optional)')}</label>
				<input
					type="text"
					bind:value={prefix}
					placeholder={$i18n.t('e.g., [Clone]')}
					class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
				/>
				<div class="text-xs text-gray-400 mt-1">
					{$i18n.t('Prefix will be shown before the page title in the cloned location')}
				</div>
			</div>

			<!-- Target Section Selection -->
			<div class="mb-4 flex-1 overflow-hidden flex flex-col">
				<label class="block text-sm font-medium mb-2">{$i18n.t('Select target section')}</label>

				{#if loading}
					<div class="flex justify-center py-8">
						<Spinner className="size-5" />
					</div>
				{:else}
					<div class="flex-1 overflow-y-auto border border-gray-200 dark:border-gray-700 rounded-lg">
						{#each notebooks as notebook (notebook.id)}
							{@const isExpanded = expandedNotebooks.has(notebook.id)}
							{@const nbSections = isExpanded && selectedNotebook?.id === notebook.id ? selectedNotebook.sections : []}

							<div class="border-b border-gray-100 dark:border-gray-800 last:border-b-0">
								<!-- Notebook Header -->
								<button
									class="w-full flex items-center gap-2 px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-800 transition text-left"
									on:click={() => toggleNotebook(notebook.id)}
								>
									<ChevronRight className="size-4 transition {isExpanded ? 'rotate-90' : ''}" />
									<span>{notebook.icon || '📓'}</span>
									<span class="font-medium">{notebook.title}</span>
								</button>

								<!-- Sections -->
								{#if isExpanded && nbSections.length > 0}
									<div class="pl-8 pb-2">
										{#each nbSections as section (section.id)}
											{@const isSelected = selectedSectionId === section.id}
											{@const isCurrent = section.id === currentSectionId}

											<button
												class="w-full flex items-center gap-2 px-3 py-1.5 rounded-lg transition text-left text-sm
													{isSelected ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400' : ''}
													{isCurrent ? 'opacity-50 cursor-not-allowed' : 'hover:bg-gray-100 dark:hover:bg-gray-700'}"
												on:click={() => { if (!isCurrent) selectedSectionId = section.id; }}
												disabled={isCurrent}
											>
												<span>{section.icon || '📑'}</span>
												<span>{section.title}</span>
												{#if isCurrent}
													<span class="text-xs text-gray-400 ml-auto">{$i18n.t('(current)')}</span>
												{/if}
											</button>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			</div>

			<!-- Info about cloning -->
			<div class="mb-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-sm text-blue-700 dark:text-blue-300">
				<strong>{$i18n.t('Note')}:</strong> {$i18n.t('Cloning creates a reference to the same page. Editing the content in one location will update it everywhere.')}
			</div>

			<!-- Actions -->
			<div class="flex justify-end gap-2">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl transition"
					on:click={close}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-4 py-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
					on:click={handleClone}
					disabled={!selectedSectionId || cloning}
				>
					{#if cloning}
						<Spinner className="size-4" />
					{/if}
					{$i18n.t('Clone')}
				</button>
			</div>
		</div>
	</div>
{/if}
