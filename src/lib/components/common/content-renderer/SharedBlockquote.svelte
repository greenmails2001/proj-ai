<script lang="ts">
	/**
	 * SharedBlockquote - Unified Blockquote/Alert Renderer
	 *
	 * Used by both Trilium Notebook and Chat Messages
	 * Features: GitHub-style alerts (note, tip, warning, caution, important)
	 *
	 * @version 1.0.0
	 */
	import type { BlockquoteConfig, AlertType, RenderContext } from './types';

	export let content: string = '';
	export let html: string = '';
	export let config: BlockquoteConfig = {};
	export let context: RenderContext = { mode: 'chat', theme: 'light', editable: false };

	// Detect alert type from content (GitHub-style)
	function detectAlertType(text: string): AlertType | null {
		const alertPatterns: Record<AlertType, RegExp> = {
			note: /^\[!NOTE\]/i,
			tip: /^\[!TIP\]/i,
			important: /^\[!IMPORTANT\]/i,
			warning: /^\[!WARNING\]/i,
			caution: /^\[!CAUTION\]/i
		};

		for (const [type, pattern] of Object.entries(alertPatterns)) {
			if (pattern.test(text.trim())) {
				return type as AlertType;
			}
		}
		return null;
	}

	// Remove alert marker from content
	function cleanAlertContent(text: string): string {
		return text.replace(/^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*/i, '').trim();
	}

	$: detectedType = config.alertType || detectAlertType(content || '');
	$: cleanedContent = detectedType ? cleanAlertContent(content || '') : (content || '');
	$: isAlert = detectedType !== null;

	// Alert configurations
	const alertConfig: Record<AlertType, { icon: string; label: string; colorClass: string }> = {
		note: {
			icon: '💡',
			label: 'Note',
			colorClass: 'alert-note'
		},
		tip: {
			icon: '✅',
			label: 'Tip',
			colorClass: 'alert-tip'
		},
		important: {
			icon: '📌',
			label: 'Important',
			colorClass: 'alert-important'
		},
		warning: {
			icon: '⚠️',
			label: 'Warning',
			colorClass: 'alert-warning'
		},
		caution: {
			icon: '🚨',
			label: 'Caution',
			colorClass: 'alert-caution'
		}
	};

	$: alertInfo = detectedType ? alertConfig[detectedType] : null;
</script>

{#if isAlert && alertInfo}
	<div
		class="shared-alert {alertInfo.colorClass}"
		class:dark-theme={context.theme === 'dark'}
	>
		<div class="alert-header">
			<span class="alert-icon">{alertInfo.icon}</span>
			<span class="alert-label">{config.title || alertInfo.label}</span>
		</div>
		<div class="alert-content">
			{#if html}
				{@html html}
			{:else}
				{cleanedContent}
			{/if}
		</div>
	</div>
{:else}
	<blockquote
		class="shared-blockquote"
		class:dark-theme={context.theme === 'dark'}
	>
		{#if html}
			{@html html}
		{:else}
			{content}
		{/if}
	</blockquote>
{/if}

<style>
	/* Standard blockquote */
	.shared-blockquote {
		margin: 1rem 0;
		padding: 0.75rem 1rem;
		border-left: 4px solid var(--color-border-blockquote, #d1d5db);
		background: var(--color-bg-blockquote, #f9fafb);
		color: var(--color-text-secondary, #4b5563);
		font-style: italic;
		border-radius: 0 0.375rem 0.375rem 0;
	}

	.shared-blockquote.dark-theme {
		border-color: var(--color-border-blockquote-dark, #4b5563);
		background: var(--color-bg-blockquote-dark, #1f2937);
		color: var(--color-text-secondary-dark, #9ca3af);
	}

	.shared-blockquote :global(p:first-child) {
		margin-top: 0;
	}

	.shared-blockquote :global(p:last-child) {
		margin-bottom: 0;
	}

	/* Alert styles */
	.shared-alert {
		margin: 1rem 0;
		padding: 0;
		border-radius: 0.5rem;
		border: 1px solid;
		overflow: hidden;
	}

	.alert-header {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 0.75rem;
		font-weight: 600;
		font-size: 0.875rem;
	}

	.alert-icon {
		font-size: 1rem;
	}

	.alert-content {
		padding: 0.75rem 1rem;
		font-size: 0.9375rem;
		line-height: 1.6;
	}

	.alert-content :global(p:first-child) {
		margin-top: 0;
	}

	.alert-content :global(p:last-child) {
		margin-bottom: 0;
	}

	/* Note - Blue */
	.alert-note {
		border-color: var(--color-alert-note-border, #93c5fd);
		background: var(--color-alert-note-bg, #eff6ff);
	}

	.alert-note .alert-header {
		background: var(--color-alert-note-header, #dbeafe);
		color: var(--color-alert-note-text, #1d4ed8);
	}

	.alert-note .alert-content {
		color: var(--color-alert-note-content, #1e40af);
	}

	/* Tip - Green */
	.alert-tip {
		border-color: var(--color-alert-tip-border, #86efac);
		background: var(--color-alert-tip-bg, #f0fdf4);
	}

	.alert-tip .alert-header {
		background: var(--color-alert-tip-header, #dcfce7);
		color: var(--color-alert-tip-text, #15803d);
	}

	.alert-tip .alert-content {
		color: var(--color-alert-tip-content, #166534);
	}

	/* Important - Purple */
	.alert-important {
		border-color: var(--color-alert-important-border, #c4b5fd);
		background: var(--color-alert-important-bg, #f5f3ff);
	}

	.alert-important .alert-header {
		background: var(--color-alert-important-header, #ede9fe);
		color: var(--color-alert-important-text, #7c3aed);
	}

	.alert-important .alert-content {
		color: var(--color-alert-important-content, #6d28d9);
	}

	/* Warning - Yellow/Orange */
	.alert-warning {
		border-color: var(--color-alert-warning-border, #fcd34d);
		background: var(--color-alert-warning-bg, #fffbeb);
	}

	.alert-warning .alert-header {
		background: var(--color-alert-warning-header, #fef3c7);
		color: var(--color-alert-warning-text, #b45309);
	}

	.alert-warning .alert-content {
		color: var(--color-alert-warning-content, #92400e);
	}

	/* Caution - Red */
	.alert-caution {
		border-color: var(--color-alert-caution-border, #fca5a5);
		background: var(--color-alert-caution-bg, #fef2f2);
	}

	.alert-caution .alert-header {
		background: var(--color-alert-caution-header, #fee2e2);
		color: var(--color-alert-caution-text, #dc2626);
	}

	.alert-caution .alert-content {
		color: var(--color-alert-caution-content, #b91c1c);
	}

	/* Dark theme variants */
	.shared-alert.dark-theme.alert-note {
		border-color: var(--color-alert-note-border-dark, #1d4ed8);
		background: var(--color-alert-note-bg-dark, #1e3a5f);
	}

	.shared-alert.dark-theme.alert-note .alert-header {
		background: var(--color-alert-note-header-dark, #1e40af);
		color: var(--color-alert-note-text-dark, #93c5fd);
	}

	.shared-alert.dark-theme.alert-note .alert-content {
		color: var(--color-alert-note-content-dark, #bfdbfe);
	}

	.shared-alert.dark-theme.alert-tip {
		border-color: var(--color-alert-tip-border-dark, #15803d);
		background: var(--color-alert-tip-bg-dark, #14532d);
	}

	.shared-alert.dark-theme.alert-tip .alert-header {
		background: var(--color-alert-tip-header-dark, #166534);
		color: var(--color-alert-tip-text-dark, #86efac);
	}

	.shared-alert.dark-theme.alert-tip .alert-content {
		color: var(--color-alert-tip-content-dark, #bbf7d0);
	}

	.shared-alert.dark-theme.alert-important {
		border-color: var(--color-alert-important-border-dark, #7c3aed);
		background: var(--color-alert-important-bg-dark, #4c1d95);
	}

	.shared-alert.dark-theme.alert-important .alert-header {
		background: var(--color-alert-important-header-dark, #6d28d9);
		color: var(--color-alert-important-text-dark, #c4b5fd);
	}

	.shared-alert.dark-theme.alert-important .alert-content {
		color: var(--color-alert-important-content-dark, #ddd6fe);
	}

	.shared-alert.dark-theme.alert-warning {
		border-color: var(--color-alert-warning-border-dark, #b45309);
		background: var(--color-alert-warning-bg-dark, #78350f);
	}

	.shared-alert.dark-theme.alert-warning .alert-header {
		background: var(--color-alert-warning-header-dark, #92400e);
		color: var(--color-alert-warning-text-dark, #fcd34d);
	}

	.shared-alert.dark-theme.alert-warning .alert-content {
		color: var(--color-alert-warning-content-dark, #fde68a);
	}

	.shared-alert.dark-theme.alert-caution {
		border-color: var(--color-alert-caution-border-dark, #dc2626);
		background: var(--color-alert-caution-bg-dark, #7f1d1d);
	}

	.shared-alert.dark-theme.alert-caution .alert-header {
		background: var(--color-alert-caution-header-dark, #b91c1c);
		color: var(--color-alert-caution-text-dark, #fca5a5);
	}

	.shared-alert.dark-theme.alert-caution .alert-content {
		color: var(--color-alert-caution-content-dark, #fecaca);
	}
</style>
