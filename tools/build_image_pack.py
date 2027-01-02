"""Build the split runtime-image pack that is stored in Git.

The pack contains every PNG registered in ``clean-game/content.db`` under
``runtime_assets``, using paths relative to the repository root.  Runtime
image directories themselves are ignored by Git; clone users restore them with
``tools/extract_image_pack.py``.

GitHub rejects files of 100 MB or more, so the logical ZIP is split into
ordinary binary volumes.  The volumes are concatenated by the extraction
script and validated against ``image-pack/manifest.json``.

Usage:
    python tools/build_image_pack.py [--chunk-mib 90]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "v9.00"
ARCHIVE_NAME = f"sazhanqi-{VERSION}-images.zip"
PACK_DIR = ROOT / "image-pack"
STAGING_DIR = ROOT / ".tools" / "release-v9.00"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico"}
HASH_BLOCK = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(HASH_BLOCK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def registered_images(db_path: Path) -> tuple[list[str], int]:
    """Return registered image paths relative to clean-game/web and their bytes."""
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            "select path, size from runtime_assets order by path"
        ).fetchall()
    paths: list[str] = []
    total_bytes = 0
    for path, size in rows:
        if Path(path).suffix.lower() in IMAGE_SUFFIXES:
            paths.append(path)
            total_bytes += int(size)
    return paths, total_bytes


def validate_images(web_root: Path, db_path: Path) -> tuple[list[str], int]:
    """Require an exact match between registered images and PNG files on disk."""
    registered, db_bytes = registered_images(db_path)
    registered_set = set(registered)
    if len(registered_set) != len(registered):
        raise SystemExit("runtime_assets contains duplicate image paths")

    disk: list[str] = []
    for folder, _dirs, files in os.walk(web_root):
        for filename in files:
            path = Path(folder) / filename
            if path.suffix.lower() in IMAGE_SUFFIXES:
                disk.append(path.relative_to(web_root).as_posix())
    disk.sort()
    disk_set = set(disk)

    unused = sorted(disk_set - registered_set)
    missing = sorted(registered_set - disk_set)
    if unused or missing:
        lines = [f"disk images not registered ({len(unused)}): {unused[:5]}",
                 f"registered images missing on disk ({len(missing)}): {missing[:5]}"]
        raise SystemExit("\n".join(lines))

    zero: list[str] = []
    byte_mismatch: list[str] = []
    with sqlite3.connect(db_path) as connection:
        sizes = dict(connection.execute(
            "select path, size from runtime_assets"
        ).fetchall())
    for rel in registered:
        size = (web_root / rel).stat().st_size
        if size == 0:
            zero.append(rel)
        if size != int(sizes[rel]):
            byte_mismatch.append(rel)
    if zero or byte_mismatch:
        raise SystemExit(
            f"invalid images: zero-byte={len(zero)}, size-mismatch={len(byte_mismatch)}"
        )

    groups = Counter(rel.split("/")[2] for rel in registered)
    print(f"validated {len(registered)} images, {db_bytes / 1048576:.2f} MiB")
    print("  " + ", ".join(f"{name}={count}" for name, count in sorted(groups.items())))
    return registered, db_bytes


def build_archive(web_root: Path, paths: list[str], archive_path: Path) -> None:
    if archive_path.exists():
        archive_path.unlink()
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"writing {archive_path}")
    with zipfile.ZipFile(
        archive_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True
    ) as archive:
        for index, rel in enumerate(paths, 1):
            archive.write(web_root / rel, f"clean-game/web/{rel}")
            if index % 10000 == 0:
                print(f"  packed {index}/{len(paths)}")
    print(f"archive {archive_path.stat().st_size} bytes")


def split_archive(archive_path: Path, pack_dir: Path, chunk_bytes: int) -> list[dict[str, object]]:
    pack_dir.mkdir(parents=True, exist_ok=True)
    for old in pack_dir.glob(ARCHIVE_NAME + ".*"):
        old.unlink()
    parts: list[dict[str, object]] = []
    index = 0
    with archive_path.open("rb") as source:
        while True:
            index += 1
            name = f"{ARCHIVE_NAME}.{index:03d}"
            target = pack_dir / name
            digest = hashlib.sha256()
            written = 0
            with target.open("wb") as output:
                while written < chunk_bytes:
                    block = source.read(min(HASH_BLOCK, chunk_bytes - written))
                    if not block:
                        break
                    output.write(block)
                    digest.update(block)
                    written += len(block)
            if written == 0:
                target.unlink()
                index -= 1
                break
            parts.append({"name": name, "bytes": written, "sha256": digest.hexdigest()})
            print(f"  part {index:03d}: {written / 1048576:.2f} MiB")
    return parts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunk-mib", type=int, default=90)
    args = parser.parse_args()
    chunk_bytes = args.chunk_mib * 1024 * 1024
    if not 1 <= args.chunk_mib <= 95:
        raise SystemExit("--chunk-mib must stay between 1 and 95 to remain below 100 MB")

    web_root = ROOT / "clean-game" / "web"
    db_path = ROOT / "clean-game" / "content.db"
    paths, image_bytes = validate_images(web_root, db_path)

    archive_path = STAGING_DIR / ARCHIVE_NAME
    build_archive(web_root, paths, archive_path)
    archive_bytes = archive_path.stat().st_size
    archive_sha = sha256_file(archive_path)
    parts = split_archive(archive_path, PACK_DIR, chunk_bytes)

    manifest = {
        "format": 1,
        "name": "sazhanqi-image-pack",
        "version": VERSION,
        "archive": ARCHIVE_NAME,
        "archive_bytes": archive_bytes,
        "archive_sha256": archive_sha,
        "files": len(paths),
        "image_bytes": image_bytes,
        "chunk_bytes": chunk_bytes,
        "parts": parts,
        "restore": "python tools/extract_image_pack.py",
        "target_root": ".",
        "content_root": "clean-game/web/api/play",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    manifest_path = PACK_DIR / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"manifest: {len(parts)} parts, {len(paths)} files, {image_bytes / 1048576:.2f} MiB images")
    print(f"archive sha256: {archive_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
