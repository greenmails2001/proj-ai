<script lang="ts">
	/**
	 * ArtifactsPanel.svelte
	 *
	 * Enhanced artifacts panel with two-tab system:
	 * - System Templates: 50+ curated templates with category filters
	 * - Your Artifacts: User-created artifacts grouped by chat session
	 *
	 * Supports:
	 * - Code blocks with syntax highlighting
	 * - Mermaid diagrams
	 * - Tables, JSON/XML documents
	 * - Category filtering (6 categories)
	 * - Starred artifacts
	 * - PostgreSQL backend integration
	 */

	import { slide } from 'svelte/transition';
	import { createEventDispatcher, onMount } from 'svelte';
	import ArtifactDetector from './ArtifactDetector.svelte';
	import CodeArtifact from './CodeArtifact.svelte';
	import DiagramArtifact from './DiagramArtifact.svelte';

	export let messageContent: string = '';
	export let visible: boolean = false;

	const dispatch = createEventDispatcher();

	interface Artifact {
		id: string;
		type: 'code' | 'diagram' | 'table' | 'document' | 'json' | 'xml';
		language?: string;
		title?: string;
		content: string;
		startIndex?: number;
		endIndex?: number;
		// New fields from database
		category?: string;
		tags?: string[];
		chat_id?: string;
		is_system?: boolean;
		is_starred?: boolean;
		preview_url?: string;
		created_at?: number;
		owner_id?: string;
	}

	// Tab state
	type TabType = 'system' | 'user';
	let activeTab: TabType = 'system';

	// Category filter state
	type CategoryType = 'all' | 'learn' | 'life' | 'game' | 'creative' | 'outdoors';
	let selectedCategory: CategoryType = 'all';

	const categories = [
		{ id: 'all', label: 'All', icon: '📦' },
		{ id: 'learn', label: 'Learn something', icon: '📚' },
		{ id: 'life', label: 'Life hacks', icon: '💡' },
		{ id: 'game', label: 'Play a game', icon: '🎮' },
		{ id: 'creative', label: 'Be creative', icon: '🎨' },
		{ id: 'outdoors', label: 'Touch grass', icon: '🌳' }
	];

	// Artifacts from detector (current message)
	let detectedArtifacts: Artifact[] = [];

	// System templates (from database where is_system = true)
	let systemTemplates: Artifact[] = [];

	// User artifacts (from database where is_system = false)
	let userArtifacts: Artifact[] = [];

	let selectedArtifactIndex: number = 0;
	let loading: boolean = false;

	// Load artifacts from backend
	async function loadArtifacts() {
		loading = true;
		try {
			// TODO: Replace with actual API endpoints when backend is ready
			// const response = await fetch('/api/artifacts?is_system=true');
			// systemTemplates = await response.json();

			// const userResponse = await fetch('/api/artifacts?is_system=false');
			// userArtifacts = await response.json();

			// Mock data for now (will be replaced by API)
			systemTemplates = [];
			userArtifacts = [];
		} catch (error) {
			console.error('Failed to load artifacts:', error);
		} finally {
			loading = false;
		}
	}

	// Filter system templates by category
	$: filteredTemplates = selectedCategory === 'all'
		? systemTemplates
		: systemTemplates.filter(t => t.category === selectedCategory);

	// Get current artifacts based on active tab
	$: currentArtifacts = activeTab === 'system'
		? filteredTemplates
		: (detectedArtifacts.length > 0 ? detectedArtifacts : userArtifacts);

	// Handle artifacts detected from current message
	function handleArtifactsDetected(detected: Artifact[]) {
		detectedArtifacts = detected;
		if (detected.length > 0) {
			selectedArtifactIndex = 0;
			// Auto-switch to user tab when artifacts detected
			activeTab = 'user';
			dispatch('artifactsChanged', { hasArtifacts: true, count: detected.length });
		} else {
			dispatch('artifactsChanged', { hasArtifacts: false, count: 0 });
		}
	}

	// Select artifact
	function selectArtifact(index: number) {
		selectedArtifactIndex = index;
	}

	// Select category
	function selectCategory(category: CategoryType) {
		selectedCategory = category;
		selectedArtifactIndex = 0;
	}

	// Switch tab
	function switchTab(tab: TabType) {
		activeTab = tab;
		selectedArtifactIndex = 0;
		if (tab === 'system') {
			selectedCategory = 'all';
		}
	}

	// Close panel
	function closePanel() {
		visible = false;
	}

	// Toggle panel
	export function togglePanel() {
		visible = !visible;
	}

	// Get selected artifact
	$: selectedArtifact = currentArtifacts[selectedArtifactIndex];

	// Export has artifacts flag
	export function hasArtifacts() {
		return detectedArtifacts.length > 0 || systemTemplates.length > 0 || userArtifacts.length > 0;
	}

	// Load artifacts on mount
	onMount(() => {
		loadArtifacts();
	});
</script>

<!-- Artifact Detector (hidden, logic only) -->
<ArtifactDetector content={messageContent} onArtifactsDetected={handleArtifactsDetected} />

<!-- Artifacts Panel -->
{#if visible}
	<div class="artifacts-panel" transition:slide={{ duration: 300 }}>
		<!-- Panel Header -->
		<div class="panel-header">
			<div class="panel-title">
				<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
					<path d="M9 9L15 15" stroke-width="2" stroke-linecap="round" />
					<path d="M15 9L9 15" stroke-width="2" stroke-linecap="round" />
				</svg>
				<span>Artifacts</span>
			</div>
			<button class="close-btn" on:click={closePanel} title="Close panel">
				<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<path d="M18 6L6 18M6 6L18 18" stroke-width="2" stroke-linecap="round" />
				</svg>
			</button>
		</div>

		<!-- Tab Navigation -->
		<div class="tab-navigation">
			<button
				class="nav-tab"
				class:active={activeTab === 'system'}
				on:click={() => switchTab('system')}
			>
				<span class="tab-icon">🏛️</span>
				<span>System Templates</span>
				<span class="tab-count">{systemTemplates.length}</span>
			</button>
			<button
				class="nav-tab"
				class:active={activeTab === 'user'}
				on:click={() => switchTab('user')}
			>
				<span class="tab-icon">👤</span>
				<span>Your Artifacts</span>
				<span class="tab-count">{detectedArtifacts.length > 0 ? detectedArtifacts.length : userArtifacts.length}</span>
			</button>
		</div>

		<!-- Category Filters (only for System Templates) -->
		{#if activeTab === 'system'}
			<div class="category-filters">
				{#each categories as category}
					<button
						class="category-btn"
						class:active={selectedCategory === category.id}
						on:click={() => selectCategory(category.id)}
						title={category.label}
					>
						<span class="category-icon">{category.icon}</span>
						<span class="category-label">{category.label}</span>
					</button>
				{/each}
			</div>
		{/if}

		<!-- Artifact List (if multiple) -->
		{#if currentArtifacts.length > 1}
			<div class="artifact-tabs">
				{#each currentArtifacts as artifact, index}
					<button
						class="tab-btn"
						class:active={selectedArtifactIndex === index}
						on:click={() => selectArtifact(index)}
					>
						<span class="tab-icon">
							{#if artifact.type === 'code' || artifact.type === 'json' || artifact.type === 'xml'}
								💻
							{:else if artifact.type === 'diagram'}
								📊
							{:else if artifact.type === 'table'}
								📋
							{:else if artifact.type === 'document'}
								📄
							{:else}
								📦
							{/if}
						</span>
						<span class="tab-label">{artifact.title || `Artifact ${index + 1}`}</span>
						{#if artifact.is_starred}
							<span class="star-icon">⭐</span>
						{/if}
					</button>
				{/each}
			</div>
		{/if}

		<!-- Artifact Content -->
		<div class="panel-content">
			{#if loading}
				<div class="loading-state">
					<div class="spinner"></div>
					<p>Loading artifacts...</p>
				</div>
			{:else if currentArtifacts.length === 0}
				<div class="empty-state">
					{#if activeTab === 'system'}
						<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
							<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
							<path d="M12 8v8M8 12h8" stroke-width="2" stroke-linecap="round" />
						</svg>
						<h3>No system templates found</h3>
						<p>System templates will appear here once they are added to the database.</p>
					{:else}
						<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
							<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
							<path d="M9 9L15 15M15 9L9 15" stroke-width="2" stroke-linecap="round" />
						</svg>
						<h3>No artifacts yet</h3>
						<p>Artifacts from your conversations will appear here.</p>
					{/if}
				</div>
			{:else if selectedArtifact}
				{#if selectedArtifact.type === 'diagram'}
					<DiagramArtifact
						id={selectedArtifact.id}
						title={selectedArtifact.title || 'Diagram'}
						content={selectedArtifact.content}
					/>
				{:else}
					<CodeArtifact
						id={selectedArtifact.id}
						language={selectedArtifact.language || 'plaintext'}
						title={selectedArtifact.title || 'Code'}
						content={selectedArtifact.content}
					/>
				{/if}
			{/if}
		</div>
	</div>
{/if}

<style>
	.artifacts-panel {
		position: fixed;
		right: 0;
		top: 0;
		bottom: 0;
		width: 50%;
		max-width: 800px;
		background: var(--color-bg-primary, #ffffff);
		border-left: 1px solid var(--color-border-light, #e4e4e7);
		box-shadow: -4px 0 12px rgba(0, 0, 0, 0.1);
		z-index: 1000;
		display: flex;
		flex-direction: column;
		overflow: hidden;
	}

	.theme-claude .artifacts-panel {
		background: var(--color-bg-primary, #ffffff);
		border-left-color: var(--color-border-light, #e5e1da);
	}

	.panel-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 20px;
		background: var(--color-bg-secondary, #f4f4f5);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .panel-header {
		background: var(--color-bg-secondary, #f8f7f5);
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.panel-title {
		display: flex;
		align-items: center;
		gap: 10px;
		font-weight: 600;
		font-size: 1rem;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .panel-title {
		color: var(--color-text-primary, #1a1818);
	}

	.panel-title svg {
		color: var(--color-accent-primary, #d946ef);
	}

	.theme-claude .panel-title svg {
		color: var(--color-accent-primary, #d97706);
	}

	/* Tab Navigation */
	.tab-navigation {
		display: flex;
		gap: 4px;
		padding: 12px 16px;
		background: var(--color-bg-secondary, #f4f4f5);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .tab-navigation {
		background: var(--color-bg-secondary, #f8f7f5);
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.nav-tab {
		display: flex;
		align-items: center;
		gap: 8px;
		padding: 8px 16px;
		background: transparent;
		border: none;
		border-radius: 8px;
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.theme-claude .nav-tab {
		color: var(--color-text-secondary, #57534e);
	}

	.nav-tab:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
	}

	.theme-claude .nav-tab:hover {
		background: var(--color-bg-tertiary, #f0ede8);
	}

	.nav-tab.active {
		background: var(--color-accent-primary, #d946ef);
		color: white;
	}

	.theme-claude .nav-tab.active {
		background: var(--color-accent-primary, #d97706);
	}

	.nav-tab .tab-icon {
		font-size: 1rem;
	}

	.nav-tab .tab-count {
		margin-left: auto;
		padding: 2px 8px;
		background: rgba(255, 255, 255, 0.2);
		border-radius: 12px;
		font-size: 0.75rem;
		font-weight: 600;
	}

	.nav-tab:not(.active) .tab-count {
		background: var(--color-bg-tertiary, #e4e4e7);
		color: var(--color-text-tertiary, #71717a);
	}

	/* Category Filters */
	.category-filters {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		padding: 12px 16px;
		background: var(--color-bg-secondary, #f4f4f5);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .category-filters {
		background: var(--color-bg-secondary, #f8f7f5);
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.category-btn {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 6px 12px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 20px;
		font-size: 0.813rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.theme-claude .category-btn {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
		color: var(--color-text-secondary, #57534e);
	}

	.category-btn:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
		border-color: var(--color-border-medium, #d4d4d8);
	}

	.theme-claude .category-btn:hover {
		background: var(--color-bg-tertiary, #f0ede8);
		border-color: var(--color-border-medium, #d1ccc3);
	}

	.category-btn.active {
		background: var(--color-accent-primary, #d946ef);
		border-color: var(--color-accent-primary, #d946ef);
		color: white;
	}

	.theme-claude .category-btn.active {
		background: var(--color-accent-primary, #d97706);
		border-color: var(--color-accent-primary, #d97706);
	}

	.category-icon {
		font-size: 1rem;
	}

	.category-label {
		white-space: nowrap;
	}

	.close-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		background: transparent;
		border: none;
		border-radius: 6px;
		cursor: pointer;
		color: var(--color-text-tertiary, #71717a);
		transition: all 0.2s ease;
	}

	.theme-claude .close-btn {
		color: var(--color-text-tertiary, #6b6560);
	}

	.close-btn:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .close-btn:hover {
		background: var(--color-bg-tertiary, #e5e1da);
		color: var(--color-text-primary, #1a1818);
	}

	.artifact-tabs {
		display: flex;
		gap: 4px;
		padding: 12px 16px;
		background: var(--color-bg-secondary, #f4f4f5);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
		overflow-x: auto;
	}

	.theme-claude .artifact-tabs {
		background: var(--color-bg-secondary, #f8f7f5);
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.tab-btn {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 8px 14px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 8px;
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		cursor: pointer;
		transition: all 0.2s ease;
		white-space: nowrap;
	}

	.theme-claude .tab-btn {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
		color: var(--color-text-secondary, #57534e);
	}

	.tab-btn:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
		border-color: var(--color-border-medium, #d4d4d8);
	}

	.theme-claude .tab-btn:hover {
		background: var(--color-bg-tertiary, #f0ede8);
		border-color: var(--color-border-medium, #d1ccc3);
	}

	.tab-btn.active {
		background: var(--color-accent-primary, #d946ef);
		border-color: var(--color-accent-primary, #d946ef);
		color: white;
	}

	.theme-claude .tab-btn.active {
		background: var(--color-accent-primary, #d97706);
		border-color: var(--color-accent-primary, #d97706);
	}

	.tab-icon {
		font-size: 16px;
	}

	.tab-label {
		max-width: 150px;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.star-icon {
		margin-left: 4px;
		font-size: 12px;
	}

	.panel-content {
		flex: 1;
		overflow-y: auto;
		padding: 20px;
		background: var(--color-bg-primary, #ffffff);
	}

	/* Loading State */
	.loading-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 60px 20px;
		text-align: center;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 3px solid var(--color-border-light, #e4e4e7);
		border-top-color: var(--color-accent-primary, #d946ef);
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
		margin-bottom: 16px;
	}

	.theme-claude .spinner {
		border-color: var(--color-border-light, #e5e1da);
		border-top-color: var(--color-accent-primary, #d97706);
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.loading-state p {
		color: var(--color-text-tertiary, #71717a);
		font-size: 0.875rem;
	}

	/* Empty State */
	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 60px 20px;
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

	.theme-claude .panel-content {
		background: var(--color-bg-primary, #ffffff);
	}

	/* Scrollbar styling */
	.panel-content::-webkit-scrollbar {
		width: 10px;
	}

	.panel-content::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f4f4f5);
	}

	.panel-content::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d4d4d8);
		border-radius: 5px;
	}

	.theme-claude .panel-content::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.theme-claude .panel-content::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d1ccc3);
	}

	/* Responsive */
	@media (max-width: 1024px) {
		.artifacts-panel {
			width: 100%;
			max-width: 100%;
		}
	}

	@media (max-width: 768px) {
		.panel-header {
			padding: 12px 16px;
		}

		.panel-content {
			padding: 16px;
		}

		.tab-label {
			display: none;
		}
	}
</style>
