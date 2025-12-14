<script lang="ts">
	/**
	 * CodeArtifact.svelte
	 *
	 * Renders code artifacts with syntax highlighting,
	 * copy button, and download functionality.
	 */

	import { toast } from 'svelte-sonner';
	import { onMount } from 'svelte';

	export let id: string;
	export let language: string = 'plaintext';
	export let title: string = 'Code';
	export let content: string = '';

	let copied = false;
	let downloadEnabled = true;

	// Copy to clipboard
	async function copyToClipboard() {
		try {
			await navigator.clipboard.writeText(content);
			copied = true;
			toast.success('Code copied to clipboard');
			setTimeout(() => {
				copied = false;
			}, 2000);
		} catch (err) {
			toast.error('Failed to copy code');
			console.error('Copy failed:', err);
		}
	}

	// Download as file
	function downloadCode() {
		const extensions: Record<string, string> = {
			javascript: 'js',
			typescript: 'ts',
			python: 'py',
			java: 'java',
			cpp: 'cpp',
			csharp: 'cs',
			ruby: 'rb',
			go: 'go',
			rust: 'rs',
			php: 'php',
			swift: 'swift',
			kotlin: 'kt',
			html: 'html',
			css: 'css',
			json: 'json',
			xml: 'xml',
			yaml: 'yml',
			sql: 'sql',
			bash: 'sh',
			powershell: 'ps1',
			plaintext: 'txt'
		};

		const extension = extensions[language.toLowerCase()] || 'txt';
		const filename = `${title.toLowerCase().replace(/\s+/g, '_')}.${extension}`;

		const blob = new Blob([content], { type: 'text/plain' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = filename;
		document.body.appendChild(a);
		a.click();
		document.body.removeChild(a);
		URL.revokeObjectURL(url);

		toast.success(`Downloaded ${filename}`);
	}

	// Language display names
	const languageNames: Record<string, string> = {
		javascript: 'JavaScript',
		typescript: 'TypeScript',
		python: 'Python',
		java: 'Java',
		cpp: 'C++',
		csharp: 'C#',
		ruby: 'Ruby',
		go: 'Go',
		rust: 'Rust',
		php: 'PHP',
		swift: 'Swift',
		kotlin: 'Kotlin',
		html: 'HTML',
		css: 'CSS',
		json: 'JSON',
		xml: 'XML',
		yaml: 'YAML',
		sql: 'SQL',
		bash: 'Bash',
		powershell: 'PowerShell',
		plaintext: 'Plain Text'
	};

	$: displayLanguage = languageNames[language.toLowerCase()] || language.toUpperCase();
</script>

<div class="code-artifact" data-artifact-id={id}>
	<!-- Header -->
	<div class="artifact-header">
		<div class="artifact-info">
			<span class="artifact-icon">💻</span>
			<span class="artifact-title">{title}</span>
			<span class="artifact-language">{displayLanguage}</span>
		</div>
		<div class="artifact-actions">
			<button
				class="action-btn copy-btn"
				class:copied
				on:click={copyToClipboard}
				title="Copy code"
			>
				{#if copied}
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
						<path
							d="M20 6L9 17L4 12"
							stroke-width="2"
							stroke-linecap="round"
							stroke-linejoin="round"
						/>
					</svg>
					<span>Copied!</span>
				{:else}
					<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
						<rect x="9" y="9" width="13" height="13" rx="2" stroke-width="2" />
						<path
							d="M5 15H4C2.89543 15 2 14.1046 2 13V4C2 2.89543 2.89543 2 4 2H13C14.1046 2 15 2.89543 15 4V5"
							stroke-width="2"
						/>
					</svg>
					<span>Copy</span>
				{/if}
			</button>
			<button class="action-btn download-btn" on:click={downloadCode} title="Download file">
				<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
					<path d="M21 15V19C21 20.1046 20.1046 21 19 21H5C3.89543 21 3 20.1046 3 19V15" />
					<path d="M7 10L12 15L17 10" stroke-width="2" stroke-linecap="round" />
					<path d="M12 15V3" stroke-width="2" stroke-linecap="round" />
				</svg>
				<span>Download</span>
			</button>
		</div>
	</div>

	<!-- Code Content -->
	<div class="artifact-content">
		<pre><code class="language-{language}">{content}</code></pre>
	</div>
</div>

<style>
	.code-artifact {
		background: var(--color-bg-secondary, #f4f4f5);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 12px;
		overflow: hidden;
		margin: 12px 0;
	}

	.theme-claude .code-artifact {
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

	.theme-claude .artifact-title {
		color: var(--color-text-primary, #1a1818);
	}

	.artifact-language {
		font-size: 0.8125rem;
		color: var(--color-text-tertiary, #71717a);
		background: var(--color-bg-primary, #ffffff);
		padding: 2px 8px;
		border-radius: 4px;
		border: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .artifact-language {
		color: var(--color-text-tertiary, #6b6560);
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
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

	.theme-claude .action-btn {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
		color: var(--color-text-secondary, #57534e);
	}

	.action-btn:hover {
		background: var(--color-bg-secondary, #f4f4f5);
		border-color: var(--color-border-medium, #d4d4d8);
		transform: translateY(-1px);
		box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
	}

	.theme-claude .action-btn:hover {
		background: var(--color-bg-secondary, #f8f7f5);
		border-color: var(--color-border-medium, #d1ccc3);
	}

	.action-btn svg {
		color: var(--color-text-tertiary, #71717a);
	}

	.theme-claude .action-btn svg {
		color: var(--color-text-tertiary, #6b6560);
	}

	.action-btn.copied {
		background: var(--color-accent-primary, #d946ef);
		border-color: var(--color-accent-primary, #d946ef);
		color: white;
	}

	.theme-claude .action-btn.copied {
		background: var(--color-accent-primary, #d97706);
		border-color: var(--color-accent-primary, #d97706);
	}

	.action-btn.copied svg {
		color: white;
	}

	.artifact-content {
		padding: 16px;
		overflow-x: auto;
		background: var(--color-bg-primary, #ffffff);
	}

	.theme-claude .artifact-content {
		background: var(--color-bg-primary, #ffffff);
	}

	.artifact-content pre {
		margin: 0;
		font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
		font-size: 0.875rem;
		line-height: 1.6;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .artifact-content pre {
		color: var(--color-text-primary, #1a1818);
	}

	.artifact-content code {
		display: block;
		white-space: pre;
		word-wrap: normal;
	}

	/* Scrollbar styling */
	.artifact-content::-webkit-scrollbar {
		height: 8px;
	}

	.artifact-content::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f4f4f5);
		border-radius: 4px;
	}

	.artifact-content::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d4d4d8);
		border-radius: 4px;
	}

	.theme-claude .artifact-content::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.theme-claude .artifact-content::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d1ccc3);
	}
</style>
