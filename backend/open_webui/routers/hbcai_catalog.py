"""HbcAI palette catalog — READ-ONLY view of the aiaccess tool catalog.

N9-CUSTOM new file (RBAC-v2 S7, 2026-07-22). The command palette
(HbcAICommands.svelte) historically read only the static COMMAND_TREE in
`src/lib/stores/hbcai-commands.ts`, while admins manage the catalog rows in
`aiaccess_tool` via AiCenter (same openwebui DB — platform-api aiaccess_admin
is the WRITER since S1b). This endpoint closes that split-truth: the palette
overlays these rows onto its static base (DB wins for visibility/status/
naming/keywords; the static tree keeps slash/params/queryTemplate which the
schema does not model yet).

Deliberately NOT part of routers/aiaccess.py — that admin router was REMOVED in
S4 (2026-07-22); this thin launcher read survives it and reads the aiaccess_tool
table directly (the tables persist, owned by platform-api aiaccess_admin).
"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text

from open_webui.internal.db import get_db
from open_webui.utils.auth import get_verified_user

log = logging.getLogger(__name__)

router = APIRouter()


@router.get("/catalog")
async def get_hbcai_catalog(user=Depends(get_verified_user)):
    """Tool catalog for the palette overlay. Any authenticated user (the palette
    is a launcher; per-tool authorization stays with the runtime/L2 gates)."""
    with get_db() as db:
        categories = db.execute(
            text(
                "SELECT id, code, name, name_vi, icon, sort_order "
                "FROM aiaccess_tool_category ORDER BY sort_order, id"
            )
        ).mappings().all()
        tools = db.execute(
            text(
                "SELECT id, code, name, name_vi, description, description_vi, icon, "
                "       category_id, tool_function, keywords, status, is_public "
                "FROM aiaccess_tool ORDER BY category_id, name"
            )
        ).mappings().all()
    return {
        "source": "aiaccess_db",
        "categories": [dict(c) for c in categories],
        "tools": [dict(t) for t in tools],
    }
