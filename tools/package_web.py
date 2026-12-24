"""Package the exported static site into a double-clickable browser bundle.

    python tools/export_static.py --base http://127.0.0.1:8777 --out game-runtime/web
    python tools/package_web.py

Output:
    dist/StoneAge25-Web/
      site/                 static export (index.html + play/ + api/...)
      serve_static.py       tiny rewrite-aware static server
      启动Demo.bat           starts the server and opens the browser
      run.ps1
      README.txt
    dist/StoneAge25-Web.zip
"""
from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BAT = r"""@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%~dp0runtime\python.exe"
if not exist "%PY%" set "PY=python"
start "StoneAge 2.5 Web Demo" "%PY%" serve_static.py --root "%~dp0site" --port 8790
timeout /t 3 >nul
start "" http://127.0.0.1:8790/play/
"""

PS1 = r"""$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $root 'runtime\python.exe'
if (-not (Test-Path $py)) { $py = 'python' }
Start-Process -FilePath $py -ArgumentList 'serve_static.py','--root',(Join-Path $root 'site'),'--port','8790' -WorkingDirectory $root
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:8790/play/'
"""

README = """石器时代 2.5 单机 Demo（浏览器便携版）
==========================================

启动：双击 启动Demo.bat（或运行 run.ps1），浏览器会打开：
      http://127.0.0.1:8790/play/

内容：site/ 是静态站切片（8 张 Demo 地图及其图块/动画/音频/商店数据），
      由 serve_static.py 提供本地服务（只做 URL 映射，不处理游戏数据）。

依赖：Python 3.10+（如提供 runtime\\python.exe 则优先使用）。
素材版权归原权利人，本包不分发原始资源。
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default=str(ROOT / "game-runtime" / "web"))
    parser.add_argument("--out", default=str(ROOT / "dist" / "StoneAge25-Web"))
    parser.add_argument("--zip", default=str(ROOT / "dist" / "StoneAge25-Web.zip"))
    args = parser.parse_args()
    site = Path(args.site)
    if not (site / "play" / "index.html").exists():
        raise SystemExit(f"缺少静态站：{site}（先运行 export_static.py）")
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(site, out / "site")
    shutil.copy2(ROOT / "tools" / "serve_static.py", out / "serve_static.py")
    (out / "启动Demo.bat").write_text(BAT, encoding="utf-8")
    (out / "run.ps1").write_text(PS1, encoding="utf-8")
    (out / "README.txt").write_text(README, encoding="utf-8")

    zip_path = Path(args.zip)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file in out.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(out.parent))
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"浏览器便携包：{out}（{size/1024/1024:.1f} MB）")
    print(f"压缩包：{zip_path}（{zip_path.stat().st_size/1024/1024:.1f} MB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
