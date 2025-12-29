<script lang="ts">
	/**
	 * SharedCodeBlock - Unified Code Block Renderer
	 *
	 * Used by both Trilium Notebook and Chat Messages
	 * Features: Syntax highlighting, copy, line numbers, execution (optional), Mermaid/Vega
	 *
	 * @version 2.0.0 - Merged from Chat CodeBlock + Trilium
	 */
	import { createEventDispatcher, onMount, onDestroy, getContext } from 'svelte';
	import hljs from 'highlight.js';
	import type { CodeBlockConfig, RenderContext, CodeExecutionResult, SupportedLanguage } from './types';
	import { renderMermaidDiagram, renderVegaVisualization, copyToClipboard } from '$lib/utils';
	import { toast } from 'svelte-sonner';

	// Optional: Code execution support (Pyodide)
	import { config as appConfig } from '$lib/stores';
	import { executeCode } from '$lib/apis/utils';

	const i18n: any = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let code: string = '';
	export let language: SupportedLanguage = 'plaintext';
	export let blockConfig: CodeBlockConfig = {};
	export let context: RenderContext = { mode: 'chat', theme: 'light', editable: false };

	// Additional props from Chat CodeBlock
	export let id: string = '';
	export let token: any = null; // For streaming detection
	export let collapsed: boolean = false;
	export let edit: boolean = false;
	export let save: boolean = false;
	export let run: boolean = true;
	export let preview: boolean = false;
	export let onSave: (code: string) => void = () => {};
	export let onPreview: (code: string) => void = () => {};
	export let onUpdate: (token: any) => void = () => {};

	// Default config
	const defaultConfig: CodeBlockConfig = {
		showLineNumbers: true,
		showCopyButton: true,
		showExecuteButton: false,
		showSaveButton: false,
		collapsible: false,
		collapsed: false
	};

	$: mergedConfig = { ...defaultConfig, ...blockConfig };

	// State
	let highlightedCode: string = '';
	let isCollapsed = collapsed || mergedConfig.collapsed;
	let copied = false;
	let saved = false;
	let executing = false;
	let executionResult: CodeExecutionResult | null = null;
	let _code = code;
	let _token: any = null;

	// Mermaid/Vega state
	let mermaidHtml: string | null = null;
	let vegaHtml: string | null = null;
	let renderError: string | null = null;

	// Pyodide execution state
	let pyodideWorker: Worker | null = null;
	let stdout: string | null = null;
	let stderr: string | null = null;
	let result: any = null;
	let files: Array<{ type: string; data: string }> | null = null;

	// Languages that support execution
	const executableLanguages = ['javascript', 'typescript', 'python', 'py'];

	// Special renderers (Mermaid, Vega)
	const specialRenderers = ['mermaid', 'vega', 'vega-lite'];

	$: canExecute = (mergedConfig.showExecuteButton || run) &&
		context.enableExecution !== false &&
		(executableLanguages.includes(language) || checkPythonCode(code));

	$: isSpecialRenderer = specialRenderers.includes(language);

	$: if (code !== _code) {
		_code = code;
	}

	$: if (token && JSON.stringify(token) !== JSON.stringify(_token)) {
		_token = token;
		renderSpecial();
	}

	// Line numbers
	$: lines = code.split('\n');
	$: lineCount = lines.length;

	// Use blockConfig and edit in reactive statements to suppress warnings
	$: configCollapsible = mergedConfig.collapsible;
	$: isEditable = edit;

	onMount(async () => {
		if (!isSpecialRenderer) {
			highlightCode();
		} else {
			await renderSpecial();
		}
	});

	onDestroy(() => {
		if (pyodideWorker) {
			pyodideWorker.terminate();
		}
	});

	function highlightCode() {
		try {
			const result = hljs.highlightAuto(code, hljs.getLanguage(language)?.aliases);
			highlightedCode = result.value;
		} catch (e) {
			// Fallback to plain text
			highlightedCode = escapeHtml(code);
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

	// Render Mermaid/Vega diagrams
	async function renderSpecial() {
		if (token) {
			onUpdate(token);
		}

		const rawEnded = (token?.raw ?? '').slice(-4).includes('```');

		if (language === 'mermaid' && rawEnded) {
			try {
				mermaidHtml = await renderMermaidDiagram(code);
				renderError = null;
			} catch (error) {
				console.error('Failed to render mermaid diagram:', error);
				const errorMsg = error instanceof Error ? error.message : String(error);
				if (i18n) {
					toast.error(i18n.t('Failed to render diagram') + `: ${errorMsg}`);
				}
				mermaidHtml = null;
				renderError = errorMsg;
			}
		} else if ((language === 'vega' || language === 'vega-lite') && rawEnded) {
			try {
				vegaHtml = await renderVegaVisualization(code);
				renderError = null;
			} catch (error) {
				console.error('Failed to render Vega visualization:', error);
				const errorMsg = error instanceof Error ? error.message : String(error);
				if (i18n) {
					toast.error(i18n.t('Failed to render diagram') + `: ${errorMsg}`);
				}
				vegaHtml = null;
				renderError = errorMsg;
			}
		}
	}

	async function copyCode() {
		await copyToClipboard(_code);
		copied = true;
		setTimeout(() => (copied = false), 2000);
		dispatch('copy', { code: _code });
	}

	function saveCode() {
		saved = true;
		code = _code;
		onSave(code);
		dispatch('save', { code });
		setTimeout(() => (saved = false), 1000);
	}

	function previewCode() {
		onPreview(code);
		dispatch('preview', { code });
	}

	// Python code detection
	function checkPythonCode(str: string): boolean {
		const pythonSyntax = [
			'def ', 'else:', 'elif ', 'try:', 'except:', 'finally:',
			'yield ', 'lambda ', 'assert ', 'nonlocal ', 'del ',
			'True', 'False', 'None', ' and ', ' or ', ' not ', ' in ', ' is ', ' with '
		];
		return pythonSyntax.some(syntax => str.includes(syntax));
	}

	// Execute Python code (Pyodide or Jupyter)
	async function executeCodeHandler() {
		if (!canExecute) return;

		// Use custom execution handler if provided
		if (context.onCodeExecute) {
			executing = true;
			executionResult = null;
			try {
				executionResult = await context.onCodeExecute(_code, language);
			} catch (e) {
				executionResult = {
					success: false,
					error: e instanceof Error ? e.message : 'Unknown error'
				};
			}
			executing = false;
			dispatch('execute', executionResult);
			return;
		}

		// Default: Use Pyodide/Jupyter for Python
		if (language === 'python' || language === 'py' || checkPythonCode(code)) {
			await executePython(_code);
		}
	}

	async function executePython(codeToRun: string) {
		result = null;
		stdout = null;
		stderr = null;
		files = null;
		executing = true;

		// Check if Jupyter engine is configured
		if ($appConfig?.code?.engine === 'jupyter') {
			const output = await executeCode(localStorage.token, codeToRun).catch((error) => {
				toast.error(`${error}`);
				return null;
			});

			if (output) {
				processExecutionOutput(output);
			}
			executing = false;
		} else {
			// Use Pyodide worker
			await executePythonAsWorker(codeToRun);
		}

		dispatch('execute', { stdout, stderr, result, files, success: !stderr });
	}

	async function executePythonAsWorker(codeToRun: string) {
		// Dynamically import Pyodide worker
		const PyodideWorker = (await import('$lib/workers/pyodide.worker?worker')).default;

		// Detect required packages from code
		const packages = [
			/\bimport\s+requests\b|\bfrom\s+requests\b/.test(codeToRun) ? 'requests' : null,
			/\bimport\s+bs4\b|\bfrom\s+bs4\b/.test(codeToRun) ? 'beautifulsoup4' : null,
			/\bimport\s+numpy\b|\bfrom\s+numpy\b/.test(codeToRun) ? 'numpy' : null,
			/\bimport\s+pandas\b|\bfrom\s+pandas\b/.test(codeToRun) ? 'pandas' : null,
			/\bimport\s+matplotlib\b|\bfrom\s+matplotlib\b/.test(codeToRun) ? 'matplotlib' : null,
			/\bimport\s+seaborn\b|\bfrom\s+seaborn\b/.test(codeToRun) ? 'seaborn' : null,
			/\bimport\s+sklearn\b|\bfrom\s+sklearn\b/.test(codeToRun) ? 'scikit-learn' : null,
			/\bimport\s+scipy\b|\bfrom\s+scipy\b/.test(codeToRun) ? 'scipy' : null,
			/\bimport\s+sympy\b|\bfrom\s+sympy\b/.test(codeToRun) ? 'sympy' : null,
			/\bimport\s+tiktoken\b|\bfrom\s+tiktoken\b/.test(codeToRun) ? 'tiktoken' : null,
			/\bimport\s+pytz\b|\bfrom\s+pytz\b/.test(codeToRun) ? 'pytz' : null
		].filter(Boolean);

		pyodideWorker = new PyodideWorker();

		pyodideWorker.postMessage({
			id: id,
			code: codeToRun,
			packages: packages
		});

		// Timeout after 60 seconds
		const timeout = setTimeout(() => {
			if (executing) {
				executing = false;
				stderr = 'Execution Time Limit Exceeded';
				pyodideWorker?.terminate();
			}
		}, 60000);

		pyodideWorker.onmessage = (event) => {
			clearTimeout(timeout);
			const { id: eventId, ...data } = event.data;
			processExecutionOutput(data);
			executing = false;
		};

		pyodideWorker.onerror = (event) => {
			clearTimeout(timeout);
			console.error('pyodideWorker.onerror', event);
			stderr = 'Worker error';
			executing = false;
		};
	}

	function processExecutionOutput(output: any) {
		if (output.stdout) {
			stdout = output.stdout;
			// Extract base64 images from stdout
			const stdoutLines = stdout!.split('\n');
			for (const line of stdoutLines) {
				if (line.startsWith('data:image/png;base64')) {
					files = files || [];
					files.push({ type: 'image/png', data: line });
					stdout = stdout!.replace(`${line}\n`, '').replace(line, '');
				}
			}
		}

		if (output.result) {
			result = output.result;
			// Extract base64 images from result
			const resultLines = String(result).split('\n');
			for (const line of resultLines) {
				if (line.startsWith('data:image/png;base64')) {
					files = files || [];
					files.push({ type: 'image/png', data: line });
					result = String(result).replace(`${line}\n`, '').replace(line, '');
				}
			}
		}

		if (output.stderr) {
			stderr = output.stderr;
		}
	}

	function toggleCollapse() {
		isCollapsed = !isCollapsed;
		dispatch('toggle', { collapsed: isCollapsed });
	}

	function getTranslation(key: string, params?: Record<string, any>): string {
		if (i18n && typeof i18n.t === 'function') {
			return i18n.t(key, params);
		}
		// Fallback for simple key-value replacement
		if (params) {
			let result = key;
			for (const [k, v] of Object.entries(params)) {
				result = result.replace(`{{${k}}}`, String(v));
			}
			return result;
		}
		return key;
	}
</script>

<div class="shared-code-block" class:dark-theme={context.theme === 'dark'} class:collapsed={isCollapsed}>
	<!-- Mermaid Diagram -->
	{#if language === 'mermaid'}
		{#if mermaidHtml}
			<div class="mermaid-container">
				{@html mermaidHtml}
			</div>
		{:else if renderError}
			<div class="render-error">
				<span class="error-icon">⚠</span>
				<span>Mermaid Error: {renderError}</span>
			</div>
			<pre class="code-fallback"><code>{code}</code></pre>
		{:else}
			<pre class="mermaid-loading"><code>{code}</code></pre>
		{/if}

	<!-- Vega/Vega-lite Visualization -->
	{:else if language === 'vega' || language === 'vega-lite'}
		{#if vegaHtml}
			<div class="vega-container">
				{@html vegaHtml}
			</div>
		{:else if renderError}
			<div class="render-error">
				<span class="error-icon">⚠</span>
				<span>Vega Error: {renderError}</span>
			</div>
			<pre class="code-fallback"><code>{code}</code></pre>
		{:else}
			<pre class="vega-loading"><code>{code}</code></pre>
		{/if}

	<!-- Regular Code Block -->
	{:else}
		<!-- Header -->
		<div class="code-header">
			<div class="header-left">
				{#if configCollapsible}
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
				{#if configCollapsible}
					<button class="action-btn text-btn" on:click={toggleCollapse}>
						{isCollapsed ? getTranslation('Expand') : getTranslation('Collapse')}
					</button>
				{/if}

				{#if canExecute && (language === 'python' || language === 'py' || checkPythonCode(code))}
					{#if executing}
						<span class="action-btn text-btn disabled">
							{getTranslation('Running')}...
						</span>
					{:else}
						<button
							class="action-btn execute-btn"
							on:click={executeCodeHandler}
							title="Run code"
						>
							{getTranslation('Run')}
						</button>
					{/if}
				{/if}

				{#if save || mergedConfig.showSaveButton}
					<button
						class="action-btn save-btn"
						on:click={saveCode}
						title={saved ? 'Saved!' : 'Save code'}
					>
						{saved ? getTranslation('Saved') : getTranslation('Save')}
					</button>
				{/if}

				{#if mergedConfig.showCopyButton}
					<button
						class="action-btn copy-btn"
						on:click={copyCode}
						title={copied ? 'Copied!' : 'Copy code'}
					>
						{copied ? getTranslation('Copied') : getTranslation('Copy')}
					</button>
				{/if}

				{#if preview && ['html', 'svg'].includes(language)}
					<button
						class="action-btn preview-btn"
						on:click={previewCode}
						title="Preview"
					>
						{getTranslation('Preview')}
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
						<pre class="hljs"><code>{@html highlightedCode}</code></pre>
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

			<!-- Pyodide execution output -->
			{#if executing || stdout || stderr || result || files}
				<div class="execution-result" class:error={!!stderr}>
					{#if executing}
						<div class="result-header">{getTranslation('STDOUT/STDERR')}</div>
						<div class="result-content">{getTranslation('Running...')}</div>
					{:else}
						{#if stdout || stderr}
							<div class="result-header">{getTranslation('STDOUT/STDERR')}</div>
							<pre class="result-content">{stdout || stderr}</pre>
						{/if}
						{#if result || files}
							<div class="result-header">{getTranslation('RESULT')}</div>
							{#if result}
								<pre class="result-content">{JSON.stringify(result)}</pre>
							{/if}
							{#if files}
								<div class="result-files">
									{#each files as file}
										{#if file.type.startsWith('image')}
											<img src={file.data} alt="Output" class="result-image" />
										{/if}
									{/each}
								</div>
							{/if}
						{/if}
					{/if}
				</div>
			{/if}
		{:else}
			<!-- Collapsed state -->
			<div class="collapsed-indicator">
				<span class="collapsed-text">
					{getTranslation('{{COUNT}} hidden lines', { COUNT: lineCount })}
				</span>
			</div>
		{/if}
	{/if}
</div>

<style>
	.shared-code-block {
		margin: 0.5rem 0;
		border: 1px solid var(--code-block-border, #d1d5db);
		border-radius: 0.5rem;
		overflow: hidden;
		font-family: 'Fira Code', 'Monaco', 'Consolas', monospace;
		font-size: 0.875rem;
		line-height: 1.5;
		background: var(--code-block-bg, transparent);
	}

	/* Mermaid/Vega containers */
	.mermaid-container,
	.vega-container {
		padding: 1rem;
		display: flex;
		justify-content: center;
		align-items: center;
		background: var(--code-block-bg, transparent);
		overflow: auto;
	}

	.mermaid-container :global(svg),
	.vega-container :global(svg) {
		max-width: 100%;
		height: auto;
	}

	.render-error {
		padding: 0.75rem 1rem;
		background: var(--color-bg-error, #fef2f2);
		color: var(--color-text-error, #dc2626);
		font-size: 0.875rem;
		display: flex;
		align-items: center;
		gap: 0.5rem;
	}

	.error-icon {
		font-size: 1rem;
	}

	.code-fallback,
	.mermaid-loading,
	.vega-loading {
		margin: 0;
		padding: 1rem;
		background: var(--code-block-bg, transparent);
		color: var(--color-text-muted, #6b7280);
		font-family: inherit;
		font-size: inherit;
	}

	.code-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 0.5rem 0.75rem;
		background: var(--code-block-header-bg, rgba(0, 0, 0, 0.03));
		border-bottom: 1px solid var(--code-block-border, #d1d5db);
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
		padding: 0.25rem 0.5rem;
		background: none;
		border: none;
		border-radius: 0.25rem;
		cursor: pointer;
		color: var(--color-text-secondary, #6b7280);
		font-size: 0.75rem;
		transition: all 0.15s ease;
	}

	.action-btn:hover {
		background: var(--color-bg-hover, #e5e7eb);
		color: var(--color-text-primary, #111827);
	}

	.action-btn.disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.text-btn {
		font-weight: 500;
	}

	.code-content {
		display: flex;
		overflow: auto;
		background: transparent;
	}

	.line-numbers {
		display: flex;
		flex-direction: column;
		padding: 0.75rem 0;
		min-width: 3rem;
		text-align: right;
		background: var(--code-block-line-numbers-bg, rgba(0, 0, 0, 0.02));
		border-right: 1px solid var(--code-block-border, #d1d5db);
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

	.result-files {
		padding: 0.75rem;
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.result-image {
		max-width: 100%;
		max-width: 36rem;
	}

	.collapsed-indicator {
		padding: 0.75rem 1rem;
		background: var(--code-block-bg, transparent);
	}

	.collapsed-text {
		color: var(--color-text-muted, #9ca3af);
		font-size: 0.8125rem;
		font-style: italic;
	}

	/* Dark theme */
	.dark-theme {
		border-color: var(--code-block-border, #4b5563);
	}

	.dark-theme .code-header {
		background: var(--code-block-header-bg, rgba(255, 255, 255, 0.05));
		border-color: var(--code-block-border, #4b5563);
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
		background: transparent;
	}

	.dark-theme .line-numbers {
		background: var(--code-block-line-numbers-bg, rgba(255, 255, 255, 0.03));
		border-color: var(--code-block-border, #4b5563);
	}

	.dark-theme .line-number {
		color: var(--color-text-muted-dark, #6b7280);
	}

	.dark-theme .render-error {
		background: var(--color-bg-error-dark, #450a0a);
		color: var(--color-text-error-dark, #fca5a5);
	}
</style>
