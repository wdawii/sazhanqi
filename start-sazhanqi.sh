#!/usr/bin/env bash
# sazanqi 启动器（《石器时代 2.5》单机版，macOS / Linux）
# 默认启动数据库驱动的 clean-game（content.db 是唯一内容源）。
# 开发时才用 --dev 启动读取原始数据的桌面动态服务。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
MODE="${1:-}"

if [[ "$MODE" == "--dev" && -f "$ROOT/stoneage2.5/data/adrn_15.bin" && -f "$ROOT/research/sa25-server/stone-age-master/gmsv/data/enemybase.txt" ]]; then
  URL="http://127.0.0.1:8777/play"
  (
    sleep 3
    if command -v open >/dev/null 2>&1; then open "$URL"
    elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL"
    else printf 'sazhanqi: %s\n' "$URL"; fi
  ) &
  cd "$ROOT/tools"
  exec "$PY" -m assetforge serve --port 8777
else
  URL="http://127.0.0.1:8790/play/"
  (
    sleep 2
    if command -v open >/dev/null 2>&1; then open "$URL"
    elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL"
    else printf 'sazhanqi: %s\n' "$URL"; fi
  ) &
  exec "$PY" "$ROOT/clean-game/server.py" --port 8790
fi
