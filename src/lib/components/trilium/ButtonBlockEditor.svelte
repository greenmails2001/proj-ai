<script lang="ts">
	/**
	 * Button Block Editor Modal
	 *
	 * Ghost-style form editor for button properties:
	 * - Text label
	 * - URL/Link
	 * - Style (primary, secondary, outline, text)
	 * - Alignment (left, center, right)
	 */
	import { createEventDispatcher, getContext } from 'svelte';
	import { fade, scale } from 'svelte/transition';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	export let show = false;
	export let attrs = {
		text: 'Click me',
		url: '#',
		style: 'primary' as 'primary' | 'secondary' | 'outline' | 'text',
		align: 'center' as 'left' | 'center' | 'right'
	};

	let text = attrs.text;
	let url = attrs.url;
	let style = attrs.style;
	let align = attrs.align;

	$: if (show) {
		text = attrs.text;
		url = attrs.url;
		style = attrs.style;
		align = attrs.align;
	}

	const styles = [
		{ id: 'primary', name: 'Primary', class: 'bg-blue-600 text-white' },
		{ id: 'secondary', name: 'Secondary', class: 'bg-gray-600 text-white' },
		{ id: 'outline', name: 'Outline', class: 'border-2 border-blue-600 text-blue-600' },
		{ id: 'text', name: 'Text Only', class: 'text-blue-600' }
	];

	const alignments = [
		{ id: 'left', icon: '◀', name: 'Left' },
		{ id: 'center', icon: '●', name: 'Center' },
		{ id: 'right', icon: '▶', name: 'Right' }
	];

	function handleSave() {
		dispatch('save', { text, url, style, align });
		show = false;
	}

	function handleCancel() {
		dispatch('cancel');
		show = false;
	}

	function handleBackdropClick(e: MouseEvent) {
		if (e.target === e.currentTarget) {
			handleCancel();
		}
	}

	function handleKeyDown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			handleCancel();
		} else if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
			handleSave();
		}
	}
</script>

<svelte:window on:keydown={handleKeyDown} />

{#if show}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
		on:click={handleBackdropClick}
		transition:fade={{ duration: 150 }}
	>
		<div
			class="bg-white dark:bg-gray-800 rounded-xl shadow-2xl w-full max-w-md overflow-hidden"
			transition:scale={{ duration: 200, start: 0.95 }}
		>
			<!-- Header -->
			<div class="px-5 py-4 border-b border-gray-200 dark:border-gray-700">
				<h3 class="text-lg font-semibold text-gray-900 dark:text-white">
					{$i18n.t('Edit Button')}
				</h3>
			</div>

			<!-- Form -->
			<div class="p-5 space-y-4">
				<!-- Button Text -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						{$i18n.t('Button Text')}
					</label>
					<input
						type="text"
						bind:value={text}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600
							rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent
							bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
						placeholder="Enter button text"
					/>
				</div>

				<!-- URL -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
						{$i18n.t('Link URL')}
					</label>
					<input
						type="url"
						bind:value={url}
						class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600
							rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent
							bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
						placeholder="https://example.com"
					/>
				</div>

				<!-- Style Selection -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
						{$i18n.t('Button Style')}
					</label>
					<div class="grid grid-cols-2 gap-2">
						{#each styles as s (s.id)}
							<button
								type="button"
								class="px-4 py-2 rounded-lg font-medium text-sm transition-all
									{s.class}
									{style === s.id
										? 'ring-2 ring-offset-2 ring-blue-500 dark:ring-offset-gray-800'
										: 'opacity-60 hover:opacity-100'}"
								on:click={() => (style = s.id)}
							>
								{s.name}
							</button>
						{/each}
					</div>
				</div>

				<!-- Alignment -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
						{$i18n.t('Alignment')}
					</label>
					<div class="flex gap-2">
						{#each alignments as a (a.id)}
							<button
								type="button"
								class="flex-1 py-2 rounded-lg border transition-all
									{align === a.id
										? 'border-blue-500 bg-blue-50 dark:bg-blue-900/30 text-blue-600'
										: 'border-gray-300 dark:border-gray-600 hover:border-gray-400'}"
								on:click={() => (align = a.id)}
								title={a.name}
							>
								<span class="text-lg">{a.icon}</span>
							</button>
						{/each}
					</div>
				</div>

				<!-- Preview -->
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
						{$i18n.t('Preview')}
					</label>
					<div
						class="p-4 border border-gray-200 dark:border-gray-700 rounded-lg bg-gray-50 dark:bg-gray-900/50
							flex {align === 'left' ? 'justify-start' : align === 'right' ? 'justify-end' : 'justify-center'}"
					>
						<span
							class="px-6 py-3 rounded-lg font-medium transition-all
								{style === 'primary' ? 'bg-blue-600 text-white' : ''}
								{style === 'secondary' ? 'bg-gray-600 text-white' : ''}
								{style === 'outline' ? 'border-2 border-blue-600 text-blue-600' : ''}
								{style === 'text' ? 'text-blue-600' : ''}"
						>
							{text || 'Button'}
						</span>
					</div>
				</div>
			</div>

			<!-- Footer -->
			<div class="px-5 py-4 border-t border-gray-200 dark:border-gray-700 flex justify-end gap-2">
				<button
					type="button"
					class="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300
						hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition"
					on:click={handleCancel}
				>
					{$i18n.t('Cancel')}
				</button>
				<button
					type="button"
					class="px-4 py-2 text-sm font-medium text-white bg-blue-600
						hover:bg-blue-700 rounded-lg transition"
					on:click={handleSave}
				>
					{$i18n.t('Save Changes')}
				</button>
			</div>
		</div>
	</div>
{/if}
