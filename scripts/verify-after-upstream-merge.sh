#!/bin/bash
# verify-after-upstream-merge.sh
# Gate to run AFTER `git merge upstream/*`, BEFORE deploying the Open WebUI fork.
#
# Merge "ours strategy" has repeatedly produced hybrid/corrupt functions that only
# surface when a user clicks something (signout NameError, MessageInput corruption,
# sidebar HTML breakage). This script moves detection to merge time.
#
# Exit non-zero if any customization regressed. See CUSTOMIZATIONS.md for the map.
set -uo pipefail
cd "$(dirname "$0")/.."          # sources/webui-source
FAIL=0
pass(){ echo "  ✓ $1"; }
fail(){ echo "  ✗ $1"; FAIL=1; }

echo "=== A. Category-1 NEW files still present (merge shouldn't delete them) ==="
for f in \
  backend/open_webui/routers/langgraph.py \
  backend/open_webui/routers/ragflow.py \
  backend/open_webui/routers/vanna.py \
  backend/open_webui/routers/mcp.py \
  backend/open_webui/utils/geo_block.py \
  backend/open_webui/utils/aiaccess_ldap_sync.py \
  src/lib/apis/langgraph/index.ts \
  src/lib/components/layout/Sidebar/N9WorkspaceSelector.svelte ; do
  [ -f "$f" ] && pass "exists: $f" || fail "MISSING: $f"
done

echo "=== B. Category-2 customizations intact (the danger zone) ==="
# B1: signout accepts POST (frontend uses POST) — the 2026-06-16 bug
if grep -qE 'api_route\("/signout".*POST|methods=\["GET", "POST"\]|methods=\["POST"' backend/open_webui/routers/auths.py; then
  pass "signout route accepts POST"
else
  fail "signout route is GET-only → frontend POST will 405 (the Sign Out-dead bug)"
fi
# B2: signout resolves token (not the undefined-NameError version)
if grep -qE "token = request.cookies.get\('token'\)" backend/open_webui/routers/auths.py; then
  pass "signout resolves token from cookie"
else
  fail "signout 'token' not resolved → NameError 500"
fi
# B3: no leftover 'db=db' undefined ref in signout
if grep -qE "get_session_by_id\([^)]*db=db" backend/open_webui/routers/auths.py; then
  fail "signout still has 'db=db' undefined ref → NameError"
else
  pass "signout has no undefined db ref"
fi
# B4: N9 routers are wired in main.py
for r in langgraph ragflow vanna mcp; do
  if grep -qE "include_router\(\s*${r}" backend/open_webui/main.py; then
    pass "main.py wires ${r} router"
  else
    fail "main.py NOT wiring ${r} router (merge dropped it)"
  fi
done
# B5: frontend signout follows redirect_url
if grep -qE "redirect_url" src/lib/components/layout/Sidebar/UserMenu.svelte; then
  pass "UserMenu follows redirect_url"
else
  fail "UserMenu signout lost redirect_url handling"
fi
# B6: SSO cookie domain logic in auths
if grep -qE "SSO_COOKIE_DOMAIN" backend/open_webui/routers/auths.py; then
  pass "auths.py has SSO_COOKIE_DOMAIN"
else
  fail "auths.py lost SSO_COOKIE_DOMAIN (shared cookie broken)"
fi

echo "=== C. Python syntax (catch merge corruption) on Category-2 backend files ==="
PY="$(command -v python3 || echo python3)"
for f in backend/open_webui/routers/auths.py backend/open_webui/main.py backend/open_webui/routers/configs.py; do
  if "$PY" -c "import ast,sys; ast.parse(open('$f').read())" 2>/dev/null; then
    pass "syntax OK: $f"
  else
    fail "SYNTAX ERROR (merge corruption?): $f"
  fi
done

echo "=== D. Live smoke test (only if container running) ==="
if docker ps --format '{{.Names}}' 2>/dev/null | grep -qw open-webui; then
  H=$(docker exec open-webui curl -ks http://localhost:9090/health -m5 -o /dev/null -w '%{http_code}' 2>/dev/null)
  [ "$H" = "200" ] && pass "backend /health 200" || fail "backend /health = $H"
  # signout via POST must NOT be 405/500
  S=$(docker exec open-webui curl -ks -X POST http://localhost:9090/api/v1/auths/signout -m5 -o /dev/null -w '%{http_code}' 2>/dev/null)
  if [ "$S" = "200" ]; then pass "POST signout 200"; else fail "POST signout = $S (expect 200)"; fi
else
  echo "  (open-webui container not running — skipped live smoke test)"
fi

echo
echo "=== N9-CUSTOM marker count (informational) ==="
echo "  backend: $(grep -rl 'N9-CUSTOM' backend/ 2>/dev/null | wc -l) files"
echo "  frontend: $(grep -rl 'N9-CUSTOM' src/ 2>/dev/null | wc -l) files"

echo
if [ "$FAIL" -eq 0 ]; then
  echo "RESULT: ✅ ALL CHECKS PASSED — safe to deploy"
  exit 0
else
  echo "RESULT: ❌ REGRESSION DETECTED — a customization was lost/corrupted in merge."
  echo "        See CUSTOMIZATIONS.md to re-apply. Do NOT deploy."
  exit 1
fi
