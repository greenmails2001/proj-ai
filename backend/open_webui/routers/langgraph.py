"""
LangGraph Integration Router
Provides API endpoints for LangGraph OSS workflow management in Open WebUI

Configurable via environment variables:
- LANGGRAPH_API_URL: Internal URL (default: http://langgraph-oss:8000)
- LANGGRAPH_PUBLIC_URL: Public URL for browser access (optional)

This router proxies requests to LangGraph server, solving CORS/network issues
when browser cannot directly access LangGraph.
"""

from typing import Dict, Any, Optional, List
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
import logging
import httpx
import os
from datetime import datetime

from open_webui.utils.auth import get_current_user, get_admin_user
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS.get("LANGGRAPH", "INFO"))

router = APIRouter()

# LangGraph Configuration
# Internal URL for backend-to-backend communication (Docker network)
# This is used by Open WebUI backend to proxy requests to LangGraph
LANGGRAPH_API_URL = os.getenv("LANGGRAPH_API_URL", "http://langgraph-oss:8000")

# Public URL for browser direct access (optional, for visualization tools only)
# Only needed if browser needs direct LangGraph access (e.g., LangGraph Studio)
# Most cases: browser → Open WebUI backend → LangGraph (no public URL needed)
LANGGRAPH_PUBLIC_URL = os.getenv("LANGGRAPH_PUBLIC_URL", "")


############################
# Pydantic Models
############################

class WorkflowStatusResponse(BaseModel):
    """Workflow status response"""
    thread_id: str
    status: str  # not_found, in_progress, completed, error, disconnected
    message: Optional[str] = None
    pattern: Optional[str] = None
    task_tree: Optional[Dict[str, Any]] = None
    workflow_steps: Optional[List[Dict[str, Any]]] = None
    progress: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class LangGraphHealthResponse(BaseModel):
    """LangGraph health check response"""
    status: str
    langgraph_url: str
    connected: bool
    version: Optional[str] = None


############################
# Workflow API Endpoints
############################

@router.get("/workflow/{thread_id}")
async def get_workflow_status(
    thread_id: str,
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get workflow status for a thread (chat).

    Proxies to LangGraph OSS Server /api/n9/workflow/{thread_id} endpoint.
    This solves browser CORS/network issues by routing through Open WebUI backend.

    Args:
        thread_id: UUID of the chat/thread

    Returns:
        Workflow status including task_tree, workflow_steps, progress
    """
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{LANGGRAPH_API_URL}/api/n9/workflow/{thread_id}",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code == 404:
                return {
                    "thread_id": thread_id,
                    "status": "not_found",
                    "message": "No workflow found for this thread"
                }

            if response.status_code != 200:
                log.warning(f"LangGraph workflow status error: {response.text}")
                return {
                    "thread_id": thread_id,
                    "status": "error",
                    "message": f"LangGraph error: {response.status_code}"
                }

            return response.json()

    except (httpx.TimeoutException, httpx.ConnectError) as e:
        log.warning(f"Cannot connect to LangGraph server: {e}")
        return {
            "thread_id": thread_id,
            "status": "disconnected",
            "message": f"Cannot connect to LangGraph server at {LANGGRAPH_API_URL}"
        }
    except Exception as e:
        log.error(f"Workflow status proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch workflow status: {str(e)}"
        )


@router.get("/health")
async def langgraph_health_check(
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Check LangGraph server health and connectivity.

    Returns:
        Health status including connection status
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{LANGGRAPH_API_URL}/health")

            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "healthy",
                    "langgraph_url": LANGGRAPH_API_URL,
                    "connected": True,
                    "version": data.get("version"),
                    "details": data
                }
            else:
                return {
                    "status": "unhealthy",
                    "langgraph_url": LANGGRAPH_API_URL,
                    "connected": True,
                    "message": f"LangGraph returned status {response.status_code}"
                }

    except (httpx.TimeoutException, httpx.ConnectError) as e:
        return {
            "status": "disconnected",
            "langgraph_url": LANGGRAPH_API_URL,
            "connected": False,
            "message": str(e)
        }
    except Exception as e:
        log.error(f"LangGraph health check error: {e}")
        return {
            "status": "error",
            "langgraph_url": LANGGRAPH_API_URL,
            "connected": False,
            "message": str(e)
        }


############################
# Run/Invoke Proxy Endpoints
############################

@router.post("/runs/invoke")
async def langgraph_invoke(
    request_data: Dict[str, Any],
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Proxy endpoint to forward invoke requests to LangGraph OSS Server.

    This allows frontend components to call LangGraph without CORS issues.
    """
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/runs/invoke",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="LangGraph server timeout (>120s)"
        )
    except httpx.ConnectError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cannot connect to LangGraph server at {LANGGRAPH_API_URL}"
        )
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"LangGraph invoke proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Proxy error: {str(e)}"
        )


@router.post("/runs/stream")
async def langgraph_stream(
    request_data: Dict[str, Any],
    user=Depends(get_current_user)
):
    """
    Proxy endpoint for streaming responses from LangGraph.

    Note: This is a simplified version. For true SSE streaming,
    consider using StreamingResponse.
    """
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/runs/stream",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="LangGraph server timeout"
        )
    except httpx.ConnectError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Cannot connect to LangGraph server at {LANGGRAPH_API_URL}"
        )
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"LangGraph stream proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Proxy error: {str(e)}"
        )


############################
# Configuration Endpoints
############################

@router.get("/config")
async def get_langgraph_config(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Get current LangGraph configuration (admin only).

    Returns:
        Current configuration including URLs

    Note:
        - langgraph_api_url: Internal Docker URL (backend → LangGraph)
        - langgraph_public_url: External domain (browser → LangGraph, optional)
          Only needed for LangGraph Studio or direct browser visualization.
          Most API calls go through this proxy, so public URL is rarely needed.
    """
    return {
        "langgraph_api_url": LANGGRAPH_API_URL,
        "langgraph_public_url": LANGGRAPH_PUBLIC_URL or "(not configured)",
        "note": "All workflow API calls are proxied through Open WebUI backend. Public URL only needed for direct browser access (e.g., LangGraph Studio).",
        "env_vars": {
            "LANGGRAPH_API_URL": os.getenv("LANGGRAPH_API_URL", "(default: http://langgraph-oss:8000)"),
            "LANGGRAPH_PUBLIC_URL": os.getenv("LANGGRAPH_PUBLIC_URL", "(not set)")
        }
    }
