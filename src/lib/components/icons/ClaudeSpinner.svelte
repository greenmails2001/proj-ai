<script lang="ts">
	/**
	 * ClaudeSpinner - Claude-style thinking spinner with animated spikes
	 *
	 * Features:
	 * - 12 spike paths arranged in a circle (exact Claude design)
	 * - Each spike scales randomly (scaleY) creating organic wave effect
	 * - Transform: rotate(Xdeg) scaleY(Y) rotate(-Xdeg) for radial scaling
	 * - Matches Claude.ai's loading indicator exactly
	 */
	import { onMount, onDestroy } from 'svelte';

	export let size: string = '100%';
	export let color: string = 'currentColor';
	export let className: string = '';

	// 12 spikes, each 30 degrees apart (330, 300, 270, 240, 210, 180, 150, 120, 90, 60, 30, 0)
	const angles = [330, 300, 270, 240, 210, 180, 150, 120, 90, 60, 30, 0];

	// Claude's exact SVG paths for each spike
	const paths = [
		"M96.0000 40.0000 L99.5002 42.0000 L99.5002 43.5000 L98.5000 47.0000 L56.0000 57.0000 L52.0040 47.0708 L96.0000 40.0000 M96.0000 40.0000",
		"M80.1032 10.5903 L84.9968 11.6171 L86.2958 13.2179 L87.5346 17.0540 L87.0213 19.5007 L58.5000 58.5000 L49.0000 49.0000 L75.3008 14.4873 L80.1032 10.5903 M80.1032 10.5903",
		"M55.5002 4.5000 L58.5005 2.5000 L61.0002 3.5000 L63.5002 7.0000 L56.6511 48.1620 L52.0005 45.0000 L50.0005 39.5000 L53.5003 8.5000 L55.5002 4.5000 M55.5002 4.5000",
		"M23.4253 5.1588 L26.5075 1.2217 L28.5175 0.7632 L32.5063 1.3458 L34.4748 2.8868 L48.8202 34.6902 L54.0089 49.8008 L47.9378 53.1760 L24.8009 11.1886 L23.4253 5.1588 M23.4253 5.1588",
		"M8.4990 27.0019 L7.4999 23.0001 L10.5003 19.5001 L14.0003 20.0001 L15.0003 20.0001 L36.0000 35.5000 L42.5000 40.5000 L51.5000 47.5000 L46.5000 56.0000 L42.0002 52.5000 L39.0001 49.5000 L10.0000 29.0001 L8.4990 27.0019 M8.4990 27.0019",
		"M2.5003 53.0000 L0.2370 50.5000 L0.2373 48.2759 L2.5003 47.5000 L28.0000 49.0000 L53.0000 51.0000 L52.1885 55.9782 L4.5000 53.5000 L2.5003 53.0000 M2.5003 53.0000",
		"M17.5002 79.0264 L12.5005 79.0264 L10.5124 76.7369 L10.5124 74.0000 L19.0005 68.0000 L53.5082 46.0337 L57.0005 52.0000 L17.5002 79.0264 M17.5002 79.0264",
		"M27.0004 92.9999 L25.0003 93.4999 L22.0003 91.9999 L22.5004 89.4999 L52.0003 50.5000 L56.0004 55.9999 L34.0003 85.0000 L27.0004 92.9999 M27.0004 92.9999",
		"M51.9998 98.0000 L50.5002 100.0000 L47.5002 101.0000 L45.0001 99.0000 L43.5000 96.0000 L51.0003 55.4999 L55.5001 55.9999 L51.9998 98.0000 M51.9998 98.0000",
		"M77.5007 86.9997 L77.5007 90.9997 L77.0006 92.4997 L75.0004 93.4997 L71.5006 93.0339 L47.4669 57.2642 L56.9998 50.0002 L64.9994 64.5004 L65.7507 69.7497 L77.5007 86.9997 M77.5007 86.9997",
		"M89.0008 80.9991 L89.5008 83.4991 L88.0008 85.4991 L86.5007 84.9991 L78.0007 78.9991 L65.0007 67.4991 L55.0007 60.4991 L58.0000 51.0000 L62.9999 54.0001 L66.0007 59.4991 L89.0008 80.9991 M89.0008 80.9991",
		"M82.5003 55.5000 L95.0003 56.5000 L98.0003 58.5000 L100.0000 61.5000 L100.0000 63.6587 L94.5003 66.0000 L66.5005 59.0000 L55.0003 58.5000 L58.0000 48.0000 L66.0005 54.0000 L82.5003 55.5000 M82.5003 55.5000"
	];

	// Scale values for each spike (will be animated)
	let scales: number[] = [0.97, 1.13, 1.05, 1.24, 1.16, 1.10, 1.10, 0.94, 0.96, 1.00, 1.06, 0.99];

	// Animation frame ID for cleanup
	let animationId: number;
	let startTime: number;

	// Animate scales with smooth random variation
	function animate(timestamp: number) {
		if (!startTime) startTime = timestamp;
		const elapsed = timestamp - startTime;

		// Update each spike's scale with phase offset for organic wave effect
		scales = angles.map((angle, i) => {
			const phase = (i / 12) * Math.PI * 2;
			// Multiple sine waves at different frequencies for organic feel
			const wave1 = Math.sin(elapsed * 0.004 + phase) * 0.15;
			const wave2 = Math.sin(elapsed * 0.007 + phase * 1.3) * 0.10;
			const wave3 = Math.sin(elapsed * 0.011 + phase * 0.7) * 0.08;

			// Base scale around 1.0, range approximately 0.7 to 1.3
			return Math.max(0.7, Math.min(1.35, 1.0 + wave1 + wave2 + wave3));
		});

		animationId = requestAnimationFrame(animate);
	}

	onMount(() => {
		animationId = requestAnimationFrame(animate);
	});

	onDestroy(() => {
		if (animationId) {
			cancelAnimationFrame(animationId);
		}
	});
</script>

<div class="claude-spinner-container {className}" style="position: relative;">
	<svg
		overflow="visible"
		width={size}
		height={size}
		viewBox="0 0 100 101"
		fill="none"
		xmlns="http://www.w3.org/2000/svg"
		role="presentation"
	>
		{#each paths as path, i}
			<path
				d={path}
				fill={color}
				style="transform-origin: 50px 50px; transform: rotate({angles[i]}deg) scaleY({scales[i].toFixed(4)}) rotate(-{angles[i]}deg);"
			/>
		{/each}
	</svg>
</div>

<style>
	.claude-spinner-container {
		display: inline-block;
	}

	.claude-spinner-container svg path {
		will-change: transform;
		transition: transform 0.08s ease-out;
	}
</style>
