# N9 Customizations Registry — Open WebUI Fork

> **Purpose:** This fork (`origin = greenmails2001/proj-ai`, `upstream = open-webui/open-webui`)
> carries N9/HBC-specific changes on the `custom` branch. Every upstream sync
> (`git merge upstream/main`) risks silently breaking these. This registry is the
> map: **what was customized, why, and how to verify it survived a merge.**
>
> **Hard rule:** After ANY `git merge upstream/*`, run
> `./scripts/verify-after-upstream-merge.sh` BEFORE deploying. Merge "ours strategy"
> has repeatedly produced hybrid/corrupt functions (see git log: "merge-corrupted
> MessageInput", "merge-induced HTML corruption", "signout merge breakage").

## How to use this file

1. **Before merging upstream:** read the "MODIFIED upstream files" table — those
   are the danger zones. Plan to manually review each after merge.
2. **After merging:** run the verify script. If a check fails, the conflict
   resolution ate a customization — re-apply from this registry + git history.
3. **When adding a new customization:** wrap it with markers (below) and add a row
   here. No silent edits.

## Customization markers (MANDATORY for new edits to upstream files)

When editing a file that exists in upstream, wrap the change so it's greppable:

```python
# === N9-CUSTOM START: <short reason> ===
... your custom code ...
# === N9-CUSTOM END ===
```

```svelte
<!-- N9-CUSTOM START: <reason> -->
... custom markup ...
<!-- N9-CUSTOM END -->
```

Find all markers: `grep -rn "N9-CUSTOM" backend/ src/`
This makes a 3-way merge conflict obvious and lets the verify script count markers.

## Category 1 — NEW files (merge-SAFE, upstream has no counterpart)

These never conflict; merge can't touch them. Listed for completeness.

| File | Purpose |
|------|---------|
| `backend/open_webui/routers/langgraph.py` | LangGraph SSE proxy + agentic routing |
| `backend/open_webui/routers/ragflow.py` | RAGFlow retrieval integration |
| `backend/open_webui/routers/vanna.py` | VannaAI NL→SQL endpoints |
| `backend/open_webui/routers/mcp.py` | MCP tool bus endpoints |
| `backend/open_webui/utils/aiaccess_ldap_sync.py` | LDAP→aiaccess role sync — **DEPRECATED 2026-07-21 (RBAC-v2 S3b): no longer called from auths.py; replaced by platform-api `POST /api/platform/ldap-sync/aiaccess-roles/run`. File kept until S4 removal.** |
| `backend/open_webui/routers/aiaccess.py` + `backend/open_webui/models/aiaccess.py` | aiaccess RBAC API (roles/perms/tools/usecases/audit) — management moved to AiCenter (S1/S2); scheduled for removal in S4 |
| `backend/open_webui/scripts/sync_tools_to_db.py` + `sync_usecases_to_db.py` | catalog seed scripts — **DEPRECATED (S6): platform-api aiaccess_admin CRUD is the catalog writer now** |
| `src/routes/(app)/admin/aiaccess/**` + `src/lib/components/admin/AIAccess/**` | OWI aiaccess admin UI (no nav link, commit 522a04225) — AiCenter AI Access tab is the primary UI; scheduled for removal in S4 |
| `backend/open_webui/utils/geo_block.py` | Vietnam-only geo-blocking middleware |
| `backend/open_webui/utils/tree_data.py` | N9 workspace tree data |
| `src/lib/apis/langgraph/index.ts` | Frontend LangGraph API client |
| `src/lib/components/layout/Sidebar/N9WorkspaceSelector.svelte` | Workspace switcher UI |
| `backend/open_webui/routers/hbcai_catalog.py` | S7 (2026-07-22): read-only `GET /api/hbcai/catalog` — palette overlay source from `aiaccess_tool` (AiCenter is the writer); survives the S4 aiaccess-router removal |

## Category 2 — MODIFIED upstream files (merge-DANGEROUS, review every sync)

These are upstream files we patched. A merge can corrupt them. **Review each after sync.**

| File | What we changed | Why | Verify |
|------|-----------------|-----|--------|
| `backend/open_webui/routers/auths.py` | `signout` accepts GET+POST, resolves `token` from cookie/header, `OPENID_END_SESSION_ENDPOINT` shortcut; SSO_COOKIE_DOMAIN on cookie delete; LDAP login flow; **2026-07-21 S3b: aiaccess login-time seams REMOVED (2 N9-CUSTOM marker blocks — default-role assign + group→role sync now live in platform-api ldap_sync)** | SSO logout with Authelia; sub-app shared cookie `.proj.vn`; aiaccess management unified into AiCenter | `verify` T1-T3 (signout 200, not 405/500); LDAP login works + no aiaccess import errors in log |
| `backend/open_webui/main.py` | include_router for langgraph/ragflow/vanna/mcp; geo_block middleware; CORS for *.proj.vn | wire N9 routers + geo-block | router imports present, app starts |
| `backend/open_webui/routers/configs.py` | N9 config keys exposed | admin UI for N9 settings | configs endpoint 200 |
| `src/lib/apis/auths/index.ts` | `userSignOut` POST + follows `redirect_url` | OIDC logout redirect | signout returns redirect_url |
| `src/lib/components/layout/Sidebar/UserMenu.svelte` | Sign Out button → `userSignOut()` → `location.href = redirect_url` | OIDC logout UX | button triggers, redirects to auth.proj.vn/logout |
| `src/routes/+layout.svelte` | SSO token bootstrap, geo-block handling | shared-cookie session | app loads when logged in |
| `src/routes/auth/+page.svelte` | "Login with HBC SSO" OIDC button + LDAP form | dual login | both login paths visible |

## Category 3 — Config/env (in docker-compose, not source)

OIDC + SSO behavior is driven by env in `docker-compose.override.yml`, NOT baked
into source. Key vars (do NOT hardcode in source):
`OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OPENID_PROVIDER_URL`,
`OPENID_END_SESSION_ENDPOINT`, `WEBUI_URL`, `ENABLE_GEO_BLOCK`, `SSO_COOKIE_DOMAIN`.

## Upstream sync procedure (DO THIS, not `git merge -X ours`)

```bash
cd sources/webui-source
git fetch upstream
git checkout custom
git checkout -b sync-$(date +%Y%m%d 2>/dev/null || echo manual)   # safety branch

# Merge WITHOUT blanket -X ours. Resolve each Category-2 file by hand using
# this registry + markers. -X ours silently drops upstream fixes AND can create
# hybrid functions (the signout bug). Prefer a real 3-way merge.
git merge upstream/main

# For each conflict in a Category-2 file: keep BOTH our N9-CUSTOM blocks AND
# upstream's surrounding changes. Markers make this mechanical.

# THEN — mandatory gate before deploy:
./scripts/verify-after-upstream-merge.sh
```

## History of merge-induced breakage (why this file exists)

| Commit | Symptom |
|--------|---------|
| `51f594be5` | MessageInput corrupted by merge → replaced with upstream base |
| `773e15048` | Sidebar HTML structure corrupted by merge |
| `48618e910` | Svelte 5 merge artifacts |
| `421c6b7e2` (2026-06-16) | signout: NameError(token,db) + GET-only vs frontend POST → Sign Out dead |

Each was found by a **user hitting the bug**, not by a check. The verify script
exists to move detection left — catch it at merge time, not in production.
