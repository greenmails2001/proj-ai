/**
 * Artifacts API Client
 *
 * API client for managing artifacts and their sub-block contents.
 * Supports CRUD operations for both artifacts and artifact contents.
 */

import { WEBUI_API_BASE_URL } from '$lib/constants';

// Types
export interface ArtifactContent {
	id: string;
	artifact_id: string;
	content_type: 'mermaid' | 'code' | 'html' | 'svg' | 'json' | 'markdown' | 'text';
	title: string | null;
	content: string;
	language: string | null;
	line_count: number;
	order_index: number;
	is_collapsed: boolean;
	step_id: number | null;
	step_name: string | null;
	created_at: number;
	updated_at: number;
}

export interface ArtifactContentForm {
	content_type: 'mermaid' | 'code' | 'html' | 'svg' | 'json' | 'markdown' | 'text';
	title?: string;
	content: string;
	language?: string;
	order_index?: number;
	is_collapsed?: boolean;
	step_id?: number;
	step_name?: string;
}

export interface Artifact {
	id: string;
	owner_id: string;
	name: string;
	description: string | null;
	type: string;
	language: string | null;
	content: string;
	usage_count: number;
	created_at: number;
	updated_at: number;
	category: string | null;
	tags: string[] | null;
	chat_id: string | null;
	message_id: string | null;
	version: number;
	is_system: boolean;
	is_starred: boolean;
	preview_url: string | null;
	project_id: string | null;
	identifier: string | null;
	contents: ArtifactContent[];
}

export interface ArtifactForm {
	name: string;
	description?: string;
	type: string;
	language?: string;
	content: string;
	category?: string;
	tags?: string[];
	chat_id?: string;
	message_id?: string;
	is_system?: boolean;
	is_starred?: boolean;
	preview_url?: string;
	project_id?: string;
	identifier?: string;
	contents?: ArtifactContentForm[];
}

// Artifact CRUD

export const getArtifacts = async (
	token: string,
	options?: {
		is_system?: boolean;
		category?: string;
		is_starred?: boolean;
		chat_id?: string;
		search?: string;
		skip?: number;
		limit?: number;
	}
): Promise<Artifact[]> => {
	const params = new URLSearchParams();
	if (options?.is_system !== undefined) params.append('is_system', String(options.is_system));
	if (options?.category) params.append('category', options.category);
	if (options?.is_starred !== undefined) params.append('is_starred', String(options.is_starred));
	if (options?.chat_id) params.append('chat_id', options.chat_id);
	if (options?.search) params.append('search', options.search);
	if (options?.skip !== undefined) params.append('skip', String(options.skip));
	if (options?.limit !== undefined) params.append('limit', String(options.limit));

	const queryString = params.toString();
	const url = `${WEBUI_API_BASE_URL}/artifacts${queryString ? `?${queryString}` : ''}`;

	const res = await fetch(url, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to fetch artifacts');
	}

	return res.json();
};

export const getArtifactById = async (token: string, artifactId: string): Promise<Artifact> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Artifact not found');
	}

	return res.json();
};

export const createArtifact = async (token: string, form: ArtifactForm): Promise<Artifact> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify(form)
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to create artifact');
	}

	return res.json();
};

export const updateArtifact = async (
	token: string,
	artifactId: string,
	form: Partial<ArtifactForm>
): Promise<Artifact> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}`, {
		method: 'PATCH',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify(form)
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to update artifact');
	}

	return res.json();
};

export const deleteArtifact = async (
	token: string,
	artifactId: string
): Promise<{ success: boolean; message: string }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}`, {
		method: 'DELETE',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to delete artifact');
	}

	return res.json();
};

export const toggleArtifactStar = async (
	token: string,
	artifactId: string,
	isStarred: boolean
): Promise<Artifact> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/star`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify({ is_starred: isStarred })
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to toggle star');
	}

	return res.json();
};

// Artifact Contents (Sub-blocks)

export const getArtifactContents = async (
	token: string,
	artifactId: string
): Promise<ArtifactContent[]> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to fetch artifact contents');
	}

	return res.json();
};

export const addArtifactContent = async (
	token: string,
	artifactId: string,
	form: ArtifactContentForm
): Promise<ArtifactContent> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify(form)
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to add content');
	}

	return res.json();
};

export const addArtifactContentsBatch = async (
	token: string,
	artifactId: string,
	contents: ArtifactContentForm[]
): Promise<ArtifactContent[]> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents/batch`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify(contents)
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to add contents');
	}

	return res.json();
};

export const getArtifactContentById = async (
	token: string,
	artifactId: string,
	contentId: string
): Promise<ArtifactContent> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents/${contentId}`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Content not found');
	}

	return res.json();
};

export const updateArtifactContent = async (
	token: string,
	artifactId: string,
	contentId: string,
	form: ArtifactContentForm
): Promise<ArtifactContent> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents/${contentId}`, {
		method: 'PATCH',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify(form)
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to update content');
	}

	return res.json();
};

export const deleteArtifactContent = async (
	token: string,
	artifactId: string,
	contentId: string
): Promise<{ success: boolean; message: string }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents/${contentId}`, {
		method: 'DELETE',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to delete content');
	}

	return res.json();
};

export const reorderArtifactContents = async (
	token: string,
	artifactId: string,
	contentIds: string[]
): Promise<{ success: boolean; message: string }> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/${artifactId}/contents/reorder`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify({ content_ids: contentIds })
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to reorder contents');
	}

	return res.json();
};

// Query by Chat/Project

export const getArtifactsByChat = async (
	token: string,
	chatId: string
): Promise<Artifact[]> => {
	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/chat/${chatId}/list`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to fetch artifacts by chat');
	}

	return res.json();
};

export const getArtifactsByProject = async (
	token: string,
	projectId: string,
	skip = 0,
	limit = 100
): Promise<Artifact[]> => {
	const params = new URLSearchParams({
		skip: String(skip),
		limit: String(limit)
	});

	const res = await fetch(`${WEBUI_API_BASE_URL}/artifacts/project/${projectId}/list?${params}`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	});

	if (!res.ok) {
		const error = await res.json();
		throw new Error(error.detail || 'Failed to fetch artifacts by project');
	}

	return res.json();
};
