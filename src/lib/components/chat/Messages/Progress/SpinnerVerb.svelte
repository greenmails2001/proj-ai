<script lang="ts">
	/**
	 * SpinnerVerb - Claude Code-style rotating thinking verbs
	 * ========================================================
	 *
	 * Displays a rotating spinner with dynamic verbs like Claude Code CLI:
	 * "✽ Churning...", "✽ Cogitating...", "✽ Percolating..."
	 *
	 * Features:
	 * - Rotates verb every 2.5 seconds
	 * - Pulse animation on ✽ icon
	 * - Uses HBC theme CSS variables
	 * - 52 verbs from Claude Code reference
	 *
	 * Author: N9 AI Team
	 * Version: 1.0.0
	 * Created: 2026-02-05
	 * Reference: .claude/agents/context/architecture/claude-spinner-verbs-reference.md
	 */

	import { onMount, onDestroy } from 'svelte';

	// Props
	export let isActive: boolean = true;
	export let customVerbs: string[] = [];

	// Export current verb for parent components
	export let currentVerb: string = '';

	// Complete Claude Code spinner verbs (52 verbs)
	const DEFAULT_VERBS = [
		// Cognitive Processing (18)
		'Cerebrating',
		'Cogitating',
		'Computing',
		'Considering',
		'Deliberating',
		'Determining',
		'Ideating',
		'Inferring',
		'Mulling',
		'Musing',
		'Noodling',
		'Pondering',
		'Processing',
		'Ruminating',
		'Synthesizing',
		'Thinking',
		'Vibing',
		'Clauding', // Easter egg!

		// Physical Process Metaphors (12)
		'Baking',
		'Brewing',
		'Churning',
		'Cooking',
		'Forging',
		'Marinating',
		'Percolating',
		'Simmering',
		'Stewing',
		'Hatching',
		'Conjuring',
		'Whisking',

		// Action/Creation (12)
		'Accomplishing',
		'Actioning',
		'Actualizing',
		'Crafting',
		'Creating',
		'Doing',
		'Effecting',
		'Forming',
		'Generating',
		'Manifesting',
		'Transmuting',
		'Working',

		// Colloquial/Humorous (10)
		'Finagling',
		'Herding',
		'Honking',
		'Hustling',
		'Moseying',
		'Mustering',
		'Puttering',
		'Schlepping',
		'Shucking',
		'Smooshing'
	];

	// Use custom verbs if provided, otherwise use defaults
	$: verbs = customVerbs.length > 0 ? customVerbs : DEFAULT_VERBS;

	let interval: ReturnType<typeof setInterval> | null = null;

	// Rotate verb every 2.5 seconds
	function rotateVerb() {
		if (!isActive) {
			currentVerb = '';
			return;
		}
		currentVerb = verbs[Math.floor(Math.random() * verbs.length)];
	}

	onMount(() => {
		// Initialize with first verb
		rotateVerb();

		// Rotate every 2.5 seconds
		interval = setInterval(() => {
			rotateVerb();
		}, 2500);
	});

	onDestroy(() => {
		if (interval) clearInterval(interval);
	});

	// Update verb when isActive changes
	$: if (!isActive) {
		currentVerb = '';
		if (interval) {
			clearInterval(interval);
			interval = null;
		}
	} else if (isActive && !interval) {
		rotateVerb();
		interval = setInterval(() => {
			rotateVerb();
		}, 2500);
	}
</script>

{#if isActive && currentVerb}
	<div class="spinner-verb">
		<span class="icon">✽</span>
		<span class="verb">{currentVerb}...</span>
	</div>
{/if}

<style>
	.spinner-verb {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		color: var(--hbc-warning, #f59e0b);
		font-family: var(--hbc-font-mono, ui-monospace, monospace);
		font-size: var(--hbc-font-size-sm, 0.875rem);
		font-weight: 500;
		padding: 0.25rem 0;
	}

	.icon {
		animation: pulse 1.5s ease-in-out infinite;
		font-size: 1.1em;
	}

	.verb {
		font-style: italic;
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
			transform: scale(1);
		}
		50% {
			opacity: 0.5;
			transform: scale(0.95);
		}
	}

	/* Reduced motion support */
	@media (prefers-reduced-motion: reduce) {
		.icon {
			animation: none;
		}
	}
</style>
