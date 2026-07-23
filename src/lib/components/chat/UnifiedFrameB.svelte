<script lang="ts">
	/**
	 * UnifiedFrameB - Single Frame B for all right-side panels
	 *
	 * Merges:
	 * - ArtifactPanel (Claude theme artifacts)
	 * - ArtifactDetailPanel (code artifacts)
	 * - WorkflowTracker (LangGraph workflow steps)
	 *
	 * Features:
	 * - Tabs to switch between views
	 * - No overlay (Claude.ai behavior)
	 * - Resizable width
	 * - Smooth transitions
	 */

	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import { fly } from 'svelte/transition';
	import { claudeArtifactsActions, selectedArtifact, artifacts, viewMode as artifactViewMode } from '$lib/stores/claudeArtifacts';
	import { workflowTracker } from '$lib/stores/workflowTracker';
	import { selectedTerminalId } from '$lib/stores';
	import { downloadArtifact, copyArtifactToClipboard } from '$lib/utils/artifacts';
	// N9-CUSTOM: Terminal tab (RBAC-v2 terminal-integration follow-up 2026-07-23) —
	// FileNav (file browser + xterm drawer) used to live under the upstream
	// ChatControls "Files" tab, but that whole component is disabled in favor of
	// this UnifiedFrameB panel (see Chat.svelte "DISABLED: Default WebUI
	// ChatControls" comment). Reuse FileNav here so selecting a terminal has a
	// UI surface again.
	import FileNav from './FileNav.svelte';
	import ClaudeSandbox from '$lib/components/artifacts/ClaudeSandbox.svelte';
	import MermaidDiagram from '$lib/components/artifacts/MermaidDiagram.svelte';
	import CodeRenderer from '$lib/components/artifacts/CodeRenderer.svelte';
	import MarkdownRenderer from '$lib/components/artifacts/MarkdownRenderer.svelte';
	import SvgRenderer from '$lib/components/artifacts/SvgRenderer.svelte';
	import ChartRenderer from '$lib/components/artifacts/ChartRenderer.svelte';
	import LatexRenderer from '$lib/components/artifacts/LatexRenderer.svelte';
	import CsvRenderer from '$lib/components/artifacts/CsvRenderer.svelte';
	import JsonRenderer from '$lib/components/artifacts/JsonRenderer.svelte';
	import ReactRenderer from '$lib/components/artifacts/ReactRenderer.svelte';

	const dispatch = createEventDispatcher();

	// Props
	export let visible = false;
	export let activeTab: 'artifact' | 'workflow' | 'code' | 'univer' | 'terminal' = 'artifact';
	export let embedded = false; // true = render inside Pane (no fixed), false = fixed overlay
	export let showUniver = false; // Show Univer spreadsheet tab
	// N9-CUSTOM: chat id passed through to FileNav's terminal cwd persistence
	export let chatId: string | null = null;

	// Artifact props
	export let artifact: {
		id: string;
		title: string;
		type: string;
		language?: string;
		content: string;
	} | null = null;

	// Univer state
	let univerIframe: HTMLIFrameElement;
	let univerLoaded = false;
	let univerError: string | null = null;
	// Direct access to Univer frontend without Caddy proxy
	const UNIVER_EMBED_URL = `http://${window.location.hostname}:7910/`;

	// State
	let isClosing = false;
	let isMounted = false;
	let panelWidth = 550;
	let isResizing = false;
	let viewMode: 'preview' | 'code' = 'preview';

	// Workflow state (internal fetch)
	let workflowStatus: any = null;
	let workflowSteps: any[] = [];
	let progress: any = null;
	let taskTree: any = null;
	let isLoadingWorkflow = false;
	let workflowError: string | null = null;
	let pollingInterval: ReturnType<typeof setInterval> | null = null;

	const WORKFLOW_API_BASE = '/api/langgraph/workflow';

	// Derived
	$: claudeArtifact = $selectedArtifact;
	$: hasClaudeArtifact = claudeArtifact !== null;
	$: hasCodeArtifact = artifact !== null;
	$: hasWorkflow = $workflowTracker.visible && !!$workflowTracker.threadId;
	// N9-CUSTOM: terminal tab availability
	$: hasTerminal = !!$selectedTerminalId;

	// Track previous state for auto-switching
	let prevHasWorkflow: boolean = false;
	let prevHasClaudeArtifact: boolean = false;
	let prevHasCodeArtifact: boolean = false;
	let prevHasTerminal: boolean = false;

	// Auto-select tab based on what's available (smart switching)
	$: {
		// N9-CUSTOM: an explicit terminal pick is a direct user action — surface it immediately
		if (hasTerminal && !prevHasTerminal) {
			activeTab = 'terminal';
		}
		// When workflow becomes visible, switch to workflow tab
		else if (hasWorkflow && !prevHasWorkflow) {
			activeTab = 'workflow';
		}
		// When claude artifact appears (and no workflow), switch to artifact
		else if (hasClaudeArtifact && !prevHasClaudeArtifact && !hasWorkflow) {
			activeTab = 'artifact';
		}
		// When code artifact appears (and no workflow/claude), switch to code
		else if (hasCodeArtifact && !prevHasCodeArtifact && !hasWorkflow && !hasClaudeArtifact) {
			activeTab = 'code';
		}
		// Fallback: ensure active tab is valid
		else if (activeTab === 'terminal' && !hasTerminal) {
			activeTab = hasWorkflow ? 'workflow' : hasClaudeArtifact ? 'artifact' : hasCodeArtifact ? 'code' : 'artifact';
		} else if (activeTab === 'workflow' && !hasWorkflow) {
			activeTab = hasClaudeArtifact ? 'artifact' : hasCodeArtifact ? 'code' : 'artifact';
		} else if (activeTab === 'artifact' && !hasClaudeArtifact) {
			activeTab = hasCodeArtifact ? 'code' : hasWorkflow ? 'workflow' : 'artifact';
		} else if (activeTab === 'code' && !hasCodeArtifact) {
			activeTab = hasClaudeArtifact ? 'artifact' : hasWorkflow ? 'workflow' : 'artifact';
		}

		// Update previous state
		prevHasWorkflow = hasWorkflow;
		prevHasClaudeArtifact = hasClaudeArtifact;
		prevHasCodeArtifact = hasCodeArtifact;
		prevHasTerminal = hasTerminal;
	}

	// Watch for workflow threadId changes
	$: if ($workflowTracker.threadId && hasWorkflow) {
		fetchWorkflowStatus();
		startPolling();
	} else {
		stopPolling();
	}

	// Available tabs
	$: tabs = [
		...(showUniver ? [{ id: 'univer' as const, label: 'Spreadsheet', icon: '📊' }] : []),
		...(hasTerminal ? [{ id: 'terminal' as const, label: 'Terminal', icon: '🖥️' }] : []),
		...(hasClaudeArtifact ? [{ id: 'artifact' as const, label: 'Artifact', icon: '📄' }] : []),
		...(hasCodeArtifact ? [{ id: 'code' as const, label: 'Code', icon: '💻' }] : []),
		...(hasWorkflow ? [{ id: 'workflow' as const, label: 'Workflow', icon: '⚙️' }] : [])
	];

	// Univer token management
	let univerToken: string | null = null;
	let univerTokenExpiry: number = 0;

	async function fetchUniverToken() {
		try {
			const response = await fetch('/api/v1/embed/token?purpose=univer');
			if (!response.ok) {
				univerError = 'Failed to get embed token';
				return;
			}
			const data = await response.json();
			univerToken = data.token;
			univerTokenExpiry = Date.now() + (data.expires_in * 1000) - 60000; // Refresh 1 min before expiry
			univerError = null;
		} catch (e: any) {
			univerError = e.message || 'Token fetch failed';
		}
	}

	// Fetch token when Univer tab is shown
	$: if (showUniver && activeTab === 'univer' && (!univerToken || Date.now() > univerTokenExpiry)) {
		fetchUniverToken();
	}

	// Build Univer iframe URL with token
	$: univerIframeUrl = univerToken ? `${UNIVER_EMBED_URL}?token=${univerToken}` : null;

	function handleUniverLoad() {
		univerLoaded = true;
		univerError = null;
	}

	function handleUniverError() {
		univerError = 'Failed to load Univer spreadsheet';
		univerLoaded = false;
	}

	// Show panel if any content is available
	$: shouldShow = visible || showUniver || hasClaudeArtifact || hasCodeArtifact || hasWorkflow || hasTerminal;

	const MIN_WIDTH = 400;
	const MAX_WIDTH = typeof window !== 'undefined' ? Math.min(1000, window.innerWidth * 0.6) : 800;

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
		setTimeout(() => isMounted = true, 50);

		const savedWidth = localStorage.getItem('unified_frame_b_width');
		if (savedWidth) {
			const parsed = parseInt(savedWidth, 10);
			if (parsed >= MIN_WIDTH && parsed <= MAX_WIDTH) {
				panelWidth = parsed;
			}
		}
	});

	onDestroy(() => {
		stopPolling();
	});

	// Workflow API functions
	function startPolling() {
		stopPolling();
		pollingInterval = setInterval(() => {
			if (workflowStatus?.status === 'in_progress' || workflowStatus?.status === 'pending') {
				fetchWorkflowStatus();
			} else {
				stopPolling();
			}
		}, 2000);
	}

	function stopPolling() {
		if (pollingInterval) {
			clearInterval(pollingInterval);
			pollingInterval = null;
		}
	}

	async function fetchWorkflowStatus() {
		const threadId = $workflowTracker.threadId;
		if (!threadId) return;

		isLoadingWorkflow = true;
		workflowError = null;

		try {
			const response = await fetch(`${WORKFLOW_API_BASE}/${threadId}`);

			if (!response.ok) {
				const errorData = await response.json().catch(() => ({}));
				if (response.status === 404) {
					workflowStatus = null;
					taskTree = null;
					workflowSteps = [];
					progress = null;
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
			workflowError = e.message || 'Cannot connect to LangGraph server';
			console.error('UnifiedFrameB workflow fetch error:', e);
		} finally {
			isLoadingWorkflow = false;
		}
	}

	function closePanel() {
		stopPolling();
		claudeArtifactsActions.setPanelOpen(false);
		workflowTracker.close();

		if (embedded) {
			// Immediate close for embedded mode (Pane handles visibility)
			dispatch('close');
		} else {
			// Animated close for fixed mode
			isClosing = true;
			setTimeout(() => {
				visible = false;
				isClosing = false;
				dispatch('close');
			}, 250);
		}
	}

	function startResize(e: MouseEvent) {
		isResizing = true;
		e.preventDefault();

		const startX = e.clientX;
		const startWidth = panelWidth;

		function handleMouseMove(moveEvent: MouseEvent) {
			if (!isResizing) return;
			const deltaX = startX - moveEvent.clientX;
			const newWidth = Math.max(MIN_WIDTH, Math.min(MAX_WIDTH, startWidth + deltaX));
			panelWidth = newWidth;
		}

		function handleMouseUp() {
			isResizing = false;
			localStorage.setItem('unified_frame_b_width', panelWidth.toString());
			document.removeEventListener('mousemove', handleMouseMove);
			document.removeEventListener('mouseup', handleMouseUp);
		}

		document.addEventListener('mousemove', handleMouseMove);
		document.addEventListener('mouseup', handleMouseUp);
	}

	// Format timestamp
	function formatTime(ts: string | number | undefined): string {
		if (!ts) return '-';
		try {
			const date = new Date(ts);
			return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
		} catch {
			return '-';
		}
	}

	function formatDuration(ms: number | null): string {
		if (!ms) return '-';
		if (ms < 1000) return `${ms}ms`;
		return `${(ms / 1000).toFixed(1)}s`;
	}

	// Get agent icon
	function getAgentIcon(agentName: string): string {
		return agentIcons[agentName.toLowerCase()] || '🤖';
	}

	// Artifact actions
	function handleDownload() {
		if ($selectedArtifact) {
			downloadArtifact($selectedArtifact);
		}
	}

	async function handleCopy() {
		if ($selectedArtifact) {
			try {
				await copyArtifactToClipboard($selectedArtifact);
				// Could add toast notification here
			} catch (error) {
				console.error('Failed to copy:', error);
			}
		}
	}

	function toggleArtifactViewMode() {
		claudeArtifactsActions.toggleViewMode();
	}

	// Get artifact index info
	$: currentArtifactIndex = $artifacts.findIndex((a) => a.id === $selectedArtifact?.id) + 1;
	$: totalArtifacts = $artifacts.length;
</script>

{#if shouldShow && isMounted}
	<!-- No overlay - Frame A stays fully visible (Claude.ai behavior) -->

	<!-- Right Panel (Frame B) -->
	<div
		class="{embedded
			? 'h-full w-full'
			: 'fixed top-0 right-0 h-full shadow-2xl z-50 transition-transform duration-250 ease-out'}
			bg-white dark:bg-gray-850 border-l border-gray-200 dark:border-gray-700 flex flex-col"
		class:translate-x-0={!isClosing && !embedded}
		class:translate-x-full={isClosing && !embedded}
		style={embedded ? '' : `width: ${panelWidth}px;`}
		role="dialog"
		aria-label="Unified Frame B"
	>
		<!-- Resize Handle (only for fixed mode) -->
		{#if !embedded}
		<div
			class="absolute left-0 top-0 bottom-0 w-1 cursor-ew-resize hover:bg-blue-500 active:bg-blue-600 transition-colors z-10"
			on:mousedown={startResize}
			role="separator"
			aria-orientation="vertical"
		/>
		{/if}

		<!-- Header with Tabs and Actions -->
		<div class="flex-shrink-0 border-b border-gray-200 dark:border-gray-700">
			<div class="flex items-center justify-between px-4 py-2">
				<!-- Left: Tabs -->
				<div class="flex items-center gap-1">
					{#each tabs as tab}
						<button
							class="px-3 py-1.5 text-sm font-medium rounded-lg transition-colors
							       {activeTab === tab.id
								? 'bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300'
								: 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'}"
							on:click={() => activeTab = tab.id}
						>
							<span class="mr-1">{tab.icon}</span>
							{tab.label}
						</button>
					{/each}
				</div>

				<!-- Right: Actions -->
				<div class="flex items-center gap-1">
					<!-- Artifact-specific actions -->
					{#if activeTab === 'artifact' && claudeArtifact}
						<button
							on:click={toggleArtifactViewMode}
							class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
							       text-gray-600 dark:text-gray-400 transition-colors"
							title={$artifactViewMode === 'code' ? 'Show Preview' : 'Show Code'}
						>
							{#if $artifactViewMode === 'code'}
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
								</svg>
							{:else}
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
								</svg>
							{/if}
						</button>
						<button
							on:click={handleDownload}
							class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
							       text-gray-600 dark:text-gray-400 transition-colors"
							title="Download"
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
							</svg>
						</button>
						<button
							on:click={handleCopy}
							class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
							       text-gray-600 dark:text-gray-400 transition-colors"
							title="Copy"
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
							</svg>
						</button>
						<!-- Navigation if multiple artifacts -->
						{#if totalArtifacts > 1}
							<div class="flex items-center gap-0.5 ml-1 pl-1 border-l border-gray-300 dark:border-gray-600">
								<button
									on:click={() => claudeArtifactsActions.previousArtifact()}
									class="p-1 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition-colors"
									title="Previous"
								>
									<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
									</svg>
								</button>
								<span class="text-xs text-gray-500 px-1">{currentArtifactIndex}/{totalArtifacts}</span>
								<button
									on:click={() => claudeArtifactsActions.nextArtifact()}
									class="p-1 text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded transition-colors"
									title="Next"
								>
									<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
									</svg>
								</button>
							</div>
						{/if}
					{/if}

					<!-- Code tab actions -->
					{#if activeTab === 'code' && artifact}
						<div class="flex items-center gap-1 bg-gray-100 dark:bg-gray-800 rounded-lg p-0.5 mr-2">
							<button
								class="px-2 py-1 text-xs rounded-md transition-colors
								       {viewMode === 'preview' ? 'bg-white dark:bg-gray-700 shadow-sm' : ''}"
								on:click={() => viewMode = 'preview'}
							>
								Preview
							</button>
							<button
								class="px-2 py-1 text-xs rounded-md transition-colors
								       {viewMode === 'code' ? 'bg-white dark:bg-gray-700 shadow-sm' : ''}"
								on:click={() => viewMode = 'code'}
							>
								Code
							</button>
						</div>
					{/if}

					<!-- Workflow progress badge -->
					{#if activeTab === 'workflow' && progress}
						<div class="text-xs px-2 py-1 rounded-full bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 mr-2">
							{progress.percentage}%
						</div>
					{/if}

					<!-- Close Button -->
					<button
						on:click={closePanel}
						class="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800
						       text-gray-600 dark:text-gray-400 transition-colors"
						aria-label="Close panel"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
						</svg>
					</button>
				</div>
			</div>

			<!-- Sub-header with title (minimal) -->
			{#if activeTab === 'univer' && showUniver}
				<div class="px-4 pb-2 flex items-center justify-between">
					<div class="text-sm font-medium text-gray-900 dark:text-gray-100">
						BDS Payment Spreadsheet
					</div>
					<div class="flex items-center gap-2 text-xs text-gray-500">
						{#if univerLoaded}
							<span class="flex items-center gap-1 text-green-600 dark:text-green-400">
								<span class="w-2 h-2 bg-green-500 rounded-full"></span>
								Connected
							</span>
						{:else}
							<span class="flex items-center gap-1">
								<span class="w-2 h-2 bg-yellow-500 rounded-full animate-pulse"></span>
								Loading...
							</span>
						{/if}
					</div>
				</div>
			{:else if activeTab === 'terminal' && hasTerminal}
				<div class="px-4 pb-2">
					<div class="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">Terminal</div>
				</div>
			{:else if activeTab === 'artifact' && claudeArtifact}
				<div class="px-4 pb-2">
					<div class="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
						{claudeArtifact.title || claudeArtifact.identifier}
					</div>
				</div>
			{:else if activeTab === 'code' && artifact}
				<div class="px-4 pb-2">
					<div class="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">
						{artifact.title}
					</div>
				</div>
			{:else if activeTab === 'workflow'}
				<div class="px-4 pb-2">
					<div class="text-xs text-gray-500 dark:text-gray-400">
						Thread: {$workflowTracker.threadId?.slice(0, 8)}...
					</div>
				</div>
			{/if}
		</div>

		<!-- Content Area -->
		<div class="flex-1 overflow-auto">
			{#if activeTab === 'univer' && showUniver}
				<!-- Univer Spreadsheet iframe -->
				<div class="h-full w-full relative">
					{#if univerError}
						<div class="absolute inset-0 flex items-center justify-center bg-gray-50 dark:bg-gray-800">
							<div class="text-center p-6">
								<div class="text-4xl mb-4">⚠️</div>
								<p class="text-red-600 dark:text-red-400 mb-4">{univerError}</p>
								<button
									on:click={fetchUniverToken}
									class="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
								>
									Retry
								</button>
							</div>
						</div>
					{:else if !univerIframeUrl}
						<div class="absolute inset-0 flex items-center justify-center bg-gray-50 dark:bg-gray-800">
							<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
							<span class="ml-3 text-gray-600 dark:text-gray-400">Loading token...</span>
						</div>
					{:else}
						{#if !univerLoaded}
							<div class="absolute inset-0 flex items-center justify-center bg-gray-50 dark:bg-gray-800 z-10">
								<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
								<span class="ml-3 text-gray-600 dark:text-gray-400">Loading Univer...</span>
							</div>
						{/if}
						<iframe
							bind:this={univerIframe}
							src={univerIframeUrl}
							class="w-full h-full border-0"
							title="Univer Spreadsheet"
							sandbox="allow-scripts allow-same-origin allow-forms allow-downloads"
							on:load={handleUniverLoad}
							on:error={handleUniverError}
						></iframe>
					{/if}
				</div>

			{:else if activeTab === 'terminal' && hasTerminal}
				<!-- N9-CUSTOM: file browser + xterm drawer (see import comment above) -->
				<div class="h-full">
					<FileNav {chatId} />
				</div>

			{:else if activeTab === 'artifact' && claudeArtifact}
				<!-- Artifact Content (direct render, no wrapper) -->
				{#if $artifactViewMode === 'code'}
					<!-- Code View -->
					<pre class="m-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-lg overflow-auto text-sm font-mono
					           border border-gray-200 dark:border-gray-700 max-h-[calc(100vh-180px)]">{claudeArtifact.content}</pre>
				{:else}
					<!-- Preview View -->
					<div class="h-full">
						{#if claudeArtifact.type === 'text/html'}
							<ClaudeSandbox artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'text/mermaid'}
							<div class="p-4">
								<MermaidDiagram artifact={claudeArtifact} />
							</div>
						{:else if claudeArtifact.type === 'text/markdown'}
							<MarkdownRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'text/latex'}
							<LatexRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'text/csv'}
							<CsvRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'image/svg+xml'}
							<SvgRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'application/json'}
							<JsonRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'application/vnd.chart'}
							<ChartRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'application/vnd.react'}
							<ReactRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'application/vnd.code'}
							<CodeRenderer artifact={claudeArtifact} />
						{:else if claudeArtifact.type === 'application/vnd.svelte.dashboard'}
							<!-- Svelte dashboard - render in sandbox -->
							<ClaudeSandbox artifact={claudeArtifact} />
						{:else}
							<!-- Fallback: show as code with Claude styling -->
							<CodeRenderer artifact={claudeArtifact} />
						{/if}
					</div>
				{/if}

			{:else if activeTab === 'code' && artifact}
				<!-- Code Artifact Viewer -->
				<div class="p-4">
					{#if viewMode === 'preview' && artifact.type === 'text/html'}
						<div class="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 overflow-hidden">
							<iframe
								srcdoc={artifact.content}
								class="w-full h-96 border-0"
								sandbox="allow-scripts"
								title="HTML Preview"
							/>
						</div>
					{:else}
						<pre class="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 overflow-auto text-sm font-mono
						           border border-gray-200 dark:border-gray-700 max-h-[calc(100vh-200px)]"><code>{artifact.content}</code></pre>
					{/if}
				</div>

			{:else if activeTab === 'workflow'}
				<!-- Workflow Tracker Content -->
				<div class="p-4 space-y-4">
					{#if isLoadingWorkflow && !workflowStatus}
						<div class="flex items-center justify-center h-32">
							<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
						</div>
					{:else if workflowError}
						<div class="p-4 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-600 dark:text-red-400">
							{workflowError}
						</div>
					{:else if workflowStatus}
						<!-- Progress Bar -->
						{#if progress}
							<div class="bg-gray-100 dark:bg-gray-800 rounded-lg p-4">
								<div class="flex justify-between text-sm mb-2">
									<span class="text-gray-600 dark:text-gray-400">Progress</span>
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
									<span>✅ {progress.completed} done</span>
									<span>🔄 {progress.in_progress} running</span>
									<span>⏳ {progress.pending} pending</span>
								</div>
							</div>
						{/if}

						<!-- Workflow Steps Timeline -->
						<div class="bg-gray-50 dark:bg-gray-800/50 rounded-lg p-4">
							<h3 class="font-semibold text-gray-900 dark:text-gray-100 mb-3">
								📊 Execution Steps
							</h3>
							<div class="space-y-3">
								{#each workflowSteps as step, index}
									<div class="flex items-start gap-3" in:fly={{ y: 10, delay: index * 50 }}>
										<!-- Status indicator -->
										<div class="flex flex-col items-center">
											<div class="w-8 h-8 rounded-full flex items-center justify-center text-white text-sm
											           {statusColors[step.status] || 'bg-gray-400'}">
												{getAgentIcon(step.agent)}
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
													{step.status}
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
										No steps executed yet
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
					{:else}
						<div class="flex flex-col items-center justify-center h-64 text-gray-500 dark:text-gray-400 text-center px-4">
							<div class="text-4xl mb-3">📊</div>
							<p class="font-medium mb-2">No workflow data</p>
							<p class="text-sm">
								Workflow tracker displays when using N9/LangGraph models (VannaAI, Data Analysis, etc.)
							</p>
						</div>
					{/if}
				</div>

			{:else}
				<div class="flex items-center justify-center h-full text-gray-500 dark:text-gray-400">
					No content to display
				</div>
			{/if}
		</div>
	</div>
{/if}

<style>
	.duration-250 {
		transition-duration: 250ms;
	}
</style>
