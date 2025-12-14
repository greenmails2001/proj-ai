"""
Trilium Content Chunks - Models and Logic

Provides:
- NotePageChunk: Store content in chunks for progressive loading
- NoteContentCache: Database-level cache for rendered content
- ContentChunker: Split large content into chunks
- ContentCacheManager: Multi-layer caching (memory + DB)
"""

import logging
import time
import uuid
import re
from typing import Optional, List, Dict, Any
from functools import lru_cache
from cachetools import TTLCache

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Column, String, Text, Integer, BigInteger, Boolean
from sqlalchemy.orm import Session

from open_webui.internal.db import Base, get_db
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS["MODELS"])

# Constants
CHUNK_THRESHOLD = 10 * 1024  # 10KB - content larger than this gets chunked
MAX_CHUNK_SIZE = 5 * 1024    # 5KB - maximum size per chunk
PREVIEW_LENGTH = 500          # Characters for preview
CACHE_TTL = 15 * 60          # 15 minutes memory cache
CACHE_MAX_SIZE = 500         # Max cached pages in memory


####################
# SQLAlchemy Models
####################


class NotePageChunk(Base):
    """Individual content chunk for a page"""

    __tablename__ = "note_page_chunk"

    id = Column(String(36), primary_key=True)
    page_id = Column(String(36), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False, default=0)
    chunk_type = Column(String(20), default="text")  # text, code, table, image
    content_html = Column(Text, nullable=True)
    content_json = Column(Text, nullable=True)
    content_size = Column(Integer, default=0)
    search_text = Column(Text, nullable=True)

    created_at = Column(BigInteger, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class NoteContentCache(Base):
    """Database-level cache for full rendered content"""

    __tablename__ = "note_content_cache"

    page_id = Column(String(36), primary_key=True)
    full_html = Column(Text, nullable=True)
    full_json = Column(Text, nullable=True)
    cache_version = Column(Integer, default=1)
    cached_at = Column(BigInteger, nullable=False)
    expires_at = Column(BigInteger, nullable=False)


####################
# Pydantic Models
####################


class ChunkModel(BaseModel):
    """Single chunk data"""
    model_config = ConfigDict(from_attributes=True)

    id: str
    page_id: str
    chunk_index: int
    chunk_type: str = "text"
    content_html: Optional[str] = None
    content_json: Optional[str] = None
    content_size: int = 0
    search_text: Optional[str] = None
    created_at: int
    updated_at: int


class ChunkResponse(BaseModel):
    """Response for chunk API"""
    index: int
    type: str
    html: Optional[str] = None
    size: int = 0


class ChunksListResponse(BaseModel):
    """Response for chunks list API"""
    page_id: str
    chunks: List[ChunkResponse]
    has_more: bool = False
    next_index: Optional[int] = None
    cache_version: int = 1


class PageMetaResponse(BaseModel):
    """Page metadata for fast initial load"""
    id: str
    title: str
    total_chunks: int = 1
    total_size: int = 0
    preview_html: Optional[str] = None
    is_chunked: bool = False
    cache_version: int = 1
    updated_at: int


class FullContentResponse(BaseModel):
    """Full content response"""
    page_id: str
    html: Optional[str] = None
    md: Optional[str] = None  # Markdown content for editor
    json: Optional[str] = None
    from_cache: bool = False
    cache_version: int = 1


####################
# Content Chunker
####################


class ContentChunker:
    """Split large content into chunks at logical boundaries"""

    def __init__(
        self,
        threshold: int = CHUNK_THRESHOLD,
        max_chunk_size: int = MAX_CHUNK_SIZE
    ):
        self.threshold = threshold
        self.max_chunk_size = max_chunk_size

    def should_chunk(self, content: str) -> bool:
        """Check if content should be chunked"""
        if not content:
            return False
        return len(content.encode('utf-8')) > self.threshold

    def chunk_content(self, html: str) -> List[Dict[str, Any]]:
        """
        Split HTML content into chunks at logical boundaries.

        Returns list of chunks with:
        - type: text, code, table, image, heading
        - html: chunk HTML content
        - size: byte size
        """
        if not html:
            return [{"type": "text", "html": "", "size": 0}]

        # If small enough, return as single chunk
        if not self.should_chunk(html):
            return [{
                "type": "text",
                "html": html,
                "size": len(html.encode('utf-8'))
            }]

        # Parse and extract blocks
        blocks = self._extract_blocks(html)

        # Group blocks into chunks
        chunks = self._group_blocks(blocks)

        return chunks

    def _extract_blocks(self, html: str) -> List[Dict[str, Any]]:
        """Extract logical blocks from HTML"""
        blocks = []

        # Regex patterns for block elements
        patterns = [
            (r'<h[1-6][^>]*>.*?</h[1-6]>', 'heading'),
            (r'<pre[^>]*>.*?</pre>', 'code'),
            (r'<table[^>]*>.*?</table>', 'table'),
            (r'<img[^>]*/?>', 'image'),
            (r'<div[^>]*class="[^"]*gallery[^"]*"[^>]*>.*?</div>', 'gallery'),
            (r'<p[^>]*>.*?</p>', 'text'),
            (r'<ul[^>]*>.*?</ul>', 'text'),
            (r'<ol[^>]*>.*?</ol>', 'text'),
            (r'<blockquote[^>]*>.*?</blockquote>', 'text'),
        ]

        # Find all blocks
        remaining = html
        position = 0

        for pattern, block_type in patterns:
            for match in re.finditer(pattern, html, re.DOTALL | re.IGNORECASE):
                block_html = match.group(0)
                blocks.append({
                    "type": block_type,
                    "html": block_html,
                    "size": len(block_html.encode('utf-8')),
                    "start": match.start()
                })

        # Sort by position
        blocks.sort(key=lambda x: x.get("start", 0))

        # If no blocks found, treat entire content as one block
        if not blocks:
            blocks = [{
                "type": "text",
                "html": html,
                "size": len(html.encode('utf-8'))
            }]

        return blocks

    def _group_blocks(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group blocks into chunks respecting max size"""
        chunks = []
        current_chunk = {"type": "text", "html": "", "size": 0}

        for block in blocks:
            block_size = block["size"]

            # If adding this block would exceed max size, start new chunk
            if current_chunk["size"] + block_size > self.max_chunk_size:
                if current_chunk["html"]:
                    chunks.append(current_chunk)
                current_chunk = {
                    "type": block["type"],
                    "html": block["html"],
                    "size": block_size
                }
            else:
                # Add to current chunk
                current_chunk["html"] += block["html"]
                current_chunk["size"] += block_size
                # Use more specific type
                if block["type"] != "text":
                    current_chunk["type"] = block["type"]

        # Add final chunk
        if current_chunk["html"]:
            chunks.append(current_chunk)

        return chunks

    def extract_preview(self, html: str, max_length: int = PREVIEW_LENGTH) -> str:
        """Extract preview text from HTML"""
        if not html:
            return ""

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', html)
        # Clean whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        if len(text) <= max_length:
            return f"<p>{text}</p>"

        # Truncate at word boundary
        truncated = text[:max_length].rsplit(' ', 1)[0]
        return f"<p>{truncated}...</p>"

    def extract_search_text(self, html: str) -> str:
        """Extract plain text for search indexing"""
        if not html:
            return ""

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', html)
        # Clean whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        return text


####################
# Memory Cache
####################

# Global memory cache for content
_content_cache: TTLCache = TTLCache(maxsize=CACHE_MAX_SIZE, ttl=CACHE_TTL)


def get_memory_cache() -> TTLCache:
    """Get global memory cache"""
    return _content_cache


def clear_memory_cache(page_id: Optional[str] = None):
    """Clear memory cache"""
    global _content_cache
    if page_id:
        # Clear specific page
        keys_to_delete = [k for k in _content_cache.keys() if k.startswith(f"{page_id}:")]
        for key in keys_to_delete:
            _content_cache.pop(key, None)
    else:
        _content_cache.clear()


####################
# Cache Manager
####################


class ContentCacheManager:
    """Multi-layer content cache manager"""

    def __init__(self):
        self.chunker = ContentChunker()
        self.memory_cache = get_memory_cache()

    def get_page_meta(self, page_id: str, db: Session) -> Optional[PageMetaResponse]:
        """Get page metadata (fast, for initial load)"""
        from open_webui.models.trilium_notes import NotePage, NotePageContent

        # Get page
        page = db.query(NotePage).filter(NotePage.id == page_id).first()
        if not page:
            return None

        # Get content metadata
        content = db.query(NotePageContent).filter(
            NotePageContent.page_id == page_id
        ).first()

        if not content:
            return PageMetaResponse(
                id=page_id,
                title=page.title,
                total_chunks=0,
                total_size=0,
                preview_html=None,
                is_chunked=False,
                cache_version=1,
                updated_at=page.updated_at
            )

        # Check if chunked metadata exists
        total_chunks = getattr(content, 'total_chunks', None) or 1
        total_size = getattr(content, 'total_size', None) or 0
        preview_html = getattr(content, 'preview_html', None)
        is_chunked = getattr(content, 'is_chunked', None) or False
        cache_version = getattr(content, 'cache_version', None) or 1

        # If no preview, generate from content
        if not preview_html and content.content_html:
            preview_html = self.chunker.extract_preview(content.content_html)

        # If no size, calculate
        if total_size == 0 and content.content_html:
            total_size = len(content.content_html.encode('utf-8'))

        return PageMetaResponse(
            id=page_id,
            title=page.title,
            total_chunks=total_chunks,
            total_size=total_size,
            preview_html=preview_html,
            is_chunked=is_chunked,
            cache_version=cache_version,
            updated_at=page.updated_at
        )

    def get_chunks(
        self,
        page_id: str,
        start: int,
        count: int,
        db: Session
    ) -> ChunksListResponse:
        """Get content chunks for progressive loading"""
        # Try memory cache first
        cache_key = f"{page_id}:chunks:{start}:{count}"
        cached = self.memory_cache.get(cache_key)
        if cached:
            return cached

        # Get from database
        chunks = (
            db.query(NotePageChunk)
            .filter(NotePageChunk.page_id == page_id)
            .filter(NotePageChunk.chunk_index >= start)
            .filter(NotePageChunk.chunk_index < start + count)
            .order_by(NotePageChunk.chunk_index)
            .all()
        )

        # Check if more chunks exist
        total_chunks = (
            db.query(NotePageChunk)
            .filter(NotePageChunk.page_id == page_id)
            .count()
        )

        has_more = (start + count) < total_chunks
        next_index = start + count if has_more else None

        # Get cache version
        from open_webui.models.trilium_notes import NotePageContent
        content = db.query(NotePageContent).filter(
            NotePageContent.page_id == page_id
        ).first()
        cache_version = getattr(content, 'cache_version', 1) if content else 1

        response = ChunksListResponse(
            page_id=page_id,
            chunks=[
                ChunkResponse(
                    index=c.chunk_index,
                    type=c.chunk_type,
                    html=c.content_html,
                    size=c.content_size
                )
                for c in chunks
            ],
            has_more=has_more,
            next_index=next_index,
            cache_version=cache_version
        )

        # Cache in memory
        self.memory_cache[cache_key] = response

        return response

    def get_full_content(
        self,
        page_id: str,
        db: Session
    ) -> Optional[FullContentResponse]:
        """Get full content (from cache or assembled from chunks)"""
        # Try memory cache
        cache_key = f"{page_id}:full"
        cached = self.memory_cache.get(cache_key)
        if cached:
            return FullContentResponse(
                page_id=page_id,
                html=cached.get("html"),
                md=cached.get("md"),
                json=cached.get("json"),
                from_cache=True,
                cache_version=cached.get("version", 1)
            )

        # Try database cache
        db_cache = db.query(NoteContentCache).filter(
            NoteContentCache.page_id == page_id
        ).first()

        now = int(time.time())
        if db_cache and db_cache.expires_at > now:
            # Valid cache - need to get md from original content
            from open_webui.models.trilium_notes import NotePageContent
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()
            md_content = content.content_md if content else None

            result = {
                "html": db_cache.full_html,
                "md": md_content,
                "json": db_cache.full_json,
                "version": db_cache.cache_version
            }
            self.memory_cache[cache_key] = result

            return FullContentResponse(
                page_id=page_id,
                html=db_cache.full_html,
                md=md_content,
                json=db_cache.full_json,
                from_cache=True,
                cache_version=db_cache.cache_version
            )

        # Assemble from chunks or original content
        from open_webui.models.trilium_notes import NotePageContent

        content = db.query(NotePageContent).filter(
            NotePageContent.page_id == page_id
        ).first()

        if not content:
            return None

        is_chunked = getattr(content, 'is_chunked', False)
        cache_version = getattr(content, 'cache_version', 1)

        if is_chunked:
            # Assemble from chunks
            chunks = (
                db.query(NotePageChunk)
                .filter(NotePageChunk.page_id == page_id)
                .order_by(NotePageChunk.chunk_index)
                .all()
            )
            full_html = "".join(c.content_html or "" for c in chunks)
            full_json = None  # Would need to merge JSON properly
        else:
            # Use original content
            full_html = content.content_html
            full_json = content.content_json

        # Get markdown from original content
        full_md = content.content_md

        # Cache the result
        self._update_cache(page_id, full_html, full_md, full_json, cache_version, db)

        return FullContentResponse(
            page_id=page_id,
            html=full_html,
            md=full_md,
            json=full_json,
            from_cache=False,
            cache_version=cache_version
        )

    def _update_cache(
        self,
        page_id: str,
        html: Optional[str],
        md: Optional[str],
        json: Optional[str],
        version: int,
        db: Session
    ):
        """Update both memory and database cache"""
        now = int(time.time())
        expires = now + 3600  # 1 hour

        # Memory cache
        cache_key = f"{page_id}:full"
        self.memory_cache[cache_key] = {
            "html": html,
            "md": md,
            "json": json,
            "version": version
        }

        # Database cache
        try:
            db_cache = db.query(NoteContentCache).filter(
                NoteContentCache.page_id == page_id
            ).first()

            if db_cache:
                db_cache.full_html = html
                db_cache.full_json = json
                db_cache.cache_version = version
                db_cache.cached_at = now
                db_cache.expires_at = expires
            else:
                db_cache = NoteContentCache(
                    page_id=page_id,
                    full_html=html,
                    full_json=json,
                    cache_version=version,
                    cached_at=now,
                    expires_at=expires
                )
                db.add(db_cache)

            db.commit()
        except Exception as e:
            log.warning(f"Failed to update DB cache: {e}")
            db.rollback()

    def invalidate_cache(self, page_id: str, db: Session) -> bool:
        """Invalidate all caches for a page"""
        try:
            # Clear memory cache
            clear_memory_cache(page_id)

            # Clear database cache
            db.query(NoteContentCache).filter(
                NoteContentCache.page_id == page_id
            ).delete()

            # Increment cache version
            from open_webui.models.trilium_notes import NotePageContent
            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            if content:
                current_version = getattr(content, 'cache_version', 0) or 0
                content.cache_version = current_version + 1

            db.commit()
            return True
        except Exception as e:
            log.exception(f"Failed to invalidate cache: {e}")
            db.rollback()
            return False

    def chunk_and_store(
        self,
        page_id: str,
        html: str,
        json_content: Optional[str],
        db: Session
    ) -> bool:
        """Chunk content and store in database"""
        try:
            now = int(time.time())

            # Delete existing chunks
            db.query(NotePageChunk).filter(
                NotePageChunk.page_id == page_id
            ).delete()

            # Chunk the content
            chunks = self.chunker.chunk_content(html)
            is_chunked = len(chunks) > 1

            # Store chunks
            for idx, chunk in enumerate(chunks):
                chunk_obj = NotePageChunk(
                    id=str(uuid.uuid4()),
                    page_id=page_id,
                    chunk_index=idx,
                    chunk_type=chunk["type"],
                    content_html=chunk["html"],
                    content_json=None,  # JSON chunking is complex
                    content_size=chunk["size"],
                    search_text=self.chunker.extract_search_text(chunk["html"]),
                    created_at=now,
                    updated_at=now
                )
                db.add(chunk_obj)

            # Update content metadata
            from open_webui.models.trilium_notes import NotePageContent

            content = db.query(NotePageContent).filter(
                NotePageContent.page_id == page_id
            ).first()

            if content:
                content.total_chunks = len(chunks)
                content.total_size = sum(c["size"] for c in chunks)
                content.preview_html = self.chunker.extract_preview(html)
                content.is_chunked = is_chunked
                current_version = getattr(content, 'cache_version', 0) or 0
                content.cache_version = current_version + 1

            # Invalidate caches
            self.invalidate_cache(page_id, db)

            db.commit()
            return True

        except Exception as e:
            log.exception(f"Failed to chunk and store: {e}")
            db.rollback()
            return False


####################
# Singleton Instance
####################

_cache_manager: Optional[ContentCacheManager] = None


def get_cache_manager() -> ContentCacheManager:
    """Get singleton cache manager"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = ContentCacheManager()
    return _cache_manager
