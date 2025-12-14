<script lang="ts">
	/**
	 * SystemTemplates.svelte
	 *
	 * Grid display of 50+ curated system templates.
	 * Templates are organized by category:
	 * - Learn something (tutorials, courses, explanations)
	 * - Life hacks (productivity, health, finance)
	 * - Play a game (interactive games, puzzles)
	 * - Be creative (art, music, writing tools)
	 * - Touch grass (outdoor activities, nature)
	 *
	 * Features:
	 * - Responsive grid (3 columns on desktop, 2 on tablet, 1 on mobile)
	 * - Template preview cards with icons
	 * - Click to use template
	 * - Star/favorite templates
	 * - Search/filter by name
	 */

	import { createEventDispatcher } from 'svelte';

	export let templates: Artifact[] = [];
	export let category: string = 'all';
	export let searchQuery: string = '';

	const dispatch = createEventDispatcher();

	interface Artifact {
		id: string;
		name: string;
		description: string;
		type: 'code' | 'diagram' | 'table' | 'document' | 'html' | 'react';
		language?: string;
		content: string;
		category: string;
		tags: string[];
		is_system: boolean;
		is_starred?: boolean;
		preview_url?: string;
		icon?: string;
	}

	// Filter templates based on category and search
	$: filteredTemplates = templates.filter((template) => {
		const matchesCategory = category === 'all' || template.category === category;
		const matchesSearch =
			searchQuery === '' ||
			template.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
			template.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
			template.tags.some((tag) => tag.toLowerCase().includes(searchQuery.toLowerCase()));
		return matchesCategory && matchesSearch;
	});

	// Get category icon
	function getCategoryIcon(cat: string): string {
		const icons: Record<string, string> = {
			learn: '📚',
			life: '💡',
			game: '🎮',
			creative: '🎨',
			outdoors: '🌳',
			all: '📦'
		};
		return icons[cat] || '📦';
	}

	// Get type icon
	function getTypeIcon(type: string): string {
		const icons: Record<string, string> = {
			code: '💻',
			diagram: '📊',
			table: '📋',
			document: '📄',
			html: '🌐',
			react: '⚛️',
			json: '🔖',
			xml: '📝'
		};
		return icons[type] || '📦';
	}

	// Handle template click
	function handleTemplateClick(template: Artifact) {
		dispatch('select', template);
	}

	// Handle star toggle
	function handleStarToggle(template: Artifact, event: Event) {
		event.stopPropagation();
		dispatch('toggleStar', template);
	}
</script>

<!-- System Templates Grid -->
<div class="templates-container">
	{#if filteredTemplates.length === 0}
		<div class="empty-state">
			<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
				<circle cx="11" cy="11" r="8" stroke-width="2" />
				<path d="m21 21-4.35-4.35" stroke-width="2" stroke-linecap="round" />
			</svg>
			<h3>No templates found</h3>
			<p>
				{#if searchQuery}
					Try adjusting your search query
				{:else}
					No templates available in this category
				{/if}
			</p>
		</div>
	{:else}
		<div class="templates-grid">
			{#each filteredTemplates as template (template.id)}
				<div class="template-card" on:click={() => handleTemplateClick(template)}>
					<!-- Template Icon/Preview -->
					<div class="template-icon">
						{#if template.preview_url}
							<img src={template.preview_url} alt={template.name} />
						{:else}
							<span class="icon-fallback">
								{template.icon || getTypeIcon(template.type)}
							</span>
						{/if}
					</div>

					<!-- Template Info -->
					<div class="template-info">
						<h4 class="template-name">{template.name}</h4>
						<p class="template-description">{template.description}</p>

						<!-- Template Meta -->
						<div class="template-meta">
							<span class="category-badge">
								{getCategoryIcon(template.category)}
								{template.category}
							</span>
							<span class="type-badge">
								{getTypeIcon(template.type)}
								{template.language || template.type}
							</span>
						</div>

						<!-- Template Tags -->
						{#if template.tags && template.tags.length > 0}
							<div class="template-tags">
								{#each template.tags.slice(0, 3) as tag}
									<span class="tag">{tag}</span>
								{/each}
								{#if template.tags.length > 3}
									<span class="tag-more">+{template.tags.length - 3}</span>
								{/if}
							</div>
						{/if}
					</div>

					<!-- Star Button -->
					<button
						class="star-btn"
						class:starred={template.is_starred}
						on:click={(e) => handleStarToggle(template, e)}
						title={template.is_starred ? 'Remove from favorites' : 'Add to favorites'}
					>
						{#if template.is_starred}
							⭐
						{:else}
							☆
						{/if}
					</button>
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.templates-container {
		width: 100%;
		height: 100%;
		overflow-y: auto;
		padding: 20px;
	}

	/* Grid Layout */
	.templates-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
		gap: 16px;
	}

	/* Template Card */
	.template-card {
		position: relative;
		display: flex;
		flex-direction: column;
		padding: 16px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 12px;
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.theme-claude .template-card {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
	}

	.template-card:hover {
		border-color: var(--color-accent-primary, #d946ef);
		box-shadow: 0 4px 12px rgba(217, 70, 239, 0.1);
		transform: translateY(-2px);
	}

	.theme-claude .template-card:hover {
		border-color: var(--color-accent-primary, #d97706);
		box-shadow: 0 4px 12px rgba(217, 119, 6, 0.1);
	}

	/* Template Icon */
	.template-icon {
		width: 100%;
		height: 120px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: var(--color-bg-secondary, #f4f4f5);
		border-radius: 8px;
		margin-bottom: 12px;
		overflow: hidden;
	}

	.theme-claude .template-icon {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.template-icon img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	.icon-fallback {
		font-size: 48px;
	}

	/* Template Info */
	.template-info {
		flex: 1;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.template-name {
		margin: 0;
		font-size: 1rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
		line-height: 1.4;
	}

	.theme-claude .template-name {
		color: var(--color-text-primary, #1a1818);
	}

	.template-description {
		margin: 0;
		font-size: 0.875rem;
		color: var(--color-text-secondary, #52525b);
		line-height: 1.5;
		overflow: hidden;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
	}

	.theme-claude .template-description {
		color: var(--color-text-secondary, #57534e);
	}

	/* Template Meta */
	.template-meta {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
		margin-top: 4px;
	}

	.category-badge,
	.type-badge {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		padding: 4px 8px;
		background: var(--color-bg-tertiary, #e4e4e7);
		border-radius: 6px;
		font-size: 0.75rem;
		font-weight: 500;
		color: var(--color-text-tertiary, #71717a);
		text-transform: capitalize;
	}

	.theme-claude .category-badge,
	.theme-claude .type-badge {
		background: var(--color-bg-tertiary, #e5e1da);
		color: var(--color-text-tertiary, #6b6560);
	}

	/* Template Tags */
	.template-tags {
		display: flex;
		gap: 6px;
		flex-wrap: wrap;
		margin-top: 4px;
	}

	.tag {
		padding: 3px 8px;
		background: rgba(217, 70, 239, 0.1);
		border-radius: 4px;
		font-size: 0.688rem;
		font-weight: 500;
		color: var(--color-accent-primary, #d946ef);
	}

	.theme-claude .tag {
		background: rgba(217, 119, 6, 0.1);
		color: var(--color-accent-primary, #d97706);
	}

	.tag-more {
		padding: 3px 8px;
		background: var(--color-bg-tertiary, #e4e4e7);
		border-radius: 4px;
		font-size: 0.688rem;
		font-weight: 500;
		color: var(--color-text-tertiary, #71717a);
	}

	.theme-claude .tag-more {
		background: var(--color-bg-tertiary, #e5e1da);
		color: var(--color-text-tertiary, #6b6560);
	}

	/* Star Button */
	.star-btn {
		position: absolute;
		top: 12px;
		right: 12px;
		width: 32px;
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 8px;
		font-size: 1.25rem;
		cursor: pointer;
		transition: all 0.2s ease;
		z-index: 10;
	}

	.theme-claude .star-btn {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
	}

	.star-btn:hover {
		background: var(--color-bg-secondary, #f4f4f5);
		border-color: var(--color-border-medium, #d4d4d8);
		transform: scale(1.1);
	}

	.theme-claude .star-btn:hover {
		background: var(--color-bg-secondary, #f8f7f5);
		border-color: var(--color-border-medium, #d1ccc3);
	}

	.star-btn.starred {
		background: rgba(255, 215, 0, 0.1);
		border-color: #ffd700;
	}

	/* Empty State */
	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 80px 20px;
		text-align: center;
	}

	.empty-state svg {
		margin-bottom: 20px;
		color: var(--color-text-tertiary, #71717a);
		opacity: 0.5;
	}

	.empty-state h3 {
		margin: 0 0 8px 0;
		font-size: 1.125rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .empty-state h3 {
		color: var(--color-text-primary, #1a1818);
	}

	.empty-state p {
		margin: 0;
		font-size: 0.875rem;
		color: var(--color-text-tertiary, #71717a);
		max-width: 300px;
	}

	/* Scrollbar */
	.templates-container::-webkit-scrollbar {
		width: 10px;
	}

	.templates-container::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f4f4f5);
	}

	.templates-container::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d4d4d8);
		border-radius: 5px;
	}

	.theme-claude .templates-container::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.theme-claude .templates-container::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d1ccc3);
	}

	/* Responsive */
	@media (max-width: 768px) {
		.templates-grid {
			grid-template-columns: 1fr;
		}

		.templates-container {
			padding: 16px;
		}

		.template-card {
			padding: 12px;
		}

		.template-icon {
			height: 100px;
		}
	}

	@media (min-width: 769px) and (max-width: 1024px) {
		.templates-grid {
			grid-template-columns: repeat(2, 1fr);
		}
	}
</style>
