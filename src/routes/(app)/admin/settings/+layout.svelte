<script lang="ts">
	import { writable } from 'svelte/store';
	import AdminSettingsAssistant from '$lib/components/admin/AdminSettingsAssistant.svelte';

	// Global state for assistant
	let showAssistant = writable(true);
	let selectedSetting = writable<string | null>(null);

	// Toggle assistant panel
	function toggleAssistant() {
		showAssistant.update((v) => !v);
	}

	// Export for child components to access
	export { showAssistant, selectedSetting };
</script>

<div class="admin-settings-layout h-full flex">
	<!-- Frame A: Settings Configuration (existing Settings component) -->
	<div class="frame-a flex-1 overflow-y-auto transition-all duration-300 {$showAssistant ? 'pr-2' : ''}">
		<slot />
	</div>

	<!-- Frame B: AI Assistant -->
	{#if $showAssistant}
		<div class="frame-b w-96 overflow-hidden border-l border-gray-200 dark:border-gray-700 transition-all duration-300 animate-slideIn">
			<AdminSettingsAssistant
				selectedSetting={$selectedSetting}
				onClose={toggleAssistant}
			/>
		</div>
	{/if}

	<!-- Toggle Button (when assistant hidden) -->
	{#if !$showAssistant}
		<button
			on:click={toggleAssistant}
			class="fixed bottom-6 right-6 p-4 bg-gradient-to-r from-blue-500 to-purple-500 text-white rounded-full shadow-lg hover:shadow-xl hover:scale-110 transition-all z-50"
			title="Open AI Assistant"
		>
			<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
			</svg>
		</button>
	{/if}
</div>

<style>
	.admin-settings-layout {
		max-height: calc(100vh - 100px);
	}

	.frame-a {
		min-width: 0; /* Prevent flex child from overflowing */
	}

	.frame-b {
		box-shadow: -4px 0 12px rgba(0, 0, 0, 0.1);
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateX(20px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	.animate-slideIn {
		animation: slideIn 0.3s ease-out;
	}

	/* Mobile responsive */
	@media (max-width: 1024px) {
		.frame-b {
			position: fixed;
			right: 0;
			top: 0;
			bottom: 0;
			z-index: 50;
			width: 90%;
			max-width: 384px;
		}
	}

	/* Tablet responsive */
	@media (max-width: 1280px) and (min-width: 1025px) {
		.frame-b {
			width: 320px; /* Narrower on tablets */
		}
	}
</style>
