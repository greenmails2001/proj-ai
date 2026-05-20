<script lang="ts">
	/**
	 * HbcAI Project Selector
	 *
	 * Dropdown component to select an OpenProject project
	 * Fetches projects from LangGraph server and stores selection in global store
	 */
	import { onMount, getContext, createEventDispatcher } from 'svelte';
	import { Select } from 'bits-ui';
	import { flyAndScale } from '$lib/utils/transitions';
	import { getProjects, type LangGraphProject } from '$lib/apis/langgraph';
	import { selectedProject } from '$lib/stores/hbcai-commands';
	import ChevronDown from '$lib/components/icons/ChevronDown.svelte';
	import Check from '$lib/components/icons/Check.svelte';
	import Search from '$lib/components/icons/Search.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';

	const i18n = getContext('i18n');
	const dispatch = createEventDispatcher();

	// Props
	export let placeholder = 'Chọn dự án...';
	export let searchPlaceholder = 'Tìm kiếm dự án...';
	export let compact = false; // Compact mode for toolbar

	// State
	let projects: LangGraphProject[] = [];
	let loading = true;
	let error: string | null = null;
	let searchValue = '';
	let open = false;

	// Get selected project value
	$: selectedValue = $selectedProject?.id?.toString() || '';

	// Filter projects by search
	$: filteredProjects = searchValue
		? projects.filter(
				(p) =>
					p.name.toLowerCase().includes(searchValue.toLowerCase()) ||
					p.identifier?.toLowerCase().includes(searchValue.toLowerCase())
		  )
		: projects;

	// Convert to select items format
	$: items = filteredProjects.map((p) => ({
		value: p.id.toString(),
		label: p.name,
		project: p
	}));

	// Load projects on mount
	onMount(async () => {
		await loadProjects();
	});

	async function loadProjects() {
		loading = true;
		error = null;

		try {
			projects = await getProjects(localStorage.token);
		} catch (e) {
			console.error('Failed to load projects:', e);
			error = 'Không thể tải danh sách dự án';
		} finally {
			loading = false;
		}
	}

	function handleSelect(item: { value: string; label: string; project: LangGraphProject }) {
		selectedProject.set({
			id: item.project.id,
			name: item.project.name
		});

		dispatch('select', item.project);
	}

	function handleClear() {
		selectedProject.set(null);
		dispatch('clear');
	}
</script>

{#if compact}
	<!-- Compact mode: Button with dropdown -->
	<div class="relative">
		<Select.Root
			items={items}
			onOpenChange={(isOpen) => {
				open = isOpen;
				if (isOpen) searchValue = '';
			}}
			selected={items.find((item) => item.value === selectedValue)}
			onSelectedChange={(selected) => {
				if (selected) handleSelect(selected);
			}}
		>
			<Tooltip content={$selectedProject ? $selectedProject.name : 'Chọn dự án'} placement="top">
				<Select.Trigger
					class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-sm
						bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700
						text-gray-700 dark:text-gray-300 transition-colors"
					aria-label="Chọn dự án"
				>
					<span class="text-base">🏗️</span>
					{#if $selectedProject}
						<span class="max-w-40 truncate font-medium">{$selectedProject.name}</span>
					{:else}
						<span class="text-gray-500">Dự án</span>
					{/if}
					<ChevronDown className="size-3" strokeWidth="2.5" />
				</Select.Trigger>
			</Tooltip>

			<Select.Content
				class="w-[400px] rounded-xl bg-white dark:bg-gray-900 shadow-xl border border-gray-200 dark:border-gray-700 z-50"
				transition={flyAndScale}
				sideOffset={4}
			>
				<!-- Search -->
				<div class="flex items-center gap-2 px-3 py-2.5 border-b border-gray-200 dark:border-gray-700">
					<Search className="size-4 text-gray-400" strokeWidth="2" />
					<input
						bind:value={searchValue}
						class="w-full text-sm bg-transparent outline-none text-gray-900 dark:text-white placeholder-gray-400"
						placeholder={searchPlaceholder}
					/>
				</div>

				<!-- Project list -->
				<div class="max-h-[350px] overflow-y-auto scrollbar-thin p-1.5">
					{#if loading}
						<div class="flex items-center justify-center py-4">
							<Spinner className="size-4" />
							<span class="ml-2 text-sm text-gray-500">Đang tải...</span>
						</div>
					{:else if error}
						<div class="px-3 py-4 text-center">
							<p class="text-sm text-red-500">{error}</p>
							<button
								type="button"
								class="mt-2 text-xs text-blue-500 hover:underline"
								on:click={loadProjects}
							>
								Thử lại
							</button>
						</div>
					{:else if filteredProjects.length === 0}
						<div class="px-3 py-4 text-center text-sm text-gray-500">
							{searchValue ? 'Không tìm thấy dự án' : 'Chưa có dự án nào'}
						</div>
					{:else}
						{#if $selectedProject}
							<button
								type="button"
								class="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg"
								on:click={handleClear}
							>
								<span>✕</span>
								<span>Bỏ chọn dự án</span>
							</button>
							<hr class="my-1 border-gray-200 dark:border-gray-700" />
						{/if}

						{#each items as item}
							<Select.Item
								class="flex items-start gap-3 px-3 py-2.5 text-sm rounded-lg cursor-pointer
									hover:bg-gray-100 dark:hover:bg-gray-800
									data-highlighted:bg-blue-50 dark:data-highlighted:bg-blue-900/30"
								value={item.value}
								label={item.label}
							>
								<span class="text-lg mt-0.5">📁</span>
								<div class="flex-1 min-w-0">
									<div class="font-semibold text-gray-900 dark:text-white">
										{item.label}
									</div>
									{#if item.project.description}
										<div class="text-xs text-gray-600 dark:text-gray-400 mt-0.5 line-clamp-2">
											{item.project.description}
										</div>
									{/if}
									{#if item.project.identifier}
										<div class="text-xs text-gray-400 font-mono mt-0.5">
											#{item.project.identifier}
										</div>
									{/if}
								</div>
								{#if selectedValue === item.value}
									<Check className="size-4 text-blue-500 flex-shrink-0 mt-1" />
								{/if}
							</Select.Item>
						{/each}
					{/if}
				</div>
			</Select.Content>
		</Select.Root>
	</div>
{:else}
	<!-- Full mode: Larger dropdown -->
	<div class="w-full">
		<Select.Root
			items={items}
			onOpenChange={(isOpen) => {
				open = isOpen;
				if (isOpen) searchValue = '';
			}}
			selected={items.find((item) => item.value === selectedValue)}
			onSelectedChange={(selected) => {
				if (selected) handleSelect(selected);
			}}
		>
			<Select.Trigger
				class="relative w-full flex items-center gap-2 px-4 py-3 rounded-xl
					border border-gray-200 dark:border-gray-700
					bg-white dark:bg-gray-800 hover:border-blue-500 dark:hover:border-blue-400
					transition-colors"
				aria-label="Chọn dự án"
			>
				<span class="text-xl">🏗️</span>
				<div class="flex-1 text-left min-w-0">
					{#if $selectedProject}
						<div class="font-semibold text-gray-900 dark:text-white truncate">
							{$selectedProject.name}
						</div>
					{:else}
						<div class="text-gray-500">{placeholder}</div>
					{/if}
				</div>
				<ChevronDown className="size-4 text-gray-400" strokeWidth="2.5" />
			</Select.Trigger>

			<Select.Content
				class="w-full rounded-xl bg-white dark:bg-gray-900 shadow-xl border border-gray-200 dark:border-gray-700 z-50"
				transition={flyAndScale}
				sideOffset={4}
			>
				<!-- Search -->
				<div class="flex items-center gap-3 px-4 py-3 border-b border-gray-200 dark:border-gray-700">
					<Search className="size-5 text-gray-400" strokeWidth="2" />
					<input
						bind:value={searchValue}
						class="w-full text-sm bg-transparent outline-none text-gray-900 dark:text-white placeholder-gray-400"
						placeholder={searchPlaceholder}
					/>
				</div>

				<!-- Project list -->
				<div class="max-h-72 overflow-y-auto p-2">
					{#if loading}
						<div class="flex items-center justify-center py-8">
							<Spinner className="size-5" />
							<span class="ml-2 text-gray-500">Đang tải danh sách dự án...</span>
						</div>
					{:else if error}
						<div class="px-4 py-8 text-center">
							<p class="text-red-500">{error}</p>
							<button
								type="button"
								class="mt-3 px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600"
								on:click={loadProjects}
							>
								Thử lại
							</button>
						</div>
					{:else if filteredProjects.length === 0}
						<div class="px-4 py-8 text-center text-gray-500">
							{searchValue ? 'Không tìm thấy dự án phù hợp' : 'Chưa có dự án nào'}
						</div>
					{:else}
						{#if $selectedProject}
							<button
								type="button"
								class="w-full flex items-center gap-3 px-4 py-3 text-sm text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg mb-2"
								on:click={handleClear}
							>
								<span class="text-lg">✕</span>
								<span>Bỏ chọn dự án hiện tại</span>
							</button>
						{/if}

						{#each items as item}
							<Select.Item
								class="flex items-center gap-3 px-4 py-3 rounded-lg cursor-pointer
									hover:bg-gray-100 dark:hover:bg-gray-800
									data-highlighted:bg-gray-100 dark:data-highlighted:bg-gray-800
									transition-colors"
								value={item.value}
								label={item.label}
							>
								<span class="text-xl">📁</span>
								<div class="flex-1 min-w-0">
									<div class="font-semibold text-gray-900 dark:text-white">
										{item.label}
									</div>
									{#if item.project.description}
										<div class="text-sm text-gray-500 truncate mt-0.5">
											{item.project.description}
										</div>
									{/if}
									{#if item.project.identifier}
										<div class="text-xs text-gray-400 font-mono mt-0.5">
											{item.project.identifier}
										</div>
									{/if}
								</div>
								{#if selectedValue === item.value}
									<Check className="size-5 text-blue-500" />
								{/if}
							</Select.Item>
						{/each}
					{/if}
				</div>

				<!-- Footer -->
				<div class="px-4 py-2 border-t border-gray-200 dark:border-gray-700 text-xs text-gray-400">
					{projects.length} dự án
				</div>
			</Select.Content>
		</Select.Root>
	</div>
{/if}
