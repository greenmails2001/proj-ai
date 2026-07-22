<script lang="ts">
	/**
	 * HbcAI Enterprise Commands Component - Tree Navigation
	 *
	 * Hierarchical command structure with breadcrumb navigation
	 * Supports 110+ commands across 11 categories
	 * Last updated: 2026-01-25 17:00
	 */
	import { tick, getContext, onMount } from 'svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import {
		hbcaiCommands,
		filterCommands,
		addToRecent,
		selectedProject,
		navState,
		currentNodes,
		currentTab,
		switchTab,
		navigateTo,
		navigateUp,
		navigateToRoot,
		isFolder,
		isCommand,
		isTemplate,
		getFullPath,
		getChildrenAtPath,
		parseQueryPath,
		TOOLS_TREE,
		TEMPLATES_TREE,
		HBCAI_COMMANDS,
		loadCatalogOverlay
	} from '$lib/stores/hbcai-commands';
	import type { TabType } from '$lib/stores/hbcai-commands';
	import type { HbcAICommand, CommandTreeNode } from '$lib/types/hbcai-commands';

	const i18n = getContext('i18n');

	export let query = '';
	export let onSelect: (e: { type: string; data: any }) => void = () => {};

	// N9-CUSTOM: S7 — overlay the AiCenter-managed aiaccess catalog onto the
	// static command base (session-cached, fail-open) when the palette mounts
	onMount(() => {
		loadCatalogOverlay(localStorage.getItem('token') ?? '');
	});

	let selectedIdx = 0;
	export let filteredItems: (CommandTreeNode | HbcAICommand)[] = [];

	// Mode: 'browse' for tree navigation, 'search' for flat search
	let mode: 'browse' | 'search' = 'browse';

	// Determine mode based on query
	$: {
		const cleanQuery = query.replace(/^\/+/, '').trim();
		if (cleanQuery.length >= 2 && !cleanQuery.includes('/')) {
			// Search mode: text search across all commands
			mode = 'search';
		} else if (cleanQuery.includes('/')) {
			// Path navigation: e.g., "/budget/boq"
			const pathSegments = parseQueryPath(query);
			if (pathSegments.length > 0) {
				navigateTo(pathSegments.slice(0, -1)); // Navigate to parent folder
			}
			mode = 'browse';
		} else {
			mode = 'browse';
		}
	}

	// Filter items based on mode and current tab
	$: {
		if (mode === 'search') {
			// Flat search across all commands (both tools and templates)
			// N9-CUSTOM: S7 — search over the store (aiaccess DB overlay applied),
			// not the static const; falls back to the static base when overlay is off
			filteredItems = filterCommands($hbcaiCommands ?? HBCAI_COMMANDS, query);
		} else {
			// Tree browse mode - show current level items for current tab
			const pathSegments = parseQueryPath(query);

			// If query ends with '/', we've completed navigation - show all children
			// If not, filter by partial match of last segment
			const queryEndsWithSlash = query.endsWith('/');
			const lastSegment = queryEndsWithSlash ? '' : (pathSegments[pathSegments.length - 1] || '');


			// Filter current nodes by partial match
			let nodes = $currentNodes;
			if (lastSegment) {
				nodes = nodes.filter(n =>
					n.segment.toLowerCase().includes(lastSegment.toLowerCase()) ||
					n.name.toLowerCase().includes(lastSegment.toLowerCase()) ||
					n.nameVi.toLowerCase().includes(lastSegment.toLowerCase())
				);
			}
			filteredItems = nodes;
		}

		// Reset selection
		selectedIdx = 0;
	}

	// Handle tab switching
	function handleTabSwitch(tab: TabType) {
		switchTab(tab);
		selectedIdx = 0;
	}

	// Reset to root when query is cleared
	$: if (!query || query === '/') {
		navigateToRoot();
		mode = 'browse';
	}

	// Keyboard navigation
	export const selectUp = () => {
		selectedIdx = Math.max(0, selectedIdx - 1);
	};

	export const selectDown = () => {
		selectedIdx = Math.min(selectedIdx + 1, filteredItems.length - 1);
	};

	export const select = async () => {
		const item = filteredItems[selectedIdx];
		if (!item) return;

		// Check if it's a tree node (has segment) or flat command (has command)
		const isTreeNode = 'segment' in item && !('command' in item);

		if (isTreeNode) {
			const node = item as CommandTreeNode;
			const folderCheck = isFolder(node);

			if (folderCheck) {
				// Navigate into folder - update state directly WITHOUT calling onSelect
				// (calling onSelect/insertTextHandler would close the dropdown)
				const newPath = [...$navState.currentPath, node.segment];
				navigateTo(newPath, $currentTab);

				// Manually update filteredItems with new children
				filteredItems = getChildrenAtPath(newPath, $currentTab);
				selectedIdx = 0;
			} else if (isCommand(node)) {
				// Execute command from tree
				executeTreeCommand(node);
			}
		} else {
			// Execute flat command (from search results)
			executeFlatCommand(item as HbcAICommand);
		}
	};

	function executeTreeCommand(node: CommandTreeNode) {
		// Handle both tools (with tool property) and templates (with queryTemplate only)
		if (!node.tool && !node.queryTemplate) return;

		addToRecent(node.id);

		let queryText: string;
		const isLocalCommand = node.tool?.startsWith('local_') || node.tool?.startsWith('system_');
		const isTemplateItem = isTemplate(node);

		if (isTemplateItem) {
			// Template: use queryTemplate directly as prompt
			queryText = node.queryTemplate || node.descriptionVi || node.description || node.name;
			if ($selectedProject) {
				queryText = queryText.replace('{project}', $selectedProject.name);
			}
		} else if (isLocalCommand) {
			queryText = node.queryTemplate || '/' + node.segment;
		} else {
			queryText = node.queryTemplate || node.descriptionVi || node.description || node.name;
			if ($selectedProject) {
				queryText = queryText.replace('{project}', $selectedProject.name);
			}
		}

		// Prefix with code for easy reference (e.g., "[01.1.1] Tổng hợp BOQ...")
		if (node.code && !isLocalCommand) {
			queryText = `[${node.code}] ${queryText}`;
		}

		onSelect({
			type: isTemplateItem ? 'hbcai-template' : 'hbcai-command',
			data: {
				command: node,
				query: queryText,
				tool: node.tool || null,
				projectId: $selectedProject?.id,
				isLocal: isLocalCommand,
				isTemplate: isTemplateItem
			}
		});
	}

	function executeFlatCommand(cmd: HbcAICommand) {
		addToRecent(cmd.id);

		let queryText: string;
		const isLocalCommand = cmd.tool.startsWith('local_') || cmd.tool.startsWith('system_');

		if (isLocalCommand) {
			queryText = cmd.queryTemplate || cmd.command;
		} else {
			queryText = cmd.queryTemplate || cmd.descriptionVi || cmd.description;

			if ($selectedProject) {
				queryText = queryText.replace('{project}', $selectedProject.name);
			}
		}

		onSelect({
			type: 'hbcai-command',
			data: {
				command: cmd,
				query: queryText,
				tool: cmd.tool,
				projectId: $selectedProject?.id,
				isLocal: isLocalCommand
			}
		});
	}

	function handleItemClick(item: CommandTreeNode | HbcAICommand, idx: number) {
		selectedIdx = idx;
		select();
	}

	function goBack() {
		navigateUp();
		// Update query to reflect new path
		const newPath = $navState.currentPath;
		onSelect({
			type: 'hbcai-navigate',
			data: {
				path: newPath.length > 0 ? getFullPath(newPath) + '/' : '/',
				node: null
			}
		});
	}

	function goToRoot() {
		navigateToRoot();
		onSelect({
			type: 'hbcai-navigate',
			data: {
				path: '/',
				node: null
			}
		});
	}

	// Calculate max depth of a tree node recursively
	function getMaxDepth(node: CommandTreeNode, currentDepth = 1): number {
		if (!node.children || node.children.length === 0) {
			return currentDepth;
		}
		let maxChildDepth = currentDepth;
		for (const child of node.children) {
			const childDepth = getMaxDepth(child, currentDepth + 1);
			if (childDepth > maxChildDepth) {
				maxChildDepth = childDepth;
			}
		}
		return maxChildDepth;
	}

	// Count total commands in a folder (including nested)
	function getTotalCommands(node: CommandTreeNode): number {
		if (!node.children || node.children.length === 0) {
			return node.tool ? 1 : 0; // It's a command if it has a tool
		}
		let total = 0;
		for (const child of node.children) {
			total += getTotalCommands(child);
		}
		return total;
	}

	// Helper to get display properties from either type
	function getDisplayProps(item: CommandTreeNode | HbcAICommand) {
		const isTreeNode = 'segment' in item && !('command' in item);
		const isFolderItem = isTreeNode && isFolder(item as CommandTreeNode);
		const node = isTreeNode ? (item as CommandTreeNode) : null;

		return {
			isTreeNode,
			isFolderItem,
			icon: item.icon || '📋',
			name: item.nameVi || item.name || '',
			desc: item.descriptionVi || ('description' in item ? item.description : '') || '',
			path: isTreeNode
				? '/' + [...$navState.currentPath, (item as CommandTreeNode).segment].join('/')
				: ('command' in item ? (item as HbcAICommand).command : ''),
			childCount: isFolderItem ? (node?.children?.length || 0) : 0,
			totalCommands: isFolderItem ? getTotalCommands(node!) : 0,
			maxDepth: isFolderItem ? getMaxDepth(node!) : ($navState.currentPath.length + 1),
			isPopular: item.isPopular || false,
			tool: ('tool' in item ? item.tool : '') || '',
			code: node?.code || ''
		};
	}
</script>

<!-- Tabs -->
<div class="flex border-b border-gray-200 dark:border-gray-700">
	<button
		type="button"
		class="flex-1 px-3 py-2 text-sm font-medium transition-colors
			{$currentTab === 'tools'
				? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-500 bg-blue-50 dark:bg-blue-900/20'
				: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800'}"
		on:click={() => handleTabSwitch('tools')}
	>
		🔧 Tools <span class="text-xs opacity-60">(138)</span>
	</button>
	<button
		type="button"
		class="flex-1 px-3 py-2 text-sm font-medium transition-colors
			{$currentTab === 'templates'
				? 'text-purple-600 dark:text-purple-400 border-b-2 border-purple-500 bg-purple-50 dark:bg-purple-900/20'
				: 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-800'}"
		on:click={() => handleTabSwitch('templates')}
	>
		📚 Templates <span class="text-xs opacity-60">(4711)</span>
	</button>
</div>

<!-- Header with breadcrumb navigation -->
<div class="px-2 py-1.5 border-b border-gray-200 dark:border-gray-700">
	{#if mode === 'search'}
		<!-- Search mode header -->
		<div class="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-300">
			<span class="text-blue-500">🔍</span>
			<span>Tìm kiếm: "{query.replace(/^\/+/, '')}" ({filteredItems.length} kết quả)</span>
		</div>
	{:else}
		<!-- Browse mode - Breadcrumb -->
		<div class="flex items-center gap-1 text-xs flex-wrap">
			<!-- Root -->
			<button
				type="button"
				class="text-blue-500 hover:text-blue-600 dark:text-blue-400"
				on:click={goToRoot}
			>
				{$currentTab === 'tools' ? '🔧 Tools' : '📚 Templates'}
			</button>

			{#each $navState.breadcrumbs as crumb, idx}
				<span class="text-gray-400">/</span>
				<button
					type="button"
					class="text-blue-500 hover:text-blue-600 dark:text-blue-400"
					on:click={() => navigateTo($navState.currentPath.slice(0, idx + 1))}
				>
					{crumb.nameVi}
				</button>
			{/each}

			{#if $navState.currentPath.length > 0}
				<span class="text-gray-400 ml-auto">
					({filteredItems.length} mục)
				</span>
			{/if}
		</div>
	{/if}
</div>

<!-- Back button (when in subfolder) -->
{#if mode === 'browse' && $navState.currentPath.length > 0}
	<button
		type="button"
		class="w-full px-3 py-2 text-left flex items-center gap-2 text-sm
			hover:bg-gray-50 dark:hover:bg-gray-800 border-b border-gray-100 dark:border-gray-700/50"
		on:click={goBack}
	>
		<span class="text-gray-400">⬅️</span>
		<span class="text-gray-600 dark:text-gray-300">Quay lại</span>
	</button>
{/if}

<!-- Items list -->
{#if filteredItems.length > 0}
	<div class="space-y-0.5">
		{#each filteredItems as item, idx}
			{@const props = getDisplayProps(item)}

			<Tooltip content={props.desc} placement="right">
				<button
					class="px-3 py-2 rounded-lg w-full text-left flex items-start gap-2.5
						{idx === selectedIdx
						? 'bg-blue-50 dark:bg-blue-900/30 selected-command-option-button'
						: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
					type="button"
					on:click={() => handleItemClick(item, idx)}
					on:mousemove={() => { selectedIdx = idx; }}
					on:focus={() => {}}
					data-selected={idx === selectedIdx}
				>
					<!-- Icon -->
					<span class="text-lg flex-shrink-0 mt-0.5">{props.icon}</span>

					<!-- Content -->
					<div class="flex-1 min-w-0">
						<!-- Code + Path with badges -->
						<div class="flex items-center gap-1.5 flex-wrap">
							{#if props.code}
								<span class="font-mono text-amber-700 dark:text-amber-300 text-xs font-bold bg-amber-100 dark:bg-amber-900/40 px-1.5 py-0.5 rounded">
									{props.code}
								</span>
							{/if}
							<span class="font-mono text-emerald-600 dark:text-emerald-400 text-sm font-bold bg-emerald-50 dark:bg-emerald-900/30 px-1.5 py-0.5 rounded">
								{props.path}
							</span>
							{#if props.isFolderItem}
								<span class="text-xs bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300 px-1.5 py-0.5 rounded font-medium">
									📁 {props.childCount}
								</span>
								<span class="text-xs bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300 px-1.5 py-0.5 rounded font-medium">
									🔢 {props.totalCommands} cmds
								</span>
								<span class="text-xs bg-orange-100 dark:bg-orange-900/40 text-orange-700 dark:text-orange-300 px-1.5 py-0.5 rounded font-medium">
									📊 L{props.maxDepth}
								</span>
							{/if}
							{#if props.isPopular}
								<span class="text-xs bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400 px-1.5 py-0.5 rounded">
									⭐
								</span>
							{/if}
						</div>
						<!-- Name -->
						<div class="text-sm text-gray-700 dark:text-gray-200 font-medium mt-1">
							{props.name}
						</div>
						<!-- Description with path prefix -->
						{#if props.desc}
							<div class="text-xs mt-0.5 line-clamp-2">
								<span class="text-purple-600 dark:text-purple-400 font-mono">{props.path}</span>
								<span class="text-gray-500 dark:text-gray-400"> → {props.desc}</span>
							</div>
						{/if}
					</div>

					<!-- Right indicator -->
					<span class="text-xs text-gray-400 dark:text-gray-500 flex-shrink-0 mt-1">
						{#if props.isFolderItem}
							➡️
						{:else if props.tool}
							{props.tool.split('_').slice(-1)[0]}
						{/if}
					</span>
				</button>
			</Tooltip>
		{/each}
	</div>
{:else}
	<div class="px-3 py-4 text-center text-gray-500 dark:text-gray-400 text-sm">
		{#if mode === 'search'}
			Không tìm thấy lệnh "{query.replace(/^\/+/, '')}"
		{:else}
			Thư mục trống
		{/if}
	</div>
{/if}

<!-- Footer -->
<div class="px-2 py-1 text-xs text-gray-400 dark:text-gray-500 border-t border-gray-200 dark:border-gray-700 mt-1">
	{#if $selectedProject}
		<span class="text-blue-500 mr-2">🏗️ {$selectedProject.name}</span>
	{/if}
	<span class="{$currentTab === 'tools' ? 'text-blue-500' : 'text-purple-500'} mr-2">
		{$currentTab === 'tools' ? '🔧 138 tools' : '📚 4711 templates'}
	</span>
	💡 ↑↓ di chuyển • Enter chọn/mở
</div>
