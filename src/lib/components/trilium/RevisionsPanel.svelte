<script lang="ts">
	/**
	 * Revisions Panel
	 *
	 * Version history viewer with:
	 * - List of all revisions
	 * - Preview selected revision
	 * - Restore functionality
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	import {
		getPageRevisions,
		restoreRevision,
		type PageRevision
	} from '$lib/apis/trilium';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;

	// State
	let revisions: PageRevision[] = [];
	let loading = false;
	let selectedRevision: PageRevision | null = null;
	let showPreview = false;
	let restoring = false;

	const loadRevisions = async () => {
		loading = true;
		try {
			revisions = await getPageRevisions(localStorage.token, pageId);
		} catch (error) {
			toast.error($i18n.t('Failed to load revisions'));
		} finally {
			loading = false;
		}
	};

	const handleRestore = async (revision: PageRevision) => {
		if (!confirm($i18n.t('Restore this version? Current content will be saved as a new revision.'))) {
			return;
		}

		restoring = true;
		try {
			await restoreRevision(localStorage.token, pageId, revision.id);
			toast.success($i18n.t('Version restored'));
			await loadRevisions();
			dispatch('restored');
		} catch (error) {
			toast.error($i18n.t('Failed to restore: {{error}}', { error: `${error}` }));
		} finally {
			restoring = false;
		}
	};

	const formatDate = (timestamp: number) => {
		const date = new Date(timestamp * 1000);
		const now = new Date();
		const diff = now.getTime() - date.getTime();

		// Less than 1 hour
		if (diff < 3600000) {
			const minutes = Math.floor(diff / 60000);
			return minutes <= 1 ? $i18n.t('Just now') : $i18n.t('{{n}} minutes ago', { n: minutes });
		}

		// Less than 24 hours
		if (diff < 86400000) {
			const hours = Math.floor(diff / 3600000);
			return hours === 1 ? $i18n.t('1 hour ago') : $i18n.t('{{n}} hours ago', { n: hours });
		}

		// Less than 7 days
		if (diff < 604800000) {
			const days = Math.floor(diff / 86400000);
			return days === 1 ? $i18n.t('Yesterday') : $i18n.t('{{n}} days ago', { n: days });
		}

		// Full date
		return date.toLocaleDateString(undefined, {
			year: 'numeric',
			month: 'short',
			day: 'numeric',
			hour: '2-digit',
			minute: '2-digit'
		});
	};

	const getRevisionSize = (revision: PageRevision): string => {
		const html = revision.content_html || '';
		const bytes = new Blob([html]).size;
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
	};

	onMount(() => {
		loadRevisions();
	});
</script>

<div class="h-full flex flex-col">
	<!-- Header -->
	<div class="flex items-center justify-between p-3 border-b border-gray-200 dark:border-gray-700">
		<h3 class="font-semibold flex items-center gap-2">
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
			</svg>
			{$i18n.t('Version History')}
		</h3>
		<button
			class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition text-gray-400"
			on:click={loadRevisions}
			disabled={loading}
		>
			<svg class="w-4 h-4 {loading ? 'animate-spin' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
			</svg>
		</button>
	</div>

	{#if loading}
		<div class="flex-1 flex justify-center items-center">
			<Spinner className="size-5" />
		</div>
	{:else}
		<div class="flex-1 overflow-y-auto">
			{#if revisions.length > 0}
				<div class="p-2 space-y-1">
					{#each revisions as revision, index (revision.id)}
						{@const isFirst = index === 0}
						<div
							class="relative pl-6 pb-4 {!isFirst ? 'border-l-2 border-gray-200 dark:border-gray-700 ml-2' : ''}"
						>
							<!-- Timeline dot -->
							<div
								class="absolute left-0 top-0 w-4 h-4 rounded-full border-2
									{isFirst ? 'bg-blue-500 border-blue-500' : 'bg-white dark:bg-gray-900 border-gray-300 dark:border-gray-600'}"
								style="transform: translateX(-50%);"
							/>

							<!-- Revision card -->
							<div
								class="p-3 rounded-lg transition cursor-pointer
									{selectedRevision?.id === revision.id
										? 'bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800'
										: 'bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700'}"
								on:click={() => {
									selectedRevision = selectedRevision?.id === revision.id ? null : revision;
								}}
								on:keydown={(e) => e.key === 'Enter' && (selectedRevision = revision)}
								role="button"
								tabindex="0"
							>
								<div class="flex items-start justify-between">
									<div>
										<div class="font-medium text-sm flex items-center gap-2">
											v{revision.revision_num}
											{#if isFirst}
												<span class="px-1.5 py-0.5 text-xs bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 rounded">
													{$i18n.t('Current')}
												</span>
											{/if}
										</div>
										<div class="text-xs text-gray-500 mt-0.5">
											{formatDate(revision.created_at)}
										</div>
									</div>
									<div class="text-xs text-gray-400">
										{getRevisionSize(revision)}
									</div>
								</div>

								{#if revision.title}
									<div class="text-xs text-gray-500 mt-2 italic truncate">
										"{revision.title}"
									</div>
								{/if}

								<!-- Actions (shown when selected) -->
								{#if selectedRevision?.id === revision.id}
									<div class="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700 flex gap-2">
										<button
											class="flex-1 px-3 py-1.5 text-xs bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 rounded-lg transition"
											on:click|stopPropagation={() => { showPreview = true; }}
										>
											👁️ {$i18n.t('Preview')}
										</button>
										{#if !isFirst}
											<button
												class="flex-1 px-3 py-1.5 text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-600 hover:bg-blue-200 dark:hover:bg-blue-900/50 rounded-lg transition flex items-center justify-center gap-1"
												on:click|stopPropagation={() => handleRestore(revision)}
												disabled={restoring}
											>
												{#if restoring}
													<Spinner className="size-3" />
												{/if}
												↩️ {$i18n.t('Restore')}
											</button>
										{/if}
									</div>
								{/if}
							</div>
						</div>
					{/each}
				</div>
			{:else}
				<div class="text-center py-8 text-gray-400 text-sm">
					<div class="text-2xl mb-2">📜</div>
					<div>{$i18n.t('No revisions yet')}</div>
					<div class="text-xs mt-1">{$i18n.t('Revisions are created automatically when you save')}</div>
				</div>
			{/if}
		</div>
	{/if}

	<!-- Footer with info -->
	<div class="p-3 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-400">
		<div class="flex items-center justify-between">
			<span>{revisions.length} {$i18n.t('versions')}</span>
			{#if revisions.length > 0}
				<span>
					{$i18n.t('First')}: {formatDate(revisions[revisions.length - 1]?.created_at)}
				</span>
			{/if}
		</div>
	</div>
</div>

<!-- Preview Modal -->
{#if showPreview && selectedRevision}
	<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
		<div class="bg-white dark:bg-gray-900 rounded-2xl w-[800px] max-h-[80vh] flex flex-col shadow-xl">
			<!-- Modal Header -->
			<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
				<div>
					<h3 class="font-semibold">{$i18n.t('Preview Version')} v{selectedRevision.revision_num}</h3>
					<div class="text-xs text-gray-500 mt-0.5">
						{selectedRevision.title} • {formatDate(selectedRevision.created_at)}
					</div>
				</div>
				<button
					class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
					on:click={() => { showPreview = false; }}
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Modal Content -->
			<div class="flex-1 overflow-y-auto p-6">
				<div class="prose prose-sm dark:prose-invert max-w-none">
					{@html selectedRevision.content_html || '<p class="text-gray-400 italic">No content</p>'}
				</div>
			</div>

			<!-- Modal Footer -->
			<div class="flex items-center justify-end gap-2 p-4 border-t border-gray-200 dark:border-gray-700">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
					on:click={() => { showPreview = false; }}
				>
					{$i18n.t('Close')}
				</button>
				{#if revisions.indexOf(selectedRevision) !== 0}
					<button
						class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-2"
						on:click={() => { handleRestore(selectedRevision); showPreview = false; }}
						disabled={restoring}
					>
						{#if restoring}
							<Spinner className="size-4" />
						{/if}
						↩️ {$i18n.t('Restore this version')}
					</button>
				{/if}
			</div>
		</div>
	</div>
{/if}
