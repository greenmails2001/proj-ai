<script lang="ts">
	/**
	 * HbcAI Category Sidebar
	 *
	 * Collapsible sidebar showing all 13 command categories
	 * Allows quick navigation and filtering
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import {
		hbcaiCommands,
		commandsByCategory,
		selectedProject,
		addToRecent,
		buildQuery
	} from '$lib/stores/hbcai-commands';
	import { CATEGORY_INFO } from '$lib/types/hbcai-commands';
	import type { HbcAICommand, CommandCategory } from '$lib/types/hbcai-commands';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let collapsed = false;
	export let activeCategory: CommandCategory | null = null;

	// State
	let expandedCategories: Set<CommandCategory> = new Set();
	let searchQuery = '';

	// Toggle category expansion
	function toggleCategory(categoryId: CommandCategory) {
		if (expandedCategories.has(categoryId)) {
			expandedCategories.delete(categoryId);
		} else {
			expandedCategories.add(categoryId);
		}
		expandedCategories = expandedCategories; // Trigger reactivity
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

	// Filter commands by search
	$: filteredByCategory = Object.entries($commandsByCategory).reduce(
		(acc, [catId, commands]) => {
			if (searchQuery) {
				acc[catId as CommandCategory] = commands.filter(
					(cmd) =>
						cmd.command.toLowerCase().includes(searchQuery.toLowerCase()) ||
						cmd.nameVi.toLowerCase().includes(searchQuery.toLowerCase()) ||
						cmd.keywords.some((k) => k.includes(searchQuery.toLowerCase()))
				);
			} else {
				acc[catId as CommandCategory] = commands;
			}
			return acc;
		},
		{} as Record<CommandCategory, HbcAICommand[]>
	);

	// Category list
	$: categoryList = Object.entries(CATEGORY_INFO).map(([id, info]) => ({
		...info,
		commands: filteredByCategory[id as CommandCategory] || []
	}));
</script>

{#if !collapsed}
	<div
		class="w-72 h-full flex flex-col bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
		in:slide={{ axis: 'x', duration: 200 }}
	>
		<!-- Header -->
		<div class="p-4 border-b border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between mb-3">
				<h3 class="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
					<span>🏗️</span>
					<span>HbcAI Commands</span>
				</h3>
				<button
					type="button"
					class="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-400"
					on:click={() => dispatch('collapse')}
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
					</svg>
				</button>
			</div>

			<!-- Search -->
			<div class="relative">
				<input
					type="text"
					bind:value={searchQuery}
					placeholder="Tìm kiếm..."
					class="w-full px-3 py-2 pl-9 text-sm border border-gray-300 dark:border-gray-600 rounded-lg
						bg-white dark:bg-gray-800 text-gray-900 dark:text-white
						focus:ring-2 focus:ring-blue-500 focus:border-transparent"
				/>
				<span class="absolute left-3 top-2.5 text-gray-400">🔍</span>
			</div>
		</div>

		<!-- Project context -->
		{#if $selectedProject}
			<div class="px-4 py-2 bg-blue-50 dark:bg-blue-900/20 border-b border-blue-100 dark:border-blue-800">
				<div class="flex items-center gap-2 text-sm text-blue-700 dark:text-blue-300">
					<span>📁</span>
					<span class="truncate font-medium">{$selectedProject.name}</span>
				</div>
			</div>
		{/if}

		<!-- Category list -->
		<div class="flex-1 overflow-y-auto">
			{#each categoryList as category}
				{@const isExpanded = expandedCategories.has(category.id)}
				{@const hasResults = category.commands.length > 0}

				<div class="border-b border-gray-100 dark:border-gray-800">
					<!-- Category header -->
					<button
						type="button"
						class="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
						class:opacity-50={!hasResults && searchQuery}
						on:click={() => toggleCategory(category.id)}
					>
						<div class="flex items-center gap-2">
							<span class="text-lg">{category.icon}</span>
							<span class="font-medium text-gray-900 dark:text-white">{category.nameVi}</span>
							<span class="text-xs text-gray-400 bg-gray-100 dark:bg-gray-700 px-1.5 py-0.5 rounded">
								{category.commands.length}
							</span>
						</div>
						<svg
							class="w-4 h-4 text-gray-400 transition-transform"
							class:rotate-90={isExpanded}
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
						</svg>
					</button>

					<!-- Commands list -->
					{#if isExpanded && hasResults}
						<div class="pb-2" transition:slide={{ duration: 150 }}>
							{#each category.commands as command}
								<button
									type="button"
									class="w-full flex items-center gap-2 px-4 py-2 pl-10 text-sm
										hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors text-left group"
									on:click={() => handleSelect(command)}
								>
									<span class="font-mono text-xs text-blue-600 dark:text-blue-400 w-20 truncate">
										{command.command}
									</span>
									<span class="flex-1 text-gray-700 dark:text-gray-300 truncate">
										{command.nameVi}
									</span>
									{#if command.isPopular}
										<span class="text-yellow-500 text-xs">⭐</span>
									{/if}
									<span class="text-blue-500 opacity-0 group-hover:opacity-100 transition-opacity">
										→
									</span>
								</button>
							{/each}
						</div>
					{/if}
				</div>
			{/each}
		</div>

		<!-- Footer -->
		<div class="p-4 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-800/50">
			<div class="flex items-center justify-between text-xs text-gray-500">
				<span>{$hbcaiCommands.length} commands</span>
				<span>13 categories</span>
			</div>
		</div>
	</div>
{:else}
	<!-- Collapsed state: Just icons -->
	<div
		class="w-14 h-full flex flex-col items-center py-4 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
		in:slide={{ axis: 'x', duration: 200 }}
	>
		<button
			type="button"
			class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 mb-4"
			on:click={() => dispatch('expand')}
		>
			<svg class="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
			</svg>
		</button>

		<div class="flex-1 flex flex-col gap-2 overflow-y-auto">
			{#each categoryList as category}
				<Tooltip content="{category.nameVi} ({category.commands.length})" placement="right">
					<button
						type="button"
						class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
						class:bg-blue-100={activeCategory === category.id}
						class:dark:bg-blue-900={activeCategory === category.id}
						on:click={() => {
							dispatch('expand');
							toggleCategory(category.id);
						}}
					>
						<span class="text-lg">{category.icon}</span>
					</button>
				</Tooltip>
			{/each}
		</div>
	</div>
{/if}
