<script lang="ts">
	/**
	 * JSON Renderer - Renders JSON data with syntax highlighting and tree view
	 */
	import type { Artifact } from '$lib/utils/artifacts';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let viewMode: 'tree' | 'raw' = 'tree';
	let parsedJson: any = null;
	let parseError: string | null = null;
	let expandedPaths: Set<string> = new Set(['$']);

	// Parse JSON content
	$: {
		try {
			parsedJson = JSON.parse(artifact.content);
			parseError = null;
		} catch (e: any) {
			parseError = e.message;
			parsedJson = null;
		}
	}

	function togglePath(path: string) {
		if (expandedPaths.has(path)) {
			expandedPaths.delete(path);
		} else {
			expandedPaths.add(path);
		}
		expandedPaths = expandedPaths;
	}

	function getType(value: any): string {
		if (value === null) return 'null';
		if (Array.isArray(value)) return 'array';
		return typeof value;
	}

	function getTypeColor(type: string): string {
		const colors: Record<string, string> = {
			'string': 'text-green-600 dark:text-green-400',
			'number': 'text-blue-600 dark:text-blue-400',
			'boolean': 'text-purple-600 dark:text-purple-400',
			'null': 'text-gray-500 dark:text-gray-400',
			'object': 'text-orange-600 dark:text-orange-400',
			'array': 'text-cyan-600 dark:text-cyan-400'
		};
		return colors[type] || 'text-gray-600';
	}

	function formatValue(value: any): string {
		const type = getType(value);
		if (type === 'string') return `"${value}"`;
		if (type === 'null') return 'null';
		if (type === 'object') return `{${Object.keys(value).length} keys}`;
		if (type === 'array') return `[${value.length} items]`;
		return String(value);
	}
</script>

<div class="json-renderer h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-2 bg-gray-100 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2">
			<span class="text-lg">📋</span>
			<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
				{artifact.title || 'JSON Data'}
			</span>
		</div>

		<!-- View toggle -->
		<div class="flex items-center gap-1 bg-gray-200 dark:bg-gray-700 rounded-lg p-0.5">
			<button
				class="px-2 py-1 text-xs rounded-md transition-colors
				       {viewMode === 'tree' ? 'bg-white dark:bg-gray-600 shadow-sm' : 'text-gray-600 dark:text-gray-400'}"
				on:click={() => viewMode = 'tree'}
			>
				Tree
			</button>
			<button
				class="px-2 py-1 text-xs rounded-md transition-colors
				       {viewMode === 'raw' ? 'bg-white dark:bg-gray-600 shadow-sm' : 'text-gray-600 dark:text-gray-400'}"
				on:click={() => viewMode = 'raw'}
			>
				Raw
			</button>
		</div>
	</div>

	<!-- Content -->
	<div class="flex-1 overflow-auto p-4">
		{#if parseError}
			<div class="text-red-500 dark:text-red-400 p-4 bg-red-50 dark:bg-red-900/20 rounded-lg">
				<p class="font-medium mb-1">Parse Error</p>
				<p class="text-sm">{parseError}</p>
			</div>
		{:else if viewMode === 'tree' && parsedJson !== null}
			<!-- Tree view -->
			<div class="json-tree font-mono text-sm">
				{#if getType(parsedJson) === 'object'}
					<div class="json-object">
						{#each Object.entries(parsedJson) as [key, value], i}
							{@const path = `$.${key}`}
							{@const type = getType(value)}
							{@const isExpandable = type === 'object' || type === 'array'}
							{@const isExpanded = expandedPaths.has(path)}

							<div class="json-row flex items-start py-0.5">
								{#if isExpandable}
									<button
										class="w-4 h-4 mr-1 text-gray-400 hover:text-gray-600 flex-shrink-0"
										on:click={() => togglePath(path)}
									>
										{isExpanded ? '▼' : '▶'}
									</button>
								{:else}
									<span class="w-4 h-4 mr-1"></span>
								{/if}

								<span class="text-red-600 dark:text-red-400">"{key}"</span>
								<span class="text-gray-500 mx-1">:</span>

								{#if isExpandable && isExpanded}
									<span class="{getTypeColor(type)}">{type === 'array' ? '[' : '{'}</span>
								{:else}
									<span class="{getTypeColor(type)}">{formatValue(value)}</span>
								{/if}
							</div>

							{#if isExpandable && isExpanded}
								<div class="ml-6 border-l border-gray-200 dark:border-gray-700 pl-2">
									{#if type === 'array'}
										{#each value as item, idx}
											<div class="json-row py-0.5">
												<span class="text-gray-400 mr-2">{idx}:</span>
												<span class="{getTypeColor(getType(item))}">{formatValue(item)}</span>
											</div>
										{/each}
									{:else}
										{#each Object.entries(value) as [subKey, subValue]}
											<div class="json-row py-0.5">
												<span class="text-red-600 dark:text-red-400">"{subKey}"</span>
												<span class="text-gray-500 mx-1">:</span>
												<span class="{getTypeColor(getType(subValue))}">{formatValue(subValue)}</span>
											</div>
										{/each}
									{/if}
								</div>
								<div class="{getTypeColor(type)}">{type === 'array' ? ']' : '}'}</div>
							{/if}
						{/each}
					</div>
				{:else}
					<span class="{getTypeColor(getType(parsedJson))}">{formatValue(parsedJson)}</span>
				{/if}
			</div>
		{:else}
			<!-- Raw view -->
			<pre class="text-sm font-mono bg-gray-50 dark:bg-gray-800 p-4 rounded-lg overflow-auto
			           text-gray-700 dark:text-gray-300">{JSON.stringify(parsedJson, null, 2)}</pre>
		{/if}
	</div>
</div>

<style>
	.json-tree {
		line-height: 1.5;
	}
</style>
