<script lang="ts">
	/**
	 * HbcAI Enterprise Commands Component
	 *
	 * Shows 120+ commands for OpenProject/Construction integration
	 * Commands are sent directly to LangGraph via /v1/ OpenAI-compatible API
	 */
	import { tick, getContext, onMount } from 'svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import {
		hbcaiCommands,
		filterCommands,
		addToRecent,
		selectedProject,
		CATEGORY_INFO
	} from '$lib/stores/hbcai-commands';
	import type { HbcAICommand, CommandCategory } from '$lib/types/hbcai-commands';

	const i18n = getContext('i18n');

	export let query = '';
	export let onSelect: (e: { type: string; data: any }) => void = () => {};

	let selectedIdx = 0;
	export let filteredItems: HbcAICommand[] = [];

	// Category filter
	let activeCategory: CommandCategory | 'all' = 'all';

	// Category list for tabs
	const categories: { id: CommandCategory | 'all'; icon: string; name: string }[] = [
		{ id: 'all', icon: '📋', name: 'All' },
		{ id: 'budget', icon: '📊', name: 'Budget' },
		{ id: 'schedule', icon: '📅', name: 'Schedule' },
		{ id: 'labor', icon: '👷', name: 'Labor' },
		{ id: 'equipment', icon: '🔧', name: 'Equip' },
		{ id: 'quality', icon: '✅', name: 'Quality' },
		{ id: 'hse', icon: '⚠️', name: 'HSE' },
		{ id: 'documents', icon: '📄', name: 'Docs' },
		{ id: 'analysis', icon: '🔍', name: 'Analysis' },
		{ id: 'projects', icon: '🏗️', name: 'Projects' },
		{ id: 'automation', icon: '⚡', name: 'Auto' }
	];

	// Filter commands based on query and category
	$: {
		let cmds = $hbcaiCommands;

		// Filter by category
		if (activeCategory !== 'all') {
			cmds = cmds.filter((c) => c.category === activeCategory);
		}

		// Filter by search query
		filteredItems = filterCommands(cmds, query);
	}

	// Reset selection when query changes
	$: if (query) {
		selectedIdx = 0;
	}

	// Keyboard navigation
	export const selectUp = () => {
		selectedIdx = Math.max(0, selectedIdx - 1);
	};

	export const selectDown = () => {
		selectedIdx = Math.min(selectedIdx + 1, filteredItems.length - 1);
	};

	export const select = async () => {
		const command = filteredItems[selectedIdx];
		if (command) {
			// Add to recent
			addToRecent(command.id);

			// Build the query to send to LangGraph
			let queryText = command.queryTemplate || command.descriptionVi || command.description;

			// If project is selected, replace {project} placeholder
			if ($selectedProject) {
				queryText = queryText.replace('{project}', $selectedProject.name);
			}

			// Return the command info
			// The parent component will:
			// 1. Insert the query text into chat input
			// 2. Send to LangGraph /v1/ endpoint (which routes to appropriate tool)
			onSelect({
				type: 'hbcai-command',
				data: {
					command: command,
					query: queryText,
					tool: command.tool,
					projectId: $selectedProject?.id
				}
			});
		}
	};
</script>

<!-- Category tabs -->
<div class="flex overflow-x-auto scrollbar-none border-b border-gray-200 dark:border-gray-700 mb-1">
	{#each categories as cat}
		<button
			type="button"
			class="px-2 py-1 text-xs whitespace-nowrap
				{activeCategory === cat.id
				? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-500'
				: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'}"
			on:click={() => (activeCategory = cat.id)}
		>
			{cat.icon} {cat.name}
		</button>
	{/each}
</div>

<!-- Header with count -->
<div class="px-2 text-xs text-gray-500 dark:text-gray-400 py-1 flex justify-between items-center">
	<span>
		🤖 HbcAI Commands ({filteredItems.length})
	</span>
	{#if $selectedProject}
		<span class="text-blue-500">
			🏗️ {$selectedProject.name}
		</span>
	{/if}
</div>

<!-- Command list -->
{#if filteredItems.length > 0}
	<div class="space-y-0.5 scrollbar-hidden max-h-64 overflow-y-auto">
		{#each filteredItems as cmd, idx}
			<Tooltip content="{cmd.icon} {cmd.nameVi}" placement="right">
				<button
					class="px-3 py-1.5 rounded-lg w-full text-left flex items-center gap-2
						{idx === selectedIdx
						? 'bg-blue-50 dark:bg-blue-900/30 selected-command-option-button'
						: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
					type="button"
					on:click={() => {
						selectedIdx = idx;
						select();
					}}
					on:mousemove={() => {
						selectedIdx = idx;
					}}
					on:focus={() => {}}
					data-selected={idx === selectedIdx}
				>
					<!-- Icon -->
					<span class="text-base flex-shrink-0">{cmd.icon}</span>

					<!-- Command and name -->
					<div class="flex-1 min-w-0">
						<div class="flex items-center gap-2">
							<span class="font-mono text-blue-600 dark:text-blue-400 text-sm">
								{cmd.command}
							</span>
							{#if cmd.isPopular}
								<span class="text-xs bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400 px-1 rounded">
									⭐
								</span>
							{/if}
						</div>
						<div class="text-xs text-gray-500 dark:text-gray-400 truncate">
							{cmd.nameVi}
						</div>
					</div>

					<!-- Tool indicator -->
					<span class="text-xs text-gray-400 dark:text-gray-500 font-mono">
						{cmd.tool.split('_').slice(-1)[0]}
					</span>
				</button>
			</Tooltip>
		{/each}
	</div>
{:else}
	<div class="px-3 py-4 text-center text-gray-500 dark:text-gray-400 text-sm">
		Không tìm thấy lệnh "{query}"
	</div>
{/if}

<!-- Footer with hint -->
<div class="px-2 py-1 text-xs text-gray-400 dark:text-gray-500 border-t border-gray-200 dark:border-gray-700 mt-1">
	💡 Nhập lệnh hoặc mô tả bằng tiếng Việt • ↑↓ di chuyển • Enter chọn
</div>
