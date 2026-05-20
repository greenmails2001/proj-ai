<script lang="ts">
	import { onMount } from 'svelte';
	import { themeStyle, settings } from '$lib/stores';
	import { updateUserSettings } from '$lib/apis/users';

	let currentTheme = 'default';
	let isSaving = false;

	const themeOptions = [
		{
			value: 'default',
			label: 'Default',
			description: 'Modern black theme',
			color: '#1A1818',
			preview: {
				bg: '#fafafa',
				text: '#18181b',
				accent: '#1A1818'
			}
		},
		{
			value: 'claude',
			label: 'Claude',
			description: 'Warm professional theme',
			color: '#D97706',
			preview: {
				bg: '#F8F7F5',
				text: '#1A1818',
				accent: '#D97706'
			}
		},
		{
			value: 'n9',
			label: 'N9',
			description: 'Notion-style minimal (cool gray)',
			color: '#37352F',
			preview: {
				bg: '#F7F6F3',
				text: '#37352F',
				accent: '#2F3437'
			}
		}
	];

	onMount(() => {
		// Priority: Backend settings > localStorage > default
		// Check if backend settings has themeStyle
		const backendTheme = $settings?.themeStyle;
		const localTheme = localStorage.getItem('themeStyle');

		if (backendTheme) {
			currentTheme = backendTheme;
			// Sync to localStorage for faster load next time
			localStorage.setItem('themeStyle', backendTheme);
		} else if (localTheme) {
			currentTheme = localTheme;
		} else {
			currentTheme = 'default';
		}

		themeStyle.set(currentTheme);

		// Apply theme to body (in case it was removed during page load)
		document.body.classList.remove('theme-default', 'theme-claude', 'theme-n9');
		document.body.classList.add(`theme-${currentTheme}`);
		console.log('[ThemeStyleSelector] Applied theme on mount:', currentTheme, '(backend:', backendTheme, ', local:', localTheme, ')');
	});

	async function selectTheme(value: string) {
		currentTheme = value;
		themeStyle.set(value);
		localStorage.setItem('themeStyle', value);

		// Apply theme immediately
		document.body.classList.remove('theme-default', 'theme-claude', 'theme-n9');
		document.body.classList.add(`theme-${value}`);

		// Sync to backend for cross-device persistence
		if (localStorage.token) {
			isSaving = true;
			try {
				// Merge themeStyle into existing settings
				const updatedSettings = { ...$settings, themeStyle: value };
				await settings.set(updatedSettings);
				await updateUserSettings(localStorage.token, { ui: updatedSettings });
				console.log('[ThemeStyleSelector] Theme synced to backend:', value);
			} catch (err) {
				console.error('[ThemeStyleSelector] Failed to sync theme to backend:', err);
				// Theme still works locally even if backend sync fails
			} finally {
				isSaving = false;
			}
		}
	}
</script>

<div class="theme-style-selector">
	<div class="section-header">
		<div class="header-row">
			<h3>Theme Style</h3>
			{#if isSaving}
				<span class="sync-indicator">
					<span class="sync-spinner"></span>
					Syncing...
				</span>
			{/if}
		</div>
		<p class="description">Choose your preferred color palette and styling (syncs across devices)</p>
	</div>

	<div class="theme-options">
		{#each themeOptions as option}
			<button
				class="theme-card"
				class:active={currentTheme === option.value}
				on:click={() => selectTheme(option.value)}
			>
				<div class="theme-preview" style="background: {option.preview.bg}">
					<div
						class="preview-element"
						style="background: {option.preview.accent}; width: 60%; height: 8px; border-radius: 4px;"
					></div>
					<div
						class="preview-element"
						style="background: {option.preview.text}; opacity: 0.3; width: 80%; height: 6px; margin-top: 8px; border-radius: 3px;"
					></div>
					<div
						class="preview-element"
						style="background: {option.preview.text}; opacity: 0.2; width: 50%; height: 6px; margin-top: 4px; border-radius: 3px;"
					></div>
				</div>

				<div class="theme-info">
					<div class="theme-label">
						<span class="theme-name">{option.label}</span>
						{#if currentTheme === option.value}
							<span class="active-badge">Active</span>
						{/if}
					</div>
					<p class="theme-description">{option.description}</p>
					<div class="theme-color-indicator" style="background: {option.color}"></div>
				</div>
			</button>
		{/each}
	</div>
</div>

<style>
	.theme-style-selector {
		padding: 0;
	}

	.section-header {
		margin-bottom: 20px;
	}

	.header-row {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.section-header h3 {
		font-size: 1rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
		margin: 0;
	}

	.sync-indicator {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		font-size: 0.75rem;
		color: var(--color-text-tertiary, #71717a);
	}

	.sync-spinner {
		width: 12px;
		height: 12px;
		border: 2px solid var(--color-border-light, #e4e4e7);
		border-top-color: var(--color-accent-primary, #1A1818);
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to { transform: rotate(360deg); }
	}

	.section-header .description {
		font-size: 0.875rem;
		color: var(--color-text-tertiary, #71717a);
		margin: 4px 0 0 0;
	}

	.theme-options {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
		gap: 16px;
	}

	.theme-card {
		display: flex;
		flex-direction: column;
		padding: 0;
		background: var(--color-bg-secondary, #f4f4f5);
		border: 2px solid var(--color-border-light, #e4e4e7);
		border-radius: 12px;
		cursor: pointer;
		transition: all 0.2s ease;
		overflow: hidden;
		text-align: left;
	}

	.theme-card:hover {
		border-color: var(--color-border-medium, #d4d4d8);
		transform: translateY(-2px);
		box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
	}

	.theme-card.active {
		border-color: var(--color-accent-primary, #1A1818);
		box-shadow: 0 0 0 3px rgba(26, 24, 24, 0.15);
	}

	/* Claude theme colors when active */
	.theme-claude .theme-card.active {
		border-color: #D97706;
		box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.1);
	}

	.theme-preview {
		padding: 24px;
		min-height: 120px;
		display: flex;
		flex-direction: column;
		justify-content: center;
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-info {
		padding: 16px;
	}

	.theme-label {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 6px;
	}

	.theme-name {
		font-size: 0.9375rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.active-badge {
		display: inline-block;
		padding: 2px 8px;
		background: var(--color-accent-primary, #1A1818);
		color: white;
		font-size: 0.6875rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		border-radius: 4px;
	}

	.theme-claude .active-badge,
	.theme-n9 .active-badge {
		background: #D97706;
	}

	.theme-description {
		font-size: 0.8125rem;
		color: var(--color-text-secondary, #52525b);
		margin: 0 0 12px 0;
		line-height: 1.4;
	}

	.theme-color-indicator {
		width: 24px;
		height: 24px;
		border-radius: 50%;
		border: 2px solid var(--color-border-light, #e4e4e7);
	}
</style>
