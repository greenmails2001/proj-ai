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
# Note: LangGraph OSS uses HTTPS with self-signed cert
LANGGRAPH_API_URL = os.getenv("LANGGRAPH_API_URL", "https://langgraph-oss:8000")


def _resolve_langgraph_tls_verify():
    """TLS verification for internal langgraph-oss calls — env-configurable, never
    hardcoded off (mirrors AGENTCLI_L2_GATE_VERIFY_TLS / AIACCESS_REGISTRY_VERIFY_TLS).
    LANGGRAPH_PROXY_VERIFY_TLS: unset/"0" -> False (internal self-signed cert);
    "1" -> True; any other value -> CA bundle path."""
    raw = os.getenv("LANGGRAPH_PROXY_VERIFY_TLS", "0").strip()
    if raw in ("", "0", "false", "False"):
        return False
    if raw in ("1", "true", "True"):
        return True
    return raw


_LG_TLS_VERIFY = _resolve_langgraph_tls_verify()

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
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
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
        async with httpx.AsyncClient(timeout=5.0, verify=_LG_TLS_VERIFY) as client:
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
        async with httpx.AsyncClient(timeout=120.0, verify=_LG_TLS_VERIFY) as client:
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
        async with httpx.AsyncClient(timeout=300.0, verify=_LG_TLS_VERIFY) as client:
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
# Oracle Admin Proxy Endpoints
############################

@router.get("/admin/oracle/dashboard")
async def oracle_dashboard(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Get Oracle admin dashboard summary."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.get(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/dashboard",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.get("/admin/oracle/connections")
async def oracle_list_connections(
    active_only: bool = False,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """List Oracle connections."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.get(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections",
                params={"active_only": active_only},
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections")
async def oracle_create_connection(
    data: Dict[str, Any],
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Create Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections",
                json=data,
                headers={"Content-Type": "application/json"}
            )
            if response.status_code not in [200, 201]:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections/{connection_id}/test")
async def oracle_test_connection(
    connection_id: int,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Test Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=60.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/test",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections/{connection_id}/scan")
async def oracle_scan_schemas(
    connection_id: int,
    data: Dict[str, Any] = None,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Scan Oracle schemas."""
    try:
        async with httpx.AsyncClient(timeout=300.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/scan",
                json=data or {"connection_id": connection_id, "scan_type": "full"},
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections/{connection_id}/activate")
async def oracle_activate_connection(
    connection_id: int,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Activate Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/activate",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections/{connection_id}/deactivate")
async def oracle_deactivate_connection(
    connection_id: int,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Deactivate Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/deactivate",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.post("/admin/oracle/connections/{connection_id}/set-default")
async def oracle_set_default_connection(
    connection_id: int,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Set Oracle connection as default."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.post(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/set-default",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.delete("/admin/oracle/connections/{connection_id}")
async def oracle_delete_connection(
    connection_id: int,
    user=Depends(get_admin_user)
):
    """Delete Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.delete(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code not in [200, 204]:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return JSONResponse(status_code=204, content=None)
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.get("/admin/oracle/connections/{connection_id}/schemas")
async def oracle_list_schemas(
    connection_id: int,
    active_only: bool = False,
    user=Depends(get_admin_user)
) -> List[Dict[str, Any]]:
    """List schemas for Oracle connection."""
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.get(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/connections/{connection_id}/schemas",
                params={"active_only": active_only},
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


@router.get("/admin/oracle/tools")
async def oracle_list_tools(
    connection_id: int = None,
    active_only: bool = True,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """List MCP tools."""
    try:
        params = {"active_only": active_only}
        if connection_id:
            params["connection_id"] = connection_id
        async with httpx.AsyncClient(timeout=30.0, verify=_LG_TLS_VERIFY) as client:
            response = await client.get(
                f"{LANGGRAPH_API_URL}/api/admin/oracle/tools",
                params=params,
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to LangGraph at {LANGGRAPH_API_URL}")


############################
# Configuration Endpoints
############################

############################
# Frame-C Context Proxies (D2.7, D2.8, D2.9)
# Proxy these calls to langgraph-server so frontend doesn't need direct access.
############################

@router.post("/v1/chat/detect-context")
async def proxy_detect_context(body: Dict[str, Any], user=Depends(get_current_user)) -> Dict[str, Any]:
    """Proxy to langgraph /api/v1/chat/detect-context (D2.2)."""
    async with httpx.AsyncClient(timeout=20.0, verify=_LG_TLS_VERIFY) as client:
        try:
            resp = await client.post(
                f"{LANGGRAPH_API_URL}/api/v1/chat/detect-context",
                json=body,
                headers={"Content-Type": "application/json"},
            )
            if resp.status_code >= 400:
                # Don't raise — return a safe default so FrameC doesn't break
                return {"type": "default", "confidence": 0.0, "ref_label": None}
            return resp.json()
        except httpx.HTTPError as e:
            log.warning("detect-context proxy failed: %s", e)
            return {"type": "default", "confidence": 0.0, "ref_label": None}


@router.get("/v1/bpmn/current-node")
async def proxy_bpmn_current_node(
    process_id: str,
    active_node: Optional[str] = None,
    user=Depends(get_current_user),
) -> Dict[str, Any]:
    """Proxy to langgraph /api/v1/bpmn/current-node (D2.8)."""
    params = {"process_id": process_id}
    if active_node:
        params["active_node"] = active_node
    async with httpx.AsyncClient(timeout=10.0, verify=_LG_TLS_VERIFY) as client:
        try:
            resp = await client.get(
                f"{LANGGRAPH_API_URL}/api/v1/bpmn/current-node",
                params=params,
            )
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return resp.json()
        except httpx.HTTPError as e:
            raise HTTPException(status_code=503, detail=str(e))


@router.get("/v1/kb/user-workspaces")
async def proxy_user_workspaces(
    username: str = "",
    user=Depends(get_current_user),
) -> Dict[str, Any]:
    """Proxy to langgraph /api/v1/kb/user-workspaces (D12.10).

    IDOR guard (2026-07-22 security review): non-admin callers may only query
    THEIR OWN workspaces — the client-supplied ``username`` is ignored and the
    identity is derived from the authenticated session (email local-part = the
    LDAP sAMAccountName under LDAP_DEFAULT_MAIL_DOMAIN provisioning). Admins may
    pass an explicit ``username`` for support/debug flows."""
    own_username = (getattr(user, "email", "") or "").split("@")[0]
    if getattr(user, "role", "") != "admin" or not username:
        username = own_username
    async with httpx.AsyncClient(timeout=8.0, verify=_LG_TLS_VERIFY) as client:
        try:
            resp = await client.get(
                f"{LANGGRAPH_API_URL}/api/v1/kb/user-workspaces",
                params={"username": username},
            )
            if resp.status_code >= 400:
                return {"username": username, "workspaces": [], "error": resp.text[:200]}
            return resp.json()
        except httpx.HTTPError as e:
            log.warning("user-workspaces proxy failed: %s", e)
            return {"username": username, "workspaces": [], "error": str(e)}


@router.get("/v1/note/wikis")
async def proxy_note_wikis(
    conversation_id: str,
    limit: int = 10,
    user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Proxy to langgraph /api/v1/note/wikis (D2.9)."""
    async with httpx.AsyncClient(timeout=8.0, verify=_LG_TLS_VERIFY) as client:
        try:
            resp = await client.get(
                f"{LANGGRAPH_API_URL}/api/v1/note/wikis",
                params={"conversation_id": conversation_id, "limit": limit},
            )
            if resp.status_code >= 400:
                return []
            return resp.json()
        except httpx.HTTPError as e:
            log.warning("note wikis proxy failed: %s", e)
            return []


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
