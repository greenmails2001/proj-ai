<script lang="ts">
	/**
	 * UserArtifacts.svelte
	 *
	 * Display user-created artifacts grouped by chat session.
	 * Features:
	 * - Group artifacts by conversation/chat_id
	 * - Timeline view (newest first)
	 * - Expandable/collapsible sessions
	 * - Quick preview on hover
	 * - Star/delete actions
	 * - Session metadata (date, message count)
	 *
	 * Layout:
	 * ┌─────────────────────────────────────┐
	 * │ 📅 Today (3 artifacts)              │
	 * │   ├─ 💻 Python Script               │
	 * │   ├─ 📊 Sales Chart                 │
	 * │   └─ 📄 Meeting Notes               │
	 * ├─────────────────────────────────────┤
	 * │ 📅 Yesterday (2 artifacts)          │
	 * │   ├─ 🌐 Landing Page                │
	 * │   └─ ⚛️ React Component             │
	 * └─────────────────────────────────────┘
	 */

	import { createEventDispatcher } from 'svelte';
	import ChatDropdown from './ChatDropdown.svelte';

	export let artifacts: Artifact[] = [];
	export let searchQuery: string = '';

	const dispatch = createEventDispatcher();

	interface Artifact {
		id: string;
		name: string;
		description?: string;
		type: 'code' | 'diagram' | 'table' | 'document' | 'html' | 'react';
		language?: string;
		content: string;
		category?: string;
		tags?: string[];
		chat_id?: string;
		message_id?: string;
		is_starred?: boolean;
		preview_url?: string;
		created_at: number;
		owner_id: string;
	}

	interface GroupedSession {
		sessionId: string;
		sessionName: string;
		date: Date;
		relativeDate: string;
		artifacts: Artifact[];
		expanded: boolean;
	}

	// Group artifacts by date and session
	$: groupedSessions = groupArtifactsBySession(artifacts, searchQuery);

	// Expanded sessions state
	let expandedSessions = new Set<string>();

	function groupArtifactsBySession(
		arts: Artifact[],
		query: string
	): GroupedSession[] {
		// Filter by search query
		const filtered = arts.filter((art) => {
			if (!query) return true;
			const searchLower = query.toLowerCase();
			return (
				art.name.toLowerCase().includes(searchLower) ||
				art.description?.toLowerCase().includes(searchLower) ||
				art.tags?.some((tag) => tag.toLowerCase().includes(searchLower))
			);
		});

		// Group by chat_id
		const sessions = new Map<string, Artifact[]>();
		filtered.forEach((art) => {
			const sessionId = art.chat_id || 'uncategorized';
			if (!sessions.has(sessionId)) {
				sessions.set(sessionId, []);
			}
			sessions.get(sessionId)!.push(art);
		});

		// Convert to grouped sessions array
		const grouped: GroupedSession[] = [];
		sessions.forEach((arts, sessionId) => {
			// Sort artifacts by created_at (newest first)
			arts.sort((a, b) => b.created_at - a.created_at);

			// Get most recent artifact date for session
			const mostRecent = arts[0];
			const date = new Date(mostRecent.created_at);

			grouped.push({
				sessionId,
				sessionName: getSessionName(sessionId, date),
				date,
				relativeDate: getRelativeDate(date),
				artifacts: arts,
				expanded: expandedSessions.has(sessionId)
			});
		});

		// Sort sessions by date (newest first)
		grouped.sort((a, b) => b.date.getTime() - a.date.getTime());

		return grouped;
	}

	function getSessionName(sessionId: string, date: Date): string {
		if (sessionId === 'uncategorized') {
			return 'Uncategorized';
		}
		// TODO: Fetch actual chat title from backend
		return `Chat Session`;
	}

	function getRelativeDate(date: Date): string {
		const now = new Date();
		const diffMs = now.getTime() - date.getTime();
		const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

		if (diffDays === 0) {
			return 'Today';
		} else if (diffDays === 1) {
			return 'Yesterday';
		} else if (diffDays < 7) {
			return `${diffDays} days ago`;
		} else if (diffDays < 30) {
			const weeks = Math.floor(diffDays / 7);
			return `${weeks} week${weeks > 1 ? 's' : ''} ago`;
		} else {
			return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
		}
	}

	function getTypeIcon(type: string): string {
		const icons: Record<string, string> = {
			code: '💻',
			diagram: '📊',
			table: '📋',
			document: '📄',
			html: '🌐',
			react: '⚛️',
			json: '🔖',
			xml: '📝'
		};
		return icons[type] || '📦';
	}

	function toggleSession(sessionId: string) {
		if (expandedSessions.has(sessionId)) {
			expandedSessions.delete(sessionId);
		} else {
			expandedSessions.add(sessionId);
		}
		expandedSessions = expandedSessions; // Trigger reactivity
	}

	function handleArtifactClick(artifact: Artifact) {
		dispatch('select', artifact);
	}

	function handleStarToggle(artifact: Artifact, event: Event) {
		event.stopPropagation();
		dispatch('toggleStar', artifact);
	}

	function handleDelete(artifact: Artifact, event: Event) {
		event.stopPropagation();
		dispatch('delete', artifact);
	}

	/**
	 * Handle session-level actions from ChatDropdown
	 * Actions: star, rename, delete, addToProject
	 */
	function handleSessionAction(detail: {
		type: string;
		sessionId: string;
		value?: any;
	}) {
		switch (detail.type) {
			case 'star':
				// Star/unstar all artifacts in session
				dispatch('sessionAction', {
					type: 'starSession',
					sessionId: detail.sessionId,
					value: detail.value
				});
				break;

			case 'rename':
				// Rename session (update chat title in backend)
				dispatch('sessionAction', {
					type: 'renameSession',
					sessionId: detail.sessionId,
					value: detail.value
				});
				break;

			case 'delete':
				// Delete all artifacts in session
				dispatch('sessionAction', {
					type: 'deleteSession',
					sessionId: detail.sessionId
				});
				break;

			case 'addToProject':
				// Add session to project (future feature)
				dispatch('sessionAction', {
					type: 'addToProject',
					sessionId: detail.sessionId
				});
				break;

			default:
				console.warn('Unknown session action:', detail.type);
		}
	}
</script>

<!-- User Artifacts List -->
<div class="artifacts-container">
	{#if groupedSessions.length === 0}
		<div class="empty-state">
			<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor">
				<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
				<path d="M9 9L15 15M15 9L9 15" stroke-width="2" stroke-linecap="round" />
			</svg>
			<h3>No artifacts yet</h3>
			<p>
				{#if searchQuery}
					No artifacts match your search
				{:else}
					Your saved artifacts will appear here
				{/if}
			</p>
		</div>
	{:else}
		<div class="sessions-list">
			{#each groupedSessions as session (session.sessionId)}
				<div class="session-group">
					<!-- Session Header -->
					<div class="session-header-wrapper">
						<button class="session-header" on:click={() => toggleSession(session.sessionId)}>
							<div class="session-info">
								<span class="session-icon">
									{session.expanded ? '📂' : '📁'}
								</span>
								<div class="session-text">
									<h3 class="session-name">{session.sessionName}</h3>
									<p class="session-date">
										{session.relativeDate} · {session.artifacts.length}
										{session.artifacts.length === 1 ? 'artifact' : 'artifacts'}
									</p>
								</div>
							</div>
							<svg
								class="expand-icon"
								class:expanded={session.expanded}
								width="20"
								height="20"
								viewBox="0 0 24 24"
								fill="none"
								stroke="currentColor"
							>
								<polyline points="6 9 12 15 18 9" stroke-width="2" stroke-linecap="round" />
							</svg>
						</button>

						<!-- Session Actions Dropdown -->
						<ChatDropdown
							sessionId={session.sessionId}
							sessionName={session.sessionName}
							isStarred={session.artifacts.some((a) => a.is_starred)}
							on:action={(e) => handleSessionAction(e.detail)}
						/>
					</div>

					<!-- Session Artifacts -->
					{#if session.expanded}
						<div class="artifacts-list">
							{#each session.artifacts as artifact (artifact.id)}
								<div class="artifact-item" on:click={() => handleArtifactClick(artifact)}>
									<!-- Artifact Icon -->
									<span class="artifact-icon">{getTypeIcon(artifact.type)}</span>

									<!-- Artifact Info -->
									<div class="artifact-info">
										<h4 class="artifact-name">{artifact.name}</h4>
										{#if artifact.description}
											<p class="artifact-description">{artifact.description}</p>
										{/if}
										<div class="artifact-meta">
											<span class="language-badge">
												{artifact.language || artifact.type}
											</span>
											<span class="date-badge">
												{new Date(artifact.created_at).toLocaleString('en-US', {
													month: 'short',
													day: 'numeric',
													hour: '2-digit',
													minute: '2-digit'
												})}
											</span>
										</div>
									</div>

									<!-- Artifact Actions -->
									<div class="artifact-actions">
										<button
											class="action-btn star-btn"
											class:starred={artifact.is_starred}
											on:click={(e) => handleStarToggle(artifact, e)}
											title={artifact.is_starred ? 'Unstar' : 'Star'}
										>
											{artifact.is_starred ? '⭐' : '☆'}
										</button>
										<button
											class="action-btn delete-btn"
											on:click={(e) => handleDelete(artifact, e)}
											title="Delete"
										>
											🗑️
										</button>
									</div>
								</div>
							{/each}
						</div>
					{/if}
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.artifacts-container {
		width: 100%;
		height: 100%;
		overflow-y: auto;
		padding: 20px;
	}

	/* Sessions List */
	.sessions-list {
		display: flex;
		flex-direction: column;
		gap: 16px;
	}

	/* Session Group */
	.session-group {
		background: var(--color-bg-primary, #ffffff);
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 12px;
		overflow: hidden;
	}

	.theme-claude .session-group {
		border-color: var(--color-border-light, #e5e1da);
	}

	/* Session Header Wrapper (contains header + dropdown) */
	.session-header-wrapper {
		display: flex;
		align-items: center;
		gap: 8px;
		width: 100%;
	}

	/* Session Header */
	.session-header {
		flex: 1;
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 20px;
		background: var(--color-bg-secondary, #f4f4f5);
		border: none;
		cursor: pointer;
		transition: background 0.2s ease;
	}

	.theme-claude .session-header {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.session-header:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
	}

	.theme-claude .session-header:hover {
		background: var(--color-bg-tertiary, #f0ede8);
	}

	.session-info {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.session-icon {
		font-size: 1.5rem;
	}

	.session-text {
		text-align: left;
	}

	.session-name {
		margin: 0 0 4px 0;
		font-size: 1rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .session-name {
		color: var(--color-text-primary, #1a1818);
	}

	.session-date {
		margin: 0;
		font-size: 0.813rem;
		color: var(--color-text-tertiary, #71717a);
	}

	.expand-icon {
		transition: transform 0.2s ease;
		color: var(--color-text-tertiary, #71717a);
	}

	.expand-icon.expanded {
		transform: rotate(180deg);
	}

	/* Artifacts List */
	.artifacts-list {
		display: flex;
		flex-direction: column;
		border-top: 1px solid var(--color-border-light, #e4e4e7);
	}

	.theme-claude .artifacts-list {
		border-top-color: var(--color-border-light, #e5e1da);
	}

	/* Artifact Item */
	.artifact-item {
		display: flex;
		align-items: flex-start;
		gap: 12px;
		padding: 16px 20px;
		background: var(--color-bg-primary, #ffffff);
		border-bottom: 1px solid var(--color-border-light, #e4e4e7);
		cursor: pointer;
		transition: background 0.2s ease;
	}

	.theme-claude .artifact-item {
		border-bottom-color: var(--color-border-light, #e5e1da);
	}

	.artifact-item:last-child {
		border-bottom: none;
	}

	.artifact-item:hover {
		background: var(--color-bg-secondary, #f4f4f5);
	}

	.theme-claude .artifact-item:hover {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.artifact-icon {
		font-size: 1.5rem;
		flex-shrink: 0;
	}

	/* Artifact Info */
	.artifact-info {
		flex: 1;
		min-width: 0;
	}

	.artifact-name {
		margin: 0 0 4px 0;
		font-size: 0.938rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.theme-claude .artifact-name {
		color: var(--color-text-primary, #1a1818);
	}

	.artifact-description {
		margin: 0 0 8px 0;
		font-size: 0.813rem;
		color: var(--color-text-secondary, #52525b);
		overflow: hidden;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		-webkit-box-orient: vertical;
	}

	.theme-claude .artifact-description {
		color: var(--color-text-secondary, #57534e);
	}

	.artifact-meta {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
	}

	.language-badge,
	.date-badge {
		padding: 3px 8px;
		background: var(--color-bg-tertiary, #e4e4e7);
		border-radius: 4px;
		font-size: 0.688rem;
		font-weight: 500;
		color: var(--color-text-tertiary, #71717a);
		text-transform: uppercase;
	}

	.theme-claude .language-badge,
	.theme-claude .date-badge {
		background: var(--color-bg-tertiary, #e5e1da);
		color: var(--color-text-tertiary, #6b6560);
	}

	/* Artifact Actions */
	.artifact-actions {
		display: flex;
		gap: 4px;
		flex-shrink: 0;
	}

	.action-btn {
		width: 32px;
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		border: 1px solid var(--color-border-light, #e4e4e7);
		border-radius: 6px;
		font-size: 1rem;
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.theme-claude .action-btn {
		border-color: var(--color-border-light, #e5e1da);
	}

	.action-btn:hover {
		background: var(--color-bg-tertiary, #e4e4e7);
	}

	.theme-claude .action-btn:hover {
		background: var(--color-bg-tertiary, #f0ede8);
	}

	.star-btn.starred {
		background: rgba(255, 215, 0, 0.1);
		border-color: #ffd700;
	}

	.delete-btn:hover {
		background: rgba(239, 68, 68, 0.1);
		border-color: #ef4444;
	}

	/* Empty State */
	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 80px 20px;
		text-align: center;
	}

	.empty-state svg {
		margin-bottom: 20px;
		color: var(--color-text-tertiary, #71717a);
		opacity: 0.5;
	}

	.empty-state h3 {
		margin: 0 0 8px 0;
		font-size: 1.125rem;
		font-weight: 600;
		color: var(--color-text-primary, #18181b);
	}

	.theme-claude .empty-state h3 {
		color: var(--color-text-primary, #1a1818);
	}

	.empty-state p {
		margin: 0;
		font-size: 0.875rem;
		color: var(--color-text-tertiary, #71717a);
		max-width: 300px;
	}

	/* Scrollbar */
	.artifacts-container::-webkit-scrollbar {
		width: 10px;
	}

	.artifacts-container::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f4f4f5);
	}

	.artifacts-container::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d4d4d8);
		border-radius: 5px;
	}

	.theme-claude .artifacts-container::-webkit-scrollbar-track {
		background: var(--color-bg-secondary, #f8f7f5);
	}

	.theme-claude .artifacts-container::-webkit-scrollbar-thumb {
		background: var(--color-border-medium, #d1ccc3);
	}

	/* Responsive */
	@media (max-width: 768px) {
		.artifacts-container {
			padding: 16px;
		}

		.session-header,
		.artifact-item {
			padding: 12px 16px;
		}

		.artifact-name {
			font-size: 0.875rem;
		}

		.artifact-description {
			font-size: 0.75rem;
		}
	}
</style>
