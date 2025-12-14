<script lang="ts">
	/**
	 * VannaStatusBadge Component
	 *
	 * Color-coded status badge with icon
	 */

	export let status: string; // "queued", "preparing", "ddl", "sql", "validation", "complete", "error", "paused", "stopped"

	const statusConfig = {
		queued: {
			label: 'Queued',
			icon: '⏳',
			color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
		},
		preparing: {
			label: 'Preparing',
			icon: '🔧',
			color: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300'
		},
		ddl: {
			label: 'DDL Extract',
			icon: '📊',
			color: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900 dark:text-cyan-300'
		},
		sql: {
			label: 'SQL Training',
			icon: '🔄',
			color: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-300'
		},
		validation: {
			label: 'Validating',
			icon: '✓',
			color: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300'
		},
		complete: {
			label: 'Complete',
			icon: '✅',
			color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300'
		},
		error: {
			label: 'Error',
			icon: '❌',
			color: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300'
		},
		paused: {
			label: 'Paused',
			icon: '⏸',
			color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300'
		},
		stopped: {
			label: 'Stopped',
			icon: '⏹',
			color: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-300'
		},
		running: {
			label: 'Running',
			icon: '▶',
			color: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300'
		}
	};

	$: config = statusConfig[status] || statusConfig['queued'];
</script>

<span
	class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium {config.color}"
>
	<span>{config.icon}</span>
	<span>{config.label}</span>
</span>
