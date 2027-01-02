"""Optional local cache of stylized original unit frames.

The generated PNGs are large (~1.9 GB for the current 2x runtime cache plus
the catalogue-only test frames), so they live outside Git.  The official
offline recipe is documented in
docs/unit-final-pipeline.md and produced by tools/xbrz_finalize_units.py:

    original 1x RGBA -> xBRZ 2x -> Soft Focus -> alpha erosion 1 px
    -> opaque near-black neutral -> #3a2c22

This module only selects an already-generated frame; it never runs xBRZ in a
request.  If the cache is absent (for example a clean clone), the runtime keeps
serving the original client frames unchanged.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import config

ENV_DIR = "SA_UNIT_STYLE_DIR"
DEFAULT_RELATIVE = Path(".tools") / "unit-softfocus-2x"


def unit_style_dir() -> Path:
    raw = os.environ.get(ENV_DIR)
    if raw:
        return Path(raw).expanduser()
    return config.PROJECT_ROOT / DEFAULT_RELATIVE


def styled_unit_png(index: int) -> bytes | None:
    """Return processed PNG bytes for an ADRN frame id, if cached."""
    try:
        name = f"{int(index)}.png"
    except (TypeError, ValueError):
        return None
    path = unit_style_dir() / name
    try:
        if not path.is_file():
            return None
        return path.read_bytes()
    except OSError:
        return None


def styled_unit_exists(index: int) -> bool:
    """Cheap existence check used when building frame metadata."""
    try:
        return (unit_style_dir() / f"{int(index)}.png").is_file()
    except (TypeError, ValueError, OSError):
        return False


def styled_unit_count() -> int:
    """Number of cached final PNGs (diagnostics/status only)."""
    try:
        return sum(1 for _ in unit_style_dir().glob("*.png"))
    except OSError:
        return 0
