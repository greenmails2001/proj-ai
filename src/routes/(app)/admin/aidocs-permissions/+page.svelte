<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { user } from '$lib/stores';
	import { toast } from 'svelte-sonner';
	import {
		getFolderTree,
		getFolderAccess,
		setFolderAccess,
		deleteAccess,
		updateFolder,
		type FolderTreeNode,
		type AccessRule
	} from '$lib/apis/aidocs';
	import { getGroups } from '$lib/apis/groups';
	import { getAllUsers } from '$lib/apis/users';

	const i18n = getContext('i18n');

	let loading = true;
	let folders: FolderTreeNode[] = [];
	let selectedFolder: FolderTreeNode | null = null;
	let accessRules: AccessRule[] = [];
	let loadingAccess = false;

	// For adding new access
	let groups: any[] = [];
	let users: any[] = [];
	let targetType: 'group' | 'user' = 'group';
	let targetId = '';
	let accessLevel: 'view' | 'download' | 'manage' = 'view';
	let addingAccess = false;

	// Folder settings
	let folderIsPublic = false;
	let savingFolder = false;

	// Collapse/expand state - store expanded folder IDs
	let expandedFolders: Set<string> = new Set();

	onMount(async () => {
		await loadData();
	});

	async function loadData() {
		loading = true;
		try {
			const [folderTree, groupList, userList] = await Promise.all([
				getFolderTree(localStorage.token),
				getGroups(localStorage.token),
				getAllUsers(localStorage.token)
			]);
			folders = folderTree;
			groups = groupList || [];
			users = userList || [];

			// Expand root level by default
			folders.forEach((f) => expandedFolders.add(f.id));
			expandedFolders = expandedFolders; // Trigger reactivity
		} catch (err: any) {
			toast.error(err.message || 'Failed to load data');
		} finally {
			loading = false;
		}
	}

	async function selectFolder(folder: FolderTreeNode) {
		selectedFolder = folder;
		loadingAccess = true;
		try {
			accessRules = await getFolderAccess(localStorage.token, folder.id);
			// Get folder details to get is_public
			const response = await fetch(`/api/v1/aidocs/folders/${folder.id}`, {
				headers: { Authorization: `Bearer ${localStorage.token}` }
			});
			if (response.ok) {
				const data = await response.json();
				folderIsPublic = data.folder?.is_public || false;
			}
		} catch (err: any) {
			toast.error(err.message || 'Failed to load access rules');
			accessRules = [];
		} finally {
			loadingAccess = false;
		}
	}

	function toggleExpand(folderId: string, event: Event) {
		event.stopPropagation();
		if (expandedFolders.has(folderId)) {
			expandedFolders.delete(folderId);
		} else {
			expandedFolders.add(folderId);
		}
		expandedFolders = expandedFolders; // Trigger reactivity
	}

	function expandAll() {
		const addAll = (nodes: FolderTreeNode[]) => {
			nodes.forEach((n) => {
				expandedFolders.add(n.id);
				if (n.children?.length) addAll(n.children);
			});
		};
		addAll(folders);
		expandedFolders = expandedFolders;
	}

	function collapseAll() {
		expandedFolders.clear();
		expandedFolders = expandedFolders;
	}

	async function handleAddAccess() {
		if (!selectedFolder || !targetId) {
			toast.error('Please select a target');
			return;
		}

		addingAccess = true;
		try {
			await setFolderAccess(localStorage.token, selectedFolder.id, targetType, targetId, accessLevel);
			toast.success('Access rule added (inherited by children)');
			accessRules = await getFolderAccess(localStorage.token, selectedFolder.id);
			targetId = '';
		} catch (err: any) {
			toast.error(err.message || 'Failed to add access');
		} finally {
			addingAccess = false;
		}
	}

	async function handleDeleteAccess(accessId: string) {
		if (!confirm('Delete this access rule?')) return;

		try {
			await deleteAccess(localStorage.token, accessId);
			toast.success('Access rule deleted');
			accessRules = accessRules.filter((r) => r.id !== accessId);
		} catch (err: any) {
			toast.error(err.message || 'Failed to delete access');
		}
	}

	async function handleTogglePublic() {
		if (!selectedFolder) return;

		savingFolder = true;
		try {
			await updateFolder(localStorage.token, selectedFolder.id, {
				is_public: !folderIsPublic
			});
			folderIsPublic = !folderIsPublic;
			toast.success(folderIsPublic ? 'Folder is now public' : 'Folder is now private');
		} catch (err: any) {
			toast.error(err.message || 'Failed to update folder');
		} finally {
			savingFolder = false;
		}
	}

	function getTargetName(rule: AccessRule): string {
		if (rule.target_type === 'group') {
			const group = groups.find((g) => g.id === rule.target_id);
			return group?.name || rule.target_id;
		} else {
			const u = users.find((u) => u.id === rule.target_id);
			return u?.name || u?.email || rule.target_id;
		}
	}

	function countAllChildren(node: FolderTreeNode): number {
		let count = node.children?.length || 0;
		node.children?.forEach((child) => {
			count += countAllChildren(child);
		});
		return count;
	}
</script>

<div class="flex h-full bg-[var(--hbc-bg-primary)]">
	<!-- Folder Tree Sidebar -->
	<div class="w-80 border-r border-[var(--hbc-border-light)] overflow-y-auto flex flex-col">
		<div class="p-3 border-b border-[var(--hbc-border-light)] flex items-center justify-between">
			<h2 class="text-[var(--hbc-font-size-lg)] font-semibold text-[var(--hbc-text-primary)]">
				Folders
			</h2>
			<div class="flex gap-1">
				<button
					class="p-1.5 hover:bg-[var(--hbc-bg-hover)] rounded text-[var(--hbc-text-secondary)] transition-colors"
					on:click={expandAll}
					title="Expand All"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4" />
					</svg>
				</button>
				<button
					class="p-1.5 hover:bg-[var(--hbc-bg-hover)] rounded text-[var(--hbc-text-secondary)] transition-colors"
					on:click={collapseAll}
					title="Collapse All"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 9V4.5M9 9H4.5M9 9L3.75 3.75M9 15v4.5M9 15H4.5M9 15l-5.25 5.25M15 9h4.5M15 9V4.5M15 9l5.25-5.25M15 15h4.5M15 15v4.5m0-4.5l5.25 5.25" />
					</svg>
				</button>
			</div>
		</div>

		{#if loading}
			<div class="p-4 text-center text-[var(--hbc-text-secondary)]">Loading...</div>
		{:else}
			<div class="py-2 flex-1 overflow-y-auto">
				{#each folders as node}
					{@const hasChildren = node.children && node.children.length > 0}
					{@const isExpanded = expandedFolders.has(node.id)}
					<div>
						<!-- Root level folder -->
						<button
							class="w-full text-left px-3 py-1.5 hover:bg-[var(--hbc-bg-hover)] transition-colors flex items-center gap-1 {selectedFolder?.id === node.id ? 'bg-[var(--hbc-bg-secondary)]' : ''}"
							on:click={() => selectFolder(node)}
						>
							{#if hasChildren}
								<button
									class="p-0.5 hover:bg-[var(--hbc-bg-tertiary)] rounded"
									on:click={(e) => toggleExpand(node.id, e)}
								>
									<svg class="w-3 h-3 text-[var(--hbc-text-tertiary)] transition-transform {isExpanded ? 'rotate-90' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
									</svg>
								</button>
							{:else}
								<span class="w-4"></span>
							{/if}
							<span class="text-[var(--hbc-font-size-sm)]">{node.icon || '📁'}</span>
							<span class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)] truncate flex-1">
								{node.name_vi || node.name}
							</span>
							{#if hasChildren}
								<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-text-tertiary)]">
									({node.children.length})
								</span>
							{/if}
							{#if node.file_count > 0}
								<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-accent)]">
									{node.file_count}
								</span>
							{/if}
						</button>

						<!-- Children (level 1) -->
						{#if hasChildren && isExpanded}
							{#each node.children as child1}
								{@const hasChildren1 = child1.children && child1.children.length > 0}
								{@const isExpanded1 = expandedFolders.has(child1.id)}
								<div>
									<button
										class="w-full text-left px-3 py-1.5 hover:bg-[var(--hbc-bg-hover)] transition-colors flex items-center gap-1 {selectedFolder?.id === child1.id ? 'bg-[var(--hbc-bg-secondary)]' : ''}"
										style="padding-left: 28px"
										on:click={() => selectFolder(child1)}
									>
										{#if hasChildren1}
											<button
												class="p-0.5 hover:bg-[var(--hbc-bg-tertiary)] rounded"
												on:click={(e) => toggleExpand(child1.id, e)}
											>
												<svg class="w-3 h-3 text-[var(--hbc-text-tertiary)] transition-transform {isExpanded1 ? 'rotate-90' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
													<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
												</svg>
											</button>
										{:else}
											<span class="w-4"></span>
										{/if}
										<span class="text-[var(--hbc-font-size-sm)]">{child1.icon || '📁'}</span>
										<span class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)] truncate flex-1">
											{child1.name_vi || child1.name}
										</span>
										{#if hasChildren1}
											<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-text-tertiary)]">
												({child1.children.length})
											</span>
										{/if}
										{#if child1.file_count > 0}
											<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-accent)]">
												{child1.file_count}
											</span>
										{/if}
									</button>

									<!-- Children (level 2) -->
									{#if hasChildren1 && isExpanded1}
										{#each child1.children as child2}
											{@const hasChildren2 = child2.children && child2.children.length > 0}
											{@const isExpanded2 = expandedFolders.has(child2.id)}
											<div>
												<button
													class="w-full text-left px-3 py-1.5 hover:bg-[var(--hbc-bg-hover)] transition-colors flex items-center gap-1 {selectedFolder?.id === child2.id ? 'bg-[var(--hbc-bg-secondary)]' : ''}"
													style="padding-left: 44px"
													on:click={() => selectFolder(child2)}
												>
													{#if hasChildren2}
														<button
															class="p-0.5 hover:bg-[var(--hbc-bg-tertiary)] rounded"
															on:click={(e) => toggleExpand(child2.id, e)}
														>
															<svg class="w-3 h-3 text-[var(--hbc-text-tertiary)] transition-transform {isExpanded2 ? 'rotate-90' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
																<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
															</svg>
														</button>
													{:else}
														<span class="w-4"></span>
													{/if}
													<span class="text-[var(--hbc-font-size-xs)]">{child2.icon || '📄'}</span>
													<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-text-primary)] truncate flex-1">
														{child2.name_vi || child2.name}
													</span>
													{#if child2.file_count > 0}
														<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-accent)]">
															{child2.file_count}
														</span>
													{/if}
												</button>

												<!-- Children (level 3+) -->
												{#if hasChildren2 && isExpanded2}
													{#each child2.children as child3}
														<button
															class="w-full text-left px-3 py-1 hover:bg-[var(--hbc-bg-hover)] transition-colors flex items-center gap-1 {selectedFolder?.id === child3.id ? 'bg-[var(--hbc-bg-secondary)]' : ''}"
															style="padding-left: 60px"
															on:click={() => selectFolder(child3)}
														>
															<span class="w-4"></span>
															<span class="text-[var(--hbc-font-size-xs)]">{child3.icon || '📄'}</span>
															<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-text-secondary)] truncate flex-1">
																{child3.name_vi || child3.name}
															</span>
															{#if child3.file_count > 0}
																<span class="text-[var(--hbc-font-size-xs)] text-[var(--hbc-accent)]">
																	{child3.file_count}
																</span>
															{/if}
														</button>
													{/each}
												{/if}
											</div>
										{/each}
									{/if}
								</div>
							{/each}
						{/if}
					</div>
				{/each}
			</div>
		{/if}
	</div>

	<!-- Main Content -->
	<div class="flex-1 overflow-y-auto p-4">
		{#if !selectedFolder}
			<div class="h-full flex items-center justify-center text-[var(--hbc-text-secondary)]">
				Select a folder to manage permissions
			</div>
		{:else}
			<div class="max-w-2xl">
				<!-- Folder Header -->
				<div class="mb-6">
					<h1 class="text-[var(--hbc-font-size-lg)] font-semibold text-[var(--hbc-text-primary)] mb-2">
						{selectedFolder.icon || '📁'} {selectedFolder.name_vi || selectedFolder.name}
					</h1>
					<p class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-secondary)]">
						Code: {selectedFolder.code}
					</p>
				</div>

				<!-- Inheritance Notice -->
				<div class="bg-hbc-info-bg border border-hbc-info-border rounded-lg p-3 mb-4">
					<p class="text-[var(--hbc-font-size-sm)] text-hbc-info-text">
						<strong>Permission Inheritance:</strong> Access rules are inherited by all child folders.
						If you grant access to this folder, users will also have access to all subfolders.
					</p>
				</div>

				<!-- Public Toggle -->
				<div class="bg-[var(--hbc-bg-secondary)] rounded-lg p-4 mb-6 border border-[var(--hbc-border-light)]">
					<div class="flex items-center justify-between">
						<div>
							<h3 class="text-[var(--hbc-font-size-md)] font-medium text-[var(--hbc-text-primary)]">
								Public Access
							</h3>
							<p class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-secondary)]">
								{folderIsPublic ? 'All users can view this folder and children' : 'Only authorized users/groups can access'}
							</p>
						</div>
						<button
							class="relative w-12 h-6 rounded-full transition-colors {folderIsPublic
								? 'bg-[var(--hbc-accent)]'
								: 'bg-[var(--hbc-bg-tertiary)]'}"
							on:click={handleTogglePublic}
							disabled={savingFolder}
						>
							<span
								class="absolute top-1 left-1 w-4 h-4 bg-white rounded-full transition-transform {folderIsPublic
									? 'translate-x-6'
									: ''}"
							></span>
						</button>
					</div>
				</div>

				<!-- Access Rules -->
				<div class="bg-[var(--hbc-bg-secondary)] rounded-lg border border-[var(--hbc-border-light)]">
					<div class="p-4 border-b border-[var(--hbc-border-light)]">
						<h3 class="text-[var(--hbc-font-size-md)] font-medium text-[var(--hbc-text-primary)]">
							Access Rules
						</h3>
					</div>

					{#if loadingAccess}
						<div class="p-4 text-center text-[var(--hbc-text-secondary)]">Loading...</div>
					{:else}
						<!-- Current Rules -->
						<div class="divide-y divide-[var(--hbc-border-light)]">
							{#if accessRules.length === 0}
								<div class="p-4 text-[var(--hbc-text-secondary)] text-[var(--hbc-font-size-sm)]">
									No specific access rules. {folderIsPublic ? 'Folder is public.' : 'Only admins can access.'}
								</div>
							{:else}
								{#each accessRules as rule}
									<div class="p-3 flex items-center justify-between">
										<div class="flex items-center gap-3">
											<span
												class="px-2 py-0.5 rounded text-[var(--hbc-font-size-xs)] font-medium {rule.target_type === 'group'
													? 'bg-hbc-info-bg text-hbc-info-text border border-hbc-info-border'
													: 'bg-hbc-warning-bg text-hbc-warning-text border border-hbc-warning-border'}"
											>
												{rule.target_type}
											</span>
											<span class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)]">
												{getTargetName(rule)}
											</span>
											<span
												class="px-2 py-0.5 rounded text-[var(--hbc-font-size-xs)] {rule.access_level === 'manage'
													? 'bg-hbc-success-bg text-hbc-success-text border border-hbc-success-border'
													: rule.access_level === 'download'
														? 'bg-hbc-info-bg text-hbc-info-text border border-hbc-info-border'
														: 'bg-hbc-neutral-bg text-hbc-neutral-text border border-hbc-neutral-border'}"
											>
												{rule.access_level}
											</span>
										</div>
										<button
											class="p-1 hover:bg-[var(--hbc-bg-hover)] rounded text-[var(--hbc-text-secondary)] hover:text-hbc-error-text transition-colors"
											on:click={() => handleDeleteAccess(rule.id)}
											title="Delete"
										>
											<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
												<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
											</svg>
										</button>
									</div>
								{/each}
							{/if}
						</div>

						<!-- Add New Rule -->
						<div class="p-4 border-t border-[var(--hbc-border-light)] bg-[var(--hbc-bg-primary)]">
							<h4 class="text-[var(--hbc-font-size-sm)] font-medium text-[var(--hbc-text-primary)] mb-3">
								Add Access Rule
							</h4>
							<div class="flex flex-wrap gap-3">
								<select
									bind:value={targetType}
									class="px-3 py-1.5 rounded border border-[var(--hbc-border-default)] bg-[var(--hbc-bg-secondary)] text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)]"
								>
									<option value="group">Group</option>
									<option value="user">User</option>
								</select>

								<select
									bind:value={targetId}
									class="flex-1 min-w-40 px-3 py-1.5 rounded border border-[var(--hbc-border-default)] bg-[var(--hbc-bg-secondary)] text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)]"
								>
									<option value="">-- Select {targetType} --</option>
									{#if targetType === 'group'}
										{#each groups as group}
											<option value={group.id}>{group.name}</option>
										{/each}
									{:else}
										{#each users as u}
											<option value={u.id}>{u.name || u.email}</option>
										{/each}
									{/if}
								</select>

								<select
									bind:value={accessLevel}
									class="px-3 py-1.5 rounded border border-[var(--hbc-border-default)] bg-[var(--hbc-bg-secondary)] text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-primary)]"
								>
									<option value="view">View</option>
									<option value="download">Download</option>
									<option value="manage">Manage</option>
								</select>

								<button
									class="px-4 py-1.5 bg-[var(--hbc-accent)] hover:bg-[var(--hbc-accent-hover)] text-white rounded text-[var(--hbc-font-size-sm)] font-medium transition-colors disabled:opacity-50"
									on:click={handleAddAccess}
									disabled={addingAccess || !targetId}
								>
									{addingAccess ? 'Adding...' : 'Add'}
								</button>
							</div>
						</div>
					{/if}
				</div>

				<!-- Help Text -->
				<div class="mt-6 p-4 bg-[var(--hbc-bg-tertiary)] rounded-lg">
					<h4 class="text-[var(--hbc-font-size-sm)] font-medium text-[var(--hbc-text-primary)] mb-2">
						Access Levels:
					</h4>
					<ul class="text-[var(--hbc-font-size-sm)] text-[var(--hbc-text-secondary)] space-y-1">
						<li><strong>View:</strong> Can view files in browser</li>
						<li><strong>Download:</strong> Can view + download files</li>
						<li><strong>Manage:</strong> Full access (view, download, modify)</li>
					</ul>
				</div>
			</div>
		{/if}
	</div>
</div>
