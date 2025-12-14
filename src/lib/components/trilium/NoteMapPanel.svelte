<script lang="ts">
	/**
	 * Note Map Panel (Force-Directed Graph)
	 *
	 * TriliumNext-style interactive note map visualization:
	 * - Force-directed graph using D3.js
	 * - Nodes are pages, edges are links/relations
	 * - Interactive: drag, zoom, click to navigate
	 * - Three scopes: Page, Notebook, All Notes
	 */
	import { onMount, onDestroy, getContext, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import * as d3 from 'd3';

	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext('i18n');

	// Props
	export let pageId: string;
	export let notebookId: string = '';
	export let sectionId: string = '';
	export let pageTitle: string = '';

	// Types
	interface GraphNode extends d3.SimulationNodeDatum {
		id: string;
		title: string;
		icon?: string;
		type: 'current' | 'linked' | 'related' | 'parent' | 'child';
		depth?: number;
	}

	interface GraphLink extends d3.SimulationLinkDatum<GraphNode> {
		source: string | GraphNode;
		target: string | GraphNode;
		type: 'link' | 'relation' | 'hierarchy';
		label?: string;
	}

	// State
	let containerElement: HTMLDivElement;
	let svgElement: SVGSVGElement;
	let loading = true;
	let error: string | null = null;
	let scope: 'page' | 'notebook' | 'all' = 'page';
	let simulation: d3.Simulation<GraphNode, GraphLink> | null = null;
	let nodes: GraphNode[] = [];
	let links: GraphLink[] = [];
	let width = 0;
	let height = 0;

	// Colors for node types
	const nodeColors = {
		current: '#3b82f6',    // Blue
		linked: '#10b981',     // Green
		related: '#8b5cf6',    // Purple
		parent: '#f59e0b',     // Amber
		child: '#6b7280'       // Gray
	};

	// Generate sample data for visualization (replace with real API later)
	const generateGraphData = (currentScope: string): { nodes: GraphNode[]; links: GraphLink[] } => {
		const sampleNodes: GraphNode[] = [];
		const sampleLinks: GraphLink[] = [];

		// Current page is always center
		sampleNodes.push({
			id: pageId,
			title: pageTitle || 'Current Page',
			icon: '📄',
			type: 'current'
		});

		if (currentScope === 'page') {
			// Show immediate connections only
			// Simulated linked pages
			const linkedPages = [
				{ id: 'linked-1', title: 'Introduction', icon: '📝' },
				{ id: 'linked-2', title: 'Getting Started', icon: '🚀' },
				{ id: 'linked-3', title: 'API Reference', icon: '📚' }
			];

			linkedPages.forEach(p => {
				sampleNodes.push({ ...p, type: 'linked' });
				sampleLinks.push({
					source: pageId,
					target: p.id,
					type: 'link'
				});
			});

			// Simulated related pages (via backlinks)
			const relatedPages = [
				{ id: 'related-1', title: 'Configuration', icon: '⚙️' },
				{ id: 'related-2', title: 'Troubleshooting', icon: '🔧' }
			];

			relatedPages.forEach(p => {
				sampleNodes.push({ ...p, type: 'related' });
				sampleLinks.push({
					source: p.id,
					target: pageId,
					type: 'relation',
					label: 'references'
				});
			});
		} else if (currentScope === 'notebook') {
			// Show all pages in notebook with hierarchy
			const notebookPages = [
				{ id: 'ch-1', title: 'Chapter 1', icon: '📁', type: 'parent' as const },
				{ id: 'ch-2', title: 'Chapter 2', icon: '📁', type: 'parent' as const },
				{ id: 'p-1-1', title: 'Section 1.1', icon: '📄', type: 'child' as const, parent: 'ch-1' },
				{ id: 'p-1-2', title: 'Section 1.2', icon: '📄', type: 'child' as const, parent: 'ch-1' },
				{ id: 'p-2-1', title: 'Section 2.1', icon: '📄', type: 'child' as const, parent: 'ch-2' },
				{ id: 'p-2-2', title: 'Section 2.2', icon: '📄', type: 'child' as const, parent: 'ch-2' }
			];

			notebookPages.forEach(p => {
				sampleNodes.push({
					id: p.id,
					title: p.title,
					icon: p.icon,
					type: p.type
				});
				if (p.parent) {
					sampleLinks.push({
						source: p.parent,
						target: p.id,
						type: 'hierarchy'
					});
				}
			});

			// Connect current page to structure
			sampleLinks.push({
				source: 'ch-1',
				target: pageId,
				type: 'hierarchy'
			});
		} else {
			// Show all notes with connections
			const allPages = [
				{ id: 'nb-1', title: 'Notebook 1', icon: '📓', type: 'parent' as const },
				{ id: 'nb-2', title: 'Notebook 2', icon: '📓', type: 'parent' as const },
				{ id: 'nb-3', title: 'Notebook 3', icon: '📓', type: 'parent' as const },
				{ id: 'p-a', title: 'Note A', icon: '📄', type: 'child' as const, parent: 'nb-1' },
				{ id: 'p-b', title: 'Note B', icon: '📄', type: 'child' as const, parent: 'nb-1' },
				{ id: 'p-c', title: 'Note C', icon: '📄', type: 'child' as const, parent: 'nb-2' },
				{ id: 'p-d', title: 'Note D', icon: '📄', type: 'linked' as const, parent: 'nb-2' },
				{ id: 'p-e', title: 'Note E', icon: '📄', type: 'linked' as const, parent: 'nb-3' }
			];

			allPages.forEach(p => {
				sampleNodes.push({
					id: p.id,
					title: p.title,
					icon: p.icon,
					type: p.type
				});
				if (p.parent) {
					sampleLinks.push({
						source: p.parent,
						target: p.id,
						type: 'hierarchy'
					});
				}
			});

			// Cross-notebook links
			sampleLinks.push(
				{ source: 'p-a', target: 'p-c', type: 'link' },
				{ source: 'p-b', target: 'p-d', type: 'link' },
				{ source: pageId, target: 'p-a', type: 'link' },
				{ source: 'p-e', target: pageId, type: 'relation', label: 'see also' }
			);

			// Connect current page
			sampleLinks.push({
				source: 'nb-1',
				target: pageId,
				type: 'hierarchy'
			});
		}

		return { nodes: sampleNodes, links: sampleLinks };
	};

	const initializeGraph = async () => {
		if (!containerElement || !svgElement) return;

		loading = true;
		error = null;

		await tick();

		try {
			// Get container dimensions
			const rect = containerElement.getBoundingClientRect();
			width = rect.width || 400;
			height = rect.height || 300;

			// Generate data based on scope
			const data = generateGraphData(scope);
			nodes = data.nodes;
			links = data.links;

			// Clear previous content
			d3.select(svgElement).selectAll('*').remove();

			// Create SVG groups
			const svg = d3.select(svgElement)
				.attr('width', width)
				.attr('height', height)
				.attr('viewBox', [0, 0, width, height]);

			// Add zoom behavior
			const g = svg.append('g');

			const zoom = d3.zoom<SVGSVGElement, unknown>()
				.scaleExtent([0.1, 4])
				.on('zoom', (event) => {
					g.attr('transform', event.transform);
				});

			svg.call(zoom);

			// Create arrow marker for directed links
			svg.append('defs').append('marker')
				.attr('id', 'arrowhead')
				.attr('viewBox', '-0 -5 10 10')
				.attr('refX', 20)
				.attr('refY', 0)
				.attr('orient', 'auto')
				.attr('markerWidth', 6)
				.attr('markerHeight', 6)
				.append('svg:path')
				.attr('d', 'M 0,-5 L 10,0 L 0,5')
				.attr('fill', '#999');

			// Create force simulation
			simulation = d3.forceSimulation<GraphNode>(nodes)
				.force('link', d3.forceLink<GraphNode, GraphLink>(links)
					.id(d => d.id)
					.distance(100))
				.force('charge', d3.forceManyBody().strength(-300))
				.force('center', d3.forceCenter(width / 2, height / 2))
				.force('collision', d3.forceCollide().radius(40));

			// Create links
			const link = g.append('g')
				.attr('class', 'links')
				.selectAll('line')
				.data(links)
				.join('line')
				.attr('stroke', d => d.type === 'hierarchy' ? '#94a3b8' : '#3b82f6')
				.attr('stroke-opacity', 0.6)
				.attr('stroke-width', d => d.type === 'hierarchy' ? 1 : 2)
				.attr('stroke-dasharray', d => d.type === 'relation' ? '5,5' : null)
				.attr('marker-end', d => d.type === 'link' || d.type === 'relation' ? 'url(#arrowhead)' : null);

			// Create link labels
			const linkLabel = g.append('g')
				.attr('class', 'link-labels')
				.selectAll('text')
				.data(links.filter(l => l.label))
				.join('text')
				.attr('font-size', '10px')
				.attr('fill', '#64748b')
				.attr('text-anchor', 'middle')
				.text(d => d.label || '');

			// Create node groups
			const node = g.append('g')
				.attr('class', 'nodes')
				.selectAll('g')
				.data(nodes)
				.join('g')
				.attr('cursor', 'pointer')
				.call(d3.drag<SVGGElement, GraphNode>()
					.on('start', dragstarted)
					.on('drag', dragged)
					.on('end', dragended))
				.on('click', (event, d) => {
					if (d.id !== pageId && notebookId && sectionId) {
						goto(`/trilium/${notebookId}/${sectionId}/${d.id}`);
					}
				});

			// Add circles to nodes
			node.append('circle')
				.attr('r', d => d.type === 'current' ? 25 : 18)
				.attr('fill', d => nodeColors[d.type])
				.attr('stroke', '#fff')
				.attr('stroke-width', 2);

			// Add icons to nodes
			node.append('text')
				.attr('text-anchor', 'middle')
				.attr('dominant-baseline', 'central')
				.attr('font-size', d => d.type === 'current' ? '16px' : '12px')
				.text(d => d.icon || '📄');

			// Add labels below nodes
			node.append('text')
				.attr('dy', d => d.type === 'current' ? 38 : 30)
				.attr('text-anchor', 'middle')
				.attr('font-size', '11px')
				.attr('fill', 'currentColor')
				.attr('class', 'text-gray-700 dark:text-gray-300')
				.text(d => d.title.length > 15 ? d.title.substring(0, 15) + '...' : d.title);

			// Update positions on tick
			simulation.on('tick', () => {
				link
					.attr('x1', d => (d.source as GraphNode).x || 0)
					.attr('y1', d => (d.source as GraphNode).y || 0)
					.attr('x2', d => (d.target as GraphNode).x || 0)
					.attr('y2', d => (d.target as GraphNode).y || 0);

				linkLabel
					.attr('x', d => {
						const source = d.source as GraphNode;
						const target = d.target as GraphNode;
						return ((source.x || 0) + (target.x || 0)) / 2;
					})
					.attr('y', d => {
						const source = d.source as GraphNode;
						const target = d.target as GraphNode;
						return ((source.y || 0) + (target.y || 0)) / 2;
					});

				node.attr('transform', d => `translate(${d.x || 0},${d.y || 0})`);
			});

			// Drag functions
			function dragstarted(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>) {
				if (!event.active) simulation?.alphaTarget(0.3).restart();
				event.subject.fx = event.subject.x;
				event.subject.fy = event.subject.y;
			}

			function dragged(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>) {
				event.subject.fx = event.x;
				event.subject.fy = event.y;
			}

			function dragended(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>) {
				if (!event.active) simulation?.alphaTarget(0);
				event.subject.fx = null;
				event.subject.fy = null;
			}

		} catch (err: any) {
			console.error('Failed to render note map:', err);
			error = err.message || 'Failed to render graph';
		} finally {
			loading = false;
		}
	};

	const handleResize = () => {
		initializeGraph();
	};

	onMount(() => {
		initializeGraph();
		window.addEventListener('resize', handleResize);
	});

	onDestroy(() => {
		if (simulation) {
			simulation.stop();
		}
		window.removeEventListener('resize', handleResize);
	});

	// Re-render when scope changes
	$: if (scope && containerElement) {
		initializeGraph();
	}

	// Re-render when pageId changes
	$: if (pageId && containerElement) {
		initializeGraph();
	}
</script>

<div class="note-map-panel h-full flex flex-col">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2">
			<svg class="size-5 text-purple-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z" />
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					d="M9.879 16.121A3 3 0 1012.015 11L11 14H9c0 .768.293 1.536.879 2.121z" />
			</svg>
			<h3 class="font-semibold text-gray-900 dark:text-white">
				{$i18n.t('Note Map')}
			</h3>
		</div>
		<button
			class="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition text-gray-400"
			on:click={initializeGraph}
			disabled={loading}
		>
			<svg
				class="size-4 {loading ? 'animate-spin' : ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
					d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
			</svg>
		</button>
	</div>

	<!-- Scope Selector -->
	<div class="flex border-b border-gray-200 dark:border-gray-700 text-xs">
		<button
			class="flex-1 px-3 py-2 transition {scope === 'page'
				? 'bg-purple-50 dark:bg-purple-900/20 text-purple-600 border-b-2 border-purple-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800 text-gray-600 dark:text-gray-400'}"
			on:click={() => (scope = 'page')}
		>
			📄 {$i18n.t('This Page')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {scope === 'notebook'
				? 'bg-purple-50 dark:bg-purple-900/20 text-purple-600 border-b-2 border-purple-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800 text-gray-600 dark:text-gray-400'}"
			on:click={() => (scope = 'notebook')}
		>
			📓 {$i18n.t('Notebook')}
		</button>
		<button
			class="flex-1 px-3 py-2 transition {scope === 'all'
				? 'bg-purple-50 dark:bg-purple-900/20 text-purple-600 border-b-2 border-purple-500'
				: 'hover:bg-gray-50 dark:hover:bg-gray-800 text-gray-600 dark:text-gray-400'}"
			on:click={() => (scope = 'all')}
		>
			🗺️ {$i18n.t('All Notes')}
		</button>
	</div>

	<!-- Graph Container -->
	<div class="flex-1 overflow-hidden bg-gray-50 dark:bg-gray-900/50" bind:this={containerElement}>
		{#if loading}
			<div class="flex justify-center items-center h-full">
				<Spinner className="size-5" />
			</div>
		{:else if error}
			<div class="p-4 m-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
				<p class="text-sm text-red-800 dark:text-red-300 font-medium mb-1">
					{$i18n.t('Failed to render note map')}
				</p>
				<p class="text-xs text-red-600 dark:text-red-400 font-mono">{error}</p>
			</div>
		{:else}
			<svg bind:this={svgElement} class="w-full h-full"></svg>
		{/if}
	</div>

	<!-- Legend -->
	<div class="px-4 py-3 border-t border-gray-100 dark:border-gray-800 bg-white dark:bg-gray-900">
		<div class="flex flex-wrap items-center gap-3 text-xs text-gray-500">
			<span class="flex items-center gap-1.5">
				<span class="w-3 h-3 rounded-full" style="background-color: {nodeColors.current}"></span>
				{$i18n.t('Current')}
			</span>
			<span class="flex items-center gap-1.5">
				<span class="w-3 h-3 rounded-full" style="background-color: {nodeColors.linked}"></span>
				{$i18n.t('Linked')}
			</span>
			<span class="flex items-center gap-1.5">
				<span class="w-3 h-3 rounded-full" style="background-color: {nodeColors.related}"></span>
				{$i18n.t('Related')}
			</span>
			<span class="flex items-center gap-1.5">
				<span class="w-3 h-3 rounded-full" style="background-color: {nodeColors.parent}"></span>
				{$i18n.t('Parent')}
			</span>
		</div>
		<p class="text-xs text-gray-400 mt-2">
			{$i18n.t('Drag nodes to rearrange. Scroll to zoom. Click a node to navigate.')}
		</p>
	</div>
</div>

<style>
	.note-map-panel :global(svg) {
		font-family: system-ui, -apple-system, sans-serif;
	}

	.note-map-panel :global(.nodes circle) {
		transition: transform 0.1s ease-out;
	}

	.note-map-panel :global(.nodes g:hover circle) {
		transform: scale(1.1);
		filter: brightness(1.1);
	}

	.note-map-panel :global(.links line) {
		pointer-events: none;
	}
</style>
