<script lang="ts">
	/**
	 * Frame B - Artifact Detail Panel
	 *
	 * Hiển thị chi tiết artifact bên phải màn hình với:
	 * - Markdown/Code rendering
	 * - Copy dropdown menu
	 * - Multi-format download (PDF, MD, MMD, XLSX, DOCX, PPT)
	 * - Resizable width
	 */

	import { onMount, createEventDispatcher } from 'svelte';
	import { marked } from 'marked';

	const dispatch = createEventDispatcher();

	// Props
	export let visible = false;
	export let artifact: {
		id: string;
		title: string;
		type: string;
		language?: string;
		content: string;
	} | null = null;

	// State
	let panelWidth = 500; // Default width in pixels (wider for better content viewing)
	let isResizing = false;
	let showCopyMenu = false;
	let showDownloadMenu = false;
	let viewMode: 'preview' | 'code' = 'preview'; // Toggle between rendered view and source code

	// Min/max constraints
	const MIN_WIDTH = 350;
	const MAX_WIDTH = Math.min(1000, typeof window !== 'undefined' ? window.innerWidth * 0.7 : 1000);

	// Resizable panel logic
	function handleMouseDown(e: MouseEvent) {
		isResizing = true;
		e.preventDefault();
		document.body.style.cursor = 'col-resize';
		document.body.style.userSelect = 'none';
	}

	function handleMouseMove(e: MouseEvent) {
		if (!isResizing) return;

		// Calculate new width from right edge
		const newWidth = window.innerWidth - e.clientX;
		if (newWidth >= MIN_WIDTH && newWidth <= MAX_WIDTH) {
			panelWidth = newWidth;
			// Save preference to localStorage
			localStorage.setItem('artifact_panel_width', String(newWidth));
		}
	}

	function handleMouseUp() {
		if (isResizing) {
			isResizing = false;
			document.body.style.cursor = '';
			document.body.style.userSelect = '';
		}
	}

	onMount(() => {
		// Load saved width preference
		const savedWidth = localStorage.getItem('artifact_panel_width');
		if (savedWidth) {
			const parsed = parseInt(savedWidth, 10);
			if (parsed >= MIN_WIDTH && parsed <= MAX_WIDTH) {
				panelWidth = parsed;
			}
		}

		window.addEventListener('mousemove', handleMouseMove);
		window.addEventListener('mouseup', handleMouseUp);

		return () => {
			window.removeEventListener('mousemove', handleMouseMove);
			window.removeEventListener('mouseup', handleMouseUp);
		};
	});

	// Close panel
	function closePanel() {
		visible = false;
		dispatch('close');
	}

	// Copy functions
	function copyToClipboard(format: string) {
		if (!artifact) return;

		let textToCopy = artifact.content;

		switch (format) {
			case 'plain':
				textToCopy = artifact.content;
				break;
			case 'markdown':
				textToCopy = `# ${artifact.title}\n\n${artifact.content}`;
				break;
			case 'code':
				textToCopy = `\`\`\`${artifact.language || 'text'}\n${artifact.content}\n\`\`\``;
				break;
		}

		navigator.clipboard.writeText(textToCopy).then(() => {
			console.log('✅ Copied to clipboard:', format);
			showCopyMenu = false;
		});
	}

	// Download functions
	function downloadFile(format: string) {
		if (!artifact) return;

		const filename = `${artifact.title.replace(/\s+/g, '_')}.${format}`;
		let content = artifact.content;
		let mimeType = 'text/plain';

		switch (format) {
			case 'md':
				content = `# ${artifact.title}\n\n${artifact.content}`;
				mimeType = 'text/markdown';
				break;

			case 'mmd':
				// Mermaid diagram
				mimeType = 'text/plain';
				break;

			case 'html':
				content = `<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>${artifact.title}</title>
</head>
<body>
${artifact.content}
</body>
</html>`;
				mimeType = 'text/html';
				break;

			case 'json':
				content = JSON.stringify({
					title: artifact.title,
					type: artifact.type,
					language: artifact.language,
					content: artifact.content
				}, null, 2);
				mimeType = 'application/json';
				break;

			case 'pdf':
				// PDF generation (basic implementation)
				// For production, use jsPDF or similar library
				alert('PDF export sẽ được implement với jsPDF library');
				return;

			case 'xlsx':
				alert('Excel export sẽ được implement với xlsx library');
				return;

			case 'docx':
				alert('Word export sẽ được implement với docx library');
				return;

			case 'ppt':
				alert('PowerPoint export sẽ được implement với pptxgen library');
				return;
		}

		// Create download
		const blob = new Blob([content], { type: mimeType });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = filename;
		a.click();
		URL.revokeObjectURL(url);

		showDownloadMenu = false;
	}

	// Get available export formats based on artifact type
	$: availableFormats = getAvailableFormats(artifact?.type);

	function getAvailableFormats(type?: string): string[] {
		if (!type) return ['md', 'pdf'];

		const formatMap: Record<string, string[]> = {
			'document': ['md', 'pdf', 'docx'],
			'diagram': ['mmd', 'pdf', 'png'],
			'table': ['xlsx', 'csv', 'pdf'],
			'html': ['html', 'pdf'],
			'react': ['jsx', 'pdf'],
			'code': ['md', 'pdf'],
			'config': ['json', 'yaml', 'pdf'],
			'style': ['css', 'scss', 'pdf'],
		};

		return formatMap[type] || ['md', 'pdf'];
	}

	// Render content based on type
	$: renderedContent = renderContent(artifact);

	function renderContent(art: typeof artifact): string {
		if (!art) return '';

		switch (art.type) {
			case 'document':
			case 'markdown':
				return marked(art.content);

			case 'html':
				return art.content; // Raw HTML

			case 'code':
			case 'config':
			case 'style':
				return `<pre><code class="language-${art.language || 'text'}">${escapeHtml(art.content)}</code></pre>`;

			case 'diagram':
				// Mermaid rendering
				return `<div class="mermaid">${art.content}</div>`;

			default:
				return `<pre>${escapeHtml(art.content)}</pre>`;
		}
	}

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
</script>

<!-- Frame B - Detail Panel -->
{#if visible && artifact}
	<div
		class="artifact-detail-panel fixed top-0 right-0 h-full z-50
		       bg-white dark:bg-gray-900
		       border-l-2 border-gray-300 dark:border-gray-700
		       shadow-2xl
		       flex flex-col
		       transition-all duration-300"
		style="width: {panelWidth}px;"
	>
		<!-- Resize Handle (Left Edge) - Drag to resize Frame A/B split -->
		<div
			class="resize-handle absolute top-0 left-0 w-2 h-full cursor-col-resize
			       bg-gradient-to-r from-gray-300 to-transparent dark:from-gray-600
			       hover:from-blue-500 hover:to-blue-400/50 dark:hover:from-blue-500
			       active:from-blue-600 active:to-blue-500/50
			       transition-all duration-150
			       flex items-center justify-center"
			class:resizing={isResizing}
			on:mousedown={handleMouseDown}
			title="Kéo để điều chỉnh kích thước"
		>
			<div class="resize-dots flex flex-col gap-1 opacity-50 hover:opacity-100">
				<div class="w-1 h-1 rounded-full bg-gray-500 dark:bg-gray-400"></div>
				<div class="w-1 h-1 rounded-full bg-gray-500 dark:bg-gray-400"></div>
				<div class="w-1 h-1 rounded-full bg-gray-500 dark:bg-gray-400"></div>
			</div>
		</div>

		<!-- Header -->
		<div class="flex items-center justify-between px-4 py-3
		            bg-gradient-to-r from-blue-50 to-purple-50
		            dark:from-blue-900/20 dark:to-purple-900/20
		            border-b border-gray-200 dark:border-gray-700">
			<div class="flex items-center gap-2">
				<div class="text-blue-600 dark:text-blue-400 text-lg">📦</div>
				<div>
					<div class="text-sm font-semibold text-gray-900 dark:text-gray-100">
						{artifact.title}
					</div>
					<div class="text-xs text-gray-600 dark:text-gray-400">
						Type: {artifact.type}
						{#if artifact.language}
							• Language: {artifact.language}
						{/if}
					</div>
				</div>
			</div>

			<!-- View Mode Toggle + Close Button -->
			<div class="flex items-center gap-2">
				<!-- Code/Preview Toggle (Claude.ai style) -->
				<div class="flex bg-gray-100 dark:bg-gray-800 rounded-lg p-0.5">
					<button
						type="button"
						class="px-3 py-1 text-xs font-medium rounded-md transition-colors
						       {viewMode === 'preview'
						         ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
						         : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
						on:click={() => viewMode = 'preview'}
					>
						👁️ Preview
					</button>
					<button
						type="button"
						class="px-3 py-1 text-xs font-medium rounded-md transition-colors
						       {viewMode === 'code'
						         ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
						         : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'}"
						on:click={() => viewMode = 'code'}
					>
						💻 Code
					</button>
				</div>

				<!-- Close Button -->
				<button
					type="button"
					class="p-1.5 text-gray-600 dark:text-gray-400
					       hover:bg-gray-200 dark:hover:bg-gray-700
					       rounded transition-colors"
					on:click={closePanel}
					title="Close panel"
				>
					✕
				</button>
			</div>
		</div>

		<!-- Content Area -->
		<div class="flex-1 overflow-y-auto p-4 bg-white dark:bg-gray-900">
			{#if viewMode === 'preview'}
				<!-- Rendered preview -->
				<div class="prose dark:prose-invert max-w-none">
					{@html renderedContent}
				</div>
			{:else}
				<!-- Source code view -->
				<div class="font-mono text-sm">
					<pre class="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 overflow-x-auto whitespace-pre-wrap break-all"><code>{artifact.content}</code></pre>
				</div>
			{/if}
		</div>

		<!-- Action Bar -->
		<div class="border-t border-gray-200 dark:border-gray-700 p-3
		            bg-gray-50 dark:bg-gray-800
		            flex gap-2">

			<!-- Copy Dropdown -->
			<div class="relative">
				<button
					type="button"
					class="px-3 py-1.5 text-sm font-medium
					       bg-blue-600 hover:bg-blue-700
					       text-white rounded-lg
					       flex items-center gap-1
					       transition-colors"
					on:click={() => showCopyMenu = !showCopyMenu}
				>
					📋 Copy
					<span class="text-xs">{showCopyMenu ? '▲' : '▼'}</span>
				</button>

				{#if showCopyMenu}
					<div class="absolute bottom-full left-0 mb-2
					            bg-white dark:bg-gray-800
					            border border-gray-300 dark:border-gray-600
					            rounded-lg shadow-xl
					            min-w-[200px]
					            z-10">
						<button
							type="button"
							class="w-full px-4 py-2 text-sm text-left
							       hover:bg-gray-100 dark:hover:bg-gray-700
							       first:rounded-t-lg"
							on:click={() => copyToClipboard('plain')}
						>
							📄 Copy as Plain Text
						</button>
						<button
							type="button"
							class="w-full px-4 py-2 text-sm text-left
							       hover:bg-gray-100 dark:hover:bg-gray-700"
							on:click={() => copyToClipboard('markdown')}
						>
							📝 Copy as Markdown
						</button>
						<button
							type="button"
							class="w-full px-4 py-2 text-sm text-left
							       hover:bg-gray-100 dark:hover:bg-gray-700
							       last:rounded-b-lg"
							on:click={() => copyToClipboard('code')}
						>
							💻 Copy as Code Block
						</button>
					</div>
				{/if}
			</div>

			<!-- Download Dropdown -->
			<div class="relative">
				<button
					type="button"
					class="px-3 py-1.5 text-sm font-medium
					       bg-gray-600 hover:bg-gray-700
					       text-white rounded-lg
					       flex items-center gap-1
					       transition-colors"
					on:click={() => showDownloadMenu = !showDownloadMenu}
				>
					💾 Download
					<span class="text-xs">{showDownloadMenu ? '▲' : '▼'}</span>
				</button>

				{#if showDownloadMenu}
					<div class="absolute bottom-full left-0 mb-2
					            bg-white dark:bg-gray-800
					            border border-gray-300 dark:border-gray-600
					            rounded-lg shadow-xl
					            min-w-[220px]
					            z-10">
						{#each availableFormats as format}
							<button
								type="button"
								class="w-full px-4 py-2 text-sm text-left
								       hover:bg-gray-100 dark:hover:bg-gray-700
								       first:rounded-t-lg last:rounded-b-lg
								       flex items-center justify-between"
								on:click={() => downloadFile(format)}
							>
								<span>
									{#if format === 'md'}
										📝 Download as Markdown
									{:else if format === 'pdf'}
										📕 Download as PDF
									{:else if format === 'mmd'}
										📊 Download as Mermaid
									{:else if format === 'xlsx'}
										📗 Download as Excel
									{:else if format === 'docx'}
										📘 Download as Word
									{:else if format === 'ppt'}
										📙 Download as PowerPoint
									{:else if format === 'html'}
										🌐 Download as HTML
									{:else if format === 'json'}
										📋 Download as JSON
									{:else}
										📄 Download as {format.toUpperCase()}
									{/if}
								</span>
								<span class="text-xs text-gray-500">.{format}</span>
							</button>
						{/each}
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- No overlay - Frame A stays fully visible (Claude.ai behavior) -->
	<!-- User can still interact with chat while Frame B is open -->
{/if}

<style>
	/* Prose styling for rendered content */
	.prose {
		font-size: 0.875rem;
		line-height: 1.6;
	}

	.prose h1 {
		font-size: 1.5rem;
		font-weight: 700;
		margin-top: 1rem;
		margin-bottom: 0.5rem;
	}

	.prose h2 {
		font-size: 1.25rem;
		font-weight: 600;
		margin-top: 1rem;
		margin-bottom: 0.5rem;
	}

	.prose p {
		margin-top: 0.5rem;
		margin-bottom: 0.5rem;
	}

	.prose pre {
		background-color: #f5f5f5;
		border-radius: 0.375rem;
		padding: 1rem;
		overflow-x: auto;
	}

	.dark .prose pre {
		background-color: #1f2937;
	}

	.prose code {
		background-color: #f5f5f5;
		border-radius: 0.25rem;
		padding: 0.125rem 0.375rem;
		font-size: 0.875em;
	}

	.dark .prose code {
		background-color: #374151;
	}

	/* Resize cursor */
	.cursor-col-resize {
		cursor: col-resize;
	}

	/* Smooth resize animation */
	.artifact-detail-panel {
		transition: width 0.05s ease-out;
	}

	/* Resize handle styles */
	.resize-handle {
		z-index: 10;
	}

	.resize-handle.resizing {
		background: linear-gradient(to right, #3b82f6, rgba(59, 130, 246, 0.3));
	}

	.resize-handle:hover .resize-dots {
		opacity: 1;
	}
</style>
