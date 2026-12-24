#!/usr/bin/env bash
# 石器时代 2.5 单机 Demo 启动器（macOS / Linux）
# 默认有原版数据时跑完整动态版；只有仓库文件（干净 clone）时自动跑便携素材版。
# 命令行加 --portable 可强制使用仓库内便携素材。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
FORCE_PORTABLE="${1:-}"

if [[ "$FORCE_PORTABLE" != "--portable" && -f "$ROOT/stoneage2.5/data/adrn_15.bin" && -f "$ROOT/research/sa25-server/stone-age-master/gmsv/data/enemybase.txt" ]]; then
  URL="http://127.0.0.1:8777/play"
  (
    sleep 3
    if command -v open >/dev/null 2>&1; then open "$URL"
    elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL"
    else printf 'Demo: %s\n' "$URL"; fi
  ) &
  cd "$ROOT/tools"
  exec "$PY" -m assetforge serve --port 8777
else
  URL="http://127.0.0.1:8790/play/"
  (
    sleep 2
    if command -v open >/dev/null 2>&1; then open "$URL"
    elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL"
    else printf 'Demo: %s\n' "$URL"; fi
  ) &
  exec "$PY" "$ROOT/tools/serve_static.py" --root "$ROOT/game-runtime/web" --port 8790
fi
