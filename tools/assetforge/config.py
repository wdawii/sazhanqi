"""Paths and constants for the pipeline.

Every value can be overridden with an environment variable so the same tool
works on another machine / CI without editing code.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLIENT_ROOT = Path(os.environ.get("SA_CLIENT_ROOT", PROJECT_ROOT / "stoneage2.5"))
SERVER_DATA = Path(
    os.environ.get(
        "SA_SERVER_DATA",
        PROJECT_ROOT / "research" / "sa25-server" / "stone-age-master" / "gmsv" / "data",
    )
)
BUILD_ROOT = Path(os.environ.get("SA_BUILD_ROOT", PROJECT_ROOT / "assets-build"))
GAME_CONTENT_DB = BUILD_ROOT / "game-content.db"

DATA = CLIENT_ROOT / "data"
MAP_DIR = CLIENT_ROOT / "map"

ADRN = DATA / "adrn_15.bin"
REAL = DATA / "real_15.bin"
SPR = DATA / "spr_4.bin"
SPR_ADRN = DATA / "spradrn_5.bin"
PAL_DIR = DATA / "pal"

# Original display constants (2:1 isometric, 64x47 diamond).
TILE_W = 64
TILE_H = 47
HALF_W = 32
HALF_H = 24

ADRN_RECORD_SIZE = 80
SPR_RECORD_SIZE = 12
SPR_ACTION_HEADER = 12
SPR_FRAME_SIZE = 10

# Fixed colours documented by the reference client importer (import_legacy.py).
# The palette file itself only stores indices 16..239 (224 colours, BGR order);
# 240..255 are a warm system ramp (skin / stone / UI), not the blue ramp from
# the older CrossGate notes.
SYSTEM_COLOURS_LOW = [
    (0x00, 0x00, 0x00), (0x80, 0x00, 0x00), (0x00, 0x80, 0x00), (0x80, 0x80, 0x00),
    (0x00, 0x00, 0x80), (0x80, 0x00, 0x80), (0x00, 0x80, 0x80), (0xC0, 0xC0, 0xC0),
    (0xC0, 0xDC, 0xC0), (0xA6, 0xCA, 0xF0), (0xDE, 0x00, 0x00), (0xFF, 0x5F, 0x00),
    (0xFF, 0xFF, 0xA0), (0x00, 0x5F, 0xD2), (0x50, 0xD2, 0xFF), (0x28, 0xE1, 0x28),
]
SYSTEM_COLOURS_HIGH = [
    (0xF5, 0xC3, 0x96), (0xE1, 0xA0, 0x5F), (0xC3, 0x7D, 0x46), (0x9B, 0x55, 0x1E),
    (0x46, 0x41, 0x37), (0x28, 0x23, 0x1E), (0xFF, 0xFB, 0xF0), (0xA0, 0xA0, 0xA4),
    (0x80, 0x80, 0x80), (0xFF, 0x00, 0x00), (0x00, 0xFF, 0x00), (0xFF, 0xFF, 0x00),
    (0x00, 0x00, 0xFF), (0xFF, 0x00, 0xFF), (0x00, 0xFF, 0xFF), (0xFF, 0xFF, 0xFF),
]

TRANSPARENT_INDEX = 0


def ensure_dirs() -> None:
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
