"""Settings › Keep the screen on: when the screen is kept from going dark.

The choices: "never", "tak" (while TAK runs), "power" (while external power is connected: charging, full or
plugged in) and "always" (while the app is open). Kept apart from Flet so it can be tested on its own.
"""

from __future__ import annotations

MODES = ("never", "tak", "power", "always")

# Flet's BatteryState values (battery_plus) that mean external power is connected
_ON_POWER = {"charging", "connectedNotCharging", "full"}


def plugged_in(state: str | None) -> bool | None:
    """True on external power, False on battery, None when the platform cannot tell."""
    if state is None or state == "unknown":
        return None
    return state in _ON_POWER


def wanted(mode: str, tak_mode: bool, power: bool | None) -> bool:
    """Whether the screen is kept on. "power" with an unknown power state (a desktop without a battery, the
    browser) keeps the screen on: such a computer runs on mains power."""
    if mode == "always":
        return True
    if mode == "tak":
        return bool(tak_mode)
    if mode == "power":
        return power is not False
    return False
