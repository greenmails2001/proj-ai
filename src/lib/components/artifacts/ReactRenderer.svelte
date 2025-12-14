<script lang="ts">
	/**
	 * React Renderer - Renders React/JSX components in a sandbox
	 * Uses a CDN-based React runtime for isolated execution
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { onMount } from 'svelte';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	let iframeRef: HTMLIFrameElement;
	let error: string | null = null;
	let viewMode: 'preview' | 'code' = 'preview';

	$: if (iframeRef && viewMode === 'preview') {
		renderReactComponent();
	}

	function renderReactComponent() {
		if (!iframeRef) return;

		const bgColor = darkMode ? '#1f2937' : '#ffffff';
		const textColor = darkMode ? '#f3f4f6' : '#1f2937';
		const userCode = artifact.content;

		// Create a sandboxed HTML document with React
		// Note: Using string concatenation to avoid Svelte parsing script tags
		const htmlContent = '<!DOCTYPE html>' +
			'<html>' +
			'<head>' +
			'<meta charset="UTF-8">' +
			'<meta name="viewport" content="width=device-width, initial-scale=1.0">' +
			'<scr' + 'ipt src="https://unpkg.com/react@18/umd/react.development.js" crossorigin><\/scr' + 'ipt>' +
			'<scr' + 'ipt src="https://unpkg.com/react-dom@18/umd/react-dom.development.js" crossorigin><\/scr' + 'ipt>' +
			'<scr' + 'ipt src="https://unpkg.com/@babel/standalone/babel.min.js"><\/scr' + 'ipt>' +
			'<style>' +
			'* { box-sizing: border-box; margin: 0; padding: 0; }' +
			'body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; padding: 16px; background: ' + bgColor + '; color: ' + textColor + '; }' +
			'.error { color: #ef4444; padding: 16px; background: #fef2f2; border-radius: 8px; font-family: monospace; white-space: pre-wrap; }' +
			'</style>' +
			'</head>' +
			'<body>' +
			'<div id="root"></div>' +
			'<scr' + 'ipt type="text/babel">' +
			'try {' +
			userCode +
			'const componentName = Object.keys(window).find(key => typeof window[key] === "function" && /^[A-Z]/.test(key) && key !== "React" && key !== "ReactDOM");' +
			'if (componentName) { const Component = window[componentName]; const root = ReactDOM.createRoot(document.getElementById("root")); root.render(React.createElement(Component)); }' +
			'else { document.getElementById("root").innerHTML = "<div class=\\"error\\">No React component found to render</div>"; }' +
			'} catch (e) { document.getElementById("root").innerHTML = "<div class=\\"error\\">" + e.message + "</div>"; }' +
			'<\/scr' + 'ipt>' +
			'</body>' +
			'</html>';

		iframeRef.srcdoc = htmlContent;
	}
</script>

<div class="react-renderer h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-2 bg-gradient-to-r from-cyan-500 to-blue-600 text-white">
		<div class="flex items-center gap-2">
			<span class="text-lg">⚛️</span>
			<span class="font-medium">{artifact.title || 'React Component'}</span>
		</div>

		<!-- View toggle -->
		<div class="flex items-center gap-1 bg-white/20 rounded-lg p-0.5">
			<button
				class="px-2 py-1 text-xs rounded-md transition-colors
				       {viewMode === 'preview' ? 'bg-white text-blue-600' : 'text-white/80 hover:text-white'}"
				on:click={() => viewMode = 'preview'}
			>
				Preview
			</button>
			<button
				class="px-2 py-1 text-xs rounded-md transition-colors
				       {viewMode === 'code' ? 'bg-white text-blue-600' : 'text-white/80 hover:text-white'}"
				on:click={() => viewMode = 'code'}
			>
				Code
			</button>
		</div>
	</div>

	<!-- Content -->
	<div class="flex-1 overflow-hidden">
		{#if viewMode === 'preview'}
			<iframe
				bind:this={iframeRef}
				class="w-full h-full border-0"
				sandbox="allow-scripts"
				title="React Component Preview"
			></iframe>
		{:else}
			<pre class="h-full overflow-auto p-4 m-0 text-sm font-mono
			           bg-[#1e1e1e] text-gray-100">{artifact.content}</pre>
		{/if}
	</div>
</div>
