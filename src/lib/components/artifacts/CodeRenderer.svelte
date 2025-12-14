<script lang="ts">
	/**
	 * Code Renderer - Renders code artifacts with syntax highlighting
	 */
	import type { Artifact } from '$lib/utils/artifacts';
	import { onMount } from 'svelte';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	// Language detection from artifact
	$: language = artifact.language || detectLanguage(artifact.content);

	function detectLanguage(content: string): string {
		// Simple language detection based on content patterns
		if (content.includes('<!DOCTYPE html>') || content.includes('<html')) return 'html';
		if (content.includes('import React') || content.includes('from "react"')) return 'jsx';
		if (content.includes('def ') && content.includes(':')) return 'python';
		if (content.includes('function ') || content.includes('const ') || content.includes('let ')) return 'javascript';
		if (content.includes('SELECT ') || content.includes('FROM ')) return 'sql';
		if (content.includes('.class') || content.includes('#') && content.includes('{')) return 'css';
		return 'plaintext';
	}

	// Get language display name
	function getLanguageLabel(lang: string): string {
		const labels: Record<string, string> = {
			'html': 'HTML',
			'css': 'CSS',
			'javascript': 'JavaScript',
			'typescript': 'TypeScript',
			'python': 'Python',
			'sql': 'SQL',
			'json': 'JSON',
			'jsx': 'React JSX',
			'tsx': 'React TSX',
			'svelte': 'Svelte',
			'plaintext': 'Text'
		};
		return labels[lang] || lang.toUpperCase();
	}
</script>

<div class="code-renderer h-full flex flex-col">
	<!-- Language badge -->
	<div class="flex items-center justify-between px-4 py-2 bg-gray-100 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<span class="text-xs font-mono text-gray-500 dark:text-gray-400">
			{getLanguageLabel(language)}
		</span>
		<span class="text-xs text-gray-400">
			{artifact.content.split('\n').length} lines
		</span>
	</div>

	<!-- Code content with Claude-style background -->
	<div class="flex-1 overflow-auto">
		<pre class="claude-code-block m-0 p-4 text-sm font-mono leading-relaxed
		           bg-[#1e1e1e] dark:bg-[#0d0d0d] text-gray-100
		           overflow-x-auto whitespace-pre"><code class="language-{language}">{artifact.content}</code></pre>
	</div>
</div>

<style>
	.claude-code-block {
		background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
		border-radius: 0;
		min-height: 100%;
	}

	.claude-code-block code {
		font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
		font-size: 0.875rem;
		line-height: 1.6;
	}

	/* Syntax highlighting colors (Claude-inspired) */
	:global(.language-javascript .keyword),
	:global(.language-python .keyword) {
		color: #c792ea;
	}

	:global(.language-javascript .string),
	:global(.language-python .string) {
		color: #c3e88d;
	}

	:global(.language-javascript .function),
	:global(.language-python .function) {
		color: #82aaff;
	}

	:global(.language-javascript .comment),
	:global(.language-python .comment) {
		color: #676e95;
		font-style: italic;
	}
</style>
