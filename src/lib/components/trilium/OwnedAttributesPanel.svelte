<script lang="ts">
	/**
	 * Owned Attributes Panel (TriliumNext-style)
	 *
	 * Displays and manages attributes directly owned by this note:
	 * - Labels (#iconClass, #cssClass, #hideInAutocomplete, etc.)
	 * - Relations (~template, ~renderNote, etc.)
	 * - Add/Edit/Delete attributes
	 * - Autocomplete for common attribute names
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { fade, slide } from 'svelte/transition';
	import {
		getPageAttributes,
		createAttribute,
		deleteAttribute,
		type PageAttribute,
		type PageWithBranch
	} from '$lib/apis/trilium';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let page: PageWithBranch | null = null;

	// State
	let attributes: PageAttribute[] = [];
	let loading = true;
	let saving = false;

	// New attribute form
	let showAddForm = false;
	let newAttrType: 'label' | 'relation' = 'label';
	let newAttrName = '';
	let newAttrValue = '';
	let newAttrInheritable = false;

	// Common attribute suggestions
	const labelSuggestions = [
		{ name: 'iconClass', desc: 'Custom icon class (e.g., bx bx-home)' },
		{ name: 'cssClass', desc: 'Custom CSS class for the note' },
		{ name: 'hideInAutocomplete', desc: 'Hide from autocomplete results' },
		{ name: 'readOnly', desc: 'Make note read-only' },
		{ name: 'archived', desc: 'Mark as archived' },
		{ name: 'excludeFromExport', desc: 'Exclude from export' },
		{ name: 'run', desc: 'Execute as script (frontendStartup, backendStartup)' },
		{ name: 'disableVersioning', desc: 'Disable revision history' },
		{ name: 'calendarRoot', desc: 'Root for calendar/journal' },
		{ name: 'sorted', desc: 'Auto-sort children (title, dateCreated)' },
		{ name: 'top', desc: 'Keep at top of list' },
		{ name: 'color', desc: 'Custom text color' },
		{ name: 'keyboardShortcut', desc: 'Keyboard shortcut to open note' }
	];

	const relationSuggestions = [
		{ name: 'template', desc: 'Template to use for new children' },
		{ name: 'renderNote', desc: 'Note to render instead of content' },
		{ name: 'widget', desc: 'Widget note to include' },
		{ name: 'shareCss', desc: 'CSS note to share' },
		{ name: 'shareJs', desc: 'JavaScript note to share' },
		{ name: 'imageLink', desc: 'Linked image note' },
		{ name: 'internalLink', desc: 'Internal link to another note' }
	];

	// Filter only owned attributes (not inherited)
	$: ownedLabels = attributes.filter((a) => a.type === 'label' && !a.is_inheritable);
	$: ownedRelations = attributes.filter((a) => a.type === 'relation' && !a.is_inheritable);
	$: suggestions = newAttrType === 'label' ? labelSuggestions : relationSuggestions;

	const loadAttributes = async () => {
		loading = true;
		try {
			attributes = await getPageAttributes(localStorage.token, pageId);
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			loading = false;
		}
	};

	const handleAddAttribute = async () => {
		if (!newAttrName.trim()) {
			toast.error($i18n.t('Attribute name is required'));
			return;
		}

		saving = true;
		try {
			const attr = await createAttribute(localStorage.token, {
				page_id: pageId,
				type: newAttrType,
				name: newAttrName.trim(),
				value: newAttrValue.trim() || undefined,
				is_inheritable: newAttrInheritable
			});
			attributes = [...attributes, attr];
			toast.success($i18n.t('Attribute added'));

			// Reset form
			newAttrName = '';
			newAttrValue = '';
			newAttrInheritable = false;
			showAddForm = false;
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	const handleDeleteAttribute = async (attrId: string) => {
		if (!confirm($i18n.t('Delete this attribute?'))) return;

		saving = true;
		try {
			await deleteAttribute(localStorage.token, attrId);
			attributes = attributes.filter((a) => a.id !== attrId);
			toast.success($i18n.t('Attribute deleted'));
		} catch (error) {
			toast.error(`${error}`);
		} finally {
			saving = false;
		}
	};

	const selectSuggestion = (name: string) => {
		newAttrName = name;
	};

	onMount(() => {
		loadAttributes();
	});
</script>

<div class="h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
		<div class="flex items-center gap-2">
			<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
			</svg>
			<span class="font-medium text-sm">{$i18n.t('Owned Attributes')}</span>
			<span class="text-xs text-gray-400">({ownedLabels.length + ownedRelations.length})</span>
		</div>

		<button
			class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition"
			on:click={() => (showAddForm = !showAddForm)}
			title={$i18n.t('Add attribute')}
		>
			<svg class="size-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
			</svg>
		</button>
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
				<!-- Add Attribute Form -->
				{#if showAddForm}
					<div class="bg-gray-50 dark:bg-gray-800 rounded-lg p-3 space-y-3" transition:slide={{ duration: 200 }}>
						<div class="text-xs font-medium text-gray-500 uppercase">{$i18n.t('New Attribute')}</div>

						<!-- Type selector -->
						<div class="flex gap-2">
							<button
								class="flex-1 px-3 py-1.5 rounded text-sm font-medium transition {newAttrType === 'label' ? 'bg-blue-500 text-white' : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'}"
								on:click={() => (newAttrType = 'label')}
							>
								# {$i18n.t('Label')}
							</button>
							<button
								class="flex-1 px-3 py-1.5 rounded text-sm font-medium transition {newAttrType === 'relation' ? 'bg-purple-500 text-white' : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300'}"
								on:click={() => (newAttrType = 'relation')}
							>
								~ {$i18n.t('Relation')}
							</button>
						</div>

						<!-- Name input -->
						<div>
							<input
								type="text"
								class="w-full px-3 py-2 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
								placeholder={$i18n.t('Attribute name')}
								bind:value={newAttrName}
							/>

							<!-- Suggestions -->
							{#if newAttrName.length === 0}
								<div class="mt-2 flex flex-wrap gap-1">
									{#each suggestions.slice(0, 5) as sug}
										<button
											class="px-2 py-0.5 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-xs transition"
											on:click={() => selectSuggestion(sug.name)}
											title={sug.desc}
										>
											{sug.name}
										</button>
									{/each}
								</div>
							{/if}
						</div>

						<!-- Value input -->
						<input
							type="text"
							class="w-full px-3 py-2 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
							placeholder={$i18n.t('Value (optional)')}
							bind:value={newAttrValue}
						/>

						<!-- Inheritable toggle -->
						<label class="flex items-center gap-2 text-sm">
							<input
								type="checkbox"
								class="rounded border-gray-300 text-blue-500 focus:ring-blue-500"
								bind:checked={newAttrInheritable}
							/>
							<span class="text-gray-600 dark:text-gray-400">{$i18n.t('Inheritable to children')}</span>
						</label>

						<!-- Actions -->
						<div class="flex gap-2">
							<button
								class="flex-1 px-3 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded text-sm font-medium transition disabled:opacity-50"
								on:click={handleAddAttribute}
								disabled={saving || !newAttrName.trim()}
							>
								{$i18n.t('Add')}
							</button>
							<button
								class="px-3 py-2 bg-gray-200 dark:bg-gray-700 hover:bg-gray-300 dark:hover:bg-gray-600 rounded text-sm transition"
								on:click={() => (showAddForm = false)}
							>
								{$i18n.t('Cancel')}
							</button>
						</div>
					</div>
				{/if}

				<!-- Labels Section -->
				{#if ownedLabels.length > 0}
					<div class="space-y-2">
						<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
							{$i18n.t('Labels')} ({ownedLabels.length})
						</div>

						{#each ownedLabels as attr (attr.id)}
							<div
								class="flex items-center gap-2 px-3 py-2 bg-blue-50 dark:bg-blue-900/20 rounded-lg group"
								transition:fade={{ duration: 150 }}
							>
								<span class="text-blue-500 font-medium">#</span>
								<span class="font-medium text-sm text-gray-800 dark:text-gray-200">{attr.name}</span>
								{#if attr.value}
									<span class="text-gray-400">=</span>
									<span class="text-sm text-gray-600 dark:text-gray-400 truncate">{attr.value}</span>
								{/if}
								<div class="flex-1"></div>
								<button
									class="p-1 hover:bg-blue-100 dark:hover:bg-blue-900/40 rounded opacity-0 group-hover:opacity-100 transition"
									on:click={() => handleDeleteAttribute(attr.id)}
									title={$i18n.t('Delete')}
								>
									<svg class="size-3.5 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
									</svg>
								</button>
							</div>
						{/each}
					</div>
				{/if}

				<!-- Relations Section -->
				{#if ownedRelations.length > 0}
					<div class="space-y-2">
						<div class="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase">
							{$i18n.t('Relations')} ({ownedRelations.length})
						</div>

						{#each ownedRelations as attr (attr.id)}
							<div
								class="flex items-center gap-2 px-3 py-2 bg-purple-50 dark:bg-purple-900/20 rounded-lg group"
								transition:fade={{ duration: 150 }}
							>
								<span class="text-purple-500 font-medium">~</span>
								<span class="font-medium text-sm text-gray-800 dark:text-gray-200">{attr.name}</span>
								{#if attr.value}
									<span class="text-gray-400">→</span>
									<span class="text-sm text-purple-600 dark:text-purple-400 truncate">{attr.value}</span>
								{/if}
								<div class="flex-1"></div>
								<button
									class="p-1 hover:bg-purple-100 dark:hover:bg-purple-900/40 rounded opacity-0 group-hover:opacity-100 transition"
									on:click={() => handleDeleteAttribute(attr.id)}
									title={$i18n.t('Delete')}
								>
									<svg class="size-3.5 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
									</svg>
								</button>
							</div>
						{/each}
					</div>
				{/if}

				<!-- Empty state -->
				{#if ownedLabels.length === 0 && ownedRelations.length === 0 && !showAddForm}
					<div class="text-center py-8 text-gray-500">
						<svg class="size-10 mx-auto mb-2 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
						</svg>
						<p class="text-sm">{$i18n.t('No owned attributes')}</p>
						<button
							class="mt-2 text-blue-500 hover:text-blue-600 text-sm"
							on:click={() => (showAddForm = true)}
						>
							{$i18n.t('Add your first attribute')}
						</button>
					</div>
				{/if}
			</div>
		{/if}
	</div>
</div>
