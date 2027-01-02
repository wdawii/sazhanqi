"""Build the complete, immediately runnable release archives.

GitHub Release limits each asset to 2 GiB.  The runtime images alone are about
2.03 GiB, so the complete game is split into two ordinary ZIP files that
extract into the same directory:

    sazhanqi-v9.00-core.zip          code, data, docs, tools, non-unit images
    sazhanqi-v9.00-unit-frames.zip   all unit-image frames

Usage:
    python tools/build_release_packages.py
"""
from __future__ import annotations

import argparse
import hashlib
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "v9.00"
PREFIX = f"sazhanqi-{VERSION}"
SKIP_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
GITHUB_LIMIT = 2 * 1024 * 1024 * 1024
UNIT_FRAMES_PREFIX = "clean-game/web/api/play/unit-image/"

ROOT_FILES = [
    "README.md",
    "RELEASE_NOTES-v9.00.md",
    "start-sazhanqi.ps1",
    "start-sazhanqi.sh",
    "启动sazhanqi.bat",
]
ROOT_DIRS = ["clean-game", "docs", "tools", "assets-build"]


def iter_tree(base: Path):
    for folder, dirs, files in os.walk(base):
        dirs[:] = sorted(name for name in dirs if name not in SKIP_NAMES)
        for filename in sorted(files):
            path = Path(folder) / filename
            if path.suffix in SKIP_SUFFIXES:
                continue
            yield path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def add_file(archive: zipfile.ZipFile, path: Path, compress: int) -> None:
    relative = path.relative_to(ROOT).as_posix()
    archive.write(path, f"{PREFIX}/{relative}",
                  compress_type=zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED,
                  compresslevel=6 if compress else None)


def build_core(path: Path) -> None:
    if path.exists():
        path.unlink()
    print(f"building {path.name}")
    with zipfile.ZipFile(path, "w", allowZip64=True) as archive:
        for name in ROOT_FILES:
            source = ROOT / name
            if not source.is_file():
                raise SystemExit(f"missing release root file: {name}")
            add_file(archive, source, True)
        for dirname in ROOT_DIRS:
            base = ROOT / dirname
            for source in iter_tree(base):
                relative = source.relative_to(ROOT).as_posix()
                if relative.startswith(UNIT_FRAMES_PREFIX):
                    continue
                # PNG frames are already compressed; store them directly.
                compress = source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp"}
                add_file(archive, source, compress)
    print(f"  {path.stat().st_size / 1048576:.2f} MiB")


def build_frames(path: Path) -> None:
    if path.exists():
        path.unlink()
    print(f"building {path.name}")
    frames_root = ROOT / "clean-game" / "web" / "api" / "play" / "unit-image"
    files = list(iter_tree(frames_root))
    if not files:
        raise SystemExit("unit-image directory is empty")
    with zipfile.ZipFile(path, "w", allowZip64=True) as archive:
        for source in files:
            add_file(archive, source, False)
    print(f"  {path.stat().st_size / 1048576:.2f} MiB, {len(files)} files")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT / "dist" / f"release-{VERSION}"))
    args = parser.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    core = out / f"{PREFIX}-core.zip"
    frames = out / f"{PREFIX}-unit-frames.zip"
    build_core(core)
    build_frames(frames)
    sizes = {}
    for path in (core, frames):
        size = path.stat().st_size
        if size >= GITHUB_LIMIT:
            raise SystemExit(f"{path.name} exceeds the GitHub 2 GiB asset limit")
        sizes[path.name] = (size, sha256_file(path))
    sums = out / f"{PREFIX}-SHA256SUMS.txt"
    sums.write_text(
        "".join(f"{digest}  {name}\n" for name, (_size, digest) in sizes.items()),
        encoding="utf-8",
    )
    print(f"wrote {sums}")
    for name, (size, digest) in sizes.items():
        print(f"{name}  {size} bytes  {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
