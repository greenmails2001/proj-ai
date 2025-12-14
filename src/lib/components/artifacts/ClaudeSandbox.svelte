<script lang="ts">
	/**
	 * Claude Sandbox - iframe Renderer with Auto-Resize
	 *
	 * Purpose: Render HTML artifacts in sandboxed iframe
	 * Location: /u01/apps/n9/sources/webui-source/src/lib/components/artifacts/ClaudeSandbox.svelte
	 *
	 * Features:
	 * - Sandboxed iframe execution
	 * - Auto-resize based on content height
	 * - Configurable sandbox permissions
	 * - postMessage communication
	 */

	import { onMount } from 'svelte';
	import type { Artifact } from '$lib/utils/artifacts';

	export let artifact: Artifact;
	export let allowSameOrigin: boolean = false;
	export let allowForms: boolean = false;

	let iframeElement: HTMLIFrameElement;
	let iframeHeight: number = 400;

	// Build sandbox attribute
	$: sandboxAttr = buildSandboxAttr(allowSameOrigin, allowForms);

	// Inject height detection script into HTML
	$: enhancedHTML = injectHeightDetectionScript(artifact.content);

	function buildSandboxAttr(sameOrigin: boolean, forms: boolean): string {
		let attrs = ['allow-scripts'];

		if (sameOrigin) {
			attrs.push('allow-same-origin');
		}

		if (forms) {
			attrs.push('allow-forms');
		}

		return attrs.join(' ');
	}

	// Inject both height detection script and transparent background style
	function injectHeightDetectionScript(html: string): string {
		// CSS for transparent background (matches Frame B)
		const style = `
<style>
/* Match Frame B background - transparent base */
html, body {
	background: transparent !important;
	margin: 0;
	padding: 8px;
}
/* Dark mode detection via prefers-color-scheme */
@media (prefers-color-scheme: dark) {
	html, body {
		color: #e5e7eb;
	}
}
</style>
		`;

		const script = `
<script` + `>
// Auto-resize iframe to content height
(function() {
	function sendHeight() {
		const height = Math.max(
			document.documentElement.scrollHeight,
			document.documentElement.offsetHeight,
			document.body.scrollHeight,
			document.body.offsetHeight
		);
		window.parent.postMessage({ type: 'resize', height: height }, '*');
	}

	// Send height on load
	if (document.readyState === 'complete') {
		sendHeight();
	} else {
		window.addEventListener('load', sendHeight);
	}

	// Send height on DOM changes
	const observer = new MutationObserver(sendHeight);
	observer.observe(document.body, {
		childList: true,
		subtree: true,
		attributes: true
	});

	// Send height on window resize
	window.addEventListener('resize', sendHeight);
})();
</script` + `>
		`;

		// Insert style in <head> and script before </body>
		let result = html;

		// Add style to head
		if (result.includes('</head>')) {
			result = result.replace('</head>', style + '</head>');
		} else if (result.includes('<body')) {
			result = result.replace('<body', style + '<body');
		} else {
			result = style + result;
		}

		// Add script before </body> or at end
		if (result.includes('</body>')) {
			result = result.replace('</body>', script + '</body>');
		} else {
			result = result + script;
		}

		return result;
	}

	// Debounce timer to prevent rapid resize loops
	let resizeDebounceTimer: ReturnType<typeof setTimeout> | null = null;
	let lastHeight = 0;

	// Maximum iframe height to prevent infinite growth
	const MAX_IFRAME_HEIGHT = 2000;
	const MIN_IFRAME_HEIGHT = 100;

	function handleIframeMessage(event: MessageEvent) {
		// Security: Verify message origin (optional)
		// if (event.origin !== 'expected-origin') return;

		if (event.data && event.data.type === 'resize') {
			const newHeight = event.data.height;

			// Ignore if height hasn't changed significantly (within 5px)
			if (Math.abs(newHeight - lastHeight) < 5) {
				return;
			}

			// Debounce rapid resize events
			if (resizeDebounceTimer) {
				clearTimeout(resizeDebounceTimer);
			}

			resizeDebounceTimer = setTimeout(() => {
				// Clamp height within bounds
				const clampedHeight = Math.max(MIN_IFRAME_HEIGHT, Math.min(MAX_IFRAME_HEIGHT, newHeight + 20));
				iframeHeight = clampedHeight;
				lastHeight = newHeight;
			}, 50);
		}
	}

	onMount(() => {
		// Listen for postMessage from iframe
		window.addEventListener('message', handleIframeMessage);

		return () => {
			window.removeEventListener('message', handleIframeMessage);
			// Cleanup debounce timer
			if (resizeDebounceTimer) {
				clearTimeout(resizeDebounceTimer);
			}
		};
	});
</script>

<div class="claude-sandbox-container w-full">
	<iframe
		bind:this={iframeElement}
		title={artifact.title}
		srcdoc={enhancedHTML}
		sandbox={sandboxAttr}
		referrerpolicy="no-referrer"
		loading="lazy"
		class="w-full border-0 rounded-lg"
		style="height: {iframeHeight}px; min-height: 100px;"
	></iframe>
</div>

<style>
	.claude-sandbox-container {
		position: relative;
		overflow: hidden;
	}

	iframe {
		display: block;
		transition: height 0.2s ease-out;
	}
</style>
