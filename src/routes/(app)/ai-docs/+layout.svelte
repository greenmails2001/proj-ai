<script lang="ts">
	/**
	 * AI-Docs Layout
	 *
	 * Two-pane layout with:
	 * - Left: Folder tree sidebar (AIDocsSidebar)
	 * - Right: Content/preview area
	 */
	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { WEBUI_NAME, user, showSidebar as showWebUISidebar, mobile } from '$lib/stores';

	import AIDocsSidebar from '$lib/components/aidocs/AIDocsSidebar.svelte';

	const i18n = getContext('i18n');

	let loaded = false;
	let sidebarCollapsed = false;
	let sidebarComponent: AIDocsSidebar;

	// Show AI-Docs sidebar when inside a folder (not just on main page)
	$: showAIDocsSidebar = $page.params.noteCode !== undefined;

	// WebUI sidebar width (matches Sidebar.svelte's 260px)
	const WEBUI_SIDEBAR_WIDTH = 260;

	// On desktop: push content when WebUI sidebar is open
	$: contentMarginLeft = !$mobile && $showWebUISidebar ? WEBUI_SIDEBAR_WIDTH : 0;

	onMount(async () => {
		// Check permission
		if (!($user?.role === 'admin' || ($user?.permissions?.features?.notes ?? true))) {
			goto('/');
			return;
		}

		loaded = true;
	});
</script>

<svelte:head>
	<title>
		{$i18n.t('Documents')} | {$WEBUI_NAME}
	</title>
</svelte:head>

{#if loaded}
	<div
		class="w-full h-full flex transition-all duration-300"
		style="margin-left: {contentMarginLeft}px;"
	>
		<!-- AI-Docs Sidebar (folder tree) - only when inside a folder -->
		{#if showAIDocsSidebar}
			<AIDocsSidebar
				bind:this={sidebarComponent}
				collapsed={sidebarCollapsed}
				on:collapse={() => { sidebarCollapsed = true; }}
				on:expand={() => { sidebarCollapsed = false; }}
			/>
		{/if}

		<!-- Main content area -->
		<div class="flex-1 h-full overflow-hidden bg-gray-50 dark:bg-gray-900">
			<slot />
		</div>
	</div>
{/if}
