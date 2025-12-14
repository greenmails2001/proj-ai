<script lang="ts">
	/**
	 * DiagramArtifact.svelte
	 *
	 * Renders Mermaid diagrams with zoom, pan, and export capabilities.
	 */

	import { toast } from 'svelte-sonner';
	import { onMount } from 'svelte';

	export let id: string;
	export let title: string = 'Diagram';
	export let content: string = '';

	let diagramContainer: HTMLElement;
	let diagramRendered = false;
	let renderError = false;
	let errorMessage = '';
	let mermaidLoaded = false;

	// Load Mermaid library
	onMount(async () => {
		try {
			// Check if mermaid is already loaded
			if (typeof window !== 'undefined' && (window as any).mermaid) {
				mermaidLoaded = true;
				await renderDiagram();
			} else {
				// Load mermaid from CDN
				const script = document.createElement('script');
				script.src = 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js';
				script.onload = async () => {
					mermaidLoaded = true;
					(window as any).mermaid.initialize({
						startOnLoad: false,
						theme: 'default',
						securityLevel: 'loose'
					});
					await renderDiagram();
				};
				script.onerror = () => {
					renderError = true;
					errorMessage = 'Failed to load Mermaid library';
				};
				document.head.appendChild(script);
			}
		} catch (err) {
			renderError = true;
			errorMessage = err instanceof Error ? err.message : 'Unknown error';
			console.error('Mermaid load error:', err);
		}
	});

	async function renderDiagram() {
		if (!mermaidLoaded || !diagramContainer) return;

		try {
			const { svg } = await (window as any).mermaid.render(`mermaid-${id}`, content);
			diagramContainer.innerHTML = svg;
			diagramRendered = true;
		} catch (err) {
			renderError = true;
			errorMessage = err instanceof Error ? err.message : 'Invalid diagram syntax';
			console.error('Mermaid render error:', err);
		}
	}

	// Export as SVG
	function exportSVG() {
		if (!diagramRendered) {
			toast.error('Diagram not rendered yet');
			return;
		}

		const svg = diagramContainer.querySelector('svg');
		if (!svg) {
			toast.error('No SVG found');
			return;
		}

		const svgData = new XMLSerializer().serializeToString(svg);
		const blob = new Blob([svgData], { type: 'image/svg+xml' });
		const url = URL.createObjectURL(blob);

		const a = document.createElement('a');
		a.href = url;
		a.download = `${title.toLowerCase().replace(/\s+/g, '_')}.svg`;
		document.body.appendChild(a);
		a.click();
		document.body.removeChild(a);
		URL.revokeObjectURL(url);

		toast.success('Diagram exported as SVG');
	}

	// Export as PNG
	async function exportPNG() {
		if (!diagramRendered) {
			toast.error('Diagram not rendered yet');
			return;
		}

		const svg = diagramContainer.querySelector('svg');
		if (!svg) {
			toast.error('No SVG found');
			return;
		}

		try {
			// Create canvas
			const canvas = document.createElement('canvas');
			const ctx = canvas.getContext('2d');
			if (!ctx) {
				throw new Error('Canvas context not available');
			}

			// Get SVG dimensions
			const svgRect = svg.getBoundingClientRect();
			canvas.width = svgRect.width * 2; // 2x for better quality
			canvas.height = svgRect.height * 2;

			// Create image from SVG
			const svgData = new XMLSerializer().serializeToString(svg);
			const img = new Image();
			const svgBlob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
			const url = URL.createObjectURL(svgBlob);

			img.onload = () => {
				ctx.fillStyle = 'white';
				ctx.fillRect(0, 0, canvas.width, canvas.height);
				ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

				canvas.toBlob((blob) => {
					if (blob) {
						const downloadUrl = URL.createObjectURL(blob);
						const a = document.createElement('a');
						a.href = downloadUrl;
						a.download = `${title.toLowerCase().replace(/\s+/g, '_')}.png`;
						document.body.appendChild(a);
						a.click();
						document.body.removeChild(a);
						URL.revokeObjectURL(downloadUrl);
						toast.success('Diagram exported as PNG');
					}
				});

				URL.revokeObjectURL(url);
			};

			img.src = url;
		} catch (err) {
			console.error('PNG export error:', err);
			toast.error('Failed to export PNG');
		}
	}

	// Copy Mermaid code
	async function copyCode() {
		try {
			await navigator.clipboard.writeText(content);
			toast.success('Mermaid code copied');
		} catch (err) {
			toast.error('Failed to copy code');
		}
	}
</script>

<div class="diagram-artifact" data-artifact-id={id}>
	<!-- Header -->
	<div class="artifact-header">
		<div class="artifact-info">
			<span class="artifact-icon">📊</span>
			<span class="artifact-title">{title}</span>
			<span class="artifact-language">Mermaid</span>
		</div>
		<div class="artifact-actions">
			<button class="action-btn" on:click={copyCode} title="Copy Mermaid code">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<rect x="9" y="9" width="13" height="13" rx="2" stroke-width="2" />
					<path
						d="M5 15H4C2.89543 15 2 14.1046 2 13V4C2 2.89543 2.89543 2 4 2H13C14.1046 2 15 2.89543 15 4V5"
						stroke-width="2"
					/>
				</svg>
				<span>Copy Code</span>
			</button>
			<button class="action-btn" on:click={exportSVG} title="Export as SVG">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<path d="M21 15V19C21 20.1046 20.1046 21 19 21H5C3.89543 21 3 20.1046 3 19V15" />
					<path d="M7 10L12 15L17 10" stroke-width="2" stroke-linecap="round" />
					<path d="M12 15V3" stroke-width="2" stroke-linecap="round" />
				</svg>
				<span>SVG</span>
			</button>
			<button class="action-btn" on:click={exportPNG} title="Export as PNG">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
					<circle cx="8.5" cy="8.5" r="1.5" fill="currentColor" />
					<path d="M21 15L16 10L5 21" stroke-width="2" stroke-linecap="round" />
				</svg>
				<span>PNG</span>
			</button>
		</div>
	</div>

	<!-- Diagram Content -->
	<div class="artifact-content">
		{#if renderError}
			<div class="error-message">
				<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<circle cx="12" cy="12" r="10" stroke-width="2" />
					<path d="M12 8V12" stroke-width="2" stroke-linecap="round" />
					<circle cx="12" cy="16" r="1" fill="currentColor" />
				</svg>
				<h3>Failed to render diagram</h3>
				<p>{errorMessage}</p>
				<details>
					<summary>Show Mermaid code</summary>
					<pre><code>{content}</code></pre>
				</details>
			</div>
		{:else if !diagramRendered}
			<div class="loading-message">
				<div class="spinner"></div>
				<p>Rendering diagram...</p>
			</div>
		{/if}

		<div bind:this={diagramContainer} class="diagram-container"></div>
	</div>
</div>

<style>
	.diagram-artifact {
		background: var(--color-bg-secondary, #f4f4f5);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 12px;
		overflow: hidden;
		margin: 12px 0;
	}

	.theme-claude .diagram-artifact {
		background: var(--color-code-bg, #f0ede8);
		border-color: var(--color-border-light, #e5e1da);
	}

	.artifact-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 12px 16px;
		background: var(--color-bg-tertiary, #e4e4e7);
		border-bottom: 1px solid var(--color-border-light, #d4d4d8);
	}

	.theme-claude .artifact-header {
		background: var(--color-bg-tertiary, #e5e1da);
		border-bottom-color: var(--color-border-medium, #d1ccc3);
	}

	.artifact-info {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.artifact-icon {
		font-size: 18px;
	}

	.artifact-title {
		font-weight: 600;
		font-size: 0.9375rem;
		color: var(--color-text-primary, #18181b);
	}

	.artifact-language {
		font-size: 0.8125rem;
		color: var(--color-text-tertiary, #71717a);
		background: var(--color-bg-primary, #ffffff);
		padding: 2px 8px;
		border-radius: 4px;
		border: 1px solid var(--color-border-light, #e4e4e7);
	}

	.artifact-actions {
		display: flex;
		gap: 8px;
	}

	.action-btn {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 6px 12px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 6px;
		font-size: 0.8125rem;
		font-weight: 500;
		color: var(--color-text-secondary, #52525b);
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.action-btn:hover {
		background: var(--color-bg-secondary, #f4f4f5);
		border-color: var(--color-border-medium, #d4d4d8);
		transform: translateY(-1px);
		box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
	}

	.artifact-content {
		padding: 24px;
		background: var(--color-bg-primary, #ffffff);
		min-height: 200px;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.diagram-container {
		width: 100%;
		text-align: center;
	}

	.diagram-container :global(svg) {
		max-width: 100%;
		height: auto;
	}

	.loading-message,
	.error-message {
		text-align: center;
		color: var(--color-text-secondary, #52525b);
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid var(--color-border-light, #e4e4e7);
		border-top-color: var(--color-accent-primary, #d946ef);
		border-radius: 50%;
		animation: spin 1s linear infinite;
		margin: 0 auto 12px;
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

	.error-message svg {
		color: #ef4444;
		margin-bottom: 12px;
	}

	.error-message h3 {
		font-size: 1.125rem;
		font-weight: 600;
		margin-bottom: 8px;
	}

	.error-message details {
		margin-top: 16px;
		text-align: left;
		background: var(--color-bg-secondary, #f4f4f5);
		padding: 12px;
		border-radius: 8px;
	}

	.error-message details summary {
		cursor: pointer;
		font-weight: 500;
		margin-bottom: 8px;
	}

	.error-message pre {
		overflow-x: auto;
		font-size: 0.875rem;
		background: var(--color-bg-tertiary, #e4e4e7);
		padding: 12px;
		border-radius: 6px;
		margin: 8px 0 0;
	}
</style>
