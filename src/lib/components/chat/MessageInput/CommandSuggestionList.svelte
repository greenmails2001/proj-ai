<script lang="ts">
	import { knowledge, prompts } from '$lib/stores';

	import { getPrompts } from '$lib/apis/prompts';
	import { getKnowledgeBases } from '$lib/apis/knowledge';

	import Prompts from './Commands/Prompts.svelte';
	import Knowledge from './Commands/Knowledge.svelte';
	import Models from './Commands/Models.svelte';
	import HbcAICommands from './Commands/HbcAICommands.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	import { onMount } from 'svelte';

	// Tab state for '/' commands (prompts vs hbcai)
	let activeTab: 'prompts' | 'hbcai' = 'hbcai'; // Default to HbcAI commands

	export let char = '';
	export let query = '';
	export let command: (payload: { id: string; label: string }) => void;

	export let onSelect = (e) => {};
	export let onUpload = (e) => {};
	export let insertTextHandler = (text) => {};

	let suggestionElement = null;
	let loading = false;
	let filteredItems = [];

	const init = async () => {
		loading = true;
		await Promise.all([
			(async () => {
				prompts.set(await getPrompts(localStorage.token));
			})(),
			(async () => {
				knowledge.set(await getKnowledgeBases(localStorage.token));
			})()
		]);
		loading = false;
	};

	onMount(() => {
		init();
	});

	const onKeyDown = (event: KeyboardEvent) => {
		if (!['ArrowUp', 'ArrowDown', 'Enter', 'Tab', 'Escape'].includes(event.key)) return false;

		if (event.key === 'ArrowUp') {
			suggestionElement?.selectUp();
			const item = document.querySelector(`[data-selected="true"]`);
			item?.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
			return true;
		}
		if (event.key === 'ArrowDown') {
			suggestionElement?.selectDown();
			const item = document.querySelector(`[data-selected="true"]`);
			item?.scrollIntoView({ block: 'center', inline: 'nearest', behavior: 'instant' });
			return true;
		}
		if (event.key === 'Enter' || event.key === 'Tab') {
			suggestionElement?.select();

			if (event.key === 'Enter') {
				event.preventDefault();
			}
			return true;
		}
		if (event.key === 'Escape') {
			return true;
		}
		return false;
	};

	// This method will be called from the suggestion renderer
	// @ts-ignore
	export function _onKeyDown(event: KeyboardEvent) {
		return onKeyDown(event);
	}
</script>

<div
	class="{(filteredItems ?? []).length > 0
		? ''
		: 'hidden'} rounded-2xl shadow-lg border border-gray-200 dark:border-gray-800 flex flex-col bg-white dark:bg-gray-850 p-1.5
		{char === '/' && activeTab === 'hbcai' ? 'w-[500px]' : 'w-80'}"
	id="suggestions-container"
>
	<div class="overflow-y-auto scrollbar-thin max-h-[420px]">
		{#if !loading}
			{#if char === '/'}
				<!-- Tab switcher for / commands -->
				<div class="flex border-b border-gray-200 dark:border-gray-700 mb-1 px-1">
					<button
						type="button"
						class="px-3 py-1 text-xs font-medium
							{activeTab === 'hbcai'
							? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-500'
							: 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
						on:click={() => (activeTab = 'hbcai')}
					>
						🤖 HbcAI (120+)
					</button>
					<button
						type="button"
						class="px-3 py-1 text-xs font-medium
							{activeTab === 'prompts'
							? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-500'
							: 'text-gray-500 dark:text-gray-400 hover:text-gray-700'}"
						on:click={() => (activeTab = 'prompts')}
					>
						📝 Prompts
					</button>
				</div>

				{#if activeTab === 'hbcai'}
					<HbcAICommands
						bind:this={suggestionElement}
						{query}
						bind:filteredItems
						onSelect={(e) => {
							const { type, data } = e;

							if (type === 'hbcai-command' || type === 'hbcai-template') {
								// Insert the query text
								insertTextHandler(data.query);

								// Clear filtered items to close dropdown immediately
								filteredItems = [];

								// For local commands (e.g., /excelai), trigger auto-submit
								if (data.isLocal) {
									onSelect({
										type: 'hbcai-local-command',
										data: data
									});
								}
							} else if (type === 'hbcai-navigate') {
								// Update input to show current path (for tree navigation)
								insertTextHandler(data.path);
								// Keep dropdown open by NOT clearing filteredItems
							}
						}}
					/>
				{:else}
					<Prompts
						bind:this={suggestionElement}
						{query}
						bind:filteredItems
						prompts={$prompts ?? []}
						onSelect={(e) => {
							const { type, data } = e;

							if (type === 'prompt') {
								insertTextHandler(data.content);
							}
						}}
					/>
				{/if}
			{:else if char === '#'}
				<Knowledge
					bind:this={suggestionElement}
					{query}
					bind:filteredItems
					knowledge={$knowledge ?? []}
					onSelect={(e) => {
						const { type, data } = e;

						if (type === 'knowledge') {
							insertTextHandler('');

							onUpload({
								type: 'file',
								data: data
							});
						} else if (type === 'youtube') {
							insertTextHandler('');

							onUpload({
								type: 'youtube',
								data: data
							});
						} else if (type === 'web') {
							insertTextHandler('');

							onUpload({
								type: 'web',
								data: data
							});
						}
					}}
				/>
			{:else if char === '@'}
				<Models
					bind:this={suggestionElement}
					{query}
					bind:filteredItems
					onSelect={(e) => {
						const { type, data } = e;

						if (type === 'model') {
							insertTextHandler('');

							onSelect({
								type: 'model',
								data: data
							});
						}
					}}
				/>
			{/if}
		{:else}
			<div class="py-4 flex flex-col w-full rounded-xl text-gray-700 dark:text-gray-300">
				<Spinner />
			</div>
		{/if}
	</div>
</div>
