<script lang="ts">
	/**
	 * SVG Renderer - Renders SVG artifacts
	 */
	import type { Artifact } from '$lib/utils/artifacts';

	export let artifact: Artifact;
	export let darkMode: boolean = false;
</script>

<div class="svg-renderer p-4 flex items-center justify-center min-h-[200px] bg-white dark:bg-gray-800 rounded-lg">
	{@html artifact.content}
</div>

<style>
	.svg-renderer :global(svg) {
		max-width: 100%;
		height: auto;
	}
</style>
