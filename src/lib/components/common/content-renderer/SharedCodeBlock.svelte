<script lang="ts">
	/**
	 * SharedCodeBlock - Unified Code Block Renderer
	 *
	 * Used by both Trilium Notebook and Chat Messages
	 * Features: Syntax highlighting, copy, line numbers, execution (optional), Mermaid/Vega
	 *
	 * @version 1.0.0
	 */
	import { createEventDispatcher, onMount } from 'svelte';
	import { getHighlighter, type Highlighter } from 'shiki';
	import type { CodeBlockConfig, RenderContext, CodeExecutionResult, SupportedLanguage } from './types';

	export let code: string = '';
	export let language: SupportedLanguage = 'plaintext';
	export let config: CodeBlockConfig = {};
	export let context: RenderContext = { mode: 'chat', theme: 'light', editable: false };

	const dispatch = createEventDispatcher();

	// Default config
	const defaultConfig: CodeBlockConfig = {
		showLineNumbers: true,
		showCopyButton: true,
		showExecuteButton: false,
		collapsible: false,
		collapsed: false
	};

	$: mergedConfig = { ...defaultConfig, ...config };

	let highlightedCode: string = '';
	let isCollapsed = mergedConfig.collapsed;
	let copied = false;
	let executing = false;
	let executionResult: CodeExecutionResult | null = null;
	let highlighter: Highlighter | null = null;

	// Languages that support execution
	const executableLanguages = ['javascript', 'typescript', 'python'];

	// Special renderers
	const specialRenderers = ['mermaid', 'vega', 'vega-lite'];

	$: canExecute = mergedConfig.showExecuteButton &&
		context.enableExecution &&
		executableLanguages.includes(language) &&
		context.onCodeExecute;

	$: isSpecialRenderer = specialRenderers.includes(language);

	onMount(async () => {
		if (!isSpecialRenderer) {
			await highlightCode();
		}
	});

	async function highlightCode() {
		try {
			if (!highlighter) {
				highlighter = await getHighlighter({
					themes: ['github-light', 'github-dark'],
					langs: [language as any]
				});
			}

			const theme = context.theme === 'dark' ? 'github-dark' : 'github-light';
			highlightedCode = highlighter.codeToHtml(code, {
				lang: language,
				theme
			});
		} catch (e) {
			// Fallback to plain text
			highlightedCode = `<pre><code>${escapeHtml(code)}</code></pre>`;
		}
	}

	function escapeHtml(text: string): string {
		return text
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;')
			.replace(/'/g, '&#039;');
	}

	async function copyCode() {
		await navigator.clipboard.writeText(code);
		copied = true;
		setTimeout(() => (copied = false), 2000);
		dispatch('copy', { code });
	}

	async function executeCode() {
		if (!context.onCodeExecute) return;

		executing = true;
		executionResult = null;

		try {
			executionResult = await context.onCodeExecute(code, language);
		} catch (e) {
			executionResult = {
				success: false,
				error: e instanceof Error ? e.message : 'Unknown error'
			};
		}

		executing = false;
		dispatch('execute', executionResult);
	}

	function toggleCollapse() {
		isCollapsed = !isCollapsed;
		dispatch('toggle', { collapsed: isCollapsed });
	}

	// Line numbers
	$: lines = code.split('\n');
	$: lineCount = lines.length;
</script>

<div class="shared-code-block" class:dark-theme={context.theme === 'dark'} class:collapsed={isCollapsed}>
	<!-- Header -->
	<div class="code-header">
		<div class="header-left">
			{#if mergedConfig.collapsible}
				<button class="collapse-btn" on:click={toggleCollapse} title={isCollapsed ? 'Expand' : 'Collapse'}>
					<svg
						class="collapse-icon"
						class:rotated={!isCollapsed}
						xmlns="http://www.w3.org/2000/svg"
						width="12"
						height="12"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="2"
					>
						<path d="M9 18l6-6-6-6" />
					</svg>
				</button>
			{/if}
			<span class="language-badge">{language}</span>
			{#if mergedConfig.filename}
				<span class="filename">{mergedConfig.filename}</span>
			{/if}
		</div>

		<div class="header-right">
			{#if canExecute}
				<button
					class="action-btn execute-btn"
					on:click={executeCode}
					disabled={executing}
					title="Execute code"
				>
					{#if executing}
						<svg class="spinner" xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24">
							<circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2" fill="none" opacity="0.25" />
							<path fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
						</svg>
					{:else}
						<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
							<polygon points="5 3 19 12 5 21 5 3" />
						</svg>
					{/if}
				</button>
			{/if}

			{#if mergedConfig.showCopyButton}
				<button
					class="action-btn copy-btn"
					on:click={copyCode}
					title={copied ? 'Copied!' : 'Copy code'}
				>
					{#if copied}
						<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<polyline points="20 6 9 17 4 12" />
						</svg>
					{:else}
						<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
							<rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
							<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
						</svg>
					{/if}
				</button>
			{/if}
		</div>
	</div>

	<!-- Code content -->
	{#if !isCollapsed}
		<div class="code-content" style={mergedConfig.maxHeight ? `max-height: ${mergedConfig.maxHeight}` : ''}>
			{#if mergedConfig.showLineNumbers}
				<div class="line-numbers">
					{#each lines as _, i}
						<span class="line-number" class:highlighted={mergedConfig.highlightLines?.includes(i + 1)}>{i + 1}</span>
					{/each}
				</div>
			{/if}

			<div class="code-body">
				{#if highlightedCode}
					{@html highlightedCode}
				{:else}
					<pre><code>{code}</code></pre>
				{/if}
			</div>
		</div>

		<!-- Execution result -->
		{#if executionResult}
			<div class="execution-result" class:error={!executionResult.success}>
				<div class="result-header">
					{executionResult.success ? 'Output' : 'Error'}
					{#if executionResult.executionTime}
						<span class="execution-time">({executionResult.executionTime}ms)</span>
					{/if}
				</div>
				<pre class="result-content">{executionResult.success ? executionResult.output : executionResult.error}</pre>
			</div>
		{/if}
	{/if}
</div>

<style>
	.shared-code-block {
		margin: 1rem 0;
		border: 1px solid var(--color-border-light, #e5e7eb);
		border-radius: 0.5rem;
		overflow: hidden;
		font-family: 'Fira Code', 'Monaco', 'Consolas', monospace;
		font-size: 0.875rem;
		line-height: 1.5;
	}

	.code-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 0.5rem 0.75rem;
		background: var(--color-bg-code-header, #f3f4f6);
		border-bottom: 1px solid var(--color-border-light, #e5e7eb);
	}

	.header-left,
	.header-right {
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	.collapse-btn {
		padding: 0.125rem;
		background: none;
		border: none;
		cursor: pointer;
		color: var(--color-text-secondary, #6b7280);
	}

	.collapse-icon {
		transition: transform 0.2s ease;
	}

	.collapse-icon.rotated {
		transform: rotate(90deg);
	}

	.language-badge {
		padding: 0.125rem 0.5rem;
		font-size: 0.75rem;
		font-weight: 500;
		color: var(--color-text-secondary, #6b7280);
		background: var(--color-bg-badge, #e5e7eb);
		border-radius: 0.25rem;
		text-transform: lowercase;
	}

	.filename {
		font-size: 0.75rem;
		color: var(--color-text-muted, #9ca3af);
	}

	.action-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 28px;
		height: 28px;
		padding: 0;
		background: none;
		border: none;
		border-radius: 0.25rem;
		cursor: pointer;
		color: var(--color-text-secondary, #6b7280);
		transition: all 0.15s ease;
	}

	.action-btn:hover {
		background: var(--color-bg-hover, #e5e7eb);
		color: var(--color-text-primary, #111827);
	}

	.action-btn:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.spinner {
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		from { transform: rotate(0deg); }
		to { transform: rotate(360deg); }
	}

	.code-content {
		display: flex;
		overflow: auto;
		background: var(--color-bg-code, #f8f9fa);
	}

	.line-numbers {
		display: flex;
		flex-direction: column;
		padding: 0.75rem 0;
		min-width: 3rem;
		text-align: right;
		background: var(--color-bg-line-numbers, #f3f4f6);
		border-right: 1px solid var(--color-border-light, #e5e7eb);
		user-select: none;
	}

	.line-number {
		padding: 0 0.75rem;
		color: var(--color-text-muted, #9ca3af);
		font-size: 0.8125rem;
	}

	.line-number.highlighted {
		background: var(--color-bg-highlight, rgba(255, 235, 59, 0.2));
	}

	.code-body {
		flex: 1;
		overflow-x: auto;
		padding: 0.75rem 1rem;
	}

	.code-body :global(pre) {
		margin: 0;
		padding: 0;
		background: transparent;
	}

	.code-body :global(code) {
		font-family: inherit;
		font-size: inherit;
		background: transparent;
	}

	.execution-result {
		border-top: 1px solid var(--color-border-light, #e5e7eb);
		background: var(--color-bg-result, #f0fdf4);
	}

	.execution-result.error {
		background: var(--color-bg-error, #fef2f2);
	}

	.result-header {
		padding: 0.375rem 0.75rem;
		font-size: 0.75rem;
		font-weight: 600;
		color: var(--color-text-success, #059669);
		background: var(--color-bg-result-header, #dcfce7);
	}

	.execution-result.error .result-header {
		color: var(--color-text-error, #dc2626);
		background: var(--color-bg-error-header, #fee2e2);
	}

	.execution-time {
		font-weight: 400;
		color: var(--color-text-muted, #9ca3af);
	}

	.result-content {
		margin: 0;
		padding: 0.75rem;
		font-size: 0.8125rem;
		white-space: pre-wrap;
		word-break: break-word;
	}

	/* Dark theme */
	.dark-theme {
		border-color: var(--color-border-dark, #374151);
	}

	.dark-theme .code-header {
		background: var(--color-bg-code-header-dark, #1f2937);
		border-color: var(--color-border-dark, #374151);
	}

	.dark-theme .language-badge {
		background: var(--color-bg-badge-dark, #374151);
		color: var(--color-text-secondary-dark, #9ca3af);
	}

	.dark-theme .action-btn {
		color: var(--color-text-secondary-dark, #9ca3af);
	}

	.dark-theme .action-btn:hover {
		background: var(--color-bg-hover-dark, #374151);
		color: var(--color-text-primary-dark, #f9fafb);
	}

	.dark-theme .code-content {
		background: var(--color-bg-code-dark, #111827);
	}

	.dark-theme .line-numbers {
		background: var(--color-bg-line-numbers-dark, #1f2937);
		border-color: var(--color-border-dark, #374151);
	}

	.dark-theme .line-number {
		color: var(--color-text-muted-dark, #6b7280);
	}
</style>
