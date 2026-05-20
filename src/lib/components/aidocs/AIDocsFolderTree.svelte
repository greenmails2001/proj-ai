<script lang="ts">
	/**
	 * AI-Docs Folder Tree Node
	 *
	 * Recursive component for rendering folder tree nodes.
	 * Each node can be expanded to show children.
	 */
	import { createEventDispatcher } from 'svelte';
	import type { FolderTreeNode } from '$lib/apis/aidocs';

	const dispatch = createEventDispatcher();

	// Props
	export let node: FolderTreeNode;
	export let level: number = 0;
	export let expandedFolders: Set<string>;
	export let activeCode: string | undefined = undefined;

	// Derived
	$: isExpanded = expandedFolders.has(node.id);
	$: isActive = activeCode === node.code || activeCode?.startsWith(node.code + '_');
	$: hasChildren = node.children && node.children.length > 0;
	$: indent = level * 12;

	const handleToggle = () => {
		dispatch('toggle', node.id);
	};

	// Forward toggle events from children
	const forwardToggle = (e: CustomEvent<string>) => {
		dispatch('toggle', e.detail);
	};
</script>

<div class="px-2">
	<div class="flex items-center group" style="padding-left: {indent}px;">
		<!-- Expand/collapse button -->
		{#if hasChildren}
			<button
				class="p-1 hover:bg-gray-100 dark:hover:bg-gray-800 rounded flex-shrink-0"
				on:click|stopPropagation={handleToggle}
			>
				<svg
					class="w-3 h-3 transition-transform text-gray-400 {isExpanded ? 'rotate-90' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
				</svg>
			</button>
		{:else}
			<span class="w-5 flex-shrink-0"></span>
		{/if}

		<!-- Folder link -->
		<a
			href="/ai-docs/{node.code}"
			class="flex-1 flex items-center gap-1.5 px-1.5 py-1 rounded-lg transition min-w-0
				{isActive && activeCode === node.code
					? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400'
					: isActive
						? 'bg-gray-50 dark:bg-gray-800/50'
						: 'hover:bg-gray-100 dark:hover:bg-gray-800'}"
		>
			<span class="flex-shrink-0 text-xs">{node.icon || '📁'}</span>
			<span class="text-xs truncate">{node.name}</span>
			{#if node.file_count > 0}
				<span class="text-xs text-gray-400 flex-shrink-0">({node.file_count})</span>
			{/if}
			{#if node.is_session_folder}
				<span class="text-xs text-blue-500 flex-shrink-0">📅</span>
			{/if}
		</a>
	</div>

	<!-- Children (recursive) -->
	{#if isExpanded && hasChildren}
		<div class="ml-2 border-l border-gray-200 dark:border-gray-700">
			{#each node.children as child (child.id)}
				<svelte:self
					node={child}
					level={level + 1}
					{expandedFolders}
					{activeCode}
					on:toggle={forwardToggle}
				/>
			{/each}
		</div>
	{/if}
</div>
