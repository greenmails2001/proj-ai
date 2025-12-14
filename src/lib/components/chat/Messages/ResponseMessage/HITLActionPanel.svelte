<script lang="ts">
	import { createEventDispatcher, getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');
	const dispatch = createEventDispatcher();

	export let hitlData: {
		type: string;
		draft?: string;
		query?: string;
		message?: string;
		actions?: Array<{
			action: string;
			label: string;
			variant?: string;
		}>;
	} | null = null;

	export let threadId: string = '';
	export let runId: string = '';

	let feedback = '';
	let showFeedbackInput = false;
	let isSubmitting = false;

	$: actions = hitlData?.actions || [
		{ action: 'approve', label: '✅ Phê duyệt', variant: 'success' },
		{ action: 'reject', label: '❌ Từ chối', variant: 'danger' },
		{ action: 'edit', label: '✏️ Chỉnh sửa', variant: 'secondary' }
	];

	async function handleAction(action: string) {
		if (action === 'edit' && !showFeedbackInput) {
			showFeedbackInput = true;
			return;
		}

		isSubmitting = true;

		try {
			// Dispatch event to parent to handle resume
			dispatch('hitlAction', {
				action,
				feedback: action === 'edit' ? feedback : '',
				threadId,
				runId
			});
		} catch (error) {
			console.error('HITL action failed:', error);
		} finally {
			isSubmitting = false;
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			if (showFeedbackInput) {
				showFeedbackInput = false;
				feedback = '';
			} else {
				// ESC = Cancel/Reject
				handleAction('reject');
			}
		} else if (event.key === 'Enter' && event.ctrlKey) {
			// Ctrl+Enter = Submit current action
			if (showFeedbackInput) {
				handleAction('edit');
			} else {
				handleAction('approve');
			}
		}
	}

	function getButtonClass(variant: string) {
		switch (variant) {
			case 'success':
				return 'bg-green-600 hover:bg-green-700 text-white';
			case 'danger':
				return 'bg-red-600 hover:bg-red-700 text-white';
			case 'secondary':
				return 'bg-gray-600 hover:bg-gray-700 text-white';
			default:
				return 'bg-blue-600 hover:bg-blue-700 text-white';
		}
	}
</script>

<svelte:window on:keydown={handleKeydown} />

{#if hitlData}
	<div class="hitl-action-panel mt-4 p-4 rounded-lg bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800">
		<!-- Header -->
		<div class="flex items-center gap-2 mb-3">
			<span class="text-yellow-600 dark:text-yellow-400">
				<svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
					<path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd" />
				</svg>
			</span>
			<span class="font-semibold text-yellow-800 dark:text-yellow-200">
				{hitlData.message || 'Yêu cầu phê duyệt'}
			</span>
		</div>

		<!-- Draft preview -->
		{#if hitlData.draft}
			<div class="mb-3 p-3 rounded bg-white dark:bg-gray-800 text-sm max-h-40 overflow-y-auto">
				<div class="text-gray-500 dark:text-gray-400 text-xs mb-1">Nội dung cần duyệt:</div>
				<div class="text-gray-800 dark:text-gray-200 whitespace-pre-wrap">{hitlData.draft}</div>
			</div>
		{/if}

		<!-- Feedback input (shown when Edit is clicked) -->
		{#if showFeedbackInput}
			<div class="mb-3">
				<textarea
					bind:value={feedback}
					placeholder="Nhập yêu cầu chỉnh sửa... (Ctrl+Enter để gửi, ESC để hủy)"
					class="w-full p-2 text-sm rounded border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-800 dark:text-gray-200"
					rows="3"
					autofocus
				></textarea>
			</div>
		{/if}

		<!-- Action buttons -->
		<div class="flex flex-wrap gap-2">
			{#each actions as { action, label, variant }}
				<Tooltip content={action === 'approve' ? 'Ctrl+Enter' : action === 'reject' ? 'ESC' : ''}>
					<button
						on:click={() => handleAction(action)}
						disabled={isSubmitting}
						class="px-4 py-2 rounded-md text-sm font-medium transition-colors {getButtonClass(variant || 'secondary')} disabled:opacity-50"
					>
						{#if isSubmitting}
							<span class="animate-spin mr-1">⏳</span>
						{/if}
						{label}
					</button>
				</Tooltip>
			{/each}

			{#if showFeedbackInput}
				<button
					on:click={() => { showFeedbackInput = false; feedback = ''; }}
					class="px-4 py-2 rounded-md text-sm font-medium bg-gray-300 hover:bg-gray-400 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-800 dark:text-gray-200"
				>
					Hủy
				</button>
			{/if}
		</div>

		<!-- Keyboard shortcuts hint -->
		<div class="mt-3 text-xs text-gray-500 dark:text-gray-400">
			💡 Phím tắt: <kbd class="px-1 bg-gray-200 dark:bg-gray-700 rounded">Ctrl+Enter</kbd> = Phê duyệt,
			<kbd class="px-1 bg-gray-200 dark:bg-gray-700 rounded">ESC</kbd> = Từ chối/Hủy
		</div>
	</div>
{/if}

<style>
	.hitl-action-panel {
		animation: slideIn 0.3s ease-out;
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateY(-10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}
</style>
