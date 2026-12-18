"""A computer's window comes back where it was: its place, its size, maximized or not (window.json).

Kept apart from state.json (the engine writes that one whole) and out of backups: it belongs to this computer's
screens. Nothing here needs Flet, so the rules are tested without it; the app reads the window's values on its
events and hands them in. A place on a screen that is gone (the second monitor unplugged) is not used: the window
opens where it would by default, no bigger than the largest screen.
"""

from __future__ import annotations

import contextlib
import json
import logging
import math
import subprocess
import sys
from pathlib import Path
from typing import Any

_LOGGER = logging.getLogger(__name__)

FILE_NAME = "window.json"
SAVE_DELAY = 1.0  # seconds without another move or resize before it is written
MIN_WIDTH, MIN_HEIGHT = 640, 480  # the app's own minimum (App.start)
GRIP_WIDTH = 100  # this much of the title bar on a screen: the window can be caught and moved
GRIP_HEIGHT = 30
# no list of the screens: a place is believed when the title bar is not above the top and not far beyond any
# usual arrangement of monitors
FALLBACK_MAX = 16000

Rect = tuple[float, float, float, float]  # left, top, width, height (logical points, top-left origin)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def snapshot(previous: dict | None, *, left: Any, top: Any, width: Any, height: Any, maximized: bool,
             minimized: bool = False, full_screen: bool = False) -> dict | None:
    """What to save for the window as it is now, or None to save nothing (minimized, full screen, values not known).
    Maximized: the size and place it had before are kept, so un-maximizing after the next start goes back to them."""
    if minimized or full_screen:
        return None
    if maximized:
        if previous is None:
            return {"maximized": True}
        return {**{k: v for k, v in previous.items() if k in ("left", "top", "width", "height")}, "maximized": True}
    geometry = {"left": _number(left), "top": _number(top), "width": _number(width), "height": _number(height)}
    if None in geometry.values() or geometry["width"] <= 0 or geometry["height"] <= 0:
        return None
    return {**{k: round(v) for k, v in geometry.items()}, "maximized": False}


def _grip_visible(left: float, top: float, width: float, screens: list[Rect]) -> bool:
    """Enough of the title bar on one of the screens to catch it with the mouse."""
    for s_left, s_top, s_width, s_height in screens:
        across = min(left + width, s_left + s_width) - max(left, s_left)
        down = min(top + GRIP_HEIGHT, s_top + s_height) - max(top, s_top)
        if across >= min(GRIP_WIDTH, width) and down >= GRIP_HEIGHT / 2:
            return True
    return False


def _plausible(left: float, top: float, width: float) -> bool:
    """No screens known: not above the top, some of it to the right of 0, not absurdly far away."""
    return -GRIP_HEIGHT / 2 <= top <= FALLBACK_MAX and left + width >= GRIP_WIDTH and left <= FALLBACK_MAX


def restore(saved: Any, screens: list[Rect] | None = None) -> dict:
    """The window's values to set at the start, from what was saved: any of width, height, left, top, maximized.
    An empty dict: nothing saved (or nothing usable), the default placement."""
    if not isinstance(saved, dict):
        return {}
    out: dict = {}
    width, height = _number(saved.get("width")), _number(saved.get("height"))
    if width is not None and height is not None and width > 0 and height > 0:
        width, height = max(width, MIN_WIDTH), max(height, MIN_HEIGHT)
        if screens:  # never bigger than the largest screen
            width = min(width, max(max(s[2] for s in screens), MIN_WIDTH))
            height = min(height, max(max(s[3] for s in screens), MIN_HEIGHT))
        out["width"], out["height"] = width, height
        left, top = _number(saved.get("left")), _number(saved.get("top"))
        if left is not None and top is not None:
            fits = _grip_visible(left, top, width, screens) if screens else _plausible(left, top, width)
            if fits:
                out["left"], out["top"] = left, top
            else:
                _LOGGER.info("The saved window place (%s, %s) is on no screen now: the default place", left, top)
    if saved.get("maximized") is True:
        out["maximized"] = True
    return out


# ─── the file ─────────────────────────────────────────────────────────────


def load(folder: Path) -> dict | None:
    try:
        data = json.loads((Path(folder) / FILE_NAME).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as err:
        _LOGGER.warning("Could not read %s: %s", FILE_NAME, err)
        return None
    return data if isinstance(data, dict) else None


def save(folder: Path, data: dict) -> None:
    path = Path(folder) / FILE_NAME
    tmp = path.with_suffix(".json.tmp")
    try:
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(path)
    except OSError as err:
        _LOGGER.warning("Could not save %s: %s", FILE_NAME, err)


# ─── the screens (best effort; None when they cannot be asked) ────────────


def screens() -> list[Rect] | None:
    """This computer's screens in the window's coordinates (top-left origin, logical points), or None."""
    try:
        if sys.platform == "darwin":
            return _screens_mac()
        if sys.platform == "win32":
            return _screens_windows()
        if sys.platform.startswith("linux"):
            return _screens_xrandr()
    except Exception as err:  # noqa: BLE001 - only a check: without it the fallback rule decides
        _LOGGER.debug("The screens could not be listed: %s", err)
    return None


def _screens_mac() -> list[Rect] | None:
    import ctypes  # noqa: PLC0415
    import ctypes.util  # noqa: PLC0415

    class CGPoint(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]

    class CGSize(ctypes.Structure):
        _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]

    class CGRect(ctypes.Structure):
        _fields_ = [("origin", CGPoint), ("size", CGSize)]

    path = ctypes.util.find_library("CoreGraphics") or "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
    cg = ctypes.CDLL(path)
    cg.CGGetActiveDisplayList.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32),
                                          ctypes.POINTER(ctypes.c_uint32)]
    cg.CGDisplayBounds.argtypes = [ctypes.c_uint32]
    cg.CGDisplayBounds.restype = CGRect
    ids = (ctypes.c_uint32 * 16)()
    count = ctypes.c_uint32(0)
    if cg.CGGetActiveDisplayList(16, ids, ctypes.byref(count)) != 0 or not count.value:
        return None
    out = []
    for i in range(count.value):
        r = cg.CGDisplayBounds(ids[i])  # points, global, the main screen's top-left at 0,0 (as the window's)
        out.append((r.origin.x, r.origin.y, r.size.width, r.size.height))
    return out


def _screens_windows() -> list[Rect] | None:
    import ctypes  # noqa: PLC0415
    from ctypes import wintypes  # noqa: PLC0415

    out: list[Rect] = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                              wintypes.LPARAM)

    def each(_monitor, _dc, rect, _data) -> int:
        r = rect.contents
        out.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return 1

    # a process not DPI-aware gets the screens in 96-dpi points, as the window's own values
    ctypes.windll.user32.EnumDisplayMonitors(None, None, proc(each), 0)
    return out or None


def _screens_xrandr() -> list[Rect] | None:
    """X11: `xrandr --listmonitors` (Wayland places windows itself: its answer is not needed)."""
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        text = subprocess.run(["xrandr", "--listmonitors"], capture_output=True, text=True, timeout=2,
                              check=False).stdout
        return parse_xrandr(text)
    return None


def parse_xrandr(text: str) -> list[Rect] | None:
    """` 0: +*eDP-1 1920/344x1080/194+0+0  eDP-1` → [(0, 0, 1920, 1080)]."""
    import re  # noqa: PLC0415

    out = [(float(m[3]), float(m[4]), float(m[1]), float(m[2]))
           for m in re.finditer(r"(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)", text or "")]
    return out or None
