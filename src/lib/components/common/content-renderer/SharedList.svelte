<script lang="ts">
	/**
	 * SharedList - Unified List Renderer
	 *
	 * Used by both Trilium Notebook and Chat Messages
	 * Features: Ordered, unordered, task lists with checkbox toggle
	 *
	 * @version 1.0.0
	 */
	import { createEventDispatcher } from 'svelte';
	import type { ListConfig, TaskItem, RenderContext } from './types';

	export let items: string[] = [];
	export let html: string = '';
	export let config: ListConfig = {};
	export let context: RenderContext = { mode: 'chat', theme: 'light', editable: false };

	const dispatch = createEventDispatcher();

	// Default config
	const defaultConfig: ListConfig = {
		ordered: false,
		startNumber: 1,
		taskList: false,
		nested: false
	};

	$: mergedConfig = { ...defaultConfig, ...config };

	// Parse task items from text
	function parseTaskItem(text: string): TaskItem | null {
		const match = text.match(/^\s*\[([ xX])\]\s*(.*)$/);
		if (match) {
			return {
				checked: match[1].toLowerCase() === 'x',
				text: match[2],
				id: `task-${Math.random().toString(36).substr(2, 9)}`
			};
		}
		return null;
	}

	// Parse items as task list if applicable
	$: parsedItems = mergedConfig.taskList
		? items.map((item) => {
				const task = parseTaskItem(item);
				return task || { text: item, checked: false, id: `item-${Math.random().toString(36).substr(2, 9)}` };
			})
		: items.map((item) => ({ text: item, checked: false, id: `item-${Math.random().toString(36).substr(2, 9)}` }));

	function handleTaskToggle(task: TaskItem) {
		if (!context.editable) return;

		const newChecked = !task.checked;
		dispatch('taskToggle', { id: task.id, checked: newChecked, text: task.text });

		if (context.onTaskToggle) {
			context.onTaskToggle(task.id || '', newChecked);
		}
	}
</script>

{#if html}
	<!-- Render from HTML directly -->
	<div
		class="shared-list-wrapper"
		class:dark-theme={context.theme === 'dark'}
	>
		{@html html}
	</div>
{:else if mergedConfig.taskList}
	<!-- Task list -->
	<ul
		class="shared-task-list"
		class:dark-theme={context.theme === 'dark'}
	>
		{#each parsedItems as task (task.id)}
			<li class="task-item" class:completed={task.checked}>
				<label class="task-label">
					<input
						type="checkbox"
						checked={task.checked}
						disabled={!context.editable}
						on:change={() => handleTaskToggle(task)}
						class="task-checkbox"
					/>
					<span class="task-text" class:strikethrough={task.checked}>
						{task.text}
					</span>
				</label>
			</li>
		{/each}
	</ul>
{:else if mergedConfig.ordered}
	<!-- Ordered list -->
	<ol
		class="shared-list ordered"
		class:dark-theme={context.theme === 'dark'}
		start={mergedConfig.startNumber}
	>
		{#each items as item, i}
			<li class="list-item">{item}</li>
		{/each}
	</ol>
{:else}
	<!-- Unordered list -->
	<ul
		class="shared-list unordered"
		class:dark-theme={context.theme === 'dark'}
	>
		{#each items as item, i}
			<li class="list-item">{item}</li>
		{/each}
	</ul>
{/if}

<style>
	/* Common list styles */
	.shared-list,
	.shared-task-list {
		margin: 0.75rem 0;
		padding-left: 1.5rem;
	}

	.shared-list.ordered {
		list-style-type: decimal;
	}

	.shared-list.unordered {
		list-style-type: disc;
	}

	.list-item {
		margin: 0.25rem 0;
		padding-left: 0.25rem;
		line-height: 1.6;
		color: var(--color-text-primary, #111827);
	}

	/* Nested list support */
	.shared-list :global(ul),
	.shared-list :global(ol) {
		margin: 0.25rem 0;
	}

	.shared-list :global(ul) {
		list-style-type: circle;
	}

	.shared-list :global(ul ul) {
		list-style-type: square;
	}

	.shared-list :global(ol) {
		list-style-type: lower-alpha;
	}

	.shared-list :global(ol ol) {
		list-style-type: lower-roman;
	}

	/* Task list styles */
	.shared-task-list {
		list-style: none;
		padding-left: 0;
	}

	.task-item {
		display: flex;
		align-items: flex-start;
		margin: 0.375rem 0;
	}

	.task-label {
		display: flex;
		align-items: flex-start;
		gap: 0.5rem;
		cursor: pointer;
		width: 100%;
	}

	.task-checkbox {
		width: 1rem;
		height: 1rem;
		margin-top: 0.2rem;
		cursor: pointer;
		accent-color: var(--color-primary, #3b82f6);
		flex-shrink: 0;
	}

	.task-checkbox:disabled {
		cursor: default;
		opacity: 0.7;
	}

	.task-text {
		flex: 1;
		line-height: 1.5;
		color: var(--color-text-primary, #111827);
	}

	.task-text.strikethrough {
		text-decoration: line-through;
		color: var(--color-text-muted, #9ca3af);
	}

	.task-item.completed {
		opacity: 0.75;
	}

	/* HTML wrapper styles */
	.shared-list-wrapper :global(ul),
	.shared-list-wrapper :global(ol) {
		margin: 0.75rem 0;
		padding-left: 1.5rem;
	}

	.shared-list-wrapper :global(ul) {
		list-style-type: disc;
	}

	.shared-list-wrapper :global(ol) {
		list-style-type: decimal;
	}

	.shared-list-wrapper :global(li) {
		margin: 0.25rem 0;
		line-height: 1.6;
	}

	/* Task list checkbox in HTML mode */
	.shared-list-wrapper :global(input[type="checkbox"]) {
		width: 1rem;
		height: 1rem;
		margin-right: 0.5rem;
		accent-color: var(--color-primary, #3b82f6);
	}

	/* Dark theme */
	.dark-theme .list-item,
	.dark-theme .task-text {
		color: var(--color-text-primary-dark, #f9fafb);
	}

	.dark-theme .task-text.strikethrough {
		color: var(--color-text-muted-dark, #6b7280);
	}

	.dark-theme .task-checkbox {
		accent-color: var(--color-primary-dark, #60a5fa);
	}
</style>
