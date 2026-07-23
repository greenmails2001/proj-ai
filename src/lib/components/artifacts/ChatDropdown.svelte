<script lang="ts">
	/**
	 * ChatDropdown.svelte
	 *
	 * Session action dropdown for artifact timeline
	 * Actions: Star, Rename, Delete, Add to Project
	 *
	 * Usage:
	 * <ChatDropdown sessionId="chat_abc123" on:action={(e) => handleAction(e.detail)} />
	 */

	import { createEventDispatcher } from 'svelte';
	import { fade, slide } from 'svelte/transition';
	import { quintOut } from 'svelte/easing';

	const dispatch = createEventDispatcher();

	export let sessionId: string;
	export let sessionName: string = '';
	export let isStarred: boolean = false;

	let showDropdown = false;
	let dropdownElement: HTMLDivElement;

	// Toggle dropdown visibility
	function toggleDropdown() {
		showDropdown = !showDropdown;
	}

	// Close dropdown when clicking outside
	function handleClickOutside(event: MouseEvent) {
		if (dropdownElement && !dropdownElement.contains(event.target as Node)) {
			showDropdown = false;
		}
	}

	// Action handlers
	function handleStar() {
		dispatch('action', {
			type: 'star',
			sessionId,
			value: !isStarred
		});
		showDropdown = false;
	}

	function handleRename() {
		const newName = prompt('Enter new name for this session:', sessionName);
		if (newName && newName.trim() !== '') {
			dispatch('action', {
				type: 'rename',
				sessionId,
				value: newName.trim()
			});
		}
		showDropdown = false;
	}

	function handleDelete() {
		const confirmed = confirm(
			`Are you sure you want to delete this session and all its artifacts?\n\nThis action cannot be undone.`
		);
		if (confirmed) {
			dispatch('action', {
				type: 'delete',
				sessionId
			});
		}
		showDropdown = false;
	}

	function handleAddToProject() {
		// TODO: Implement project management integration
		// For now, just dispatch event
		dispatch('action', {
			type: 'addToProject',
			sessionId
		});
		showDropdown = false;
	}
</script>

<svelte:window on:click={handleClickOutside} />

<!-- Dropdown Container -->
<div bind:this={dropdownElement} class="dropdown-container">
	<!-- Dropdown Button -->
	<button
		on:click|stopPropagation={toggleDropdown}
		class="dropdown-button"
		class:active={showDropdown}
		title="Session actions"
	>
		<!-- Three dots icon -->
		<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
			<circle cx="12" cy="5" r="1.5" stroke-width="2" />
			<circle cx="12" cy="12" r="1.5" stroke-width="2" />
			<circle cx="12" cy="19" r="1.5" stroke-width="2" />
		</svg>
	</button>

	<!-- Dropdown Menu -->
	{#if showDropdown}
		<div
			class="dropdown-menu"
			transition:slide={{ duration: 200, easing: quintOut }}
			on:click|stopPropagation
		>
			<!-- Star/Unstar -->
			<button on:click={handleStar} class="menu-item">
				<span class="icon">
					{#if isStarred}
						⭐
					{:else}
						☆
					{/if}
				</span>
				<span class="label">
					{isStarred ? 'Unstar' : 'Star'}
				</span>
			</button>

			<!-- Rename -->
			<button on:click={handleRename} class="menu-item">
				<span class="icon">✏️</span>
				<span class="label">Rename</span>
			</button>

			<!-- Separator -->
			<div class="separator"></div>

			<!-- Add to Project -->
			<button on:click={handleAddToProject} class="menu-item">
				<span class="icon">📁</span>
				<span class="label">Add to Project</span>
			</button>

			<!-- Separator -->
			<div class="separator"></div>

			<!-- Delete -->
			<button on:click={handleDelete} class="menu-item menu-item-danger">
				<span class="icon">🗑️</span>
				<span class="label">Delete</span>
			</button>
		</div>
	{/if}
</div>

<style>
	.dropdown-container {
		position: relative;
		display: inline-block;
	}

	.dropdown-button {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 28px;
		height: 28px;
		padding: 0;
		border: none;
		background: transparent;
		border-radius: 6px;
		cursor: pointer;
		color: var(--color-text-tertiary, #71717a);
		transition: all 0.2s ease;
	}

	.dropdown-button:hover {
		background: var(--color-bg-secondary, #f4f4f5);
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .dropdown-button:hover {
		background: var(--color-bg-secondary, #f8f7f5);
		color: var(--color-text-primary, #1a1818);
	}

	.dropdown-button.active {
		background: var(--color-bg-secondary, #f4f4f5);
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .dropdown-button.active {
		background: var(--color-bg-secondary, #f8f7f5);
		color: var(--color-text-primary, #1a1818);
	}

	.dropdown-menu {
		position: absolute;
		top: 100%;
		right: 0;
		margin-top: 4px;
		min-width: 200px;
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 8px;
		box-shadow:
			0 4px 6px -1px rgba(0, 0, 0, 0.1),
			0 2px 4px -1px rgba(0, 0, 0, 0.06);
		z-index: 1000;
		overflow: hidden;
	}

	.theme-claude .dropdown-menu {
		background: var(--color-bg-primary, #ffffff);
		border-color: var(--color-border-light, #e5e1da);
		box-shadow:
			0 4px 6px -1px rgba(26, 24, 24, 0.1),
			0 2px 4px -1px rgba(26, 24, 24, 0.06);
	}

	.menu-item {
		display: flex;
		align-items: center;
		gap: 12px;
		width: 100%;
		padding: 10px 16px;
		border: none;
		background: transparent;
		text-align: left;
		cursor: pointer;
		font-size: 0.875rem;
		color: var(--color-text-primary, #18181b);
		transition: background 0.15s ease;
	}

	.menu-item:hover {
		background: var(--color-bg-secondary, #f4f4f5);
	}

	.theme-claude .menu-item {
		color: var(--color-text-primary, #1a1818);
	}

	.theme-claude .menu-item:hover {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.menu-item-danger {
		color: var(--color-error, #ef4444);
	}

	.menu-item-danger:hover {
		background: rgba(239, 68, 68, 0.1);
	}

	.menu-item .icon {
		font-size: 1.125rem;
		line-height: 1;
	}

	.menu-item .label {
		flex: 1;
		font-weight: 500;
	}

	.separator {
		height: 1px;
		background: var(--color-border-light, #e4e4e7);
		margin: 4px 0;
	}

	.theme-claude .separator {
		background: var(--color-border-light, #e5e1da);
	}

	/* Dark mode support */
	:global(.dark) .dropdown-button:hover {
		background: var(--color-bg-secondary-dark, #27272a);
	}

	:global(.dark) .dropdown-menu {
		background: var(--color-bg-primary-dark, #18181b);
		border-color: var(--color-border-light-dark, #3f3f46);
	}

	:global(.dark) .menu-item {
		color: var(--color-text-primary-dark, #fafafa);
	}

	:global(.dark) .menu-item:hover {
		background: var(--color-bg-secondary-dark, #27272a);
	}

	:global(.dark) .separator {
		background: var(--color-border-light-dark, #3f3f46);
	}
</style>
