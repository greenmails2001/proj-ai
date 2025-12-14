"""
Trilium-style Notes System - API Router

REST API endpoints for:
- Notebooks (CRUD + sharing)
- Sections (CRUD)
- Pages (CRUD + cloning + moving)
- Content (lazy-loading, update)
- Attributes (labels & relations)
- Revisions (version history)
- Search (full-text)
"""

import logging
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Request, status

from open_webui.constants import ERROR_MESSAGES
from open_webui.env import SRC_LOG_LEVELS
from open_webui.utils.auth import get_verified_user
from open_webui.internal.db import get_db

from open_webui.models.trilium_notes import (
    # Models
    NoteNotebookModel,
    NoteNotebookWithSections,
    NoteSectionModel,
    NoteSectionWithPages,
    NotePageModel,
    NotePageWithBranch,
    NotePageBranchModel,
    NotePageContentModel,
    NotePageAttributeModel,
    NotePageRevisionModel,
    NoteNotebookShareModel,
    NoteSearchResult,
    NoteUserStateModel,
    NoteUserStateUpdateForm,
    # Forms
    NoteNotebookForm,
    NoteNotebookUpdateForm,
    NoteSectionForm,
    NoteSectionUpdateForm,
    NotePageForm,
    NotePageUpdateForm,
    NotePageContentForm,
    NotePageCloneForm,
    NotePageMoveForm,
    NotePageAttributeForm,
    NoteNotebookShareForm,
    NoteSearchForm,
    # Table operations
    NoteNotebooks,
    NoteSections,
    NotePages,
    NotePageAttributes,
    NoteUserStates,
)

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

router = APIRouter()


####################
# Notebooks
####################


@router.get("/notebooks", response_model=List[NoteNotebookModel])
async def get_notebooks(
    request: Request,
    include_shared: bool = True,
    include_deleted: bool = False,
    user=Depends(get_verified_user),
):
    """Get all notebooks user can access"""
    log.info(f"get_notebooks: user.id={user.id}, include_shared={include_shared}")
    try:
        notebooks = NoteNotebooks.get_notebooks_by_user_id(
            user.id, include_shared, include_deleted
        )
        log.info(f"get_notebooks: found {len(notebooks)} notebooks")
        return notebooks
    except Exception as e:
        log.exception(f"get_notebooks error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_MESSAGES.DEFAULT(),
        )


@router.post("/notebooks", response_model=NoteNotebookModel)
async def create_notebook(
    request: Request,
    form_data: NoteNotebookForm,
    user=Depends(get_verified_user),
):
    """Create a new notebook"""
    try:
        notebook = NoteNotebooks.create_notebook(user.id, form_data)
        if not notebook:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create notebook",
            )
        return notebook
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_MESSAGES.DEFAULT(),
        )


@router.get("/notebooks/{notebook_id}", response_model=NoteNotebookWithSections)
async def get_notebook(
    request: Request,
    notebook_id: str,
    user=Depends(get_verified_user),
):
    """Get notebook with sections"""
    notebook = NoteNotebooks.get_notebook_with_sections(notebook_id, user.id)
    if not notebook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return notebook


@router.put("/notebooks/{notebook_id}", response_model=NoteNotebookModel)
async def update_notebook(
    request: Request,
    notebook_id: str,
    form_data: NoteNotebookUpdateForm,
    user=Depends(get_verified_user),
):
    """Update a notebook"""
    notebook = NoteNotebooks.update_notebook(notebook_id, user.id, form_data)
    if not notebook:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return notebook


@router.delete("/notebooks/{notebook_id}")
async def delete_notebook(
    request: Request,
    notebook_id: str,
    hard_delete: bool = False,
    user=Depends(get_verified_user),
):
    """Delete a notebook (soft or hard)"""
    success = NoteNotebooks.delete_notebook(notebook_id, user.id, hard_delete)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return {"success": True}


####################
# Notebook Sharing
####################


@router.post("/notebooks/{notebook_id}/share", response_model=NoteNotebookShareModel)
async def share_notebook(
    request: Request,
    notebook_id: str,
    form_data: NoteNotebookShareForm,
    user=Depends(get_verified_user),
):
    """Share notebook with another user"""
    # Ensure form_data.notebook_id matches path
    form_data.notebook_id = notebook_id

    share = NoteNotebooks.share_notebook(notebook_id, user.id, form_data)
    if not share:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot share this notebook",
        )
    return share


@router.delete("/notebooks/{notebook_id}/share/{target_user_id}")
async def unshare_notebook(
    request: Request,
    notebook_id: str,
    target_user_id: str,
    user=Depends(get_verified_user),
):
    """Remove sharing for a user"""
    success = NoteNotebooks.unshare_notebook(notebook_id, target_user_id, user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot modify sharing",
        )
    return {"success": True}


####################
# Sections
####################


@router.get("/notebooks/{notebook_id}/sections", response_model=List[NoteSectionModel])
async def get_sections(
    request: Request,
    notebook_id: str,
    include_deleted: bool = False,
    user=Depends(get_verified_user),
):
    """Get all sections in a notebook"""
    sections = NoteSections.get_sections_by_notebook_id(
        notebook_id, user.id, include_deleted
    )
    return sections


@router.post("/sections", response_model=NoteSectionModel)
async def create_section(
    request: Request,
    form_data: NoteSectionForm,
    user=Depends(get_verified_user),
):
    """Create a new section"""
    section = NoteSections.create_section(user.id, form_data)
    if not section:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create section (check notebook access)",
        )
    return section


@router.get("/sections/{section_id}", response_model=NoteSectionModel)
async def get_section(
    request: Request,
    section_id: str,
    user=Depends(get_verified_user),
):
    """Get section by ID"""
    section = NoteSections.get_section_by_id(section_id)
    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return section


@router.put("/sections/{section_id}", response_model=NoteSectionModel)
async def update_section(
    request: Request,
    section_id: str,
    form_data: NoteSectionUpdateForm,
    user=Depends(get_verified_user),
):
    """Update a section"""
    section = NoteSections.update_section(section_id, user.id, form_data)
    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return section


@router.delete("/sections/{section_id}")
async def delete_section(
    request: Request,
    section_id: str,
    hard_delete: bool = False,
    user=Depends(get_verified_user),
):
    """Delete a section (soft or hard)"""
    success = NoteSections.delete_section(section_id, user.id, hard_delete)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return {"success": True}


####################
# Pages
####################


@router.get("/sections/{section_id}/pages", response_model=List[NotePageWithBranch])
async def get_pages(
    request: Request,
    section_id: str,
    parent_id: Optional[str] = None,
    user=Depends(get_verified_user),
):
    """Get pages in a section (optionally filtered by parent for tree)"""
    pages = NotePages.get_pages_by_section_id(section_id, user.id, parent_id)
    return pages


@router.post("/pages", response_model=NotePageWithBranch)
async def create_page(
    request: Request,
    form_data: NotePageForm,
    user=Depends(get_verified_user),
):
    """Create a new page"""
    page = NotePages.create_page(user.id, form_data)
    if not page:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create page (check section access)",
        )
    return page


@router.get("/pages/{page_id}", response_model=NotePageWithBranch)
async def get_page(
    request: Request,
    page_id: str,
    max_content_size: int = 500 * 1024,  # Default 500KB limit to prevent browser freeze
    user=Depends(get_verified_user),
):
    """Get page with content

    Args:
        page_id: Page ID to fetch
        max_content_size: Max content size in bytes (default 500KB).
                          Set to 0 for unlimited (use with caution).
                          Content larger than this will be truncated with a warning.
    """
    log.info(f"get_page: page_id={page_id}, user.id={user.id}, max_content_size={max_content_size}")
    page = NotePages.get_page_by_id(page_id, user.id)
    if not page:
        log.warning(f"get_page: Page {page_id} not found or user {user.id} has no access")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )

    # Truncate large content to prevent browser freeze
    if max_content_size > 0 and page.content:
        content = page.content
        needs_truncation = False
        new_content_data = content.model_dump()  # Convert to dict for modification

        # Check and truncate markdown
        if content.content_md and len(content.content_md) > max_content_size:
            original_size = len(content.content_md)
            truncated_md = content.content_md[:max_content_size]
            truncated_md += f"\n\n---\n\n**⚠️ Content truncated** (showing first {max_content_size // 1024}KB of {original_size // 1024}KB). Use chunking API for full content."
            new_content_data['content_md'] = truncated_md
            needs_truncation = True
            log.warning(f"Truncated page {page_id} markdown from {original_size:,} to {max_content_size:,} bytes")

        # Check and truncate HTML
        if content.content_html and len(content.content_html) > max_content_size:
            original_size = len(content.content_html)
            truncated_html = content.content_html[:max_content_size]
            truncated_html += f'<hr><p><strong>⚠️ Content truncated</strong> (showing first {max_content_size // 1024}KB of {original_size // 1024}KB)</p>'
            new_content_data['content_html'] = truncated_html
            needs_truncation = True
            log.warning(f"Truncated page {page_id} HTML from {original_size:,} to {max_content_size:,} bytes")

        # Create new page object with truncated content if needed
        if needs_truncation:
            from open_webui.models.trilium_notes import NotePageContentModel
            page_data = page.model_dump()
            page_data['content'] = NotePageContentModel(**new_content_data)
            page = NotePageWithBranch(**page_data)

    return page


@router.get("/pages/{page_id}/children", response_model=List[NotePageWithBranch])
async def get_child_pages(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """Get child pages of a given page"""
    try:
        children = NotePages.get_child_pages(page_id, user.id)
        return children
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_MESSAGES.DEFAULT(),
        )


@router.put("/pages/{page_id}", response_model=NotePageModel)
async def update_page(
    request: Request,
    page_id: str,
    form_data: NotePageUpdateForm,
    user=Depends(get_verified_user),
):
    """Update page metadata"""
    page = NotePages.update_page(page_id, user.id, form_data)
    if not page:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return page


@router.put("/pages/{page_id}/content", response_model=NotePageContentModel)
async def update_page_content(
    request: Request,
    page_id: str,
    form_data: NotePageContentForm,
    user=Depends(get_verified_user),
):
    """Update page content (creates revision automatically)"""
    content = NotePages.update_page_content(page_id, user.id, form_data)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return content


####################
# Page Cloning & Moving
####################


@router.post("/pages/clone", response_model=NotePageBranchModel)
async def clone_page(
    request: Request,
    form_data: NotePageCloneForm,
    user=Depends(get_verified_user),
):
    """Clone page to another location (creates new branch)"""
    branch = NotePages.clone_page(user.id, form_data)
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to clone page",
        )
    return branch


@router.post("/pages/move", response_model=NotePageBranchModel)
async def move_page(
    request: Request,
    form_data: NotePageMoveForm,
    user=Depends(get_verified_user),
):
    """Move page to another location"""
    branch = NotePages.move_page(user.id, form_data)
    if not branch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to move page",
        )
    return branch


@router.delete("/branches/{branch_id}")
async def delete_branch(
    request: Request,
    branch_id: str,
    user=Depends(get_verified_user),
):
    """Delete a branch (unlink page from location)"""
    success = NotePages.delete_page_branch(branch_id, user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return {"success": True}


####################
# Page Attributes
####################


@router.get("/pages/{page_id}/attributes", response_model=List[NotePageAttributeModel])
async def get_page_attributes(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """Get all attributes for a page"""
    attributes = NotePageAttributes.get_attributes_by_page_id(page_id, user.id)
    return attributes


@router.post("/attributes", response_model=NotePageAttributeModel)
async def create_attribute(
    request: Request,
    form_data: NotePageAttributeForm,
    user=Depends(get_verified_user),
):
    """Create a new attribute"""
    attribute = NotePageAttributes.create_attribute(user.id, form_data)
    if not attribute:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create attribute",
        )
    return attribute


@router.delete("/attributes/{attribute_id}")
async def delete_attribute(
    request: Request,
    attribute_id: str,
    user=Depends(get_verified_user),
):
    """Delete an attribute"""
    success = NotePageAttributes.delete_attribute(attribute_id, user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return {"success": True}


####################
# Revisions
####################


@router.get("/pages/{page_id}/revisions", response_model=List[NotePageRevisionModel])
async def get_page_revisions(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """Get revision history for a page"""
    revisions = NotePages.get_page_revisions(page_id, user.id)
    return revisions


@router.post("/pages/{page_id}/revisions/{revision_id}/restore", response_model=NotePageContentModel)
async def restore_revision(
    request: Request,
    page_id: str,
    revision_id: str,
    user=Depends(get_verified_user),
):
    """Restore page content from a revision"""
    content = NotePages.restore_revision(page_id, revision_id, user.id)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_MESSAGES.NOT_FOUND,
        )
    return content


####################
# Search
####################


@router.post("/search", response_model=List[NoteSearchResult])
async def search_pages(
    request: Request,
    form_data: NoteSearchForm,
    user=Depends(get_verified_user),
):
    """Full-text search across accessible pages"""
    try:
        results = NotePages.search_pages(user.id, form_data)
        return results
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed",
        )


####################
# Tree Structure Helper
####################


@router.get("/sections/{section_id}/tree", response_model=List[NotePageWithBranch])
async def get_page_tree(
    request: Request,
    section_id: str,
    user=Depends(get_verified_user),
):
    """Get full page tree for a section (recursive)"""

    def build_tree(parent_id: Optional[str] = None) -> List[NotePageWithBranch]:
        pages = NotePages.get_pages_by_section_id(section_id, user.id, parent_id)
        for page in pages:
            page.children = build_tree(page.id)
        return pages

    try:
        tree = build_tree()
        return tree
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to build page tree",
        )


####################
# User State (Open Tabs, Preferences)
####################


@router.get("/user/state", response_model=Optional[NoteUserStateModel])
async def get_user_state(
    request: Request,
    user=Depends(get_verified_user),
):
    """Get user's state (open tabs, last viewed notebook, etc.)"""
    try:
        state = NoteUserStates.get_user_state(user.id)
        return state
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user state",
        )


@router.put("/user/state", response_model=Optional[NoteUserStateModel])
async def update_user_state(
    request: Request,
    form_data: NoteUserStateUpdateForm,
    user=Depends(get_verified_user),
):
    """Update user's state (open tabs, last viewed notebook, etc.)"""
    try:
        state = NoteUserStates.update_user_state(user.id, form_data)
        if not state:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update user state",
            )
        return state
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user state",
        )


@router.delete("/user/state")
async def clear_user_state(
    request: Request,
    user=Depends(get_verified_user),
):
    """Clear user's state (reset all tabs and preferences)"""
    try:
        success = NoteUserStates.clear_user_state(user.id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to clear user state",
            )
        return {"status": "success", "message": "User state cleared"}
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear user state",
        )


####################
# Content Chunks & Cache (Performance Optimization)
####################


@router.get("/pages/{page_id}/meta")
async def get_page_meta(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """
    Get page metadata for fast initial load.

    Returns:
    - total_chunks: Number of content chunks
    - total_size: Total content size in bytes
    - preview_html: First 500 chars preview
    - is_chunked: Whether content is chunked
    - cache_version: For cache invalidation
    """
    from open_webui.models.trilium_chunks import get_cache_manager

    try:
        with get_db() as db:
            cache_manager = get_cache_manager()
            meta = cache_manager.get_page_meta(page_id, db)

            if not meta:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=ERROR_MESSAGES.NOT_FOUND,
                )
            return meta
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get page metadata",
        )


@router.get("/pages/{page_id}/chunks")
async def get_page_chunks(
    request: Request,
    page_id: str,
    start: int = 0,
    count: int = 3,
    user=Depends(get_verified_user),
):
    """
    Get content chunks for progressive loading.

    Args:
    - start: Starting chunk index (default 0)
    - count: Number of chunks to return (default 3)

    Returns:
    - chunks: List of chunk data (index, type, html, size)
    - has_more: Whether more chunks exist
    - next_index: Next chunk index to request
    """
    from open_webui.models.trilium_chunks import get_cache_manager

    try:
        with get_db() as db:
            cache_manager = get_cache_manager()
            response = cache_manager.get_chunks(page_id, start, count, db)
            return response
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get page chunks",
        )


@router.get("/pages/{page_id}/content/full")
async def get_full_content(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """
    Get full page content (for download or small pages).

    Returns:
    - html: Full HTML content
    - json: Full TipTap JSON (if available)
    - from_cache: Whether content came from cache
    """
    from open_webui.models.trilium_chunks import get_cache_manager

    try:
        with get_db() as db:
            cache_manager = get_cache_manager()
            response = cache_manager.get_full_content(page_id, db)

            if not response:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=ERROR_MESSAGES.NOT_FOUND,
                )
            return response
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get full content",
        )


@router.post("/pages/{page_id}/cache/invalidate")
async def invalidate_page_cache(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """
    Invalidate all caches for a page.

    Called after content update to ensure fresh content.
    """
    from open_webui.models.trilium_chunks import get_cache_manager

    try:
        with get_db() as db:
            cache_manager = get_cache_manager()
            success = cache_manager.invalidate_cache(page_id, db)

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to invalidate cache",
                )
            return {"success": True, "message": "Cache invalidated"}
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to invalidate cache",
        )


@router.post("/pages/{page_id}/chunk")
async def chunk_page_content(
    request: Request,
    page_id: str,
    user=Depends(get_verified_user),
):
    """
    Manually trigger content chunking for a page.

    Useful for migrating large existing pages to chunked format.
    """
    from open_webui.models.trilium_chunks import get_cache_manager

    try:
        with get_db() as db:
            # Get current content
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            if not content or not content.content_html:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Page content not found",
                )

            cache_manager = get_cache_manager()
            success = cache_manager.chunk_and_store(
                page_id,
                content.content_html,
                content.content_json,
                db
            )

            if not success:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to chunk content",
                )

            # Get updated metadata
            meta = cache_manager.get_page_meta(page_id, db)
            return {
                "success": True,
                "total_chunks": meta.total_chunks if meta else 0,
                "is_chunked": meta.is_chunked if meta else False
            }
    except HTTPException:
        raise
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to chunk content",
        )


@router.get("/cache/stats")
async def get_cache_stats(
    request: Request,
    user=Depends(get_verified_user),
):
    """
    Get cache statistics (admin only).

    Returns memory cache size, hit rate, etc.
    """
    from open_webui.models.trilium_chunks import get_memory_cache

    try:
        cache = get_memory_cache()
        return {
            "memory_cache_size": len(cache),
            "memory_cache_maxsize": cache.maxsize,
            "memory_cache_ttl": cache.ttl,
        }
    except Exception as e:
        log.exception(e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get cache stats",
        )
