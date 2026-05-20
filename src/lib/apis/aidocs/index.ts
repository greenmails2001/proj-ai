/**
 * AI-Docs API Client for Open WebUI
 *
 * Provides type-safe API functions for:
 * - Folder tree navigation
 * - File content retrieval and download
 * - Document sync
 * - Search functionality
 * - Access control management
 */

import { WEBUI_API_BASE_URL } from '$lib/constants';

const AIDOCS_API = `${WEBUI_API_BASE_URL}/aidocs`;

// ==================== Types ====================

export interface Folder {
	id: string;
	code: string;
	name: string;
	name_vi?: string;
	description?: string;
	description_vi?: string;
	icon?: string;
	root_path: string;
	parent_id?: string;
	level: number;
	sort_order: number;
	is_session_folder: boolean;
	is_public: boolean;
	file_count: number;
	total_size: number;
	meta?: Record<string, unknown>;
	created_at?: string;
	updated_at?: string;
	synced_at?: string;
}

export interface FolderTreeNode {
	id: string;
	code: string;
	name: string;
	name_vi?: string;
	icon?: string;
	level: number;
	is_session_folder: boolean;
	file_count: number;
	children: FolderTreeNode[];
}

export interface File {
	id: string;
	folder_id: string;
	filename: string;
	title?: string;
	title_vi?: string;
	description?: string;
	file_path: string;
	file_type: string;
	file_extension?: string;
	mime_type?: string;
	preview_method: string;
	file_size: number;
	content_hash?: string;
	icon?: string;
	sort_order: number;
	is_public: boolean;
	view_count: number;
	download_count: number;
	meta?: Record<string, unknown>;
	created_at?: string;
	updated_at?: string;
	synced_at?: string;
}

export interface FolderDetail {
	folder: Folder;
	files: File[];
	subfolders: Folder[];
}

export interface AccessRule {
	id: string;
	resource_type: string;
	resource_id: string;
	target_type: string;
	target_id: string;
	access_level: string;
	valid_from?: string;
	valid_until?: string;
	created_at?: string;
	created_by?: string;
}

export interface AuditLog {
	id: number;
	event_type: string;
	resource_type?: string;
	resource_id?: string;
	resource_name?: string;
	actor_id?: string;
	actor_name?: string;
	actor_ip?: string;
	details?: Record<string, unknown>;
	was_successful: boolean;
	error_message?: string;
	created_at?: string;
}

export interface SyncResult {
	folders_created: number;
	folders_updated: number;
	files_created: number;
	files_updated: number;
	files_deleted: number;
	total_files: number;
	total_size: number;
	errors: string[];
	duration_ms: number;
}

export interface SearchResult {
	id: string;
	type: string;
	name: string;
	path: string;
	snippet?: string;
	icon?: string;
	file_type?: string;
	rank: number;
}

export interface FileContent {
	content: string;
	mime_type: string;
	file: File;
}

// ==================== API Helper ====================

async function apiRequest<T>(
	endpoint: string,
	token: string,
	options: RequestInit = {}
): Promise<T> {
	const response = await fetch(`${AIDOCS_API}${endpoint}`, {
		...options,
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			Authorization: `Bearer ${token}`,
			...options.headers
		}
	});

	if (!response.ok) {
		const error = await response.json().catch(() => ({ detail: 'Request failed' }));
		throw new Error(error.detail || 'Request failed');
	}

	return response.json();
}

// ==================== Sync API ====================

export const syncDocuments = async (token: string): Promise<SyncResult> => {
	return apiRequest('/sync', token, {
		method: 'POST'
	});
};

// ==================== Folder API ====================

export const getFolderTree = async (token: string): Promise<FolderTreeNode[]> => {
	return apiRequest('/folders/tree', token);
};

export const getFolders = async (
	token: string,
	parentId?: string
): Promise<{ items: Folder[]; total: number }> => {
	const params = new URLSearchParams();
	if (parentId) {
		params.append('parent_id', parentId);
	}
	const query = params.toString();
	return apiRequest(`/folders${query ? `?${query}` : ''}`, token);
};

export const getFolder = async (token: string, folderId: string): Promise<FolderDetail> => {
	return apiRequest(`/folders/${folderId}`, token);
};

export const getFolderByCode = async (token: string, code: string): Promise<FolderDetail> => {
	return apiRequest(`/folders/code/${code}`, token);
};

export const updateFolder = async (
	token: string,
	folderId: string,
	data: {
		name?: string;
		name_vi?: string;
		description?: string;
		icon?: string;
		is_public?: boolean;
	}
): Promise<Folder> => {
	const params = new URLSearchParams();
	if (data.name !== undefined) params.append('name', data.name);
	if (data.name_vi !== undefined) params.append('name_vi', data.name_vi);
	if (data.description !== undefined) params.append('description', data.description);
	if (data.icon !== undefined) params.append('icon', data.icon);
	if (data.is_public !== undefined) params.append('is_public', String(data.is_public));

	return apiRequest(`/folders/${folderId}?${params}`, token, {
		method: 'PUT'
	});
};

// ==================== File API ====================

export const getFile = async (token: string, fileId: string): Promise<File> => {
	return apiRequest(`/files/${fileId}`, token);
};

export const getFileContent = async (token: string, fileId: string): Promise<FileContent> => {
	return apiRequest(`/files/${fileId}/content`, token);
};

export const getFileContentUrl = (fileId: string): string => {
	return `${AIDOCS_API}/files/${fileId}/content`;
};

export const getFileDownloadUrl = (fileId: string): string => {
	return `${AIDOCS_API}/files/${fileId}/download`;
};

export const updateFile = async (
	token: string,
	fileId: string,
	data: {
		title?: string;
		title_vi?: string;
		description?: string;
		icon?: string;
		sort_order?: number;
		is_public?: boolean;
	}
): Promise<File> => {
	return apiRequest(`/files/${fileId}`, token, {
		method: 'PUT',
		body: JSON.stringify(data)
	});
};

// ==================== Search API ====================

export const searchDocuments = async (
	token: string,
	query: string,
	limit: number = 50
): Promise<{ items: SearchResult[]; total: number; query: string }> => {
	const params = new URLSearchParams();
	params.append('q', query);
	params.append('limit', String(limit));
	return apiRequest(`/search?${params}`, token);
};

// ==================== Access Control API ====================

export const checkAccess = async (
	token: string,
	resourceType: string,
	resourceId: string
): Promise<{ has_access: boolean; user_id: string }> => {
	const params = new URLSearchParams();
	params.append('resource_type', resourceType);
	params.append('resource_id', resourceId);
	return apiRequest(`/access/check?${params}`, token);
};

export const getFolderAccess = async (
	token: string,
	folderId: string
): Promise<AccessRule[]> => {
	return apiRequest(`/folders/${folderId}/access`, token);
};

export const setFolderAccess = async (
	token: string,
	folderId: string,
	targetType: string,
	targetId: string,
	accessLevel: string = 'view'
): Promise<AccessRule> => {
	const params = new URLSearchParams();
	params.append('target_type', targetType);
	params.append('target_id', targetId);
	params.append('access_level', accessLevel);
	return apiRequest(`/folders/${folderId}/access?${params}`, token, {
		method: 'PUT'
	});
};

export const deleteAccess = async (
	token: string,
	accessId: string
): Promise<{ status: string }> => {
	return apiRequest(`/access/${accessId}`, token, {
		method: 'DELETE'
	});
};

// ==================== Audit Log API ====================

export const getAuditLogs = async (
	token: string,
	options: {
		event_type?: string;
		resource_type?: string;
		actor_id?: string;
		page?: number;
		page_size?: number;
	} = {}
): Promise<{ items: AuditLog[]; total: number; page: number; page_size: number }> => {
	const params = new URLSearchParams();
	if (options.event_type) params.append('event_type', options.event_type);
	if (options.resource_type) params.append('resource_type', options.resource_type);
	if (options.actor_id) params.append('actor_id', options.actor_id);
	if (options.page) params.append('page', String(options.page));
	if (options.page_size) params.append('page_size', String(options.page_size));
	return apiRequest(`/audit?${params}`, token);
};

// ==================== Helper Functions ====================

/**
 * Get the appropriate preview component based on preview method
 */
export const getPreviewComponent = (previewMethod: string): string => {
	const componentMap: Record<string, string> = {
		markdown_render: 'MarkdownPreview',
		html_iframe: 'HtmlPreview',
		office_preview: 'OfficePreview',
		univer_sheet: 'UniverPreview',
		cad_viewer: 'CadPreview',
		image_preview: 'ImagePreview',
		video_player: 'VideoPreview',
		download_only: 'DownloadOnly'
	};
	return componentMap[previewMethod] || 'DownloadOnly';
};

/**
 * Format file size for display
 */
export const formatFileSize = (bytes: number): string => {
	if (bytes === 0) return '0 B';
	const k = 1024;
	const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
	const i = Math.floor(Math.log(bytes) / Math.log(k));
	return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

/**
 * Get file icon based on type or extension
 */
export const getFileIcon = (file: File): string => {
	if (file.icon) return file.icon;

	const iconMap: Record<string, string> = {
		md: '📝',
		markdown: '📝',
		html: '🌐',
		htm: '🌐',
		pdf: '📕',
		docx: '📘',
		doc: '📘',
		xlsx: '📗',
		xls: '📗',
		csv: '📊',
		pptx: '📙',
		png: '🖼️',
		jpg: '🖼️',
		jpeg: '🖼️',
		gif: '🖼️',
		svg: '🎨',
		mp4: '🎬',
		webm: '🎬',
		json: '📋',
		xml: '📋',
		txt: '📄'
	};

	return iconMap[file.file_extension || ''] || '📄';
};

/**
 * Build breadcrumb path from folder path
 */
export const buildBreadcrumbs = (
	path: string
): Array<{ name: string; code: string }> => {
	if (!path || path === 'root') return [];

	const parts = path.split('/');
	const breadcrumbs: Array<{ name: string; code: string }> = [];
	let currentPath = '';

	for (const part of parts) {
		currentPath = currentPath ? `${currentPath}_${part}` : part;
		breadcrumbs.push({
			name: part.replace(/_/g, ' '),
			code: currentPath
		});
	}

	return breadcrumbs;
};
