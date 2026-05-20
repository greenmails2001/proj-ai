"""
VannaAI Training API Router

Provides endpoints for managing VannaAI training jobs:
- Start/stop/pause training
- Real-time progress monitoring via WebSocket
- Training history and logs
"""

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import httpx
import logging
from open_webui.models.users import Users
from open_webui.config import WEBUI_AUTH
from open_webui.utils.auth import get_current_user, get_admin_user

logger = logging.getLogger(__name__)

router = APIRouter()

# LangGraph OSS Server URL - from environment variable
# Internal Docker network uses HTTPS with self-signed cert
import os
LANGGRAPH_URL = os.getenv("LANGGRAPH_INTERNAL_URL", "https://langgraph-oss:8000")

# ============================================================================
# Pydantic Models
# ============================================================================

class TrainingStartRequest(BaseModel):
    """Request to start VannaAI training"""
    schemas: List[str] = Field(..., description="Oracle schemas to train (e.g., ['TEST', 'APPFIN'])")
    include_ddl: bool = Field(True, description="Include DDL extraction")
    include_ragflow: bool = Field(True, description="Include RAGFlow SQL examples")
    ragflow_dataset_id: Optional[str] = Field(None, description="RAGFlow dataset ID for SQL examples")


class TrainingProgress(BaseModel):
    """Training progress for a single schema"""
    schema: str
    status: str  # "queued", "preparing", "ddl", "sql", "validation", "complete", "error"
    progress: int  # 0-100
    ddl_tables: int = 0
    ddl_total: int = 0
    sql_examples: int = 0
    sql_total: int = 0
    eta_seconds: Optional[int] = None
    error_message: Optional[str] = None


class TrainingStatus(BaseModel):
    """Overall training job status"""
    job_id: str
    status: str  # "running", "paused", "stopped", "completed", "error"
    progress: Dict[str, Any]  # Overall progress metrics
    schemas: Dict[str, TrainingProgress]
    started_at: datetime
    completed_at: Optional[datetime] = None
    elapsed_seconds: int
    eta_seconds: Optional[int] = None
    current_stage: Optional[str] = None


class TrainingEvent(BaseModel):
    """Single training event for activity log"""
    timestamp: datetime
    stage: str  # "init", "prepare", "ddl", "sql", "validation", "complete"
    schema: Optional[str] = None
    level: str  # "info", "success", "warning", "error"
    message: str


class TrainingJobSummary(BaseModel):
    """Summary of a training job for history list"""
    job_id: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    schemas: List[str]
    progress: int
    items_trained: Optional[int] = None
    success_rate: Optional[float] = None


# ============================================================================
# In-Memory Storage (Replace with Redis in production)
# ============================================================================

# Active training jobs
training_jobs: Dict[str, TrainingStatus] = {}

# WebSocket connections per job
ws_connections: Dict[str, List[WebSocket]] = {}

# Training events per job
training_events: Dict[str, List[TrainingEvent]] = {}

# Training history
training_history: List[TrainingJobSummary] = []


# ============================================================================
# WebSocket Manager
# ============================================================================

class TrainingWebSocketManager:
    """Manages WebSocket connections for real-time training updates"""

    @staticmethod
    async def connect(job_id: str, websocket: WebSocket):
        """Add WebSocket connection for a job"""
        await websocket.accept()
        if job_id not in ws_connections:
            ws_connections[job_id] = []
        ws_connections[job_id].append(websocket)
        logger.info(f"WebSocket connected for job {job_id}")

    @staticmethod
    async def disconnect(job_id: str, websocket: WebSocket):
        """Remove WebSocket connection"""
        if job_id in ws_connections:
            ws_connections[job_id].remove(websocket)
            if not ws_connections[job_id]:
                del ws_connections[job_id]
        logger.info(f"WebSocket disconnected for job {job_id}")

    @staticmethod
    async def broadcast(job_id: str, message: Dict[str, Any]):
        """Broadcast message to all connected clients for a job"""
        if job_id not in ws_connections:
            return

        dead_connections = []
        for websocket in ws_connections[job_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error sending WebSocket message: {e}")
                dead_connections.append(websocket)

        # Clean up dead connections
        for ws in dead_connections:
            await TrainingWebSocketManager.disconnect(job_id, ws)


# ============================================================================
# API Endpoints
# ============================================================================

@router.post("/train/start")
async def start_training(
    request: TrainingStartRequest,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Start VannaAI training for specified schemas.

    Requires admin permissions.
    """
    try:
        # Generate job ID
        job_id = f"vanna_train_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Create training status
        training_status = TrainingStatus(
            job_id=job_id,
            status="running",
            progress={
                "overall": 0,
                "ddl": 0,
                "sql": 0,
                "ddl_count": 0,
                "ddl_total": 0,
                "sql_count": 0,
                "sql_total": 0
            },
            schemas={
                schema: TrainingProgress(
                    schema=schema,
                    status="queued",
                    progress=0
                )
                for schema in request.schemas
            },
            started_at=datetime.now(),
            elapsed_seconds=0,
            current_stage="Initializing"
        )

        training_jobs[job_id] = training_status
        training_events[job_id] = []

        # Add initial event
        event = TrainingEvent(
            timestamp=datetime.now(),
            stage="init",
            level="info",
            message=f"Started training for schemas: {', '.join(request.schemas)}"
        )
        training_events[job_id].append(event)

        # Start training task in background
        asyncio.create_task(run_training_job(job_id, request))

        logger.info(f"Started training job {job_id} for schemas {request.schemas}")

        return {
            "job_id": job_id,
            "status": "started",
            "schemas": request.schemas,
            "estimated_duration": "15-30 minutes"
        }

    except Exception as e:
        logger.error(f"Error starting training: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start training: {str(e)}"
        )


@router.post("/train/pause/{job_id}")
async def pause_training(
    job_id: str,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Pause training job"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    training_jobs[job_id].status = "paused"

    # Add event
    event = TrainingEvent(
        timestamp=datetime.now(),
        stage="control",
        level="info",
        message="Training paused by user"
    )
    training_events[job_id].append(event)

    # Broadcast update
    await TrainingWebSocketManager.broadcast(job_id, {
        "type": "paused",
        "timestamp": datetime.now().isoformat(),
        "data": {"job_id": job_id}
    })

    return {"status": "paused"}


@router.post("/train/resume/{job_id}")
async def resume_training(
    job_id: str,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Resume paused training job"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    training_jobs[job_id].status = "running"

    # Add event
    event = TrainingEvent(
        timestamp=datetime.now(),
        stage="control",
        level="info",
        message="Training resumed by user"
    )
    training_events[job_id].append(event)

    # Broadcast update
    await TrainingWebSocketManager.broadcast(job_id, {
        "type": "resumed",
        "timestamp": datetime.now().isoformat(),
        "data": {"job_id": job_id}
    })

    return {"status": "running"}


@router.post("/train/stop/{job_id}")
async def stop_training(
    job_id: str,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Stop training job"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    training_jobs[job_id].status = "stopped"
    training_jobs[job_id].completed_at = datetime.now()

    # Add event
    event = TrainingEvent(
        timestamp=datetime.now(),
        stage="control",
        level="warning",
        message="Training stopped by user"
    )
    training_events[job_id].append(event)

    # Broadcast update
    await TrainingWebSocketManager.broadcast(job_id, {
        "type": "stopped",
        "timestamp": datetime.now().isoformat(),
        "data": {"job_id": job_id}
    })

    return {"status": "stopped"}


@router.get("/train/status/{job_id}")
async def get_training_status(
    job_id: str,
    user=Depends(get_current_user)
) -> TrainingStatus:
    """Get current training status"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    # Update elapsed time
    job = training_jobs[job_id]
    job.elapsed_seconds = int((datetime.now() - job.started_at).total_seconds())

    return job


@router.get("/train/history")
async def get_training_history(
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """Get list of all training jobs"""
    return {"jobs": training_history}


@router.get("/train/job/{job_id}")
async def get_training_job(
    job_id: str,
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """Get detailed training job information"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    job = training_jobs[job_id]
    events = training_events.get(job_id, [])

    return {
        "job": job,
        "events": events[-100:],  # Last 100 events
        "total_events": len(events)
    }


@router.get("/train/events/{job_id}")
async def get_training_events(
    job_id: str,
    page: int = 0,
    limit: int = 50,
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """Get paginated training events"""
    if job_id not in training_events:
        raise HTTPException(status_code=404, detail="Training job not found")

    events = training_events[job_id]
    start = page * limit
    end = start + limit

    return {
        "events": events[start:end],
        "total": len(events),
        "page": page,
        "limit": limit
    }


@router.websocket("/ws/train/{job_id}")
async def websocket_training_updates(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time training updates"""
    await TrainingWebSocketManager.connect(job_id, websocket)

    try:
        # Send initial status
        if job_id in training_jobs:
            await websocket.send_json({
                "type": "connected",
                "timestamp": datetime.now().isoformat(),
                "data": training_jobs[job_id].dict()
            })

        # Keep connection alive
        while True:
            try:
                # Wait for messages (ping/pong)
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
            except asyncio.TimeoutError:
                # Send ping
                await websocket.send_json({"type": "ping"})
            except WebSocketDisconnect:
                break

    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        await TrainingWebSocketManager.disconnect(job_id, websocket)


# ============================================================================
# Background Training Task
# ============================================================================

async def run_training_job(job_id: str, request: TrainingStartRequest):
    """
    Background task that runs the actual training job.
    Communicates with LangGraph OSS Server via HTTP.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=600.0) as client:
            # Call LangGraph OSS Server training endpoint
            # Note: Uses HTTPS for internal Docker network communication
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/train/start",
                json={
                    "schemas": request.schemas,
                    "include_ddl": request.include_ddl,
                    "include_ragflow": request.include_ragflow,
                    "ragflow_dataset_id": request.ragflow_dataset_id,
                    "callback_url": f"http://open-webui:9090/api/vanna/train/callback/{job_id}"
                }
            )

            if response.status_code != 200:
                raise Exception(f"Training failed: {response.text}")

            # Training completed successfully
            training_jobs[job_id].status = "completed"
            training_jobs[job_id].completed_at = datetime.now()
            training_jobs[job_id].progress["overall"] = 100

            # Add completion event
            event = TrainingEvent(
                timestamp=datetime.now(),
                stage="complete",
                level="success",
                message="Training completed successfully"
            )
            training_events[job_id].append(event)

            # Broadcast completion
            await TrainingWebSocketManager.broadcast(job_id, {
                "type": "complete",
                "timestamp": datetime.now().isoformat(),
                "data": {
                    "job_id": job_id,
                    "duration_seconds": training_jobs[job_id].elapsed_seconds,
                    "items_trained": training_jobs[job_id].progress.get("total_count", 0)
                }
            })

            # Add to history
            summary = TrainingJobSummary(
                job_id=job_id,
                status="completed",
                started_at=training_jobs[job_id].started_at,
                completed_at=training_jobs[job_id].completed_at,
                schemas=request.schemas,
                progress=100,
                items_trained=training_jobs[job_id].progress.get("total_count", 0)
            )
            training_history.append(summary)

    except Exception as e:
        logger.error(f"Training job {job_id} failed: {e}")

        # Mark as error
        training_jobs[job_id].status = "error"
        training_jobs[job_id].completed_at = datetime.now()

        # Add error event
        event = TrainingEvent(
            timestamp=datetime.now(),
            stage="error",
            level="error",
            message=f"Training failed: {str(e)}"
        )
        training_events[job_id].append(event)

        # Broadcast error
        await TrainingWebSocketManager.broadcast(job_id, {
            "type": "error",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "job_id": job_id,
                "error": str(e)
            }
        })


@router.post("/train/callback/{job_id}")
async def training_callback(job_id: str, update: Dict[str, Any]):
    """
    Callback endpoint for LangGraph OSS Server to send progress updates.
    This allows the training process to push real-time updates.
    """
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    # Update job progress
    if "progress" in update:
        training_jobs[job_id].progress.update(update["progress"])

    if "current_stage" in update:
        training_jobs[job_id].current_stage = update["current_stage"]

    if "schemas" in update:
        for schema, schema_progress in update["schemas"].items():
            if schema in training_jobs[job_id].schemas:
                training_jobs[job_id].schemas[schema] = TrainingProgress(**schema_progress)

    # Add event
    if "event" in update:
        event = TrainingEvent(
            timestamp=datetime.now(),
            stage=update["event"].get("stage", "update"),
            schema=update["event"].get("schema"),
            level=update["event"].get("level", "info"),
            message=update["event"]["message"]
        )
        training_events[job_id].append(event)

    # Broadcast update via WebSocket
    await TrainingWebSocketManager.broadcast(job_id, {
        "type": "progress",
        "timestamp": datetime.now().isoformat(),
        "data": update
    })

    return {"status": "acknowledged"}


# ============================================================================
# LangGraph Proxy Endpoints
# ============================================================================

@router.post("/langgraph/runs/invoke")
async def langgraph_proxy(
    request_data: Dict[str, Any],
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Proxy endpoint to forward requests to LangGraph OSS Server.

    This allows VannaQueryTester to call LangGraph without CORS issues.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=120.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/runs/invoke",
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
            detail="Cannot connect to LangGraph server"
        )
    except Exception as e:
        logger.error(f"LangGraph proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Proxy error: {str(e)}"
        )


@router.get("/schemas")
async def get_vanna_schemas(
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get available Oracle schemas for VannaAI queries.
    Proxies to LangGraph OSS Server /vanna/schemas endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/vanna/schemas",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                # Fallback to TEST schema if endpoint fails
                logger.warning(f"Failed to fetch schemas from LangGraph: {response.text}")
                return {
                    "schemas": ["TEST"],
                    "default": "TEST"
                }

            return response.json()

    except (httpx.TimeoutException, httpx.ConnectError) as e:
        # Fallback to TEST schema if connection fails
        logger.warning(f"Cannot connect to LangGraph server: {e}")
        return {
            "schemas": ["TEST"],
            "default": "TEST"
        }
    except Exception as e:
        logger.error(f"Schemas proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch schemas: {str(e)}"
        )

@router.get("/train/status")
async def get_training_status_simple(
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get VannaAI training status (simple stats).
    Proxies to LangGraph OSS Server /api/vanna/train/status endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/vanna/train/status",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                logger.warning(f"Failed to fetch training status: {response.text}")
                return {
                    "ddl_count": 0,
                    "sql_examples_count": 0,
                    "total_items": 0,
                    "status": "unknown"
                }

            return response.json()

    except (httpx.TimeoutException, httpx.ConnectError) as e:
        logger.warning(f"Cannot connect to LangGraph server: {e}")
        return {
            "ddl_count": 0,
            "sql_examples_count": 0,
            "total_items": 0,
            "status": "disconnected"
        }
    except Exception as e:
        logger.error(f"Training status proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch training status: {str(e)}"
        )


# ============================================================================
# Q&A Training Management Proxy Endpoints
# ============================================================================

@router.get("/train/data")
async def get_training_data(
    page: int = 1,
    page_size: int = 50,
    training_type: Optional[str] = None,
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get VannaAI training data (paginated).
    Proxies to LangGraph OSS Server /api/vanna/train/data endpoint.
    """
    try:
        params = {"page": page, "page_size": page_size}
        if training_type:
            params["training_type"] = training_type

        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/vanna/train/data",
                params=params,
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                logger.warning(f"Failed to fetch training data: {response.text}")
                return {"items": [], "total": 0, "page": page, "page_size": page_size}

            return response.json()

    except (httpx.TimeoutException, httpx.ConnectError) as e:
        logger.warning(f"Cannot connect to LangGraph server: {e}")
        return {"items": [], "total": 0, "page": page, "page_size": page_size, "status": "disconnected"}
    except Exception as e:
        logger.error(f"Training data proxy error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch training data: {str(e)}"
        )


class QAPairRequest(BaseModel):
    """Request to add a Q&A training pair"""
    question: str = Field(..., description="Natural language question")
    sql: str = Field(..., description="SQL query answer")


class QABatchRequest(BaseModel):
    """Request to add multiple Q&A pairs"""
    pairs: List[Dict[str, str]] = Field(..., description="List of {question, sql} pairs")


class SQLGenerateRequest(BaseModel):
    """Request to generate SQL from natural language"""
    question: str = Field(..., description="Natural language question")
    schema: str = Field("TEST", description="Oracle schema to use")


@router.post("/train/qa")
async def add_qa_pair(
    request: QAPairRequest,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Add a single Q&A training pair.
    Proxies to LangGraph OSS Server /api/vanna/train/qa endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/train/qa",
                json={"question": request.question, "sql": request.sql},
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Training timeout (>30s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Add Q&A pair error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add Q&A pair: {str(e)}"
        )


@router.post("/train/qa/batch")
async def add_qa_batch(
    request: QABatchRequest,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Add multiple Q&A training pairs in batch.
    Proxies to LangGraph OSS Server /api/vanna/train/qa/batch endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=120.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/train/qa/batch",
                json={"pairs": request.pairs},
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Batch training timeout (>120s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch Q&A training error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to batch train Q&A: {str(e)}"
        )


@router.post("/train/business-qa")
async def load_business_qa(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Load predefined Vietnamese ERP business Q&A pairs (49 pairs).
    Proxies to LangGraph OSS Server /api/vanna/train/business-qa endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=180.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/train/business-qa",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Business Q&A training timeout (>180s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Business Q&A training error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to load business Q&A: {str(e)}"
        )


@router.delete("/train/{item_id}")
async def remove_training_item(
    item_id: str,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Remove a training item by ID.
    Proxies to LangGraph OSS Server /api/vanna/train/{id} endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.delete(
                f"{LANGGRAPH_URL}/api/vanna/train/{item_id}",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Delete timeout (>30s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Remove training item error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove training item: {str(e)}"
        )


@router.post("/generate")
async def generate_sql(
    request: SQLGenerateRequest,
    user=Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Generate SQL from natural language question.
    Proxies to LangGraph OSS Server /api/vanna/generate endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=60.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/generate",
                json={"question": request.question, "schema": request.schema},
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="SQL generation timeout (>60s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"SQL generation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate SQL: {str(e)}"
        )


@router.post("/verify")
async def verify_training(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Verify VannaAI training with test question.
    Proxies to LangGraph OSS Server /api/vanna/verify endpoint.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=60.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/vanna/verify",
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )

            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Verification timeout (>60s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Training verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify training: {str(e)}"
        )


# ============================================================================
# Pattern Management Proxy Endpoints
# ============================================================================

@router.get("/patterns")
async def get_patterns(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Get all configured patterns from Smart Classifier.
    Admin only.
    Falls back to reading YAML file directly if LangGraph unavailable.
    """
    # First try LangGraph API
    try:
        async with httpx.AsyncClient(verify=False, timeout=5.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/langgraph/admin/patterns",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        logger.warning(f"LangGraph API failed, trying fallback: {e}")

    # Fallback: Read YAML file directly (mounted from langgraph-server)
    import yaml
    from pathlib import Path

    yaml_paths = [
        Path("/app/langgraph-config/classifier_patterns.yaml"),  # Mounted volume
        Path("/u01/apps/n9/langgraph-server/config/classifier_patterns.yaml"),  # Direct path
    ]

    for yaml_path in yaml_paths:
        if yaml_path.exists():
            try:
                with open(yaml_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    logger.info(f"Loaded patterns from {yaml_path}")
                    return config
            except Exception as e:
                logger.warning(f"Failed to read {yaml_path}: {e}")

    # Return empty config if all fails
    logger.error("Could not load patterns from any source")
    return {"layer1_config_patterns": {"simple": {}, "moderate": {}, "complex": {}}}


@router.get("/learned-patterns")
async def get_learned_patterns(
    user=Depends(get_admin_user)
) -> List[Dict[str, Any]]:
    """Get learned patterns from database."""
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/langgraph/admin/learned-patterns",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                return []
            return response.json()
    except Exception as e:
        logger.warning(f"Learned patterns fetch error: {e}")
        return []


@router.get("/pattern-suggestions")
async def get_pattern_suggestions(
    user=Depends(get_admin_user)
) -> List[Dict[str, Any]]:
    """Get AI-generated pattern suggestions."""
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/langgraph/admin/pattern-suggestions",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                return []
            return response.json()
    except Exception as e:
        logger.warning(f"Pattern suggestions fetch error: {e}")
        return []


@router.get("/classification-stats")
async def get_classification_stats(
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """Get classification statistics."""
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.get(
                f"{LANGGRAPH_URL}/api/langgraph/admin/classification-stats",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                return {"summary": {}, "methods": {}, "rates": {}}
            return response.json()
    except Exception as e:
        logger.warning(f"Classification stats fetch error: {e}")
        return {"summary": {}, "methods": {}, "rates": {}}


@router.post("/expand-pattern")
async def expand_pattern(
    request_data: Dict[str, Any],
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Expand a seed pattern using LLM.
    Returns variations in multiple languages.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=60.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/langgraph/admin/expand-pattern",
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
        raise HTTPException(status_code=504, detail="LLM expansion timeout (>60s)")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")


@router.post("/save-expanded-patterns")
async def save_expanded_patterns(
    request_data: Dict[str, Any],
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Save LLM-expanded patterns to suggestions for review.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/langgraph/admin/save-expanded-patterns",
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
        raise HTTPException(status_code=504, detail="Save patterns timeout")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")


@router.delete("/learned-pattern/{pattern_id}")
async def delete_learned_pattern(
    pattern_id: int,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Delete a learned pattern from database.
    """
    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.delete(
                f"{LANGGRAPH_URL}/api/langgraph/admin/learned-pattern/{pattern_id}",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Delete pattern timeout")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")


@router.post("/suggestion/{suggestion_id}/{action}")
async def handle_suggestion(
    suggestion_id: int,
    action: str,
    user=Depends(get_admin_user)
) -> Dict[str, Any]:
    """
    Approve or reject a pattern suggestion.
    action: 'approve' or 'reject'
    """
    if action not in ['approve', 'reject']:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")

    try:
        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            response = await client.post(
                f"{LANGGRAPH_URL}/api/langgraph/admin/suggestion/{suggestion_id}/{action}",
                headers={"Content-Type": "application/json"}
            )
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"LangGraph error: {response.text}"
                )
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail=f"Suggestion {action} timeout")
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail="Cannot connect to LangGraph server")
