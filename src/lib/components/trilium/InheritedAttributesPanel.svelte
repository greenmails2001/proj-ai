<script lang="ts">
	/**
	 * Inherited Attributes Panel (TriliumNext-style)
	 *
	 * Displays attributes inherited from parent notes:
	 * - Shows source note for each inherited attribute
	 * - Labels and Relations inherited via is_inheritable flag
	 * - Navigation to source note
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { fade } from 'svelte/transition';
	import { goto } from '$app/navigation';
	import {
		getPageAttributes,
		type PageAttribute,
		type PageWithBranch
	} from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let notebookId: string;
	export let sectionId: string;
	export let page: PageWithBranch | null = null;

	// State
	let inheritedAttributes: Array<PageAttribute & { sourceNote?: { id: string; title: string } }> = [];
	let loading = true;

	// Filter inherited attributes
	$: inheritedLabels = inheritedAttributes.filter((a) => a.type === 'label');
	$: inheritedRelations = inheritedAttributes.filter((a) => a.type === 'relation');

	const loadAttributes = async () => {
		loading = true;
		try {
			const attrs = await getPageAttributes(localStorage.token, pageId);

			// Filter only inheritable attributes
			// In a real implementation, we'd fetch from ancestors
			// For now, simulate by checking is_inheritable flag
			inheritedAttributes = attrs
				.filter((a) => a.is_inheritable)
				.map((a) => ({
					...a,
					sourceNote: {
						id: 'parent-note-id', // Would be populated by backend
						title: 'Parent Note' // Would be populated by backend
					}
				}));
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			loading = false;
		}
	};

	const navigateToSource = (noteId: string) => {
		// Navigate to source note
		goto(`/trilium/${notebookId}/${sectionId}/${noteId}`);
	};

	onMount(() => {
		loadAttributes();
	});
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center gap-2">
		<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
		</svg>
		<span class="font-medium text-sm">{$i18n.t('Inherited Attributes')}</span>
		<span class="text-xs text-gray-400">({inheritedLabels.length + inheritedRelations.length})</span>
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
			<div class="p-4 space-y-4">
				<!-- Info box -->
				<div class="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-3">
					<div class="flex items-start gap-2">
						<svg class="size-4 text-blue-500 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
						</svg>
						<p class="text-xs text-blue-700 dark:text-blue-300">
							{$i18n.t('Inherited attributes come from parent notes. They cannot be edited here - go to the source note to modify them.')}
						</p>
					</div>
				</div>

				<!-- Inherited Labels -->
				{#if inheritedLabels.length > 0}
					<div class="space-y-2">
						<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
							{$i18n.t('Inherited Labels')} ({inheritedLabels.length})
						</div>

						{#each inheritedLabels as attr (attr.id)}
							<div
								class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 space-y-2"
								transition:fade={{ duration: 150 }}
							>
								<div class="flex items-center gap-2">
									<span class="text-blue-500 font-medium">#</span>
									<span class="font-medium text-sm text-gray-800 dark:text-gray-200">{attr.name}</span>
									{#if attr.value}
										<span class="text-gray-400">=</span>
										<span class="text-sm text-gray-600 dark:text-gray-400">{attr.value}</span>
									{/if}
								</div>

								{#if attr.sourceNote}
									<div class="flex items-center gap-2 text-xs">
										<span class="text-gray-400">{$i18n.t('from')}</span>
										<button
											class="flex items-center gap-1 text-blue-500 hover:text-blue-600 hover:underline"
											on:click={() => navigateToSource(attr.sourceNote?.id || '')}
										>
											<svg class="size-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
												<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
											</svg>
											{attr.sourceNote.title}
										</button>
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}

				<!-- Inherited Relations -->
				{#if inheritedRelations.length > 0}
					<div class="space-y-2">
						<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
							{$i18n.t('Inherited Relations')} ({inheritedRelations.length})
						</div>

						{#each inheritedRelations as attr (attr.id)}
							<div
								class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 space-y-2"
								transition:fade={{ duration: 150 }}
							>
								<div class="flex items-center gap-2">
									<span class="text-purple-500 font-medium">~</span>
									<span class="font-medium text-sm text-gray-800 dark:text-gray-200">{attr.name}</span>
									{#if attr.value}
										<span class="text-gray-400">→</span>
										<span class="text-sm text-purple-600 dark:text-purple-400">{attr.value}</span>
									{/if}
								</div>

								{#if attr.sourceNote}
									<div class="flex items-center gap-2 text-xs">
										<span class="text-gray-400">{$i18n.t('from')}</span>
										<button
											class="flex items-center gap-1 text-blue-500 hover:text-blue-600 hover:underline"
											on:click={() => navigateToSource(attr.sourceNote?.id || '')}
										>
											<svg class="size-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
												<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
											</svg>
											{attr.sourceNote.title}
										</button>
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}

				<!-- Empty state -->
				{#if inheritedLabels.length === 0 && inheritedRelations.length === 0}
					<div class="text-center py-8 text-gray-500">
						<svg class="size-10 mx-auto mb-2 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
						</svg>
						<p class="text-sm">{$i18n.t('No inherited attributes')}</p>
						<p class="text-xs text-gray-400 mt-1">
							{$i18n.t('Attributes marked as "inheritable" on parent notes will appear here')}
						</p>
					</div>
				{/if}

				<!-- Inheritance explanation -->
				<div class="border-t border-gray-100 dark:border-gray-800 pt-4">
					<div class="text-xs text-gray-500 dark:text-gray-400 space-y-2">
						<div class="flex items-start gap-2">
							<svg class="size-4 text-blue-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
							</svg>
							<span><strong>#label</strong> - {$i18n.t('Simple key-value metadata')}</span>
						</div>
						<div class="flex items-start gap-2">
							<svg class="size-4 text-purple-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
							</svg>
							<span><strong>~relation</strong> - {$i18n.t('Link to another note')}</span>
						</div>
					</div>
				</div>
			</div>
		{/if}
	</div>
</div>
