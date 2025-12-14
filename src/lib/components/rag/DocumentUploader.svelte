<script lang="ts">
	import { createEventDispatcher, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { uploadDocument } from '$lib/apis/ragflow';
	const i18n = getContext('i18n');

	import Modal from '../common/Modal.svelte';
	import Spinner from '../common/Spinner.svelte';
	import XMark from '../icons/XMark.svelte';

	export let show = false;
	export let datasetId: string;

	const dispatch = createEventDispatcher();

	let files: FileList | null = null;
	let uploading = false;
	let dragOver = false;

	let fileInputElement: HTMLInputElement;

	const handleDragOver = (e: DragEvent) => {
		e.preventDefault();
		dragOver = true;
	};

	const handleDragLeave = (e: DragEvent) => {
		e.preventDefault();
		dragOver = false;
	};

	const handleDrop = (e: DragEvent) => {
		e.preventDefault();
		dragOver = false;

		if (e.dataTransfer?.files) {
			files = e.dataTransfer.files;
		}
	};

	const handleFileInput = (e: Event) => {
		const target = e.target as HTMLInputElement;
		if (target.files) {
			files = target.files;
		}
	};

	const removeFile = (index: number) => {
		if (!files) return;

		const dt = new DataTransfer();
		for (let i = 0; i < files.length; i++) {
			if (i !== index) {
				dt.items.add(files[i]);
			}
		}
		files = dt.files;

		// Update file input
		if (fileInputElement) {
			fileInputElement.files = files;
		}
	};

	const handleUpload = async () => {
		if (!files || files.length === 0) {
			toast.error($i18n.t('Please select files to upload'));
			return;
		}

		if (!datasetId) {
			toast.error($i18n.t('No dataset selected'));
			return;
		}

		uploading = true;

		try {
			const uploadPromises = Array.from(files).map((file) =>
				uploadDocument(localStorage.token, datasetId, file)
			);

			const results = await Promise.all(uploadPromises);

			// All uploads successful
			dispatch('uploaded', results);
			files = null;
			if (fileInputElement) {
				fileInputElement.value = '';
			}
		} catch (error) {
			toast.error($i18n.t('Upload failed: ') + error);
			console.error(error);
		} finally {
			uploading = false;
		}
	};

	const handleClose = () => {
		if (!uploading) {
			show = false;
			files = null;
			if (fileInputElement) {
				fileInputElement.value = '';
			}
		}
	};

	const formatBytes = (bytes: number) => {
		if (bytes === 0) return '0 Bytes';
		const k = 1024;
		const sizes = ['Bytes', 'KB', 'MB', 'GB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
	};
</script>

<Modal bind:show>
	<div class="flex flex-col gap-4 p-6 w-full max-w-2xl">
		<!-- Header -->
		<div class="flex justify-between items-center">
			<div class="text-lg font-semibold">
				{$i18n.t('Upload Documents')}
			</div>
			<button
				class="p-1 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition"
				disabled={uploading}
				on:click={handleClose}
			>
				<XMark className="size-5" />
			</button>
		</div>

		<!-- Drop Zone -->
		<div
			class="border-2 border-dashed rounded-xl p-8 text-center transition {dragOver
				? 'border-blue-500 bg-blue-50 dark:bg-blue-900/10'
				: 'border-gray-300 dark:border-gray-700'}"
			on:dragover={handleDragOver}
			on:dragleave={handleDragLeave}
			on:drop={handleDrop}
			role="button"
			tabindex="0"
		>
			<div class="flex flex-col items-center gap-2">
				<svg
					class="w-12 h-12 text-gray-400"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
					/>
				</svg>

				<div class="text-sm text-gray-600 dark:text-gray-400">
					{$i18n.t('Drag and drop files here, or click to select')}
				</div>

				<input
					bind:this={fileInputElement}
					type="file"
					multiple
					class="hidden"
					on:change={handleFileInput}
					disabled={uploading}
				/>

				<button
					class="px-4 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition text-sm"
					disabled={uploading}
					on:click={() => fileInputElement?.click()}
				>
					{$i18n.t('Browse Files')}
				</button>

				<div class="text-xs text-gray-500 mt-2">
					{$i18n.t('Supported formats: PDF, TXT, DOCX, XLSX, CSV, etc.')}
				</div>
			</div>
		</div>

		<!-- File List -->
		{#if files && files.length > 0}
			<div class="flex flex-col gap-2 max-h-64 overflow-y-auto">
				<div class="text-sm font-medium">
					{$i18n.t('Selected Files')} ({files.length})
				</div>

				{#each Array.from(files) as file, index}
					<div
						class="flex items-center justify-between p-3 rounded-lg bg-gray-50 dark:bg-gray-850"
					>
						<div class="flex-1 min-w-0">
							<div class="text-sm font-medium truncate" title={file.name}>
								{file.name}
							</div>
							<div class="text-xs text-gray-500">
								{formatBytes(file.size)}
							</div>
						</div>

						<button
							class="p-1 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-800 transition"
							disabled={uploading}
							on:click={() => removeFile(index)}
						>
							<XMark className="size-4 text-gray-600 dark:text-gray-400" />
						</button>
					</div>
				{/each}
			</div>
		{/if}

		<!-- Actions -->
		<div class="flex justify-end gap-2">
			<button
				class="px-4 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition text-sm"
				disabled={uploading}
				on:click={handleClose}
			>
				{$i18n.t('Cancel')}
			</button>

			<button
				class="px-4 py-2 rounded-lg bg-black text-white dark:bg-white dark:text-black hover:opacity-90 transition text-sm flex items-center gap-2 disabled:opacity-50"
				disabled={!files || files.length === 0 || uploading}
				on:click={handleUpload}
			>
				{#if uploading}
					<Spinner className="size-4" />
					{$i18n.t('Uploading...')}
				{:else}
					{$i18n.t('Upload')}
				{/if}
			</button>
		</div>
	</div>
</Modal>
