<script lang="ts">
	/**
	 * WorkflowTracker - Real-time workflow visualization component
	 *
	 * Hiển thị trong Frame B (panel phải) khi user click vào workflow status
	 * Giống như Artifacts panel - cho phép user theo dõi agents đang chạy
	 */
	import { onMount, onDestroy } from 'svelte';
	import { fly } from 'svelte/transition';

	// Props
	export let visible = false;
	export let threadId: string = '';
	export let langgraphUrl: string = '';  // Kept for backward compatibility, not used

	// Use Open WebUI backend proxy to avoid CORS/network issues
	// Frontend: /api/langgraph/workflow/{thread_id} (relative URL → backend proxy)
	// Backend proxy forwards to: http://langgraph-oss:8000/api/n9/workflow/{thread_id}
	const WORKFLOW_API_BASE = '/api/langgraph/workflow';

	// State
	let isClosing = false;
	let isMounted = false;
	let panelWidth = 450;
	let isResizing = false;
	let isLoading = false;
	let error: string | null = null;
	let pollingInterval: number | null = null;

	// Workflow data
	let workflowStatus: any = null;
	let taskTree: any = null;
	let workflowSteps: any[] = [];
	let progress: any = null;

	// Status colors
	const statusColors: Record<string, string> = {
		'completed': 'bg-green-500',
		'in_progress': 'bg-blue-500',
		'pending': 'bg-gray-400',
		'failed': 'bg-red-500'
	};

	const statusTextColors: Record<string, string> = {
		'completed': 'text-green-600 dark:text-green-400',
		'in_progress': 'text-blue-600 dark:text-blue-400',
		'pending': 'text-gray-500 dark:text-gray-400',
		'failed': 'text-red-600 dark:text-red-400'
	};

	const statusLabels: Record<string, string> = {
		'completed': 'Hoàn thành',
		'in_progress': 'Đang chạy',
		'pending': 'Chờ xử lý',
		'failed': 'Lỗi'
	};

	// Agent icons (simple emoji for now)
	const agentIcons: Record<string, string> = {
		'pattern_classifier': '🎯',
		'planner': '📋',
		'data_research': '🔍',
		'rag_agent': '📚',
		'analyst': '📊',
		'writer': '✍️',
		'automation': '⚡'
	};

	onMount(() => {
		setTimeout(() => {
			isMounted = true;
		}, 50);

		// Load saved width
		const savedWidth = localStorage.getItem('workflow_tracker_panel_width');
		if (savedWidth) {
			panelWidth = parseInt(savedWidth, 10);
		}
	});

	onDestroy(() => {
		stopPolling();
	});

	// Watch for threadId changes
	$: if (threadId && visible) {
		fetchWorkflowStatus();
		startPolling();
	} else {
		stopPolling();
	}

	function startPolling() {
		stopPolling();
		// Poll every 2 seconds while workflow is running
		pollingInterval = setInterval(() => {
			if (workflowStatus?.status === 'in_progress' || workflowStatus?.status === 'pending') {
				fetchWorkflowStatus();
			} else {
				stopPolling();
			}
		}, 2000) as unknown as number;
	}

	function stopPolling() {
		if (pollingInterval) {
			clearInterval(pollingInterval);
			pollingInterval = null;
		}
	}

	async function fetchWorkflowStatus() {
		if (!threadId) return;

		isLoading = true;
		error = null;

		try {
			// Use backend proxy endpoint to avoid CORS/network issues
			const response = await fetch(`${WORKFLOW_API_BASE}/${threadId}`);

			if (!response.ok) {
				const errorData = await response.json().catch(() => ({}));
				if (response.status === 404) {
					// Workflow not found - this is normal for new conversations
					error = null;
					workflowStatus = null;
					taskTree = null;
					workflowSteps = [];
					progress = null;
				} else if (errorData.detail?.includes('uuid')) {
					// Invalid UUID format - conversation hasn't used LangGraph yet
					error = null;
					workflowStatus = null;
				} else {
					throw new Error(errorData.detail || `HTTP ${response.status}`);
				}
				return;
			}

			const data = await response.json();
			workflowStatus = data;
			taskTree = data.task_tree;
			workflowSteps = data.workflow_steps || [];
			progress = data.progress;

		} catch (e: any) {
			// Network errors or other issues
			error = e.message || 'Không thể kết nối đến LangGraph server';
			console.error('WorkflowTracker fetch error:', e);
		} finally {
			isLoading = false;
		}
	}

	function closePanel() {
		isClosing = true;
		stopPolling();
		setTimeout(() => {
			visible = false;
			isClosing = false;
		}, 250);
	}

	function startResize(e: MouseEvent) {
		isResizing = true;
		e.preventDefault();

		const startX = e.clientX;
		const startWidth = panelWidth;

		function handleMouseMove(moveEvent: MouseEvent) {
			if (!isResizing) return;
			const deltaX = startX - moveEvent.clientX;
			const newWidth = Math.max(350, Math.min(800, startWidth + deltaX));
			panelWidth = newWidth;
		}

		function handleMouseUp() {
			isResizing = false;
			localStorage.setItem('workflow_tracker_panel_width', panelWidth.toString());
			document.removeEventListener('mousemove', handleMouseMove);
			document.removeEventListener('mouseup', handleMouseUp);
		}

		document.addEventListener('mousemove', handleMouseMove);
		document.addEventListener('mouseup', handleMouseUp);
	}

	function formatDuration(ms: number | null): string {
		if (!ms) return '-';
		if (ms < 1000) return `${ms}ms`;
		return `${(ms / 1000).toFixed(1)}s`;
	}

	function formatTime(isoString: string | null): string {
		if (!isoString) return '-';
		try {
			const date = new Date(isoString);
			return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
		} catch {
			return '-';
		}
	}
</script>

{#if visible && isMounted}
	<!-- No overlay - Frame A stays fully visible (Claude.ai behavior) -->
	<!-- User can still interact with chat while Frame B is open -->

	<!-- Right Panel (Frame B) -->
	<div
		class="fixed top-0 right-0 h-full bg-white dark:bg-gray-900 shadow-2xl z-50
		       border-l border-gray-200 dark:border-gray-700
		       transition-transform duration-250 ease-out flex"
		class:translate-x-0={!isClosing}
		class:translate-x-full={isClosing}
		style="width: {panelWidth}px;"
		role="dialog"
		aria-label="Workflow tracker panel"
	>
		<!-- Resize Handle -->
		<div
			class="w-1 cursor-ew-resize hover:bg-blue-500 active:bg-blue-600 transition-colors"
			on:mousedown={startResize}
			role="separator"
			aria-orientation="vertical"
		/>

		<!-- Panel Content -->
		<div class="flex-1 flex flex-col overflow-hidden">
			<!-- Header -->
			<div class="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-700">
				<div class="flex items-center gap-3">
					<div class="text-lg font-semibold text-gray-900 dark:text-gray-100">
						🔄 Workflow Tracker
					</div>
					{#if progress}
						<div class="text-sm px-2 py-1 rounded-full bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300">
							{progress.percentage}%
						</div>
					{/if}
				</div>

				<button
					on:click={closePanel}
					class="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
					       text-gray-600 dark:text-gray-400 transition-colors"
					aria-label="Close panel"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
					</svg>
				</button>
			</div>

			<!-- Main Content -->
			<div class="flex-1 overflow-auto p-4 space-y-4">
				{#if isLoading && !workflowStatus}
					<div class="flex items-center justify-center h-32">
						<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
					</div>
				{:else if error}
					<div class="p-4 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-600 dark:text-red-400">
						{error}
					</div>
				{:else if workflowStatus}
					<!-- Progress Bar -->
					{#if progress}
						<div class="bg-gray-100 dark:bg-gray-800 rounded-lg p-4">
							<div class="flex justify-between text-sm mb-2">
								<span class="text-gray-600 dark:text-gray-400">Tiến độ</span>
								<span class="font-medium text-gray-900 dark:text-gray-100">
									{progress.completed}/{progress.total} tasks
								</span>
							</div>
							<div class="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
								<div
									class="h-full bg-gradient-to-r from-blue-500 to-green-500 transition-all duration-500"
									style="width: {progress.percentage}%"
								></div>
							</div>
							<div class="flex justify-between text-xs mt-2 text-gray-500">
								<span>✅ {progress.completed} hoàn thành</span>
								<span>🔄 {progress.in_progress} đang chạy</span>
								<span>⏳ {progress.pending} chờ</span>
							</div>
						</div>
					{/if}

					<!-- Workflow Steps Timeline -->
					<div class="bg-gray-50 dark:bg-gray-800/50 rounded-lg p-4">
						<h3 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">
							📊 Các bước thực hiện
						</h3>
						<div class="space-y-3">
							{#each workflowSteps as step, index}
								<div class="flex items-start gap-3" in:fly={{ y: 10, delay: index * 50 }}>
									<!-- Status indicator -->
									<div class="flex flex-col items-center">
										<div class="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm
										           {statusColors[step.status] || 'bg-gray-400'}">
											{agentIcons[step.agent] || '🤖'}
										</div>
										{#if index < workflowSteps.length - 1}
											<div class="w-0.5 h-6 bg-gray-300 dark:bg-gray-600 mt-1"></div>
										{/if}
									</div>

									<!-- Step details -->
									<div class="flex-1 pb-2">
										<div class="flex items-center justify-between">
											<span class="font-medium text-gray-900 dark:text-gray-100 capitalize">
												{step.agent.replace('_', ' ')}
											</span>
											<span class="{statusTextColors[step.status] || 'text-gray-500'} text-xs font-medium">
												{statusLabels[step.status] || step.status}
											</span>
										</div>
										{#if step.output_summary}
											<p class="text-sm text-gray-600 dark:text-gray-400 mt-1 truncate">
												{step.output_summary}
											</p>
										{/if}
										<div class="flex gap-3 text-xs text-gray-500 mt-1">
											{#if step.started_at}
												<span>🕐 {formatTime(step.started_at)}</span>
											{/if}
											{#if step.duration_ms}
												<span>⏱️ {formatDuration(step.duration_ms)}</span>
											{/if}
										</div>
									</div>
								</div>
							{/each}

							{#if workflowSteps.length === 0}
								<div class="text-center text-gray-500 py-4">
									Chưa có bước nào được thực hiện
								</div>
							{/if}
						</div>
					</div>

					<!-- Task Tree (if available) -->
					{#if taskTree?.root?.subtasks?.length > 0}
						<div class="bg-gray-50 dark:bg-gray-800/50 rounded-lg p-4">
							<h3 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">
								🌳 Task Tree
							</h3>
							<div class="space-y-2">
								{#each taskTree.root.subtasks as task}
									<div class="flex items-center gap-2 p-2 bg-white dark:bg-gray-800 rounded border border-gray-200 dark:border-gray-700">
										<div class="w-2 h-2 rounded-full {statusColors[task.status] || 'bg-gray-400'}"></div>
										<span class="flex-1 text-sm text-gray-900 dark:text-gray-100">
											{task.title}
										</span>
										<span class="text-xs {statusTextColors[task.status] || 'text-gray-500'}">
											{task.agent}
										</span>
									</div>
								{/each}
							</div>
						</div>
					{/if}

					<!-- Pattern Info -->
					{#if workflowStatus.pattern}
						<div class="text-sm text-gray-500 dark:text-gray-400 flex items-center gap-2">
							<span>🎯 Pattern:</span>
							<span class="px-2 py-0.5 bg-gray-200 dark:bg-gray-700 rounded text-gray-700 dark:text-gray-300">
								{workflowStatus.pattern}
							</span>
						</div>
					{/if}

					<!-- Error Display -->
					{#if workflowStatus.error}
						<div class="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
							<div class="flex items-center gap-2 text-red-600 dark:text-red-400">
								<span>❌</span>
								<span class="font-medium">Lỗi</span>
							</div>
							<p class="text-sm text-red-600 dark:text-red-400 mt-1">
								{workflowStatus.error}
							</p>
						</div>
					{/if}
				{:else}
					<div class="flex flex-col items-center justify-center h-64 text-gray-500 dark:text-gray-400 text-center px-4">
						<div class="text-4xl mb-3">📊</div>
						<p class="font-medium mb-2">Chưa có workflow data</p>
						<p class="text-sm">
							Workflow tracker hiển thị khi bạn sử dụng các model N9/LangGraph (VannaAI, Data Analysis, etc.)
						</p>
					</div>
				{/if}
			</div>

			<!-- Footer -->
			<div class="p-3 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-500 dark:text-gray-400">
				<div class="flex justify-between">
					<span>Thread: {threadId ? threadId.slice(0, 8) + '...' : 'N/A'}</span>
					{#if workflowStatus?.status === 'in_progress'}
						<span class="animate-pulse">🔄 Auto-refreshing...</span>
					{/if}
				</div>
			</div>
		</div>
	</div>
{/if}

<style>
	.duration-250 {
		transition-duration: 250ms;
	}
</style>
