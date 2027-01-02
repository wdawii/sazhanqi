"""Restore runtime images from the split image pack stored in Git.

    python tools/extract_image_pack.py
    python tools/extract_image_pack.py --check-only
    python tools/extract_image_pack.py --root D:/some/clone

Every volume is checked against image-pack/manifest.json before the logical
ZIP is read.  Extraction only accepts members below
``clean-game/web/api/play/`` and writes them under the repository root.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
HASH_BLOCK = 1024 * 1024
ALLOWED_PREFIX = "clean-game/web/api/play/"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(HASH_BLOCK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


class PartReader:
    """Seekable read-only concatenation of the split ZIP volumes."""

    def __init__(self, paths: list[Path]):
        self._handles = [path.open("rb") for path in paths]
        self._ranges: list[tuple[int, int]] = []
        offset = 0
        for handle in self._handles:
            handle.seek(0, 2)
            length = handle.tell()
            self._ranges.append((offset, offset + length))
            offset += length
        self._size = offset
        self._position = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._position

    def seek(self, offset: int, whence: int = 0) -> int:
        if whence == 0:
            position = offset
        elif whence == 1:
            position = self._position + offset
        elif whence == 2:
            position = self._size + offset
        else:
            raise ValueError("invalid whence")
        if position < 0:
            raise ValueError("negative seek")
        self._position = position
        return position

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = self._size - self._position
        if size == 0 or self._position >= self._size:
            return b""
        remaining = min(size, self._size - self._position)
        chunks: list[bytes] = []
        while remaining:
            index = None
            for part_index, (start, end) in enumerate(self._ranges):
                if start <= self._position < end:
                    index = part_index
                    break
            if index is None:
                raise OSError("read outside image pack")
            start, end = self._ranges[index]
            handle = self._handles[index]
            handle.seek(self._position - start)
            block = handle.read(min(remaining, end - self._position))
            if not block:
                raise OSError("unexpected end of image pack")
            chunks.append(block)
            self._position += len(block)
            remaining -= len(block)
        return b"".join(chunks)

    def close(self) -> None:
        for handle in self._handles:
            handle.close()

    def __enter__(self) -> "PartReader":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


def load_manifest() -> tuple[Path, dict]:
    pack_dir = ROOT / "image-pack"
    manifest_path = pack_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"missing {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parts = manifest.get("parts")
    if not isinstance(parts, list) or not parts:
        raise SystemExit("manifest has no image-pack parts")
    names = [part.get("name") for part in parts if isinstance(part, dict)]
    if len(names) != len(parts) or any(Path(str(name)).name != name for name in names):
        raise SystemExit("manifest contains an unsafe or empty part name")
    return pack_dir, manifest


def verify_parts(pack_dir: Path, manifest: dict) -> list[Path]:
    paths: list[Path] = []
    total = 0
    for part in manifest["parts"]:
        path = pack_dir / str(part["name"])
        if not path.is_file():
            raise SystemExit(f"missing part: {path.name}")
        size = path.stat().st_size
        if size != int(part["bytes"]):
            raise SystemExit(f"size mismatch: {path.name}")
        if sha256_file(path) != part["sha256"]:
            raise SystemExit(f"sha256 mismatch: {path.name}")
        paths.append(path)
        total += size
        print(f"verified {path.name} ({size / 1048576:.2f} MiB)")
    if total != int(manifest["archive_bytes"]):
        raise SystemExit("part sizes do not add up to the logical zip size")
    return paths


def extract(parts: list[Path], manifest: dict, root: Path) -> int:
    root = root.resolve()
    count = 0
    with PartReader(parts) as reader:
        with zipfile.ZipFile(reader) as archive:
            names = archive.namelist()
            if len(names) != int(manifest["files"]):
                raise SystemExit(
                    f"zip contains {len(names)} files; manifest says {manifest['files']}"
                )
            for name in names:
                pure = PurePosixPath(name)
                if (not name.startswith(ALLOWED_PREFIX) or pure.is_absolute()
                        or ".." in pure.parts or "\\" in name or ":" in name):
                    raise SystemExit(f"unsafe archive member: {name!r}")
                target = (root / name).resolve()
                if root not in target.parents:
                    raise SystemExit(f"archive member escapes target: {name!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output, HASH_BLOCK)
                info = archive.getinfo(name)
                if target.stat().st_size != info.file_size:
                    raise SystemExit(f"extracted size mismatch: {name}")
                count += 1
                if count % 10000 == 0:
                    print(f"extracted {count}/{len(names)}")
    print(f"restored {count} images under {root / 'clean-game' / 'web' / 'api' / 'play'}")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="repository root to restore into")
    parser.add_argument("--check-only", action="store_true",
                        help="verify volumes and ZIP metadata without writing images")
    args = parser.parse_args()
    pack_dir, manifest = load_manifest()
    parts = verify_parts(pack_dir, manifest)
    if not args.check_only:
        extract(parts, manifest, Path(args.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
