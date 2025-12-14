<script lang="ts">
	/**
	 * VannaTrainingDashboard Component
	 *
	 * Main dashboard for VannaAI training monitoring
	 * Supports 5 view modes: Dashboard, Grid, List, Kanban, Form
	 * Responsive design: Ultra-wide (>1900px), Desktop (1200-1900px), Tablet (768-1200px), Mobile (<768px)
	 */

	import { onMount, onDestroy } from 'svelte';
	import { toast } from 'svelte-sonner';
	import VannaProgressCard from './VannaProgressCard.svelte';
	import VannaProgressBar from './VannaProgressBar.svelte';
	import VannaActivityLog from './VannaActivityLog.svelte';
	import VannaTrainingControls from './VannaTrainingControls.svelte';
	import VannaStatusBadge from './VannaStatusBadge.svelte';
	import VannaTutorial from './VannaTutorial.svelte';
	import VannaDemoMode from './VannaDemoMode.svelte';
	import VannaModelSelector from './VannaModelSelector.svelte';

	// View mode type
	type ViewMode = 'dashboard' | 'grid' | 'list' | 'kanban' | 'form';

	// State
	let viewMode: ViewMode = 'dashboard';
	let jobId: string | null = null;
	let trainingStatus: any = null;
	let trainingEvents: any[] = [];
	let ws: WebSocket | null = null;
	let selectedSchema: string | null = null;
	let showTutorial: boolean = true;
	let demoMode: boolean = false;
	let selectedModel: string = 'gpt-4o-mini';
	let estimatedTokens: number = 368000; // Default for TEST schema
	let showModelSelector: boolean = false;

	// WebSocket connection
	function connectWebSocket(jobId: string) {
		const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
		const wsUrl = `${wsProtocol}//${window.location.host}/api/vanna/ws/train/${jobId}`;

		ws = new WebSocket(wsUrl);

		ws.onopen = () => {
			console.log('WebSocket connected');
		};

		ws.onmessage = (event) => {
			const message = JSON.parse(event.data);
			handleWebSocketMessage(message);
		};

		ws.onerror = (error) => {
			console.error('WebSocket error:', error);
			toast.error('Connection error - real-time updates may be delayed');
		};

		ws.onclose = () => {
			console.log('WebSocket closed');
			// Attempt reconnect after 5 seconds if training is still running
			if (trainingStatus?.status === 'running') {
				setTimeout(() => {
					if (jobId) connectWebSocket(jobId);
				}, 5000);
			}
		};
	}

	function handleWebSocketMessage(message: any) {
		switch (message.type) {
			case 'connected':
				trainingStatus = message.data;
				break;

			case 'progress':
				updateProgress(message.data);
				break;

			case 'event':
				addEvent(message.data);
				break;

			case 'complete':
				handleComplete(message.data);
				break;

			case 'error':
				handleError(message.data);
				break;

			case 'paused':
				trainingStatus.status = 'paused';
				toast.info('Training paused');
				break;

			case 'resumed':
				trainingStatus.status = 'running';
				toast.info('Training resumed');
				break;

			case 'stopped':
				trainingStatus.status = 'stopped';
				toast.warning('Training stopped');
				break;
		}
	}

	function updateProgress(data: any) {
		if (trainingStatus) {
			if (data.progress) {
				trainingStatus.progress = { ...trainingStatus.progress, ...data.progress };
			}
			if (data.current_stage) {
				trainingStatus.current_stage = data.current_stage;
			}
			if (data.schemas) {
				trainingStatus.schemas = { ...trainingStatus.schemas, ...data.schemas };
			}
		}
	}

	function addEvent(data: any) {
		trainingEvents = [data, ...trainingEvents].slice(0, 100); // Keep last 100 events
	}

	function handleComplete(data: any) {
		if (trainingStatus) {
			trainingStatus.status = 'completed';
			trainingStatus.progress.overall = 100;
			toast.success(`Training completed! ${data.items_trained} items trained`);

			// Request browser notification
			if ('Notification' in window && Notification.permission === 'granted') {
				new Notification('VannaAI Training Complete', {
					body: `${data.items_trained} items trained in ${Math.floor(data.duration_seconds / 60)} minutes`,
					icon: '/logo.png'
				});
			}
		}
	}

	function handleError(data: any) {
		if (trainingStatus) {
			trainingStatus.status = 'error';
			toast.error(`Training failed: ${data.error}`);
		}
	}

	// Fetch training status
	async function fetchTrainingStatus(jobId: string) {
		try {
			const response = await fetch(`/api/vanna/train/status/${jobId}`);
			if (response.ok) {
				trainingStatus = await response.json();
			}
		} catch (error) {
			console.error('Failed to fetch training status:', error);
		}
	}

	// Fetch training events
	async function fetchTrainingEvents(jobId: string) {
		try {
			const response = await fetch(`/api/vanna/train/events/${jobId}?limit=50`);
			if (response.ok) {
				const data = await response.json();
				trainingEvents = data.events;
			}
		} catch (error) {
			console.error('Failed to fetch training events:', error);
		}
	}

	// Start new training
	async function handleStartTraining() {
		// Show model selector before starting
		if (!showModelSelector) {
			showModelSelector = true;
			toast.info('Please select a training model first');
			return;
		}

		try {
			const response = await fetch('/api/vanna/train/start', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({
					schemas: ['TEST', 'APPFIN'],
					model: selectedModel, // Include selected model
					include_ddl: true,
					include_ragflow: true
				})
			});

			if (response.ok) {
				const data = await response.json();
				jobId = data.job_id;
				connectWebSocket(jobId);
				await fetchTrainingStatus(jobId);
				toast.success('Training started');
			} else {
				const error = await response.json();
				toast.error(`Failed to start training: ${error.detail}`);
			}
		} catch (error) {
			console.error('Error starting training:', error);
			toast.error('Failed to start training');
		}
	}

	// Pause training
	async function handlePauseTraining() {
		if (!jobId) return;
		try {
			const response = await fetch(`/api/vanna/train/pause/${jobId}`, { method: 'POST' });
			if (!response.ok) {
				toast.error('Failed to pause training');
			}
		} catch (error) {
			console.error('Error pausing training:', error);
		}
	}

	// Resume training
	async function handleResumeTraining() {
		if (!jobId) return;
		try {
			const response = await fetch(`/api/vanna/train/resume/${jobId}`, { method: 'POST' });
			if (!response.ok) {
				toast.error('Failed to resume training');
			}
		} catch (error) {
			console.error('Error resuming training:', error);
		}
	}

	// Stop training
	async function handleStopTraining() {
		if (!jobId) return;
		try {
			const response = await fetch(`/api/vanna/train/stop/${jobId}`, { method: 'POST' });
			if (!response.ok) {
				toast.error('Failed to stop training');
			}
		} catch (error) {
			console.error('Error stopping training:', error);
		}
	}

	// Request notification permission
	function requestNotificationPermission() {
		if ('Notification' in window && Notification.permission === 'default') {
			Notification.requestPermission();
		}
	}

	// Format time duration
	function formatDuration(seconds: number): string {
		const hours = Math.floor(seconds / 3600);
		const minutes = Math.floor((seconds % 3600) / 60);
		const secs = seconds % 60;

		if (hours > 0) {
			return `${hours}h ${minutes}m`;
		} else if (minutes > 0) {
			return `${minutes}m ${secs}s`;
		} else {
			return `${secs}s`;
		}
	}

	// Get schemas as array
	$: schemaList = trainingStatus?.schemas ? Object.entries(trainingStatus.schemas) : [];

	// Demo mode handlers
	function handleDemoUpdate(data: any) {
		trainingStatus = {
			job_id: 'demo_job',
			status: 'running',
			...data
		};
		trainingEvents = data.events || [];
	}

	function handleDemoComplete() {
		if (trainingStatus) {
			trainingStatus.status = 'completed';
		}
		toast.success('Demo training completed!');
	}

	function toggleDemoMode() {
		demoMode = !demoMode;
		if (!demoMode) {
			// Reset state when exiting demo
			trainingStatus = null;
			trainingEvents = [];
			jobId = null;
		}
	}

	function handleModelChange(event: CustomEvent) {
		selectedModel = event.detail.model;
		console.log('Model changed to:', selectedModel);
		toast.success(`Model selected: ${selectedModel}`);
	}

	onMount(() => {
		requestNotificationPermission();

		// Check if there's an active training job
		// (In production, this would fetch from localStorage or API)
	});

	onDestroy(() => {
		if (ws) {
			ws.close();
		}
	});
</script>

<div class="vanna-training-dashboard p-6">
	<!-- Tutorial Component -->
	<VannaTutorial {showTutorial} autoStart={true} />

	<!-- Demo Mode Component -->
	{#if demoMode}
		<VannaDemoMode onDemoUpdate={handleDemoUpdate} onDemoComplete={handleDemoComplete} />
	{/if}

	<!-- Header -->
	<div class="mb-6">
		<div class="flex items-center justify-between mb-2">
			<div class="flex items-center gap-4">
				<h1 class="text-2xl font-bold text-gray-900 dark:text-white">VannaAI Training Monitor</h1>

				<!-- Model Selector Toggle (inline with title) -->
				<label class="flex items-center gap-2 cursor-pointer" title="Select training model">
					<span class="text-sm font-medium text-gray-700 dark:text-gray-300">🤖 Select Model</span>
					<div class="relative">
						<input
							type="checkbox"
							bind:checked={showModelSelector}
							class="sr-only peer"
						/>
						<div class="w-11 h-6 bg-gray-200 dark:bg-gray-700 rounded-full peer peer-checked:bg-blue-600 transition-colors"></div>
						<div class="absolute left-1 top-1 w-4 h-4 bg-white rounded-full transition-transform peer-checked:translate-x-5"></div>
					</div>
					{#if showModelSelector}
						<span class="text-xs text-blue-600 dark:text-blue-400 font-semibold">({selectedModel})</span>
					{/if}
				</label>
			</div>

			<div class="flex gap-2">
				<button
					on:click={toggleDemoMode}
					class="px-4 py-2 rounded-lg font-medium transition-colors {demoMode
						? 'bg-yellow-600 text-white hover:bg-yellow-700'
						: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
					title="Toggle demo mode to see simulated training"
				>
					{demoMode ? '📺 Exit Demo' : '🎬 Try Demo'}
				</button>
			</div>
		</div>
		<p class="text-gray-600 dark:text-gray-400">
			Track training progress and monitor SQL generation model updates
		</p>
		{#if demoMode}
			<div class="mt-2 text-sm text-yellow-600 dark:text-yellow-400">
				💡 Demo mode shows simulated training. Click "Exit Demo" to use real training.
			</div>
		{/if}
	</div>

	<!-- Model Selector (collapsible) -->
	{#if showModelSelector}
		<div class="mb-6 animate-slideDown">
			<VannaModelSelector
				{selectedModel}
				{estimatedTokens}
				schemaCount={2}
				on:modelChange={handleModelChange}
			/>
		</div>
	{/if}

	<!-- View Mode Selector -->
	<div class="mb-6 flex flex-wrap gap-2">
		<button
			on:click={() => (viewMode = 'dashboard')}
			class="px-4 py-2 rounded-lg font-medium transition-colors {viewMode === 'dashboard'
				? 'bg-blue-600 text-white'
				: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
		>
			Dashboard
		</button>
		<button
			on:click={() => (viewMode = 'grid')}
			class="px-4 py-2 rounded-lg font-medium transition-colors {viewMode === 'grid'
				? 'bg-blue-600 text-white'
				: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
		>
			Grid
		</button>
		<button
			on:click={() => (viewMode = 'list')}
			class="px-4 py-2 rounded-lg font-medium transition-colors {viewMode === 'list'
				? 'bg-blue-600 text-white'
				: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
		>
			List
		</button>
		<button
			on:click={() => (viewMode = 'kanban')}
			class="px-4 py-2 rounded-lg font-medium transition-colors {viewMode === 'kanban'
				? 'bg-blue-600 text-white'
				: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
		>
			Kanban
		</button>
		<button
			on:click={() => (viewMode = 'form')}
			class="px-4 py-2 rounded-lg font-medium transition-colors {viewMode === 'form'
				? 'bg-blue-600 text-white'
				: 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'}"
			disabled={!selectedSchema}
		>
			Details
		</button>
	</div>

	<!-- Dashboard View -->
	{#if viewMode === 'dashboard'}
		<div class="dashboard-view space-y-6">
			<!-- Summary Cards - Responsive grid -->
			<div class="summary-cards-grid">
				<VannaProgressCard
					title="DDL Tables"
					value={trainingStatus?.progress?.ddl_count || 0}
					total={trainingStatus?.progress?.ddl_total || 0}
					progress={trainingStatus?.progress?.ddl || 0}
					icon="📊"
					status={trainingStatus?.progress?.ddl > 0 ? 'info' : 'info'}
				/>
				<VannaProgressCard
					title="SQL Examples"
					value={trainingStatus?.progress?.sql_count || 0}
					total={trainingStatus?.progress?.sql_total || 0}
					progress={trainingStatus?.progress?.sql || 0}
					icon="📝"
					status={trainingStatus?.progress?.sql > 0 ? 'info' : 'info'}
				/>
				<VannaProgressCard
					title="Total Items"
					value={trainingStatus?.progress?.total_count || 0}
					total={trainingStatus?.progress?.total || 0}
					progress={trainingStatus?.progress?.overall || 0}
					icon="✅"
					status={trainingStatus?.progress?.overall === 100 ? 'success' : 'info'}
				/>
			</div>

			<!-- Current Stage -->
			{#if trainingStatus}
				<div class="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 border border-gray-200 dark:border-gray-700">
					<h3 class="text-lg font-semibold text-gray-900 dark:text-white mb-4">
						Current Stage: {trainingStatus.current_stage || 'Idle'}
					</h3>
					<VannaProgressBar
						progress={trainingStatus.progress?.overall || 0}
						showPercentage={true}
						animated={trainingStatus.status === 'running'}
						status={trainingStatus.status === 'error' ? 'error' : 'info'}
					/>

					{#if trainingStatus.eta_seconds}
						<p class="mt-2 text-sm text-gray-600 dark:text-gray-400">
							Estimated time remaining: {formatDuration(trainingStatus.eta_seconds)}
						</p>
					{/if}
				</div>
			{/if}

			<!-- Activity Log -->
			<VannaActivityLog events={trainingEvents} maxEvents={10} autoScroll={true} />

			<!-- Controls -->
			<VannaTrainingControls
				{jobId}
				status={trainingStatus?.status || 'idle'}
				on:start={handleStartTraining}
				on:pause={handlePauseTraining}
				on:resume={handleResumeTraining}
				on:stop={handleStopTraining}
			/>
		</div>
	{/if}

	<!-- Grid View -->
	{#if viewMode === 'grid'}
		<div class="grid-view">
			<div class="schema-grid">
				{#each schemaList as [schemaName, schemaData]}
					<div
						class="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 border border-gray-200 dark:border-gray-700 hover:shadow-lg transition-shadow cursor-pointer"
						on:click={() => {
							selectedSchema = schemaName;
							viewMode = 'form';
						}}
					>
						<div class="flex items-center justify-between mb-4">
							<h3 class="text-lg font-semibold text-gray-900 dark:text-white">{schemaName}</h3>
							<VannaStatusBadge status={schemaData.status} />
						</div>

						<div class="space-y-4">
							<div>
								<div class="flex justify-between text-sm mb-1">
									<span class="text-gray-600 dark:text-gray-400">DDL Tables</span>
									<span class="text-gray-900 dark:text-white font-medium">
										{schemaData.ddl_tables}/{schemaData.ddl_total}
									</span>
								</div>
								<VannaProgressBar
									progress={(schemaData.ddl_tables / schemaData.ddl_total) * 100 || 0}
									showPercentage={false}
									status="info"
								/>
							</div>

							<div>
								<div class="flex justify-between text-sm mb-1">
									<span class="text-gray-600 dark:text-gray-400">SQL Examples</span>
									<span class="text-gray-900 dark:text-white font-medium">
										{schemaData.sql_examples}/{schemaData.sql_total}
									</span>
								</div>
								<VannaProgressBar
									progress={(schemaData.sql_examples / schemaData.sql_total) * 100 || 0}
									showPercentage={false}
									status="info"
								/>
							</div>
						</div>

						{#if schemaData.eta_seconds}
							<p class="mt-4 text-xs text-gray-500 dark:text-gray-400">
								ETA: {formatDuration(schemaData.eta_seconds)}
							</p>
						{/if}
					</div>
				{/each}
			</div>
		</div>
	{/if}

	<!-- List View -->
	{#if viewMode === 'list'}
		<div class="list-view">
			<div class="bg-white dark:bg-gray-800 rounded-lg shadow-md overflow-hidden">
				<table class="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
					<thead class="bg-gray-50 dark:bg-gray-900">
						<tr>
							<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
								Time
							</th>
							<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
								Stage
							</th>
							<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
								Schema
							</th>
							<th class="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
								Event
							</th>
						</tr>
					</thead>
					<tbody class="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
						{#each trainingEvents as event}
							<tr class="hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
								<td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400 font-mono">
									{new Date(event.timestamp).toLocaleTimeString()}
								</td>
								<td class="px-6 py-4 whitespace-nowrap">
									<VannaStatusBadge status={event.stage} />
								</td>
								<td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-white">
									{event.schema || '-'}
								</td>
								<td class="px-6 py-4 text-sm text-gray-700 dark:text-gray-300">
									{event.message}
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		</div>
	{/if}

	<!-- Kanban View -->
	{#if viewMode === 'kanban'}
		<div class="kanban-view">
			<div class="kanban-board">
				{#each ['preparing', 'ddl', 'sql', 'complete'] as stage}
					<div class="kanban-column">
						<div class="kanban-header">
							<h3 class="text-sm font-semibold text-gray-700 dark:text-gray-300 uppercase">
								{stage}
							</h3>
							<span class="text-xs text-gray-500 dark:text-gray-400">
								{schemaList.filter(([_, data]) => data.status === stage).length}
							</span>
						</div>
						<div class="kanban-cards space-y-2">
							{#each schemaList.filter(([_, data]) => data.status === stage) as [schemaName, schemaData]}
								<div class="kanban-card">
									<div class="flex items-center justify-between mb-2">
										<span class="font-medium text-gray-900 dark:text-white">{schemaName}</span>
										<VannaStatusBadge status={schemaData.status} />
									</div>
									<VannaProgressBar
										progress={schemaData.progress}
										showPercentage={true}
										status="info"
									/>
								</div>
							{/each}
						</div>
					</div>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Form View (Details) -->
	{#if viewMode === 'form' && selectedSchema && trainingStatus?.schemas[selectedSchema]}
		{@const schema = trainingStatus.schemas[selectedSchema]}
		<div class="form-view">
			<div class="bg-white dark:bg-gray-800 rounded-lg shadow-md p-6 border border-gray-200 dark:border-gray-700">
				<div class="flex items-center justify-between mb-6">
					<h2 class="text-2xl font-bold text-gray-900 dark:text-white">
						Schema: {selectedSchema}
					</h2>
					<VannaStatusBadge status={schema.status} />
				</div>

				<div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
					<div>
						<h3 class="text-sm font-semibold text-gray-600 dark:text-gray-400 mb-2">DDL Extraction</h3>
						<VannaProgressBar
							label="Progress"
							progress={(schema.ddl_tables / schema.ddl_total) * 100 || 0}
							showPercentage={true}
							status="info"
						/>
						<p class="mt-2 text-sm text-gray-600 dark:text-gray-400">
							Tables: {schema.ddl_tables}/{schema.ddl_total}
						</p>
					</div>

					<div>
						<h3 class="text-sm font-semibold text-gray-600 dark:text-gray-400 mb-2">SQL Training</h3>
						<VannaProgressBar
							label="Progress"
							progress={(schema.sql_examples / schema.sql_total) * 100 || 0}
							showPercentage={true}
							status="info"
						/>
						<p class="mt-2 text-sm text-gray-600 dark:text-gray-400">
							Examples: {schema.sql_examples}/{schema.sql_total}
						</p>
					</div>
				</div>

				{#if schema.error_message}
					<div class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 mb-6">
						<h4 class="text-sm font-semibold text-red-800 dark:text-red-300 mb-2">Error</h4>
						<p class="text-sm text-red-700 dark:text-red-400">{schema.error_message}</p>
					</div>
				{/if}

				<div class="flex gap-3">
					<button
						on:click={() => (viewMode = 'grid')}
						class="px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white font-medium rounded-lg transition-colors"
					>
						Back to Grid
					</button>
				</div>
			</div>
		</div>
	{/if}
</div>

<style>
	/* Responsive grid for summary cards */
	.summary-cards-grid {
		display: grid;
		gap: 1.5rem;
		grid-template-columns: repeat(3, 1fr);
	}

	/* Ultra-wide desktop (>1900px) - 5 columns */
	@media (min-width: 1900px) {
		.summary-cards-grid {
			grid-template-columns: repeat(5, 1fr);
		}

		.schema-grid {
			grid-template-columns: repeat(5, 1fr);
		}
	}

	/* Desktop (1200px - 1900px) - 3 columns */
	@media (min-width: 1200px) and (max-width: 1899px) {
		.summary-cards-grid {
			grid-template-columns: repeat(3, 1fr);
		}

		.schema-grid {
			grid-template-columns: repeat(3, 1fr);
		}
	}

	/* Tablet (768px - 1200px) - 2 columns */
	@media (min-width: 768px) and (max-width: 1199px) {
		.summary-cards-grid {
			grid-template-columns: repeat(2, 1fr);
		}

		.schema-grid {
			grid-template-columns: repeat(2, 1fr);
		}
	}

	/* Mobile (<768px) - 1 column */
	@media (max-width: 767px) {
		.summary-cards-grid {
			grid-template-columns: 1fr;
		}

		.schema-grid {
			grid-template-columns: 1fr;
		}
	}

	/* Schema grid */
	.schema-grid {
		display: grid;
		gap: 1.5rem;
	}

	/* Kanban board */
	.kanban-board {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 1rem;
		overflow-x: auto;
	}

	@media (max-width: 1199px) {
		.kanban-board {
			grid-template-columns: repeat(2, 1fr);
		}
	}

	@media (max-width: 767px) {
		.kanban-board {
			grid-template-columns: 1fr;
		}
	}

	.kanban-column {
		background: white;
		border: 1px solid #e5e7eb;
		border-radius: 0.5rem;
		padding: 1rem;
		min-height: 300px;
	}

	:global(.dark) .kanban-column {
		background: #1f2937;
		border-color: #374151;
	}

	.kanban-header {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 1rem;
		padding-bottom: 0.5rem;
		border-bottom: 2px solid #e5e7eb;
	}

	:global(.dark) .kanban-header {
		border-bottom-color: #374151;
	}

	.kanban-card {
		background: #f9fafb;
		border: 1px solid #e5e7eb;
		border-radius: 0.375rem;
		padding: 0.75rem;
	}

	:global(.dark) .kanban-card {
		background: #111827;
		border-color: #374151;
	}

	/* Slide down animation for model selector */
	.animate-slideDown {
		animation: slideDown 0.3s ease-out;
	}

	@keyframes slideDown {
		from {
			opacity: 0;
			transform: translateY(-20px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}
</style>
