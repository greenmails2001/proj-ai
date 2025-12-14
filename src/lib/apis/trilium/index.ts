/**
 * TriliumNext Notes API Client
 *
 * Hierarchical notes system with:
 * - Notebooks (top-level containers)
 * - Sections (tabs within notebooks)
 * - Pages (notes with cloning support)
 * - Attributes (labels and relations)
 * - Revisions (version history)
 * - Sharing (multi-user access control)
 */

import { WEBUI_API_BASE_URL } from '$lib/constants';

const TRILIUM_API = `${WEBUI_API_BASE_URL}/trilium`;

// ==================== Types ====================

export interface Notebook {
	id: string;
	user_id: string;
	title: string;
	description?: string;
	icon?: string;
	color?: string;
	position: number;
	is_deleted: boolean;
	is_pinned: boolean;
	meta?: Record<string, unknown>;
	created_at: number;
	updated_at: number;
}

export interface NotebookWithSections extends Notebook {
	sections: Section[];
}

export interface Section {
	id: string;
	notebook_id: string;
	title: string;
	color?: string;
	icon?: string;
	position: number;
	is_deleted: boolean;
	created_at: number;
	updated_at: number;
}

export interface SectionWithPages extends Section {
	pages: PageWithBranch[];
}

export interface Page {
	id: string;
	title: string;
	type: string;
	mime: string;
	icon?: string;  // Page icon (emoji or icon name)
	is_protected: boolean;
	is_deleted: boolean;
	is_pinned: boolean;
	created_by?: string;
	created_at: number;
	updated_at: number;
}

export interface PageBranch {
	id: string;
	page_id: string;
	section_id: string;
	parent_id?: string;
	prefix?: string;
	position: number;
	is_expanded: boolean;
	created_at: number;
	updated_at: number;
}

export interface PageWithBranch extends Page {
	branch?: PageBranch;
	content?: PageContent;
	children?: PageWithBranch[];
}

export interface PageContent {
	id: string;
	page_id: string;
	content_html?: string;
	content_json?: string;
	content_md?: string;
	search_text?: string;
	created_at: number;
}

export interface PageAttribute {
	id: string;
	page_id: string;
	type: 'label' | 'relation';
	name: string;
	value?: string;
	is_inheritable: boolean;
	position: number;
	created_at: number;
	updated_at: number;
}

export interface PageRevision {
	id: string;
	page_id: string;
	title: string;
	content_html?: string;
	content_json?: string;
	revision_num: number;
	created_by?: string;
	created_at: number;
}

export interface NotebookShare {
	id: string;
	notebook_id: string;
	user_id: string;
	permission: 'read' | 'write' | 'admin';
	shared_by?: string;
	created_at: number;
}

export interface SearchResult {
	page_id: string;
	title: string;
	snippet?: string;
	rank: number;
	notebook_id: string;
	notebook_title: string;
	section_id: string;
	section_title: string;
}

// ==================== Form Types ====================

export interface NotebookForm {
	title: string;
	description?: string;
	icon?: string;
	color?: string;
}

export interface SectionForm {
	notebook_id: string;
	title: string;
	color?: string;
	icon?: string;
}

export interface PageForm {
	section_id: string;
	title: string;
	type?: string;
	icon?: string;
	content_html?: string;
	content_md?: string;
	parent_id?: string;
}

export interface PageContentForm {
	content_html?: string;
	content_json?: string;
	content_md?: string;
}

export interface CloneForm {
	page_id: string;
	target_section_id: string;
	parent_id?: string;
	prefix?: string;
}

export interface MoveForm {
	branch_id: string;
	target_section_id: string;
	parent_id?: string;
	position?: number;
}

export interface AttributeForm {
	page_id: string;
	type: 'label' | 'relation';
	name: string;
	value?: string;
	is_inheritable?: boolean;
}

export interface ShareForm {
	notebook_id: string;
	user_id: string;
	permission: 'read' | 'write' | 'admin';
}

export interface SearchForm {
	query: string;
	notebook_id?: string;
	limit?: number;
}

// ==================== API Helper ====================

async function apiRequest<T>(
	endpoint: string,
	token: string,
	options: RequestInit = {}
): Promise<T> {
	const response = await fetch(`${TRILIUM_API}${endpoint}`, {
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

// ==================== Notebooks API ====================

export const getNotebooks = async (
	token: string,
	includeShared = true,
	includeDeleted = false
): Promise<Notebook[]> => {
	const params = new URLSearchParams();
	params.append('include_shared', String(includeShared));
	params.append('include_deleted', String(includeDeleted));
	return apiRequest(`/notebooks?${params}`, token);
};

export const createNotebook = async (token: string, form: NotebookForm): Promise<Notebook> => {
	return apiRequest('/notebooks', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const getNotebook = async (token: string, notebookId: string): Promise<NotebookWithSections> => {
	return apiRequest(`/notebooks/${notebookId}`, token);
};

export const updateNotebook = async (
	token: string,
	notebookId: string,
	form: Partial<NotebookForm>
): Promise<Notebook> => {
	return apiRequest(`/notebooks/${notebookId}`, token, {
		method: 'PUT',
		body: JSON.stringify(form)
	});
};

export const deleteNotebook = async (
	token: string,
	notebookId: string,
	hardDelete = false
): Promise<{ success: boolean }> => {
	const params = new URLSearchParams();
	params.append('hard_delete', String(hardDelete));
	return apiRequest(`/notebooks/${notebookId}?${params}`, token, {
		method: 'DELETE'
	});
};

// ==================== Notebook Sharing API ====================

export const shareNotebook = async (
	token: string,
	notebookId: string,
	form: ShareForm
): Promise<NotebookShare> => {
	return apiRequest(`/notebooks/${notebookId}/share`, token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const unshareNotebook = async (
	token: string,
	notebookId: string,
	targetUserId: string
): Promise<{ success: boolean }> => {
	return apiRequest(`/notebooks/${notebookId}/share/${targetUserId}`, token, {
		method: 'DELETE'
	});
};

// ==================== Sections API ====================

export const getSections = async (
	token: string,
	notebookId: string,
	includeDeleted = false
): Promise<Section[]> => {
	const params = new URLSearchParams();
	params.append('include_deleted', String(includeDeleted));
	return apiRequest(`/notebooks/${notebookId}/sections?${params}`, token);
};

export const createSection = async (token: string, form: SectionForm): Promise<Section> => {
	return apiRequest('/sections', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const getSection = async (token: string, sectionId: string): Promise<Section> => {
	return apiRequest(`/sections/${sectionId}`, token);
};

export const updateSection = async (
	token: string,
	sectionId: string,
	form: Partial<SectionForm>
): Promise<Section> => {
	return apiRequest(`/sections/${sectionId}`, token, {
		method: 'PUT',
		body: JSON.stringify(form)
	});
};

export const deleteSection = async (
	token: string,
	sectionId: string,
	hardDelete = false
): Promise<{ success: boolean }> => {
	const params = new URLSearchParams();
	params.append('hard_delete', String(hardDelete));
	return apiRequest(`/sections/${sectionId}?${params}`, token, {
		method: 'DELETE'
	});
};

// ==================== Pages API ====================

export const getPages = async (
	token: string,
	sectionId: string,
	parentId?: string
): Promise<PageWithBranch[]> => {
	const params = new URLSearchParams();
	if (parentId) {
		params.append('parent_id', parentId);
	}
	return apiRequest(`/sections/${sectionId}/pages?${params}`, token);
};

export const getPageTree = async (token: string, sectionId: string): Promise<PageWithBranch[]> => {
	return apiRequest(`/sections/${sectionId}/tree`, token);
};

export const getChildPages = async (
	token: string,
	parentPageId: string
): Promise<PageWithBranch[]> => {
	return apiRequest(`/pages/${parentPageId}/children`, token);
};

export const createPage = async (token: string, form: PageForm): Promise<PageWithBranch> => {
	return apiRequest('/pages', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const getPage = async (token: string, pageId: string): Promise<PageWithBranch> => {
	return apiRequest(`/pages/${pageId}`, token);
};

export const updatePage = async (
	token: string,
	pageId: string,
	form: Partial<PageForm>
): Promise<Page> => {
	return apiRequest(`/pages/${pageId}`, token, {
		method: 'PUT',
		body: JSON.stringify(form)
	});
};

export const updatePageContent = async (
	token: string,
	pageId: string,
	form: PageContentForm
): Promise<PageContent> => {
	return apiRequest(`/pages/${pageId}/content`, token, {
		method: 'PUT',
		body: JSON.stringify(form)
	});
};

// ==================== Page Cloning & Moving ====================

export const clonePage = async (token: string, form: CloneForm): Promise<PageBranch> => {
	return apiRequest('/pages/clone', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const movePage = async (token: string, form: MoveForm): Promise<PageBranch> => {
	return apiRequest('/pages/move', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const deleteBranch = async (
	token: string,
	branchId: string
): Promise<{ success: boolean }> => {
	return apiRequest(`/branches/${branchId}`, token, {
		method: 'DELETE'
	});
};

// ==================== Page Attributes ====================

export const getPageAttributes = async (
	token: string,
	pageId: string
): Promise<PageAttribute[]> => {
	return apiRequest(`/pages/${pageId}/attributes`, token);
};

export const createAttribute = async (
	token: string,
	form: AttributeForm
): Promise<PageAttribute> => {
	return apiRequest('/attributes', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const deleteAttribute = async (
	token: string,
	attributeId: string
): Promise<{ success: boolean }> => {
	return apiRequest(`/attributes/${attributeId}`, token, {
		method: 'DELETE'
	});
};

// ==================== Revisions ====================

export const getPageRevisions = async (
	token: string,
	pageId: string
): Promise<PageRevision[]> => {
	return apiRequest(`/pages/${pageId}/revisions`, token);
};

export const restoreRevision = async (
	token: string,
	pageId: string,
	revisionId: string
): Promise<PageContent> => {
	return apiRequest(`/pages/${pageId}/revisions/${revisionId}/restore`, token, {
		method: 'POST'
	});
};

// ==================== Search ====================

export const searchPages = async (token: string, form: SearchForm): Promise<SearchResult[]> => {
	return apiRequest('/search', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

// ==================== AI Features ====================

export interface AISummarizeForm {
	page_id: string;
	content: string;
	title?: string;
}

export interface AIAskForm {
	page_id: string;
	content: string;
	question: string;
}

export interface AIRelatedForm {
	page_id: string;
	content: string;
	limit?: number;
}

export interface AITagsForm {
	page_id: string;
	content: string;
	title?: string;
}

export interface RelatedPage {
	page_id: string;
	title: string;
	similarity: number;
	snippet?: string;
	notebook_title?: string;
	section_title?: string;
}

export const aiSummarize = async (
	token: string,
	form: AISummarizeForm
): Promise<{ summary: string }> => {
	return apiRequest('/ai/summarize', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const aiAsk = async (
	token: string,
	form: AIAskForm
): Promise<{ answer: string }> => {
	return apiRequest('/ai/ask', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const aiRelated = async (
	token: string,
	form: AIRelatedForm
): Promise<{ pages: RelatedPage[] }> => {
	return apiRequest('/ai/related', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

export const aiSuggestTags = async (
	token: string,
	form: AITagsForm
): Promise<{ tags: string[] }> => {
	return apiRequest('/ai/tags', token, {
		method: 'POST',
		body: JSON.stringify(form)
	});
};

// ==================
// User State (Open Tabs)
// ==================

export interface OpenTab {
	id: string;
	pageId: string;
	notebookId: string;
	sectionId: string;
	title: string;
	icon?: string;
}

export interface UserState {
	id: string;
	user_id: string;
	open_tabs: OpenTab[];
	active_tab_id: string | null;
	sidebar_collapsed: boolean;
	last_notebook_id: string | null;
	last_section_id: string | null;
	created_at: number;
	updated_at: number;
}

export interface UserStateUpdateForm {
	open_tabs?: OpenTab[];
	active_tab_id?: string | null;
	sidebar_collapsed?: boolean;
	last_notebook_id?: string | null;
	last_section_id?: string | null;
}

export const getUserState = async (token: string): Promise<UserState | null> => {
	return apiRequest('/user/state', token);
};

export const updateUserState = async (
	token: string,
	form: UserStateUpdateForm
): Promise<UserState> => {
	return apiRequest('/user/state', token, {
		method: 'PUT',
		body: JSON.stringify(form)
	});
};

export const clearUserState = async (token: string): Promise<{ status: string; message: string }> => {
	return apiRequest('/user/state', token, {
		method: 'DELETE'
	});
};

// ==================== Content Chunking API ====================

export interface PageMeta {
	id: string;
	title: string;
	icon?: string;
	total_chunks: number;
	total_size: number;
	preview_html: string;
	is_chunked: boolean;
	cache_version: number;
	updated_at: number;
}

export interface ContentChunk {
	index: number;
	type: string;
	html: string;
	size: number;
}

export interface ChunksResponse {
	page_id: string;
	chunks: ContentChunk[];
	has_more: boolean;
	next_index: number;
	cache_version: number;
}

export interface FullContentResponse {
	page_id: string;
	html: string;
	json?: string;
	md?: string;
	from_cache: boolean;
	cache_version: number;
}

export const getPageMeta = async (token: string, pageId: string): Promise<PageMeta> => {
	return apiRequest(`/pages/${pageId}/meta`, token);
};

export const getPageChunks = async (
	token: string,
	pageId: string,
	start = 0,
	count = 3
): Promise<ChunksResponse> => {
	const params = new URLSearchParams();
	params.append('start', String(start));
	params.append('count', String(count));
	return apiRequest(`/pages/${pageId}/chunks?${params}`, token);
};

export const getPageFullContent = async (token: string, pageId: string): Promise<FullContentResponse> => {
	return apiRequest(`/pages/${pageId}/content/full`, token);
};

export const invalidatePageCache = async (
	token: string,
	pageId: string
): Promise<{ success: boolean; message: string }> => {
	return apiRequest(`/pages/${pageId}/cache/invalidate`, token, {
		method: 'POST'
	});
};
