"""
RAGFlow Integration Router
Provides API endpoints for RAGFlow document management in Open WebUI
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Query
from fastapi.responses import JSONResponse
import logging
import httpx
import os
import json
import hashlib
from datetime import datetime

from open_webui.constants import ERROR_MESSAGES
from open_webui.utils.auth import get_verified_user
from open_webui.utils.tree_data import (
    TreeProcessor,
    TreeResponse,
    process_tree_response,
    get_recursive_cte_query,
)
from open_webui.utils.redis import get_redis_connection
from open_webui.env import REDIS_URL
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

router = APIRouter()

############################
# Redis Cache Helper
############################

# Cache TTL in seconds (5 minutes default for tree data)
TREE_CACHE_TTL = int(os.getenv("TREE_CACHE_TTL", "300"))
LDAP_CACHE_PREFIX = "ldap_tree:"


def get_cache_client():
    """Get Redis client for caching. Returns None if Redis is not configured."""
    if not REDIS_URL:
        return None
    try:
        return get_redis_connection(
            redis_url=REDIS_URL,
            redis_sentinels=None,
            async_mode=True,
            decode_responses=True,
        )
    except Exception as e:
        log.warning(f"Failed to get Redis connection for caching: {e}")
        return None


def make_cache_key(prefix: str, **kwargs) -> str:
    """Generate a cache key from prefix and kwargs."""
    # Sort kwargs for consistent key generation
    sorted_items = sorted(kwargs.items())
    key_data = json.dumps(sorted_items, sort_keys=True)
    key_hash = hashlib.md5(key_data.encode()).hexdigest()[:12]
    return f"{prefix}{key_hash}"


async def get_cached_data(cache_key: str):
    """Get data from cache if available."""
    cache = get_cache_client()
    if not cache:
        return None
    try:
        cached = await cache.get(cache_key)
        if cached:
            log.debug(f"Cache HIT: {cache_key}")
            return json.loads(cached)
        log.debug(f"Cache MISS: {cache_key}")
    except Exception as e:
        log.warning(f"Cache get error: {e}")
    return None


async def set_cached_data(cache_key: str, data: dict, ttl: int = None):
    """Set data in cache with TTL."""
    cache = get_cache_client()
    if not cache:
        return
    try:
        ttl = ttl or TREE_CACHE_TTL
        await cache.setex(cache_key, ttl, json.dumps(data))
        log.debug(f"Cache SET: {cache_key} (TTL: {ttl}s)")
    except Exception as e:
        log.warning(f"Cache set error: {e}")


async def invalidate_cache_pattern(pattern: str):
    """Invalidate all cache keys matching pattern."""
    cache = get_cache_client()
    if not cache:
        return 0
    try:
        keys = await cache.keys(pattern)
        if keys:
            await cache.delete(*keys)
            log.info(f"Cache invalidated: {len(keys)} keys matching {pattern}")
            return len(keys)
    except Exception as e:
        log.warning(f"Cache invalidation error: {e}")
    return 0


############################
# Database Session Helper
############################

def get_db_session():
    """
    Create a database session using DATABASE_URL environment variable.
    Uses synchronous SQLAlchemy for compatibility with FastAPI.
    """
    # Use DATABASE_URL directly (same as Open WebUI's internal/db.py)
    database_url = os.getenv("DATABASE_URL", "postgresql://postgres:@postgres:5432/openwebui")

    engine = create_engine(database_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()

# RAGFlow Configuration
RAGFLOW_API_URL = os.getenv("RAGFLOW_API_URL", "http://192.168.1.245:19080")  # Internal API URL
RAGFLOW_PUBLIC_URL = os.getenv("RAGFLOW_PUBLIC_URL", "https://ai.hbcg.vn:19080")  # Public web UI URL
RAGFLOW_API_KEY = os.getenv("RAGFLOW_API_KEY", "")

############################
# Pydantic Models
############################


class DatasetResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = ""
    chunk_num: int = 0
    document_num: int = 0
    created_at: Optional[str] = None
    embedding_model: str = ""
    chunk_method: str = ""
    # Progress tracking fields
    upload_progress: float = 0.0  # % of documents uploaded (not UNSTART)
    chunk_progress: float = 0.0  # Average chunk progress across all documents
    total_tokens: int = 0  # Total tokens across all documents


class DocumentResponse(BaseModel):
    id: str
    name: str
    status: str  # UNSTART, RUNNING, DONE, FAIL
    size: int
    chunks: int = 0
    tokens: int = 0
    progress: float = 0.0
    message: Optional[str] = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    # NEW: Progress tracking fields
    upload_progress: float = 0.0
    chunk_progress: float = 0.0
    parsing_status: str = "PENDING"  # PENDING, UPLOADING, PARSING, CHUNKING, COMPLETE, FAILED


class ChunkResponse(BaseModel):
    id: str
    content: str
    tokens: int
    position: int


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    similarity_threshold: float = 0.2


class SearchResult(BaseModel):
    document_id: str
    document_name: str
    chunk_id: str
    content: str
    similarity: float


class ToolExecuteRequest(BaseModel):
    tool_name: str
    parameters: dict = {}


class ToolExecuteResponse(BaseModel):
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


############################
# RAGFlow Client Helper
############################


class RAGFlowClient:
    """Simple async client for RAGFlow API"""

    def __init__(self):
        self.base_url = RAGFLOW_API_URL.rstrip("/")
        self.api_key = RAGFLOW_API_KEY
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
            headers=self._get_headers(),
        )

    def _get_headers(self):
        """Get request headers with authentication"""
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _map_status_to_parsing_status(self, ragflow_status: str, progress: float) -> str:
        """
        Map RAGFlow document status to parsing status

        Args:
            ragflow_status: RAGFlow status (UNSTART, RUNNING, DONE, FAIL)
            progress: Progress percentage (0-100)

        Returns:
            Parsing status string
        """
        if ragflow_status == "FAIL":
            return "FAILED"
        elif ragflow_status == "DONE":
            return "COMPLETE"
        elif ragflow_status == "RUNNING":
            if progress < 50:
                return "PARSING"
            else:
                return "CHUNKING"
        else:  # UNSTART
            return "PENDING"

    async def list_datasets(self):
        """List all datasets"""
        try:
            response = await self.client.get("/api/v1/datasets")
            result = response.json()
            if result.get("code") == 0:
                return result.get("data", [])
            else:
                log.error(f"List datasets error: {result}")
                return []
        except Exception as e:
            log.error(f"Failed to list datasets: {e}")
            return []

    async def upload_document(self, dataset_id: str, file_data: bytes, file_name: str):
        """Upload document to dataset"""
        try:
            files = {"file": (file_name, file_data, "application/octet-stream")}
            response = await self.client.post(
                f"/api/v1/datasets/{dataset_id}/documents", files=files
            )

            result = response.json()
            if result.get("code") == 0:
                data = result.get("data", [])
                return data[0] if data else result
            else:
                log.error(f"Upload failed: {result}")
                raise HTTPException(
                    status_code=400, detail=result.get("message", "Upload failed")
                )
        except HTTPException:
            raise
        except Exception as e:
            log.error(f"Failed to upload document: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    async def get_documents(self, dataset_id: str):
        """Get all documents in dataset"""
        try:
            response = await self.client.get(
                f"/api/v1/datasets/{dataset_id}/documents"
            )
            result = response.json()
            if result.get("code") == 0:
                return result.get("data", {}).get("docs", [])
            else:
                log.error(f"Get documents error: {result}")
                return []
        except Exception as e:
            log.error(f"Failed to get documents: {e}")
            return []

    async def get_document_status(self, document_id: str):
        """Get document parsing status"""
        # Note: RAGFlow doesn't have a single document endpoint
        # We'll need to list all documents and filter
        # For now, return a placeholder
        return {
            "id": document_id,
            "status": "UNKNOWN",
            "progress": 0.0,
            "message": "Status check not implemented",
        }

    async def delete_document(self, dataset_id: str, document_id: str):
        """Delete document from dataset"""
        try:
            response = await self.client.delete(
                f"/api/v1/datasets/{dataset_id}/documents/{document_id}"
            )
            result = response.json()
            if result.get("code") == 0:
                return {"success": True, "message": "Document deleted successfully"}
            else:
                log.error(f"Delete failed: {result}")
                raise HTTPException(
                    status_code=400, detail=result.get("message", "Delete failed")
                )
        except HTTPException:
            raise
        except Exception as e:
            log.error(f"Failed to delete document: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    async def search(self, dataset_id: str, query: str, top_k: int, threshold: float):
        """Search documents in dataset"""
        try:
            payload = {
                "question": query,
                "datasets": [dataset_id],
                "top_k": top_k,
                "similarity_threshold": threshold,
            }
            response = await self.client.post("/api/v1/retrieval", json=payload)
            result = response.json()

            if result.get("code") == 0:
                chunks = result.get("data", {}).get("chunks", [])
                return [
                    {
                        "document_id": chunk.get("doc_id", ""),
                        "document_name": chunk.get("document_name", ""),
                        "chunk_id": chunk.get("chunk_id", ""),
                        "content": chunk.get("content", ""),
                        "similarity": chunk.get("similarity", 0.0),
                    }
                    for chunk in chunks
                ]
            else:
                log.error(f"Search error: {result}")
                return []
        except Exception as e:
            log.error(f"Failed to search: {e}")
            return []

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()


############################
# MCP Tool Execution
############################


async def dispatch_ragflow_tool(tool_name: str, parameters: dict) -> dict:
    """
    Dispatch RAGFlow MCP tool execution to appropriate API endpoint

    Supports all 30+ RAGFlow MCP tools across 4 categories:
    - Dataset Management (6 tools)
    - Document Management (7 tools)
    - Chunk Management (5 tools)
    - Chat Assistant (6 tools)
    """
    async with httpx.AsyncClient(timeout=60.0) as client:
        headers = {
            "Authorization": f"Bearer {RAGFLOW_API_KEY}",
            "Content-Type": "application/json"
        }

        # Dataset Management Tools
        if tool_name == "ragflow_list_datasets":
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets",
                headers=headers,
                params=parameters
            )

        elif tool_name == "ragflow_create_dataset":
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/datasets",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_get_dataset":
            dataset_id = parameters.pop("dataset_id")
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}",
                headers=headers
            )

        elif tool_name == "ragflow_update_dataset":
            dataset_id = parameters.pop("dataset_id")
            response = await client.put(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_delete_dataset":
            dataset_id = parameters.pop("dataset_id")
            response = await client.delete(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}",
                headers=headers
            )

        # Document Management Tools
        elif tool_name == "ragflow_list_documents":
            dataset_id = parameters.pop("dataset_id")
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents",
                headers=headers,
                params=parameters
            )

        elif tool_name == "ragflow_upload_document":
            dataset_id = parameters.pop("dataset_id")
            file_path = parameters.pop("file_path")
            # This tool requires file handling - redirect to existing upload endpoint
            raise HTTPException(
                status_code=400,
                detail="Use /datasets/{dataset_id}/upload endpoint for file uploads"
            )

        elif tool_name == "ragflow_download_document":
            dataset_id = parameters.pop("dataset_id")
            document_id = parameters.pop("document_id")
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents/{document_id}/download",
                headers=headers
            )

        elif tool_name == "ragflow_update_document":
            dataset_id = parameters.pop("dataset_id")
            document_id = parameters.pop("document_id")
            response = await client.put(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents/{document_id}",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_delete_document":
            dataset_id = parameters.pop("dataset_id")
            document_id = parameters.pop("document_id")
            response = await client.delete(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents/{document_id}",
                headers=headers
            )

        elif tool_name == "ragflow_parse_documents":
            # CRITICAL: Use correct batch parsing endpoint
            dataset_id = parameters.pop("dataset_id")
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/chunks",
                headers=headers,
                json=parameters  # {"document_ids": [...]}
            )

        elif tool_name == "ragflow_stop_parsing":
            dataset_id = parameters.pop("dataset_id")
            document_ids = parameters.get("document_ids", [])
            response = await client.delete(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/chunks",
                headers=headers,
                json={"document_ids": document_ids}
            )

        # Chunk Management Tools
        elif tool_name == "ragflow_list_chunks":
            dataset_id = parameters.pop("dataset_id")
            document_id = parameters.pop("document_id")
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents/{document_id}/chunks",
                headers=headers,
                params=parameters
            )

        elif tool_name == "ragflow_add_chunk":
            dataset_id = parameters.pop("dataset_id")
            document_id = parameters.pop("document_id")
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/documents/{document_id}/chunks",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_update_chunk":
            dataset_id = parameters.pop("dataset_id")
            chunk_id = parameters.pop("chunk_id")
            response = await client.put(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/chunks/{chunk_id}",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_delete_chunk":
            dataset_id = parameters.pop("dataset_id")
            chunk_id = parameters.pop("chunk_id")
            response = await client.delete(
                f"{RAGFLOW_API_URL}/api/v1/datasets/{dataset_id}/chunks/{chunk_id}",
                headers=headers
            )

        elif tool_name == "ragflow_retrieve":
            # RAG retrieval endpoint
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/retrieval",
                headers=headers,
                json=parameters
            )

        # Chat Assistant Tools
        elif tool_name == "ragflow_list_chats":
            response = await client.get(
                f"{RAGFLOW_API_URL}/api/v1/chats",
                headers=headers,
                params=parameters
            )

        elif tool_name == "ragflow_create_chat":
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/chats",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_update_chat":
            chat_id = parameters.pop("chat_id")
            response = await client.put(
                f"{RAGFLOW_API_URL}/api/v1/chats/{chat_id}",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_delete_chat":
            chat_id = parameters.pop("chat_id")
            response = await client.delete(
                f"{RAGFLOW_API_URL}/api/v1/chats/{chat_id}",
                headers=headers
            )

        elif tool_name == "ragflow_create_conversation":
            chat_id = parameters.pop("chat_id")
            response = await client.post(
                f"{RAGFLOW_API_URL}/api/v1/chats/{chat_id}/conversations",
                headers=headers,
                json=parameters
            )

        elif tool_name == "ragflow_chat_completion":
            # OpenAI-compatible chat completion
            chat_id = parameters.pop("chat_id")
            response = await client.post(
                f"{RAGFLOW_API_URL}/v1/chats/{chat_id}/completions",
                headers=headers,
                json=parameters
            )

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown RAGFlow tool: {tool_name}"
            )

        # Parse and return response
        response.raise_for_status()
        return response.json()


############################
# API Endpoints
############################


@router.post("/tool/execute", response_model=ToolExecuteResponse)
async def execute_ragflow_tool(
    request: ToolExecuteRequest,
    user=Depends(get_verified_user)
):
    """
    Execute RAGFlow MCP tool via HTTP API

    Supports all 30+ RAGFlow MCP tools:
    - Dataset Management: create, list, get, update, delete
    - Document Management: upload, list, parse, stop_parsing, update, delete
    - Chunk Management: add, list, update, delete, retrieve (RAG)
    - Chat Assistant: create, list, update, delete, conversation, chat_completion

    Args:
        request: Tool execution request with tool_name and parameters

    Returns:
        ToolExecuteResponse with success status and data/error
    """
    try:
        result = await dispatch_ragflow_tool(request.tool_name, request.parameters)
        return ToolExecuteResponse(success=True, data=result)
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Tool execution error: {e}")
        return ToolExecuteResponse(success=False, data=None, error=str(e))


@router.get("/datasets", response_model=List[DatasetResponse])
async def get_datasets(user=Depends(get_verified_user)):
    """
    Get all RAGFlow datasets with real-time progress calculation

    Returns:
        List of datasets with progress metrics:
        - upload_progress: % of documents that have been uploaded (not UNSTART)
        - chunk_progress: Average chunk progress across all documents
        - total_tokens: Total tokens across all documents in dataset
    """
    client = RAGFlowClient()
    try:
        datasets = await client.list_datasets()
        result = []

        for ds in datasets:
            dataset_id = ds.get("id", "")

            # Get documents for this dataset to calculate progress
            docs = await client.get_documents(dataset_id) if dataset_id else []

            # Calculate progress metrics
            upload_progress = 0.0
            chunk_progress = 0.0
            total_tokens = 0

            if docs:
                total_docs = len(docs)
                # Upload progress: % of documents that are not UNSTART
                uploaded_docs = sum(1 for d in docs if d.get("run") != "UNSTART")
                upload_progress = (uploaded_docs / total_docs * 100) if total_docs > 0 else 0.0

                # Chunk progress: Average progress across all documents
                chunk_progress = (
                    sum(d.get("progress", 0.0) for d in docs) / total_docs
                ) if total_docs > 0 else 0.0

                # Total tokens: Sum across all documents
                total_tokens = sum(d.get("token_count", d.get("token_num", 0)) for d in docs)

            result.append(
                DatasetResponse(
                    id=dataset_id,
                    name=ds.get("name", ""),
                    description=ds.get("description", ""),
                    chunk_num=ds.get("chunk_num", ds.get("chunk_count", 0)),
                    document_num=ds.get("document_num", ds.get("document_count", 0)),
                    created_at=None,  # RAGFlow doesn't return this
                    embedding_model=ds.get("embedding_model", ""),
                    chunk_method=ds.get("chunk_method", ""),
                    upload_progress=upload_progress,
                    chunk_progress=chunk_progress,
                    total_tokens=total_tokens,
                )
            )

        return result
    except Exception as e:
        log.error(f"Error getting datasets: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.post("/datasets/{dataset_id}/upload")
async def upload_document(
    dataset_id: str,
    file: UploadFile = File(...),
    user=Depends(get_verified_user),
):
    """
    Upload document to RAGFlow dataset
    """
    client = RAGFlowClient()
    try:
        # Read file data
        file_data = await file.read()

        # Upload to RAGFlow
        result = await client.upload_document(dataset_id, file_data, file.filename)

        return {
            "document_id": result.get("id", ""),
            "status": "queued",
            "message": "Document uploaded successfully",
            "name": result.get("name", file.filename),
        }
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.get("/datasets/{dataset_id}/documents", response_model=List[DocumentResponse])
async def get_documents(dataset_id: str, user=Depends(get_verified_user)):
    """
    Get all documents in dataset with progress tracking
    """
    client = RAGFlowClient()
    try:
        docs = await client.get_documents(dataset_id)

        return [
            DocumentResponse(
                id=doc.get("id", ""),
                name=doc.get("name", ""),
                status=doc.get("run", "UNSTART"),
                size=doc.get("size", 0),
                chunks=doc.get("chunk_num", 0),
                tokens=doc.get("token_num", 0),
                progress=doc.get("progress", 0.0),
                message=doc.get("progress_msg", ""),
                created_at=None,
                updated_at=None,
                # NEW: Calculate progress fields
                upload_progress=100.0
                if doc.get("run") != "UNSTART"
                else 0.0,  # If not UNSTART, upload is complete
                chunk_progress=doc.get("progress", 0.0),  # RAGFlow progress is chunk progress
                parsing_status=client._map_status_to_parsing_status(
                    doc.get("run", "UNSTART"), doc.get("progress", 0.0)
                ),
            )
            for doc in docs
        ]
    except Exception as e:
        log.error(f"Error getting documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.get(
    "/datasets/{dataset_id}/documents/{document_id}/progress",
    response_model=DocumentResponse,
)
async def get_document_progress(
    dataset_id: str, document_id: str, user=Depends(get_verified_user)
):
    """
    Get real-time progress for specific document

    Returns:
        Document with current progress (upload_progress, chunk_progress, parsing_status)
    """
    client = RAGFlowClient()
    try:
        # Get all documents and find the specific one
        docs = await client.get_documents(dataset_id)
        doc = next((d for d in docs if d.get("id") == document_id), None)

        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        return DocumentResponse(
            id=doc.get("id", ""),
            name=doc.get("name", ""),
            status=doc.get("run", "UNSTART"),
            size=doc.get("size", 0),
            chunks=doc.get("chunk_num", 0),
            tokens=doc.get("token_num", 0),
            progress=doc.get("progress", 0.0),
            message=doc.get("progress_msg", ""),
            created_at=None,
            updated_at=None,
            upload_progress=100.0 if doc.get("run") != "UNSTART" else 0.0,
            chunk_progress=doc.get("progress", 0.0),
            parsing_status=client._map_status_to_parsing_status(
                doc.get("run", "UNSTART"), doc.get("progress", 0.0)
            ),
        )
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error getting document progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.delete("/datasets/{dataset_id}/documents/{document_id}")
async def delete_document(
    dataset_id: str, document_id: str, user=Depends(get_verified_user)
):
    """
    Delete document from dataset
    """
    client = RAGFlowClient()
    try:
        result = await client.delete_document(dataset_id, document_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Delete error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.post("/datasets/{dataset_id}/search", response_model=List[SearchResult])
async def search_documents(
    dataset_id: str, request: SearchRequest, user=Depends(get_verified_user)
):
    """
    Search documents in dataset
    """
    client = RAGFlowClient()
    try:
        results = await client.search(
            dataset_id, request.query, request.top_k, request.similarity_threshold
        )

        return [SearchResult(**r) for r in results]
    except Exception as e:
        log.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.get("/config")
async def get_ragflow_config(user=Depends(get_verified_user)):
    """
    Get RAGFlow configuration for frontend

    Returns:
        Configuration object with public_url for RAGFlow web UI
    """
    return {
        "public_url": RAGFLOW_PUBLIC_URL,
        "api_url": RAGFLOW_API_URL,
    }


@router.get("/health")
async def health_check(user=Depends(get_verified_user)):
    """
    Check RAGFlow service health
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{RAGFLOW_API_URL}/v1/health")
            if response.status_code == 200:
                return {"status": "healthy", "ragflow_url": RAGFLOW_API_URL}
            else:
                return {
                    "status": "unhealthy",
                    "ragflow_url": RAGFLOW_API_URL,
                    "code": response.status_code,
                }
    except Exception as e:
        log.error(f"Health check failed: {e}")
        return {"status": "error", "ragflow_url": RAGFLOW_API_URL, "error": str(e)}


############################
# Embedding Model Management
############################


# Built-in embedding models available in RAGFlow
BUILTIN_EMBEDDING_MODELS = [
    {"name": "BAAI/bge-large-zh-v1.5", "type": "built-in", "dimension": 1024, "description": "Chinese & English, 1024-dim"},
    {"name": "BAAI/bge-base-en-v1.5", "type": "built-in", "dimension": 768, "description": "English only, 768-dim"},
    {"name": "BAAI/bge-large-en-v1.5", "type": "built-in", "dimension": 1024, "description": "English only, 1024-dim"},
    {"name": "BAAI/bge-small-zh-v1.5", "type": "built-in", "dimension": 512, "description": "Chinese & English, 512-dim (lightweight)"},
    {"name": "maidalun1020/bce-embedding-base_v1", "type": "built-in", "dimension": 768, "description": "Bilingual, 768-dim"},
]


class EmbeddingModelInfo(BaseModel):
    name: str
    type: str = "built-in"  # built-in, tei, custom
    dimension: Optional[int] = None
    description: Optional[str] = None


class UpdateDatasetEmbeddingRequest(BaseModel):
    embedding_model: str
    reparse: bool = True


class RAGFlowEmbeddingConfig(BaseModel):
    default_embedding_model: str = "BAAI/bge-large-zh-v1.5"
    custom_models: List[dict] = []
    tei_endpoint: Optional[str] = None
    tei_models: List[dict] = []


@router.get("/embedding-models", response_model=List[EmbeddingModelInfo])
async def get_embedding_models(user=Depends(get_verified_user)):
    """
    List available embedding models: built-in + TEI + custom from DB.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    models = [EmbeddingModelInfo(**m) for m in BUILTIN_EMBEDDING_MODELS]

    # Load custom models and TEI models from DB config
    db = None
    try:
        db = get_db_session()
        row = db.execute(text(
            "SELECT data FROM ragflow_embedding_config ORDER BY id LIMIT 1"
        )).fetchone()

        if row and row.data:
            config_data = row.data if isinstance(row.data, dict) else json.loads(row.data)

            # Add TEI models
            tei_endpoint = config_data.get("tei_endpoint")
            for tm in config_data.get("tei_models", []):
                models.append(EmbeddingModelInfo(
                    name=tm.get("name", ""),
                    type="tei",
                    dimension=tm.get("dimension"),
                    description=f"TEI @ {tei_endpoint}" if tei_endpoint else "TEI model",
                ))

            # Add custom models
            for cm in config_data.get("custom_models", []):
                models.append(EmbeddingModelInfo(
                    name=cm.get("name", ""),
                    type="custom",
                    dimension=cm.get("dimension"),
                    description=cm.get("description", "Custom model"),
                ))
    except Exception as e:
        log.warning(f"Failed to load embedding config from DB: {e}")
    finally:
        if db:
            db.close()

    return models


@router.put("/datasets/{dataset_id}/embedding-model")
async def update_dataset_embedding_model(
    dataset_id: str,
    request_body: UpdateDatasetEmbeddingRequest,
    user=Depends(get_verified_user),
):
    """
    Change embedding model for a dataset.
    Optionally triggers re-parsing of all documents (required when model changes).
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    client = RAGFlowClient()
    try:
        # Step 1: Update dataset embedding model via RAGFlow API
        update_response = await client.client.put(
            f"/api/v1/datasets/{dataset_id}",
            json={"embedding_model": request_body.embedding_model},
        )
        update_result = update_response.json()

        if update_result.get("code") != 0:
            raise HTTPException(
                status_code=400,
                detail=update_result.get("message", "Failed to update embedding model"),
            )

        reparse_result = None

        # Step 2: If reparse requested, get doc IDs and trigger re-parsing
        if request_body.reparse:
            docs = await client.get_documents(dataset_id)
            if docs:
                doc_ids = [d.get("id") for d in docs if d.get("id")]
                if doc_ids:
                    parse_response = await client.client.post(
                        f"/api/v1/datasets/{dataset_id}/chunks",
                        json={"document_ids": doc_ids},
                    )
                    reparse_result = parse_response.json()

        return {
            "success": True,
            "dataset_id": dataset_id,
            "embedding_model": request_body.embedding_model,
            "reparse_triggered": request_body.reparse,
            "reparse_result": reparse_result,
            "documents_affected": len(docs) if request_body.reparse and docs else 0,
        }
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Failed to update embedding model: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@router.get("/embedding-config")
async def get_embedding_config(user=Depends(get_verified_user)):
    """
    Read embedding config from PostgreSQL.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()
        row = db.execute(text(
            "SELECT data FROM ragflow_embedding_config ORDER BY id LIMIT 1"
        )).fetchone()

        if row and row.data:
            config_data = row.data if isinstance(row.data, dict) else json.loads(row.data)
            return config_data

        # Return defaults if no config exists
        return {
            "default_embedding_model": "BAAI/bge-large-zh-v1.5",
            "custom_models": [],
            "tei_endpoint": None,
            "tei_models": [],
        }
    except Exception as e:
        log.error(f"Failed to read embedding config: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.post("/embedding-config")
async def save_embedding_config(
    config: RAGFlowEmbeddingConfig,
    user=Depends(get_verified_user),
):
    """
    Save embedding config to PostgreSQL (admin only).
    Upserts the single config row.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()
        config_json = json.dumps(config.model_dump())

        # Check if row exists
        existing = db.execute(text(
            "SELECT id FROM ragflow_embedding_config ORDER BY id LIMIT 1"
        )).fetchone()

        if existing:
            db.execute(text("""
                UPDATE ragflow_embedding_config
                SET data = CAST(:data AS jsonb), updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """), {"data": config_json, "id": existing.id})
        else:
            db.execute(text("""
                INSERT INTO ragflow_embedding_config (data) VALUES (CAST(:data AS jsonb))
            """), {"data": config_json})

        db.commit()

        return {"success": True, "message": "Embedding config saved"}
    except Exception as e:
        log.error(f"Failed to save embedding config: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


############################
# LDAP Integration for RAGFlow
# Uses LDAP config from Admin UI (request.app.state.config)
############################


def get_ldap_connection(request: Request):
    """
    Create LDAP connection using config from Admin UI.
    Returns (connection, error_message) tuple.
    """
    try:
        from ldap3 import Server, Connection, ALL, NONE, Tls
        import ssl

        # Get LDAP config from Admin UI
        LDAP_SERVER_HOST = request.app.state.config.LDAP_SERVER_HOST
        LDAP_SERVER_PORT = request.app.state.config.LDAP_SERVER_PORT
        LDAP_APP_DN = request.app.state.config.LDAP_APP_DN
        LDAP_APP_PASSWORD = request.app.state.config.LDAP_APP_PASSWORD
        LDAP_USE_TLS = request.app.state.config.LDAP_USE_TLS
        LDAP_CA_CERT_FILE = request.app.state.config.LDAP_CA_CERT_FILE
        LDAP_VALIDATE_CERT = request.app.state.config.LDAP_VALIDATE_CERT
        LDAP_CIPHERS = request.app.state.config.LDAP_CIPHERS

        if not LDAP_SERVER_HOST:
            return None, "LDAP server not configured in Admin Settings"

        # Build TLS config if needed
        tls_config = None
        if LDAP_USE_TLS:
            tls_config = Tls(
                validate=ssl.CERT_REQUIRED if LDAP_VALIDATE_CERT else ssl.CERT_NONE,
                ca_certs_file=LDAP_CA_CERT_FILE if LDAP_CA_CERT_FILE else None,
                ciphers=LDAP_CIPHERS,
            )

        # Create server and connection
        server = Server(
            host=LDAP_SERVER_HOST,
            port=LDAP_SERVER_PORT,
            get_info=ALL,
            use_ssl=LDAP_USE_TLS,
            tls=tls_config,
        )

        # For Active Directory, use user@domain format if DN looks like UPN
        bind_user = LDAP_APP_DN
        if LDAP_APP_DN and "@" not in LDAP_APP_DN and "CN=" in LDAP_APP_DN.upper():
            # Extract username from DN and use UPN format
            # CN=admin_ldap,OU=... -> admin_ldap@domain
            pass  # Keep as-is for now

        connection = Connection(
            server,
            user=bind_user,
            password=LDAP_APP_PASSWORD,
            auto_bind=True,
            authentication="SIMPLE" if LDAP_APP_DN else "ANONYMOUS",
        )

        return connection, None

    except Exception as e:
        log.error(f"LDAP connection failed: {e}")
        return None, str(e)


@router.get("/ldap/status")
async def get_ldap_status(request: Request, user=Depends(get_verified_user)):
    """
    Get LDAP connection status using Admin UI config.
    Returns current LDAP configuration (without password) and connection test result.
    """
    # Check if user is admin
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    # Get LDAP config from Admin UI
    ldap_config = {
        "enabled": request.app.state.config.ENABLE_LDAP,
        "server_label": request.app.state.config.LDAP_SERVER_LABEL,
        "server_host": request.app.state.config.LDAP_SERVER_HOST,
        "server_port": request.app.state.config.LDAP_SERVER_PORT,
        "search_base": request.app.state.config.LDAP_SEARCH_BASE,
        "use_tls": request.app.state.config.LDAP_USE_TLS,
        "app_dn": request.app.state.config.LDAP_APP_DN,
        # Don't expose password
    }

    # Test connection
    conn, error = get_ldap_connection(request)
    if conn:
        conn.unbind()
        ldap_config["connection_status"] = "connected"
    else:
        ldap_config["connection_status"] = "failed"
        ldap_config["connection_error"] = error

    return ldap_config


@router.get("/ldap/organizational-units")
async def get_ldap_ous(
    request: Request,
    user=Depends(get_verified_user),
    base_dn: Optional[str] = Query(None, description="Base DN to search from. Uses LDAP_SEARCH_BASE if not provided."),
):
    """
    Get organizational units from LDAP for RAGFlow dataset mapping.
    Uses LDAP config from Admin UI.
    """
    # Check if user is admin
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    conn, error = get_ldap_connection(request)
    if not conn:
        raise HTTPException(status_code=500, detail=f"LDAP connection failed: {error}")

    try:
        from ldap3 import LEVEL, SUBTREE

        # Use provided base_dn or fall back to config
        search_base = base_dn or request.app.state.config.LDAP_SEARCH_BASE

        if not search_base:
            raise HTTPException(status_code=400, detail="LDAP search base not configured")

        # Search for organizational units
        conn.search(
            search_base=search_base,
            search_filter="(objectClass=organizationalUnit)",
            search_scope=LEVEL,
            attributes=["name", "description", "distinguishedName"],
        )

        ous = []
        for entry in conn.entries:
            ou = {
                "name": entry.name.value if hasattr(entry, "name") else None,
                "description": entry.description.value if hasattr(entry, "description") else None,
                "dn": entry.entry_dn,
            }
            if ou["name"]:
                ous.append(ou)

        # Sort by name
        ous.sort(key=lambda x: x["name"])

        return {
            "search_base": search_base,
            "count": len(ous),
            "organizational_units": ous,
        }

    except Exception as e:
        log.error(f"LDAP search failed: {e}")
        raise HTTPException(status_code=500, detail=f"LDAP search failed: {str(e)}")
    finally:
        conn.unbind()


@router.get("/ldap/users")
async def get_ldap_users(
    request: Request,
    user=Depends(get_verified_user),
    base_dn: Optional[str] = Query(None, description="Base DN to search from"),
    limit: int = Query(100, description="Max users to return"),
):
    """
    Get users from LDAP for RAGFlow access control.
    Uses LDAP config from Admin UI.
    """
    # Check if user is admin
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    conn, error = get_ldap_connection(request)
    if not conn:
        raise HTTPException(status_code=500, detail=f"LDAP connection failed: {error}")

    try:
        from ldap3 import SUBTREE

        search_base = base_dn or request.app.state.config.LDAP_SEARCH_BASE
        mail_attr = request.app.state.config.LDAP_ATTRIBUTE_FOR_MAIL
        username_attr = request.app.state.config.LDAP_ATTRIBUTE_FOR_USERNAME

        if not search_base:
            raise HTTPException(status_code=400, detail="LDAP search base not configured")

        # Search for users with email
        conn.search(
            search_base=search_base,
            search_filter=f"(&(objectClass=user)({mail_attr}=*))",
            search_scope=SUBTREE,
            attributes=[username_attr, mail_attr, "displayName", "sAMAccountName", "memberOf"],
            size_limit=limit,
        )

        users = []
        for entry in conn.entries:
            user_data = {
                "username": getattr(entry, username_attr, None),
                "email": getattr(entry, mail_attr, None),
                "display_name": entry.displayName.value if hasattr(entry, "displayName") else None,
                "sam_account_name": entry.sAMAccountName.value if hasattr(entry, "sAMAccountName") else None,
                "dn": entry.entry_dn,
                "groups": [],
            }

            # Extract username value
            if user_data["username"] and hasattr(user_data["username"], "value"):
                user_data["username"] = user_data["username"].value
            if user_data["email"] and hasattr(user_data["email"], "value"):
                user_data["email"] = user_data["email"].value

            # Get group memberships
            if hasattr(entry, "memberOf"):
                groups = entry.memberOf.values if hasattr(entry.memberOf, "values") else []
                user_data["groups"] = [g.split(",")[0].replace("CN=", "") for g in groups]

            if user_data["email"]:
                users.append(user_data)

        return {
            "search_base": search_base,
            "count": len(users),
            "users": users,
        }

    except Exception as e:
        log.error(f"LDAP user search failed: {e}")
        raise HTTPException(status_code=500, detail=f"LDAP search failed: {str(e)}")
    finally:
        conn.unbind()


@router.get("/ldap/test")
async def test_ldap_connection(request: Request, user=Depends(get_verified_user)):
    """
    Test LDAP connection using Admin UI config.
    Returns detailed connection info for debugging.
    """
    # Check if user is admin
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    result = {
        "config": {
            "server_host": request.app.state.config.LDAP_SERVER_HOST,
            "server_port": request.app.state.config.LDAP_SERVER_PORT,
            "search_base": request.app.state.config.LDAP_SEARCH_BASE,
            "use_tls": request.app.state.config.LDAP_USE_TLS,
            "app_dn": request.app.state.config.LDAP_APP_DN,
        },
        "tests": [],
    }

    # Test 1: Port connectivity
    import socket
    host = request.app.state.config.LDAP_SERVER_HOST
    port = request.app.state.config.LDAP_SERVER_PORT
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((host, port))
        sock.close()
        result["tests"].append({"name": "port_connectivity", "status": "pass", "message": f"{host}:{port} reachable"})
    except Exception as e:
        result["tests"].append({"name": "port_connectivity", "status": "fail", "message": str(e)})
        return result

    # Test 2: LDAP bind
    conn, error = get_ldap_connection(request)
    if conn:
        result["tests"].append({"name": "ldap_bind", "status": "pass", "message": "Authentication successful"})

        # Test 3: Search base access
        try:
            from ldap3 import BASE
            search_base = request.app.state.config.LDAP_SEARCH_BASE
            conn.search(search_base, "(objectClass=*)", search_scope=BASE)
            result["tests"].append({"name": "search_base_access", "status": "pass", "message": f"Can access {search_base}"})
        except Exception as e:
            result["tests"].append({"name": "search_base_access", "status": "fail", "message": str(e)})

        # Test 4: Count OUs
        try:
            from ldap3 import LEVEL
            conn.search(search_base, "(objectClass=organizationalUnit)", search_scope=LEVEL)
            ou_count = len(conn.entries)
            result["tests"].append({"name": "ou_count", "status": "pass", "message": f"Found {ou_count} organizational units"})
        except Exception as e:
            result["tests"].append({"name": "ou_count", "status": "fail", "message": str(e)})

        # Test 5: Count users
        try:
            from ldap3 import SUBTREE
            mail_attr = request.app.state.config.LDAP_ATTRIBUTE_FOR_MAIL
            conn.search(search_base, f"(&(objectClass=user)({mail_attr}=*))", search_scope=SUBTREE, size_limit=1000)
            user_count = len(conn.entries)
            result["tests"].append({"name": "user_count", "status": "pass", "message": f"Found {user_count} users with email"})
        except Exception as e:
            result["tests"].append({"name": "user_count", "status": "fail", "message": str(e)})

        conn.unbind()
    else:
        result["tests"].append({"name": "ldap_bind", "status": "fail", "message": error})

    # Overall status
    result["overall_status"] = "pass" if all(t["status"] == "pass" for t in result["tests"]) else "fail"

    return result


############################
# RAGFlow API Registry Endpoints
############################


class RAGFlowAPIEntry(BaseModel):
    api_name: str
    api_endpoint: str
    http_method: str = "GET"
    description: Optional[str] = None
    test_parameters: Optional[dict] = None


class RAGFlowAPITestResult(BaseModel):
    api_name: str
    status: str  # success, failed
    response_time_ms: int
    result: Optional[dict] = None
    error: Optional[str] = None


@router.get("/api-registry")
async def get_api_registry(request: Request, user=Depends(get_verified_user)):
    """
    Get all RAGFlow API entries from registry.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()
        rows = db.execute(text("""
            SELECT id, api_name, api_endpoint, http_method, description,
                   test_parameters, last_test_at, last_test_status, last_test_result,
                   llm_generated, llm_model, llm_generated_at, is_active,
                   created_at, updated_at
            FROM ragflow_api_registry
            ORDER BY id
        """)).fetchall()

        result = []
        for row in rows:
            result.append({
                "id": row.id,
                "api_name": row.api_name,
                "api_endpoint": row.api_endpoint,
                "http_method": row.http_method,
                "description": row.description,
                "test_parameters": row.test_parameters,
                "last_test_at": row.last_test_at.isoformat() if row.last_test_at else None,
                "last_test_status": row.last_test_status,
                "last_test_result": row.last_test_result,
                "llm_generated": row.llm_generated,
                "llm_model": row.llm_model,
                "llm_generated_at": row.llm_generated_at.isoformat() if row.llm_generated_at else None,
                "is_active": row.is_active,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "updated_at": row.updated_at.isoformat() if row.updated_at else None,
            })

        return {"count": len(result), "apis": result}

    except Exception as e:
        log.error(f"Failed to get API registry: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.post("/api-registry/test/{api_name}")
async def test_api_endpoint(
    api_name: str,
    request: Request,
    user=Depends(get_verified_user),
    parameters: Optional[dict] = None,
):
    """
    Test a specific RAGFlow API endpoint and save result.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    import time
    import json as json_lib

    db = None
    try:
        db = get_db_session()

        # Get API info
        row = db.execute(text("""
            SELECT api_endpoint, http_method, test_parameters
            FROM ragflow_api_registry
            WHERE api_name = :api_name
        """), {"api_name": api_name}).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail=f"API '{api_name}' not found")

        endpoint = row.api_endpoint
        method = row.http_method
        test_params = parameters or row.test_parameters or {}

        # Execute test
        start_time = time.time()
        test_result = None
        test_error = None
        test_status = "success"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                headers = {
                    "Authorization": f"Bearer {RAGFLOW_API_KEY}",
                    "Accept": "application/json",
                }

                url = f"{RAGFLOW_API_URL}{endpoint}"

                if method == "GET":
                    response = await client.get(url, headers=headers, params=test_params)
                elif method == "POST":
                    response = await client.post(url, headers=headers, json=test_params)
                elif method == "PUT":
                    response = await client.put(url, headers=headers, json=test_params)
                elif method == "DELETE":
                    response = await client.delete(url, headers=headers)
                else:
                    raise ValueError(f"Unsupported method: {method}")

                test_result = response.json()
                if response.status_code >= 400:
                    test_status = "failed"
                    test_error = f"HTTP {response.status_code}"

        except Exception as e:
            test_status = "failed"
            test_error = str(e)

        elapsed_ms = int((time.time() - start_time) * 1000)

        # Save result
        db.execute(text("""
            UPDATE ragflow_api_registry
            SET last_test_at = CURRENT_TIMESTAMP,
                last_test_status = :status,
                last_test_result = :result,
                updated_at = CURRENT_TIMESTAMP
            WHERE api_name = :api_name
        """), {
            "status": test_status,
            "result": json_lib.dumps(test_result) if test_result else None,
            "api_name": api_name
        })
        db.commit()

        return RAGFlowAPITestResult(
            api_name=api_name,
            status=test_status,
            response_time_ms=elapsed_ms,
            result=test_result,
            error=test_error,
        )

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"API test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.post("/api-registry/generate")
async def generate_api_list_with_llm(
    request: Request,
    user=Depends(get_verified_user),
    model: str = "gpt-4o-mini",
):
    """
    Use LLM to discover and generate RAGFlow API list.
    Calls OpenAPI spec or scans API documentation.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    # For now, return a message indicating this is a placeholder
    # In production, this would call LangGraph or OpenAI to analyze RAGFlow docs
    return {
        "status": "not_implemented",
        "message": "LLM API generation feature coming soon. Use manual entry or import from OpenAPI spec.",
        "model": model,
    }


############################
# LDAP Sync Endpoints
############################


class LDAPSyncRequest(BaseModel):
    sync_type: str = "full"  # full, incremental, ou_only, user_only


class LDAPUserWithRAGFlow(BaseModel):
    id: int
    dn: str
    sam_account_name: str
    email: Optional[str]
    display_name: Optional[str]
    department: Optional[str]
    ou_dn: Optional[str]
    ou_name: Optional[str]
    sync_status: str
    ragflow_user_status: str
    webui_user_id: Optional[str]
    dataset_count: int = 0


@router.post("/ldap/sync")
async def sync_ldap_to_database(
    request: Request,
    sync_request: LDAPSyncRequest,
    user=Depends(get_verified_user),
):
    """
    Sync LDAP organizational units and users to PostgreSQL.
    Stores in ldap_* tables for RAGFlow dataset mapping.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    from ldap3 import SUBTREE, LEVEL

    conn_ldap, error = get_ldap_connection(request)
    if not conn_ldap:
        raise HTTPException(status_code=500, detail=f"LDAP connection failed: {error}")

    db = None
    try:
        db = get_db_session()
        search_base = request.app.state.config.LDAP_SEARCH_BASE
        mail_attr = request.app.state.config.LDAP_ATTRIBUTE_FOR_MAIL

        stats = {
            "ous_synced": 0,
            "groups_synced": 0,
            "users_synced": 0,
            "errors": [],
        }

        # Start sync history
        result = db.execute(text("""
            INSERT INTO ldap_sync_history (sync_type, started_at, status, triggered_by)
            VALUES (:sync_type, CURRENT_TIMESTAMP, 'running', 'manual')
            RETURNING id
        """), {"sync_type": sync_request.sync_type})
        sync_id = result.fetchone()[0]
        db.commit()

        # Sync OUs
        if sync_request.sync_type in ["full", "ou_only"]:
            conn_ldap.search(
                search_base=search_base,
                search_filter="(objectClass=organizationalUnit)",
                search_scope=SUBTREE,
                attributes=["name", "description", "distinguishedName"],
            )

            for entry in conn_ldap.entries:
                try:
                    dn = entry.entry_dn
                    ou_name = entry.name.value if hasattr(entry, "name") else None
                    description = entry.description.value if hasattr(entry, "description") else None

                    # Extract parent DN
                    parts = dn.split(",", 1)
                    parent_dn = parts[1] if len(parts) > 1 else None

                    # Determine OU type based on naming convention
                    ou_type = "department"
                    if ou_name:
                        if ou_name.startswith("P_") or ou_name.startswith("B_"):
                            ou_type = "department"
                        elif ou_name.startswith("CT_"):
                            ou_type = "project"
                        elif ou_name.startswith("CTY_"):
                            ou_type = "company"

                    db.execute(text("""
                        INSERT INTO ldap_organizational_units (dn, ou_name, parent_dn, ou_type, description, sync_status, last_sync_at)
                        VALUES (:dn, :ou_name, :parent_dn, :ou_type, :description, 'synced', CURRENT_TIMESTAMP)
                        ON CONFLICT (dn) DO UPDATE SET
                            ou_name = EXCLUDED.ou_name,
                            parent_dn = EXCLUDED.parent_dn,
                            ou_type = EXCLUDED.ou_type,
                            description = EXCLUDED.description,
                            sync_status = 'synced',
                            last_sync_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP
                    """), {"dn": dn, "ou_name": ou_name, "parent_dn": parent_dn, "ou_type": ou_type, "description": description})

                    stats["ous_synced"] += 1

                except Exception as e:
                    stats["errors"].append(f"OU sync error: {str(e)}")

        # Sync Users
        if sync_request.sync_type in ["full", "user_only"]:
            conn_ldap.search(
                search_base=search_base,
                search_filter=f"(&(objectClass=user)({mail_attr}=*))",
                search_scope=SUBTREE,
                attributes=["sAMAccountName", mail_attr, "displayName", "givenName", "sn",
                           "department", "title", "userAccountControl", "distinguishedName"],
            )

            for entry in conn_ldap.entries:
                try:
                    dn = entry.entry_dn
                    sam = entry.sAMAccountName.value if hasattr(entry, "sAMAccountName") else None
                    email = getattr(entry, mail_attr).value if hasattr(entry, mail_attr) else None
                    display_name = entry.displayName.value if hasattr(entry, "displayName") else None
                    first_name = entry.givenName.value if hasattr(entry, "givenName") else None
                    last_name = entry.sn.value if hasattr(entry, "sn") else None
                    department = entry.department.value if hasattr(entry, "department") else None
                    title = entry.title.value if hasattr(entry, "title") else None
                    uac = entry.userAccountControl.value if hasattr(entry, "userAccountControl") else None

                    # Extract OU DN from user DN
                    parts = dn.split(",", 1)
                    ou_dn = parts[1] if len(parts) > 1 else None

                    # Check if user is active (UAC flag 2 = disabled)
                    is_active = True
                    if uac:
                        try:
                            is_active = not (int(uac) & 2)
                        except:
                            pass

                    db.execute(text("""
                        INSERT INTO ldap_users (dn, sam_account_name, email, display_name, first_name, last_name,
                                               department, title, ou_dn, user_account_control, is_active,
                                               sync_status, last_sync_at)
                        VALUES (:dn, :sam, :email, :display_name, :first_name, :last_name,
                                :department, :title, :ou_dn, :uac, :is_active, 'synced', CURRENT_TIMESTAMP)
                        ON CONFLICT (dn) DO UPDATE SET
                            sam_account_name = EXCLUDED.sam_account_name,
                            email = EXCLUDED.email,
                            display_name = EXCLUDED.display_name,
                            first_name = EXCLUDED.first_name,
                            last_name = EXCLUDED.last_name,
                            department = EXCLUDED.department,
                            title = EXCLUDED.title,
                            ou_dn = EXCLUDED.ou_dn,
                            user_account_control = EXCLUDED.user_account_control,
                            is_active = EXCLUDED.is_active,
                            sync_status = 'synced',
                            last_sync_at = CURRENT_TIMESTAMP,
                            updated_at = CURRENT_TIMESTAMP
                    """), {
                        "dn": dn, "sam": sam, "email": email, "display_name": display_name,
                        "first_name": first_name, "last_name": last_name, "department": department,
                        "title": title, "ou_dn": ou_dn, "uac": uac, "is_active": is_active
                    })

                    stats["users_synced"] += 1

                except Exception as e:
                    stats["errors"].append(f"User sync error: {str(e)}")

        # Update sync history
        db.execute(text("""
            UPDATE ldap_sync_history
            SET completed_at = CURRENT_TIMESTAMP,
                status = :status,
                ous_synced = :ous_synced,
                groups_synced = :groups_synced,
                users_synced = :users_synced,
                errors_count = :errors_count,
                error_log = :error_log
            WHERE id = :sync_id
        """), {
            "status": "success" if not stats["errors"] else "partial",
            "ous_synced": stats["ous_synced"],
            "groups_synced": stats["groups_synced"],
            "users_synced": stats["users_synced"],
            "errors_count": len(stats["errors"]),
            "error_log": "\n".join(stats["errors"]) if stats["errors"] else None,
            "sync_id": sync_id,
        })
        db.commit()

        # Invalidate LDAP tree cache after successful sync
        cache_invalidated = await invalidate_cache_pattern(f"{LDAP_CACHE_PREFIX}*")
        log.info(f"LDAP sync completed, invalidated {cache_invalidated} cache entries")

        return {
            "status": "success" if not stats["errors"] else "partial",
            "sync_id": sync_id,
            "stats": stats,
            "cache_invalidated": cache_invalidated,
        }

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"LDAP sync failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn_ldap.unbind()
        if db:
            db.close()


@router.get("/ldap/tree")
async def get_ldap_tree(
    request: Request,
    user=Depends(get_verified_user),
):
    """
    Get LDAP tree view from PostgreSQL (synced data).
    Returns hierarchical structure for AG Grid tree display.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()
        # Get tree view data
        rows = db.execute(text("""
            SELECT node_type, id, dn, name, parent_dn, ou_type, sync_status,
                   ragflow_dataset_id, email, ragflow_user_status
            FROM ldap_tree_view
            ORDER BY node_type, name
        """)).fetchall()

        result = []
        for row in rows:
            result.append({
                "node_type": row.node_type,
                "id": row.id,
                "dn": row.dn,
                "name": row.name,
                "parent_dn": row.parent_dn,
                "ou_type": row.ou_type,
                "sync_status": row.sync_status,
                "ragflow_dataset_id": row.ragflow_dataset_id,
                "email": row.email,
                "ragflow_user_status": row.ragflow_user_status,
            })

        return {"count": len(result), "tree": result}

    except Exception as e:
        log.error(f"Failed to get LDAP tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/tree-enhanced")
async def get_ldap_tree_enhanced(
    request: Request,
    user=Depends(get_verified_user),
    expanded_ids: Optional[str] = Query(None, description="Comma-separated list of expanded node IDs"),
    default_expand_level: int = Query(2, description="Default expand level (0=collapsed, -1=all)"),
    filter_type: Optional[str] = Query(None, description="Filter by node_type (ou, user)"),
    use_cache: bool = Query(True, description="Use cached data if available"),
):
    """
    Get LDAP tree with enhanced tree data processing.
    Returns both nested tree structure and flat data for AG Grid.

    Uses TreeProcessor utility for:
    - Proper tree building with depth/path calculation
    - Expansion state management
    - Tree statistics
    - Cache key generation

    Caching:
    - Results are cached in Redis for TREE_CACHE_TTL seconds (default 300s)
    - Set use_cache=false to bypass cache
    - Cache is automatically invalidated on LDAP sync
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    # Generate cache key (excluding expanded_ids since it's UI state)
    cache_key = make_cache_key(
        f"{LDAP_CACHE_PREFIX}enhanced:",
        filter_type=filter_type or "all",
        default_expand_level=default_expand_level,
    )

    # Try to get from cache
    if use_cache:
        cached = await get_cached_data(cache_key)
        if cached:
            # Apply expanded_ids to cached data if provided
            if expanded_ids:
                expanded_set = set(expanded_ids.split(","))
                # Re-process with UI expansion state
                tree_response = process_tree_response(
                    flat_data=cached.get("flat", []),
                    id_field="id",
                    parent_field="parent_id",
                    label_field="name",
                    expanded_ids=expanded_set,
                    default_expand_level=default_expand_level,
                )
                return {
                    **cached,
                    "tree": [node.model_dump() for node in tree_response.tree],
                    "from_cache": True,
                }
            return {**cached, "from_cache": True}

    db = None
    try:
        db = get_db_session()

        # Build query with optional filter
        query = """
            SELECT node_type, id, dn, name, parent_dn, ou_type, sync_status,
                   ragflow_dataset_id, email, ragflow_user_status
            FROM ldap_tree_view
        """
        params = {}

        if filter_type:
            query += " WHERE node_type = :filter_type"
            params["filter_type"] = filter_type

        query += " ORDER BY node_type, name"

        rows = db.execute(text(query), params).fetchall()

        # Convert to list of dicts
        flat_data = []
        for row in rows:
            flat_data.append({
                "id": str(row.id),
                "name": row.name or "",
                "parent_id": str(row.parent_dn) if row.parent_dn else None,
                "node_type": row.node_type,
                "dn": row.dn,
                "parent_dn": row.parent_dn,
                "ou_type": row.ou_type,
                "sync_status": row.sync_status,
                "ragflow_dataset_id": row.ragflow_dataset_id,
                "email": row.email,
                "ragflow_user_status": row.ragflow_user_status,
            })

        # Parse expanded IDs
        expanded_set = None
        if expanded_ids:
            expanded_set = set(expanded_ids.split(","))

        # Process tree using utility
        tree_response = process_tree_response(
            flat_data=flat_data,
            id_field="id",
            parent_field="parent_id",
            label_field="name",
            expanded_ids=expanded_set,
            default_expand_level=default_expand_level,
        )

        result = {
            "count": len(flat_data),
            "tree": [node.model_dump() for node in tree_response.tree],
            "flat": tree_response.flat,
            "stats": tree_response.stats.model_dump(),
            "cache_key": tree_response.cache_key,
            "from_cache": False,
        }

        # Store in cache (without expanded_ids state)
        await set_cached_data(cache_key, result)

        return result

    except Exception as e:
        log.error(f"Failed to get enhanced LDAP tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/tree-recursive")
async def get_ldap_tree_recursive(
    request: Request,
    user=Depends(get_verified_user),
    root_dn: Optional[str] = Query(None, description="Root DN to start from (default: all roots)"),
    max_depth: int = Query(10, description="Maximum tree depth to retrieve"),
):
    """
    Get LDAP tree using PostgreSQL recursive CTE for optimal performance.
    Useful for large trees where building in Python is slow.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()

        # Use recursive CTE for efficient tree retrieval
        if root_dn:
            query = text("""
                WITH RECURSIVE tree AS (
                    -- Anchor: start from specific root
                    SELECT id, dn, ou_name as name, parent_dn, ou_type, sync_status,
                           ragflow_dataset_id, 0 AS depth, ARRAY[id::text] AS path_ids
                    FROM ldap_organizational_units
                    WHERE dn = :root_dn

                    UNION ALL

                    -- Recursive: children
                    SELECT ou.id, ou.dn, ou.ou_name, ou.parent_dn, ou.ou_type, ou.sync_status,
                           ou.ragflow_dataset_id, t.depth + 1, t.path_ids || ou.id::text
                    FROM ldap_organizational_units ou
                    INNER JOIN tree t ON ou.parent_dn = t.dn
                    WHERE t.depth < :max_depth
                )
                SELECT * FROM tree
                ORDER BY depth, name
            """)
            params = {"root_dn": root_dn, "max_depth": max_depth}
        else:
            query = text("""
                WITH RECURSIVE tree AS (
                    -- Anchor: all roots (no parent)
                    SELECT id, dn, ou_name as name, parent_dn, ou_type, sync_status,
                           ragflow_dataset_id, 0 AS depth, ARRAY[id::text] AS path_ids
                    FROM ldap_organizational_units
                    WHERE parent_dn IS NULL OR parent_dn NOT IN (SELECT dn FROM ldap_organizational_units)

                    UNION ALL

                    -- Recursive: children
                    SELECT ou.id, ou.dn, ou.ou_name, ou.parent_dn, ou.ou_type, ou.sync_status,
                           ou.ragflow_dataset_id, t.depth + 1, t.path_ids || ou.id::text
                    FROM ldap_organizational_units ou
                    INNER JOIN tree t ON ou.parent_dn = t.dn
                    WHERE t.depth < :max_depth
                )
                SELECT * FROM tree
                ORDER BY depth, name
            """)
            params = {"max_depth": max_depth}

        rows = db.execute(query, params).fetchall()

        result = []
        for row in rows:
            result.append({
                "id": str(row.id),
                "dn": row.dn,
                "name": row.name,
                "parent_dn": row.parent_dn,
                "ou_type": row.ou_type,
                "sync_status": row.sync_status,
                "ragflow_dataset_id": row.ragflow_dataset_id,
                "depth": row.depth,
                "path_ids": row.path_ids,
            })

        return {
            "count": len(result),
            "tree": result,
            "query_type": "recursive_cte",
            "max_depth": max_depth,
        }

    except Exception as e:
        log.error(f"Failed to get recursive LDAP tree: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/node/{node_id}/ancestors")
async def get_node_ancestors(
    node_id: str,
    request: Request,
    user=Depends(get_verified_user),
):
    """
    Get all ancestors of a node (path from root to parent).
    Useful for expanding tree to a specific node.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()

        query = text("""
            WITH RECURSIVE ancestors AS (
                -- Start from target node
                SELECT id, dn, ou_name as name, parent_dn, 0 AS depth
                FROM ldap_organizational_units
                WHERE id = :node_id

                UNION ALL

                -- Traverse up to parent
                SELECT ou.id, ou.dn, ou.ou_name, ou.parent_dn, a.depth + 1
                FROM ldap_organizational_units ou
                INNER JOIN ancestors a ON ou.dn = a.parent_dn
            )
            SELECT * FROM ancestors
            WHERE depth > 0  -- Exclude the node itself
            ORDER BY depth DESC  -- Root first
        """)

        rows = db.execute(query, {"node_id": node_id}).fetchall()

        ancestors = []
        for row in rows:
            ancestors.append({
                "id": str(row.id),
                "dn": row.dn,
                "name": row.name,
                "parent_dn": row.parent_dn,
            })

        return {
            "node_id": node_id,
            "ancestor_count": len(ancestors),
            "ancestors": ancestors,
            "path": " / ".join([a["name"] for a in ancestors]),
        }

    except Exception as e:
        log.error(f"Failed to get ancestors: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/node/{node_id}/descendants")
async def get_node_descendants(
    node_id: str,
    request: Request,
    user=Depends(get_verified_user),
    include_users: bool = Query(False, description="Include users under OUs"),
    max_depth: int = Query(10, description="Maximum depth to retrieve"),
):
    """
    Get all descendants of a node (all children, grandchildren, etc.).
    Useful for batch operations on subtree.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()

        # First get the node's DN
        node = db.execute(text("""
            SELECT dn FROM ldap_organizational_units WHERE id = :node_id
        """), {"node_id": node_id}).fetchone()

        if not node:
            raise HTTPException(status_code=404, detail=f"Node {node_id} not found")

        root_dn = node.dn

        # Get OU descendants
        query = text("""
            WITH RECURSIVE descendants AS (
                SELECT id, dn, ou_name as name, parent_dn, 1 AS depth
                FROM ldap_organizational_units
                WHERE parent_dn = :root_dn

                UNION ALL

                SELECT ou.id, ou.dn, ou.ou_name, ou.parent_dn, d.depth + 1
                FROM ldap_organizational_units ou
                INNER JOIN descendants d ON ou.parent_dn = d.dn
                WHERE d.depth < :max_depth
            )
            SELECT * FROM descendants
            ORDER BY depth, name
        """)

        rows = db.execute(query, {"root_dn": root_dn, "max_depth": max_depth}).fetchall()

        descendants = []
        for row in rows:
            descendants.append({
                "id": str(row.id),
                "dn": row.dn,
                "name": row.name,
                "parent_dn": row.parent_dn,
                "depth": row.depth,
                "type": "ou",
            })

        # Optionally include users
        users = []
        if include_users:
            # Get all DNs including root
            all_dns = [root_dn] + [d["dn"] for d in descendants]

            user_query = text("""
                SELECT id, dn, display_name as name, email, ou_dn, department
                FROM ldap_users
                WHERE ou_dn = ANY(:dns)
                ORDER BY display_name
            """)

            user_rows = db.execute(user_query, {"dns": all_dns}).fetchall()

            for row in user_rows:
                users.append({
                    "id": str(row.id),
                    "dn": row.dn,
                    "name": row.name,
                    "email": row.email,
                    "ou_dn": row.ou_dn,
                    "department": row.department,
                    "type": "user",
                })

        return {
            "node_id": node_id,
            "root_dn": root_dn,
            "ou_count": len(descendants),
            "user_count": len(users) if include_users else None,
            "descendants": descendants,
            "users": users if include_users else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Failed to get descendants: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/users-with-ragflow")
async def get_ldap_users_with_ragflow(
    request: Request,
    user=Depends(get_verified_user),
    ou_dn: Optional[str] = Query(None, description="Filter by OU DN"),
    limit: int = Query(100, description="Max users to return"),
    offset: int = Query(0, description="Offset for pagination"),
):
    """
    Get LDAP users with RAGFlow status from PostgreSQL.
    Uses ldap_users_ragflow_view for combined data.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()
        if ou_dn:
            rows = db.execute(text("""
                SELECT id, sam_account_name, email, display_name, department,
                       ou_dn, ou_name, sync_status, ragflow_user_status,
                       webui_user_id, webui_account_status, dataset_count
                FROM ldap_users_ragflow_view
                WHERE ou_dn = :ou_dn
                ORDER BY display_name
                LIMIT :limit OFFSET :offset
            """), {"ou_dn": ou_dn, "limit": limit, "offset": offset}).fetchall()

            total = db.execute(text("""
                SELECT COUNT(*) FROM ldap_users_ragflow_view WHERE ou_dn = :ou_dn
            """), {"ou_dn": ou_dn}).fetchone()[0]
        else:
            rows = db.execute(text("""
                SELECT id, sam_account_name, email, display_name, department,
                       ou_dn, ou_name, sync_status, ragflow_user_status,
                       webui_user_id, webui_account_status, dataset_count
                FROM ldap_users_ragflow_view
                ORDER BY display_name
                LIMIT :limit OFFSET :offset
            """), {"limit": limit, "offset": offset}).fetchall()

            total = db.execute(text("""
                SELECT COUNT(*) FROM ldap_users_ragflow_view
            """)).fetchone()[0]

        users = []
        for row in rows:
            users.append({
                "id": row.id,
                "sam_account_name": row.sam_account_name,
                "email": row.email,
                "display_name": row.display_name,
                "department": row.department,
                "ou_dn": row.ou_dn,
                "ou_name": row.ou_name,
                "sync_status": row.sync_status,
                "ragflow_user_status": row.ragflow_user_status,
                "webui_user_id": row.webui_user_id,
                "webui_account_status": row.webui_account_status,
                "dataset_count": row.dataset_count,
            })

        return {
            "total": total,
            "count": len(users),
            "offset": offset,
            "limit": limit,
            "users": users,
        }

    except Exception as e:
        log.error(f"Failed to get LDAP users: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


@router.get("/ldap/sync-history")
async def get_sync_history(
    request: Request,
    user=Depends(get_verified_user),
    limit: int = Query(10, description="Max records to return"),
):
    """
    Get LDAP sync history.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    db = None
    try:
        db = get_db_session()

        rows = db.execute(text("""
            SELECT id, sync_type, started_at, completed_at, status,
                   ous_synced, groups_synced, users_synced, errors_count,
                   triggered_by
            FROM ldap_sync_history
            ORDER BY started_at DESC
            LIMIT :limit
        """), {"limit": limit}).fetchall()

        history = []
        for row in rows:
            history.append({
                "id": row.id,
                "sync_type": row.sync_type,
                "started_at": row.started_at.isoformat() if row.started_at else None,
                "completed_at": row.completed_at.isoformat() if row.completed_at else None,
                "status": row.status,
                "ous_synced": row.ous_synced,
                "groups_synced": row.groups_synced,
                "users_synced": row.users_synced,
                "errors_count": row.errors_count,
                "triggered_by": row.triggered_by,
            })

        return {"count": len(history), "history": history}

    except Exception as e:
        log.error(f"Failed to get sync history: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db:
            db.close()


############################
# Cache Management Endpoints
############################


@router.delete("/ldap/cache")
async def clear_ldap_cache(
    request: Request,
    user=Depends(get_verified_user),
    pattern: str = Query("*", description="Cache key pattern to clear (default: all LDAP cache)"),
):
    """
    Clear LDAP tree cache manually.
    Useful for forcing a refresh after external changes.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    try:
        full_pattern = f"{LDAP_CACHE_PREFIX}{pattern}"
        invalidated = await invalidate_cache_pattern(full_pattern)
        return {
            "status": "success",
            "pattern": full_pattern,
            "keys_invalidated": invalidated,
        }
    except Exception as e:
        log.error(f"Failed to clear cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ldap/cache/stats")
async def get_cache_stats(
    request: Request,
    user=Depends(get_verified_user),
):
    """
    Get LDAP cache statistics.
    Shows number of cached keys and memory usage if available.
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    cache = get_cache_client()
    if not cache:
        return {
            "status": "disabled",
            "message": "Redis caching is not configured (REDIS_URL not set)",
        }

    try:
        # Count LDAP cache keys
        keys = await cache.keys(f"{LDAP_CACHE_PREFIX}*")
        key_count = len(keys) if keys else 0

        # Get TTL info for sample keys
        ttl_info = []
        if keys:
            for key in keys[:5]:  # Sample first 5 keys
                ttl = await cache.ttl(key)
                ttl_info.append({"key": key, "ttl_seconds": ttl})

        return {
            "status": "enabled",
            "prefix": LDAP_CACHE_PREFIX,
            "default_ttl": TREE_CACHE_TTL,
            "key_count": key_count,
            "sample_keys": ttl_info,
        }
    except Exception as e:
        log.error(f"Failed to get cache stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
