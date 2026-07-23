<script lang="ts">
	/**
	 * VannaTutorial Component
	 *
	 * Interactive step-by-step tutorial for VannaAI training
	 * Guides users through the training process with tooltips and highlights
	 */

	import { createEventDispatcher, onMount } from 'svelte';
	import { writable } from 'svelte/store';

	export let show: boolean = true;
	export let autoStart: boolean = false;

	const dispatch = createEventDispatcher();

	// Tutorial steps
	const steps = [
		{
			title: 'Welcome to VannaAI Training',
			content: `VannaAI transforms natural language questions into SQL queries.
Training the model with your database schema and example queries improves accuracy from 50% to 85%+.`,
			target: null,
			position: 'center',
			icon: '🎓'
		},
		{
			title: 'Step 1: Understand the Dashboard',
			content: `The dashboard shows 3 key metrics:
• DDL Tables: Database schema structures extracted
• SQL Examples: Sample queries from RAGFlow documents
• Total Items: Combined training data

Each metric has a progress bar showing completion percentage.`,
			target: '.summary-cards-grid',
			position: 'bottom',
			icon: '📊'
		},
		{
			title: 'Step 2: Choose View Mode',
			content: `Switch between 5 view modes:
• Dashboard: Overview with progress and activity log
• Grid: Individual schema cards with progress
• List: Timeline of all training events
• Kanban: Visual pipeline (Preparing → DDL → SQL → Complete)
• Details: In-depth view of a single schema`,
			target: '.view-mode-selector',
			position: 'bottom',
			icon: '👀'
		},
		{
			title: 'Step 3: Start Training',
			content: `Click "Start Training" to begin:
1. Select schemas to train (TEST, APPFIN, APPHR, etc.)
2. Choose options:
   ✓ Include DDL (database structure)
   ✓ Include RAGFlow (SQL examples from documents)
3. Training takes 15-30 minutes depending on schema size

Real-time progress updates appear automatically via WebSocket.`,
			target: 'button:has-text("Start Training")',
			position: 'top',
			icon: '▶️'
		},
		{
			title: 'Step 4: Monitor Progress',
			content: `Watch real-time updates:
• Overall progress bar shows percentage complete
• Activity log displays recent events
• Each schema card shows individual progress
• ETA estimates time remaining

WebSocket updates every 1-2 seconds automatically.`,
			target: '.vanna-activity-log',
			position: 'top',
			icon: '📈'
		},
		{
			title: 'Step 5: Control Training',
			content: `Training controls:
• Pause: Temporarily stop (can resume later)
• Resume: Continue paused training
• Stop: Terminate training completely
• View Logs: See detailed event history

Use these if you need to interrupt the process.`,
			target: '.vanna-training-controls',
			position: 'top',
			icon: '🎛️'
		},
		{
			title: 'Training Complete!',
			content: `When training finishes:
✅ You'll receive a browser notification
✅ Toast message shows success
✅ Progress bars turn green at 100%
✅ Status changes to "Complete"

Your VannaAI model is now trained and ready to use!

Test it by asking questions like:
"Show me employees in IT department"
"What's the total revenue this month?"`,
			target: null,
			position: 'center',
			icon: '🎉'
		}
	];

	let currentStep = 0;
	let tutorialVisible = show;

	// Tutorial state store
	const tutorialState = writable({
		active: false,
		step: 0,
		completed: false
	});

	// Check if user has seen tutorial before
	onMount(() => {
		const hasSeenTutorial = localStorage.getItem('vanna_tutorial_completed');
		if (!hasSeenTutorial && autoStart) {
			startTutorial();
		}
	});

	function startTutorial() {
		currentStep = 0;
		tutorialVisible = true;
		tutorialState.set({ active: true, step: 0, completed: false });
		highlightElement(steps[0].target);
	}

	function nextStep() {
		if (currentStep < steps.length - 1) {
			currentStep++;
			tutorialState.update((state) => ({ ...state, step: currentStep }));
			highlightElement(steps[currentStep].target);
		} else {
			completeTutorial();
		}
	}

	function previousStep() {
		if (currentStep > 0) {
			currentStep--;
			tutorialState.update((state) => ({ ...state, step: currentStep }));
			highlightElement(steps[currentStep].target);
		}
	}

	function skipTutorial() {
		tutorialVisible = false;
		tutorialState.set({ active: false, step: 0, completed: false });
		removeHighlight();
		dispatch('skip');
	}

	function completeTutorial() {
		tutorialVisible = false;
		tutorialState.set({ active: false, step: 0, completed: true });
		localStorage.setItem('vanna_tutorial_completed', 'true');
		removeHighlight();
		dispatch('complete');
	}

	function highlightElement(selector: string | null) {
		// Remove previous highlight
		removeHighlight();

		if (!selector) return;

		// Add highlight to target element
		const element = document.querySelector(selector);
		if (element) {
			element.classList.add('tutorial-highlight');
			element.scrollIntoView({ behavior: 'smooth', block: 'center' });
		}
	}

	function removeHighlight() {
		const highlighted = document.querySelectorAll('.tutorial-highlight');
		highlighted.forEach((el) => el.classList.remove('tutorial-highlight'));
	}

	// Get tooltip position
	function getTooltipStyle(position: string): string {
		switch (position) {
			case 'top':
				return 'bottom: 100%; left: 50%; transform: translateX(-50%) translateY(-10px);';
			case 'bottom':
				return 'top: 100%; left: 50%; transform: translateX(-50%) translateY(10px);';
			case 'left':
				return 'right: 100%; top: 50%; transform: translateX(-10px) translateY(-50%);';
			case 'right':
				return 'left: 100%; top: 50%; transform: translateX(10px) translateY(-50%);';
			case 'center':
			default:
				return 'top: 50%; left: 50%; transform: translate(-50%, -50%);';
		}
	}

	$: currentStepData = steps[currentStep];
	$: progress = ((currentStep + 1) / steps.length) * 100;
</script>

<!-- Tutorial Overlay -->
{#if tutorialVisible}
	<div class="tutorial-overlay">
		<!-- Backdrop -->
		<div class="tutorial-backdrop" on:click={skipTutorial}></div>

		<!-- Tooltip -->
		<div class="tutorial-tooltip" style={getTooltipStyle(currentStepData.position)}>
			<!-- Header -->
			<div class="tutorial-header">
				<div class="flex items-center gap-2">
					<span class="text-2xl">{currentStepData.icon}</span>
					<h3 class="text-lg font-bold text-gray-900 dark:text-white">
						{currentStepData.title}
					</h3>
				</div>
				<button
					on:click={skipTutorial}
					class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
				>
					<svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
						<path
							fill-rule="evenodd"
							d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
							clip-rule="evenodd"
						/>
					</svg>
				</button>
			</div>

			<!-- Content -->
			<div class="tutorial-content">
				<p class="text-gray-700 dark:text-gray-300 whitespace-pre-line">
					{currentStepData.content}
				</p>
			</div>

			<!-- Progress -->
			<div class="tutorial-progress">
				<div class="h-1 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
					<div
						class="h-full bg-blue-600 transition-all duration-300"
						style="width: {progress}%"
					/>
				</div>
				<p class="text-xs text-gray-500 dark:text-gray-400 mt-1">
					Step {currentStep + 1} of {steps.length}
				</p>
			</div>

			<!-- Controls -->
			<div class="tutorial-controls">
				<button
					on:click={previousStep}
					disabled={currentStep === 0}
					class="px-4 py-2 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg font-medium hover:bg-gray-300 dark:hover:bg-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
				>
					Previous
				</button>

				<button on:click={skipTutorial} class="px-4 py-2 text-gray-600 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-200">
					Skip Tutorial
				</button>

				{#if currentStep === steps.length - 1}
					<button
						on:click={completeTutorial}
						class="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium transition-colors"
					>
						Finish
					</button>
				{:else}
					<button
						on:click={nextStep}
						class="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
					>
						Next
					</button>
				{/if}
			</div>
		</div>
	</div>
{/if}

<!-- Help Button (Always Visible) -->
<button
	on:click={startTutorial}
	class="fixed bottom-6 right-6 w-14 h-14 bg-blue-600 hover:bg-blue-700 text-white rounded-full shadow-lg flex items-center justify-center transition-all hover:scale-110 z-50"
	title="Show Tutorial"
>
	<svg class="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
		<path
			fill-rule="evenodd"
			d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-8-3a1 1 0 00-.867.5 1 1 0 11-1.731-1A3 3 0 0113 8a3.001 3.001 0 01-2 2.83V11a1 1 0 11-2 0v-1a1 1 0 011-1 1 1 0 100-2zm0 8a1 1 0 100-2 1 1 0 000 2z"
			clip-rule="evenodd"
		/>
	</svg>
</button>

<style>
	.tutorial-overlay {
		position: fixed;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		z-index: 9999;
		pointer-events: none;
	}

	.tutorial-backdrop {
		position: absolute;
		top: 0;
		left: 0;
		right: 0;
		bottom: 0;
		background: rgba(0, 0, 0, 0.5);
		pointer-events: auto;
		animation: fadeIn 0.3s ease-out;
	}

	.tutorial-tooltip {
		position: fixed;
		max-width: 500px;
		background: white;
		border-radius: 12px;
		box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
		pointer-events: auto;
		animation: slideIn 0.3s ease-out;
		z-index: 10000;
	}

	:global(.dark) .tutorial-tooltip {
		background: #1f2937;
		box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
	}

	.tutorial-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1.5rem;
		border-bottom: 1px solid #e5e7eb;
	}

	:global(.dark) .tutorial-header {
		border-bottom-color: #374151;
	}

	.tutorial-content {
		padding: 1.5rem;
		max-height: 300px;
		overflow-y: auto;
	}

	.tutorial-progress {
		padding: 0 1.5rem 1rem;
	}

	.tutorial-controls {
		display: flex;
		justify-content: space-between;
		align-items: center;
		padding: 1rem 1.5rem;
		border-top: 1px solid #e5e7eb;
	}

	:global(.dark) .tutorial-controls {
		border-top-color: #374151;
	}

	/* Highlight effect for target elements */
	:global(.tutorial-highlight) {
		position: relative;
		z-index: 9998;
		box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.5), 0 0 20px rgba(59, 130, 246, 0.3) !important;
		border-radius: 8px;
		animation: pulse 2s infinite;
	}

	@keyframes fadeIn {
		from {
			opacity: 0;
		}
		to {
			opacity: 1;
		}
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translate(-50%, -50%) scale(0.9);
		}
		to {
			opacity: 1;
			transform: translate(-50%, -50%) scale(1);
		}
	}

	@keyframes pulse {
		0%,
		100% {
			box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.5), 0 0 20px rgba(59, 130, 246, 0.3);
		}
		50% {
			box-shadow: 0 0 0 8px rgba(59, 130, 246, 0.3), 0 0 30px rgba(59, 130, 246, 0.2);
		}
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.tutorial-tooltip {
			max-width: 90vw;
			left: 5vw !important;
			right: 5vw !important;
			top: 50% !important;
			transform: translateY(-50%) !important;
		}
	}
</style>
