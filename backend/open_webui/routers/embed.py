"""
Embed Token Router

Provides short-lived JWT tokens for embedding Open WebUI components
(like Univer spreadsheet) in iframes with authentication.

Token flow:
1. Authenticated user calls GET /api/v1/embed/token?purpose=univer
2. Backend returns short-lived JWT (5 min expiry)
3. Frontend embeds iframe with token: src="/univer/?token=xxx"
4. Univer validates token via POST /api/v1/embed/verify
"""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from open_webui.utils.auth import create_token, decode_token, get_current_user
from open_webui.models.users import User

router = APIRouter()


# Token expiry times by purpose
TOKEN_EXPIRY = {
    "univer": timedelta(minutes=30),  # Univer spreadsheet embed
    "preview": timedelta(minutes=5),   # Quick preview
    "export": timedelta(minutes=10),   # Export operations
}


class EmbedTokenResponse(BaseModel):
    token: str
    expires_in: int  # seconds
    purpose: str


class VerifyTokenRequest(BaseModel):
    token: str


class VerifyTokenResponse(BaseModel):
    valid: bool
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    purpose: Optional[str] = None
    error: Optional[str] = None


@router.get("/token", response_model=EmbedTokenResponse)
async def get_embed_token(
    purpose: str = Query(..., description="Token purpose: univer, preview, export"),
    user: User = Depends(get_current_user)
):
    """
    Generate a short-lived embed token for the authenticated user.

    This token can be used to authenticate iframe embeds without
    exposing the main session token.
    """
    if purpose not in TOKEN_EXPIRY:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid purpose. Valid options: {list(TOKEN_EXPIRY.keys())}"
        )

    expires_delta = TOKEN_EXPIRY[purpose]

    # Create token with embed-specific claims
    token_data = {
        "id": user.id,
        "email": user.email,
        "purpose": f"embed_{purpose}",
        "name": user.name,
    }

    token = create_token(data=token_data, expires_delta=expires_delta)

    return EmbedTokenResponse(
        token=token,
        expires_in=int(expires_delta.total_seconds()),
        purpose=purpose
    )


@router.post("/verify", response_model=VerifyTokenResponse)
async def verify_embed_token(request: VerifyTokenRequest):
    """
    Verify an embed token.

    This endpoint is called by embedded applications (like Univer)
    to validate the token passed in their URL.

    No authentication required - the token itself is the proof.
    """
    decoded = decode_token(request.token)

    if not decoded:
        return VerifyTokenResponse(
            valid=False,
            error="Invalid or expired token"
        )

    # Check if it's an embed token
    purpose = decoded.get("purpose", "")
    if not purpose.startswith("embed_"):
        return VerifyTokenResponse(
            valid=False,
            error="Not an embed token"
        )

    return VerifyTokenResponse(
        valid=True,
        user_id=decoded.get("id"),
        user_email=decoded.get("email"),
        purpose=purpose.replace("embed_", "")
    )


@router.get("/config")
async def get_embed_config(
    user: User = Depends(get_current_user)
):
    """
    Get embed configuration for the current user.

    Returns URLs and settings for embedding external services.
    """
    import os

    return {
        "univer": {
            "enabled": True,
            "url": os.getenv("UNIVER_EMBED_URL", "http://192.168.1.247:3010"),
            "features": {
                "collaboration": False,  # Disabled as per user requirement
                "import_export": True,
                "large_files": True,  # Support 10-20MB Excel
            }
        },
        "user": {
            "id": user.id,
            "email": user.email,
            "name": user.name,
        }
    }
