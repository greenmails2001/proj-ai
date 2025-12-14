<script lang="ts">
	/**
	 * Attributes Panel
	 *
	 * Manage page attributes (labels and relations):
	 * - Labels: key-value pairs attached to a page
	 * - Relations: links between pages
	 *
	 * Attributes can be inheritable (passed to child pages).
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	import {
		getPageAttributes,
		createAttribute,
		deleteAttribute,
		searchPages,
		type PageAttribute,
		type SearchResult
	} from '$lib/apis/trilium';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import Plus from '$lib/components/icons/Plus.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;

	// State
	let attributes: PageAttribute[] = [];
	let loading = false;
	let showAddForm = false;
	let newAttrType: 'label' | 'relation' = 'label';
	let newAttrName = '';
	let newAttrValue = '';
	let newAttrInheritable = false;
	let adding = false;

	// For relation search
	let relationSearchQuery = '';
	let relationSearchResults: SearchResult[] = [];
	let searchingRelations = false;
	let selectedRelationPageId: string | null = null;

	$: labels = attributes.filter(a => a.type === 'label');
	$: relations = attributes.filter(a => a.type === 'relation');

	const loadAttributes = async () => {
		loading = true;
		try {
			attributes = await getPageAttributes(localStorage.token, pageId);
		} catch (error) {
			toast.error($i18n.t('Failed to load attributes'));
		} finally {
			loading = false;
		}
	};

	const handleAdd = async () => {
		if (!newAttrName.trim()) {
			toast.error($i18n.t('Attribute name is required'));
			return;
		}

		if (newAttrType === 'relation' && !selectedRelationPageId) {
			toast.error($i18n.t('Please select a target page for the relation'));
			return;
		}

		adding = true;
		try {
			await createAttribute(localStorage.token, {
				page_id: pageId,
				type: newAttrType,
				name: newAttrName.trim(),
				value: newAttrType === 'relation' ? selectedRelationPageId! : newAttrValue.trim() || undefined,
				is_inheritable: newAttrInheritable
			});
			toast.success($i18n.t('Attribute added'));
			resetForm();
			await loadAttributes();
			dispatch('changed');
		} catch (error) {
			toast.error($i18n.t('Failed to add attribute: {{error}}', { error: `${error}` }));
		} finally {
			adding = false;
		}
	};

	const handleDelete = async (attr: PageAttribute) => {
		if (!confirm($i18n.t('Delete this attribute?'))) return;

		try {
			await deleteAttribute(localStorage.token, attr.id);
			toast.success($i18n.t('Attribute deleted'));
			await loadAttributes();
			dispatch('changed');
		} catch (error) {
			toast.error($i18n.t('Failed to delete: {{error}}', { error: `${error}` }));
		}
	};

	const searchRelationPages = async () => {
		if (!relationSearchQuery.trim()) {
			relationSearchResults = [];
			return;
		}

		searchingRelations = true;
		try {
			relationSearchResults = await searchPages(localStorage.token, {
				query: relationSearchQuery,
				limit: 10
			});
		} catch (error) {
			relationSearchResults = [];
		} finally {
			searchingRelations = false;
		}
	};

	// Debounced relation search
	let searchTimeout: ReturnType<typeof setTimeout>;
	$: {
		if (searchTimeout) clearTimeout(searchTimeout);
		if (newAttrType === 'relation') {
			searchTimeout = setTimeout(searchRelationPages, 300);
		}
		relationSearchQuery;
	}

	const resetForm = () => {
		showAddForm = false;
		newAttrType = 'label';
		newAttrName = '';
		newAttrValue = '';
		newAttrInheritable = false;
		relationSearchQuery = '';
		relationSearchResults = [];
		selectedRelationPageId = null;
	};

	onMount(() => {
		loadAttributes();
	});
</script>

<div class="h-full flex flex-col">
	<!-- Header -->
	<div class="flex items-center justify-between p-3 border-b border-gray-200 dark:border-gray-700">
		<h3 class="font-semibold">{$i18n.t('Attributes')}</h3>
		<Tooltip content={$i18n.t('Add Attribute')}>
			<button
				class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
				on:click={() => { showAddForm = !showAddForm; }}
			>
				<Plus className="size-4" />
			</button>
		</Tooltip>
	</div>

	{#if loading}
		<div class="flex-1 flex justify-center items-center">
			<Spinner className="size-5" />
		</div>
	{:else}
		<div class="flex-1 overflow-y-auto p-3">
			<!-- Add Attribute Form -->
			{#if showAddForm}
				<div class="mb-4 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
					<div class="text-sm font-medium mb-2">{$i18n.t('Add Attribute')}</div>

					<!-- Type Selection -->
					<div class="flex gap-2 mb-3">
						<button
							class="flex-1 px-3 py-1.5 rounded-lg text-sm transition
								{newAttrType === 'label' ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600' : 'bg-gray-100 dark:bg-gray-700'}"
							on:click={() => { newAttrType = 'label'; }}
						>
							🏷️ {$i18n.t('Label')}
						</button>
						<button
							class="flex-1 px-3 py-1.5 rounded-lg text-sm transition
								{newAttrType === 'relation' ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-600' : 'bg-gray-100 dark:bg-gray-700'}"
							on:click={() => { newAttrType = 'relation'; }}
						>
							🔗 {$i18n.t('Relation')}
						</button>
					</div>

					<!-- Name -->
					<input
						type="text"
						class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-transparent text-sm mb-2"
						placeholder={$i18n.t('Attribute name')}
						bind:value={newAttrName}
					/>

					<!-- Value (for labels) or Page Search (for relations) -->
					{#if newAttrType === 'label'}
						<input
							type="text"
							class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-transparent text-sm mb-2"
							placeholder={$i18n.t('Value (optional)')}
							bind:value={newAttrValue}
						/>
					{:else}
						<!-- Relation page search -->
						<div class="mb-2">
							<input
								type="text"
								class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-transparent text-sm"
								placeholder={$i18n.t('Search for target page...')}
								bind:value={relationSearchQuery}
							/>
							{#if relationSearchResults.length > 0}
								<div class="mt-1 border border-gray-200 dark:border-gray-700 rounded-lg max-h-32 overflow-y-auto">
									{#each relationSearchResults as result (result.page_id)}
										<button
											class="w-full text-left px-3 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-700 transition
												{selectedRelationPageId === result.page_id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}"
											on:click={() => { selectedRelationPageId = result.page_id; relationSearchQuery = result.title; }}
										>
											<div class="font-medium truncate">{result.title}</div>
											<div class="text-xs text-gray-400 truncate">{result.notebook_title} / {result.section_title}</div>
										</button>
									{/each}
								</div>
							{/if}
						</div>
					{/if}

					<!-- Inheritable checkbox -->
					<label class="flex items-center gap-2 text-sm mb-3">
						<input
							type="checkbox"
							bind:checked={newAttrInheritable}
							class="rounded border-gray-300"
						/>
						<span>{$i18n.t('Inheritable (passed to child pages)')}</span>
					</label>

					<!-- Actions -->
					<div class="flex gap-2">
						<button
							class="flex-1 px-3 py-1.5 text-sm text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
							on:click={resetForm}
						>
							{$i18n.t('Cancel')}
						</button>
						<button
							class="flex-1 px-3 py-1.5 text-sm bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition disabled:opacity-50 flex items-center justify-center gap-1"
							on:click={handleAdd}
							disabled={adding}
						>
							{#if adding}
								<Spinner className="size-3" />
							{/if}
							{$i18n.t('Add')}
						</button>
					</div>
				</div>
			{/if}

			<!-- Labels Section -->
			{#if labels.length > 0}
				<div class="mb-4">
					<div class="text-xs text-gray-500 font-medium mb-2 flex items-center gap-1">
						🏷️ {$i18n.t('Labels')}
						<span class="text-gray-400">({labels.length})</span>
					</div>
					<div class="space-y-1">
						{#each labels as attr (attr.id)}
							<div class="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded-lg group">
								<div class="flex-1 min-w-0">
									<div class="flex items-center gap-2">
										<span class="font-medium text-sm">{attr.name}</span>
										{#if attr.is_inheritable}
											<Tooltip content={$i18n.t('Inheritable')}>
												<span class="text-xs text-yellow-500">⬇️</span>
											</Tooltip>
										{/if}
									</div>
									{#if attr.value}
										<div class="text-xs text-gray-500 truncate">{attr.value}</div>
									{/if}
								</div>
								<button
									class="p-1 text-red-500 opacity-0 group-hover:opacity-100 hover:bg-red-100 dark:hover:bg-red-900/20 rounded transition"
									on:click={() => handleDelete(attr)}
								>
									<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
									</svg>
								</button>
							</div>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Relations Section -->
			{#if relations.length > 0}
				<div class="mb-4">
					<div class="text-xs text-gray-500 font-medium mb-2 flex items-center gap-1">
						🔗 {$i18n.t('Relations')}
						<span class="text-gray-400">({relations.length})</span>
					</div>
					<div class="space-y-1">
						{#each relations as attr (attr.id)}
							<div class="flex items-center justify-between p-2 bg-purple-50 dark:bg-purple-900/20 rounded-lg group">
								<div class="flex-1 min-w-0">
									<div class="flex items-center gap-2">
										<span class="font-medium text-sm text-purple-700 dark:text-purple-300">{attr.name}</span>
										{#if attr.is_inheritable}
											<Tooltip content={$i18n.t('Inheritable')}>
												<span class="text-xs text-yellow-500">⬇️</span>
											</Tooltip>
										{/if}
									</div>
									<div class="text-xs text-gray-500 truncate">→ {attr.value}</div>
								</div>
								<button
									class="p-1 text-red-500 opacity-0 group-hover:opacity-100 hover:bg-red-100 dark:hover:bg-red-900/20 rounded transition"
									on:click={() => handleDelete(attr)}
								>
									<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
									</svg>
								</button>
							</div>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Empty State -->
			{#if attributes.length === 0 && !showAddForm}
				<div class="text-center py-8 text-gray-400 text-sm">
					<div class="text-2xl mb-2">🏷️</div>
					<div>{$i18n.t('No attributes yet')}</div>
					<button
						class="mt-2 text-blue-500 hover:underline"
						on:click={() => { showAddForm = true; }}
					>
						{$i18n.t('Add your first attribute')}
					</button>
				</div>
			{/if}
		</div>
	{/if}

	<!-- Footer with info -->
	<div class="p-3 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-400">
		<div class="flex items-center justify-between">
			<span>{attributes.length} {$i18n.t('attributes')}</span>
			<span>
				{labels.length} {$i18n.t('labels')} • {relations.length} {$i18n.t('relations')}
			</span>
		</div>
	</div>
</div>
