"""OpenSA HD unit-frame source with automatic 4x gap filling.

OpenSA HD stores each redrawn sprite frame as ``gfx/<image id>.png`` at exactly
4x the original 2.5 bitmap size.  Our animation metadata already carries those
image ids, so lookup is direct (no manual anchors).

The pack is not complete for every unit.  Frames absent from it are enlarged
from our original RGBA frame to the same 4x size with a premultiplied-alpha
Lanczos resize and a mild unsharp pass.  They are deliberately *not* served as
low-resolution originals: all animated-unit rendering uses 4x frames.
"""
from __future__ import annotations

import io
import os
import threading
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import config

HD_SCALE = 4
UNIT_HD_DIR = Path(
    os.environ.get("SA_OPENSA_HD_DIR", str(config.PROJECT_ROOT / "research" / "opensa-hd-pack"))
)
ZIP_ORDER = (
    "hd-8.0.3-1.zip",
    "hd-8.0.3-2.zip",
    "hd-8.0.3-3.zip",
    "hd-update-8.0.4-1.zip",
    "hd-update-8.0.4-2.zip",
)


class UnitHdPack:
    """Lazy index over the five OpenSA HD zips.  Later update zips win."""

    def __init__(self, directory: Path | str | None = None):
        self.directory = Path(directory) if directory else UNIT_HD_DIR
        self._index: dict[int, tuple[Path, str]] | None = None
        self._zips: dict[Path, zipfile.ZipFile] = {}
        self._lock = threading.RLock()

    def _ensure_index(self) -> dict[int, tuple[Path, str]]:
        if self._index is not None:
            return self._index
        with self._lock:
            if self._index is not None:
                return self._index
            index: dict[int, tuple[Path, str]] = {}
            for name in ZIP_ORDER:
                path = self.directory / name
                if not path.is_file():
                    continue
                try:
                    with zipfile.ZipFile(path) as zf:
                        for member in zf.namelist():
                            if not member.startswith("gfx/") or not member.endswith(".png"):
                                continue
                            stem = os.path.splitext(os.path.basename(member))[0]
                            if stem.isdigit():
                                index[int(stem)] = (path, member)
                except zipfile.BadZipFile:
                    continue
            self._index = index
            return index

    def contains(self, image_id: int) -> bool:
        return int(image_id) in self._ensure_index()

    def read(self, image_id: int) -> bytes | None:
        item = self._ensure_index().get(int(image_id))
        if item is None:
            return None
        path, member = item
        try:
            with self._lock:
                zf = self._zips.get(path)
                if zf is None:
                    zf = zipfile.ZipFile(path)
                    self._zips[path] = zf
                return zf.read(member)
        except Exception:
            return None

    def close(self) -> None:
        with self._lock:
            for zf in self._zips.values():
                try:
                    zf.close()
                except Exception:
                    pass
            self._zips.clear()


def upscale_frame_png(data: bytes, scale: int = HD_SCALE) -> bytes:
    """Return a 4x RGBA PNG made from a 1x original frame (premultiplied alpha)."""
    src = Image.open(io.BytesIO(data)).convert("RGBA")
    width, height = src.width * scale, src.height * scale
    arr = np.asarray(src, dtype=np.float32)
    alpha = arr[..., 3:4] / 255.0
    premul = arr[..., :3] * alpha

    def _resize(channel: np.ndarray) -> np.ndarray:
        return np.asarray(
            Image.fromarray(np.ascontiguousarray(channel, dtype=np.float32), mode="F").resize(
                (width, height), Image.Resampling.LANCZOS
            ),
            dtype=np.float32,
        )

    out_a = np.clip(_resize(arr[..., 3]), 0.0, 255.0)
    denom = np.maximum(out_a / 255.0, 1e-4)
    rgb = []
    for c in range(3):
        ch = np.clip(_resize(premul[..., c]) / denom, 0.0, 255.0)
        rgb.append(ch)
    out = np.dstack([rgb[0], rgb[1], rgb[2], out_a]).clip(0, 255).astype(np.uint8)
    image = Image.fromarray(out, "RGBA")
    # A very small unsharp pass recovers edge definition without changing alpha.
    r, g, b, a = image.split()
    sharp_rgb = Image.merge("RGB", (r, g, b)).filter(ImageFilter.UnsharpMask(radius=1.05, percent=65, threshold=2))
    sr, sg, sb = sharp_rgb.split()
    image = Image.merge("RGBA", (sr, sg, sb, a))
    buf = io.BytesIO()
    image.save(buf, "PNG", optimize=True)
    return buf.getvalue()
