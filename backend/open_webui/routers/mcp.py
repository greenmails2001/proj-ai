"""
MCP Tool Manager API Router

Provides REST API endpoints for managing MCP (Model Context Protocol) tools.

Phase 1: Returns stub responses (localStorage on frontend)
Phase 2: Database persistence with full CRUD operations
Phase 3: Real MCP client integration (NEW)
"""

import logging
import sys
import os
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from open_webui.utils.auth import get_admin_user, get_verified_user

# Add custom tools to path for MCP client
sys.path.insert(0, '/app/custom/tools')
try:
    from mcp_client import MCPClient
    MCP_CLIENT_AVAILABLE = True
except ImportError:
    # Fallback for development
    sys.path.insert(0, '/u01/apps/n9/custom/webui-custom/tools')
    try:
        from mcp_client import MCPClient
        MCP_CLIENT_AVAILABLE = True
    except ImportError:
        MCP_CLIENT_AVAILABLE = False

router = APIRouter()

log = logging.getLogger(__name__)


# ============================================================================
# Pydantic Models
# ============================================================================


class MCPToolConfig(BaseModel):
    """MCP Tool configuration model"""

    id: str = Field(..., description="Unique tool identifier")
    name: str = Field(..., description="Tool display name")
    type: str = Field(..., description="Tool type: n8n, ragflow, custom")
    command: str = Field(..., description="Executable command (e.g., python3)")
    args: List[str] = Field(default_factory=list, description="Command arguments")
    env: Dict[str, str] = Field(default_factory=dict, description="Environment variables")
    active: bool = Field(default=True, description="Tool activation status")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "ragflow-mcp",
                "name": "RAGFlow MCP",
                "type": "ragflow",
                "command": "python3",
                "args": ["/u01/apps/n9/mcp-servers/ragflow-mcp/server.py"],
                "env": {
                    "RAGFLOW_API_URL": "http://192.168.1.245:19080",
                    "RAGFLOW_API_KEY": "ragflow-..."
                },
                "active": True
            }
        }


class MCPToolListResponse(BaseModel):
    """Response model for listing MCP tools"""

    tools: List[MCPToolConfig] = Field(default_factory=list)
    total: int = Field(default=0, description="Total number of tools")


class MCPToolTestRequest(BaseModel):
    """Request model for testing MCP tool connection"""

    tool_id: str = Field(..., description="Tool ID to test")


class MCPToolTestResponse(BaseModel):
    """Response model for MCP tool test"""

    success: bool = Field(..., description="Test success status")
    message: str = Field(..., description="Test result message")
    latency_ms: Optional[int] = Field(None, description="Connection latency in milliseconds")


# ============================================================================
# API Endpoints (Phase 1 - Stubs)
# ============================================================================


@router.get("/tools", response_model=MCPToolListResponse)
async def list_mcp_tools(user=Depends(get_verified_user)):
    """
    List all MCP tools.

    Phase 1: Returns empty array (data stored in localStorage on frontend)
    Phase 2: Returns tools from database with user-specific filtering

    Args:
        user: Authenticated user (verified user or admin)

    Returns:
        MCPToolListResponse with list of tools and total count
    """
    log.info(f"[MCP] User {user.email} listing MCP tools (Phase 1: stub)")

    # Phase 1: Return empty array
    # Frontend uses localStorage for data persistence
    return MCPToolListResponse(tools=[], total=0)

    # Phase 2: Database query (commented out for now)
    # from open_webui.models.mcp import get_mcp_tools
    # tools = await get_mcp_tools(user.id)
    # return MCPToolListResponse(tools=tools, total=len(tools))


@router.post("/tools", response_model=MCPToolConfig)
async def add_mcp_tool(
    tool_config: MCPToolConfig,
    user=Depends(get_admin_user)
):
    """
    Add new MCP tool.

    Phase 1: Returns success response (data persisted in localStorage on frontend)
    Phase 2: Saves tool to database with validation

    Args:
        tool_config: MCP tool configuration
        user: Authenticated admin user

    Returns:
        Created MCP tool configuration

    Raises:
        HTTPException: If tool creation fails (Phase 2)
    """
    log.info(f"[MCP] Admin {user.email} adding MCP tool: {tool_config.name} (Phase 1: stub)")

    # Phase 1: Return success (frontend handles persistence)
    return tool_config

    # Phase 2: Database insertion (commented out for now)
    # from open_webui.models.mcp import create_mcp_tool
    # created_tool = await create_mcp_tool(user.id, tool_config)
    # if not created_tool:
    #     raise HTTPException(
    #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #         detail="Failed to create MCP tool"
    #     )
    # return created_tool


@router.put("/tools/{tool_id}", response_model=MCPToolConfig)
async def update_mcp_tool(
    tool_id: str,
    tool_config: MCPToolConfig,
    user=Depends(get_admin_user)
):
    """
    Update existing MCP tool.

    Phase 1: Returns success response (data persisted in localStorage on frontend)
    Phase 2: Updates tool in database with validation

    Args:
        tool_id: Tool ID to update
        tool_config: Updated tool configuration
        user: Authenticated admin user

    Returns:
        Updated MCP tool configuration

    Raises:
        HTTPException: If tool not found or update fails (Phase 2)
    """
    log.info(f"[MCP] Admin {user.email} updating MCP tool: {tool_id} (Phase 1: stub)")

    # Ensure IDs match
    if tool_config.id != tool_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tool ID mismatch"
        )

    # Phase 1: Return success (frontend handles persistence)
    return tool_config

    # Phase 2: Database update (commented out for now)
    # from open_webui.models.mcp import update_mcp_tool as db_update_tool
    # updated_tool = await db_update_tool(tool_id, tool_config)
    # if not updated_tool:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail=f"MCP tool {tool_id} not found"
    #     )
    # return updated_tool


@router.delete("/tools/{tool_id}", response_model=Dict[str, Any])
async def delete_mcp_tool(
    tool_id: str,
    user=Depends(get_admin_user)
):
    """
    Delete MCP tool.

    Phase 1: Returns success response (data persisted in localStorage on frontend)
    Phase 2: Deletes tool from database

    Args:
        tool_id: Tool ID to delete
        user: Authenticated admin user

    Returns:
        Success confirmation message

    Raises:
        HTTPException: If tool not found (Phase 2)
    """
    log.info(f"[MCP] Admin {user.email} deleting MCP tool: {tool_id} (Phase 1: stub)")

    # Phase 1: Return success (frontend handles persistence)
    return {"success": True, "message": f"MCP tool {tool_id} deleted"}

    # Phase 2: Database deletion (commented out for now)
    # from open_webui.models.mcp import delete_mcp_tool as db_delete_tool
    # success = await db_delete_tool(tool_id)
    # if not success:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail=f"MCP tool {tool_id} not found"
    #     )
    # return {"success": True, "message": f"MCP tool {tool_id} deleted"}


@router.post("/tools/{tool_id}/test", response_model=MCPToolTestResponse)
async def test_mcp_tool(
    tool_id: str,
    user=Depends(get_verified_user)
):
    """
    Test MCP tool connection.

    Phase 1: Returns mock success response
    Phase 2: Executes actual connection test with timeout

    Args:
        tool_id: Tool ID to test
        user: Authenticated user

    Returns:
        MCPToolTestResponse with test results

    Raises:
        HTTPException: If tool not found (Phase 2)
    """
    log.info(f"[MCP] User {user.email} testing MCP tool: {tool_id} (Phase 1: stub)")

    # Phase 1: Mock success response
    return MCPToolTestResponse(
        success=True,
        message="MCP tool connection test successful (mock)",
        latency_ms=150
    )

    # Phase 2: Actual connection test (commented out for now)
    # from open_webui.models.mcp import get_mcp_tool, test_mcp_connection
    # tool = await get_mcp_tool(tool_id)
    # if not tool:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail=f"MCP tool {tool_id} not found"
    #     )
    #
    # try:
    #     test_result = await test_mcp_connection(tool)
    #     return MCPToolTestResponse(
    #         success=test_result.success,
    #         message=test_result.message,
    #         latency_ms=test_result.latency_ms
    #     )
    # except Exception as e:
    #     log.error(f"MCP tool test failed: {e}")
    #     return MCPToolTestResponse(
    #         success=False,
    #         message=f"Connection test failed: {str(e)}",
    #         latency_ms=None
    #     )


@router.get("/tools/{tool_id}", response_model=MCPToolConfig)
async def get_mcp_tool(
    tool_id: str,
    user=Depends(get_verified_user)
):
    """
    Get single MCP tool by ID.

    Phase 1: Returns 404 (data stored in localStorage on frontend)
    Phase 2: Returns tool from database

    Args:
        tool_id: Tool ID to retrieve
        user: Authenticated user

    Returns:
        MCP tool configuration

    Raises:
        HTTPException: If tool not found
    """
    log.info(f"[MCP] User {user.email} retrieving MCP tool: {tool_id} (Phase 1: stub)")

    # Phase 1: Return 404 (frontend handles data)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="MCP tool retrieval not implemented in Phase 1 (use localStorage on frontend)"
    )

    # Phase 2: Database query (commented out for now)
    # from open_webui.models.mcp import get_mcp_tool as db_get_tool
    # tool = await db_get_tool(tool_id)
    # if not tool:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail=f"MCP tool {tool_id} not found"
    #     )
    # return tool


# ============================================================================
# Health Check
# ============================================================================


@router.get("/health")
async def mcp_health_check():
    """
    MCP router health check endpoint.

    Returns:
        Health status and version information
    """
    return {
        "status": "healthy",
        "service": "mcp-tool-manager",
        "version": "1.0.0",
        "phase": "3 (Real MCP integration)",
        "mcp_client_available": MCP_CLIENT_AVAILABLE,
        "endpoints": {
            "list": "GET /mcp/tools",
            "add": "POST /mcp/tools",
            "update": "PUT /mcp/tools/{tool_id}",
            "delete": "DELETE /mcp/tools/{tool_id}",
            "test": "POST /mcp/tools/{tool_id}/test",
            "get": "GET /mcp/tools/{tool_id}",
            # Phase 3 endpoints
            "test_server": "GET /mcp/servers/{server_type}/test",
            "list_server_tools": "GET /mcp/servers/{server_type}/tools",
            "execute_tool": "POST /mcp/servers/{server_type}/execute"
        }
    }


# ============================================================================
# Phase 3: Real MCP Integration Endpoints
# ============================================================================


class MCPExecuteRequest(BaseModel):
    """Request to execute an MCP tool"""
    tool_name: str = Field(..., description="Name of the MCP tool to execute")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Tool arguments")


def get_mcp_config(server_type: str) -> Dict[str, Any]:
    """
    Get MCP server configuration

    Args:
        server_type: Type of MCP server (ragflow/plan)

    Returns:
        Configuration dict with command, args, env

    Raises:
        ValueError: If server_type is invalid
    """
    if server_type == "ragflow":
        return {
            "command": "python3",
            "args": ["/app/mcp-servers/ragflow-mcp/server.py"],
            "env": {
                "RAGFLOW_API_URL": os.getenv("RAGFLOW_API_URL", "http://192.168.1.245:19080"),
                "RAGFLOW_API_KEY": os.getenv("RAGFLOW_API_KEY", "ragflow-k0ZTg2YTQ0MjRhOTExZjBiZTIwMDI0Mm")
            }
        }
    elif server_type == "plan":
        return {
            "command": "python3",
            "args": ["/app/mcp-servers/plan-mcp/server.py"],
            "env": {
                "PLAN_API_URL": os.getenv("PLAN_API_URL", "https://plan-api.hbcg.vn"),
                "PLAN_API_KEY": os.getenv("PLAN_API_KEY", "")
            }
        }
    else:
        raise ValueError(f"Invalid server type: {server_type}. Must be 'ragflow' or 'plan'")


@router.get("/servers/{server_type}/test")
async def test_mcp_server_connection(
    server_type: str,
    user=Depends(get_verified_user)
):
    """
    Test MCP server connection (Phase 3)

    Args:
        server_type: Type of MCP server (ragflow/plan)
        user: Authenticated user

    Returns:
        Health status response

    Raises:
        HTTPException: If MCP client not available or connection fails
    """
    if not MCP_CLIENT_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MCP client library not available"
        )

    try:
        log.info(f"[MCP Phase 3] Testing {server_type} connection for user {user.email}")

        # Get configuration
        config = get_mcp_config(server_type)

        # Check if API key is set
        if server_type == "ragflow" and not config["env"]["RAGFLOW_API_KEY"]:
            return {
                "status": "unhealthy",
                "server": server_type,
                "message": "RAGFLOW_API_KEY environment variable not set"
            }

        if server_type == "plan" and not config["env"]["PLAN_API_KEY"]:
            return {
                "status": "unhealthy",
                "server": server_type,
                "message": "PLAN_API_KEY environment variable not set"
            }

        # Test connection
        async with MCPClient(**config) as client:
            # Connection successful if context manager enters without error
            log.info(f"[MCP Phase 3] Connection successful for {server_type}")

            return {
                "status": "healthy",
                "server": server_type,
                "message": "Connection successful"
            }

    except ValueError as e:
        log.error(f"Invalid server type: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        log.error(f"MCP connection failed for {server_type}: {e}")
        return {
            "status": "unhealthy",
            "server": server_type,
            "message": f"Connection failed: {str(e)}"
        }


@router.get("/servers/{server_type}/tools")
async def list_mcp_server_tools(
    server_type: str,
    user=Depends(get_verified_user)
):
    """
    List available MCP tools from server (Phase 3)

    Args:
        server_type: Type of MCP server (ragflow/plan)
        user: Authenticated user

    Returns:
        List of available tools with schemas

    Raises:
        HTTPException: If MCP client not available or listing fails
    """
    if not MCP_CLIENT_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MCP client library not available"
        )

    try:
        log.info(f"[MCP Phase 3] Listing tools for {server_type}")

        # Get configuration
        config = get_mcp_config(server_type)

        # List tools
        async with MCPClient(**config) as client:
            tools = await client.list_tools()
            log.info(f"[MCP Phase 3] Found {len(tools)} tools for {server_type}")

            return {
                "success": True,
                "server": server_type,
                "tools": tools,
                "total": len(tools)
            }

    except ValueError as e:
        log.error(f"Invalid server type: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        log.error(f"Failed to list MCP tools for {server_type}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list tools from {server_type} MCP server: {str(e)}"
        )


@router.post("/servers/{server_type}/execute")
async def execute_mcp_server_tool(
    server_type: str,
    request: MCPExecuteRequest,
    user=Depends(get_verified_user)
):
    """
    Execute MCP tool on server (Phase 3)

    Args:
        server_type: Type of MCP server (ragflow/plan)
        request: Tool execution request
        user: Authenticated user

    Returns:
        Tool execution result

    Raises:
        HTTPException: If MCP client not available or execution fails
    """
    if not MCP_CLIENT_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MCP client library not available"
        )

    try:
        log.info(f"[MCP Phase 3] Executing {request.tool_name} on {server_type} for user {user.email}")
        log.debug(f"Arguments: {request.arguments}")

        # Get configuration
        config = get_mcp_config(server_type)

        # Execute tool
        async with MCPClient(**config) as client:
            result = await client.call_tool(
                request.tool_name,
                request.arguments
            )

            log.info(f"[MCP Phase 3] Tool execution successful: {request.tool_name}")

            return {
                "success": True,
                "tool": request.tool_name,
                "server": server_type,
                "result": result
            }

    except ValueError as e:
        log.error(f"Invalid server type: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        log.error(f"Failed to execute MCP tool {request.tool_name}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to execute tool {request.tool_name}: {str(e)}"
        )


@router.get("/servers")
async def list_mcp_servers(user=Depends(get_verified_user)):
    """
    List all available MCP servers (Phase 3)

    Args:
        user: Authenticated user

    Returns:
        List of MCP server configurations
    """
    return {
        "success": True,
        "servers": [
            {
                "name": "ragflow",
                "display_name": "RAGFlow",
                "description": "RAGFlow document processing and semantic search",
                "url": os.getenv("RAGFLOW_API_URL", "http://192.168.1.245:19080"),
                "api_key_set": bool(os.getenv("RAGFLOW_API_KEY"))
            },
            {
                "name": "plan",
                "display_name": "Plan-HBC",
                "description": "Plan-HBC project management and task tracking",
                "url": os.getenv("PLAN_API_URL", "https://plan-api.hbcg.vn"),
                "api_key_set": bool(os.getenv("PLAN_API_KEY"))
            }
        ]
    }
