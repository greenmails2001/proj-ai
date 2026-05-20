<script lang="ts">
	/**
	 * LangGraph UI Style Settings
	 * Configure how LangGraph workflow steps are displayed in chat
	 *
	 * Features:
	 * - Step display templates (collapsible, timeline, cards, etc.)
	 * - Animation presets
	 * - Custom CSS injection
	 * - Pattern-specific styling
	 * - System prompt for step formatting
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import CodeEditor from '$lib/components/common/CodeEditor.svelte';

	const i18n = getContext('i18n');

	export let saveHandler: Function = () => {};

	// Tabs configuration
	const tabs = [
		{ id: 'templates', label: '1. Step Templates', icon: 'layout' },
		{ id: 'animations', label: '2. Animations', icon: 'sparkles' },
		{ id: 'patterns', label: '3. Pattern Styles', icon: 'pattern' },
		{ id: 'custom-css', label: '4. Custom CSS', icon: 'code' },
		{ id: 'preview', label: '5. Preview', icon: 'eye' }
	];

	let activeTab = 'templates';
	let isLoading = false;
	let isSaving = false;

	// Step Template Options
	type StepTemplate = 'timeline' | 'cards' | 'collapsible' | 'minimal' | 'detailed';
	let selectedTemplate: StepTemplate = 'timeline';

	// Template definitions
	const templateOptions = {
		timeline: {
			name: 'Timeline',
			description: 'Vertical timeline with step markers and connecting lines',
			preview: `<div class="step-timeline">
  <div class="step-item">
    <div class="step-marker"></div>
    <div class="step-content">Step Name</div>
  </div>
</div>`
		},
		cards: {
			name: 'Cards',
			description: 'Each step as a separate card with status indicator',
			preview: `<div class="step-card">
  <div class="card-header">Step Name</div>
  <div class="card-body">Content...</div>
</div>`
		},
		collapsible: {
			name: 'Collapsible',
			description: 'Accordion-style collapsible sections for each step',
			preview: `<details class="step-collapsible">
  <summary>Step Name ▼</summary>
  <div class="step-detail">Content...</div>
</details>`
		},
		minimal: {
			name: 'Minimal',
			description: 'Simple inline badges showing step progress',
			preview: `<span class="step-badge">✓ Step 1</span>
<span class="step-badge active">● Step 2</span>`
		},
		detailed: {
			name: 'Detailed',
			description: 'Full step details with metadata and timing',
			preview: `<div class="step-detailed">
  <div class="step-header">
    <span class="step-number">1</span>
    <span class="step-name">Step Name</span>
    <span class="step-time">1.2s</span>
  </div>
  <div class="step-output">Output content...</div>
</div>`
		}
	};

	// Animation Options
	type AnimationPreset = 'fade' | 'slide' | 'bounce' | 'glow' | 'typewriter' | 'none';
	let selectedAnimation: AnimationPreset = 'slide';
	let animationDuration = 300;
	let showStepIndicator = true;
	let autoCollapseCompleted = true;

	const animationPresets = {
		fade: {
			name: 'Fade In',
			css: `@keyframes stepFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
.step-animate { animation: stepFadeIn var(--step-duration) ease-out; }`
		},
		slide: {
			name: 'Slide Up',
			css: `@keyframes stepSlideUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.step-animate { animation: stepSlideUp var(--step-duration) ease-out; }`
		},
		bounce: {
			name: 'Bounce In',
			css: `@keyframes stepBounce {
  0% { opacity: 0; transform: scale(0.3); }
  50% { transform: scale(1.05); }
  70% { transform: scale(0.9); }
  100% { opacity: 1; transform: scale(1); }
}
.step-animate { animation: stepBounce var(--step-duration) ease-out; }`
		},
		glow: {
			name: 'Glow Pulse',
			css: `@keyframes stepGlow {
  0% { box-shadow: 0 0 0 0 var(--langgraph-glow-color, var(--hbc-info-bg, rgba(99, 102, 241, 0.4))); }
  70% { box-shadow: 0 0 0 10px transparent; }
  100% { box-shadow: 0 0 0 0 transparent; }
}
.step-animate { animation: stepGlow 1.5s ease-out infinite; }`
		},
		typewriter: {
			name: 'Typewriter',
			css: `@keyframes stepTypewriter {
  from { width: 0; }
  to { width: 100%; }
}
.step-animate {
  overflow: hidden;
  white-space: nowrap;
  animation: stepTypewriter var(--step-duration) steps(40, end);
}`
		},
		none: {
			name: 'No Animation',
			css: '.step-animate { /* No animation */ }'
		}
	};

	// Pattern-specific styling - uses CSS variables for theme-awareness
	// Each pattern has color (text/border), icon (emoji), bgColor (transparent background)
	// These use var(--langgraph-pattern-*) for theme customization with HBC Design System fallbacks
	let patternStyles: Record<string, {
		color: string;
		icon: string;
		bgColor: string;
	}> = {
		// Core patterns (P01-P21) - theme-aware via CSS variables
		'P01_prompt_chaining': { color: 'var(--langgraph-pattern-chaining, var(--hbc-info-icon, #6366f1))', icon: '🔗', bgColor: 'var(--langgraph-pattern-chaining-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.1)))' },
		'P02_routing': { color: 'var(--langgraph-pattern-routing, var(--hbc-info-icon, #8b5cf6))', icon: '🔀', bgColor: 'var(--langgraph-pattern-routing-bg, var(--hbc-info-bg, rgba(139, 92, 246, 0.1)))' },
		'P03_human_in_loop': { color: 'var(--langgraph-pattern-human, var(--hbc-warning-icon, #ec4899))', icon: '👤', bgColor: 'var(--langgraph-pattern-human-bg, var(--hbc-warning-bg, rgba(236, 72, 153, 0.1)))' },
		'P04_reflection': { color: 'var(--langgraph-pattern-reflection, var(--hbc-warning-icon, #f59e0b))', icon: '🪞', bgColor: 'var(--langgraph-pattern-reflection-bg, var(--hbc-warning-bg, rgba(245, 158, 11, 0.1)))' },
		'P05_tool_use': { color: 'var(--langgraph-pattern-tool, var(--hbc-success-icon, #10b981))', icon: '🛠️', bgColor: 'var(--langgraph-pattern-tool-bg, var(--hbc-success-bg, rgba(16, 185, 129, 0.1)))' },
		'P06_planning': { color: 'var(--langgraph-pattern-planning, var(--hbc-info-icon, #3b82f6))', icon: '📋', bgColor: 'var(--langgraph-pattern-planning-bg, var(--hbc-info-bg, rgba(59, 130, 246, 0.1)))' },
		'P08_learning': { color: 'var(--langgraph-pattern-learning, var(--hbc-info-icon, #06b6d4))', icon: '📚', bgColor: 'var(--langgraph-pattern-learning-bg, var(--hbc-info-bg, rgba(6, 182, 212, 0.1)))' },
		'P10_multi_agent': { color: 'var(--langgraph-pattern-multiagent, var(--hbc-info-icon, #8b5cf6))', icon: '👥', bgColor: 'var(--langgraph-pattern-multiagent-bg, var(--hbc-info-bg, rgba(139, 92, 246, 0.1)))' },
		'P12_exception_handling': { color: 'var(--langgraph-pattern-exception, var(--hbc-error-icon, #ef4444))', icon: '⚠️', bgColor: 'var(--langgraph-pattern-exception-bg, var(--hbc-error-bg, rgba(239, 68, 68, 0.1)))' },
		'P13_hitl': { color: 'var(--langgraph-pattern-hitl, var(--hbc-warning-icon, #ec4899))', icon: '✋', bgColor: 'var(--langgraph-pattern-hitl-bg, var(--hbc-warning-bg, rgba(236, 72, 153, 0.1)))' },
		'P15_goal_setting': { color: 'var(--langgraph-pattern-goal, var(--hbc-error-icon, #f43f5e))', icon: '🎯', bgColor: 'var(--langgraph-pattern-goal-bg, var(--hbc-error-bg, rgba(244, 63, 94, 0.1)))' },
		'P16_inter_agent_comm': { color: 'var(--langgraph-pattern-comm, var(--hbc-success-icon, #14b8a6))', icon: '💬', bgColor: 'var(--langgraph-pattern-comm-bg, var(--hbc-success-bg, rgba(20, 184, 166, 0.1)))' },
		'P17_reasoning': { color: 'var(--langgraph-pattern-reasoning, var(--hbc-warning-icon, #f97316))', icon: '🧠', bgColor: 'var(--langgraph-pattern-reasoning-bg, var(--hbc-warning-bg, rgba(249, 115, 22, 0.1)))' },
		'P18_guardrails': { color: 'var(--langgraph-pattern-guardrails, var(--hbc-error-icon, #ef4444))', icon: '🛡️', bgColor: 'var(--langgraph-pattern-guardrails-bg, var(--hbc-error-bg, rgba(239, 68, 68, 0.15)))' },
		'P19_evaluation': { color: 'var(--langgraph-pattern-evaluation, var(--hbc-success-icon, #22c55e))', icon: '✅', bgColor: 'var(--langgraph-pattern-evaluation-bg, var(--hbc-success-bg, rgba(34, 197, 94, 0.1)))' },
		'P20_prioritization': { color: 'var(--langgraph-pattern-priority, var(--hbc-error-icon, #f43f5e))', icon: '📊', bgColor: 'var(--langgraph-pattern-priority-bg, var(--hbc-error-bg, rgba(244, 63, 94, 0.1)))' },
		'P21_exploration': { color: 'var(--langgraph-pattern-exploration, var(--hbc-info-icon, #a855f7))', icon: '🔍', bgColor: 'var(--langgraph-pattern-exploration-bg, var(--hbc-info-bg, rgba(168, 85, 247, 0.1)))' },
		// Special workflow steps
		'entry': { color: 'var(--langgraph-pattern-entry, var(--hbc-info-icon, #6366f1))', icon: '🚀', bgColor: 'var(--langgraph-pattern-entry-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.1)))' },
		'general_flow': { color: 'var(--langgraph-pattern-general, var(--hbc-info-icon, #6366f1))', icon: '⚡', bgColor: 'var(--langgraph-pattern-general-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.1)))' },
		'general': { color: 'var(--langgraph-pattern-general, var(--hbc-info-icon, #6366f1))', icon: '⚡', bgColor: 'var(--langgraph-pattern-general-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.1)))' }
	};

	// Custom CSS - uses CSS variables for theme-awareness
	let customCSS = `/* Custom Step Styling - Theme-aware via CSS variables */
.langgraph-step {
  --step-duration: ${animationDuration}ms;
  margin: 8px 0;
  padding: 12px 16px;
  border-radius: 8px;
  border-left: 3px solid var(--step-color, var(--hbc-info-icon, #6366f1));
  background: var(--step-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.05)));
}

.langgraph-step-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  color: var(--step-color, var(--hbc-info-icon, #6366f1));
}

.langgraph-step-icon {
  font-size: 1.2em;
}

.langgraph-step-name {
  flex: 1;
}

.langgraph-step-status {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 9999px;
  background: var(--step-bg);
}

.langgraph-step-content {
  margin-top: 8px;
  font-size: 0.875rem;
  color: var(--color-text-secondary, var(--text-secondary));
}

/* Step status colors - use HBC Design System variables */
.langgraph-step.completed {
  --step-color: var(--hbc-success-icon, #22c55e);
  --step-bg: var(--hbc-success-bg, rgba(34, 197, 94, 0.05));
}

.langgraph-step.running {
  --step-color: var(--hbc-info-icon, #3b82f6);
  --step-bg: var(--hbc-info-bg, rgba(59, 130, 246, 0.05));
}

.langgraph-step.error {
  --step-color: var(--hbc-error-icon, #ef4444);
  --step-bg: var(--hbc-error-bg, rgba(239, 68, 68, 0.05));
}`;

	// System prompt for step formatting
	let systemPrompt = `When outputting workflow steps, format each step using this structure:

**Step [number]: [Pattern Name]**
[Step description or output]

Use these patterns for structured output:
- For completed steps: ✅ Step completed
- For in-progress steps: 🔄 Processing...
- For errors: ❌ Error occurred

Example:
**Step 1: P06 Planning**
Breaking down the task into subtasks...

**Step 2: P05 Tool Use**
Executing database query...
Result: Found 15 records

Keep step outputs concise but informative.`;

	// Preview data
	const previewSteps = [
		{ id: 1, name: 'P01 Prompt Chaining', pattern: 'P01_prompt_chaining', status: 'completed', content: 'Query analyzed and decomposed into subtasks', time: '0.8s' },
		{ id: 2, name: 'P06 Planning', pattern: 'P06_planning', status: 'completed', content: 'Created execution plan with 5 steps', time: '1.2s' },
		{ id: 3, name: 'P05 Tool Use', pattern: 'P05_tool_use', status: 'running', content: 'Executing SQL query against Oracle database...', time: '2.1s' },
		{ id: 4, name: 'P17 Reasoning', pattern: 'P17_reasoning', status: 'pending', content: '', time: '' },
		{ id: 5, name: 'P04 Reflection', pattern: 'P04_reflection', status: 'pending', content: '', time: '' }
	];

	onMount(async () => {
		await loadSettings();
	});

	async function loadSettings() {
		isLoading = true;
		try {
			const saved = localStorage.getItem('langgraph_ui_style');
			if (saved) {
				const parsed = JSON.parse(saved);
				if (parsed.selectedTemplate) selectedTemplate = parsed.selectedTemplate;
				if (parsed.selectedAnimation) selectedAnimation = parsed.selectedAnimation;
				if (parsed.animationDuration) animationDuration = parsed.animationDuration;
				if (parsed.showStepIndicator !== undefined) showStepIndicator = parsed.showStepIndicator;
				if (parsed.autoCollapseCompleted !== undefined) autoCollapseCompleted = parsed.autoCollapseCompleted;
				if (parsed.patternStyles) patternStyles = { ...patternStyles, ...parsed.patternStyles };
				if (parsed.customCSS) customCSS = parsed.customCSS;
				if (parsed.systemPrompt) systemPrompt = parsed.systemPrompt;
			}
		} catch (e: any) {
			console.error('Failed to load LangGraph UI settings:', e);
		} finally {
			isLoading = false;
		}
	}

	async function saveSettings() {
		isSaving = true;
		try {
			const settings = {
				selectedTemplate,
				selectedAnimation,
				animationDuration,
				showStepIndicator,
				autoCollapseCompleted,
				patternStyles,
				customCSS,
				systemPrompt,
				updatedAt: new Date().toISOString()
			};

			localStorage.setItem('langgraph_ui_style', JSON.stringify(settings));

			// Also inject CSS into document
			injectCustomCSS();

			toast.success($i18n.t('LangGraph UI Style saved successfully!'));
			saveHandler();
		} catch (e: any) {
			toast.error(`Failed to save: ${e.message}`);
		} finally {
			isSaving = false;
		}
	}

	function injectCustomCSS() {
		// Remove existing custom style if any
		const existing = document.getElementById('langgraph-custom-style');
		if (existing) existing.remove();

		// Create new style element
		const style = document.createElement('style');
		style.id = 'langgraph-custom-style';
		style.textContent = `
			:root {
				--step-duration: ${animationDuration}ms;
			}
			${animationPresets[selectedAnimation].css}
			${customCSS}
		`;
		document.head.appendChild(style);
	}

	function getPatternStyle(pattern: string) {
		return patternStyles[pattern] || {
			color: 'var(--langgraph-pattern-default, var(--hbc-info-icon, #6366f1))',
			icon: '📌',
			bgColor: 'var(--langgraph-pattern-default-bg, var(--hbc-info-bg, rgba(99, 102, 241, 0.1)))'
		};
	}

	function getStatusClass(status: string) {
		switch (status) {
			case 'completed': return 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400';
			case 'running': return 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400';
			case 'error': return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400';
			default: return 'bg-gray-100 text-gray-500 dark:bg-gray-800 dark:text-gray-400';
		}
	}

	function copyToClipboard(text: string) {
		navigator.clipboard.writeText(text);
		toast.success('Copied to clipboard!');
	}
</script>

<form
	class="flex flex-col h-full justify-between space-y-3 text-sm"
	on:submit|preventDefault={saveSettings}
>
	<div class="space-y-3 overflow-y-scroll scrollbar-hidden h-full">
		<!-- Header -->
		<div>
			<div class="mb-2 text-sm font-medium flex items-center gap-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="w-5 h-5 text-purple-500">
					<path fill-rule="evenodd" d="M2.25 6a3 3 0 0 1 3-3h13.5a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3H5.25a3 3 0 0 1-3-3V6Zm3.97.97a.75.75 0 0 1 1.06 0l2.25 2.25a.75.75 0 0 1 0 1.06l-2.25 2.25a.75.75 0 0 1-1.06-1.06l1.72-1.72-1.72-1.72a.75.75 0 0 1 0-1.06Zm4.28 4.28a.75.75 0 0 0 0 1.5h3a.75.75 0 0 0 0-1.5h-3Z" clip-rule="evenodd" />
				</svg>
				LangGraph UI Style
			</div>
			<div class="text-xs text-gray-500 dark:text-gray-400">
				Configure how LangGraph workflow steps are displayed in chat messages.
			</div>
		</div>

		<hr class="border-gray-100 dark:border-gray-800" />

		<!-- Layout: Tabs on left, Content on right -->
		<div class="flex flex-row gap-4 min-h-[550px]">
			<!-- Left sidebar tabs -->
			<div class="flex flex-col gap-1 min-w-[180px] border-r border-gray-200 dark:border-gray-700 pr-4">
				{#each tabs as tab}
					<button
						type="button"
						class="px-3 py-2 text-left rounded-lg transition-colors flex items-center gap-2
							{activeTab === tab.id
								? 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400 font-medium'
								: 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'}"
						on:click={() => activeTab = tab.id}
					>
						<span class="text-lg">{tab.label.split('.')[0]}.</span>
						<span class="text-sm">{tab.label.split('. ')[1]}</span>
					</button>
				{/each}
			</div>

			<!-- Right content area -->
			<div class="flex-1 overflow-y-auto">
				{#if isLoading}
					<div class="flex items-center justify-center h-40">
						<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-500"></div>
					</div>

				{:else if activeTab === 'templates'}
					<!-- Tab 1: Step Templates -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Choose Step Display Template</div>

						<div class="grid grid-cols-1 gap-3">
							{#each Object.entries(templateOptions) as [key, template]}
								<button
									type="button"
									class="p-4 border rounded-lg text-left transition-all
										{selectedTemplate === key
											? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20 ring-2 ring-purple-500/20'
											: 'border-gray-200 dark:border-gray-700 hover:border-purple-300 dark:hover:border-purple-700'}"
									on:click={() => selectedTemplate = key}
								>
									<div class="flex items-center justify-between mb-2">
										<span class="font-medium">{template.name}</span>
										{#if selectedTemplate === key}
											<span class="text-purple-500">✓</span>
										{/if}
									</div>
									<div class="text-xs text-gray-500 dark:text-gray-400 mb-3">{template.description}</div>
									<pre class="text-xs bg-gray-100 dark:bg-gray-800 p-2 rounded overflow-x-auto">{template.preview}</pre>
								</button>
							{/each}
						</div>

						<!-- Template Options -->
						<div class="mt-6 p-4 border rounded-lg dark:border-gray-700">
							<div class="text-sm font-medium mb-3">Template Options</div>
							<div class="space-y-3">
								<label class="flex items-center gap-2">
									<input type="checkbox" bind:checked={showStepIndicator} class="w-4 h-4 text-purple-500" />
									<span>Show step progress indicator</span>
								</label>
								<label class="flex items-center gap-2">
									<input type="checkbox" bind:checked={autoCollapseCompleted} class="w-4 h-4 text-purple-500" />
									<span>Auto-collapse completed steps</span>
								</label>
							</div>
						</div>
					</div>

				{:else if activeTab === 'animations'}
					<!-- Tab 2: Animations -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Step Animation Presets</div>

						<div class="grid grid-cols-2 gap-3">
							{#each Object.entries(animationPresets) as [key, preset]}
								<button
									type="button"
									class="p-4 border rounded-lg text-left transition-all
										{selectedAnimation === key
											? 'border-purple-500 bg-purple-50 dark:bg-purple-900/20'
											: 'border-gray-200 dark:border-gray-700 hover:border-purple-300'}"
									on:click={() => selectedAnimation = key}
								>
									<div class="flex items-center justify-between mb-2">
										<span class="font-medium">{preset.name}</span>
										{#if selectedAnimation === key}
											<span class="text-purple-500">✓</span>
										{/if}
									</div>
								</button>
							{/each}
						</div>

						<!-- Animation Duration -->
						<div class="p-4 border rounded-lg dark:border-gray-700">
							<div class="text-sm font-medium mb-2">Animation Duration</div>
							<div class="flex items-center gap-4">
								<input
									type="range"
									min="100"
									max="1000"
									step="50"
									bind:value={animationDuration}
									class="flex-1"
								/>
								<span class="text-sm font-mono w-16">{animationDuration}ms</span>
							</div>
						</div>

						<!-- Animation CSS Preview -->
						<div class="p-4 border rounded-lg dark:border-gray-700">
							<div class="flex items-center justify-between mb-2">
								<span class="text-sm font-medium">Generated CSS</span>
								<button
									type="button"
									class="text-xs text-purple-600 hover:text-purple-700"
									on:click={() => copyToClipboard(animationPresets[selectedAnimation].css)}
								>
									Copy
								</button>
							</div>
							<pre class="text-xs bg-gray-100 dark:bg-gray-800 p-3 rounded overflow-x-auto">{animationPresets[selectedAnimation].css}</pre>
						</div>
					</div>

				{:else if activeTab === 'patterns'}
					<!-- Tab 3: Pattern Styles -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Pattern-Specific Styling</div>
						<div class="text-xs text-gray-500 mb-4">Customize colors and icons for each LangGraph pattern.</div>

						<div class="space-y-2 max-h-[400px] overflow-y-auto">
							{#each Object.entries(patternStyles) as [pattern, style]}
								<div class="flex items-center gap-3 p-3 border rounded-lg dark:border-gray-700">
									<input
										type="text"
										class="w-10 h-10 text-center text-xl rounded border dark:border-gray-600 dark:bg-gray-800"
										bind:value={patternStyles[pattern].icon}
										maxlength="2"
									/>
									<div class="flex-1">
										<div class="font-mono text-sm">{pattern}</div>
									</div>
									<div class="flex items-center gap-2">
										<label class="text-xs text-gray-500">Color:</label>
										<input
											type="color"
											class="w-8 h-8 rounded cursor-pointer"
											bind:value={patternStyles[pattern].color}
										/>
									</div>
									<div
										class="w-24 h-8 rounded flex items-center justify-center text-xs"
										style="background: {style.bgColor}; color: {style.color};"
									>
										Preview
									</div>
								</div>
							{/each}
						</div>

						<button
							type="button"
							class="px-4 py-2 text-sm text-purple-600 border border-purple-300 rounded-lg hover:bg-purple-50 dark:hover:bg-purple-900/20"
							on:click={() => {
								// Add new pattern
								const name = prompt('Enter pattern name (e.g., P22_new_pattern):');
								if (name && !patternStyles[name]) {
									patternStyles[name] = { color: '#6366f1', icon: '📌', bgColor: 'rgba(99, 102, 241, 0.1)' };
									patternStyles = patternStyles; // trigger reactivity
								}
							}}
						>
							+ Add Pattern
						</button>
					</div>

				{:else if activeTab === 'custom-css'}
					<!-- Tab 4: Custom CSS -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Custom CSS & System Prompt</div>

						<!-- System Prompt -->
						<div class="p-4 border rounded-lg dark:border-gray-700">
							<div class="flex items-center justify-between mb-2">
								<span class="text-sm font-medium">System Prompt for Step Formatting</span>
								<button
									type="button"
									class="text-xs text-purple-600 hover:text-purple-700"
									on:click={() => copyToClipboard(systemPrompt)}
								>
									Copy
								</button>
							</div>
							<div class="text-xs text-gray-500 mb-2">
								This prompt is injected into LangGraph to format step outputs consistently.
							</div>
							<textarea
								class="w-full h-40 px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm font-mono"
								bind:value={systemPrompt}
								placeholder="Enter system prompt for step formatting..."
							></textarea>
						</div>

						<!-- Custom CSS Editor -->
						<div class="p-4 border rounded-lg dark:border-gray-700">
							<div class="flex items-center justify-between mb-2">
								<span class="text-sm font-medium">Custom CSS</span>
								<button
									type="button"
									class="text-xs text-purple-600 hover:text-purple-700"
									on:click={() => copyToClipboard(customCSS)}
								>
									Copy
								</button>
							</div>
							<div class="text-xs text-gray-500 mb-2">
								Add custom CSS to style LangGraph steps. Use CSS variables for theming.
							</div>
							<textarea
								class="w-full h-64 px-3 py-2 rounded-lg border dark:border-gray-600 dark:bg-gray-800 text-sm font-mono"
								bind:value={customCSS}
								placeholder="/* Custom CSS */"
							></textarea>
						</div>

						<!-- CSS Variables Reference -->
						<div class="p-4 bg-gray-50 dark:bg-gray-800/50 rounded-lg">
							<div class="text-sm font-medium mb-2">Available CSS Variables</div>
							<div class="text-xs text-gray-600 dark:text-gray-400 space-y-1 font-mono">
								<div>--step-duration: Animation duration</div>
								<div>--step-color: Current step accent color</div>
								<div>--step-bg: Current step background</div>
								<div>--text-primary: Primary text color</div>
								<div>--text-secondary: Secondary text color</div>
							</div>
						</div>
					</div>

				{:else if activeTab === 'preview'}
					<!-- Tab 5: Preview -->
					<div class="space-y-4">
						<div class="text-sm font-medium mb-3">Live Preview</div>
						<div class="text-xs text-gray-500 mb-4">
							Preview how steps will appear in chat with current settings.
						</div>

						<!-- Preview Container -->
						<div class="p-4 border rounded-lg dark:border-gray-700 bg-white dark:bg-gray-900">
							<div class="text-xs text-gray-500 mb-4 flex items-center gap-2">
								<span class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
								Template: <span class="font-medium">{templateOptions[selectedTemplate].name}</span>
								| Animation: <span class="font-medium">{animationPresets[selectedAnimation].name}</span>
							</div>

							<!-- Render preview based on template -->
							{#if selectedTemplate === 'timeline'}
								<div class="relative border-l-2 border-gray-200 dark:border-gray-700 ml-3 pl-6 space-y-4">
									{#each previewSteps as step}
										{@const style = getPatternStyle(step.pattern)}
										<div class="relative step-animate" style="--step-color: {style.color}; --step-bg: {style.bgColor};">
											<div class="absolute -left-[31px] w-4 h-4 rounded-full border-2 bg-white dark:bg-gray-900"
												style="border-color: {step.status === 'completed' ? '#22c55e' : step.status === 'running' ? '#3b82f6' : '#9ca3af'};">
												{#if step.status === 'completed'}
													<span class="absolute inset-0 flex items-center justify-center text-xs text-green-500">✓</span>
												{:else if step.status === 'running'}
													<span class="absolute inset-0 flex items-center justify-center">
														<span class="w-2 h-2 bg-blue-500 rounded-full animate-pulse"></span>
													</span>
												{/if}
											</div>
											<div class="p-3 rounded-lg" style="background: {style.bgColor}; border-left: 3px solid {style.color};">
												<div class="flex items-center gap-2 mb-1">
													<span>{style.icon}</span>
													<span class="font-medium text-sm" style="color: {style.color};">{step.name}</span>
													{#if step.time}
														<span class="text-xs text-gray-400 ml-auto">{step.time}</span>
													{/if}
												</div>
												{#if step.content}
													<div class="text-xs text-gray-600 dark:text-gray-400">{step.content}</div>
												{:else}
													<div class="text-xs text-gray-400 italic">Waiting...</div>
												{/if}
											</div>
										</div>
									{/each}
								</div>

							{:else if selectedTemplate === 'cards'}
								<div class="grid gap-3">
									{#each previewSteps as step}
										{@const style = getPatternStyle(step.pattern)}
										<div class="step-animate border rounded-lg overflow-hidden dark:border-gray-700"
											style="border-left: 4px solid {style.color};">
											<div class="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800">
												<div class="flex items-center gap-2">
													<span>{style.icon}</span>
													<span class="font-medium text-sm">{step.name}</span>
												</div>
												<span class="text-xs px-2 py-0.5 rounded-full {getStatusClass(step.status)}">
													{step.status}
												</span>
											</div>
											{#if step.content}
												<div class="p-3 text-xs text-gray-600 dark:text-gray-400">{step.content}</div>
											{/if}
										</div>
									{/each}
								</div>

							{:else if selectedTemplate === 'collapsible'}
								<div class="space-y-2">
									{#each previewSteps as step}
										{@const style = getPatternStyle(step.pattern)}
										<details class="step-animate border rounded-lg dark:border-gray-700" open={step.status === 'running'}>
											<summary class="flex items-center gap-2 p-3 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800">
												<span>{style.icon}</span>
												<span class="font-medium text-sm flex-1">{step.name}</span>
												<span class="text-xs px-2 py-0.5 rounded-full {getStatusClass(step.status)}">
													{step.status}
												</span>
											</summary>
											{#if step.content}
												<div class="px-3 pb-3 text-xs text-gray-600 dark:text-gray-400 border-t dark:border-gray-700 pt-2 ml-6">
													{step.content}
												</div>
											{/if}
										</details>
									{/each}
								</div>

							{:else if selectedTemplate === 'minimal'}
								<div class="flex flex-wrap gap-2">
									{#each previewSteps as step}
										{@const style = getPatternStyle(step.pattern)}
										<span
											class="step-animate inline-flex items-center gap-1 px-3 py-1.5 rounded-full text-xs font-medium"
											style="background: {style.bgColor}; color: {style.color};"
										>
											{#if step.status === 'completed'}✓{:else if step.status === 'running'}●{:else}○{/if}
											{step.name}
										</span>
									{/each}
								</div>

							{:else if selectedTemplate === 'detailed'}
								<div class="space-y-3">
									{#each previewSteps as step, i}
										{@const style = getPatternStyle(step.pattern)}
										<div class="step-animate border rounded-lg dark:border-gray-700 overflow-hidden">
											<div class="flex items-center gap-3 p-3" style="background: {style.bgColor};">
												<span class="w-8 h-8 rounded-full bg-white dark:bg-gray-900 flex items-center justify-center font-bold text-sm"
													style="color: {style.color};">
													{i + 1}
												</span>
												<div class="flex-1">
													<div class="font-medium text-sm">{step.name}</div>
													<div class="text-xs text-gray-500">{step.pattern}</div>
												</div>
												<div class="text-right">
													<span class="text-xs px-2 py-0.5 rounded-full {getStatusClass(step.status)}">
														{step.status}
													</span>
													{#if step.time}
														<div class="text-xs text-gray-400 mt-1">{step.time}</div>
													{/if}
												</div>
											</div>
											{#if step.content}
												<div class="p-3 text-sm text-gray-600 dark:text-gray-400 bg-gray-50 dark:bg-gray-800/50">
													{step.content}
												</div>
											{/if}
										</div>
									{/each}
								</div>
							{/if}
						</div>

						<!-- Apply Preview Button -->
						<button
							type="button"
							class="px-4 py-2 text-sm bg-purple-600 text-white rounded-lg hover:bg-purple-700"
							on:click={() => {
								injectCustomCSS();
								toast.success('Preview styles applied!');
							}}
						>
							Apply Preview Styles
						</button>
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- Footer with Save button -->
	<div class="flex justify-end pt-3 border-t dark:border-gray-800">
		<button
			type="submit"
			class="px-4 py-2 text-sm bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50 flex items-center gap-2"
			disabled={isSaving}
		>
			{#if isSaving}
				<span class="animate-spin">&#x21bb;</span>
			{/if}
			{$i18n.t('Save Settings')}
		</button>
	</div>
</form>

<style>
	/* Inject animation styles for preview */
	.step-animate {
		animation: var(--preview-animation, none);
	}

	details > summary {
		list-style: none;
	}

	details > summary::-webkit-details-marker {
		display: none;
	}

	details[open] > summary::after {
		content: '▲';
		float: right;
		font-size: 0.75rem;
	}

	details:not([open]) > summary::after {
		content: '▼';
		float: right;
		font-size: 0.75rem;
	}
</style>
