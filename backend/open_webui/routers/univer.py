"""
Univer Gateway Proxy Router

Proxies requests to univer-gateway service (port 8300) which is not externally accessible.
This allows the frontend to access gateway endpoints through the WebUI backend.

Routes:
  GET  /api/v1/univer/{path:path}  -> http://univer-gateway:8300/{path}
  POST /api/v1/univer/{path:path}  -> http://univer-gateway:8300/{path}
"""

import logging
import os
from typing import Optional

import aiohttp
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from open_webui.utils.auth import get_verified_user
from open_webui.models.users import UserModel
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS.get("MODELS", logging.INFO))

router = APIRouter()

# Gateway URL - internal Docker network
UNIVER_GATEWAY_URL = os.getenv("UNIVER_GATEWAY_URL", "http://univer-gateway:8300")
UNIVER_GATEWAY_TOKEN = os.getenv("UNIVER_GATEWAY_TOKEN", "dev-token")
AIOHTTP_TIMEOUT = aiohttp.ClientTimeout(total=30)


async def proxy_request(
    method: str,
    path: str,
    request: Request,
    user: UserModel,
    body: Optional[bytes] = None
) -> JSONResponse:
    """
    Proxy a request to univer-gateway.
    """
    url = f"{UNIVER_GATEWAY_URL}/{path}"

    # Forward query params
    if request.query_params:
        url += f"?{request.query_params}"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {UNIVER_GATEWAY_TOKEN}",
        "X-User-Id": user.id,
        "X-User-Name": user.name,
        "X-User-Email": user.email,
    }

    try:
        async with aiohttp.ClientSession(timeout=AIOHTTP_TIMEOUT) as session:
            if method == "GET":
                async with session.get(url, headers=headers) as response:
                    data = await response.json()
                    return JSONResponse(content=data, status_code=response.status)
            elif method == "POST":
                async with session.post(url, headers=headers, data=body) as response:
                    data = await response.json()
                    return JSONResponse(content=data, status_code=response.status)
            elif method == "PUT":
                async with session.put(url, headers=headers, data=body) as response:
                    data = await response.json()
                    return JSONResponse(content=data, status_code=response.status)
            elif method == "DELETE":
                async with session.delete(url, headers=headers) as response:
                    data = await response.json()
                    return JSONResponse(content=data, status_code=response.status)
            else:
                raise HTTPException(status_code=405, detail=f"Method {method} not allowed")

    except aiohttp.ClientConnectorError as e:
        log.error(f"Cannot connect to univer-gateway: {e}")
        return JSONResponse(
            content={"error": "Gateway unavailable", "detail": str(e)},
            status_code=503
        )
    except aiohttp.ContentTypeError as e:
        log.error(f"Invalid response from gateway: {e}")
        return JSONResponse(
            content={"error": "Invalid gateway response", "detail": str(e)},
            status_code=502
        )
    except Exception as e:
        log.error(f"Gateway proxy error: {e}")
        return JSONResponse(
            content={"error": "Gateway error", "detail": str(e)},
            status_code=500
        )


@router.get("/health")
async def health_check():
    """Check if gateway is reachable."""
    try:
        async with aiohttp.ClientSession(timeout=AIOHTTP_TIMEOUT) as session:
            async with session.get(f"{UNIVER_GATEWAY_URL}/health") as response:
                if response.status == 200:
                    return {"status": "ok", "gateway": "connected"}
                return {"status": "error", "gateway": "unhealthy"}
    except Exception as e:
        return {"status": "error", "gateway": "unreachable", "detail": str(e)}


@router.get("/{path:path}")
async def proxy_get(
    path: str,
    request: Request,
    user: UserModel = Depends(get_verified_user)
):
    """Proxy GET requests to univer-gateway."""
    return await proxy_request("GET", path, request, user)


@router.post("/{path:path}")
async def proxy_post(
    path: str,
    request: Request,
    user: UserModel = Depends(get_verified_user)
):
    """Proxy POST requests to univer-gateway."""
    body = await request.body()
    return await proxy_request("POST", path, request, user, body)


@router.put("/{path:path}")
async def proxy_put(
    path: str,
    request: Request,
    user: UserModel = Depends(get_verified_user)
):
    """Proxy PUT requests to univer-gateway."""
    body = await request.body()
    return await proxy_request("PUT", path, request, user, body)


@router.delete("/{path:path}")
async def proxy_delete(
    path: str,
    request: Request,
    user: UserModel = Depends(get_verified_user)
):
    """Proxy DELETE requests to univer-gateway."""
    return await proxy_request("DELETE", path, request, user)
