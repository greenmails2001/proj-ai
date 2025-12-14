<script lang="ts">
	/**
	 * Options Panel (TriliumNext-style)
	 *
	 * Settings modal with tabs:
	 * - Appearance (themes, fonts, layout)
	 * - Shortcuts (keyboard shortcuts editor)
	 * - Code Notes (syntax highlighting, etc)
	 * - Text Notes (editor settings)
	 * - Images & Files (upload settings)
	 * - Sync (backup, sync settings)
	 * - Advanced (developer options)
	 */
	import { createEventDispatcher, getContext, onMount } from 'svelte';
	import { fade, scale } from 'svelte/transition';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	export let show = false;

	// Active tab
	let activeTab = 'appearance';

	// Settings state (would be persisted to localStorage/API)
	let settings = {
		appearance: {
			theme: 'system' as 'light' | 'dark' | 'system',
			accentColor: '#3b82f6',
			fontSize: 14,
			fontFamily: 'default',
			sidebarWidth: 260,
			showLineNumbers: true,
			compactMode: false,
			nativeFrame: true
		},
		shortcuts: {
			'new-note': 'Ctrl+N',
			'new-sub-note': 'Ctrl+Shift+N',
			'search': 'Ctrl+Shift+F',
			'save': 'Ctrl+S',
			'close-tab': 'Ctrl+W',
			'bold': 'Ctrl+B',
			'italic': 'Ctrl+I',
			'underline': 'Ctrl+U',
			'strikethrough': 'Ctrl+Shift+S',
			'link': 'Ctrl+K',
			'code': 'Ctrl+`',
			'heading-1': 'Ctrl+1',
			'heading-2': 'Ctrl+2',
			'heading-3': 'Ctrl+3',
			'bullet-list': 'Ctrl+Shift+8',
			'numbered-list': 'Ctrl+Shift+7',
			'task-list': 'Ctrl+Shift+9',
			'undo': 'Ctrl+Z',
			'redo': 'Ctrl+Y',
			'zoom-in': 'Ctrl++',
			'zoom-out': 'Ctrl+-',
			'zoom-reset': 'Ctrl+0',
			'toggle-sidebar': 'Ctrl+\\',
			'focus-search': 'Ctrl+F',
			'quick-switcher': 'Ctrl+P'
		},
		codeNotes: {
			defaultLanguage: 'javascript',
			tabSize: 4,
			wordWrap: true,
			showMinimap: false,
			autoCloseBrackets: true,
			highlightActiveLine: true,
			matchBrackets: true
		},
		textNotes: {
			spellCheck: true,
			autoSave: true,
			autoSaveInterval: 5,
			showWordCount: true,
			defaultWidth: 'normal' as 'narrow' | 'normal' | 'wide' | 'full',
			enableMarkdownShortcuts: true
		},
		imagesFiles: {
			maxImageWidth: 800,
			compressImages: true,
			imageQuality: 85,
			preferredFormat: 'original' as 'original' | 'webp' | 'jpeg' | 'png',
			downloadPath: 'attachments'
		},
		sync: {
			autoSync: true,
			syncInterval: 30,
			showSyncStatus: true,
			exportFormat: 'zip' as 'zip' | 'markdown' | 'html',
			backupEnabled: true,
			backupInterval: 'daily' as 'hourly' | 'daily' | 'weekly'
		},
		advanced: {
			devTools: false,
			debugMode: false,
			experimentalFeatures: false,
			disableAnimations: false,
			cacheSize: 100,
			logLevel: 'info' as 'debug' | 'info' | 'warn' | 'error'
		}
	};

	// Tab definitions
	const tabs = [
		{ id: 'appearance', icon: '🎨', label: 'Appearance' },
		{ id: 'shortcuts', icon: '⌨️', label: 'Shortcuts' },
		{ id: 'code-notes', icon: '💻', label: 'Code Notes' },
		{ id: 'text-notes', icon: '📝', label: 'Text Notes' },
		{ id: 'images-files', icon: '🖼️', label: 'Images & Files' },
		{ id: 'sync', icon: '🔄', label: 'Sync & Backup' },
		{ id: 'advanced', icon: '⚙️', label: 'Advanced' }
	];

	// Available fonts
	const fonts = [
		{ value: 'default', label: 'System Default' },
		{ value: 'inter', label: 'Inter' },
		{ value: 'roboto', label: 'Roboto' },
		{ value: 'open-sans', label: 'Open Sans' },
		{ value: 'lato', label: 'Lato' },
		{ value: 'source-sans', label: 'Source Sans Pro' }
	];

	// Programming languages for code notes
	const languages = [
		{ value: 'javascript', label: 'JavaScript' },
		{ value: 'typescript', label: 'TypeScript' },
		{ value: 'python', label: 'Python' },
		{ value: 'html', label: 'HTML' },
		{ value: 'css', label: 'CSS' },
		{ value: 'sql', label: 'SQL' },
		{ value: 'json', label: 'JSON' },
		{ value: 'markdown', label: 'Markdown' },
		{ value: 'bash', label: 'Bash' },
		{ value: 'java', label: 'Java' },
		{ value: 'csharp', label: 'C#' },
		{ value: 'cpp', label: 'C++' },
		{ value: 'go', label: 'Go' },
		{ value: 'rust', label: 'Rust' }
	];

	// Editing shortcut
	let editingShortcut: string | null = null;
	let recordingKeys: string[] = [];

	const startRecordingShortcut = (shortcutId: string) => {
		editingShortcut = shortcutId;
		recordingKeys = [];
	};

	const handleKeyForShortcut = (e: KeyboardEvent) => {
		if (!editingShortcut) return;

		e.preventDefault();
		e.stopPropagation();

		const keys: string[] = [];
		if (e.ctrlKey) keys.push('Ctrl');
		if (e.altKey) keys.push('Alt');
		if (e.shiftKey) keys.push('Shift');
		if (e.metaKey) keys.push('Meta');

		if (e.key && !['Control', 'Alt', 'Shift', 'Meta'].includes(e.key)) {
			keys.push(e.key.length === 1 ? e.key.toUpperCase() : e.key);
		}

		if (keys.length > 0) {
			const shortcut = keys.join('+');
			settings.shortcuts[editingShortcut] = shortcut;
			editingShortcut = null;
		}
	};

	const cancelRecording = () => {
		editingShortcut = null;
	};

	const resetShortcut = (shortcutId: string) => {
		// Reset to default (would need default values stored somewhere)
		const defaults = {
			'new-note': 'Ctrl+N',
			'save': 'Ctrl+S',
			// ... etc
		};
		if (defaults[shortcutId]) {
			settings.shortcuts[shortcutId] = defaults[shortcutId];
		}
	};

	const close = () => {
		show = false;
		dispatch('close');
	};

	const saveSettings = () => {
		// Save to localStorage
		localStorage.setItem('trilium-settings', JSON.stringify(settings));
		dispatch('save', { settings });
		close();
	};

	const resetAllSettings = () => {
		if (confirm('Are you sure you want to reset all settings to defaults?')) {
			localStorage.removeItem('trilium-settings');
			// Reload page to apply defaults
			window.location.reload();
		}
	};

	// Load settings from localStorage on mount
	onMount(() => {
		const saved = localStorage.getItem('trilium-settings');
		if (saved) {
			try {
				const parsed = JSON.parse(saved);
				settings = { ...settings, ...parsed };
			} catch (e) {
				console.error('Failed to load settings:', e);
			}
		}
	});

	// Handle Escape key
	const handleKeyDown = (e: KeyboardEvent) => {
		if (e.key === 'Escape' && !editingShortcut) {
			close();
		}
	};
</script>

<svelte:window on:keydown={handleKeyDown} />

{#if show}
	<!-- Backdrop -->
	<div
		class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4"
		transition:fade={{ duration: 150 }}
		on:click={close}
		on:keydown={(e) => e.key === 'Escape' && close()}
	>
		<!-- Modal -->
		<div
			class="bg-white dark:bg-gray-900 rounded-xl shadow-2xl w-full max-w-4xl max-h-[85vh] flex flex-col overflow-hidden"
			transition:scale={{ duration: 200, start: 0.95 }}
			on:click|stopPropagation
		>
			<!-- Header -->
			<div class="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
				<div class="flex items-center gap-3">
					<span class="text-2xl">⚙️</span>
					<h2 class="text-xl font-semibold text-gray-900 dark:text-white">{$i18n.t('Options')}</h2>
				</div>
				<button
					class="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg transition"
					on:click={close}
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Content -->
			<div class="flex flex-1 overflow-hidden">
				<!-- Sidebar Tabs -->
				<div class="w-48 border-r border-gray-200 dark:border-gray-700 py-4 overflow-y-auto bg-gray-50 dark:bg-gray-800/50">
					{#each tabs as tab (tab.id)}
						<button
							class="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-left transition
								{activeTab === tab.id
									? 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 border-r-2 border-blue-500'
									: 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-700'}"
							on:click={() => (activeTab = tab.id)}
						>
							<span class="text-base">{tab.icon}</span>
							<span>{$i18n.t(tab.label)}</span>
						</button>
					{/each}
				</div>

				<!-- Tab Content -->
				<div class="flex-1 overflow-y-auto p-6">
					{#if activeTab === 'appearance'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Appearance')}</h3>

							<!-- Theme -->
							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Theme')}</label>
								<div class="flex gap-3">
									{#each ['light', 'dark', 'system'] as theme}
										<button
											class="flex-1 py-3 px-4 rounded-lg border-2 transition
												{settings.appearance.theme === theme
													? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
													: 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'}"
											on:click={() => (settings.appearance.theme = theme)}
										>
											<div class="text-2xl mb-1">
												{theme === 'light' ? '☀️' : theme === 'dark' ? '🌙' : '💻'}
											</div>
											<div class="text-sm font-medium capitalize">{$i18n.t(theme)}</div>
										</button>
									{/each}
								</div>
							</div>

							<!-- Accent Color -->
							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Accent Color')}</label>
								<div class="flex items-center gap-3">
									<input
										type="color"
										bind:value={settings.appearance.accentColor}
										class="w-12 h-10 rounded cursor-pointer"
									/>
									<input
										type="text"
										bind:value={settings.appearance.accentColor}
										class="flex-1 px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
									/>
								</div>
							</div>

							<!-- Font Size -->
							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Font Size')}: {settings.appearance.fontSize}px
								</label>
								<input
									type="range"
									min="10"
									max="24"
									bind:value={settings.appearance.fontSize}
									class="w-full"
								/>
							</div>

							<!-- Font Family -->
							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Font Family')}</label>
								<select
									bind:value={settings.appearance.fontFamily}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									{#each fonts as font}
										<option value={font.value}>{font.label}</option>
									{/each}
								</select>
							</div>

							<!-- Toggle options -->
							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.appearance.showLineNumbers} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Show line numbers')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.appearance.compactMode} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Compact mode')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.appearance.nativeFrame} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Use native window frame')}</span>
								</label>
							</div>
						</div>

					{:else if activeTab === 'shortcuts'}
						<div class="space-y-4">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Keyboard Shortcuts')}</h3>
							<p class="text-sm text-gray-500 mb-4">{$i18n.t('Click on a shortcut to change it. Press Escape to cancel.')}</p>

							{#if editingShortcut}
								<div class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" on:click={cancelRecording} on:keydown={handleKeyForShortcut}>
									<div class="bg-white dark:bg-gray-800 p-6 rounded-xl shadow-2xl text-center" on:click|stopPropagation>
										<div class="text-lg font-medium mb-2">{$i18n.t('Press new shortcut keys...')}</div>
										<div class="text-sm text-gray-500">{$i18n.t('Press Escape to cancel')}</div>
									</div>
								</div>
							{/if}

							<div class="space-y-1 max-h-[400px] overflow-y-auto">
								{#each Object.entries(settings.shortcuts) as [id, shortcut]}
									<div class="flex items-center justify-between py-2 px-3 hover:bg-gray-50 dark:hover:bg-gray-800 rounded-lg">
										<span class="text-sm text-gray-700 dark:text-gray-300 capitalize">
											{id.replace(/-/g, ' ')}
										</span>
										<div class="flex items-center gap-2">
											<button
												class="px-3 py-1 text-sm font-mono bg-gray-100 dark:bg-gray-700 rounded border border-gray-200 dark:border-gray-600 hover:bg-gray-200 dark:hover:bg-gray-600 transition"
												on:click={() => startRecordingShortcut(id)}
											>
												{shortcut}
											</button>
											<button
												class="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
												on:click={() => resetShortcut(id)}
												title={$i18n.t('Reset to default')}
											>
												<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
													<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
												</svg>
											</button>
										</div>
									</div>
								{/each}
							</div>
						</div>

					{:else if activeTab === 'code-notes'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Code Notes')}</h3>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Default Language')}</label>
								<select
									bind:value={settings.codeNotes.defaultLanguage}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									{#each languages as lang}
										<option value={lang.value}>{lang.label}</option>
									{/each}
								</select>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Tab Size')}: {settings.codeNotes.tabSize} spaces
								</label>
								<input
									type="range"
									min="2"
									max="8"
									bind:value={settings.codeNotes.tabSize}
									class="w-full"
								/>
							</div>

							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.codeNotes.wordWrap} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Word wrap')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.codeNotes.showMinimap} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Show minimap')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.codeNotes.autoCloseBrackets} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Auto-close brackets')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.codeNotes.highlightActiveLine} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Highlight active line')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.codeNotes.matchBrackets} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Match brackets')}</span>
								</label>
							</div>
						</div>

					{:else if activeTab === 'text-notes'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Text Notes')}</h3>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Default Note Width')}</label>
								<select
									bind:value={settings.textNotes.defaultWidth}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									<option value="narrow">{$i18n.t('Narrow')} (600px)</option>
									<option value="normal">{$i18n.t('Normal')} (800px)</option>
									<option value="wide">{$i18n.t('Wide')} (1000px)</option>
									<option value="full">{$i18n.t('Full Width')}</option>
								</select>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Auto-save interval')}: {settings.textNotes.autoSaveInterval} {$i18n.t('seconds')}
								</label>
								<input
									type="range"
									min="1"
									max="30"
									bind:value={settings.textNotes.autoSaveInterval}
									class="w-full"
								/>
							</div>

							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.textNotes.spellCheck} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Spell check')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.textNotes.autoSave} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Auto-save')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.textNotes.showWordCount} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Show word count')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.textNotes.enableMarkdownShortcuts} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Enable markdown shortcuts')}</span>
								</label>
							</div>
						</div>

					{:else if activeTab === 'images-files'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Images & Files')}</h3>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Max image width')}: {settings.imagesFiles.maxImageWidth}px
								</label>
								<input
									type="range"
									min="400"
									max="1920"
									step="100"
									bind:value={settings.imagesFiles.maxImageWidth}
									class="w-full"
								/>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Image quality')}: {settings.imagesFiles.imageQuality}%
								</label>
								<input
									type="range"
									min="50"
									max="100"
									bind:value={settings.imagesFiles.imageQuality}
									class="w-full"
								/>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Preferred Format')}</label>
								<select
									bind:value={settings.imagesFiles.preferredFormat}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									<option value="original">{$i18n.t('Keep Original')}</option>
									<option value="webp">WebP ({$i18n.t('smallest size')})</option>
									<option value="jpeg">JPEG</option>
									<option value="png">PNG ({$i18n.t('lossless')})</option>
								</select>
							</div>

							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.imagesFiles.compressImages} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Compress images on upload')}</span>
								</label>
							</div>
						</div>

					{:else if activeTab === 'sync'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Sync & Backup')}</h3>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Sync interval')}: {settings.sync.syncInterval} {$i18n.t('seconds')}
								</label>
								<input
									type="range"
									min="10"
									max="120"
									step="10"
									bind:value={settings.sync.syncInterval}
									class="w-full"
								/>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Export Format')}</label>
								<select
									bind:value={settings.sync.exportFormat}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									<option value="zip">{$i18n.t('ZIP Archive')}</option>
									<option value="markdown">{$i18n.t('Markdown Files')}</option>
									<option value="html">{$i18n.t('HTML Files')}</option>
								</select>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Backup Frequency')}</label>
								<select
									bind:value={settings.sync.backupInterval}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									<option value="hourly">{$i18n.t('Hourly')}</option>
									<option value="daily">{$i18n.t('Daily')}</option>
									<option value="weekly">{$i18n.t('Weekly')}</option>
								</select>
							</div>

							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.sync.autoSync} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Enable auto-sync')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.sync.showSyncStatus} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Show sync status')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.sync.backupEnabled} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Enable automatic backups')}</span>
								</label>
							</div>

							<!-- Action buttons -->
							<div class="flex gap-3 pt-4 border-t border-gray-200 dark:border-gray-700">
								<button class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm">
									{$i18n.t('Sync Now')}
								</button>
								<button class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition text-sm">
									{$i18n.t('Create Backup')}
								</button>
								<button class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition text-sm">
									{$i18n.t('Restore from Backup')}
								</button>
							</div>
						</div>

					{:else if activeTab === 'advanced'}
						<div class="space-y-6">
							<h3 class="text-lg font-medium text-gray-900 dark:text-white mb-4">{$i18n.t('Advanced')}</h3>

							<div class="p-4 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg">
								<div class="flex items-start gap-3">
									<span class="text-xl">⚠️</span>
									<div>
										<h4 class="font-medium text-yellow-800 dark:text-yellow-200">{$i18n.t('Warning')}</h4>
										<p class="text-sm text-yellow-700 dark:text-yellow-300 mt-1">
											{$i18n.t('These settings are for advanced users. Changing them may affect application performance or stability.')}
										</p>
									</div>
								</div>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">
									{$i18n.t('Cache size')}: {settings.advanced.cacheSize} MB
								</label>
								<input
									type="range"
									min="50"
									max="500"
									step="50"
									bind:value={settings.advanced.cacheSize}
									class="w-full"
								/>
							</div>

							<div class="space-y-2">
								<label class="block text-sm font-medium text-gray-700 dark:text-gray-300">{$i18n.t('Log Level')}</label>
								<select
									bind:value={settings.advanced.logLevel}
									class="w-full px-3 py-2 border border-gray-200 dark:border-gray-700 rounded-lg bg-white dark:bg-gray-800"
								>
									<option value="debug">Debug</option>
									<option value="info">Info</option>
									<option value="warn">Warning</option>
									<option value="error">Error</option>
								</select>
							</div>

							<div class="space-y-3">
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.advanced.devTools} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Enable developer tools')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.advanced.debugMode} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Debug mode')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.advanced.experimentalFeatures} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Enable experimental features')}</span>
								</label>
								<label class="flex items-center gap-3 cursor-pointer">
									<input type="checkbox" bind:checked={settings.advanced.disableAnimations} class="w-4 h-4 rounded" />
									<span class="text-sm">{$i18n.t('Disable animations')}</span>
								</label>
							</div>

							<!-- Danger zone -->
							<div class="pt-4 border-t border-gray-200 dark:border-gray-700">
								<h4 class="font-medium text-red-600 dark:text-red-400 mb-3">{$i18n.t('Danger Zone')}</h4>
								<button
									class="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition text-sm"
									on:click={resetAllSettings}
								>
									{$i18n.t('Reset All Settings')}
								</button>
							</div>
						</div>
					{/if}
				</div>
			</div>

			<!-- Footer -->
			<div class="px-6 py-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between bg-gray-50 dark:bg-gray-800/50">
				<button
					class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-200 transition text-sm"
					on:click={close}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					class="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition text-sm font-medium"
					on:click={saveSettings}
				>
					{$i18n.t('Save Settings')}
				</button>
			</div>
		</div>
	</div>
{/if}
