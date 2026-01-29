<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';

	interface Group {
		id: string;
		name: string;
		description: string;
		user_ids: string[];
	}

	interface User {
		id: string;
		name: string;
		email: string;
		role: string;
	}

	interface Role {
		id: string;
		name: string;
		name_vi: string;
		role_type: string;
	}

	interface GroupRole {
		group_id: string;
		role_id: string;
		valid_from: string;
		valid_until: string | null;
	}

	interface UserRole {
		user_id: string;
		role_id: string;
		valid_from: string;
		valid_until: string | null;
		is_override: boolean;
	}

	const getAuthToken = (): string => typeof localStorage !== 'undefined' ? localStorage.getItem('token') || '' : '';
	const getAuthHeaders = (): HeadersInit => ({
		Accept: 'application/json',
		'Content-Type': 'application/json',
		Authorization: `Bearer ${getAuthToken()}`
	});

	let activeTab: 'groups' | 'users' = 'groups';
	let groups: Group[] = [];
	let users: User[] = [];
	let roles: Role[] = [];
	let groupRoles: Map<string, string[]> = new Map();
	let userRoles: Map<string, string[]> = new Map();
	let loading = false;

	let selectedGroup: Group | null = null;
	let selectedUser: User | null = null;
	let selectedRoles: Set<string> = new Set();

	async function loadData() {
		loading = true;
		try {
			const [groupsRes, usersRes, rolesRes] = await Promise.all([
				fetch('/api/v1/groups', { headers: getAuthHeaders() }),
				fetch('/api/v1/users', { headers: getAuthHeaders() }),
				fetch('/api/v1/aiaccess/roles', { headers: getAuthHeaders() })
			]);
			groups = groupsRes.ok ? await groupsRes.json() : [];
			users = usersRes.ok ? await usersRes.json() : [];
			roles = rolesRes.ok ? await rolesRes.json() : [];

			// Load group roles
			for (const group of groups) {
				const grRes = await fetch(`/api/v1/aiaccess/groups/${group.id}/roles`, { headers: getAuthHeaders() });
				if (grRes.ok) {
					const gr: GroupRole[] = await grRes.json();
					groupRoles.set(group.id, gr.map(r => r.role_id));
				}
			}
			groupRoles = groupRoles;

			// Load user roles
			for (const user of users) {
				const urRes = await fetch(`/api/v1/aiaccess/users/${user.id}/roles`, { headers: getAuthHeaders() });
				if (urRes.ok) {
					const ur: UserRole[] = await urRes.json();
					userRoles.set(user.id, ur.map(r => r.role_id));
				}
			}
			userRoles = userRoles;
		} catch (error) {
			console.error('Error loading data:', error);
			toast.error('Failed to load access control data');
		} finally {
			loading = false;
		}
	}

	function selectGroup(group: Group) {
		selectedGroup = group;
		selectedUser = null;
		selectedRoles = new Set(groupRoles.get(group.id) || []);
	}

	function selectUser(user: User) {
		selectedUser = user;
		selectedGroup = null;
		selectedRoles = new Set(userRoles.get(user.id) || []);
	}

	function toggleRole(roleId: string) {
		if (selectedRoles.has(roleId)) {
			selectedRoles.delete(roleId);
		} else {
			selectedRoles.add(roleId);
		}
		selectedRoles = selectedRoles;
	}

	async function saveRoles() {
		try {
			if (selectedGroup) {
				await fetch(`/api/v1/aiaccess/groups/${selectedGroup.id}/roles`, {
					method: 'PUT',
					headers: getAuthHeaders(),
					body: JSON.stringify({ roles: Array.from(selectedRoles) })
				});
				groupRoles.set(selectedGroup.id, Array.from(selectedRoles));
				groupRoles = groupRoles;
				toast.success(`Roles updated for group "${selectedGroup.name}"`);
			} else if (selectedUser) {
				await fetch(`/api/v1/aiaccess/users/${selectedUser.id}/roles`, {
					method: 'PUT',
					headers: getAuthHeaders(),
					body: JSON.stringify({ roles: Array.from(selectedRoles) })
				});
				userRoles.set(selectedUser.id, Array.from(selectedRoles));
				userRoles = userRoles;
				toast.success(`Roles updated for user "${selectedUser.name}"`);
			}
		} catch (error) {
			console.error('Error saving roles:', error);
			toast.error('Failed to save roles');
		}
	}

	async function refreshUserPermissions(userId: string) {
		try {
			await fetch(`/api/v1/aiaccess/users/${userId}/refresh-permissions`, {
				method: 'POST',
				headers: getAuthHeaders()
			});
			toast.success('Permissions cache refreshed');
		} catch (error) {
			console.error('Error refreshing permissions:', error);
			toast.error('Failed to refresh permissions');
		}
	}

	onMount(() => loadData());
</script>

<div class="flex flex-col gap-4 py-4">
	<div>
		<h2 class="text-2xl font-bold text-gray-900 dark:text-white">Access Control</h2>
		<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">Assign AI roles to groups and users</p>
	</div>

	<!-- Tabs -->
	<div class="flex border-b border-gray-200 dark:border-gray-700">
		<button on:click={() => { activeTab = 'groups'; selectedGroup = null; selectedUser = null; }} class="px-4 py-2 font-medium {activeTab === 'groups' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'}">
			Groups ({groups.length})
		</button>
		<button on:click={() => { activeTab = 'users'; selectedGroup = null; selectedUser = null; }} class="px-4 py-2 font-medium {activeTab === 'users' ? 'text-blue-600 border-b-2 border-blue-600' : 'text-gray-500 hover:text-gray-700'}">
			Users ({users.length})
		</button>
	</div>

	{#if loading}
		<div class="flex justify-center items-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else}
		<div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
			<!-- Left: List -->
			<div class="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
				<div class="bg-gray-50 dark:bg-gray-800 px-4 py-2 font-medium text-gray-700 dark:text-gray-300">
					{activeTab === 'groups' ? 'Groups' : 'Users'}
				</div>
				<div class="max-h-96 overflow-y-auto">
					{#if activeTab === 'groups'}
						{#each groups as group}
							<button on:click={() => selectGroup(group)} class="w-full px-4 py-3 text-left border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800 {selectedGroup?.id === group.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}">
								<div class="font-medium text-gray-900 dark:text-white">{group.name}</div>
								<div class="text-sm text-gray-500 dark:text-gray-400">{group.user_ids?.length || 0} members</div>
								<div class="mt-1 flex flex-wrap gap-1">
									{#each groupRoles.get(group.id) || [] as roleId}
										<span class="px-1.5 py-0.5 text-xs bg-blue-100 dark:bg-blue-900/20 text-blue-800 dark:text-blue-400 rounded">{roleId}</span>
									{/each}
								</div>
							</button>
						{/each}
					{:else}
						{#each users as user}
							<button on:click={() => selectUser(user)} class="w-full px-4 py-3 text-left border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800 {selectedUser?.id === user.id ? 'bg-blue-50 dark:bg-blue-900/20' : ''}">
								<div class="font-medium text-gray-900 dark:text-white">{user.name}</div>
								<div class="text-sm text-gray-500 dark:text-gray-400">{user.email}</div>
								<div class="mt-1 flex flex-wrap gap-1">
									{#each userRoles.get(user.id) || [] as roleId}
										<span class="px-1.5 py-0.5 text-xs bg-green-100 dark:bg-green-900/20 text-green-800 dark:text-green-400 rounded">{roleId}</span>
									{/each}
								</div>
							</button>
						{/each}
					{/if}
				</div>
			</div>

			<!-- Right: Role Assignment -->
			<div class="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
				<div class="bg-gray-50 dark:bg-gray-800 px-4 py-2 font-medium text-gray-700 dark:text-gray-300">
					{#if selectedGroup}
						Roles for: {selectedGroup.name}
					{:else if selectedUser}
						Roles for: {selectedUser.name}
					{:else}
						Select a {activeTab === 'groups' ? 'group' : 'user'} to assign roles
					{/if}
				</div>
				{#if selectedGroup || selectedUser}
					<div class="p-4">
						<div class="space-y-2 mb-4">
							{#each roles as role}
								<label class="flex items-center gap-3 p-2 rounded hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer">
									<input type="checkbox" checked={selectedRoles.has(role.id)} on:change={() => toggleRole(role.id)} class="w-4 h-4 text-blue-600"/>
									<div>
										<div class="font-medium text-gray-900 dark:text-white">{role.name}</div>
										{#if role.name_vi}<div class="text-sm text-gray-500 dark:text-gray-400">{role.name_vi}</div>{/if}
									</div>
									<span class="ml-auto px-2 py-0.5 text-xs rounded {role.role_type === 'system' ? 'bg-red-100 text-red-800' : 'bg-gray-100 text-gray-800'}">{role.role_type}</span>
								</label>
							{/each}
						</div>
						<div class="flex gap-2">
							<button on:click={saveRoles} class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">Save Roles</button>
							{#if selectedUser}
								<button on:click={() => refreshUserPermissions(selectedUser.id)} class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800">Refresh Cache</button>
							{/if}
						</div>
					</div>
				{:else}
					<div class="p-8 text-center text-gray-500 dark:text-gray-400">
						Select a {activeTab === 'groups' ? 'group' : 'user'} from the list to manage their AI roles
					</div>
				{/if}
			</div>
		</div>
	{/if}
</div>
