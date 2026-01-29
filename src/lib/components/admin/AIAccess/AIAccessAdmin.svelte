<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { toast } from 'svelte-sonner';

	import ToolsManager from './ToolsManager.svelte';
	import UseCasesManager from './UseCasesManager.svelte';
	import RolesManager from './RolesManager.svelte';
	import AccessControlManager from './AccessControlManager.svelte';
	import AuditLogViewer from './AuditLogViewer.svelte';

	const i18n = getContext('i18n');

	let selectedTab = 'tools';

	$: {
		const pathParts = $page.url.pathname.split('/');
		const tabFromPath = pathParts[pathParts.length - 1];
		selectedTab = ['tools', 'usecases', 'roles', 'access', 'audit'].includes(tabFromPath)
			? tabFromPath
			: 'tools';
	}

	$: if (selectedTab) {
		scrollToTab(selectedTab);
	}

	const scrollToTab = (tabId: string) => {
		const tabElement = document.getElementById(tabId);
		if (tabElement) {
			tabElement.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'start' });
		}
	};

	onMount(() => {
		const containerElement = document.getElementById('ai-access-tabs-container');
		if (containerElement) {
			containerElement.addEventListener('wheel', function (event) {
				if (event.deltaY !== 0) {
					containerElement.scrollLeft += event.deltaY;
				}
			});
		}
		scrollToTab(selectedTab);
	});
</script>

<div class="flex flex-col lg:flex-row w-full h-full pb-2 lg:space-x-4">
	<div
		id="ai-access-tabs-container"
		class="tabs mx-[16px] lg:mx-0 lg:px-[16px] flex flex-row overflow-x-auto gap-2.5 max-w-full lg:gap-1 lg:flex-col lg:flex-none lg:w-50 dark:text-gray-200 text-sm font-medium text-left scrollbar-none"
	>
		<!-- Tools Tab -->
		<button
			id="tools"
			class="px-0.5 py-1 min-w-fit rounded-lg flex-1 lg:flex-none flex text-right transition {selectedTab === 'tools' ? 'bg-gray-200 dark:bg-gray-800 text-gray-900 dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-900'}"
			on:click={() => goto('/admin/aiaccess/tools')}
		>
			<div class="self-center mr-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M4.5 2A2.5 2.5 0 0 0 2 4.5v2A2.5 2.5 0 0 0 4.5 9h2A2.5 2.5 0 0 0 9 6.5v-2A2.5 2.5 0 0 0 6.5 2h-2Zm0 7A2.5 2.5 0 0 0 2 11.5v2A2.5 2.5 0 0 0 4.5 16h2A2.5 2.5 0 0 0 9 13.5v-2A2.5 2.5 0 0 0 6.5 9h-2Zm7-7A2.5 2.5 0 0 0 9 4.5v2A2.5 2.5 0 0 0 11.5 9h2A2.5 2.5 0 0 0 16 6.5v-2A2.5 2.5 0 0 0 13.5 2h-2Zm0 7A2.5 2.5 0 0 0 9 11.5v2a2.5 2.5 0 0 0 2.5 2.5h2a2.5 2.5 0 0 0 2.5-2.5v-2a2.5 2.5 0 0 0-2.5-2.5h-2Z" clip-rule="evenodd"/>
				</svg>
			</div>
			<div class="self-center">AI Tools</div>
		</button>

		<!-- Use Cases Tab -->
		<button
			id="usecases"
			class="px-0.5 py-1 min-w-fit rounded-lg flex-1 lg:flex-none flex text-left transition {selectedTab === 'usecases' ? 'bg-gray-200 dark:bg-gray-800 text-gray-900 dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-900'}"
			on:click={() => goto('/admin/aiaccess/usecases')}
		>
			<div class="self-center mr-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path d="M2.5 3.5A1.5 1.5 0 0 1 4 2h8a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 12 14H4a1.5 1.5 0 0 1-1.5-1.5v-9Z"/>
					<path d="M5 5.5A.5.5 0 0 1 5.5 5h5a.5.5 0 0 1 0 1h-5a.5.5 0 0 1-.5-.5ZM5.5 7a.5.5 0 0 0 0 1h5a.5.5 0 0 0 0-1h-5ZM5 9.5a.5.5 0 0 1 .5-.5h5a.5.5 0 0 1 0 1h-5a.5.5 0 0 1-.5-.5Z"/>
				</svg>
			</div>
			<div class="self-center">Use Cases</div>
		</button>

		<!-- Roles Tab -->
		<button
			id="roles"
			class="px-0.5 py-1 min-w-fit rounded-lg flex-1 lg:flex-none flex text-left transition {selectedTab === 'roles' ? 'bg-gray-200 dark:bg-gray-800 text-gray-900 dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-900'}"
			on:click={() => goto('/admin/aiaccess/roles')}
		>
			<div class="self-center mr-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M8 1a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM4 4a4 4 0 1 1 8 0 4 4 0 0 1-8 0Zm0 7a2 2 0 0 0-2 2 1 1 0 1 1-2 0 4 4 0 0 1 4-4h8a4 4 0 0 1 4 4 1 1 0 1 1-2 0 2 2 0 0 0-2-2H4Z" clip-rule="evenodd"/>
				</svg>
			</div>
			<div class="self-center">Roles</div>
		</button>

		<!-- Access Control Tab -->
		<button
			id="access"
			class="px-0.5 py-1 min-w-fit rounded-lg flex-1 lg:flex-none flex text-left transition {selectedTab === 'access' ? 'bg-gray-200 dark:bg-gray-800 text-gray-900 dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-900'}"
			on:click={() => goto('/admin/aiaccess/access')}
		>
			<div class="self-center mr-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M8 1a3.5 3.5 0 0 0-3.5 3.5V7A1.5 1.5 0 0 0 3 8.5v5A1.5 1.5 0 0 0 4.5 15h7a1.5 1.5 0 0 0 1.5-1.5v-5A1.5 1.5 0 0 0 11.5 7V4.5A3.5 3.5 0 0 0 8 1Zm2 6V4.5a2 2 0 1 0-4 0V7h4Z" clip-rule="evenodd"/>
				</svg>
			</div>
			<div class="self-center">Access Control</div>
		</button>

		<!-- Audit Log Tab -->
		<button
			id="audit"
			class="px-0.5 py-1 min-w-fit rounded-lg flex-1 lg:flex-none flex text-left transition {selectedTab === 'audit' ? 'bg-gray-200 dark:bg-gray-800 text-gray-900 dark:text-white' : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-900'}"
			on:click={() => goto('/admin/aiaccess/audit')}
		>
			<div class="self-center mr-2">
				<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
					<path fill-rule="evenodd" d="M2 2.75A.75.75 0 0 1 2.75 2h10.5a.75.75 0 0 1 0 1.5H2.75A.75.75 0 0 1 2 2.75Zm0 5a.75.75 0 0 1 .75-.75h10.5a.75.75 0 0 1 0 1.5H2.75A.75.75 0 0 1 2 7.75Zm0 5a.75.75 0 0 1 .75-.75h10.5a.75.75 0 0 1 0 1.5H2.75a.75.75 0 0 1-.75-.75Z" clip-rule="evenodd"/>
				</svg>
			</div>
			<div class="self-center">Audit Log</div>
		</button>
	</div>

	<!-- Tab Content -->
	<div class="flex-1 overflow-y-auto px-[16px]">
		{#if selectedTab === 'tools'}
			<ToolsManager />
		{:else if selectedTab === 'usecases'}
			<UseCasesManager />
		{:else if selectedTab === 'roles'}
			<RolesManager />
		{:else if selectedTab === 'access'}
			<AccessControlManager />
		{:else if selectedTab === 'audit'}
			<AuditLogViewer />
		{/if}
	</div>
</div>

<style>
	.scrollbar-none::-webkit-scrollbar { display: none; }
	.scrollbar-none { -ms-overflow-style: none; scrollbar-width: none; }
</style>
