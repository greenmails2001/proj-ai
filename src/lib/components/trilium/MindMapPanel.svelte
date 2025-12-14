<script lang="ts">
	/**
	 * MindMap Panel
	 *
	 * Visual representation of page relationships:
	 * - Page hierarchy as tree
	 * - Relations as connections
	 * - Interactive navigation
	 * - Mermaid.js rendering
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { goto } from '$app/navigation';
	import mermaid from 'mermaid';

	import { getPageAttributes, type PageAttribute, type PageWithBranch } from '$lib/apis/trilium';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let pageId: string;
	export let pageTitle: string;
	export let pages: PageWithBranch[] = []; // All pages in section for context

	// State
	let containerElement: HTMLDivElement;
	let diagramHTML: string = '';
	let loading = false;
	let error: string | null = null;
	let relations: PageAttribute[] = [];
	let viewMode: 'tree' | 'relations' | 'full' = 'tree';
	let darkMode = false;

	// Check for dark mode
	$: darkMode = typeof window !== 'undefined' && document.documentElement.classList.contains('dark');

	const loadRelations = async () => {
		try {
			const attrs = await getPageAttributes(localStorage.token, pageId);
			relations = attrs.filter((a) => a.type === 'relation');
		} catch (error) {
			console.error('Failed to load relations:', error);
			relations = [];
		}
	};

	const configureMermaid = () => {
		mermaid.initialize({
			startOnLoad: false,
			theme: darkMode ? 'dark' : 'default',
			securityLevel: 'strict',
			fontFamily: 'system-ui, -apple-system, sans-serif',
			flowchart: {
				curve: 'basis',
				padding: 20
			}
		});
	};

	const buildTreeDiagram = (): string => {
		const lines: string[] = ['graph TD'];
		const safeId = (id: string) => id.replace(/-/g, '_');
		const safeTitle = (title: string) => title.replace(/"/g, "'").substring(0, 30);

		// Current page as root
		lines.push(`  ${safeId(pageId)}["📄 ${safeTitle(pageTitle)}"]`);
		lines.push(`  style ${safeId(pageId)} fill:#3b82f6,stroke:#1d4ed8,color:#fff`);

		// Add child pages
		const findChildren = (parentId: string | undefined, allPages: PageWithBranch[]): PageWithBranch[] => {
			return allPages.filter((p) => p.branch?.parent_id === parentId);
		};

		const addChildren = (parent: PageWithBranch, level: number = 0) => {
			if (level > 3) return; // Limit depth
			const children = parent.children || [];
			for (const child of children) {
				lines.push(`  ${safeId(parent.id)} --> ${safeId(child.id)}["${safeTitle(child.title)}"]`);
				addChildren(child, level + 1);
			}
		};

		// Find the current page in the tree and add its children
		const findAndAddChildren = (pageList: PageWithBranch[]) => {
			for (const page of pageList) {
				if (page.id === pageId) {
					const children = page.children || [];
					for (const child of children) {
						lines.push(`  ${safeId(pageId)} --> ${safeId(child.id)}["${safeTitle(child.title)}"]`);
						if (child.children) {
							addChildren(child, 1);
						}
					}
					return;
				}
				if (page.children) {
					findAndAddChildren(page.children);
				}
			}
		};

		findAndAddChildren(pages);

		// If no children were added, show a note
		if (lines.length <= 2) {
			lines.push(`  note["No child pages"]`);
			lines.push(`  ${safeId(pageId)} -.-> note`);
		}

		return lines.join('\n');
	};

	const buildRelationsDiagram = (): string => {
		const lines: string[] = ['graph LR'];
		const safeId = (id: string) => id.replace(/-/g, '_');
		const safeTitle = (title: string) => title.replace(/"/g, "'").substring(0, 25);

		// Current page
		lines.push(`  ${safeId(pageId)}["📄 ${safeTitle(pageTitle)}"]`);
		lines.push(`  style ${safeId(pageId)} fill:#3b82f6,stroke:#1d4ed8,color:#fff`);

		if (relations.length === 0) {
			lines.push(`  note["No relations"]`);
			lines.push(`  ${safeId(pageId)} -.-> note`);
		} else {
			for (const rel of relations) {
				const targetId = rel.value || 'unknown';
				lines.push(`  ${safeId(pageId)} -->|"${rel.name}"| ${safeId(targetId)}["Target"]`);
			}
		}

		return lines.join('\n');
	};

	const buildFullDiagram = (): string => {
		const lines: string[] = ['graph TD'];
		const safeId = (id: string) => id.replace(/-/g, '_');
		const safeTitle = (title: string) => title.replace(/"/g, "'").substring(0, 20);

		// Subgraph for hierarchy
		lines.push('  subgraph Hierarchy');
		lines.push(`    ${safeId(pageId)}["📄 ${safeTitle(pageTitle)}"]`);
		lines.push(`    style ${safeId(pageId)} fill:#3b82f6,stroke:#1d4ed8,color:#fff`);

		// Add children
		const addPageChildren = (parent: PageWithBranch, level: number = 0) => {
			if (level > 2) return;
			const children = parent.children || [];
			for (const child of children) {
				lines.push(`    ${safeId(parent.id)} --> ${safeId(child.id)}["${safeTitle(child.title)}"]`);
				addPageChildren(child, level + 1);
			}
		};

		const findCurrentPage = (pageList: PageWithBranch[]): PageWithBranch | null => {
			for (const page of pageList) {
				if (page.id === pageId) return page;
				if (page.children) {
					const found = findCurrentPage(page.children);
					if (found) return found;
				}
			}
			return null;
		};

		const currentPage = findCurrentPage(pages);
		if (currentPage) {
			addPageChildren(currentPage);
		}

		lines.push('  end');

		// Subgraph for relations
		if (relations.length > 0) {
			lines.push('  subgraph Relations');
			for (const rel of relations) {
				const targetId = rel.value || 'unknown';
				lines.push(`    ${safeId(pageId)} -.->|"${rel.name}"| rel_${safeId(targetId)}["📎 Related"]`);
			}
			lines.push('  end');
		}

		return lines.join('\n');
	};

	const renderDiagram = async () => {
		if (!containerElement) return;

		loading = true;
		error = null;

		try {
			await loadRelations();
			configureMermaid();

			let diagramCode: string;
			switch (viewMode) {
				case 'tree':
					diagramCode = buildTreeDiagram();
					break;
				case 'relations':
					diagramCode = buildRelationsDiagram();
					break;
				case 'full':
					diagramCode = buildFullDiagram();
					break;
			}

			const diagramId = `mindmap-${pageId}-${Date.now()}`;
			const { svg } = await mermaid.render(diagramId, diagramCode);
			diagramHTML = svg;
		} catch (err: any) {
			console.error('Failed to render mindmap:', err);
			error = err.message || 'Failed to render diagram';
			diagramHTML = '';
		} finally {
			loading = false;
		}
	};

	onMount(() => {
		renderDiagram();
	});

	$: if (viewMode && containerElement) {
		renderDiagram();
	}

	$: if (pageId && containerElement) {
		renderDiagram();
	}
</script>

<div class="h-full flex flex-col">
	<!-- Header -->
	<div class="flex items-center justify-between p-3 border-b border-gray-200 dark:border-gray-700">
		<h3 class="font-semibold flex items-center gap-2">
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2"
				/>
			</svg>
			{$i18n.t('Mind Map')}
		</h3>
		<button
			class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition text-gray-400"
			on:click={renderDiagram}
			disabled={loading}
		>
			<svg
				class="w-4 h-4 {loading ? 'animate-spin' : ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
				/>
			</svg>
		</button>
	</div>

	<!-- View Mode Toggle -->
	<div class="flex border-b border-gray-200 dark:border-gray-700 text-xs">
		<button
			class="flex-1 px-3 py-2 transition {viewMode === 'tree'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => (viewMode = 'tree')}
		>
			🌳 {$i18n.t('Tree')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {viewMode === 'relations'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => (viewMode = 'relations')}
		>
			🔗 {$i18n.t('Relations')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {viewMode === 'full'
				? 'bg-blue-50 dark:bg-blue-900/20 text-blue-600 border-b-2 border-blue-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800'}"
			on:click={() => (viewMode = 'full')}
		>
			🗺️ {$i18n.t('Full')}
		</button>
	</div>

	<!-- Diagram Container -->
	<div class="flex-1 overflow-auto p-3" bind:this={containerElement}>
		{#if loading}
			<div class="flex justify-center items-center h-full">
				<Spinner className="size-5" />
			</div>
		{:else if error}
			<div
				class="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg"
			>
				<p class="text-sm text-red-800 dark:text-red-300 font-medium mb-2">
					{$i18n.t('Failed to render diagram')}
				</p>
				<p class="text-xs text-red-600 dark:text-red-400 font-mono">{error}</p>
			</div>
		{:else if diagramHTML}
			<div class="diagram-wrapper flex justify-center">
				{@html diagramHTML}
			</div>
		{:else}
			<div class="text-center py-8 text-gray-400">
				<div class="text-3xl mb-2">🗺️</div>
				<div class="text-sm">{$i18n.t('No diagram available')}</div>
			</div>
		{/if}
	</div>

	<!-- Footer with legend -->
	<div class="p-3 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-400">
		<div class="flex items-center justify-between">
			<div class="flex items-center gap-3">
				<span class="flex items-center gap-1">
					<span class="w-3 h-3 bg-blue-500 rounded"></span>
					{$i18n.t('Current')}
				</span>
				<span class="flex items-center gap-1">
					<span class="w-3 h-3 bg-gray-300 dark:bg-gray-600 rounded"></span>
					{$i18n.t('Child')}
				</span>
			</div>
			<span>{relations.length} {$i18n.t('relations')}</span>
		</div>
	</div>
</div>

<style>
	.diagram-wrapper :global(svg) {
		max-width: 100%;
		height: auto;
	}

	.diagram-wrapper :global(.node rect),
	.diagram-wrapper :global(.node circle),
	.diagram-wrapper :global(.node polygon) {
		cursor: pointer;
	}
</style>
