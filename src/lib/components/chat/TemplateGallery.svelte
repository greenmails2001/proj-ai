<script lang="ts">
	/**
	 * HbcAI Template Gallery
	 *
	 * Modal component showing all 120+ query templates organized by category
	 * Allows users to browse, search, preview, and use templates
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import Modal from '$lib/components/common/Modal.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import {
		hbcaiCommands,
		filterCommands,
		commandsByCategory,
		addToRecent,
		selectedProject,
		buildQuery
	} from '$lib/stores/hbcai-commands';
	import { CATEGORY_INFO } from '$lib/types/hbcai-commands';
	import type { HbcAICommand, CommandCategory } from '$lib/types/hbcai-commands';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	export let show = false;

	// Search and filter state
	let searchQuery = '';
	let activeCategory: CommandCategory | 'all' = 'all';

	// Preview state
	let previewTemplate: HbcAICommand | null = null;
	let showPreview = false;

	// Filtered templates
	$: filteredTemplates = (() => {
		let templates = $hbcaiCommands;

		// Filter by category
		if (activeCategory !== 'all') {
			templates = templates.filter((t) => t.category === activeCategory);
		}

		// Filter by search query
		if (searchQuery) {
			templates = filterCommands(templates, searchQuery);
		}

		return templates;
	})();

	// Category list with counts
	$: categoryList = Object.entries(CATEGORY_INFO).map(([id, info]) => ({
		...info,
		count: $commandsByCategory[id as CommandCategory]?.length || 0
	}));

	// Handle template selection
	function handleSelect(template: HbcAICommand) {
		addToRecent(template.id);

		// Build query with project context
		let query = template.queryTemplate || template.descriptionVi || template.description;
		if ($selectedProject) {
			query = buildQuery(query, {}, $selectedProject.name);
		}

		dispatch('select', {
			template,
			query,
			tool: template.tool,
			projectId: $selectedProject?.id
		});

		show = false;
	}

	// Handle template preview
	function handlePreview(template: HbcAICommand, event: MouseEvent) {
		event.stopPropagation();
		previewTemplate = template;
		showPreview = true;
	}

	// Close preview
	function closePreview() {
		previewTemplate = null;
		showPreview = false;
	}

	// Use template from preview
	function useFromPreview() {
		if (previewTemplate) {
			handleSelect(previewTemplate);
			closePreview();
		}
	}

	// Close modal
	function handleClose() {
		show = false;
		searchQuery = '';
		activeCategory = 'all';
		closePreview();
	}
</script>

<Modal bind:show size="lg" on:close={handleClose}>
	<div class="flex flex-col h-[80vh] max-h-[700px]">
		<!-- Header -->
		<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
			<div class="flex items-center gap-3">
				<span class="text-2xl">📋</span>
				<div>
					<h2 class="text-lg font-semibold text-gray-900 dark:text-white">
						Template Gallery
					</h2>
					<p class="text-sm text-gray-500 dark:text-gray-400">
						{filteredTemplates.length} templates • 13 categories
					</p>
				</div>
			</div>

			<!-- Search -->
			<div class="relative w-64">
				<input
					type="text"
					bind:value={searchQuery}
					placeholder="Tìm template..."
					class="w-full px-4 py-2 pl-10 text-sm border border-gray-300 dark:border-gray-600 rounded-lg
						bg-white dark:bg-gray-800 text-gray-900 dark:text-white
						focus:ring-2 focus:ring-blue-500 focus:border-transparent"
				/>
				<span class="absolute left-3 top-2.5 text-gray-400">🔍</span>
			</div>
		</div>

		<!-- Category tabs -->
		<div class="flex overflow-x-auto scrollbar-none border-b border-gray-200 dark:border-gray-700 px-4">
			<button
				type="button"
				class="px-3 py-2 text-sm whitespace-nowrap border-b-2 transition-colors
					{activeCategory === 'all'
					? 'border-blue-500 text-blue-600 dark:text-blue-400'
					: 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
				on:click={() => (activeCategory = 'all')}
			>
				📋 All ({$hbcaiCommands.length})
			</button>
			{#each categoryList as cat}
				<button
					type="button"
					class="px-3 py-2 text-sm whitespace-nowrap border-b-2 transition-colors
						{activeCategory === cat.id
						? 'border-blue-500 text-blue-600 dark:text-blue-400'
						: 'border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
					on:click={() => (activeCategory = cat.id)}
				>
					{cat.icon} {cat.nameVi} ({cat.count})
				</button>
			{/each}
		</div>

		<!-- Project context banner -->
		{#if $selectedProject}
			<div class="px-4 py-2 bg-blue-50 dark:bg-blue-900/20 border-b border-blue-100 dark:border-blue-800">
				<div class="flex items-center gap-2 text-sm text-blue-700 dark:text-blue-300">
					<span>🏗️</span>
					<span>Dự án: <strong>{$selectedProject.name}</strong></span>
					<button
						type="button"
						class="ml-auto text-xs hover:underline"
						on:click={() => selectedProject.set(null)}
					>
						Đổi dự án
					</button>
				</div>
			</div>
		{/if}

		<!-- Template grid -->
		<div class="flex-1 overflow-y-auto p-4">
			{#if filteredTemplates.length > 0}
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
					{#each filteredTemplates as template}
						<button
							type="button"
							class="text-left p-4 rounded-xl border border-gray-200 dark:border-gray-700
								bg-white dark:bg-gray-800 hover:border-blue-500 dark:hover:border-blue-400
								hover:shadow-md transition-all duration-200 group"
							on:click={() => handleSelect(template)}
						>
							<!-- Header -->
							<div class="flex items-start justify-between mb-2">
								<div class="flex items-center gap-2">
									<span class="text-xl">{template.icon}</span>
									<span class="font-mono text-sm text-blue-600 dark:text-blue-400">
										{template.command}
									</span>
								</div>
								{#if template.isPopular}
									<span class="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400 px-1.5 py-0.5 rounded">
										⭐ Popular
									</span>
								{/if}
							</div>

							<!-- Name -->
							<h3 class="font-medium text-gray-900 dark:text-white mb-1">
								{template.nameVi}
							</h3>

							<!-- Description -->
							<p class="text-sm text-gray-500 dark:text-gray-400 mb-3 line-clamp-2">
								{template.descriptionVi}
							</p>

							<!-- Footer -->
							<div class="flex items-center justify-between">
								<span class="text-xs text-gray-400 dark:text-gray-500 font-mono">
									{template.tool}
								</span>
								<div class="flex items-center gap-2">
									<button
										type="button"
										class="text-xs text-gray-400 hover:text-blue-500 opacity-0 group-hover:opacity-100 transition-opacity"
										on:click={(e) => handlePreview(template, e)}
									>
										👁️ Xem
									</button>
									<span class="text-xs text-blue-500 dark:text-blue-400 opacity-0 group-hover:opacity-100 transition-opacity">
										Sử dụng →
									</span>
								</div>
							</div>
						</button>
					{/each}
				</div>
			{:else}
				<div class="flex flex-col items-center justify-center h-full text-gray-500 dark:text-gray-400">
					<span class="text-4xl mb-4">🔍</span>
					<p>Không tìm thấy template phù hợp</p>
					<p class="text-sm">Thử tìm kiếm với từ khóa khác</p>
				</div>
			{/if}
		</div>

		<!-- Footer -->
		<div class="flex items-center justify-between p-4 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
			<div class="text-sm text-gray-500 dark:text-gray-400">
				💡 Tip: Gõ <kbd class="px-1.5 py-0.5 bg-gray-200 dark:bg-gray-700 rounded text-xs">/</kbd> trong chat để xem danh sách nhanh
			</div>
			<button
				type="button"
				class="px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition-colors"
				on:click={handleClose}
			>
				Đóng
			</button>
		</div>
	</div>
</Modal>

<!-- Template Preview Panel -->
{#if showPreview && previewTemplate}
	<div
		class="fixed inset-0 z-[60] flex items-center justify-center bg-black/50 backdrop-blur-sm"
		on:click={closePreview}
		on:keydown={(e) => e.key === 'Escape' && closePreview()}
		role="dialog"
		aria-modal="true"
		tabindex="-1"
	>
		<div
			class="bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-2xl w-full mx-4 overflow-hidden"
			on:click|stopPropagation
			on:keydown|stopPropagation
		>
			<!-- Preview Header -->
			<div class="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700">
				<div class="flex items-center gap-3">
					<span class="text-3xl">{previewTemplate.icon}</span>
					<div>
						<h3 class="text-xl font-semibold text-gray-900 dark:text-white">
							{previewTemplate.nameVi}
						</h3>
						<p class="text-sm text-gray-500 dark:text-gray-400 font-mono">
							{previewTemplate.command}
						</p>
					</div>
				</div>
				<button
					type="button"
					class="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
					on:click={closePreview}
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Preview Content -->
			<div class="p-6 space-y-4">
				<!-- Description -->
				<div>
					<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Mô tả</h4>
					<p class="text-gray-600 dark:text-gray-400">
						{previewTemplate.descriptionVi || previewTemplate.description}
					</p>
				</div>

				<!-- Query Preview -->
				<div>
					<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Câu truy vấn mẫu</h4>
					<div class="bg-gray-100 dark:bg-gray-800 rounded-lg p-4 font-mono text-sm text-gray-800 dark:text-gray-200">
						{previewTemplate.queryTemplate || previewTemplate.descriptionVi || previewTemplate.description}
					</div>
				</div>

				<!-- Metadata -->
				<div class="grid grid-cols-2 gap-4">
					<div>
						<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Category</h4>
						<span class="inline-flex items-center gap-1 text-sm text-gray-600 dark:text-gray-400">
							{CATEGORY_INFO[previewTemplate.category]?.icon}
							{CATEGORY_INFO[previewTemplate.category]?.nameVi}
						</span>
					</div>
					<div>
						<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Tool</h4>
						<span class="text-sm font-mono text-blue-600 dark:text-blue-400">
							{previewTemplate.tool}
						</span>
					</div>
				</div>

				<!-- Keywords -->
				{#if previewTemplate.keywords && previewTemplate.keywords.length > 0}
					<div>
						<h4 class="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Từ khóa</h4>
						<div class="flex flex-wrap gap-2">
							{#each previewTemplate.keywords as keyword}
								<span class="px-2 py-1 text-xs bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 rounded">
									{keyword}
								</span>
							{/each}
						</div>
					</div>
				{/if}
			</div>

			<!-- Preview Footer -->
			<div class="flex items-center justify-end gap-3 p-6 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
				<button
					type="button"
					class="px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition-colors"
					on:click={closePreview}
				>
					Đóng
				</button>
				<button
					type="button"
					class="px-4 py-2 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
					on:click={useFromPreview}
				>
					Sử dụng Template
				</button>
			</div>
		</div>
	</div>
{/if}
