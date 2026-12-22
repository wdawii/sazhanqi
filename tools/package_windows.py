"""Build a portable Windows folder for the demo.

The game data stays where it is (the client pack is ~1 GB); the output folder
gets junctions to it plus a copy of the Python package and launchers:

    dist/StoneAge25-Demo/
      app/assetforge/...       code
      assets/stoneage2.5  ->   original client pack (junction)
      assets/server-data  ->   gmsv/data (junction)
      启动Demo.bat
      run.ps1
      README.txt

Usage:
    python tools/package_windows.py [--out dist/StoneAge25-Demo]
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "tools" / "assetforge"
CLIENT = ROOT / "stoneage2.5"
SERVER_DATA = ROOT / "research" / "sa25-server" / "stone-age-master" / "gmsv" / "data"

RUN_BAT = r"""@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "SA_CLIENT_ROOT=%~dp0assets\stoneage2.5"
set "SA_SERVER_DATA=%~dp0assets\server-data"
set "PYTHONPATH=%~dp0app"
set "PY=%~dp0runtime\python.exe"
if not exist "%PY%" set "PY=python"
start "StoneAge 2.5 Demo Server" "%PY%" -m assetforge serve --port 8777
timeout /t 3 >nul
start "" http://127.0.0.1:8777/play
"""

RUN_PS1 = r"""$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:SA_CLIENT_ROOT = Join-Path $root 'assets\stoneage2.5'
$env:SA_SERVER_DATA = Join-Path $root 'assets\server-data'
$env:PYTHONPATH = Join-Path $root 'app'
$py = Join-Path $root 'runtime\python.exe'
if (-not (Test-Path $py)) { $py = 'python' }
Start-Process -FilePath $py -ArgumentList '-m','assetforge','serve','--port','8777' -WorkingDirectory $root
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:8777/play'
"""

README = """石器时代 2.5 单机 Demo（便携版）
====================================

启动：双击 启动Demo.bat（或运行 run.ps1），浏览器会打开：
      http://127.0.0.1:8777/play

依赖：
  - Python 3.10+（如果 runtime\\python.exe 存在则优先使用它）
  - 原始客户端资源：assets\\stoneage2.5（默认是指向本机客户端的 junction）
  - 服务端数据表：assets\\server-data（junction）

如果换机器使用：
  1. 把本文件夹和 stoneage2.5 客户端一起拷走；
  2. 用管理员命令行重新创建 junction：
       mklink /J assets\\stoneage2.5 <新的客户端路径>
       mklink /J assets\\server-data <新的服务端数据路径>

说明：素材版权归原权利人，本包不分发原始资源。
"""


def make_junction(link: Path, target: Path) -> None:
    if link.exists() or link.is_symlink():
        return
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.system(f'mklink /J "{link}" "{target}"')
        if not link.exists():
            raise SystemExit(f"无法创建 junction：{link} -> {target}")
    else:
        link.symlink_to(target, target_is_directory=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "dist" / "StoneAge25-Demo"))
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copytree(PACKAGE, out / "app" / "assetforge",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (out / "assets").mkdir()
    make_junction(out / "assets" / "stoneage2.5", CLIENT)
    make_junction(out / "assets" / "server-data", SERVER_DATA)

    (out / "启动Demo.bat").write_text(RUN_BAT, encoding="utf-8")
    (out / "run.ps1").write_text(RUN_PS1, encoding="utf-8")
    (out / "README.txt").write_text(README, encoding="utf-8")

    print(f"已生成便携目录：{out}")
    print("  app/assetforge   代码")
    print("  assets/...       客户端与服务端数据（junction）")
    print("  启动Demo.bat     启动脚本")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
