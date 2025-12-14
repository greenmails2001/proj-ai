<script lang="ts">
	/**
	 * RAG Status Badge Component
	 *
	 * Color-coded status badge for RAG documents.
	 * Follows N9 UI standards.
	 */

	export let status: string = 'pending';
	export let showIcon: boolean = true;

	// Status definitions with colors and icons
	const statusConfig: Record<
		string,
		{ label: string; color: string; bgColor: string; icon: string }
	> = {
		pending: {
			label: 'Pending',
			color: 'text-gray-700',
			bgColor: 'bg-gray-200',
			icon: '⏳'
		},
		uploading: {
			label: 'Uploading',
			color: 'text-blue-700',
			bgColor: 'bg-blue-200',
			icon: '⬆️'
		},
		uploaded: {
			label: 'Uploaded',
			color: 'text-cyan-700',
			bgColor: 'bg-cyan-200',
			icon: '✅'
		},
		parsing: {
			label: 'Parsing',
			color: 'text-yellow-700',
			bgColor: 'bg-yellow-200',
			icon: '📄'
		},
		chunking: {
			label: 'Chunking',
			color: 'text-orange-700',
			bgColor: 'bg-orange-200',
			icon: '🧩'
		},
		complete: {
			label: 'Complete',
			color: 'text-green-700',
			bgColor: 'bg-green-200',
			icon: '✔️'
		},
		failed: {
			label: 'Failed',
			color: 'text-red-700',
			bgColor: 'bg-red-200',
			icon: '❌'
		}
	};

	$: config = statusConfig[status] || statusConfig.pending;
</script>

<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {config.bgColor} {config.color}">
	{#if showIcon}
		<span class="mr-1">{config.icon}</span>
	{/if}
	{config.label}
</span>

<style>
	/* Additional styles if needed */
</style>
