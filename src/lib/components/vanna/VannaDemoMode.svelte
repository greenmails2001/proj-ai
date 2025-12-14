<script lang="ts">
	/**
	 * VannaDemoMode Component
	 *
	 * Simulates VannaAI training process for demonstration purposes
	 * Shows realistic progress updates without actual training
	 */

	import { onMount, onDestroy } from 'svelte';
	import { writable } from 'svelte/store';

	export let onDemoUpdate: (data: any) => void;
	export let onDemoComplete: () => void;

	let demoInterval: any = null;
	let currentProgress = 0;
	let currentSchema = 'TEST';
	let currentStage: 'ddl' | 'sql' | 'validation' = 'ddl';

	// Demo schemas
	const schemas = ['TEST', 'APPFIN', 'APPHR'];
	const stages = ['ddl', 'sql', 'validation'] as const;

	// Demo events
	const demoEvents = {
		ddl: [
			{ table: 'EMPLOYEES', rows: 245, time: 2000 },
			{ table: 'DEPARTMENTS', rows: 25, time: 1500 },
			{ table: 'PROJECTS', rows: 156, time: 1800 },
			{ table: 'TASKS', rows: 892, time: 2500 },
			{ table: 'TIMESHEETS', rows: 3421, time: 3000 },
			{ table: 'EXPENSES', rows: 1245, time: 2200 }
		],
		sql: [
			{ type: 'SELECT', count: 45, time: 1500 },
			{ type: 'JOIN', count: 32, time: 2000 },
			{ type: 'GROUP BY', count: 18, time: 1800 },
			{ type: 'SUBQUERY', count: 12, time: 2500 },
			{ type: 'WINDOW FUNCTION', count: 8, time: 2200 }
		],
		validation: [
			{ test: 'Schema validation', time: 1000 },
			{ test: 'Query execution', time: 1500 },
			{ test: 'Result accuracy', time: 1200 },
			{ test: 'Performance test', time: 1800 }
		]
	};

	let schemaProgress: Record<string, any> = {};
	let eventLog: any[] = [];

	function startDemo() {
		currentProgress = 0;
		currentSchema = schemas[0];
		currentStage = 'ddl';
		eventLog = [];

		// Initialize schema progress
		schemas.forEach((schema) => {
			schemaProgress[schema] = {
				schema,
				status: schema === 'TEST' ? 'ddl' : 'queued',
				progress: 0,
				ddl_tables: 0,
				ddl_total: 6,
				sql_examples: 0,
				sql_total: 115,
				eta_seconds: null
			};
		});

		// Add initial event
		addEvent({
			timestamp: new Date().toISOString(),
			stage: 'init',
			schema: null,
			level: 'info',
			message: 'Started demo training for schemas: TEST, APPFIN, APPHR'
		});

		// Start demo progression
		runDemoStage();
	}

	function runDemoStage() {
		const schemaIndex = schemas.indexOf(currentSchema);
		const stageIndex = stages.indexOf(currentStage);

		if (schemaIndex === -1 || stageIndex === -1) {
			completeDemo();
			return;
		}

		// Update schema status
		schemaProgress[currentSchema].status = currentStage;

		// Run events for current stage
		const events = demoEvents[currentStage];
		let eventIndex = 0;

		demoInterval = setInterval(() => {
			if (eventIndex >= events.length) {
				// Move to next stage
				clearInterval(demoInterval);

				if (currentStage === 'ddl') {
					currentStage = 'sql';
					runDemoStage();
				} else if (currentStage === 'sql') {
					currentStage = 'validation';
					runDemoStage();
				} else {
					// Move to next schema
					schemaProgress[currentSchema].status = 'complete';
					schemaProgress[currentSchema].progress = 100;

					const nextSchemaIndex = schemaIndex + 1;
					if (nextSchemaIndex < schemas.length) {
						currentSchema = schemas[nextSchemaIndex];
						currentStage = 'ddl';
						runDemoStage();
					} else {
						completeDemo();
					}
				}
				return;
			}

			const event = events[eventIndex];

			// Update progress
			if (currentStage === 'ddl') {
				schemaProgress[currentSchema].ddl_tables = eventIndex + 1;
				schemaProgress[currentSchema].progress = Math.round(
					((eventIndex + 1) / events.length) * 33
				);

				addEvent({
					timestamp: new Date().toISOString(),
					stage: 'ddl',
					schema: currentSchema,
					level: 'success',
					message: `✅ DDL extracted: ${event.table} (${event.rows} rows)`
				});
			} else if (currentStage === 'sql') {
				schemaProgress[currentSchema].sql_examples += event.count;
				schemaProgress[currentSchema].progress = Math.round(33 + ((eventIndex + 1) / events.length) * 34);

				addEvent({
					timestamp: new Date().toISOString(),
					stage: 'sql',
					schema: currentSchema,
					level: 'info',
					message: `🔄 Training ${event.type} queries (${event.count} examples)`
				});
			} else if (currentStage === 'validation') {
				schemaProgress[currentSchema].progress = Math.round(67 + ((eventIndex + 1) / events.length) * 33);

				addEvent({
					timestamp: new Date().toISOString(),
					stage: 'validation',
					schema: currentSchema,
					level: 'success',
					message: `✓ ${event.test} passed`
				});
			}

			// Calculate overall progress
			currentProgress = Math.round(
				(schemas.reduce((sum, s) => sum + schemaProgress[s].progress, 0) / (schemas.length * 100)) * 100
			);

			// Send update callback
			sendUpdate();

			eventIndex++;
		}, events[eventIndex]?.time || 2000);
	}

	function addEvent(event: any) {
		eventLog = [event, ...eventLog].slice(0, 100);
	}

	function sendUpdate() {
		onDemoUpdate({
			progress: {
				overall: currentProgress,
				ddl: schemaProgress[currentSchema]?.progress || 0,
				sql: schemaProgress[currentSchema]?.progress || 0,
				ddl_count: Object.values(schemaProgress).reduce((sum: number, s: any) => sum + s.ddl_tables, 0),
				ddl_total: schemas.length * 6,
				sql_count: Object.values(schemaProgress).reduce((sum: number, s: any) => sum + s.sql_examples, 0),
				sql_total: schemas.length * 115,
				total_count: Object.values(schemaProgress).reduce(
					(sum: number, s: any) => sum + s.ddl_tables + s.sql_examples,
					0
				),
				total: schemas.length * 121
			},
			current_stage: `${currentStage.toUpperCase()} - ${currentSchema}`,
			schemas: schemaProgress,
			events: eventLog
		});
	}

	function completeDemo() {
		if (demoInterval) {
			clearInterval(demoInterval);
		}

		addEvent({
			timestamp: new Date().toISOString(),
			stage: 'complete',
			schema: null,
			level: 'success',
			message: '🎉 Demo training completed! Total: 363 items trained with 98.5% success rate'
		});

		sendUpdate();
		onDemoComplete();
	}

	onMount(() => {
		startDemo();
	});

	onDestroy(() => {
		if (demoInterval) {
			clearInterval(demoInterval);
		}
	});
</script>

<div class="demo-mode-indicator">
	<div
		class="fixed top-4 right-4 z-50 bg-yellow-100 dark:bg-yellow-900 border-2 border-yellow-500 rounded-lg px-4 py-2 shadow-lg"
	>
		<div class="flex items-center gap-2">
			<svg class="animate-pulse w-5 h-5 text-yellow-600 dark:text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
				<path
					fill-rule="evenodd"
					d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
					clip-rule="evenodd"
				/>
			</svg>
			<span class="font-semibold text-yellow-800 dark:text-yellow-200">DEMO MODE</span>
			<span class="text-xs text-yellow-700 dark:text-yellow-300">(Simulated training)</span>
		</div>
	</div>
</div>

<style>
	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.5;
		}
	}

	.animate-pulse {
		animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
	}
</style>
