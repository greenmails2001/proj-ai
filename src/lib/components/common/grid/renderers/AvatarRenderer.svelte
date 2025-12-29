<script lang="ts">
	/**
	 * AvatarRenderer - Display avatar/profile image in AG Grid cell
	 *
	 * Usage in columnDef:
	 * {
	 *   field: 'avatar',
	 *   cellRenderer: AvatarRenderer,
	 *   cellRendererParams: {
	 *     size: 32,           // Avatar size in pixels
	 *     rounded: true,      // Circle or square
	 *     fallbackField: 'name', // Field to use for initials fallback
	 *     showName: true,     // Show name next to avatar
	 *     nameField: 'name',  // Field for name
	 *     subtitleField: 'role' // Optional subtitle field
	 *   }
	 * }
	 */
	import type { ICellRendererParams } from 'ag-grid-community';

	export let params: ICellRendererParams & {
		size?: number;
		rounded?: boolean;
		fallbackField?: string;
		showName?: boolean;
		nameField?: string;
		subtitleField?: string;
	};

	// Defaults
	$: size = params.size ?? 32;
	$: rounded = params.rounded ?? true;
	$: showName = params.showName ?? false;
	$: nameField = params.nameField ?? 'name';
	$: subtitleField = params.subtitleField;
	$: fallbackField = params.fallbackField ?? nameField;

	// Get values
	$: imageUrl = params.value;
	$: name = params.data?.[nameField] ?? '';
	$: subtitle = subtitleField ? params.data?.[subtitleField] : null;
	$: fallbackName = params.data?.[fallbackField] ?? '';

	// Generate initials from name
	function getInitials(name: string): string {
		if (!name) return '?';
		const parts = name.trim().split(/\s+/);
		if (parts.length === 1) {
			return parts[0].charAt(0).toUpperCase();
		}
		return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
	}

	// Generate background color from name (consistent per name)
	function getColorFromName(name: string): string {
		const colors = [
			'#EF4444', '#F97316', '#F59E0B', '#EAB308', '#84CC16',
			'#22C55E', '#10B981', '#14B8A6', '#06B6D4', '#0EA5E9',
			'#3B82F6', '#6366F1', '#8B5CF6', '#A855F7', '#D946EF',
			'#EC4899', '#F43F5E'
		];
		let hash = 0;
		for (let i = 0; i < name.length; i++) {
			hash = name.charCodeAt(i) + ((hash << 5) - hash);
		}
		return colors[Math.abs(hash) % colors.length];
	}

	$: initials = getInitials(fallbackName);
	$: bgColor = getColorFromName(fallbackName);
	$: hasImage = imageUrl && imageUrl.trim() !== '';

	let imageError = false;
	function handleImageError() {
		imageError = true;
	}
</script>

<div class="avatar-cell" class:with-name={showName}>
	<div
		class="avatar"
		class:rounded={rounded}
		style="width: {size}px; height: {size}px; min-width: {size}px;"
	>
		{#if hasImage && !imageError}
			<img
				src={imageUrl}
				alt={name}
				on:error={handleImageError}
				class:rounded={rounded}
			/>
		{:else}
			<div
				class="avatar-fallback"
				class:rounded={rounded}
				style="background-color: {bgColor}; font-size: {size * 0.4}px;"
			>
				{initials}
			</div>
		{/if}
	</div>

	{#if showName}
		<div class="avatar-info">
			<span class="avatar-name">{name}</span>
			{#if subtitle}
				<span class="avatar-subtitle">{subtitle}</span>
			{/if}
		</div>
	{/if}
</div>

<style>
	.avatar-cell {
		display: flex;
		align-items: center;
		height: 100%;
		gap: 10px;
	}

	.avatar {
		display: flex;
		align-items: center;
		justify-content: center;
		overflow: hidden;
		flex-shrink: 0;
	}

	.avatar.rounded {
		border-radius: 50%;
	}

	.avatar:not(.rounded) {
		border-radius: 4px;
	}

	.avatar img {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	.avatar img.rounded {
		border-radius: 50%;
	}

	.avatar-fallback {
		width: 100%;
		height: 100%;
		display: flex;
		align-items: center;
		justify-content: center;
		color: white;
		font-weight: 600;
		text-transform: uppercase;
	}

	.avatar-fallback.rounded {
		border-radius: 50%;
	}

	.avatar-info {
		display: flex;
		flex-direction: column;
		min-width: 0;
		gap: 1px;
	}

	.avatar-name {
		font-weight: 500;
		color: var(--ag-foreground-color, #111827);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		font-size: 13px;
		line-height: 1.3;
	}

	.avatar-subtitle {
		font-size: 11px;
		color: var(--ag-secondary-foreground-color, #6B7280);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		line-height: 1.2;
	}
</style>
