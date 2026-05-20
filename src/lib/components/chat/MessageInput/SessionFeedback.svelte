<script lang="ts">
	import { createEventDispatcher, getContext } from 'svelte';
	import { fade } from 'svelte/transition';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	export let visible = true;
	export let chatId: string = '';
	export let sessionId: string = '';

	const ratings = [
		{ value: 1, label: 'Bad', color: 'text-red-500 hover:bg-red-100 dark:hover:bg-red-900/30' },
		{ value: 2, label: 'Fine', color: 'text-yellow-500 hover:bg-yellow-100 dark:hover:bg-yellow-900/30' },
		{ value: 3, label: 'Good', color: 'text-green-500 hover:bg-green-100 dark:hover:bg-green-900/30' }
	];

	let selectedRating: number | null = null;
	let submitted = false;

	async function handleRating(value: number) {
		selectedRating = value;
		submitted = true;

		const feedbackData = {
			rating: value,
			chat_id: chatId,
			session_id: sessionId,
			timestamp: new Date().toISOString(),
			feedback_type: 'session_rating'
		};

		// Dispatch event for parent to handle
		dispatch('submit', feedbackData);

		// Store feedback in localStorage for persistence
		try {
			const stored = JSON.parse(localStorage.getItem('hbc_ai_feedback') || '[]');
			stored.push(feedbackData);
			// Keep last 100 feedbacks
			if (stored.length > 100) stored.shift();
			localStorage.setItem('hbc_ai_feedback', JSON.stringify(stored));
		} catch (e) {
			console.warn('Failed to store feedback:', e);
		}

		// Auto-dismiss after 1.5s
		setTimeout(() => {
			visible = false;
			dispatch('dismiss');
		}, 1500);
	}

	function handleDismiss() {
		visible = false;
		dispatch('dismiss');
	}
</script>

{#if visible}
	<div
		transition:fade={{ duration: 150 }}
		class="flex items-center justify-between gap-2 px-3 py-1.5 mb-1.5 text-xs
			   bg-gradient-to-r from-gray-50 to-gray-100 dark:from-gray-800/50 dark:to-gray-800/30
			   border border-gray-200 dark:border-gray-700
			   rounded-xl shadow-sm"
	>
		<span class="text-gray-600 dark:text-gray-300 whitespace-nowrap font-medium">
			How is HBC AI doing this session?
		</span>

		<div class="flex items-center gap-0.5">
			{#if !submitted}
				{#each ratings as rating}
					<button
						type="button"
						on:click={() => handleRating(rating.value)}
						class="px-2.5 py-1 text-xs font-semibold rounded-lg transition-all duration-150
							   {rating.color}
							   active:scale-95 border border-transparent
							   hover:border-current/20"
						title="{rating.value}: {rating.label}"
					>
						{rating.value}: {rating.label}
					</button>
				{/each}

				<button
					type="button"
					on:click={handleDismiss}
					class="ml-1.5 px-2 py-1 text-xs rounded-lg transition-all duration-150
						   text-gray-400 hover:text-gray-600
						   dark:text-gray-500 dark:hover:text-gray-300
						   hover:bg-gray-200 dark:hover:bg-gray-700
						   active:scale-95"
					title="0: Dismiss"
				>
					0: Dismiss
				</button>
			{:else}
				<span class="text-green-600 dark:text-green-400 font-semibold flex items-center gap-1">
					<svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
						<path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
					</svg>
					Thanks for your feedback!
				</span>
			{/if}
		</div>
	</div>
{/if}

<style>
	/* Subtle animation on hover */
	button:not(:disabled) {
		transition: transform 0.1s ease, background-color 0.15s ease;
	}
</style>
