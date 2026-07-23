#!/usr/bin/env bash
set -euo pipefail

echo "===▶ Start Open WebUI DEV (FE + BE) ==="
echo "Backend : ${BACKEND_PORT:-8080} (internal)  → external ${WEBUI_PORT:-7000}"
echo "Frontend: 5173 (external 5174)"

# Kích hoạt venv nếu có, fallback sang system Python
if [ -f /opt/venv/bin/activate ]; then
  . /opt/venv/bin/activate
fi

# Log version
python -V || true
node -v || true
npm -v || true
sqlite3 --version || true

# Biến môi trường cho FE có thể gọi BE qua cổng host 7000
# (Nếu bạn reverse-proxy hay domain khác, đổi tại đây)
# export VITE_API_BASE_URL=${VITE_API_BASE_URL:-http://127.0.0.1:8080}
# export VITE_API_BASE_URL=${VITE_API_BASE_URL:-http://192.168.1.247:8080}

#export VITE_API_BASE_URL="http://webai.hbcg.vn:${WEBUI_PORT:-7000}"

#########20251015:23h00
#dung cho truong hop fe&be khac server host, vite nằm bên be
#export VITE_API_BASE_URL="http://${SERVER_IP:-192.168.1.247}:${WEBUI_PORT:-8080}"

#########20251015:23h16
#bo dong này, bi sai vi ip k di vao container dùng localhost:8080
#export VITE_API_BASE_URL="http://${SERVER_IP:-192.168.1.247}:${WEBUI_PORT:-8080}"
# FE gọi API qua IP:PORT thực tế (vì bạn dùng domain ai.hbcg.vn:7000)
#export VITE_API_BASE_URL="http://${WEBUI_HOSTNAME}:${WEBUI_PORT:-7000}"

#echo "→ VITE_API_BASE_URL = ${VITE_API_BASE_URL}"


# Chạy Backend (Uvicorn autoreload)
export PYTHONPATH=/app/backend
#cd /app/backend

#BACKEND_PORT=8080(insternal), WEBUI_PORT=7000(external)
uvicorn --app-dir /app/backend open_webui.main:app \
  --host 0.0.0.0 --port ${BACKEND_PORT:-9090} --reload --log-level info \
  --proxy-headers --forwarded-allow-ips='*' &
BE_PID=$!

# Chạy Frontend dev server (Vite)
# --host 0.0.0.0 để LAN truy cập qua 5174
npm run pyodide:fetch || true
npm run dev -- --host 0.0.0.0 --port ${FE_INT_PORT:-5173} &
FE_PID=$!

# Bẫy tín hiệu để tắt gọn
trap "kill $BE_PID $FE_PID 2>/dev/null || true" SIGINT SIGTERM EXIT

# In ra URL
echo ""
echo "BE: http://127.0.0.1:8080 (container)  | http://<host-ip>:7000 (LAN)"
echo "FE: http://127.0.0.1:${FE_INT_PORT:-5173} (container)  | http://<host-ip>:${FE_EXT_PORT:-5174} (LAN)"
echo ""

wait -n
