<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';

	const i18n = getContext('i18n');

	export let saveHandler: Function;

	// Integration settings
	let blogUrl = 'app.hbcg.vn:9999/blogs';
	let erpNextPort = '9999';
	let documentationUrl = '';
	let githubUrl = '';

	// Load settings from localStorage
	onMount(async () => {
		const saved = localStorage.getItem('integrations_config');
		if (saved) {
			try {
				const parsed = JSON.parse(saved);
				blogUrl = parsed.blog_url || 'app.hbcg.vn:9999/blogs';
				erpNextPort = parsed.erpnext_port || '9999';
				documentationUrl = parsed.documentation_url || '';
				githubUrl = parsed.github_url || '';
			} catch (e) {
				console.error('Failed to parse integrations config', e);
			}
		}
	});

	const saveIntegrations = async () => {
		// Validate blog URL
		if (!blogUrl || blogUrl.trim() === '') {
			toast.error($i18n.t('Blog URL cannot be empty'));
			return false;
		}

		// Validate port
		if (!erpNextPort || erpNextPort.trim() === '') {
			toast.error($i18n.t('ERPNext port cannot be empty'));
			return false;
		}

		// Validate port is a number
		const portNum = parseInt(erpNextPort);
		if (isNaN(portNum) || portNum < 1 || portNum > 65535) {
			toast.error($i18n.t('Invalid port number (must be between 1 and 65535)'));
			return false;
		}

		try {
			const integrations = {
				blog_url: blogUrl.trim(),
				erpnext_port: erpNextPort.trim(),
				documentation_url: documentationUrl.trim(),
				github_url: githubUrl.trim()
			};

			// Save to localStorage
			localStorage.setItem('integrations_config', JSON.stringify(integrations));

			return true;
		} catch (error) {
			toast.error($i18n.t('Failed to save integration settings'));
			console.error(error);
			return false;
		}
	};
</script>

<form
	class="flex flex-col h-full justify-between space-y-3 text-sm"
	on:submit|preventDefault={async () => {
		const success = await saveIntegrations();
		if (success) {
			saveHandler();
		}
	}}
>
	<div class=" space-y-3 overflow-y-scroll scrollbar-hidden h-full">
		<div>
			<div class=" mb-2 text-sm font-medium">{$i18n.t('Integrations')}</div>
			<div class="text-xs text-gray-500 dark:text-gray-400 mb-4">
				{$i18n.t('Configure external service integrations')}
			</div>
		</div>

		<hr class=" border-gray-100 dark:border-gray-800" />

		<!-- ERPNext Blog Integration -->
		<div>
			<div class=" mb-2 text-sm font-medium">{$i18n.t('ERPNext Blog Integration')}</div>

			<div class="mb-3">
				<label for="blog-url" class="block text-xs font-medium mb-1">
					{$i18n.t('Blog URL')}
					<span class="text-red-500">*</span>
				</label>
				<input
					id="blog-url"
					bind:value={blogUrl}
					class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
					placeholder="app.hbcg.vn:9999/blogs"
					required
				/>
				<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">
					{$i18n.t('URL to your ERPNext blog (e.g., app.hbcg.vn:9999/blogs)')}
				</div>
			</div>

			<div class="mb-3">
				<label for="erpnext-port" class="block text-xs font-medium mb-1">
					{$i18n.t('ERPNext Port')}
					<span class="text-red-500">*</span>
				</label>
				<input
					id="erpnext-port"
					bind:value={erpNextPort}
					type="number"
					min="1"
					max="65535"
					class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
					placeholder="9999"
					required
				/>
				<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">
					{$i18n.t('Port number for ERPNext service (1-65535)')}
				</div>
			</div>
		</div>

		<hr class=" border-gray-100 dark:border-gray-800" />

		<!-- Optional: Documentation Integration -->
		<div>
			<div class=" mb-2 text-sm font-medium">{$i18n.t('Documentation')}</div>

			<div class="mb-3">
				<label for="documentation-url" class="block text-xs font-medium mb-1">
					{$i18n.t('Documentation URL')}
				</label>
				<input
					id="documentation-url"
					bind:value={documentationUrl}
					class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
					placeholder="https://docs.example.com"
				/>
				<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">
					{$i18n.t('Optional: URL to your documentation')}
				</div>
			</div>
		</div>

		<hr class=" border-gray-100 dark:border-gray-800" />

		<!-- Optional: GitHub Integration -->
		<div>
			<div class=" mb-2 text-sm font-medium">{$i18n.t('GitHub Repository')}</div>

			<div class="mb-3">
				<label for="github-url" class="block text-xs font-medium mb-1">
					{$i18n.t('GitHub URL')}
				</label>
				<input
					id="github-url"
					bind:value={githubUrl}
					class="w-full rounded-lg py-2 px-4 text-sm dark:text-gray-300 dark:bg-gray-850 outline-none"
					placeholder="https://github.com/your-org/your-repo"
				/>
				<div class="text-xs text-gray-500 dark:text-gray-400 mt-1">
					{$i18n.t('Optional: URL to your GitHub repository')}
				</div>
			</div>
		</div>
	</div>

	<div class="flex justify-end pt-3">
		<button
			class="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white text-sm font-medium rounded-lg transition"
			type="submit"
		>
			{$i18n.t('Save')}
		</button>
	</div>
</form>
