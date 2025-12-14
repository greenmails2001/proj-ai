import { WEBUI_API_BASE_URL } from '$lib/constants';

/**
 * RAGFlow API Client
 * Provides TypeScript functions for RAGFlow document management
 */

// ========== Types ==========

export interface Dataset {
	id: string;
	name: string;
	description: string;
	chunk_num: number;
	document_num: number;
	created_at?: string | null;
	// Progress tracking fields
	upload_progress: number; // 0-100
	chunk_progress: number; // 0-100
	total_tokens: number;
}

export interface Document {
	id: string;
	name: string;
	status: 'UNSTART' | 'RUNNING' | 'DONE' | 'FAIL';
	size: number;
	chunks: number;
	tokens: number;
	progress: number;
	message: string;
	created_at?: string | null;
	updated_at?: string | null;
	// NEW: Progress tracking fields
	upload_progress: number; // 0-100
	chunk_progress: number; // 0-100
	parsing_status: 'PENDING' | 'UPLOADING' | 'PARSING' | 'CHUNKING' | 'COMPLETE' | 'FAILED';
}

export interface SearchResult {
	document_id: string;
	document_name: string;
	chunk_id: string;
	content: string;
	similarity: number;
}

export interface UploadResponse {
	document_id: string;
	status: string;
	message: string;
	name: string;
}

export interface HealthStatus {
	status: 'healthy' | 'unhealthy' | 'error';
	ragflow_url: string;
	code?: number;
	error?: string;
}

export interface RAGFlowConfig {
	public_url: string;
	api_url: string;
}

// ========== API Functions ==========

/**
 * Get RAGFlow configuration (public URL for web UI)
 */
export const getConfig = async (token: string): Promise<RAGFlowConfig> => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/config`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to fetch config';
			console.error(err);
			return { public_url: 'https://ai.hbcg.vn:19080', api_url: '' };
		});

	if (error) {
		console.warn('Using default RAGFlow URL');
	}

	return res;
};

/**
 * Get all RAGFlow datasets
 */
export const getDatasets = async (token: string) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/datasets`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to fetch datasets';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Upload document to RAGFlow dataset
 */
export const uploadDocument = async (token: string, datasetId: string, file: File) => {
	const formData = new FormData();
	formData.append('file', file);

	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/datasets/${datasetId}/upload`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		},
		body: formData
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to upload document';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Get all documents in dataset
 */
export const getDocuments = async (token: string, datasetId: string) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/datasets/${datasetId}/documents`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to fetch documents';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Get document progress (real-time)
 */
export const getDocumentProgress = async (
	token: string,
	datasetId: string,
	documentId: string
): Promise<Document> => {
	let error = null;

	const res = await fetch(
		`${WEBUI_API_BASE_URL}/ragflow/datasets/${datasetId}/documents/${documentId}/progress`,
		{
			method: 'GET',
			headers: {
				Accept: 'application/json',
				authorization: `Bearer ${token}`
			}
		}
	)
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to fetch document progress';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Delete document from dataset
 */
export const deleteDocument = async (token: string, datasetId: string, documentId: string) => {
	let error = null;

	const res = await fetch(
		`${WEBUI_API_BASE_URL}/ragflow/datasets/${datasetId}/documents/${documentId}`,
		{
			method: 'DELETE',
			headers: {
				Accept: 'application/json',
				authorization: `Bearer ${token}`
			}
		}
	)
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to delete document';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Search documents in dataset
 */
export const searchDocuments = async (
	token: string,
	datasetId: string,
	query: string,
	topK: number = 5,
	similarityThreshold: number = 0.2
) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/datasets/${datasetId}/search`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			authorization: `Bearer ${token}`
		},
		body: JSON.stringify({
			query,
			top_k: topK,
			similarity_threshold: similarityThreshold
		})
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err.detail || err.message || 'Failed to search documents';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

/**
 * Check RAGFlow service health
 */
export const checkHealth = async (token: string) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/ragflow/health`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			authorization: `Bearer ${token}`
		}
	})
		.then(async (res) => {
			// Health endpoint may return data even on non-200
			return res.json();
		})
		.catch((err) => {
			error = err.message || 'Failed to check health';
			console.error(err);
			return { status: 'error', error: error, ragflow_url: '' };
		});

	return res;
};
