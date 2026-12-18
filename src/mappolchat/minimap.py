"""Reading positions from a MapleStory minimap image.

Everything in this module works on plain RGB numpy arrays, so it can be tested
without the game running. Capturing the screen lives in ``capture.py``.

The minimap draws every character as a small coloured dot. We find those dots
by colour, take the centre of each one, and report positions both in minimap
pixels and relative to the minimap size (0.0 to 1.0).

The map itself is recognised by a fingerprint of the minimap picture with the
dots painted out, so two players on the same map get (nearly) the same
fingerprint without anyone having to read the map name.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class MarkerColor:
    """A marker colour to look for, with how far a pixel may differ from it."""

    rgb: tuple[int, int, int]
    tolerance: int = 40

    def mask(self, img: np.ndarray) -> np.ndarray:
        """Boolean mask of pixels within ``tolerance`` of ``rgb`` on every channel."""
        diff = np.abs(img[..., :3].astype(np.int16) - np.array(self.rgb, dtype=np.int16))
        return np.all(diff <= self.tolerance, axis=-1)


# Measured from a real GMS-style minimap (Free Market Entrance). Every one of
# them can be overridden in config.json because servers and versions differ.
DEFAULT_MARKERS: dict[str, MarkerColor] = {
    "self": MarkerColor((255, 221, 68), 40),  # yellow ball
    "other": MarkerColor((244, 0, 0), 45),  # red balls
    "party": MarkerColor((0, 140, 255), 30),  # not yet seen in a real screenshot
    "npc": MarkerColor((0, 221, 0), 40),  # green ovals
    "portal": MarkerColor((25, 160, 220), 40),  # blue ring
}


@dataclass(frozen=True)
class Blob:
    """One connected group of marker-coloured pixels."""

    x: float  # centre, in minimap pixels
    y: float
    size: int  # number of pixels
    bbox: tuple[int, int, int, int]  # x0, y0, x1, y1 (inclusive)


@dataclass
class MinimapReading:
    """Everything read from one minimap frame."""

    width: int
    height: int
    me: Blob | None
    others: list[Blob] = field(default_factory=list)
    party: list[Blob] = field(default_factory=list)
    portals: list[Blob] = field(default_factory=list)
    fingerprint: int = 0

    @property
    def my_position(self) -> tuple[float, float] | None:
        """My position in minimap pixels, or None when no dot was found."""
        return None if self.me is None else (self.me.x, self.me.y)

    @property
    def my_relative_position(self) -> tuple[float, float] | None:
        """My position from 0.0 (left/top) to 1.0 (right/bottom)."""
        if self.me is None:
            return None
        return relative(self.me, self.width, self.height)


def relative(blob: Blob, width: int, height: int) -> tuple[float, float]:
    """Position of ``blob`` scaled to 0.0..1.0 within a ``width`` x ``height`` image."""
    return (blob.x / max(width - 1, 1), blob.y / max(height - 1, 1))


def find_blobs(mask: np.ndarray, min_size: int = 2, max_size: int = 200) -> list[Blob]:
    """Find 8-connected groups of True pixels in ``mask``.

    Groups smaller than ``min_size`` (noise) or larger than ``max_size``
    (terrain that happens to share the colour) are dropped. Minimaps are small,
    so a simple breadth-first fill is plenty fast.
    """
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    blobs: list[Blob] = []
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        seen[sy, sx] = True
        queue = deque([(sy, sx)])
        px: list[int] = []
        py: list[int] = []
        while queue:
            y, x = queue.popleft()
            px.append(x)
            py.append(y)
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        queue.append((ny, nx))
        if min_size <= len(px) <= max_size:
            blobs.append(
                Blob(
                    x=sum(px) / len(px),
                    y=sum(py) / len(py),
                    size=len(px),
                    bbox=(min(px), min(py), max(px), max(py)),
                )
            )
    return blobs


def fingerprint(img: np.ndarray, ignore: np.ndarray | None = None) -> int:
    """64-bit difference hash of the minimap picture.

    Pixels in ``ignore`` (the moving dots) are replaced by the image's median
    colour first, so the fingerprint only depends on the map's terrain.
    """
    rgb = img[..., :3].copy()
    if ignore is not None and ignore.any():
        rgb[ignore] = np.median(rgb[~ignore], axis=0).astype(np.uint8) if (~ignore).any() else 0
    gray = Image.fromarray(rgb).convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    g = np.asarray(gray, dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    value = 0
    for bit in bits.tolist():
        value = (value << 1) | int(bit)
    return value


def hamming(a: int, b: int) -> int:
    """Number of differing bits between two fingerprints."""
    return bin(a ^ b).count("1")


def same_map(a: int, b: int, max_distance: int = 6) -> bool:
    """True when two fingerprints are close enough to be the same map."""
    return hamming(a, b) <= max_distance


def read_minimap(
    img: np.ndarray,
    markers: dict[str, MarkerColor] | None = None,
    min_dot: int = 8,
    max_dot: int = 400,
) -> MinimapReading:
    """Read my dot, other players, party members and portals from a minimap image.

    ``img`` is an RGB(A) uint8 array cropped to the minimap.
    """
    markers = {**DEFAULT_MARKERS, **(markers or {})}
    h, w = img.shape[:2]
    masks = {name: color.mask(img) for name, color in markers.items()}
    found = {name: find_blobs(m, min_dot, max_dot) for name, m in masks.items()}

    mine = found.get("self", [])
    me = max(mine, key=lambda b: b.size) if mine else None

    ignore = np.zeros((h, w), dtype=bool)
    for m in masks.values():
        ignore |= m

    return MinimapReading(
        width=w,
        height=h,
        me=me,
        others=found.get("other", []),
        party=found.get("party", []),
        portals=found.get("portal", []),
        fingerprint=fingerprint(img, ignore),
    )
