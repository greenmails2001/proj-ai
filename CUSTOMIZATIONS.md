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
| ~~aiaccess router/models/UI/sync-scripts/ldap-sync~~ | **REMOVED 2026-07-22 (RBAC-v2 S4).** Deleted: `routers/aiaccess.py`, `models/aiaccess.py`, `scripts/sync_tools_to_db.py`, `scripts/sync_usecases_to_db.py`, `utils/aiaccess_ldap_sync.py`, `src/routes/(app)/admin/aiaccess/`, `src/lib/components/admin/AIAccess/`. aiaccess management now owned by AiCenter/platform-api `aiaccess_admin`; palette catalog read by S7 `hbcai_catalog.py`; LDAP→role sync by platform-api `ldap_sync`. The `aiaccess_*` DB tables persist (managed by platform-api); migration `migrations/versions/ai_permission_schema.sql` kept as schema history. |
| `backend/open_webui/utils/geo_block.py` | Vietnam-only geo-blocking middleware |
| `backend/open_webui/utils/tree_data.py` | N9 workspace tree data |
| `src/lib/apis/langgraph/index.ts` | Frontend LangGraph API client |
| `src/lib/components/layout/Sidebar/N9WorkspaceSelector.svelte` | Workspace switcher UI |
| `backend/open_webui/routers/hbcai_catalog.py` | S7 (2026-07-22): read-only `GET /api/hbcai/catalog` — palette overlay source from `aiaccess_tool` (AiCenter is the writer); survives the S4 aiaccess-router removal |
| `src/lib/components/chat/UnifiedFrameB.svelte` | N9's Claude.ai-style unified right-side panel (Artifact/Code/Workflow/Univer/Terminal tabs). Replaces upstream `ChatControls.svelte` entirely — see the `ChatControls.svelte`/`Chat.svelte` row below. 2026-07-23: added the `terminal` tab (embeds `FileNav.svelte`, unchanged) so terminal selection has a UI surface again. |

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
| `src/lib/components/chat/MessageInput.svelte` | Terminal button visibility: `n9HasSystemTerminal` derived store (`($terminalServers ?? []).some((t) => t.id)`) added at L507-516; used to (a) stop `selectedTerminalId` auto-clearing at L554-557 and (b) OR into the `<TerminalMenu>` render gate at L1979-1982, so the button shows even when the active model is the N9 custom pipe `hbc_agentic` (not terminal-capable per upstream's `terminalCapableModels` gate) | Upstream gates the terminal button purely on the selected model's `meta.capabilities.terminal`; N9 chat pins `hbc_agentic` which never sets that flag, so an admin-provisioned SYSTEM terminal server (`n9-terminal-sandbox`, `docker-compose.terminal.yml`) never showed a button | grep `n9HasSystemTerminal` — 3 marker blocks present; button visible in chat toolbar with `hbc_agentic` selected + a terminal server configured via `/api/v1/configs/terminal_servers` |
| `src/lib/components/chat/Chat.svelte` | 2026-07-23: `frameBPane` auto-expand condition (`$: if (frameBPane && !$mobile) {...}`) now also expands on `$selectedTerminalId`; added `n9PrevSelectedTerminalIdForPanel` reactive block that calls `claudeArtifactsActions.setPanelOpen(true)` on a genuine terminal-selection change; both `<UnifiedFrameB>` instances (embedded desktop + mobile popup) now get `chatId={chatIdProp}` and `activeTab={... : $selectedTerminalId ? 'terminal' : undefined}` | Upstream `ChatControls.svelte` is dead code here (imported but never instantiated — see its own "DISABLED: Default WebUI ChatControls, now using UnifiedFrameB only" comments at L855/L3656); its `FileNav`/`XTerminal`-in-Files-tab auto-open reactive block never ran, so picking a terminal from `TerminalMenu` opened nothing | grep `n9PrevSelectedTerminalIdForPanel`; select "N9 Terminal Sandbox" from the message-input terminal button → right panel opens on the Terminal tab |
| `src/lib/components/chat/FileNav.svelte` | 2026-07-23: `n9PrevExpandTerminalId` reactive block (near `toggleTerminal`) auto-sets `terminalExpanded = true` on a genuine `$selectedTerminalId` change | Upstream's inner "Terminal" panel inside FileNav is a manual collapsible (`terminalExpanded` defaults `false`, only flipped by clicking the toggle button), so even after the Files/Terminal tab opened, `XTerminal` never mounted until the user manually expanded it | grep `n9PrevExpandTerminalId`; xterm mounts immediately after selecting a terminal, no extra click needed |
| `vite.config.ts` | 2026-07-23: added `ws: true` to the `/api` dev-proxy rule; also `server.watch.usePolling`/`interval: 400` (bind-mount inode drift on this host stops Vite's inotify watcher — with polling, `.svelte` edits hot-reload in ~1-2s without a container restart) | The terminal xterm session is a WebSocket upgrade under `/api/v1/terminals/{id}/api/terminals/{session}`; without `ws:true` Vite's dev proxy never forwards the HTTP `upgrade` event for that route, so the browser's WebSocket handshake hung forever (no onopen/onerror/onclose) even though the HTTP calls on the same `/api` prefix worked fine. Only the dedicated Socket.IO `/ws` rule had `ws:true` before. | grep `ws: true` under the `/api` proxy block; xterm connects and streams command output (see Chat.svelte/FileNav.svelte rows above) |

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
