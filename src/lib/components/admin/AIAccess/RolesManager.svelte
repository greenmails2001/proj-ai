<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import Modal from '$lib/components/common/Modal.svelte';

	interface Role {
		id: string;
		name: string;
		name_vi: string;
		description: string;
		role_type: 'system' | 'global' | 'custom';
		priority: number;
		is_default: boolean;
		is_active: boolean;
	}

	interface Permission {
		id: string;
		name: string;
		name_vi: string;
		resource_type: string;
		action: string;
		category: string;
	}

	interface RolePermission {
		role_id: string;
		permission_id: string;
		grant_type: 'allow' | 'deny';
	}

	const getAuthToken = (): string => typeof localStorage !== 'undefined' ? localStorage.getItem('token') || '' : '';
	const getAuthHeaders = (): HeadersInit => ({
		Accept: 'application/json',
		'Content-Type': 'application/json',
		Authorization: `Bearer ${getAuthToken()}`
	});

	let roles: Role[] = [];
	let permissions: Permission[] = [];
	let rolePermissions: Map<string, Set<string>> = new Map();
	let loading = false;

	let showModal = false;
	let modalMode: 'create' | 'edit' = 'create';
	let selectedRole: Role | null = null;

	let formData = {
		id: '',
		name: '',
		name_vi: '',
		description: '',
		role_type: 'custom' as 'system' | 'global' | 'custom',
		priority: 50,
		is_default: false,
		is_active: true
	};

	let selectedPermissions: Set<string> = new Set();

	$: permissionsByCategory = permissions.reduce((acc, p) => {
		if (!acc[p.category]) acc[p.category] = [];
		acc[p.category].push(p);
		return acc;
	}, {} as Record<string, Permission[]>);

	async function loadData() {
		loading = true;
		try {
			const [rolesRes, permsRes] = await Promise.all([
				fetch('/api/v1/aiaccess/roles', { headers: getAuthHeaders() }),
				fetch('/api/v1/aiaccess/permissions', { headers: getAuthHeaders() })
			]);
			if (!rolesRes.ok || !permsRes.ok) throw new Error('Failed to load data');
			roles = await rolesRes.json();
			permissions = await permsRes.json();

			// Load permissions for each role
			for (const role of roles) {
				const rpRes = await fetch(`/api/v1/aiaccess/roles/${role.id}/permissions`, { headers: getAuthHeaders() });
				if (rpRes.ok) {
					const rp: RolePermission[] = await rpRes.json();
					rolePermissions.set(role.id, new Set(rp.filter(r => r.grant_type === 'allow').map(r => r.permission_id)));
				}
			}
			rolePermissions = rolePermissions; // Trigger reactivity
		} catch (error) {
			console.error('Error loading data:', error);
			toast.error('Failed to load roles and permissions');
		} finally {
			loading = false;
		}
	}

	async function saveRole() {
		try {
			const url = modalMode === 'create' ? '/api/v1/aiaccess/roles' : `/api/v1/aiaccess/roles/${selectedRole?.id}`;
			const method = modalMode === 'create' ? 'POST' : 'PUT';
			const response = await fetch(url, { method, headers: getAuthHeaders(), body: JSON.stringify(formData) });
			if (!response.ok) throw new Error(`Failed to save role: ${response.statusText}`);

			// Save permissions
			const roleId = modalMode === 'create' ? formData.id : selectedRole?.id;
			await fetch(`/api/v1/aiaccess/roles/${roleId}/permissions`, {
				method: 'PUT',
				headers: getAuthHeaders(),
				body: JSON.stringify({ permissions: Array.from(selectedPermissions) })
			});

			toast.success(`Role ${modalMode === 'create' ? 'created' : 'updated'} successfully`);
			showModal = false;
			await loadData();
		} catch (error) {
			console.error('Error saving role:', error);
			toast.error('Failed to save role');
		}
	}

	async function deleteRole(id: string) {
		const role = roles.find(r => r.id === id);
		if (role?.role_type === 'system') {
			toast.error('Cannot delete system roles');
			return;
		}
		if (!confirm('Are you sure you want to delete this role?')) return;
		try {
			const response = await fetch(`/api/v1/aiaccess/roles/${id}`, { method: 'DELETE', headers: getAuthHeaders() });
			if (!response.ok) throw new Error(`Failed to delete role: ${response.statusText}`);
			toast.success('Role deleted successfully');
			await loadData();
		} catch (error) {
			console.error('Error deleting role:', error);
			toast.error('Failed to delete role');
		}
	}

	function openCreateModal() {
		modalMode = 'create';
		selectedRole = null;
		formData = { id: '', name: '', name_vi: '', description: '', role_type: 'custom', priority: 50, is_default: false, is_active: true };
		selectedPermissions = new Set();
		showModal = true;
	}

	function openEditModal(role: Role) {
		modalMode = 'edit';
		selectedRole = role;
		formData = { ...role };
		selectedPermissions = new Set(rolePermissions.get(role.id) || []);
		showModal = true;
	}

	function togglePermission(permId: string) {
		if (selectedPermissions.has(permId)) {
			selectedPermissions.delete(permId);
		} else {
			selectedPermissions.add(permId);
		}
		selectedPermissions = selectedPermissions;
	}

	function toggleCategoryPermissions(category: string) {
		const catPerms = permissionsByCategory[category] || [];
		const allSelected = catPerms.every(p => selectedPermissions.has(p.id));
		catPerms.forEach(p => {
			if (allSelected) {
				selectedPermissions.delete(p.id);
			} else {
				selectedPermissions.add(p.id);
			}
		});
		selectedPermissions = selectedPermissions;
	}

	onMount(() => loadData());
</script>

<div class="flex flex-col gap-4 py-4">
	<div class="flex justify-between items-center">
		<div>
			<h2 class="text-2xl font-bold text-gray-900 dark:text-white">Roles Management</h2>
			<p class="text-sm text-gray-600 dark:text-gray-400 mt-1">Manage roles and their permissions</p>
		</div>
		<button on:click={openCreateModal} class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition flex items-center gap-2">
			<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="currentColor" class="w-4 h-4">
				<path d="M8.75 3.75a.75.75 0 0 0-1.5 0v3.5h-3.5a.75.75 0 0 0 0 1.5h3.5v3.5a.75.75 0 0 0 1.5 0v-3.5h3.5a.75.75 0 0 0 0-1.5h-3.5v-3.5Z"/>
			</svg>
			Add Role
		</button>
	</div>

	{#if loading}
		<div class="flex justify-center items-center py-12">
			<div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
		</div>
	{:else}
		<div class="grid gap-4">
			{#each roles as role}
				<div class="p-4 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
					<div class="flex justify-between items-start">
						<div>
							<div class="flex items-center gap-2">
								<h3 class="text-lg font-semibold text-gray-900 dark:text-white">{role.name}</h3>
								<span class="px-2 py-0.5 text-xs rounded {role.role_type === 'system' ? 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400' : role.role_type === 'global' ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/20 dark:text-blue-400' : 'bg-gray-100 text-gray-800 dark:bg-gray-900/20 dark:text-gray-400'}">{role.role_type}</span>
								{#if role.is_default}<span class="px-2 py-0.5 text-xs rounded bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400">Default</span>{/if}
							</div>
							{#if role.name_vi}<p class="text-sm text-gray-500 dark:text-gray-400">{role.name_vi}</p>{/if}
							{#if role.description}<p class="text-sm text-gray-600 dark:text-gray-300 mt-1">{role.description}</p>{/if}
							<div class="mt-2 flex flex-wrap gap-1">
								{#each Array.from(rolePermissions.get(role.id) || []) as permId}
									<span class="px-1.5 py-0.5 text-xs bg-gray-100 dark:bg-gray-700 rounded">{permId}</span>
								{/each}
							</div>
						</div>
						<div class="flex gap-2">
							<button on:click={() => openEditModal(role)} class="px-3 py-1 text-sm bg-blue-600 text-white rounded hover:bg-blue-700">Edit</button>
							{#if role.role_type !== 'system'}
								<button on:click={() => deleteRole(role.id)} class="px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700">Delete</button>
							{/if}
						</div>
					</div>
				</div>
			{/each}
		</div>
	{/if}
</div>

{#if showModal}
	<Modal bind:show={showModal}>
		<div class="p-6 max-w-3xl max-h-[80vh] overflow-y-auto">
			<h3 class="text-xl font-bold text-gray-900 dark:text-white mb-4">{modalMode === 'create' ? 'Create New Role' : 'Edit Role'}</h3>
			<form on:submit|preventDefault={saveRole} class="space-y-4">
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Role ID</label>
						<input type="text" bind:value={formData.id} required disabled={modalMode === 'edit'} placeholder="custom_role" class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800 disabled:opacity-50"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Priority</label>
						<input type="number" bind:value={formData.priority} min="1" max="100" class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
				</div>
				<div class="grid grid-cols-2 gap-4">
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (EN)</label>
						<input type="text" bind:value={formData.name} required class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
					<div>
						<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Name (VI)</label>
						<input type="text" bind:value={formData.name_vi} class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"/>
					</div>
				</div>
				<div>
					<label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">Description</label>
					<textarea bind:value={formData.description} rows="2" class="w-full px-3 py-2 border rounded-lg bg-white dark:bg-gray-800"></textarea>
				</div>
				<div class="flex gap-4">
					<label class="flex items-center gap-2"><input type="checkbox" bind:checked={formData.is_default} class="w-4 h-4"/> Default role for new users</label>
					<label class="flex items-center gap-2"><input type="checkbox" bind:checked={formData.is_active} class="w-4 h-4"/> Active</label>
				</div>

				<div class="border-t pt-4">
					<h4 class="text-lg font-semibold text-gray-900 dark:text-white mb-3">Permissions</h4>
					{#each Object.entries(permissionsByCategory) as [category, perms]}
						<div class="mb-4">
							<button type="button" on:click={() => toggleCategoryPermissions(category)} class="text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-blue-600 flex items-center gap-2">
								<input type="checkbox" checked={perms.every(p => selectedPermissions.has(p.id))} class="w-4 h-4"/>
								{category}
							</button>
							<div class="ml-6 mt-2 grid grid-cols-2 gap-2">
								{#each perms as perm}
									<label class="flex items-center gap-2 text-sm">
										<input type="checkbox" checked={selectedPermissions.has(perm.id)} on:change={() => togglePermission(perm.id)} class="w-4 h-4"/>
										<span class="text-gray-600 dark:text-gray-400">{perm.name}</span>
									</label>
								{/each}
							</div>
						</div>
					{/each}
				</div>

				<div class="flex justify-end gap-2 pt-4 border-t">
					<button type="button" on:click={() => showModal = false} class="px-4 py-2 border rounded-lg">Cancel</button>
					<button type="submit" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">{modalMode === 'create' ? 'Create' : 'Save'}</button>
				</div>
			</form>
		</div>
	</Modal>
{/if}
