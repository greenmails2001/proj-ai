<script lang="ts">
	/**
	 * HbcAI Quick Actions Panel
	 *
	 * Shows popular commands and quick actions when chat is empty
	 * Provides fast access to common HbcAI operations
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import { popularCommands, recentCommands, hbcaiCommands, selectedProject, buildQuery, addToRecent } from '$lib/stores/hbcai-commands';
	import { CATEGORY_INFO } from '$lib/types/hbcai-commands';
	import type { HbcAICommand, CommandCategory } from '$lib/types/hbcai-commands';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Get recent commands as full objects
	$: recentCommandsList = $recentCommands
		.map((id) => $hbcaiCommands.find((c) => c.id === id))
		.filter((c): c is HbcAICommand => c !== undefined)
		.slice(0, 5);

	// Quick action categories with popular commands
	const quickCategories: { id: CommandCategory; featured: string[] }[] = [
		{
			id: 'budget',
			featured: ['boq-summary', 'evm', 'cost-variance']
		},
		{
			id: 'schedule',
			featured: ['gantt', 'milestones', 'critical-path']
		},
		{
			id: 'labor',
			featured: ['workforce-summary', 'productivity', 'labor-costs']
		},
		{
			id: 'projects',
			featured: ['project-status', 'project-kpis', 'project-risks']
		}
	];

	// Get featured commands for each category
	function getFeaturedCommands(categoryId: CommandCategory, featuredIds: string[]): HbcAICommand[] {
		return featuredIds
			.map((id) => $hbcaiCommands.find((c) => c.id === id))
			.filter((c): c is HbcAICommand => c !== undefined && c.category === categoryId)
			.slice(0, 3);
	}

	// Handle command selection
	function handleSelect(command: HbcAICommand) {
		addToRecent(command.id);

		let query = command.queryTemplate || command.descriptionVi || command.description;
		if ($selectedProject) {
			query = buildQuery(query, {}, $selectedProject.name);
		}

		dispatch('select', {
			command,
			query,
			tool: command.tool,
			projectId: $selectedProject?.id
		});
	}

	// Quick suggestion examples
	const suggestionExamples = [
		{
			icon: '📊',
			label: 'Phân tích EVM dự án',
			query: 'Phân tích EVM dự án với SPI, CPI, EAC'
		},
		{
			icon: '📅',
			label: 'Tiến độ tuần này',
			query: 'Báo cáo tiến độ các công việc đang thực hiện tuần này'
		},
		{
			icon: '👷',
			label: 'Nhân sự đang làm việc',
			query: 'Thống kê nhân sự đang làm việc theo công trình'
		},
		{
			icon: '💰',
			label: 'Chi phí phát sinh',
			query: 'Liệt kê các chi phí phát sinh tháng này'
		}
	];

	function handleSuggestionClick(suggestion: typeof suggestionExamples[0]) {
		let query = suggestion.query;
		if ($selectedProject) {
			query = `[Dự án: ${$selectedProject.name}] ${query}`;
		}
		dispatch('query', { query });
	}
</script>

<div class="w-full max-w-4xl mx-auto py-6 px-4">
	<!-- Welcome section -->
	<div class="text-center mb-8">
		<h2 class="text-2xl font-bold text-gray-900 dark:text-white mb-2">
			🏗️ HbcAI Enterprise Command Center
		</h2>
		<p class="text-gray-500 dark:text-gray-400">
			{#if $selectedProject}
				Dự án: <strong class="text-blue-600 dark:text-blue-400">{$selectedProject.name}</strong>
			{:else}
				Chọn dự án hoặc bắt đầu hỏi AI
			{/if}
		</p>
	</div>

	<!-- Quick suggestions -->
	<div class="mb-8">
		<h3 class="text-sm font-medium text-gray-500 dark:text-gray-400 mb-3">
			💡 Gợi ý nhanh
		</h3>
		<div class="grid grid-cols-2 md:grid-cols-4 gap-3">
			{#each suggestionExamples as suggestion}
				<button
					type="button"
					class="flex items-center gap-2 p-3 rounded-xl
						bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700
						hover:border-blue-500 dark:hover:border-blue-400 hover:shadow-md
						transition-all duration-200 text-left group"
					on:click={() => handleSuggestionClick(suggestion)}
				>
					<span class="text-xl">{suggestion.icon}</span>
					<span class="text-sm text-gray-700 dark:text-gray-300 group-hover:text-blue-600 dark:group-hover:text-blue-400">
						{suggestion.label}
					</span>
				</button>
			{/each}
		</div>
	</div>

	<!-- Recent commands -->
	{#if recentCommandsList.length > 0}
		<div class="mb-8">
			<h3 class="text-sm font-medium text-gray-500 dark:text-gray-400 mb-3">
				🕐 Đã dùng gần đây
			</h3>
			<div class="flex flex-wrap gap-2">
				{#each recentCommandsList as command}
					<Tooltip content={command.descriptionVi} placement="top">
						<button
							type="button"
							class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg
								bg-gray-100 dark:bg-gray-800 hover:bg-blue-100 dark:hover:bg-blue-900/30
								text-sm text-gray-700 dark:text-gray-300 transition-colors"
							on:click={() => handleSelect(command)}
						>
							<span>{command.icon}</span>
							<span class="font-mono text-xs text-blue-600 dark:text-blue-400">{command.command}</span>
							<span class="text-gray-500 dark:text-gray-400">{command.nameVi}</span>
						</button>
					</Tooltip>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Popular commands by category -->
	<div class="mb-8">
		<h3 class="text-sm font-medium text-gray-500 dark:text-gray-400 mb-3">
			⭐ Commands phổ biến
		</h3>
		<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
			{#each quickCategories as cat}
				{@const categoryInfo = CATEGORY_INFO[cat.id]}
				{@const commands = $popularCommands.filter((c) => c.category === cat.id).slice(0, 3)}
				{#if commands.length > 0}
					<div class="p-4 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700">
						<div class="flex items-center gap-2 mb-3">
							<span class="text-xl">{categoryInfo.icon}</span>
							<span class="font-semibold text-gray-900 dark:text-white">{categoryInfo.nameVi}</span>
							<span class="text-xs text-gray-400">({categoryInfo.count})</span>
						</div>
						<div class="space-y-2">
							{#each commands as command}
								<button
									type="button"
									class="w-full flex items-center justify-between px-3 py-2 rounded-lg
										hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors text-left group"
									on:click={() => handleSelect(command)}
								>
									<div class="flex items-center gap-2">
										<span class="font-mono text-sm text-blue-600 dark:text-blue-400">
											{command.command}
										</span>
										<span class="text-sm text-gray-600 dark:text-gray-400">
											{command.nameVi}
										</span>
									</div>
									<span class="text-xs text-blue-500 opacity-0 group-hover:opacity-100 transition-opacity">
										→
									</span>
								</button>
							{/each}
						</div>
					</div>
				{/if}
			{/each}
		</div>
	</div>

	<!-- Full gallery link -->
	<div class="text-center">
		<button
			type="button"
			class="inline-flex items-center gap-2 px-4 py-2 rounded-lg
				bg-blue-500 hover:bg-blue-600 text-white font-medium transition-colors"
			on:click={() => dispatch('openGallery')}
		>
			<span>📋</span>
			<span>Xem tất cả 120+ templates</span>
		</button>
		<p class="mt-2 text-xs text-gray-400">
			Gõ <kbd class="px-1.5 py-0.5 bg-gray-200 dark:bg-gray-700 rounded">/</kbd> để mở danh sách nhanh
		</p>
	</div>
</div>
