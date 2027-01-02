"""Decoders for the original 2.5 client formats used to build sazanqi.

All structures here were verified against the shipped data (see
docs/石器时代2.5-单机版开发方案.md, appendix A).
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import numpy as np

from .. import config

RD_MAGIC = b"RD"


class DecodeError(ValueError):
    """Raised when a packed block cannot be decoded."""


# --------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------
def load_palette(path: Path) -> np.ndarray:
    """Return a (256, 3) uint8 RGB palette for a .sap file.

    The file holds 224 colours (indices 16..239) in **BGR** order; indices
    0..15 and 240..255 are fixed.  Index 168 is forced to black by the client.
    """
    raw = path.read_bytes()
    if len(raw) != 708:
        raise DecodeError(f"unexpected palette size {len(raw)} for {path.name}")
    pal = np.zeros((256, 3), dtype=np.uint8)
    for i, (r, g, b) in enumerate(config.SYSTEM_COLOURS_LOW):
        pal[i] = (r, g, b)
    for i, (r, g, b) in enumerate(config.SYSTEM_COLOURS_HIGH):
        pal[240 + i] = (r, g, b)
    stored = np.frombuffer(raw, dtype=np.uint8).reshape(236, 3)
    for i in range(224):
        b, g, r = int(stored[i][0]), int(stored[i][1]), int(stored[i][2])
        pal[16 + i] = (r, g, b)
    pal[168] = (0, 0, 0)
    pal[config.TRANSPARENT_INDEX] = (0, 0, 0)
    return pal


def palette_names() -> list[str]:
    if not config.PAL_DIR.is_dir():
        return []
    return sorted(p.name for p in config.PAL_DIR.glob("*.sap"))


# --------------------------------------------------------------------------
# Adrn: image index
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class ImageRecord:
    index: int
    offset: int
    size: int
    ox: int
    oy: int
    w: int
    h: int
    occ_e: int
    occ_s: int
    hit: int
    priority: int
    map_id: int


class AdrnArchive:
    """80-byte-per-record image index (285,290 records in the retail client)."""

    def __init__(self, path: Path):
        self.path = path
        self.raw = path.read_bytes()
        if len(self.raw) % config.ADRN_RECORD_SIZE:
            raise DecodeError("adrn size is not a multiple of 80 bytes")
        self.count = len(self.raw) // config.ADRN_RECORD_SIZE
        self.by_map_id: dict[int, int] = {}
        self.map_id_duplicates = 0
        for i in range(self.count):
            rec = self[i]
            if rec.map_id and rec.w and rec.h and rec.w * rec.h <= 16_000_000:
                if rec.map_id in self.by_map_id:
                    self.map_id_duplicates += 1
                # The client overwrites SpriteData/map ids on every index entry,
                # so the last record wins.
                self.by_map_id[rec.map_id] = i

    def __len__(self) -> int:
        return self.count

    def __getitem__(self, index: int) -> ImageRecord:
        if not 0 <= index < self.count:
            raise IndexError(index)
        off = index * config.ADRN_RECORD_SIZE
        idx, ptr, size, ox, oy, w, h = struct.unpack_from("<IIIiiII", self.raw, off)
        occ_e, occ_s = self.raw[off + 28], self.raw[off + 29]
        hit_raw = struct.unpack_from("<H", self.raw, off + 30)[0]
        (map_id,) = struct.unpack_from("<I", self.raw, off + 76)
        return ImageRecord(idx, ptr, size, ox, oy, w, h, occ_e, occ_s,
                           hit_raw % 100, hit_raw // 100, map_id & 0xFFFF)


# --------------------------------------------------------------------------
# Real: packed image data (8-bit palette indices, optional RLE)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class ImageBlock:
    width: int
    height: int
    version: int
    indices: bytes


def rle_decode(data: bytes, width: int, height: int) -> tuple[bytes, int]:
    """Decode the JSS RLE used by Real_*.bin.

    Returns (indices, consumed).  `consumed` is normally len(data); callers
    treat a mismatch as a corrupt block.
    """
    target = width * height
    out = bytearray(target)
    pos = 0
    written = 0
    n = len(data)
    while pos < n and written < target:
        b = data[pos]
        pos += 1
        op = b >> 4
        k = b & 0x0F
        if op == 0x0:
            count = k
        elif op == 0x1:
            if pos >= n:
                raise DecodeError("truncated literal length")
            count = (k << 8) | data[pos]
            pos += 1
        elif op == 0x2:
            if pos + 1 >= n:
                raise DecodeError("truncated literal length")
            count = (k << 16) | (data[pos] << 8) | data[pos + 1]
            pos += 2
        elif op == 0x8:
            count = k
        elif op == 0x9:
            if pos + 1 >= n:
                raise DecodeError("truncated fill")
            count = (k << 8) | data[pos + 1]
        elif op == 0xA:
            if pos + 2 >= n:
                raise DecodeError("truncated fill")
            count = (k << 16) | (data[pos + 1] << 8) | data[pos + 2]
        elif op == 0xC:
            count = k
            _blit_zero(out, written, count, target)
            written += count
            continue
        elif op == 0xD:
            if pos >= n:
                raise DecodeError("truncated transparent run")
            count = (k << 8) | data[pos]
            pos += 1
            _blit_zero(out, written, count, target)
            written += count
            continue
        elif op == 0xE:
            if pos + 1 >= n:
                raise DecodeError("truncated transparent run")
            count = (k << 16) | (data[pos] << 8) | data[pos + 1]
            pos += 2
            _blit_zero(out, written, count, target)
            written += count
            continue
        else:
            raise DecodeError(f"bad opcode {op:X} at {pos - 1}")

        if count <= 0:
            continue

        if op in (0x0, 0x1, 0x2):
            if pos + count > n:
                raise DecodeError("literal run past end of block")
            end = min(written + count, target)
            out[written:end] = data[pos:pos + (end - written)]
            pos += count
            written = end
        else:  # 8 / 9 / A: colour byte first, then fill
            if pos >= n:
                raise DecodeError("truncated fill colour")
            colour = data[pos]
            pos += 1 if op == 0x8 else (2 if op == 0x9 else 3)
            end = min(written + count, target)
            out[written:end] = bytes([colour]) * (end - written)
            written = end
    return bytes(out), pos


def _blit_zero(buf: bytearray, start: int, count: int, target: int) -> None:
    end = min(start + count, target)
    if end > start:
        buf[start:end] = bytes(end - start)


class RealArchive:
    """Image data blocks behind Adrn offsets."""

    def __init__(self, path: Path):
        self.path = path
        self._fh: BinaryIO = path.open("rb")
        self.size = path.stat().st_size

    def close(self) -> None:
        self._fh.close()

    def __enter__(self) -> "RealArchive":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def decode(self, offset: int) -> ImageBlock:
        if not 0 <= offset < self.size:
            raise DecodeError(f"offset {offset} outside real archive")
        self._fh.seek(offset)
        head = self._fh.read(16)
        if len(head) != 16 or head[:2] != RD_MAGIC:
            raise DecodeError(f"bad RD header at {offset}")
        _, version, _unknown, width, height, block_size = struct.unpack("<2sBB3i", head)
        if width <= 0 or height <= 0:
            # A handful of index records are placeholders with a negative height.
            w, h = max(1, width), max(1, height)
            return ImageBlock(w, h, version, bytes(w * h))
        if width > 4096 or height > 4096:
            raise DecodeError(f"bad dimensions {width}x{height} at {offset}")
        payload_len = block_size - 16
        if payload_len < 0 or payload_len > 32 * 1024 * 1024:
            raise DecodeError(f"bad block size {block_size} at {offset}")
        payload = self._fh.read(payload_len)
        if len(payload) != payload_len:
            raise DecodeError(f"truncated block at {offset}")
        if version % 2 == 0:
            indices = payload[: width * height]
            if len(indices) < width * height:
                indices = indices + bytes(width * height - len(indices))
            return ImageBlock(width, height, version, indices)
        indices, used = rle_decode(payload, width, height)
        if used != len(payload) or len(indices) != width * height:
            raise DecodeError(
                f"RLE mismatch at {offset}: used {used}/{len(payload)}, pixels {len(indices)}/{width * height}"
            )
        return ImageBlock(width, height, version, indices)


# --------------------------------------------------------------------------
# Spr: sprite animation definitions
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class SpriteAction:
    direction: int
    action: int
    time_ms: int
    frames: tuple[int, ...]
    offsets: tuple[tuple[int, int], ...] = ()
    sounds: tuple[int, ...] = ()


class SpriteArchive:
    """Animation sets (981 in the retail client), each with up to ~104 actions."""

    def __init__(self, spr_path: Path, index_path: Path):
        index_raw = index_path.read_bytes()
        if len(index_raw) % config.SPR_RECORD_SIZE:
            raise DecodeError("spr index size is not a multiple of 12 bytes")
        self.raw = spr_path.read_bytes()
        self.anims: dict[int, tuple[SpriteAction, ...]] = {}
        count = len(index_raw) // config.SPR_RECORD_SIZE
        self.record_count = count
        for i in range(count):
            anim_id, offset, action_count, _unk = struct.unpack_from(
                "<IIHH", index_raw, i * config.SPR_RECORD_SIZE
            )
            self.anims[anim_id] = self._read_actions(offset, action_count)

    def _read_actions(self, offset: int, action_count: int) -> tuple[SpriteAction, ...]:
        actions: list[SpriteAction] = []
        pos = offset
        for _ in range(action_count):
            if pos + config.SPR_ACTION_HEADER > len(self.raw):
                break
            direction, action, time_ms, frames = struct.unpack_from("<HHII", self.raw, pos)
            if frames > 256:
                break
            frame_start = pos + config.SPR_ACTION_HEADER
            frame_end = frame_start + frames * config.SPR_FRAME_SIZE
            if frame_end > len(self.raw):
                break
            ids = []
            offsets = []
            sounds = []
            for f in range(frames):
                base = frame_start + f * config.SPR_FRAME_SIZE
                image_id = struct.unpack_from("<I", self.raw, base)[0]
                fx, fy = struct.unpack_from("<hh", self.raw, base + 4)
                (sound,) = struct.unpack_from("<H", self.raw, base + 8)
                ids.append(image_id)
                offsets.append((fx, fy))
                sounds.append(sound)
            actions.append(SpriteAction(direction, action, time_ms, tuple(ids), tuple(offsets), tuple(sounds)))
            pos = frame_end
        return tuple(actions)

    def __len__(self) -> int:
        return len(self.anims)

    def get(self, anim_id: int) -> tuple[SpriteAction, ...] | None:
        return self.anims.get(anim_id)

    def find(self, anim_id: int, direction: int, action: int) -> SpriteAction | None:
        for act in self.anims.get(anim_id, ()):
            if act.direction == direction and act.action == action:
                return act
        return None


# --------------------------------------------------------------------------
# map data
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class MapData:
    map_id: int
    width: int
    height: int
    ground: tuple[int, ...]
    objects: tuple[int, ...]
    flags: tuple[int, ...]
    terrain: tuple[int, ...] | None  # from .MAP, role not fully confirmed

    @property
    def cell_count(self) -> int:
        return self.width * self.height


def load_map(map_dir: Path, map_id: int) -> MapData | None:
    dat_path = _find(map_dir, map_id, ".DAT")
    map_path = _find(map_dir, map_id, ".MAP")
    if dat_path is None:
        return None
    raw = dat_path.read_bytes()
    if len(raw) < 8:
        return None
    width, height = struct.unpack_from("<2i", raw, 0)
    cells = width * height
    if width <= 0 or height <= 0 or cells > 4_000_000:
        return None
    layers: list[tuple[int, ...]] = []
    body = len(raw) - 8
    for layer in range(3):
        start = 8 + layer * cells * 2
        if start + cells * 2 > len(raw):
            layers.append(tuple([0] * cells))
            continue
        layers.append(struct.unpack_from(f"<{cells}H", raw, start))
    terrain = None
    if map_path is not None:
        mraw = map_path.read_bytes()
        if len(mraw) >= 8:
            mw, mh = struct.unpack_from("<2i", mraw, 0)
            if mw == width and mh == height and len(mraw) >= 8 + cells * 2:
                terrain = struct.unpack_from(f"<{cells}H", mraw, 8)
    return MapData(map_id, width, height, layers[0], layers[1], layers[2], terrain)


def _find(directory: Path, map_id: int, suffix: str) -> Path | None:
    for candidate in (directory / f"{map_id}{suffix}", directory / f"{map_id}{suffix.lower()}"):
        if candidate.exists():
            return candidate
    return None


def map_ids(map_dir: Path) -> list[int]:
    ids: set[int] = set()
    for p in map_dir.glob("*.DAT"):
        try:
            ids.add(int(p.stem))
        except ValueError:
            continue
    for p in map_dir.glob("*.dat"):
        try:
            ids.add(int(p.stem))
        except ValueError:
            continue
    return sorted(ids)


# --------------------------------------------------------------------------
# battle backgrounds
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class BattleMap:
    width: int
    height: int
    tiles: tuple[int, ...]


def load_sab(path: Path) -> BattleMap:
    raw = path.read_bytes()
    if raw[:4] != b"SAB ":
        raise DecodeError(f"bad SAB magic in {path.name}")
    cells = (len(raw) - 4) // 2
    side = int(math.isqrt(cells))
    if side * side != cells:
        side = 20
    tiles = struct.unpack_from(f"<{side * side}H", raw, 4)
    return BattleMap(side, side, tiles)


# --------------------------------------------------------------------------
# catalog
# --------------------------------------------------------------------------
class ClientCatalog:
    """Lazy access to every client asset, with an LRU image cache."""

    def __init__(self, palette_name: str = "Palet_1.sap"):
        self.adrn = AdrnArchive(config.ADRN)
        self.real = RealArchive(config.REAL)
        self.sprite = SpriteArchive(config.SPR, config.SPR_ADRN)
        self.palette = load_palette(config.PAL_DIR / palette_name)
        self.palette_name = palette_name
        self._cache: dict[int, np.ndarray] = {}
        self._cache_order: list[int] = []

    def close(self) -> None:
        self.real.close()

    def indices(self, index: int) -> tuple[int, int, int, bytes]:
        rec = self.adrn[index]
        block = self.real.decode(rec.offset)
        return block.width, block.height, block.version, block.indices

    def rgba(self, index: int) -> np.ndarray:
        """(h, w, 4) RGBA uint8 for an image record (index 0 = transparent)."""
        cached = self._cache.get(index)
        if cached is not None:
            return cached
        w, h, _v, data = self.indices(index)
        arr = np.frombuffer(data, dtype=np.uint8).reshape(h, w)
        out = np.zeros((h, w, 4), dtype=np.uint8)
        out[..., :3] = self.palette[arr]
        out[..., 3] = np.where(arr == config.TRANSPARENT_INDEX, 0, 255)
        # The archive stores bitmaps bottom-up; the client flips them on load.
        out = np.ascontiguousarray(out[::-1])
        self._cache[index] = out
        self._cache_order.append(index)
        if len(self._cache_order) > 4096:
            old = self._cache_order.pop(0)
            self._cache.pop(old, None)
        return out

    def tile(self, map_id: int) -> tuple[np.ndarray, int, int] | None:
        index = self.adrn.by_map_id.get(map_id)
        if index is None:
            return None
        rec = self.adrn[index]
        return self.rgba(index), rec.ox, rec.oy


def open_catalog(palette_name: str = "Palet_1.sap") -> ClientCatalog:
    return ClientCatalog(palette_name)
