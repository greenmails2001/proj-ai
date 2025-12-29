<script lang="ts">
	/**
	 * AG Grid Community - Enterprise Features Documentation
	 *
	 * Beautiful documentation page showcasing 108+ cell renderers and enterprise-like features
	 * implemented using AG Grid Community (free) instead of Enterprise ($1,895/dev).
	 */
	import { onMount } from 'svelte';
	import { marked } from 'marked';
	import hljs from 'highlight.js/lib/core';
	import typescript from 'highlight.js/lib/languages/typescript';
	import javascript from 'highlight.js/lib/languages/javascript';
	import bash from 'highlight.js/lib/languages/bash';
	import 'highlight.js/styles/github-dark.css';

	// Register languages
	hljs.registerLanguage('typescript', typescript);
	hljs.registerLanguage('javascript', javascript);
	hljs.registerLanguage('bash', bash);

	let markdownContent: string = '';
	let htmlContent: string = '';
	let sections: Array<{ id: string; title: string; level: number }> = [];
	let activeSectionId: string = '';
	let isDarkMode: boolean = false;
	let showSearch: boolean = false;
	let searchQuery: string = '';

	// Configure marked
	marked.setOptions({
		gfm: true,
		breaks: true,
		highlight: (code, lang) => {
			if (lang && hljs.getLanguage(lang)) {
				try {
					return hljs.highlight(code, { language: lang }).value;
				} catch (e) {
					console.warn('Highlight failed:', e);
				}
			}
			return code;
		}
	});

	// Add ID to headings for anchor links
	const renderer = new marked.Renderer();
	renderer.heading = ({ text, depth }) => {
		const id = text.toLowerCase().replace(/[^\w]+/g, '-');
		return `<h${depth} id="${id}" class="heading-anchor">${text}<a href="#${id}" class="anchor-link">#</a></h${depth}>`;
	};

	marked.use({ renderer });

	// Load markdown content
	onMount(async () => {
		// Detect dark mode
		isDarkMode = document.documentElement.classList.contains('dark');

		try {
			const response = await fetch('/docs/AG_GRID_COMMUNITY_ENTERPRISE_FEATURES_GUIDE.md');
			if (!response.ok) {
				throw new Error('Failed to load documentation');
			}
			markdownContent = await response.text();
			htmlContent = await marked.parse(markdownContent);

			// Extract sections for TOC
			extractSections();

			// Setup intersection observer for active section
			setupIntersectionObserver();

			// Highlight code blocks
			document.querySelectorAll('pre code').forEach((block) => {
				hljs.highlightElement(block as HTMLElement);
			});
		} catch (error) {
			console.error('Error loading documentation:', error);
			htmlContent = `
				<div class="error-message">
					<h2>Documentation Not Found</h2>
					<p>The AG Grid documentation file could not be loaded.</p>
					<p>Please ensure <code>AG_GRID_COMMUNITY_ENTERPRISE_FEATURES_GUIDE.md</code> exists in <code>/docs</code>.</p>
				</div>
			`;
		}
	});

	function extractSections(): void {
		const lines = markdownContent.split('\n');
		sections = [];

		lines.forEach((line) => {
			const match = line.match(/^(#{1,6})\s+(.+)$/);
			if (match) {
				const level = match[1].length;
				const title = match[2].replace(/[*_`]/g, '');
				const id = title.toLowerCase().replace(/[^\w]+/g, '-');

				sections.push({ id, title, level });
			}
		});
	}

	function setupIntersectionObserver(): void {
		const observer = new IntersectionObserver(
			(entries) => {
				entries.forEach((entry) => {
					if (entry.isIntersecting && entry.target.id) {
						activeSectionId = entry.target.id;
					}
				});
			},
			{ rootMargin: '-100px 0px -80% 0px' }
		);

		setTimeout(() => {
			document.querySelectorAll('h1[id], h2[id], h3[id]').forEach((heading) => {
				observer.observe(heading);
			});
		}, 100);
	}

	function toggleDarkMode(): void {
		isDarkMode = !isDarkMode;
		document.documentElement.classList.toggle('dark', isDarkMode);
	}

	function scrollToSection(id: string): void {
		const element = document.getElementById(id);
		if (element) {
			element.scrollIntoView({ behavior: 'smooth', block: 'start' });
			history.pushState(null, '', `#${id}`);
		}
	}

	function toggleSearch(): void {
		showSearch = !showSearch;
		if (showSearch) {
			setTimeout(() => {
				document.getElementById('search-input')?.focus();
			}, 100);
		}
	}

	// Filter sections by search query
	$: filteredSections = searchQuery
		? sections.filter((s) => s.title.toLowerCase().includes(searchQuery.toLowerCase()))
		: sections;
</script>

<svelte:head>
	<title>AG Grid Community - Enterprise Features Guide</title>
</svelte:head>

<div class="docs-page" class:dark={isDarkMode}>
	<!-- Header -->
	<header class="docs-header">
		<div class="header-content">
			<div class="header-left">
				<a href="/admin/grid-demo" class="back-link">
					← Back to Demo
				</a>
				<h1>AG Grid Community</h1>
				<span class="header-badge">Enterprise Features Guide</span>
			</div>
			<div class="header-actions">
				<button class="header-btn" on:click={toggleSearch} title="Search">
					🔍
				</button>
				<button class="header-btn" on:click={toggleDarkMode} title="Toggle theme">
					{isDarkMode ? '☀️' : '🌙'}
				</button>
				<a
					href="https://www.ag-grid.com/"
					target="_blank"
					rel="noopener"
					class="header-btn external-link"
					title="AG Grid Official Docs"
				>
					📚
				</a>
			</div>
		</div>

		<!-- Search bar -->
		{#if showSearch}
			<div class="search-bar">
				<input
					id="search-input"
					type="text"
					bind:value={searchQuery}
					placeholder="Search documentation..."
					class="search-input"
				/>
				{#if searchQuery}
					<button class="search-clear" on:click={() => (searchQuery = '')}>✕</button>
				{/if}
			</div>
		{/if}
	</header>

	<div class="docs-container">
		<!-- Sidebar TOC -->
		<aside class="docs-sidebar">
			<div class="sidebar-header">
				<h2>Table of Contents</h2>
			</div>

			<nav class="sidebar-nav">
				{#each filteredSections as section}
					<a
						href="#{section.id}"
						class="toc-link level-{section.level}"
						class:active={activeSectionId === section.id}
						on:click|preventDefault={() => scrollToSection(section.id)}
					>
						{section.title}
					</a>
				{/each}

				{#if filteredSections.length === 0}
					<div class="no-results">No matching sections found</div>
				{/if}
			</nav>

			<!-- Quick Links -->
			<div class="quick-links">
				<h3>Quick Links</h3>
				<a href="/admin/grid-demo" class="quick-link">
					👁️ Live Demo
				</a>
				<a href="https://www.ag-grid.com/" target="_blank" rel="noopener" class="quick-link">
					📖 Official Docs
				</a>
				<a href="https://github.com/ag-grid/ag-grid" target="_blank" rel="noopener" class="quick-link">
					💻 GitHub Repo
				</a>
			</div>
		</aside>

		<!-- Main Content -->
		<main class="docs-content">
			<article class="markdown-body">
				{@html htmlContent}
			</article>

			<footer class="docs-footer">
				<p>
					Built with ❤️ using AG Grid Community (free) •
					<a href="/admin/grid-demo">View Live Demo</a>
				</p>
			</footer>
		</main>
	</div>
</div>

<style>
	/* ==================== Layout ==================== */
	.docs-page {
		display: flex;
		flex-direction: column;
		min-height: 100vh;
		background: #ffffff;
		color: #24292f;
	}

	.docs-page.dark {
		background: #0d1117;
		color: #c9d1d9;
	}

	/* ==================== Header ==================== */
	.docs-header {
		position: sticky;
		top: 0;
		z-index: 100;
		background: #ffffff;
		border-bottom: 1px solid #d0d7de;
		box-shadow: 0 1px 0 rgba(31, 35, 40, 0.04);
	}

	.docs-page.dark .docs-header {
		background: #161b22;
		border-bottom-color: #30363d;
	}

	.header-content {
		display: flex;
		align-items: center;
		justify-content: space-between;
		max-width: 1400px;
		margin: 0 auto;
		padding: 12px 24px;
	}

	.header-left {
		display: flex;
		align-items: center;
		gap: 16px;
	}

	.back-link {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		padding: 6px 12px;
		background: #f6f8fa;
		color: #24292f;
		text-decoration: none;
		border-radius: 6px;
		font-size: 14px;
		font-weight: 500;
		transition: background 0.15s ease;
	}

	.back-link:hover {
		background: #e1e4e8;
	}

	.docs-page.dark .back-link {
		background: #21262d;
		color: #c9d1d9;
	}

	.docs-page.dark .back-link:hover {
		background: #30363d;
	}

	.header-left h1 {
		margin: 0;
		font-size: 20px;
		font-weight: 600;
	}

	.header-badge {
		padding: 4px 10px;
		background: #ddf4ff;
		color: #0969da;
		font-size: 12px;
		font-weight: 500;
		border-radius: 12px;
	}

	.docs-page.dark .header-badge {
		background: #0c2d6b;
		color: #79c0ff;
	}

	.header-actions {
		display: flex;
		gap: 8px;
	}

	.header-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 36px;
		height: 36px;
		padding: 0;
		border: none;
		background: transparent;
		color: #57606a;
		font-size: 16px;
		cursor: pointer;
		border-radius: 6px;
		transition: background 0.15s ease;
		text-decoration: none;
	}

	.header-btn:hover {
		background: #f6f8fa;
	}

	.docs-page.dark .header-btn {
		color: #8b949e;
	}

	.docs-page.dark .header-btn:hover {
		background: #21262d;
	}

	/* Search Bar */
	.search-bar {
		position: relative;
		max-width: 1400px;
		margin: 0 auto;
		padding: 0 24px 12px;
	}

	.search-input {
		width: 100%;
		padding: 8px 36px 8px 12px;
		border: 1px solid #d0d7de;
		border-radius: 6px;
		font-size: 14px;
		background: #f6f8fa;
		color: #24292f;
	}

	.search-input:focus {
		outline: none;
		border-color: #0969da;
		box-shadow: 0 0 0 3px rgba(9, 105, 218, 0.1);
	}

	.docs-page.dark .search-input {
		background: #0d1117;
		border-color: #30363d;
		color: #c9d1d9;
	}

	.search-clear {
		position: absolute;
		right: 32px;
		top: 50%;
		transform: translateY(-50%);
		width: 24px;
		height: 24px;
		padding: 0;
		border: none;
		background: transparent;
		color: #57606a;
		cursor: pointer;
		border-radius: 4px;
	}

	.search-clear:hover {
		background: #d0d7de;
	}

	/* ==================== Container ==================== */
	.docs-container {
		display: flex;
		flex: 1;
		max-width: 1400px;
		margin: 0 auto;
		width: 100%;
	}

	/* ==================== Sidebar ==================== */
	.docs-sidebar {
		width: 280px;
		flex-shrink: 0;
		padding: 24px;
		border-right: 1px solid #d0d7de;
		overflow-y: auto;
		position: sticky;
		top: 73px;
		height: calc(100vh - 73px);
	}

	.docs-page.dark .docs-sidebar {
		border-right-color: #30363d;
	}

	.sidebar-header h2 {
		margin: 0 0 16px;
		font-size: 14px;
		font-weight: 600;
		color: #57606a;
		text-transform: uppercase;
		letter-spacing: 0.5px;
	}

	.docs-page.dark .sidebar-header h2 {
		color: #8b949e;
	}

	.sidebar-nav {
		display: flex;
		flex-direction: column;
		gap: 2px;
		margin-bottom: 24px;
	}

	.toc-link {
		display: block;
		padding: 6px 12px;
		color: #57606a;
		text-decoration: none;
		border-radius: 6px;
		font-size: 14px;
		line-height: 1.4;
		transition: all 0.15s ease;
	}

	.toc-link:hover {
		background: #f6f8fa;
		color: #24292f;
	}

	.toc-link.active {
		background: #ddf4ff;
		color: #0969da;
		font-weight: 500;
	}

	.toc-link.level-2 {
		padding-left: 20px;
	}

	.toc-link.level-3 {
		padding-left: 36px;
		font-size: 13px;
	}

	.docs-page.dark .toc-link {
		color: #8b949e;
	}

	.docs-page.dark .toc-link:hover {
		background: #21262d;
		color: #c9d1d9;
	}

	.docs-page.dark .toc-link.active {
		background: #0c2d6b;
		color: #79c0ff;
	}

	.no-results {
		padding: 12px;
		text-align: center;
		color: #57606a;
		font-size: 13px;
		font-style: italic;
	}

	/* Quick Links */
	.quick-links {
		padding-top: 16px;
		border-top: 1px solid #d0d7de;
	}

	.docs-page.dark .quick-links {
		border-top-color: #30363d;
	}

	.quick-links h3 {
		margin: 0 0 12px;
		font-size: 13px;
		font-weight: 600;
		color: #57606a;
	}

	.docs-page.dark .quick-links h3 {
		color: #8b949e;
	}

	.quick-link {
		display: block;
		padding: 8px 12px;
		color: #0969da;
		text-decoration: none;
		border-radius: 6px;
		font-size: 14px;
		transition: background 0.15s ease;
	}

	.quick-link:hover {
		background: #ddf4ff;
	}

	.docs-page.dark .quick-link {
		color: #79c0ff;
	}

	.docs-page.dark .quick-link:hover {
		background: #0c2d6b;
	}

	/* ==================== Main Content ==================== */
	.docs-content {
		flex: 1;
		padding: 24px 48px;
		overflow-y: auto;
	}

	.markdown-body {
		max-width: 900px;
		margin: 0 auto;
	}

	/* Heading Anchors */
	:global(.heading-anchor) {
		position: relative;
		scroll-margin-top: 100px;
	}

	:global(.anchor-link) {
		position: absolute;
		left: -24px;
		opacity: 0;
		color: #0969da;
		text-decoration: none;
		font-weight: 400;
		transition: opacity 0.15s ease;
	}

	:global(.heading-anchor:hover .anchor-link) {
		opacity: 1;
	}

	/* Markdown Styles */
	:global(.markdown-body h1) {
		margin: 32px 0 16px;
		padding-bottom: 8px;
		font-size: 32px;
		font-weight: 600;
		border-bottom: 1px solid #d0d7de;
	}

	:global(.docs-page.dark .markdown-body h1) {
		border-bottom-color: #30363d;
	}

	:global(.markdown-body h2) {
		margin: 24px 0 16px;
		padding-bottom: 8px;
		font-size: 24px;
		font-weight: 600;
		border-bottom: 1px solid #d0d7de;
	}

	:global(.docs-page.dark .markdown-body h2) {
		border-bottom-color: #30363d;
	}

	:global(.markdown-body h3) {
		margin: 20px 0 12px;
		font-size: 20px;
		font-weight: 600;
	}

	:global(.markdown-body p) {
		margin: 16px 0;
		line-height: 1.6;
	}

	:global(.markdown-body code) {
		padding: 2px 6px;
		background: #f6f8fa;
		border-radius: 3px;
		font-size: 85%;
		font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace;
	}

	:global(.docs-page.dark .markdown-body code) {
		background: #161b22;
	}

	:global(.markdown-body pre) {
		padding: 16px;
		background: #f6f8fa;
		border-radius: 6px;
		overflow-x: auto;
		margin: 16px 0;
	}

	:global(.docs-page.dark .markdown-body pre) {
		background: #161b22;
	}

	:global(.markdown-body pre code) {
		padding: 0;
		background: transparent;
	}

	:global(.markdown-body ul),
	:global(.markdown-body ol) {
		padding-left: 32px;
		margin: 16px 0;
	}

	:global(.markdown-body li) {
		margin: 8px 0;
		line-height: 1.6;
	}

	:global(.markdown-body table) {
		width: 100%;
		border-collapse: collapse;
		margin: 16px 0;
	}

	:global(.markdown-body th),
	:global(.markdown-body td) {
		padding: 8px 12px;
		border: 1px solid #d0d7de;
	}

	:global(.docs-page.dark .markdown-body th),
	:global(.docs-page.dark .markdown-body td) {
		border-color: #30363d;
	}

	:global(.markdown-body th) {
		background: #f6f8fa;
		font-weight: 600;
	}

	:global(.docs-page.dark .markdown-body th) {
		background: #161b22;
	}

	:global(.markdown-body blockquote) {
		margin: 16px 0;
		padding: 0 16px;
		border-left: 4px solid #d0d7de;
		color: #57606a;
	}

	:global(.docs-page.dark .markdown-body blockquote) {
		border-left-color: #30363d;
		color: #8b949e;
	}

	:global(.markdown-body a) {
		color: #0969da;
		text-decoration: none;
	}

	:global(.markdown-body a:hover) {
		text-decoration: underline;
	}

	:global(.docs-page.dark .markdown-body a) {
		color: #79c0ff;
	}

	:global(.error-message) {
		padding: 48px 24px;
		text-align: center;
		color: #cf222e;
	}

	:global(.error-message h2) {
		margin: 0 0 12px;
		font-size: 24px;
	}

	:global(.error-message p) {
		margin: 8px 0;
		color: #57606a;
	}

	/* Footer */
	.docs-footer {
		margin-top: 48px;
		padding-top: 24px;
		border-top: 1px solid #d0d7de;
		text-align: center;
		color: #57606a;
		font-size: 14px;
	}

	.docs-page.dark .docs-footer {
		border-top-color: #30363d;
		color: #8b949e;
	}

	.docs-footer a {
		color: #0969da;
		text-decoration: none;
	}

	.docs-footer a:hover {
		text-decoration: underline;
	}

	.docs-page.dark .docs-footer a {
		color: #79c0ff;
	}

	/* ==================== Responsive ==================== */
	@media (max-width: 1024px) {
		.docs-sidebar {
			display: none;
		}

		.docs-content {
			padding: 24px;
		}
	}

	@media (max-width: 768px) {
		.header-left h1 {
			font-size: 16px;
		}

		.header-badge {
			display: none;
		}

		.docs-content {
			padding: 16px;
		}

		:global(.markdown-body h1) {
			font-size: 24px;
		}

		:global(.markdown-body h2) {
			font-size: 20px;
		}

		:global(.markdown-body h3) {
			font-size: 18px;
		}
	}

	/* ==================== Scrollbar ==================== */
	.docs-sidebar::-webkit-scrollbar,
	.docs-content::-webkit-scrollbar {
		width: 8px;
		height: 8px;
	}

	.docs-sidebar::-webkit-scrollbar-track,
	.docs-content::-webkit-scrollbar-track {
		background: transparent;
	}

	.docs-sidebar::-webkit-scrollbar-thumb,
	.docs-content::-webkit-scrollbar-thumb {
		background: #d0d7de;
		border-radius: 4px;
	}

	.docs-sidebar::-webkit-scrollbar-thumb:hover,
	.docs-content::-webkit-scrollbar-thumb:hover {
		background: #afb8c1;
	}

	.docs-page.dark .docs-sidebar::-webkit-scrollbar-thumb,
	.docs-page.dark .docs-content::-webkit-scrollbar-thumb {
		background: #30363d;
	}

	.docs-page.dark .docs-sidebar::-webkit-scrollbar-thumb:hover,
	.docs-page.dark .docs-content::-webkit-scrollbar-thumb:hover {
		background: #484f58;
	}
</style>
