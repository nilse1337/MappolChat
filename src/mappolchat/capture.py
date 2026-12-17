"""Grabbing the minimap from the screen (Windows).

Only the small minimap rectangle is captured, a few times per second, so this
costs very little CPU. Nothing reads or touches the game's memory: we only look
at pixels already on screen.
"""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    width: int
    height: int


def _enable_dpi_awareness() -> None:
    """Make window coordinates match real screen pixels on scaled displays."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def find_game_window(title_part: str) -> Rect | None:
    """Screen rectangle of the client area of the first visible window whose
    title contains ``title_part``. Returns None when it isn't open or when not
    running on Windows."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes

    _enable_dpi_awareness()
    user32 = ctypes.windll.user32
    found: list[int] = []
    needle = title_part.lower()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if needle in buf.value.lower():
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        return None
    hwnd = found[0]
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return Rect(origin.x, origin.y, rect.right - rect.left, rect.bottom - rect.top)


class MinimapGrabber:
    """Captures the minimap region of the game window as an RGB array."""

    def __init__(self, window_title: str, region: list[int]):
        import mss  # imported here so the rest of the package works without it

        self._sct = mss.mss()
        self.window_title = window_title
        self.region = region

    def grab(self) -> np.ndarray | None:
        window = find_game_window(self.window_title)
        if window is None:
            return None
        x, y, w, h = self.region
        shot = self._sct.grab(
            {"left": window.left + x, "top": window.top + y, "width": w, "height": h}
        )
        # mss gives BGRA; flip to RGB.
        return np.asarray(shot)[..., 2::-1].copy()

    def grab_window(self) -> np.ndarray | None:
        """Full game window, used by calibration."""
        window = find_game_window(self.window_title)
        if window is None:
            return None
        shot = self._sct.grab(
            {"left": window.left, "top": window.top, "width": window.width, "height": window.height}
        )
        return np.asarray(shot)[..., 2::-1].copy()
