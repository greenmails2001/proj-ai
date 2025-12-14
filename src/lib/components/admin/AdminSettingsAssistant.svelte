<script lang="ts">
	import { onMount } from 'svelte';
	import { marked } from 'marked';

	export let selectedSetting: string | null = null;
	export let onClose: (() => void) | null = null;

	interface Message {
		role: 'user' | 'assistant';
		content: string;
		timestamp: Date;
		metadata?: {
			tokenCost?: number;
			estimatedCost?: number;
		};
	}

	let messages: Message[] = [];
	let userInput = '';
	let isLoading = false;
	let suggestedQuestions: string[] = [];
	let messageContainer: HTMLDivElement;

	// Auto-generate suggested questions when setting is selected
	$: if (selectedSetting) {
		generateSuggestedQuestions(selectedSetting);
	}

	onMount(() => {
		// Welcome message
		messages = [
			{
				role: 'assistant',
				content: `👋 Xin chào! Tôi là AI Assistant cho Admin Settings.

Tôi có thể giúp bạn:
- 📖 Giải thích ý nghĩa của settings
- 💰 Ước tính token cost
- 💡 Gợi ý best practices
- 🔍 Phân tích impact của thay đổi

Hãy chọn một setting hoặc hỏi tôi bất kỳ câu hỏi nào!`,
				timestamp: new Date()
			}
		];
	});

	async function generateSuggestedQuestions(setting: string) {
		try {
			// Call LangGraph API
			const response = await fetch('http://192.168.1.247:8100/api/admin/assistant/suggest', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ setting })
			});

			if (!response.ok) {
				throw new Error(`API error: ${response.statusText}`);
			}

			const data = await response.json();
			suggestedQuestions = data.suggestions || [];
		} catch (error) {
			console.error('Failed to generate suggestions:', error);
			// Fallback to template-based suggestions
			suggestedQuestions = [
				`${setting} có ý nghĩa gì?`,
				`Thay đổi ${setting} ảnh hưởng thế nào?`,
				`Best practices cho ${setting}?`,
				`${setting} tốn bao nhiêu token?`
			];
		}
	}

	async function sendMessage() {
		if (!userInput.trim() || isLoading) return;

		const userMessage: Message = {
			role: 'user',
			content: userInput,
			timestamp: new Date()
		};

		messages = [...messages, userMessage];
		userInput = '';
		isLoading = true;

		// Scroll to bottom
		setTimeout(() => {
			if (messageContainer) {
				messageContainer.scrollTop = messageContainer.scrollHeight;
			}
		}, 100);

		try {
			// Call LangGraph API
			const response = await fetch('http://192.168.1.247:8100/api/admin/assistant/chat', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					message: userMessage.content,
					setting: selectedSetting,
					history: messages
				})
			});

			if (!response.ok) {
				throw new Error(`API error: ${response.statusText}`);
			}

			const data = await response.json();

			const assistantMessage: Message = {
				role: 'assistant',
				content: data.answer,
				timestamp: new Date(),
				metadata: data.metadata?.cost_estimate ? {
					tokenCost: data.metadata.cost_estimate.training_tokens || 0,
					estimatedCost: data.metadata.cost_estimate.training_cost_usd || 0
				} : undefined
			};

			messages = [...messages, assistantMessage];
		} catch (error) {
			console.error('Failed to get assistant response:', error);
			messages = [
				...messages,
				{
					role: 'assistant',
					content: '❌ Có lỗi xảy ra. Vui lòng thử lại.',
					timestamp: new Date()
				}
			];
		} finally {
			isLoading = false;

			// Scroll to bottom after response
			setTimeout(() => {
				if (messageContainer) {
					messageContainer.scrollTop = messageContainer.scrollHeight;
				}
			}, 100);
		}
	}

	function handleQuestionClick(question: string) {
		userInput = question;
		sendMessage();
	}

	function handleKeyPress(event: KeyboardEvent) {
		if (event.key === 'Enter' && !event.shiftKey) {
			event.preventDefault();
			sendMessage();
		}
	}
</script>

<div class="admin-assistant h-full flex flex-col bg-gradient-to-b from-blue-50 to-purple-50 dark:from-gray-900 dark:to-gray-800">
	<!-- Header -->
	<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700 bg-white/50 dark:bg-gray-800/50 backdrop-blur-sm">
		<div class="flex items-center gap-2">
			<div class="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-purple-500 flex items-center justify-center">
				<span class="text-white text-sm font-semibold">AI</span>
			</div>
			<div>
				<h3 class="font-semibold text-gray-900 dark:text-white">Admin Assistant</h3>
				<p class="text-xs text-gray-500 dark:text-gray-400">Powered by LangGraph</p>
			</div>
		</div>
		{#if onClose}
			<button
				on:click={onClose}
				class="p-2 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition"
				title="Close assistant"
			>
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
				</svg>
			</button>
		{/if}
	</div>

	<!-- Messages Container -->
	<div bind:this={messageContainer} class="flex-1 overflow-y-auto p-4 space-y-4">
		{#each messages as message}
			<div class="message {message.role === 'user' ? 'user-message' : 'assistant-message'}">
				<div class="message-bubble {message.role === 'user'
					? 'bg-blue-500 text-white ml-auto'
					: 'bg-white dark:bg-gray-800 text-gray-900 dark:text-white'} rounded-2xl p-4 max-w-[85%] shadow-sm">
					<div class="message-content">
						{@html marked.parse(message.content)}
					</div>
					<div class="text-xs opacity-70 mt-2">
						{message.timestamp.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })}
					</div>
					{#if message.metadata?.tokenCost}
						<div class="mt-2 pt-2 border-t border-gray-200 dark:border-gray-700 text-xs">
							<span class="font-semibold">Tokens:</span> {message.metadata.tokenCost.toLocaleString()}
							{#if message.metadata.estimatedCost}
								• <span class="font-semibold">Cost:</span> ${message.metadata.estimatedCost.toFixed(3)}
							{/if}
						</div>
					{/if}
				</div>
			</div>
		{/each}

		{#if isLoading}
			<div class="assistant-message">
				<div class="message-bubble bg-white dark:bg-gray-800 rounded-2xl p-4 max-w-[85%] shadow-sm">
					<div class="flex items-center gap-2">
						<div class="animate-spin rounded-full h-4 w-4 border-2 border-blue-500 border-t-transparent"></div>
						<span class="text-sm text-gray-500 dark:text-gray-400">Đang suy nghĩ...</span>
					</div>
				</div>
			</div>
		{/if}
	</div>

	<!-- Suggested Questions -->
	{#if suggestedQuestions.length > 0 && !isLoading}
		<div class="px-4 py-2 border-t border-gray-200 dark:border-gray-700 bg-white/50 dark:bg-gray-800/50">
			<p class="text-xs font-semibold text-gray-500 dark:text-gray-400 mb-2">💡 Câu hỏi gợi ý:</p>
			<div class="flex flex-col gap-1">
				{#each suggestedQuestions as question}
					<button
						on:click={() => handleQuestionClick(question)}
						class="text-left text-sm px-3 py-2 rounded-lg bg-white dark:bg-gray-800 hover:bg-blue-50 dark:hover:bg-blue-900/20 border border-gray-200 dark:border-gray-700 transition"
					>
						{question}
					</button>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Input Area -->
	<div class="p-4 border-t border-gray-200 dark:border-gray-700 bg-white/50 dark:bg-gray-800/50">
		<div class="flex gap-2">
			<textarea
				bind:value={userInput}
				on:keypress={handleKeyPress}
				placeholder="Hỏi về settings..."
				rows="2"
				class="flex-1 px-4 py-2 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
				disabled={isLoading}
			/>
			<button
				on:click={sendMessage}
				disabled={!userInput.trim() || isLoading}
				class="px-4 py-2 rounded-lg bg-blue-500 hover:bg-blue-600 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium transition self-end"
				title="Send message (Enter)"
			>
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
				</svg>
			</button>
		</div>
		<p class="text-xs text-gray-500 dark:text-gray-400 mt-2">
			⏎ Enter để gửi • Shift+Enter xuống dòng • Phase 2: Demo mode
		</p>
	</div>
</div>

<style>
	.message {
		display: flex;
	}

	.user-message {
		justify-content: flex-end;
	}

	.assistant-message {
		justify-content: flex-start;
	}

	.message-bubble {
		animation: slideIn 0.2s ease-out;
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.message-content :global(h1),
	.message-content :global(h2),
	.message-content :global(h3) {
		font-weight: 600;
		margin-top: 0.5rem;
		margin-bottom: 0.25rem;
	}

	.message-content :global(p) {
		margin-bottom: 0.5rem;
	}

	.message-content :global(ul),
	.message-content :global(ol) {
		margin-left: 1.5rem;
		margin-bottom: 0.5rem;
	}

	.message-content :global(code) {
		background-color: rgba(0, 0, 0, 0.1);
		padding: 0.125rem 0.25rem;
		border-radius: 0.25rem;
		font-size: 0.875rem;
	}

	.message-content :global(pre) {
		background-color: rgba(0, 0, 0, 0.1);
		padding: 0.5rem;
		border-radius: 0.5rem;
		overflow-x: auto;
		margin-bottom: 0.5rem;
	}

	.message-content :global(strong) {
		font-weight: 600;
	}

	.message-content :global(em) {
		font-style: italic;
	}
</style>
