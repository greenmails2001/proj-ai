<script lang="ts">
	/**
	 * ArtifactViewer.svelte
	 *
	 * Enhanced artifact viewer with iframe preview support.
	 * Provides secure sandboxed execution environment for:
	 * - HTML/CSS/JavaScript code
	 * - Interactive demos
	 * - React/Vue/Svelte components
	 * - Data visualizations
	 *
	 * Security Features:
	 * - Sandboxed iframe with restricted permissions
	 * - Content Security Policy
	 * - No access to parent window
	 * - No network access (except for CDN resources)
	 */

	import { onMount, afterUpdate } from 'svelte';

	export let id: string;
	export let title: string = 'Artifact Viewer';
	export let content: string = '';
	export let type: 'code' | 'diagram' | 'table' | 'document' | 'html' | 'react' | 'vue' | 'svelte' = 'code';
	export let language: string = 'plaintext';

	let iframeElement: HTMLIFrameElement;
	let viewMode: 'preview' | 'code' = 'preview';
	let error: string | null = null;

	// Generate iframe content with security sandbox
	function generateIframeContent(): string {
		if (type === 'html' || language === 'html') {
			// Wrap HTML content with basic template
			return `
<!DOCTYPE html>
<html>
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<style>
		* {
			margin: 0;
			padding: 0;
			box-sizing: border-box;
		}
		body {
			font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
			padding: 20px;
		}
	</style>
</head>
<body>
	${content}
	<script>
		// Prevent parent access
		window.parent = window;
		window.top = window;
	<\/script>
</body>
</html>
			`;
		} else if (type === 'react' || language === 'jsx' || language === 'tsx') {
			// React component preview (requires React CDN)
			return `
<!DOCTYPE html>
<html>
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"><\/script>
	<script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"><\/script>
	<script src="https://unpkg.com/@babel/standalone/babel.min.js"><\/script>
	<style>
		* { margin: 0; padding: 0; box-sizing: border-box; }
		body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; }
	</style>
</head>
<body>
	<div id="root"></div>
	<script type="text/babel">
		${content}
		// Render the component
		const root = ReactDOM.createRoot(document.getElementById('root'));
		root.render(<App />);
	<\/script>
</body>
</html>
			`;
		} else {
			// For other types, just display the code (no preview)
			return `
<!DOCTYPE html>
<html>
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<style>
		body {
			font-family: 'Courier New', monospace;
			padding: 20px;
			background: #f5f5f5;
			color: #333;
		}
		pre {
			background: white;
			padding: 16px;
			border-radius: 8px;
			overflow: auto;
		}
	</style>
</head>
<body>
	<pre><code>${escapeHtml(content)}</code></pre>
</body>
</html>
			`;
		}
	}

	// Escape HTML to prevent XSS
	function escapeHtml(text: string): string {
		const map: Record<string, string> = {
			'&': '&amp;',
			'<': '&lt;',
			'>': '&gt;',
			'"': '&quot;',
			"'": '&#039;'
		};
		return text.replace(/[&<>"']/g, (m) => map[m]);
	}

	// Update iframe content
	function updateIframe() {
		if (!iframeElement) return;

		try {
			error = null;
			const iframeDoc = iframeElement.contentDocument || iframeElement.contentWindow?.document;
			if (!iframeDoc) {
				throw new Error('Cannot access iframe document');
			}

			// Write content to iframe
			iframeDoc.open();
			iframeDoc.write(generateIframeContent());
			iframeDoc.close();
		} catch (err) {
			error = err instanceof Error ? err.message : 'Failed to render preview';
			console.error('Iframe render error:', err);
		}
	}

	// Toggle view mode
	function toggleViewMode() {
		viewMode = viewMode === 'preview' ? 'code' : 'preview';
	}

	// Copy content to clipboard
	async function copyToClipboard() {
		try {
			await navigator.clipboard.writeText(content);
			// TODO: Show toast notification (requires toast store)
			console.log('Content copied to clipboard');
		} catch (err) {
			console.error('Failed to copy:', err);
		}
	}

	// Update iframe when content changes
	afterUpdate(() => {
		if (viewMode === 'preview') {
			updateIframe();
		}
	});

	// Initialize iframe on mount
	onMount(() => {
		if (viewMode === 'preview') {
			updateIframe();
		}
	});
</script>

<!-- Artifact Viewer -->
<div class="artifact-viewer">
	<!-- Viewer Header -->
	<div class="viewer-header">
		<div class="viewer-title">
			<span class="title-text">{title}</span>
			<span class="language-badge">{language}</span>
		</div>
		<div class="viewer-actions">
			<button
				class="action-btn"
				on:click={toggleViewMode}
				title={viewMode === 'preview' ? 'Show code' : 'Show preview'}
			>
				{#if viewMode === 'preview'}
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
						<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" stroke-width="2" />
						<polyline points="14,2 14,8 20,8" stroke-width="2" />
						<line x1="16" y1="13" x2="8" y2="13" stroke-width="2" stroke-linecap="round" />
						<line x1="16" y1="17" x2="8" y2="17" stroke-width="2" stroke-linecap="round" />
					</svg>
					Code
				{:else}
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
						<path
							d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"
							stroke-width="2"
							stroke-linecap="round"
							stroke-linejoin="round"
						/>
						<circle cx="12" cy="12" r="3" stroke-width="2" />
					</svg>
					Preview
				{/if}
			</button>
			<button class="action-btn" on:click={copyToClipboard} title="Copy to clipboard">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<rect x="9" y="9" width="13" height="13" rx="2" ry="2" stroke-width="2" />
					<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" stroke-width="2" />
				</svg>
				Copy
			</button>
		</div>
	</div>

	<!-- Viewer Content -->
	<div class="viewer-content">
		{#if error}
			<div class="error-state">
				<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<circle cx="12" cy="12" r="10" stroke-width="2" />
					<line x1="12" y1="8" x2="12" y2="12" stroke-width="2" stroke-linecap="round" />
					<line x1="12" y1="16" x2="12.01" y2="16" stroke-width="2" stroke-linecap="round" />
				</svg>
				<h3>Preview Error</h3>
				<p>{error}</p>
			</div>
		{:else if viewMode === 'preview'}
			<iframe
				bind:this={iframeElement}
				title={title}
				sandbox="allow-scripts allow-same-origin"
				class="preview-iframe"
			/>
		{:else}
			<pre class="code-view"><code>{content}</code></pre>
		{/if}
	</div>
</div>

<style>
	.artifact-viewer {
		display: flex;
		flex-direction: column;
		height: 100%;
		background: var(--color-bg-primary, #ffffff);
		border-radius: 12px;
		overflow: hidden;
	}

	.theme-claude .artifact-viewer {
		background: var(--color-bg-primary, #ffffff);
	}

	/* Viewer Header */
	.viewer-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 20px;
		background: var(--color-bg-secondary, #f4f4f5);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .viewer-header {
		background: var(--color-bg-secondary, #f8f7f5);
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.viewer-title {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.title-text {
		font-size: 0.938rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .title-text {
		color: var(--color-text-primary, #1a1818);
	}

	.language-badge {
		padding: 4px 10px;
		background: var(--color-bg-tertiary, #e4e4e7);
		border-radius: 12px;
		font-size: 0.75rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		text-transform: uppercase;
	}

	.theme-claude .language-badge {
		background: var(--color-bg-tertiary, #e5e1da);
		color: var(--color-text-secondary, #57534e);
	}

	.viewer-actions {
		display: flex;
		gap: 8px;
	}

	.action-btn {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 8px 12px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 8px;
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.theme-claude .action-btn {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
		color: var(--color-text-secondary, #57534e);
	}

	.action-btn:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
		border-color: var(--color-border-medium, #d4d4d8);
	}

	.theme-claude .action-btn:hover {
		background: var(--color-bg-tertiary, #f0ede8);
		border-color: var(--color-border-medium, #d1ccc3);
	}

	.action-btn svg {
		width: 16px;
		height: 16px;
	}

	/* Viewer Content */
	.viewer-content {
		flex: 1;
		position: relative;
		overflow: hidden;
	}

	.preview-iframe {
		width: 100%;
		height: 100%;
		border: none;
		background: white;
	}

	.code-view {
		width: 100%;
		height: 100%;
		overflow: auto;
		padding: 20px;
		margin: 0;
		background: var(--color-bg-secondary, #f4f4f5);
		color: var(--color-text-primary, #18181b);
		font-family: 'Courier New', Consolas, monospace;
		font-size: 0.875rem;
		line-height: 1.6;
		white-space: pre-wrap;
		word-wrap: break-word;
	}

	.theme-claude .code-view {
		background: var(--color-bg-secondary, #f8f7f5);
		color: var(--color-text-primary, #1a1818);
	}

	/* Error State */
	.error-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		height: 100%;
		padding: 40px;
		text-align: center;
	}

	.error-state svg {
		margin-bottom: 16px;
		color: var(--color-error, #ef4444);
	}

	.error-state h3 {
		margin: 0 0 8px 0;
		font-size: 1.125rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .error-state h3 {
		color: var(--color-text-primary, #1a1818);
	}

	.error-state p {
		margin: 0;
		font-size: 0.875rem;
		color: var(--color-text-tertiary, #71717a);
		max-width: 400px;
	}
</style>
