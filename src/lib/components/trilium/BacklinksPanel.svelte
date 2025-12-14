<script lang="ts">
	/**
	 * Backlinks Panel
	 *
	 * Shows pages that link to the current page (TriliumNext feature).
	 * Backlinks are bidirectional references - when Page A links to Page B,
	 * Page B's backlinks will show Page A.
	 *
	 * This helps with knowledge graph navigation and discovering related content.
	 */
	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	export let pageId: string;
	export let notebookId: string = '';
	export let sectionId: string = '';

	interface Backlink {
		page_id: string;
		title: string;
		icon?: string;
		snippet?: string;
		notebook_title?: string;
		section_title?: string;
		linked_text?: string;
		updated_at: number;
	}

	let loading = true;
	let backlinks: Backlink[] = [];
	let error: string | null = null;

	// For now, we'll simulate backlinks since the API might not exist yet
	// In production, this would call an API endpoint like /pages/{pageId}/backlinks
	async function loadBacklinks() {
		loading = true;
		error = null;

		try {
			// TODO: Replace with actual API call when backend supports it
			// const response = await getPageBacklinks(localStorage.token, pageId);
			// backlinks = response;

			// Simulated backlinks for demonstration
			await new Promise(resolve => setTimeout(resolve, 500));
			backlinks = [
				// Empty for now - will be populated when API is available
			];
		} catch (e) {
			error = `${e}`;
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadBacklinks();
	});

	$: if (pageId) {
		loadBacklinks();
	}

	function navigateToPage(backlink: Backlink) {
		// Navigate to the linking page
		if (notebookId && sectionId) {
			goto(`/trilium/${notebookId}/${sectionId}/${backlink.page_id}`);
		}
	}

	function formatDate(timestamp: number): string {
		return new Date(timestamp * 1000).toLocaleDateString();
	}
</script>

<div class="backlinks-panel h-full flex flex-col">
	<!-- Header -->
	<div class="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2">
			<svg class="size-5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
			</svg>
			<h3 class="font-semibold text-gray-900 dark:text-white">
				{$i18n.t('Backlinks')}
			</h3>
			{#if backlinks.length > 0}
				<span class="text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-600 px-2 py-0.5 rounded-full">
					{backlinks.length}
				</span>
			{/if}
		</div>
		<p class="text-xs text-gray-500 mt-1">
			{$i18n.t('Pages that link to this note')}
		</p>
	</div>

	<!-- Content -->
	<div class="flex-1 overflow-y-auto">
		{#if loading}
			<div class="flex justify-center items-center py-8">
				<Spinner className="size-5" />
			</div>
		{:else if error}
			<div class="p-4 text-center">
				<div class="text-red-500 text-sm">{error}</div>
				<button
					class="mt-2 text-sm text-blue-500 hover:underline"
					on:click={loadBacklinks}
				>
					{$i18n.t('Retry')}
				</button>
			</div>
		{:else if backlinks.length === 0}
			<div class="p-6 text-center">
				<div class="w-16 h-16 mx-auto mb-4 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center">
					<svg class="size-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
							d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
					</svg>
				</div>
				<h4 class="text-gray-900 dark:text-white font-medium mb-1">
					{$i18n.t('No backlinks yet')}
				</h4>
				<p class="text-sm text-gray-500 max-w-xs mx-auto">
					{$i18n.t('When other pages link to this note, they will appear here. Use [[Page Name]] syntax to create links.')}
				</p>
			</div>
		{:else}
			<div class="divide-y divide-gray-100 dark:divide-gray-800">
				{#each backlinks as backlink (backlink.page_id)}
					<button
						class="w-full p-4 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition text-left"
						on:click={() => navigateToPage(backlink)}
					>
						<div class="flex items-start gap-3">
							<!-- Icon -->
							<div class="flex-shrink-0 w-8 h-8 bg-gray-100 dark:bg-gray-800 rounded-lg flex items-center justify-center">
								{#if backlink.icon}
									<span class="text-lg">{backlink.icon}</span>
								{:else}
									<svg class="size-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
											d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
									</svg>
								{/if}
							</div>

							<!-- Content -->
							<div class="flex-1 min-w-0">
								<h4 class="font-medium text-gray-900 dark:text-white truncate">
									{backlink.title}
								</h4>

								{#if backlink.notebook_title || backlink.section_title}
									<p class="text-xs text-gray-500 mt-0.5">
										{backlink.notebook_title || ''}{backlink.notebook_title && backlink.section_title ? ' / ' : ''}{backlink.section_title || ''}
									</p>
								{/if}

								{#if backlink.snippet}
									<p class="text-sm text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
										{backlink.snippet}
									</p>
								{/if}

								{#if backlink.linked_text}
									<div class="mt-2 text-xs bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 px-2 py-1 rounded inline-block">
										"{backlink.linked_text}"
									</div>
								{/if}
							</div>

							<!-- Arrow -->
							<svg class="size-5 text-gray-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
							</svg>
						</div>
					</button>
				{/each}
			</div>
		{/if}
	</div>

	<!-- Info Footer -->
	<div class="px-4 py-3 border-t border-gray-100 dark:border-gray-800 bg-gray-50 dark:bg-gray-900/50">
		<div class="flex items-start gap-2 text-xs text-gray-500">
			<svg class="size-4 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
			</svg>
			<div>
				<strong>{$i18n.t('What are backlinks?')}</strong>
				<p class="mt-0.5">
					{$i18n.t('Backlinks show all pages that reference this note, creating a bidirectional link graph for easy navigation.')}
				</p>
			</div>
		</div>
	</div>
</div>

<style>
	.line-clamp-2 {
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}
</style>
