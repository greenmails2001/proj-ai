/**
 * Claude Artifacts - Svelte Store
 *
 * Purpose: State management for Claude-style artifacts
 * Location: /u01/apps/n9/sources/webui-source/src/lib/stores/claudeArtifacts.ts
 *
 * Features:
 * - Store artifacts by conversation
 * - Track selected artifact and view mode
 * - Manage panel visibility
 * - Artifact versioning
 * - DB persistence (2025-12-05)
 */

import { writable, derived, get } from 'svelte/store';
import type { Artifact } from '$lib/utils/artifacts';
import {
	createArtifact as createArtifactAPI,
	getArtifactsByChat,
	deleteArtifact as deleteArtifactAPI,
	type Artifact as ApiArtifact,
	type ArtifactForm,
	type ArtifactContentForm
} from '$lib/apis/artifacts';

// Extended Artifact with DB fields
export interface ExtendedArtifact extends Artifact {
	dbId?: string; // Database artifact ID
	projectId?: string | null;
	chatId?: string | null;
	messageId?: string | null;
	contents?: ArtifactContentForm[];
}

export interface ArtifactsState {
	// Map: conversationId -> Artifact[]
	artifactsByConversation: Record<string, ExtendedArtifact[]>;

	// Currently selected conversation
	currentConversationId: string | null;

	// Current project ID (inherited from conversation)
	currentProjectId: string | null;

	// Selected artifact index in current conversation
	selectedArtifactIndex: number;

	// View mode: 'preview' or 'code'
	viewMode: 'preview' | 'code';

	// Panel visibility
	panelOpen: boolean;

	// Loading state
	loading: boolean;
}

const initialState: ArtifactsState = {
	artifactsByConversation: {},
	currentConversationId: null,
	currentProjectId: null,
	selectedArtifactIndex: 0,
	viewMode: 'preview',
	panelOpen: false,
	loading: false
};

// Main store
export const claudeArtifacts = writable<ArtifactsState>(initialState);

// Derived store: Current conversation's artifacts
export const artifacts = derived(claudeArtifacts, ($state) => {
	if (!$state.currentConversationId) return [];
	return $state.artifactsByConversation[$state.currentConversationId] || [];
});

// Derived store: Selected artifact
export const selectedArtifact = derived(
	[claudeArtifacts, artifacts],
	([$state, $artifacts]) => {
		if ($artifacts.length === 0) return null;
		return $artifacts[$state.selectedArtifactIndex] || null;
	}
);

// Derived store: Panel open state
export const panelOpen = derived(claudeArtifacts, ($state) => $state.panelOpen);

// Derived store: View mode
export const viewMode = derived(claudeArtifacts, ($state) => $state.viewMode);

// Helper: Convert artifact type to API type
function mapArtifactTypeToApiType(type: string): string {
	const typeMap: Record<string, string> = {
		'text/html': 'html',
		'text/markdown': 'document',
		'text/mermaid': 'diagram',
		'text/latex': 'document',
		'text/csv': 'table',
		'image/svg+xml': 'diagram',
		'application/vnd.svelte.dashboard': 'component',
		'application/vnd.react': 'react',
		'application/vnd.chart': 'diagram',
		'application/vnd.code': 'code',
		'application/json': 'json'
	};
	return typeMap[type] || 'code';
}

// Helper: Convert API artifact to local artifact
function apiToLocalArtifact(apiArtifact: ApiArtifact): ExtendedArtifact {
	return {
		id: apiArtifact.id,
		identifier: apiArtifact.identifier || apiArtifact.id,
		type: apiArtifact.type as any,
		title: apiArtifact.name,
		content: apiArtifact.content,
		language: apiArtifact.language || undefined,
		createdAt: new Date(apiArtifact.created_at * 1000),
		version: apiArtifact.version,
		dbId: apiArtifact.id,
		projectId: apiArtifact.project_id,
		chatId: apiArtifact.chat_id,
		messageId: apiArtifact.message_id
	};
}

// Actions
export const claudeArtifactsActions = {
	/**
	 * Add artifact to current conversation (local state only)
	 */
	addArtifact(artifact: Artifact | ExtendedArtifact) {
		claudeArtifacts.update((state) => {
			if (!state.currentConversationId) {
				console.warn('No current conversation, cannot add artifact');
				return state;
			}

			const conversationId = state.currentConversationId;
			const existingArtifacts = [...(state.artifactsByConversation[conversationId] || [])];

			// Check if artifact with same identifier exists
			const existingIndex = existingArtifacts.findIndex(
				(a) => a.identifier === artifact.identifier
			);

			const extendedArtifact: ExtendedArtifact = {
				...artifact,
				chatId: conversationId,
				projectId: state.currentProjectId
			};

			if (existingIndex !== -1) {
				// Update existing artifact (increment version)
				extendedArtifact.version = existingArtifacts[existingIndex].version + 1;
				existingArtifacts[existingIndex] = extendedArtifact;
			} else {
				// Add new artifact
				existingArtifacts.push(extendedArtifact);
			}

			return {
				...state,
				artifactsByConversation: {
					...state.artifactsByConversation,
					[conversationId]: existingArtifacts
				},
				selectedArtifactIndex: existingArtifacts.length - 1,
				panelOpen: true
			};
		});
	},

	/**
	 * Add artifact and persist to DB
	 */
	async addArtifactWithPersist(
		artifact: Artifact | ExtendedArtifact,
		token: string,
		messageId?: string
	): Promise<ExtendedArtifact | null> {
		const state = get(claudeArtifacts);
		if (!state.currentConversationId) {
			console.warn('No current conversation, cannot add artifact');
			return null;
		}

		// First add to local state
		this.addArtifact(artifact);

		// Then persist to DB
		try {
			const form: ArtifactForm = {
				name: artifact.title,
				type: mapArtifactTypeToApiType(artifact.type),
				content: artifact.content,
				language: artifact.language,
				chat_id: state.currentConversationId,
				message_id: messageId,
				project_id: state.currentProjectId || undefined,
				identifier: artifact.identifier,
				contents: (artifact as ExtendedArtifact).contents
			};

			const saved = await createArtifactAPI(token, form);

			// Update local state with DB ID
			claudeArtifacts.update((s) => {
				const convId = s.currentConversationId;
				if (!convId) return s;

				const artifacts = s.artifactsByConversation[convId] || [];
				const idx = artifacts.findIndex((a) => a.identifier === artifact.identifier);
				if (idx !== -1) {
					artifacts[idx] = {
						...artifacts[idx],
						dbId: saved.id
					};
				}

				return {
					...s,
					artifactsByConversation: {
						...s.artifactsByConversation,
						[convId]: artifacts
					}
				};
			});

			return apiToLocalArtifact(saved);
		} catch (error) {
			console.error('Failed to persist artifact to DB:', error);
			return null;
		}
	},

	/**
	 * Set current conversation and load artifacts from DB
	 */
	setConversation(conversationId: string, projectId?: string | null) {
		claudeArtifacts.update((state) => ({
			...state,
			currentConversationId: conversationId,
			currentProjectId: projectId ?? null,
			selectedArtifactIndex: 0
		}));
	},

	/**
	 * Load artifacts from DB for current conversation
	 */
	async loadFromDB(token: string): Promise<void> {
		const state = get(claudeArtifacts);
		if (!state.currentConversationId) return;

		claudeArtifacts.update((s) => ({ ...s, loading: true }));

		try {
			const apiArtifacts = await getArtifactsByChat(token, state.currentConversationId);
			const localArtifacts = apiArtifacts.map(apiToLocalArtifact);

			claudeArtifacts.update((s) => ({
				...s,
				artifactsByConversation: {
					...s.artifactsByConversation,
					[state.currentConversationId!]: localArtifacts
				},
				loading: false
			}));
		} catch (error) {
			console.error('Failed to load artifacts from DB:', error);
			claudeArtifacts.update((s) => ({ ...s, loading: false }));
		}
	},

	/**
	 * Toggle view mode (preview <-> code)
	 */
	toggleViewMode() {
		claudeArtifacts.update((state) => ({
			...state,
			viewMode: state.viewMode === 'preview' ? 'code' : 'preview'
		}));
	},

	/**
	 * Set view mode explicitly
	 */
	setViewMode(mode: 'preview' | 'code') {
		claudeArtifacts.update((state) => ({
			...state,
			viewMode: mode
		}));
	},

	/**
	 * Open/close panel
	 */
	togglePanel() {
		claudeArtifacts.update((state) => ({
			...state,
			panelOpen: !state.panelOpen
		}));
	},

	/**
	 * Set panel state explicitly
	 */
	setPanelOpen(open: boolean) {
		claudeArtifacts.update((state) => ({
			...state,
			panelOpen: open
		}));
	},

	/**
	 * Select artifact by index
	 */
	selectArtifact(index: number) {
		claudeArtifacts.update((state) => {
			const conversationId = state.currentConversationId;
			if (!conversationId) return state;

			const artifacts = state.artifactsByConversation[conversationId] || [];
			if (index < 0 || index >= artifacts.length) return state;

			return {
				...state,
				selectedArtifactIndex: index
			};
		});
	},

	/**
	 * Navigate to previous artifact
	 */
	previousArtifact() {
		claudeArtifacts.update((state) => {
			const conversationId = state.currentConversationId;
			if (!conversationId) return state;

			const artifacts = state.artifactsByConversation[conversationId] || [];
			if (artifacts.length === 0) return state;

			const newIndex =
				state.selectedArtifactIndex > 0
					? state.selectedArtifactIndex - 1
					: artifacts.length - 1;

			return {
				...state,
				selectedArtifactIndex: newIndex
			};
		});
	},

	/**
	 * Navigate to next artifact
	 */
	nextArtifact() {
		claudeArtifacts.update((state) => {
			const conversationId = state.currentConversationId;
			if (!conversationId) return state;

			const artifacts = state.artifactsByConversation[conversationId] || [];
			if (artifacts.length === 0) return state;

			const newIndex =
				state.selectedArtifactIndex < artifacts.length - 1
					? state.selectedArtifactIndex + 1
					: 0;

			return {
				...state,
				selectedArtifactIndex: newIndex
			};
		});
	},

	/**
	 * Delete artifact by index (local state only)
	 */
	deleteArtifact(index: number) {
		claudeArtifacts.update((state) => {
			const conversationId = state.currentConversationId;
			if (!conversationId) return state;

			const artifacts = state.artifactsByConversation[conversationId] || [];
			if (index < 0 || index >= artifacts.length) return state;

			const updatedArtifacts = artifacts.filter((_, i) => i !== index);

			return {
				...state,
				artifactsByConversation: {
					...state.artifactsByConversation,
					[conversationId]: updatedArtifacts
				},
				selectedArtifactIndex: Math.min(state.selectedArtifactIndex, updatedArtifacts.length - 1),
				panelOpen: updatedArtifacts.length > 0
			};
		});
	},

	/**
	 * Delete artifact by index and from DB
	 */
	async deleteArtifactWithPersist(index: number, token: string): Promise<boolean> {
		const state = get(claudeArtifacts);
		const conversationId = state.currentConversationId;
		if (!conversationId) return false;

		const artifacts = state.artifactsByConversation[conversationId] || [];
		if (index < 0 || index >= artifacts.length) return false;

		const artifact = artifacts[index];

		// Delete from local state first
		this.deleteArtifact(index);

		// Delete from DB if it has a dbId
		if (artifact.dbId) {
			try {
				await deleteArtifactAPI(token, artifact.dbId);
				return true;
			} catch (error) {
				console.error('Failed to delete artifact from DB:', error);
				// Re-add to local state on failure
				this.addArtifact(artifact);
				return false;
			}
		}

		return true;
	},

	/**
	 * Clear all artifacts for current conversation
	 */
	clearArtifacts() {
		claudeArtifacts.update((state) => {
			const conversationId = state.currentConversationId;
			if (!conversationId) return state;

			return {
				...state,
				artifactsByConversation: {
					...state.artifactsByConversation,
					[conversationId]: []
				},
				selectedArtifactIndex: 0,
				panelOpen: false
			};
		});
	},

	/**
	 * Get artifact count for current conversation
	 */
	getArtifactCount(): number {
		const state = get(claudeArtifacts);
		if (!state.currentConversationId) return 0;
		const artifacts = state.artifactsByConversation[state.currentConversationId] || [];
		return artifacts.length;
	},

	/**
	 * Get all versions of artifact by identifier
	 */
	getArtifactVersions(identifier: string): Artifact[] {
		const state = get(claudeArtifacts);
		if (!state.currentConversationId) return [];

		const artifacts = state.artifactsByConversation[state.currentConversationId] || [];
		return artifacts.filter((a) => a.identifier === identifier);
	},

	/**
	 * Reset entire store to initial state (for New Chat)
	 */
	reset() {
		claudeArtifacts.set(initialState);
	}
};
