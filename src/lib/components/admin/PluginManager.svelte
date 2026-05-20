<script lang="ts">
	/**
	 * Plugin Manager Component
	 *
	 * Admin interface for managing file preview plugins.
	 * Similar to VS Code/Cursor extension management.
	 */
	import { onMount, getContext } from 'svelte';
	import { getPluginRegistry, registerBuiltInPlugins, type ViewerPlugin } from '$lib/plugins';

	const i18n = getContext('i18n');

	let plugins: ViewerPlugin[] = [];
	let registry = getPluginRegistry();

	// Filter/search
	let searchQuery = '';
	let filterEnabled: 'all' | 'enabled' | 'disabled' = 'all';

	// Stats
	$: stats = registry.getStats();

	// Filtered plugins
	$: filteredPlugins = plugins.filter((p) => {
		// Search filter
		if (searchQuery) {
			const query = searchQuery.toLowerCase();
			const matchesName = p.meta.name.toLowerCase().includes(query);
			const matchesExt = p.meta.extensions.some((e) => e.includes(query));
			if (!matchesName && !matchesExt) return false;
		}

		// Enabled filter
		if (filterEnabled === 'enabled' && !registry.isEnabled(p.meta.id)) return false;
		if (filterEnabled === 'disabled' && registry.isEnabled(p.meta.id)) return false;

		return true;
	});

	const loadPlugins = () => {
		// Ensure built-in plugins are registered
		if (registry.getAll().length === 0) {
			registerBuiltInPlugins();
		}
		plugins = registry.getAll();
	};

	const togglePlugin = (pluginId: string) => {
		const current = registry.isEnabled(pluginId);
		registry.setEnabled(pluginId, !current);
		// Force reactivity
		plugins = [...plugins];
	};

	onMount(() => {
		loadPlugins();
	});
</script>

<div class="plugin-manager">
	<!-- Header -->
	<div class="header">
		<div class="title-section">
			<h2>{$i18n?.t?.('File Preview Plugins') || 'File Preview Plugins'}</h2>
			<p class="subtitle">
				{$i18n?.t?.('Manage viewers for different file types') ||
					'Manage viewers for different file types'}
			</p>
		</div>

		<div class="stats">
			<div class="stat">
				<span class="stat-value">{stats.total}</span>
				<span class="stat-label">{$i18n?.t?.('Total') || 'Total'}</span>
			</div>
			<div class="stat">
				<span class="stat-value">{stats.enabled}</span>
				<span class="stat-label">{$i18n?.t?.('Enabled') || 'Enabled'}</span>
			</div>
			<div class="stat">
				<span class="stat-value">{stats.extensions}</span>
				<span class="stat-label">{$i18n?.t?.('File Types') || 'File Types'}</span>
			</div>
		</div>
	</div>

	<!-- Filters -->
	<div class="filters">
		<div class="search-box">
			<svg class="search-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
				/>
			</svg>
			<input
				type="text"
				bind:value={searchQuery}
				placeholder={$i18n?.t?.('Search plugins or file types...') ||
					'Search plugins or file types...'}
				class="search-input"
			/>
		</div>

		<div class="filter-tabs">
			<button
				class="filter-tab"
				class:active={filterEnabled === 'all'}
				on:click={() => (filterEnabled = 'all')}
			>
				{$i18n?.t?.('All') || 'All'}
			</button>
			<button
				class="filter-tab"
				class:active={filterEnabled === 'enabled'}
				on:click={() => (filterEnabled = 'enabled')}
			>
				{$i18n?.t?.('Enabled') || 'Enabled'}
			</button>
			<button
				class="filter-tab"
				class:active={filterEnabled === 'disabled'}
				on:click={() => (filterEnabled = 'disabled')}
			>
				{$i18n?.t?.('Disabled') || 'Disabled'}
			</button>
		</div>
	</div>

	<!-- Plugin List -->
	<div class="plugin-list">
		{#each filteredPlugins as plugin (plugin.meta.id)}
			{@const isEnabled = registry.isEnabled(plugin.meta.id)}
			<div class="plugin-card" class:disabled={!isEnabled}>
				<div class="plugin-icon">{plugin.meta.icon || '📄'}</div>

				<div class="plugin-info">
					<div class="plugin-header">
						<h3 class="plugin-name">{plugin.meta.name}</h3>
						<span class="plugin-version">v{plugin.meta.version}</span>
						{#if plugin.meta.builtIn}
							<span class="badge built-in">{$i18n?.t?.('Built-in') || 'Built-in'}</span>
						{/if}
					</div>
					<p class="plugin-description">{plugin.meta.description}</p>
					<div class="plugin-extensions">
						{#each plugin.meta.extensions.slice(0, 8) as ext}
							<span class="extension-badge">.{ext}</span>
						{/each}
						{#if plugin.meta.extensions.length > 8}
							<span class="extension-more">+{plugin.meta.extensions.length - 8} more</span>
						{/if}
					</div>
				</div>

				<div class="plugin-actions">
					<label class="toggle">
						<input
							type="checkbox"
							checked={isEnabled}
							on:change={() => togglePlugin(plugin.meta.id)}
						/>
						<span class="toggle-slider" />
					</label>
				</div>
			</div>
		{/each}

		{#if filteredPlugins.length === 0}
			<div class="empty-state">
				<span class="empty-icon">🔌</span>
				<p>{$i18n?.t?.('No plugins found') || 'No plugins found'}</p>
			</div>
		{/if}
	</div>

	<!-- Info Footer -->
	<div class="info-footer">
		<p>
			💡 {$i18n?.t?.('Plugins are loaded from CDN on first use. Disabled plugins will show download-only fallback.') ||
				'Plugins are loaded from CDN on first use. Disabled plugins will show download-only fallback.'}
		</p>
	</div>
</div>

<style>
	.plugin-manager {
		padding: 1.5rem;
		max-width: 900px;
	}

	.header {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		margin-bottom: 1.5rem;
		gap: 1rem;
		flex-wrap: wrap;
	}

	.title-section h2 {
		font-size: 1.25rem;
		font-weight: 600;
		color: var(--color-gray-900, #111827);
		margin: 0;
	}

	:global(.dark) .title-section h2 {
		color: white;
	}

	.subtitle {
		font-size: 0.875rem;
		color: var(--color-gray-500, #6b7280);
		margin-top: 0.25rem;
	}

	.stats {
		display: flex;
		gap: 1.5rem;
	}

	.stat {
		text-align: center;
	}

	.stat-value {
		display: block;
		font-size: 1.5rem;
		font-weight: 700;
		color: var(--color-blue-600, #2563eb);
	}

	.stat-label {
		font-size: 0.75rem;
		color: var(--color-gray-500, #6b7280);
		text-transform: uppercase;
	}

	.filters {
		display: flex;
		gap: 1rem;
		margin-bottom: 1rem;
		flex-wrap: wrap;
	}

	.search-box {
		flex: 1;
		min-width: 200px;
		position: relative;
	}

	.search-icon {
		position: absolute;
		left: 0.75rem;
		top: 50%;
		transform: translateY(-50%);
		width: 1rem;
		height: 1rem;
		color: var(--color-gray-400, #9ca3af);
	}

	.search-input {
		width: 100%;
		padding: 0.5rem 0.75rem 0.5rem 2.25rem;
		border: 1px solid var(--color-gray-300, #d1d5db);
		border-radius: 8px;
		font-size: 0.875rem;
		background: white;
		color: var(--color-gray-900, #111827);
	}

	:global(.dark) .search-input {
		background: var(--color-gray-800, #1f2937);
		border-color: var(--color-gray-600, #4b5563);
		color: white;
	}

	.search-input:focus {
		outline: none;
		border-color: var(--color-blue-500, #3b82f6);
		box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
	}

	.filter-tabs {
		display: flex;
		gap: 0.25rem;
		background: var(--color-gray-100, #f3f4f6);
		padding: 0.25rem;
		border-radius: 8px;
	}

	:global(.dark) .filter-tabs {
		background: var(--color-gray-800, #1f2937);
	}

	.filter-tab {
		padding: 0.375rem 0.75rem;
		border: none;
		background: transparent;
		font-size: 0.8125rem;
		color: var(--color-gray-600, #4b5563);
		border-radius: 6px;
		cursor: pointer;
		transition: all 0.2s;
	}

	:global(.dark) .filter-tab {
		color: var(--color-gray-400, #9ca3af);
	}

	.filter-tab:hover {
		color: var(--color-gray-900, #111827);
	}

	:global(.dark) .filter-tab:hover {
		color: white;
	}

	.filter-tab.active {
		background: white;
		color: var(--color-gray-900, #111827);
		box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
	}

	:global(.dark) .filter-tab.active {
		background: var(--color-gray-700, #374151);
		color: white;
	}

	.plugin-list {
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.plugin-card {
		display: flex;
		align-items: flex-start;
		gap: 1rem;
		padding: 1rem;
		background: white;
		border: 1px solid var(--color-gray-200, #e5e7eb);
		border-radius: 12px;
		transition: all 0.2s;
	}

	:global(.dark) .plugin-card {
		background: var(--color-gray-800, #1f2937);
		border-color: var(--color-gray-700, #374151);
	}

	.plugin-card:hover {
		border-color: var(--color-blue-500, #3b82f6);
	}

	.plugin-card.disabled {
		opacity: 0.6;
	}

	.plugin-icon {
		font-size: 2rem;
		flex-shrink: 0;
	}

	.plugin-info {
		flex: 1;
		min-width: 0;
	}

	.plugin-header {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		flex-wrap: wrap;
	}

	.plugin-name {
		font-size: 0.9375rem;
		font-weight: 600;
		color: var(--color-gray-900, #111827);
		margin: 0;
	}

	:global(.dark) .plugin-name {
		color: white;
	}

	.plugin-version {
		font-size: 0.75rem;
		color: var(--color-gray-400, #9ca3af);
	}

	.badge {
		font-size: 0.6875rem;
		padding: 0.125rem 0.375rem;
		border-radius: 4px;
		font-weight: 500;
	}

	.badge.built-in {
		background: var(--color-blue-100, #dbeafe);
		color: var(--color-blue-700, #1d4ed8);
	}

	:global(.dark) .badge.built-in {
		background: var(--color-blue-900, #1e3a8a);
		color: var(--color-blue-300, #93c5fd);
	}

	.plugin-description {
		font-size: 0.8125rem;
		color: var(--color-gray-600, #4b5563);
		margin: 0.25rem 0 0.5rem;
	}

	:global(.dark) .plugin-description {
		color: var(--color-gray-400, #9ca3af);
	}

	.plugin-extensions {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem;
	}

	.extension-badge {
		font-size: 0.6875rem;
		padding: 0.125rem 0.375rem;
		background: var(--color-gray-100, #f3f4f6);
		color: var(--color-gray-600, #4b5563);
		border-radius: 4px;
		font-family: monospace;
	}

	:global(.dark) .extension-badge {
		background: var(--color-gray-700, #374151);
		color: var(--color-gray-300, #d1d5db);
	}

	.extension-more {
		font-size: 0.6875rem;
		color: var(--color-gray-400, #9ca3af);
		padding: 0.125rem 0.375rem;
	}

	.plugin-actions {
		flex-shrink: 0;
	}

	/* Toggle Switch */
	.toggle {
		position: relative;
		display: inline-block;
		width: 44px;
		height: 24px;
	}

	.toggle input {
		opacity: 0;
		width: 0;
		height: 0;
	}

	.toggle-slider {
		position: absolute;
		cursor: pointer;
		inset: 0;
		background: var(--color-gray-300, #d1d5db);
		border-radius: 24px;
		transition: 0.3s;
	}

	:global(.dark) .toggle-slider {
		background: var(--color-gray-600, #4b5563);
	}

	.toggle-slider::before {
		position: absolute;
		content: '';
		height: 18px;
		width: 18px;
		left: 3px;
		bottom: 3px;
		background: white;
		border-radius: 50%;
		transition: 0.3s;
	}

	.toggle input:checked + .toggle-slider {
		background: var(--color-blue-600, #2563eb);
	}

	.toggle input:checked + .toggle-slider::before {
		transform: translateX(20px);
	}

	.empty-state {
		text-align: center;
		padding: 3rem 1rem;
		color: var(--color-gray-500, #6b7280);
	}

	.empty-icon {
		font-size: 3rem;
		display: block;
		margin-bottom: 0.5rem;
	}

	.info-footer {
		margin-top: 1.5rem;
		padding: 1rem;
		background: var(--color-blue-50, #eff6ff);
		border-radius: 8px;
		font-size: 0.8125rem;
		color: var(--color-blue-700, #1d4ed8);
	}

	:global(.dark) .info-footer {
		background: var(--color-blue-900, #1e3a8a);
		color: var(--color-blue-200, #bfdbfe);
	}
</style>
