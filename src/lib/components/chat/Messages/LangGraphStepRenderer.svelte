<script lang="ts">
	/**
	 * LangGraph Step Renderer
	 * Renders LangGraph workflow steps with Claude-style sub-blocks
	 *
	 * Features:
	 * - Main blocks: always expanded by default, has expand/collapse button
	 * - Sub-blocks: Claude artifact style - indented, bordered, collapsible if long
	 * - Click sub-block to open in Frame B for full visualization
	 * - Supports: mermaid, code, html, visualization
	 * - Timeline animation with pulsing indicators (2025-12-05)
	 * - Todo task blocks with check marks
	 * - Step-by-step progression following LangGraph patterns
	 *
	 * Usage:
	 * <LangGraphStepRenderer steps={extractedSteps} isStreaming={!message.done} />
	 */
	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import { slide, fade } from 'svelte/transition';
	import type { LangGraphStep } from '$lib/utils/contentClassifier';
	import { claudeArtifactsActions } from '$lib/stores/claudeArtifacts';
	import { getLocalizedStepName, getLocalizedStatus, detectLanguage } from '$lib/utils/stepNameLocalization';

	export let steps: LangGraphStep[] = [];
	export let isStreaming: boolean = false;
	export let tokenCount: number = 0;
	export let todos: TodoItem[] = [];
	export let chatId: string = ''; // Required for artifact store
	export let queryText: string = ''; // For language detection

	// Todo item interface
	interface TodoItem {
		content: string;
		status: 'pending' | 'in_progress' | 'completed';
		activeForm?: string;
	}

	const dispatch = createEventDispatcher();

	// Track expanded state for main blocks
	let expandedSteps: Record<number, boolean> = {};

	// Track expanded state for sub-blocks (collapsed by default if long)
	let expandedSubBlocks: Record<string, boolean> = {};

	// Threshold for collapsing sub-blocks
	const SUB_BLOCK_COLLAPSE_THRESHOLD = 8; // lines

	// Load saved settings from localStorage
	let patternStyles: Record<string, { color: string; icon: string }> = {};

	// Time tracking
	let startTime: number = Date.now();
	let elapsedSeconds: number = 0;
	let timerInterval: ReturnType<typeof setInterval> | null = null;

	// Estimated token count
	let displayTokens: number = 0;

	// Detect language from query text
	$: locale = detectLanguage(queryText);

	onMount(() => {
		loadSettings();
		startTimer();
		// Default: expand all main blocks
		steps.forEach(step => {
			expandedSteps[step.id] = true;
		});
	});

	onDestroy(() => {
		stopTimer();
	});

	function startTimer() {
		startTime = Date.now();
		timerInterval = setInterval(() => {
			elapsedSeconds = Math.floor((Date.now() - startTime) / 1000);
			if (isStreaming) {
				const totalContent = steps.reduce((acc, s) => acc + (s.content?.length || 0), 0);
				displayTokens = Math.floor(totalContent / 4);
			}
		}, 100);
	}

	function stopTimer() {
		if (timerInterval) {
			clearInterval(timerInterval);
			timerInterval = null;
		}
	}

	$: if (!isStreaming && timerInterval) {
		stopTimer();
	}

	$: if (tokenCount > 0) {
		displayTokens = tokenCount;
	}

	// Auto-expand new steps
	$: {
		steps.forEach(step => {
			if (expandedSteps[step.id] === undefined) {
				expandedSteps[step.id] = true;
			}
		});
	}

	// Debug: Log sub-blocks extraction (remove after debugging)
	$: {
		if (steps.length > 0) {
			console.log('[LangGraphStepRenderer] Steps received:', steps.length);
			steps.forEach((step, i) => {
				// Log step content sample
				console.log(`[Step ${i+1}] name="${step.name}", content length=${step.content?.length || 0}`);
				if (step.content) {
					console.log(`[Step ${i+1}] content preview:`, step.content.slice(0, 300));
				}

				const subBlocks = step.content ? extractSubBlocks(step.content) : [];
				console.log(`[Step ${i+1}] subBlocks found:`, subBlocks.length);
				if (subBlocks.length > 0) {
					console.log(`[Step ${i+1}] subBlocks:`, subBlocks);
				}
			});
		}
	}

	function loadSettings() {
		try {
			const saved = localStorage.getItem('langgraph_ui_style');
			if (saved) {
				const parsed = JSON.parse(saved);
				if (parsed.patternStyles) {
					patternStyles = parsed.patternStyles;
				}
			}
		} catch (e) {
			console.warn('Failed to load LangGraph UI settings:', e);
		}
	}

	function getPatternStyle(pattern: string) {
		// Pattern colors use CSS variables with fallbacks for theme-awareness
		// Themes can override these via --langgraph-pattern-* variables
		const defaults: Record<string, { color: string; icon: string }> = {
			'P01_prompt_chaining': { color: 'var(--langgraph-pattern-chaining, var(--hbc-info-icon, #6366f1))', icon: '🔗' },
			'P02_routing': { color: 'var(--langgraph-pattern-routing, var(--hbc-info-icon, #8b5cf6))', icon: '🔀' },
			'P03_human_in_loop': { color: 'var(--langgraph-pattern-human, var(--hbc-warning-icon, #ec4899))', icon: '👤' },
			'P04_reflection': { color: 'var(--langgraph-pattern-reflection, var(--hbc-warning-icon, #f59e0b))', icon: '🪞' },
			'P05_tool_use': { color: 'var(--langgraph-pattern-tool, var(--hbc-success-icon, #10b981))', icon: '🛠️' },
			'P06_planning': { color: 'var(--langgraph-pattern-planning, var(--hbc-info-icon, #3b82f6))', icon: '📋' },
			'P08_learning': { color: 'var(--langgraph-pattern-learning, var(--hbc-info-icon, #06b6d4))', icon: '📚' },
			'P10_multi_agent': { color: 'var(--langgraph-pattern-multiagent, var(--hbc-info-icon, #8b5cf6))', icon: '👥' },
			'P12_exception_handling': { color: 'var(--langgraph-pattern-exception, var(--hbc-error-icon, #ef4444))', icon: '⚠️' },
			'P13_hitl': { color: 'var(--langgraph-pattern-hitl, var(--hbc-warning-icon, #ec4899))', icon: '✋' },
			'P15_goal_setting': { color: 'var(--langgraph-pattern-goal, var(--hbc-error-icon, #f43f5e))', icon: '🎯' },
			'P16_inter_agent_comm': { color: 'var(--langgraph-pattern-comm, var(--hbc-success-icon, #14b8a6))', icon: '💬' },
			'P17_reasoning': { color: 'var(--langgraph-pattern-reasoning, var(--hbc-warning-icon, #f97316))', icon: '🧠' },
			'P18_guardrails': { color: 'var(--langgraph-pattern-guardrails, var(--hbc-error-icon, #ef4444))', icon: '🛡️' },
			'P19_evaluation': { color: 'var(--langgraph-pattern-evaluation, var(--hbc-success-icon, #22c55e))', icon: '✅' },
			'P20_prioritization': { color: 'var(--langgraph-pattern-priority, var(--hbc-error-icon, #f43f5e))', icon: '📊' },
			'P21_exploration': { color: 'var(--langgraph-pattern-exploration, var(--hbc-info-icon, #a855f7))', icon: '🔍' },
			'entry': { color: 'var(--langgraph-pattern-entry, var(--hbc-info-icon, #6366f1))', icon: '🚀' },
			'general_flow': { color: 'var(--langgraph-pattern-general, var(--hbc-info-icon, #6366f1))', icon: '⚡' },
			'general': { color: 'var(--langgraph-pattern-general, var(--hbc-info-icon, #6366f1))', icon: '⚡' }
		};

		const normalizedPattern = pattern.toLowerCase().replace(/\s+/g, '_');
		return patternStyles[pattern] || patternStyles[normalizedPattern] ||
			   defaults[pattern] || defaults[normalizedPattern] ||
			   { color: 'var(--langgraph-pattern-default, var(--hbc-info-icon, #6366f1))', icon: '📌' };
	}

	// Filter and process steps
	$: visibleSteps = steps.filter((step, index) => {
		if (step.content && step.content.trim().length > 0) return true;
		if (isStreaming && step.status === 'running') return true;
		if (index === steps.length - 1) return true;
		const nextStep = steps[index + 1];
		if (nextStep && nextStep.content && nextStep.content.trim().length > 0) return false;
		if (isStreaming) return true;
		return false;
	});

	$: processedSteps = visibleSteps.map(step => {
		if (!isStreaming && step.status === 'running') {
			return { ...step, status: 'completed' as const };
		}
		return step;
	});

	function toggleStep(stepId: number) {
		expandedSteps[stepId] = !expandedSteps[stepId];
		expandedSteps = expandedSteps;
	}

	function toggleSubBlock(key: string) {
		expandedSubBlocks[key] = !expandedSubBlocks[key];
		expandedSubBlocks = expandedSubBlocks;
	}

	function formatTime(seconds: number): string {
		if (seconds < 60) return `${seconds}s`;
		const mins = Math.floor(seconds / 60);
		const secs = seconds % 60;
		return `${mins}m ${secs}s`;
	}

	function formatTokens(count: number): string {
		if (count < 1000) return count.toString();
		return `${(count / 1000).toFixed(1)}k`;
	}

	// Extract code blocks from content
	interface SubBlock {
		type: 'mermaid' | 'code' | 'html';
		code: string;
		language: string;
		lineCount: number;
		title: string;
	}

	function extractSubBlocks(content: string): SubBlock[] {
		const blocks: SubBlock[] = [];
		const codeBlockRegex = /```(\w*)\n?([\s\S]*?)```/g;
		let match;
		let index = 0;

		while ((match = codeBlockRegex.exec(content)) !== null) {
			const language = match[1] || 'text';
			const code = match[2].trim();
			const lineCount = code.split('\n').length;

			let type: 'mermaid' | 'code' | 'html' = 'code';
			let title = language.toUpperCase();

			if (language === 'mermaid' || language === 'mmd') {
				type = 'mermaid';
				title = 'Mermaid Diagram';
			} else if (language === 'html' || language === 'svg') {
				type = 'html';
				title = 'HTML/SVG';
			}

			blocks.push({ type, code, language, lineCount, title });
			index++;
		}

		return blocks;
	}

	// Get text content without code blocks
	function getTextContent(content: string): string {
		return content.replace(/```[\s\S]*?```/g, '').trim();
	}

	// Check if sub-block should be collapsed by default
	function isSubBlockCollapsedDefault(block: SubBlock): boolean {
		return block.lineCount > SUB_BLOCK_COLLAPSE_THRESHOLD;
	}

	// Get sub-block collapsed state
	function isSubBlockCollapsed(stepId: number, blockIdx: number, block: SubBlock): boolean {
		const key = `${stepId}-${blockIdx}`;
		if (expandedSubBlocks[key] !== undefined) {
			return !expandedSubBlocks[key];
		}
		return isSubBlockCollapsedDefault(block);
	}

	// Open sub-block in Frame B as Claude artifact
	function openInFrameB(block: SubBlock, stepName: string, stepId: number, blockIdx: number) {
		// Create artifact and add to store
		const artifactType = block.type === 'mermaid' ? 'text/mermaid'
			: block.type === 'html' ? 'text/html'
			: 'application/vnd.code';

		// Use localized step name for artifact title
		const localizedName = getLocalizedStepName(stepName, undefined, locale);

		const artifact = {
			id: `langgraph-${stepId}-${blockIdx}-${Date.now()}`,
			identifier: `langgraph-${stepId}-${blockIdx}`,
			type: artifactType as any,
			title: `${localizedName} - ${block.title}`,
			content: block.code,
			language: block.language,
			createdAt: new Date(),
			version: 1
		};

		// CRITICAL: Set conversation context BEFORE adding artifact
		// Without this, addArtifact() fails silently (no currentConversationId)
		if (chatId) {
			claudeArtifactsActions.setConversation(chatId);
		} else {
			console.warn('[LangGraphStepRenderer] No chatId - artifact may not be added to store');
		}

		// Add to Claude artifacts store (will auto-open Frame B)
		claudeArtifactsActions.addArtifact(artifact);

		// Dispatch event for parent to know
		dispatch('openArtifact', { artifact, block, stepName });
	}

	// Get artifact icon based on type
	function getBlockIcon(type: string): string {
		switch (type) {
			case 'mermaid': return '📊';
			case 'html': return '🌐';
			default: return '📝';
		}
	}
</script>

{#if processedSteps.length > 0}
	<div class="langgraph-steps-container my-3">
		<!-- Stats Bar -->
		<div class="flex items-center gap-4 mb-3 text-xs text-gray-500 dark:text-gray-400">
			<div class="flex items-center gap-1.5" title="Estimated tokens">
				<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A2 2 0 013 12V7a4 4 0 014-4z" />
				</svg>
				<span class="font-mono {isStreaming ? 'animate-pulse' : ''}">{formatTokens(displayTokens)}</span>
			</div>
			<div class="flex items-center gap-1.5" title="Elapsed time">
				<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
				</svg>
				<span class="font-mono {isStreaming ? 'animate-pulse' : ''}">{formatTime(elapsedSeconds)}</span>
			</div>
			<div class="flex items-center gap-1.5" title="Steps">
				<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
				</svg>
				<span class="font-mono">{processedSteps.filter(s => s.status === 'completed').length}/{steps.length}</span>
			</div>
			{#if isStreaming}
				<div class="flex items-center gap-1 text-blue-500">
					<span class="w-1.5 h-1.5 bg-blue-500 rounded-full animate-pulse"></span>
					<span class="text-[10px]">Live</span>
				</div>
			{/if}
		</div>

		<!-- Todo Tasks Block (if available) -->
		{#if todos.length > 0}
			<div class="todo-block mb-4 border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden" transition:fade={{ duration: 200 }}>
				<div class="flex items-center gap-2 px-3 py-2 bg-gray-50 dark:bg-gray-800/50 border-b border-gray-200 dark:border-gray-700">
					<span class="text-sm">📋</span>
					<span class="text-xs font-medium text-gray-600 dark:text-gray-300">Tasks</span>
					<span class="text-[10px] text-gray-400">
						{todos.filter(t => t.status === 'completed').length}/{todos.length}
					</span>
				</div>
				<div class="p-2 space-y-1.5">
					{#each todos as todo, todoIdx}
						<div
							class="flex items-center gap-2 px-2 py-1.5 rounded text-sm transition-colors
								{todo.status === 'completed' ? 'bg-green-50 dark:bg-green-900/20' : ''}
								{todo.status === 'in_progress' ? 'bg-blue-50 dark:bg-blue-900/20' : ''}"
						>
							<!-- Checkbox -->
							<span class="flex-shrink-0">
								{#if todo.status === 'completed'}
									<span class="w-4 h-4 rounded border-2 border-green-500 bg-green-500 flex items-center justify-center">
										<svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7" />
										</svg>
									</span>
								{:else if todo.status === 'in_progress'}
									<span class="w-4 h-4 rounded border-2 border-blue-500 flex items-center justify-center">
										<span class="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></span>
									</span>
								{:else}
									<span class="w-4 h-4 rounded border-2 border-gray-300 dark:border-gray-600"></span>
								{/if}
							</span>
							<!-- Content -->
							<span
								class="flex-1 text-gray-700 dark:text-gray-300
									{todo.status === 'completed' ? 'line-through text-gray-400 dark:text-gray-500' : ''}"
							>
								{todo.status === 'in_progress' && todo.activeForm ? todo.activeForm : todo.content}
							</span>
						</div>
					{/each}
				</div>
			</div>
		{/if}

		<!-- Steps with Timeline -->
		<div class="steps-timeline relative">
			<!-- NO continuous timeline line - each block has its own segment -->

			<div class="space-y-3">
			{#each processedSteps as step, i}
				{@const style = getPatternStyle(step.pattern)}
				{@const isExpanded = expandedSteps[step.id] ?? true}
				{@const subBlocks = step.content ? extractSubBlocks(step.content) : []}
				{@const textContent = step.content ? getTextContent(step.content) : ''}
				{@const isCurrentStep = step.status === 'running'}
				{@const isPending = step.status === 'pending'}
				{@const isLastCompleted = i > 0 && step.status === 'completed' && (i === processedSteps.length - 1 || processedSteps[i + 1]?.status !== 'completed')}
				{@const isNotLast = i < processedSteps.length - 1}
				{@const localizedStepName = getLocalizedStepName(step.name, undefined, locale)}

				<div class="step-block relative z-10 {isPending ? 'opacity-50' : ''}">
					<!-- Timeline segment line - stretches full height of step block -->
					{#if isNotLast}
						<div class="absolute left-[31px] top-6 bottom-0 w-0.5 bg-gray-200 dark:bg-gray-700 z-0"></div>
					{/if}

					<!-- Main Block Header (clickable) -->
					<button
						type="button"
						class="w-full flex items-center gap-2 py-1.5 text-left group relative z-10"
						on:click={() => toggleStep(step.id)}
					>
						<!-- Expand/Collapse Arrow - with 1tab gap to timeline -->
						<svg
							class="w-4 h-4 text-gray-400 transition-transform duration-200 flex-shrink-0"
							class:rotate-90={isExpanded}
							fill="none" stroke="currentColor" viewBox="0 0 24 24"
						>
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
						</svg>

						<!-- Spacer for half tab gap between arrow and timeline point -->
						<span class="w-2 flex-shrink-0"></span>

						<!-- Timeline Point / Status Indicator (compact 50%) -->
						<span class="timeline-point flex-shrink-0 relative">
							{#if step.status === 'completed'}
								<span class="w-4 h-4 rounded-full bg-green-500 text-white flex items-center justify-center shadow-sm">
									<svg class="w-2.5 h-2.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7" />
									</svg>
								</span>
							{:else if step.status === 'running'}
								<span class="w-4 h-4 rounded-full bg-blue-500 flex items-center justify-center shadow-sm timeline-pulse">
									<span class="w-1.5 h-1.5 bg-white rounded-full"></span>
								</span>
								<!-- Pulsing ring animation -->
								<span class="absolute inset-0 rounded-full bg-blue-500/50 animate-ping"></span>
							{:else if step.status === 'error'}
								<span class="w-4 h-4 rounded-full bg-red-500 text-white flex items-center justify-center shadow-sm">
									<svg class="w-2.5 h-2.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M6 18L18 6M6 6l12 12" />
									</svg>
								</span>
							{:else}
								<span class="w-4 h-4 rounded-full bg-gray-300 dark:bg-gray-600 flex items-center justify-center shadow-sm">
									<span class="w-1 h-1 bg-gray-400 dark:bg-gray-500 rounded-full"></span>
								</span>
							{/if}
						</span>

						<!-- Pattern Icon -->
						<span class="text-base flex-shrink-0">{style.icon}</span>

						<!-- Step Name (Localized) -->
						<span class="font-medium text-sm" style="color: {style.color};">
							{localizedStepName}
						</span>

						{#if step.status === 'running' && !step.content}
							<span class="text-xs text-blue-500 animate-pulse">{getLocalizedStatus('processing', locale)}...</span>
						{:else if step.status === 'pending'}
							<span class="text-xs text-gray-400">{getLocalizedStatus('waiting', locale)}...</span>
						{/if}

						<!-- Sub-block count indicator -->
						{#if subBlocks.length > 0}
							<span class="ml-auto text-[10px] text-gray-400 opacity-0 group-hover:opacity-100 transition-opacity">
								{subBlocks.length} artifact{subBlocks.length > 1 ? 's' : ''}
							</span>
						{/if}
					</button>

					<!-- Main Block Content (collapsible) -->
					{#if isExpanded}
						<div class="pl-12 mt-1" transition:slide={{ duration: 150 }}>
							{#if step.status === 'running' && !step.content}
								<!-- Loading indicator -->
								<div class="flex items-center gap-1 text-blue-500 text-xs py-2">
									<span class="inline-block w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce" style="animation-delay: 0ms"></span>
									<span class="inline-block w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce" style="animation-delay: 150ms"></span>
									<span class="inline-block w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce" style="animation-delay: 300ms"></span>
								</div>
							{:else if step.content}
								<!-- Text content -->
								{#if textContent}
									<div class="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap mb-2">
										{textContent}
									</div>
								{/if}

								<!-- Sub-blocks (Claude artifact style) -->
								{#each subBlocks as block, blockIdx}
									{@const subKey = `${step.id}-${blockIdx}`}
									{@const isCollapsed = isSubBlockCollapsed(step.id, blockIdx, block)}
									{@const shouldShowCollapse = isSubBlockCollapsedDefault(block)}

									<div class="sub-block mt-2 ml-2 border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden hover:border-gray-300 dark:hover:border-gray-600 transition-colors">
										<!-- Sub-block Header -->
										<div class="flex items-center justify-between px-3 py-2 bg-gray-50 dark:bg-gray-800/50 border-b border-gray-200 dark:border-gray-700">
											<div class="flex items-center gap-2">
												<span class="text-sm">{getBlockIcon(block.type)}</span>
												<span class="text-xs font-medium text-gray-600 dark:text-gray-300">
													{block.title}
												</span>
												<span class="text-[10px] text-gray-400">
													{block.lineCount} lines
												</span>
											</div>
											<div class="flex items-center gap-2">
												{#if shouldShowCollapse}
													<button
														type="button"
														class="text-[10px] px-1.5 py-0.5 rounded bg-gray-200 dark:bg-gray-700 text-gray-500 dark:text-gray-400 hover:bg-gray-300 dark:hover:bg-gray-600"
														on:click|stopPropagation={() => toggleSubBlock(subKey)}
													>
														{isCollapsed ? '▼ Expand' : '▲ Collapse'}
													</button>
												{/if}
												<button
													type="button"
													class="text-[10px] px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-200 dark:hover:bg-blue-800/50 font-medium"
													on:click|stopPropagation={() => openInFrameB(block, localizedStepName, step.id, blockIdx)}
												>
													Open ↗
												</button>
											</div>
										</div>

										<!-- Sub-block Preview -->
										{#if !isCollapsed}
											<div class="p-3 bg-gray-50/50 dark:bg-gray-900/50 max-h-48 overflow-auto">
												<pre class="text-xs font-mono text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{block.code}</pre>
											</div>
										{:else}
											<!-- Collapsed preview (3 lines) -->
											<div class="relative">
												<div class="p-3 bg-gray-50/50 dark:bg-gray-900/50 max-h-16 overflow-hidden">
													<pre class="text-xs font-mono text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{block.code.split('\n').slice(0, 3).join('\n')}</pre>
												</div>
												<div class="absolute bottom-0 left-0 right-0 h-8 bg-gradient-to-t from-gray-50 dark:from-gray-900 to-transparent pointer-events-none"></div>
											</div>
										{/if}
									</div>
								{/each}
							{/if}
						</div>
					{/if}
				</div>
			{/each}
			</div>
		</div>
	</div>
{/if}

<style>
	.step-block {
		animation: stepFadeIn 0.25s ease-out;
	}

	@keyframes stepFadeIn {
		from {
			opacity: 0;
			transform: translateY(-4px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.sub-block {
		animation: subBlockFadeIn 0.2s ease-out;
	}

	@keyframes subBlockFadeIn {
		from {
			opacity: 0;
			transform: translateX(-8px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	/* Code block styling */
	pre {
		margin: 0;
		font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
	}

	/* Bounce animation */
	@keyframes bounce {
		0%, 100% { transform: translateY(0); }
		50% { transform: translateY(-4px); }
	}

	.animate-bounce {
		animation: bounce 0.6s ease-in-out infinite;
	}

	/* Timeline styles */
	.steps-timeline {
		padding-left: 0;
	}

	.timeline-line {
		transition: background-color 0.3s ease;
	}

	.timeline-point {
		z-index: 2;
	}

	/* Timeline pulse animation for running step */
	.timeline-pulse {
		animation: timelinePulse 1.5s ease-in-out infinite;
	}

	@keyframes timelinePulse {
		0%, 100% {
			transform: scale(1);
			box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.7);
		}
		50% {
			transform: scale(1.05);
			box-shadow: 0 0 0 6px rgba(59, 130, 246, 0);
		}
	}

	/* Todo block animation */
	.todo-block {
		animation: todoFadeIn 0.3s ease-out;
	}

	@keyframes todoFadeIn {
		from {
			opacity: 0;
			transform: translateY(-8px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	/* Animate-ping override for more subtle effect */
	.animate-ping {
		animation: customPing 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
	}

	@keyframes customPing {
		75%, 100% {
			transform: scale(2);
			opacity: 0;
		}
	}

	/* Completed step progress bar fill effect */
	.step-block.completed .timeline-line-segment {
		background: linear-gradient(to bottom, #22c55e, #22c55e);
	}
</style>
