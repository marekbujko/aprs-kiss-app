"""Station profiles: one callsign and as many profiles as wanted, each with a name, an SSID and its own
symbol (Home OK1ABC with a house, Mobile OK1ABC-9 a car, Walking OK1ABC-9 a person). Several may share an
SSID: only one is active at a time, so they never send together, and to others switching between them only
changes what the profile changes. The active one's SSID and symbol are also in `callsign` and `symbol`,
so the rest of the app does not need to know about profiles.

Stored in Config.profiles as JSON: [{"name": "Mobile", "ssid": 9, "symbol": "/>", "comment": "…"}, …], the
active one in Config.profile. Nothing stored (a new installation): the one profile is what the first start
asked for (callsign and symbol). A profile without a name (from before names, or left empty) is named after
its callsign, e.g. "OK1ABC-9". Each profile has its own position comment and tracker way (fixed interval or SmartBeaconing,
how we move); settings saved before start with what was in use then.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .config import Config

COMMENT_MAX = 43
NAME_MAX = 20
# what each profile has of its own besides the SSID and symbol (the tracker's interval when standing
# still stays one for all): the position comment, fixed interval or SmartBeaconing, and how we move
OWN = ("comment", "tracker_mode", "tracker_minutes", "tracker_profile")
TRACKER_MODES = ("fixed", "smart")
MOVING = ("walk", "bike", "car")


def split_call(callsign: str) -> tuple[str, int]:
    base, _, ssid = (callsign or "").strip().upper().partition("-")
    try:
        return base, int(ssid) if ssid else 0
    except ValueError:
        return base, 0


def full_call(base: str, ssid: int) -> str:
    return f"{base}-{ssid}" if base and ssid else base


def load(conf: Config) -> list[dict[str, Any]]:
    """The profiles; without any saved, the one the settings have (callsign's SSID and symbol)."""
    out: list[dict[str, Any]] = []
    try:
        raw = json.loads(conf.profiles) if conf.profiles else []
    except ValueError:
        raw = []
    for p in raw if isinstance(raw, list) else []:
        try:
            ssid, symbol = int(p.get("ssid", 0)), str(p.get("symbol") or "/-")
        except (TypeError, ValueError, AttributeError):
            continue
        if 0 <= ssid <= 15 and len(symbol) == 2:
            item = {"ssid": ssid, "symbol": symbol}
            name = p.get("name").strip()[:NAME_MAX] if isinstance(p.get("name"), str) else ""
            if name:
                item = {"name": name, **item}
            if isinstance(p.get("comment"), str):
                item["comment"] = p["comment"][:COMMENT_MAX]
            if p.get("tracker_mode") in TRACKER_MODES:
                item["tracker_mode"] = p["tracker_mode"]
            if isinstance(p.get("tracker_minutes"), int) and 1 <= p["tracker_minutes"] <= 60:
                item["tracker_minutes"] = p["tracker_minutes"]
            if p.get("tracker_profile") in MOVING:
                item["tracker_profile"] = p["tracker_profile"]
            out.append(item)
    if not out:
        out = [{"ssid": split_call(conf.callsign)[1], "symbol": conf.symbol or "/-"}]
    base = split_call(conf.callsign)[0]
    for item in out:
        if not item.get("name") and base:
            item["name"] = full_call(base, item["ssid"])
    return out


def dump(items: list[dict[str, Any]]) -> str:
    out = []
    for p in items:
        name = (p.get("name") or "").strip()[:NAME_MAX]
        out.append({**({"name": name} if name else {}), "ssid": int(p["ssid"]), "symbol": p["symbol"],
                    **{k: p[k] for k in OWN if k in p}})
    return json.dumps(out, ensure_ascii=False)


def label(p: dict[str, Any], base: str) -> str:
    """What a profile is called: its name, or (none, and no callsign yet to name it after) its callsign."""
    return p.get("name") or full_call(base, int(p["ssid"]))


def renamed(name: str, old_call: str, new_call: str) -> str:
    """A profile's name after its callsign changed: empty, or still the callsign it was named after, it
    follows the new one; a name the user gave stays."""
    name = (name or "").strip()
    return new_call if not name or name.upper() == (old_call or "").upper() else name


def normalize(conf: Config) -> None:
    """callsign and symbol are the active profile's (called by Config.validate)."""
    items = load(conf)
    if not 0 <= conf.profile < len(items):
        conf.profile = 0
    if len(items) == 1 and not conf.profiles:
        return  # nobody made profiles: the settings as they are
    base, _ssid = split_call(conf.callsign)
    current = {"comment": (conf.comment or "")[:COMMENT_MAX],
               "tracker_mode": conf.tracker_mode if conf.tracker_mode in TRACKER_MODES else "fixed",
               "tracker_minutes": min(60, max(1, int(conf.tracker_minutes or 2))),
               "tracker_profile": conf.tracker_profile if conf.tracker_profile in MOVING else "car"}
    for p in items:  # older settings: every profile starts with what was used so far
        for k in OWN:
            p.setdefault(k, current[k])
    active = items[conf.profile]
    conf.callsign = full_call(base, active["ssid"])
    conf.symbol = active["symbol"]
    for k in OWN:
        setattr(conf, k, active[k])
    conf.profiles = dump(items)


def switch(conf: Config, index: int) -> Config:
    """A copy of the settings with another profile active."""
    items = load(conf)
    if not 0 <= index < len(items):
        raise ValueError(index)
    new = replace(conf, profiles=dump(items), profile=index)
    normalize(new)
    return new
