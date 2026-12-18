#!/usr/bin/env python3
"""Screenshots for the README and the blog: the app in a browser (Flet web), driven over Chrome's CDP.

Runs the simulated TNC (tests/fake_tnc.py --scene) and the app as a web server with a prepared data
folder (settings, messages, #APRSThursday), clicks through the screens and saves
assets/<name>.png (English, dark), assets/<name>-light.png, assets/cs/<name>.png, assets/cs/<name>-light.png.

    python3 tools/screenshots.py [name ...]      (all of them without names)

Needs google-chrome and the `websockets` package (in the app's .venv).
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
PY = str(ROOT / ".venv" / "bin" / "python")
TNC_PORT = 8011
APP_PORT = 8770
KISS_PORT = 8012
CDP_PORT = 9340
DESK = (1300, 820, 1)
PHONE = tuple(map(float, os.environ.get("SHOTS_PHONE", "412,870,2.5").split(",")))


def free(port: int) -> None:
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"port {port} is in use")


def config(lang: str, theme: str, **extra) -> dict:
    now = time.time()
    return {
        "callsign": "OK1SIM-7", "connection": "tcp", "host": "127.0.0.1", "port": TNC_PORT,
        "symbol": "/-", "comment": "APRS & Packet", "latitude": 49.7475, "longitude": 13.3776,
        "language": lang, "language_asked": True, "disclaimer_accepted": True, "theme": theme,
        "gps_source": "manual", "map_trails": True, "map_tools_hidden": False, "check_updates": False,
        "aprsis_radius_km": 50, "tracked_callsigns": "OK1CAR-9", "bbs_sentence_ok": True, "tak_sentence_ok": True,
        "position_ambiguity": 2, "telemetry_via": "internet",  # Settings › Position privacy shows it in use
        "seen_version": "9.9.9",  # no "what is new" after an update over the screens
        "winlink_telnet": True, "date_format": "mdy" if lang == "en" else "", "tak_callsign": "OK1SIM", "tak_team": "Cyan", "vara_host": "", "beacon_minutes": 30,
        **extra, "_now": now,
    }


def state(lang: str) -> dict:
    now = time.time()
    cs = lang == "cs"
    msgs = [
        ("in", "DL1ABC-9", "OK1SIM-7", "Gruss aus Bayern, bin morgen in Plzen" if cs else "Greetings from Bavaria, in Plzen tomorrow", 9000),
        ("out", "OK1SIM-7", "DL1ABC-9", "Super, ozvi se na 145.500" if cs else "Great, call me on 145.500", 8800),
        ("in", "REPEAT", "OK1SIM-7", "OK0BP 145.6625 -0.6 88.5 Plzen 12km", 7200),
        ("in", "OK2XYZ-7", "OK1SIM-7", "Díky za spojení, 73!" if cs else "Thanks for the QSO, 73!", 5400),
        ("in", "OK1ABC-9", "OK1SIM-7", "Ahoj, jsem na D5 u Rokycan, slyšíš mě?" if cs else "Hi, I am on the D5 near Rokycany, copy?", 1500),
        ("out", "OK1SIM-7", "OK1ABC-9", "Slyším 5/9, šťastnou cestu!" if cs else "Copy 5/9, safe trip!", 1380),
        ("in", "OK1MNO-7", "OK1SIM-7", "Jsem na Krkavci s OK1LOR-7, výhled je super" if cs else "On top of Krkavec with OK1LOR-7, great view", 600),
        ("out", "OK1SIM-7", "OK1MNO-7", "Pošli fotku :-)" if cs else "Send a photo :-)", 540),
        ("in", "OK1MNO-7", "OK1SIM-7", "Za chvíli, ještě vybaluju anténu" if cs else "In a moment, unpacking the antenna", 420),
        ("in", "OK1ABC-9", "OK1SIM-7", ("Stojím tady: " if cs else "Parked here: ") + "QTH 49.69500, 13.42000", 240),
        ("in", "OK1ABC-9", "OK1SIM-7", "Dáš kafe?" if cs else "Coffee?", 120),
    ]
    th = [
        ("ANSRVR", "You are now joined to HOTG for 12 hours", "server", 3000),
        ("DL1ABC-9", "Happy Thursday from Munich, mobile with FTM-400", "in", 2700),
        ("OK1SIM-7", "Zdravím z Plzně, Quansheng + APRS & Packet" if cs else "Greetings from Plzen, Quansheng + APRS & Packet", "out", 2400),
        ("G4XYZ", "Good evening from Kent, IC-705 portable", "in", 2000),
        ("W1AW-10", "73 from Newington, CT – www.arrl.org", "in", 1500),
    ]
    bulletins = [
        ("OK1KPL-10", "BLN1", "bulletin", "Klubový kroužek dnes ve 20:00 na OK0DEF 439.350 MHz" if cs
         else "Club net tonight at 20:00 on OK0DEF 439.350 MHz", 1500, 4),
        ("OK1WX-13", "BLN2WX", "group", "Výstraha: silný vítr až 70 km/h, dnes 14–22 h" if cs
         else "Alert: strong wind up to 70 km/h, today 14–22 h", 1800, 3),
        ("OK1KPL-10", "BLNA", "announcement", "Setkání radioamatérů Rokycany, sobota 9:00, sokolovna" if cs
         else "Hamfest in Rokycany, Saturday 9:00, Sokol hall", 7600, 6),
        ("OK1RST-1", "BLN3", "bulletin", "Převáděč OK0GH mimo provoz kvůli údržbě do neděle" if cs
         else "Repeater OK0GH off the air for maintenance until Sunday", 10800, 9),
    ]
    return {
        "msg_counter": 12,
        "messages": [{"direction": d, "from": f, "to": t, "text": x, "time": now - ago, "msg_no": str(i + 1),
                      "via": "radio", **({"km": 6.2, "bearing": 150} if d == "in" else {})}
                     for i, (d, f, t, x, ago) in enumerate(msgs)],
        "thursday": [{"time": now - ago, "from": f, "text": x, "kind": k, "via": "internet"} for f, x, k, ago in th],
        "thursday_joined": now - 2400, "thursday_cq": now - 2400,
        "ota": [{"time": now - ago, "from": f, "text": x, "kind": k, "via": "radio", **({"msg_no": "11"} if k == "out" else {}),
                 **({"note": "ota_beacon_sent"} if k == "note" else {})}
                for f, x, k, ago in [
                    ("OK1SIM-7", "CQ!", "out", 400),
                    ("OTA", "CQ! 1/1 3 OK1ABC-7 JO70fc 48 OK2XYZ-9 JN89ab 75 DL1ABC-9 JN69ux 102", "data", 390),
                    ("OK1SIM-7", "CHASE OK1ABC-7 " + ("zdravím z Plzně" if cs else "hello from Plzen"), "out", 300),
                    ("OTA", "Send a position report within 5 mins to chase OK1ABC-7", "in", 290),
                    ("OK1SIM-7", "", "note", 288),
                    ("OTA", "Now chasing OK1ABC-7 JO70fc. aprsota.org/OK1ABC/ops/3", "in", 240),
                    ("OTA", "OK1ABC-7: " + ("Ještěd, ruční stanice a prut" if cs else "hilltop, HT and a whip"), "in", 238),
                ]],
        "ota_state": {"chasing": "OK1ABC-7", "worked": {"DL1ABC": now - 1500}},
        "ota_seen": now - 260,  # the bot's two last answers came while away: a count in the menu
        "ota_log": [{"time": now - ago, "role": r, "station": c, "grid": g, "km": km, "text": x}
                    for ago, r, c, g, km, x in [
                        (90000, "chase", "OK2ABC-7", "JN99bm", 212.4, "73"),
                        (86000, "host", "DL2XYZ-9", "JO50aa", 268.0, "73 tnx"),
                        (85000, "host", "OK1DEF-7", "JO70ab", 64.2, "73"),
                        (1500, "chase", "DL1ABC-9", "JN69ux", 35.1, "tnx QSO 73")]],
        "ota_awards": [{"time": now - 90000, "name": "First QSO"}, {"time": now - 85000, "name": "First Op"}],
        "bulletins": {"heard": [
            {"from": f, "addressee": a, "kind": k, "line": a[3], "group": a[4:], "text": x, "time": now - ago,
             "last": now - ago + 60, "count": n, "via": "radio", "read": ago > 2000}
            for f, a, k, x, ago, n in bulletins],
            "mine": [{"addressee": "BLN4", "kind": "bulletin", "via": "both", "created": now - 2400,
                      "until": now - 2400 + 4 * 3600, "sent": 5, "next": now + 480, "last_sent": now - 720,
                      "text": "Packet BBS OK1SIM-1 na 144.875, přijímá zprávy" if cs
                      else "Packet BBS OK1SIM-1 on 144.875, takes messages"}]},
    }


def winlink_mail(root: Path, lang: str) -> None:
    """Winlink › the mailbox: a few received (one unread, one with a picture), one waiting, one sent."""
    sys.path.insert(0, str(ROOT / "src"))
    from aprs_kiss_core.wl2k import INBOX, OUTBOX, SENT, Attachment, Mailbox, Message  # noqa: PLC0415

    cs = lang == "cs"
    box = Mailbox(root, "OK1SIM")
    now = time.time()
    photo = (ASSETS / "icon.png").read_bytes() if (ASSETS / "icon.png").exists() else b"x" * 4000
    mail = [
        (INBOX, "OK1ABC", ["OK1SIM"], "Polní den – sraz v sobotu" if cs else "Field Day – meeting on Saturday",
         ("Ahoj Michale,\n\nv sobotu v 8:00 na Krkavci, stavíme dipól na 80 m a VARA HF stanici.\n"
          "Vezmi prosím IC-705 a baterku.\n\n73, Jirka" if cs else
          "Hi Michal,\n\nSaturday 8:00 on Krkavec, we put up the 80 m dipole and a VARA HF station.\n"
          "Please bring the IC-705 and a battery.\n\n73, George"), 1800, None),
        (INBOX, "SMTP:jana.novakova@example.com", ["OK1SIM"], "Fotka z výletu" if cs else "A photo from the trip",
         "Posílám slíbenou fotku. Jana" if cs else "Here is the photo I promised. Jane", 7200, ("trip.png", photo)),
        (INBOX, "SERVICE", ["OK1SIM"], "Winlink: welcome", "Welcome to Winlink! Your address is OK1SIM@winlink.org.",
         86400 * 3, None),
        (OUTBOX, "OK1SIM", ["SMTP:family@example.com"], "Jsme v cíli" if cs else "We have arrived",
         "Dorazili jsme v pořádku, ozvu se večer." if cs else "We arrived safely, I'll call tonight.", 300, None),
        (SENT, "OK1SIM", ["OK1ABC"], "Re: Polní den" if cs else "Re: Field Day",
         "Beru i anténu na 2 m." if cs else "I'll bring the 2 m antenna as well.", 1500, None),
    ]
    import datetime as dt  # noqa: PLC0415
    for folder, sender, to, subject, body, ago, file in mail:
        m = Message.new("OK1SIM", to, subject, body, files=[Attachment(*file)] if file else None)
        m.sender = sender
        m.date = dt.datetime.fromtimestamp(now - ago, dt.timezone.utc)
        box.add(folder, m)
        if folder == INBOX and ago > 3600:
            box.mark_read(m.mid)


class Browser:
    def __init__(self, size):
        self.w, self.h, self.scale = size

    async def __aenter__(self):
        self.dir = tempfile.mkdtemp(prefix="shots-chrome-")
        self.proc = subprocess.Popen(["google-chrome", "--headless=new", "--disable-gpu", f"--remote-debugging-port={CDP_PORT}",
                                      f"--user-data-dir={self.dir}", "--hide-scrollbars", f"--window-size={self.w},{self.h}",
                                      "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json"))
                break
            except OSError:
                await asyncio.sleep(0.1)
        url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
        self.ws = await websockets.connect(url, max_size=100_000_000)
        self.n = 0
        await self.call("Emulation.setDeviceMetricsOverride", width=self.w, height=self.h,
                        deviceScaleFactor=self.scale, mobile=self.w < 600)
        return self

    async def __aexit__(self, *exc):
        await self.ws.close()
        self.proc.terminate()
        self.proc.wait()
        shutil.rmtree(self.dir, ignore_errors=True)

    async def call(self, method, **params):
        self.n += 1
        my = self.n
        await self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == my:
                return msg.get("result", {})

    async def wait(self, seconds):
        await asyncio.sleep(seconds)

    async def click(self, x, y, pause=1.2):
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            # buttons: which are down (Flutter's web engine dropped a press without it: "the first click is lost")
            await self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left",
                            buttons=0 if kind == "mouseReleased" else 1, clickCount=1)
        await asyncio.sleep(pause)

    async def rclick(self, x, y, pause=1.2):
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="right", buttons=2, clickCount=1)
        await asyncio.sleep(pause)

    async def type(self, text, pause=0.6):
        await self.call("Input.insertText", text=text)
        await asyncio.sleep(pause)

    async def key(self, key="Enter", pause=1.0):
        code = {"Enter": 13, "Escape": 27, "Tab": 9}[key]
        for kind in ("keyDown", "keyUp"):
            await self.call("Input.dispatchKeyEvent", type=kind, key=key, code=key, windowsVirtualKeyCode=code,
                            nativeVirtualKeyCode=code, text="\r" if key == "Enter" and kind == "keyDown" else "")
        await asyncio.sleep(pause)

    async def scroll(self, x, y, dy, pause=1.0):
        await self.call("Input.dispatchMouseEvent", type="mouseWheel", x=x, y=y, deltaX=0, deltaY=dy)
        await asyncio.sleep(pause)

    async def shot(self, path: Path):
        data = await self.call("Page.captureScreenshot", format="png")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(data["data"]))
        print("  saved", path)


class Run:
    """The fake TNC and the app (web) with prepared settings, for one language, theme and screen."""

    def __init__(self, lang, theme, phone=False, tak=False, send_file=0, usb=False, unread=None, **conf):
        self.lang, self.theme, self.phone, self.tak, self.conf = lang, theme, phone, tak, conf
        self.usb, self.unread = usb, unread or {}
        self.send_file = send_file

    async def __aenter__(self):
        free(TNC_PORT)
        free(APP_PORT)
        self.data = Path(tempfile.mkdtemp(prefix="aprs-kiss-"))
        c = config(self.lang, self.theme, **self.conf)
        c.pop("_now")
        (self.data / "config.json").write_text(json.dumps(c))
        (self.data / "state.json").write_text(json.dumps(state(self.lang)))
        winlink_mail(self.data / "winlink", self.lang)
        # unread conversations, with how many messages each: the counts on the circles, filters and menu
        (self.data / "unread.json").write_text(json.dumps({"OK1ABC-9": 2, "OK1MNO-7": 1, "OK2XYZ-7": 1,
                                                           **self.unread}))
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
        self.tnc = subprocess.Popen([PY, str(ROOT / "tests" / "fake_tnc.py"), "--port", str(TNC_PORT), "--scene",
                                     "--interval", "6", "--message-every", "0", *(["--tak"] if self.tak else []),
                                     *(["--send-file", str(self.send_file)] if self.send_file else [])],
                                    env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        app_env = {**env, "APRS_KISS_DATA": str(self.data), "FLET_FORCE_WEB_SERVER": "true"}
        if self.phone:
            app_env["APRS_KISS_PHONE"] = "1"
        if self.usb:  # the phone's TNC choices: USB and Bluetooth too
            app_env["APRS_KISS_USB"] = "1"
        self.app = subprocess.Popen([PY, "-c", "import flet as ft; from aprs_kiss_app.app import main; "
                                     f"ft.run(main, port={APP_PORT}, view=ft.AppView.WEB_BROWSER, assets_dir={str(ROOT / 'src' / 'assets')!r})"],
                                    env=app_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{APP_PORT}/")
                break
            except OSError:
                await asyncio.sleep(0.2)
        self.browser = Browser(PHONE if self.phone else DESK)
        b = await self.browser.__aenter__()
        await b.call("Page.navigate", url=f"http://127.0.0.1:{APP_PORT}/")
        await b.wait(14)
        return b

    async def __aexit__(self, *exc):
        await self.browser.__aexit__(*exc)
        for p in (self.app, self.tnc):
            p.terminate()
            p.wait()
        shutil.rmtree(self.data, ignore_errors=True)


def out(name, lang, theme) -> Path:
    folder = ASSETS / "cs" if lang == "cs" else ASSETS
    return folder / f"{name}{'-light' if theme == 'light' else ''}.png"


# ─── what to photograph (desktop 1300×820) ────────────────────────────────

# the rail has a gap above each section (packet radio, settings)
RAIL = {"map": 52, "messages": 116, "stations": 181, "more": 246, "terminal": 344,
        "chat": 409, "mesnet": 474, "files": 539, "winlink": 604, "monitor": 669, "bbs": 734, "tak": 799}
MORE_TOP, MORE_STEP = 331, 48  # the More menu's first line and the step between lines
MORE_ITEM = {"bulletins": 0, "thursday": 1, "ota": 2, "hearing": 3, "network": 4, "objects": 5}  # the rail's More menu, in its order


async def open_more(b, key: str) -> None:
    """A screen or dialog under More: the rail's menu, then its line."""
    await b.click(52, RAIL["more"], 2)
    await b.click(150, MORE_TOP + MORE_ITEM[key] * MORE_STEP, 2)  # under the APRS and PACKET RADIO headings
# the map's menu and the new object's dialog (desktop)
OBJECT_ITEM = (545, 668)
OBJECT_MHZ = (470, 245)
OBJECT_TONE = (625, 245)
OBJECT_OFFSET = (765, 245)
OBJECT_COMMENT = (650, 303)
OBJECT_SEND = (852, 756)
OBJECT_AREA = (400, 555)  # the dialog's Area object switch
SETTINGS_PIN = 775  # Settings, pinned under the rail
SECTION = {"tnc": 152, "station": 214, "privacy": 279, "gps": 343, "tracker": 407, "digi": 471, "aprsis": 535,
           "telemetry": 600, "vara": 664, "tak": 728, "bbs": 792, "maps": 856}


ERASE_AT = (256, 675)  # where the Erase button is after the search (x, y)
SEARCH_Y = 90  # the search box above the blocks (its whole width)


async def open_settings(b) -> None:
    """Settings: pinned under the rail, always in sight."""
    await b.click(52, SETTINGS_PIN, 2)


async def desktop(lang, theme, only):
    want = lambda name: not only or name in only  # noqa: E731
    cs = lang == "cs"
    async with Run(lang, theme, bbs_sentence_ok=False) as b:
        await b.wait(4)
        if want("map"):
            await b.shot(out("map", lang, theme))
        if want("map-filter") or want("map-repeaters"):
            await b.click(354, 80)
            await b.click(460, 188, 1.5)  # moving only: ticked, the menu stays open
            if want("map-filter"):
                await b.shot(out("map-filter", lang, theme))
            await b.click(460, 188, 1)  # moving off again
            await b.click(460, 236, 4)  # repeaters only
            await b.key("Escape", 2)
            if want("map-repeaters"):
                await b.shot(out("map-repeaters", lang, theme))
            await b.click(354, 80)
            await b.click(460, 566, 3)  # show all (under the objects box and the distances)
            await b.key("Escape", 2)
        if want("map-source") or want("map-offline"):
            await b.click(450, 80)
            await b.click(520, 210, 3)  # the basic offline map: chosen, the menu stays open over it
            if want("map-source"):
                await b.shot(out("map-source", lang, theme))
            await b.key("Escape", 2)
            if want("map-offline"):
                await b.shot(out("map-offline", lang, theme))
            await b.click(450, 80)
            await b.click(520, 36, 2)  # online again
            await b.key("Escape", 2)
        if want("legend"):
            await b.click(450, 80, 2)
            await b.scroll(560, 600, 1200, 2)  # the menu is longer than the screen: its end
            await b.click(490, 731, 3)  # Legend, the last but one in the map's menu
            await b.shot(out("legend", lang, theme))
            await b.key("Escape", 2)
        if want("tracker-menu"):
            await b.click(1104, 26, 2)
            await b.shot(out("tracker-menu", lang, theme))
            await b.key("Escape", 2)
        await b.click(1160, 26, 5)  # transmit on: TX in the top bar (the message bar goes away)
        if want("object-menu") or want("object-new") or want("object-area") or want("object-map") or want("objects") or want("object-calendar"):
            await b.rclick(760, 520, 2)  # the map's menu: Place an APRS object here
            if want("object-menu"):
                await b.shot(out("object-menu", lang, theme))
            if want("object-new") or want("object-area") or want("object-map") or want("objects") or want("object-calendar"):
                await b.click(*OBJECT_ITEM, 2)
                await b.type("OK0XYZ", 1)
                await b.click(*OBJECT_MHZ, 1)
                await b.type("145.6", 0.5)
                await b.click(*OBJECT_TONE, 1)
                await b.type("88.5", 0.5)
                await b.click(*OBJECT_OFFSET, 1)
                await b.type("-600", 0.5)
                await b.click(*OBJECT_COMMENT, 1)
                await b.type("Plzeň-Krkavec" if cs else "Pilsen repeater", 1.5)
                if want("object-calendar"):
                    await b.click(580, 440, 2.5)  # Send from: the calendar over the dialog
                    await b.shot(out("object-calendar", lang, theme))
                    await b.click(585, 478, 1)  # the 29th
                    await b.click(861, 556, 2)  # OK: the day goes into the field
                if want("object-new"):
                    await b.shot(out("object-new", lang, theme))
                if want("object-area"):  # an area object: its shape, colour and size, and how others will see it
                    await b.click(*OBJECT_AREA, 2)
                    await b.scroll(650, 500, 400, 2)
                    await b.shot(out("object-area", lang, theme))
                    await b.scroll(650, 500, -400, 1)
                    await b.click(*OBJECT_AREA, 2)
                await b.click(*OBJECT_SEND, 3)
                if want("object-map"):
                    await b.shot(out("object-map", lang, theme))
                if want("objects"):
                    await b.click(416, 80, 2)  # the map bar's button: our objects, each with its switch
                    await b.shot(out("objects", lang, theme))
                    await b.key("Escape", 2)
        if want("messages"):
            await b.click(52, RAIL["messages"], 2)
            await b.click(250, 192, 2)  # OK1ABC-9: the newest, with a position in its message
            await b.shot(out("messages", lang, theme))
        if want("messages-unread"):
            await b.click(52, RAIL["messages"], 2)
            await b.click(240, 132, 2)  # Unread: only the conversations with unread messages, their counts
            await b.shot(out("messages-unread", lang, theme))
            await b.click(150, 132, 2)  # All again
        if want("bulletins") or want("bulletin-new"):
            await open_more(b, "bulletins")
            if want("bulletins"):
                await b.shot(out("bulletins", lang, theme))
            if want("bulletin-new"):
                await b.click(1080, 88, 2)  # New bulletin (in the header)
                await b.type("Dnes 19:00 test APRS & Packet na 144.800, hlaste se" if cs
                             else "Tonight 19:00 APRS & Packet test on 144.800, check in", 1.5)
                await b.shot(out("bulletin-new", lang, theme))
                await b.key("Escape", 2)
        if want("thursday"):
            await open_more(b, "thursday")
            await b.shot(out("thursday", lang, theme))
        if want("ota"):
            await open_more(b, "ota")
            await b.shot(out("ota", lang, theme))
        if want("stations") or want("station"):
            await b.click(52, RAIL["stations"], 2)
            if want("stations"):
                await b.shot(out("stations", lang, theme))
            if want("station"):
                await b.click(400, 140, 2.5)  # the first station's details: map, message, QRZ.com
                await b.shot(out("station", lang, theme))
                await b.key("Escape", 2)
        if want("terminal"):
            await b.click(52, RAIL["terminal"], 2)
            await b.click(200, 141)
            await b.type("OK0BBS")
            await b.click(478, 88, 6)  # connect
            await b.click(300, 741)
            await b.type("L")
            await b.key("Enter", 4)
            await b.shot(out("terminal", lang, theme))
        if want("chat"):
            await b.click(52, RAIL["chat"], 2)
            await b.click(500, 730)
            await b.type("Ahoj, je dnes večer někdo na packetu?" if cs else "Hello, anyone on packet tonight?")
            await b.key("Enter", 5)
            await b.shot(out("chat", lang, theme))
        if want("hearing"):  # who hears us: our position, repeated by the simulated digipeaters
            await open_more(b, "hearing")  # Menu › More › Who hears me
            await b.shot(out("hearing", lang, theme))
            await b.key("Escape", 2)
        if want("monitor"):
            await b.click(52, RAIL["monitor"], 2)
            await b.shot(out("monitor", lang, theme))
        if want("winlink") or want("winlink-message"):
            await b.click(52, RAIL["winlink"], 2)
            if want("winlink"):
                await b.shot(out("winlink", lang, theme))
            if want("winlink-message"):
                await b.click(500, 250, 3)  # the newest, unread
                await b.shot(out("winlink-message", lang, theme))
                await b.key("Escape", 2)
        if want("settings-tnc-timing"):  # TX delay, persistence, slot time and T2: found by the settings' search
            await open_settings(b)
            await b.click(680, 90, 1)
            await b.type("T2", 2)
            await b.shot(out("settings-tnc-timing", lang, theme))
            await b.click(680, 90, 1)
            await b.key("Escape", 1)
        if want("settings-data2g"):  # TCP: the Data2G button by the address; the VARA · Data2G section
            await open_settings(b)
            await b.click(700, SECTION["tnc"], 2)
            await b.shot(out("settings-data2g", lang, theme))
            await b.click(700, SECTION["tnc"], 2)
            await b.click(700, SECTION["vara"], 2)
            await b.shot(out("settings-data2g-vara", lang, theme))
            await b.click(700, SECTION["vara"], 2)
        if (want("settings") or want("settings-tracker") or want("settings-more") or want("settings-privacy")
                or want("settings-telemetry")):
            await open_settings(b)
            if want("settings"):
                await b.click(700, SECTION["station"], 2)
                await b.shot(out("settings", lang, theme))
                await b.click(700, SECTION["station"], 2)
            if want("settings-privacy"):
                await b.click(700, SECTION["privacy"], 2)
                await b.shot(out("settings-privacy", lang, theme))
                await b.click(700, SECTION["privacy"], 2)
            if want("settings-telemetry"):
                await b.click(700, SECTION["telemetry"], 2)
                await b.shot(out("settings-telemetry", lang, theme))
                await b.click(700, SECTION["telemetry"], 2)
            if want("settings-tracker"):
                await b.click(700, SECTION["tracker"], 2)
                await b.shot(out("settings-tracker", lang, theme))
                await b.click(700, SECTION["tracker"], 2)
            if want("settings-more"):
                await b.scroll(700, 500, 100, 2)  # the background section, below the screen's edge, comes up
                await b.click(700, SECTION["maps"] + 64 - 100, 2)
                await b.scroll(700, 500, 900, 2)
                await b.click(700, 614, 2)  # sounds, now on screen
                await b.shot(out("settings-more", lang, theme))
        if want("more-menu"):  # the rail's More: Bulletins, APRS Thursday, who hears me, our objects
            await b.click(52, RAIL["more"], 2)
            await b.shot(out("more-menu", lang, theme))
            await b.key("Escape", 1)
        if want("help"):  # the help from Settings (its ?): chapters on the left, one on the right
            await open_settings(b)
            await b.click(1268, SEARCH_Y, 3)
            await b.shot(out("help", lang, theme))
            await b.key("Escape", 1)
        if want("help-section"):  # the ? after a block's title: the help at that block's chapter (Station)
            await open_settings(b)
            await b.click(260, SECTION["station"], 3)
            await b.shot(out("help-section", lang, theme))
            await b.key("Escape", 1)
        if want("settings-search"):  # a word found in a block: only those blocks, opened
            await open_settings(b)
            await b.click(700, SEARCH_Y, 1)
            await b.type("heslo" if cs else "password", 2)
            await b.shot(out("settings-search", lang, theme))
        if want("settings-erase"):  # Backup › Erase everything: the warning, a word to type
            await open_settings(b)
            await b.click(700, SEARCH_Y, 1)
            await b.type("smazat" if cs else "erase", 2)
            await b.scroll(700, 500, 1200)
            await b.shot(out("settings-erase-find", lang, theme))
            if ERASE_AT:
                await b.click(*ERASE_AT, 2)
                await b.shot(out("settings-erase", lang, theme))
                if os.environ.get("SHOTS_ERASE"):  # the data is a temporary folder: erase it for real
                    await b.type("smazat" if cs else "erase", 1)
                    await b.shot(out("settings-erase-typed", lang, theme))
                    await b.key("Enter", 8)
                    await b.shot(out("settings-erase-after", lang, theme))
        if want("bbs-confirm"):
            await b.click(52, RAIL["bbs"], 2)
            await b.click(190, 96, 2)
            await b.shot(out("bbs-confirm", lang, theme))
    if want("settings-tnc"):
        # the TNC block: the link's state with Save and connect / Disconnect, the radio's frequency (Tune enabled)
        async with Run(lang, theme) as b:
            await b.wait(3)
            await open_settings(b)
            await b.click(700, SECTION["tnc"], 2)
            await b.shot(out("settings-tnc", lang, theme))
    if want("bbs"):
        async with Run(lang, theme, bbs_enabled=True) as b:
            await b.click(52, RAIL["bbs"], 3)
            await b.shot(out("bbs", lang, theme))
    if want("files") or want("files-offer"):
        async with Run(lang, theme, send_file=20, files_accept=True) as b:
            await b.wait(6)  # the incoming link keeps the app busy at first
            await b.click(52, RAIL["files"], 3)  # the first click of a run is lost …
            await b.click(52, RAIL["files"], 3)  # … so Files again
            await b.click(1160, 26, 3)  # transmit on (TX in the top bar): the link needs our acknowledgements
            await b.wait(12)  # OK1XYZ connects and offers a picture
            if want("files-offer"):
                await b.shot(out("files-offer", lang, theme))
            await b.click(777, 457, 25)  # accept, and let a part of it come in
            if want("files"):
                await b.shot(out("files", lang, theme))
    for name, retro in (("map-aprsdos", True), ("map-aprsdos-light", False)):
        if want(name):  # an APRSdos map of the area (made from the bundled map), as APRSdos drew it or over the map
            sys.path.insert(0, str(ROOT / "tools"))
            import aprsdos_sample  # noqa: PLC0415

            folder = Path(tempfile.mkdtemp(prefix="aprsdos-"))
            (folder / "PILSEN.MAP").write_text(aprsdos_sample.make(49.3, 12.6, 50.1, 14.1), encoding="cp437",
                                               errors="replace")
            async with Run(lang, theme, map_offline=True, map_imported=True, map_dos_retro=retro,
                           map_files=str(folder / "PILSEN.MAP")) as b:
                await b.wait(12)
                await b.shot(out(name, lang, theme))
            shutil.rmtree(folder, ignore_errors=True)
    if want("map-radar"):  # the weather radar over Central Europe (live: whatever rain there is now)
        async with Run(lang, theme, map_radar=True) as b:
            await b.wait(4)
            for _ in range(4):
                await b.click(1274, 746, 1.2)  # zoom out: Czechia and the neighbours
            await b.wait(15)  # the radar picture and its tiles
            await b.shot(out("map-radar", lang, theme))
    if want("tak"):
        async with Run(lang, theme, tak=True, tak_enabled=True) as b:
            await b.wait(25)  # the team reports in
            await b.click(52, RAIL["map"], 4)  # TAK mode: TAK is the first in the rail
            await b.shot(out("tak", lang, theme))
    if want("map-lastheard"):  # the last heard box in the map's corner, as a Kenwood shows it
        async with Run(lang, theme, last_heard_box="rf") as b:
            await b.wait(14)  # a few stations heard by radio
            await b.shot(out("map-lastheard", lang, theme))
    if want("phone-lastheard"):
        async with Run(lang, theme, phone=True, last_heard_box="rf") as b:
            await b.wait(14)
            await b.shot(out("phone-lastheard", lang, theme))
    if want("kiss"):  # only the network KISS TNC server: a program connected, heard frames in, its frames out
        from aprs_kiss_core.ax25 import Address, Frame, kiss_frame  # noqa: PLC0415

        async with Run(lang, theme, kiss_server="full", kiss_server_port=KISS_PORT) as b:
            await b.click(1160, 26, 3)  # transmit on: the program's frames go out
            reader, writer = await asyncio.open_connection("127.0.0.1", KISS_PORT)
            for i, text in enumerate((b"!4945.20N/01322.60E-Xastir on the Pi's TNC", b":N1CALL   :hello from YAAC{1",
                                      b">Network KISS TNC test")):
                frame = Frame(Address.parse("APRS"), Address.parse("OK1SIM-2"), [Address.parse("WIDE1-1")], text)
                writer.write(kiss_frame(frame.encode()))
                await writer.drain()
                await b.wait(5)
            await b.wait(10)  # more heard from the simulated stations
            await b.shot(out("kiss", lang, theme))
            writer.close()

    # ─── new in 2.0 ─────
    if want("wizard"):  # the first-start assistant: no callsign yet; the callsign typed, on to where the station is
        async with Run(lang, theme, callsign="") as b:
            await b.wait(3)
            await b.type("OK1SIM-7", 1)
            await b.key("Enter", 3)
            await b.shot(out("wizard", lang, theme))
    if want("map-search"):  # the map's magnifier: only the matching stations, all of them in view
        async with Run(lang, theme) as b:
            await b.wait(4)
            await b.click(222, 80, 2)
            await b.click(222, 80, 2)  # the first click of a run is lost
            await b.click(250, 125, 1)
            await b.type("OK1W", 4)
            await b.shot(out("map-search", lang, theme))
    if want("backup"):  # Settings › Backup and restore, found by the settings search
        async with Run(lang, theme) as b:
            await b.wait(3)
            await open_settings(b)
            await open_settings(b)
            await b.click(700, SEARCH_Y, 1)
            await b.type("záloh" if cs else "backup", 3)
            await b.shot(out("backup", lang, theme))
    if want("bbs-tabs"):  # the BBS screen's Settings tab: bbs.toml as a form
        async with Run(lang, theme, bbs_enabled=True) as b:
            await b.click(52, RAIL["bbs"], 2)
            await b.click(52, RAIL["bbs"], 3)
            await b.click(300, 256, 3)
            await b.shot(out("bbs-tabs", lang, theme))


SCHEME_NAMES = ("sage", "slate", "sand", "classic")


async def schemes(lang) -> None:
    """One picture of the four colour schemes, dark above and light below (Messages with a conversation)."""
    from PIL import Image  # noqa: PLC0415

    tmp = Path(tempfile.mkdtemp(prefix="schemes-"))
    shots = []
    for theme in ("dark", "light"):
        for scheme in SCHEME_NAMES:
            async with Run(lang, theme, color_scheme=scheme) as b:
                await b.click(52, RAIL["messages"], 2)
                await b.click(52, RAIL["messages"], 2)
                await b.click(250, 192, 2)
                path = tmp / f"{theme}-{scheme}.png"
                await b.shot(path)
                shots.append(path)
    w, h = 650, 410
    sheet = Image.new("RGB", (4 * w + 3 * 8, 2 * h + 8), "white")
    for i, path in enumerate(shots):
        sheet.paste(Image.open(path).convert("RGB").resize((w, h)), ((i % 4) * (w + 8), (i // 4) * (h + 8)))
    target = (ASSETS / "cs" if lang == "cs" else ASSETS) / "schemes.png"
    sheet.save(target, optimize=True)
    print("  saved", target)
    shutil.rmtree(tmp, ignore_errors=True)


# ─── the phone (412×870 css px) ────────────────────────────────────────────

# the menu has headings (APRS, Packet radio) and a line above the settings
DRAWER = {"messages": 186, "stations": 234, "more": 282, "bulletins": 330, "terminal": 370, "chat": 418,
          "mesnet": 466, "files": 514, "winlink": 562, "monitor": 610, "tak": 658, "settings": 720, "help": 768}
MORE_OPEN = 5 * 48  # More opened (it stays open while a screen under it is chosen): the rows below move down


async def phone(lang, theme, only):
    want = lambda name: not only or name in only  # noqa: E731
    if any(want(n) for n in ("phone-map", "phone-menu", "phone-filter", "phone-profiles", "phone-settings",
                             "phone-messages", "phone-bulletins", "phone-help", "phone-more", "phone-ota", "phone-ota-ops", "phone-ota-log")):
        profiles = json.dumps([{"ssid": 7, "symbol": "/["}, {"ssid": 9, "symbol": "/>"}, {"ssid": 0, "symbol": "/-"}])
        async with Run(lang, theme, phone=True, profiles=profiles, symbol="/[") as b:
            await b.wait(4)
            if want("phone-map"):
                await b.shot(out("phone-map", lang, theme))
            if want("phone-filter"):
                await b.click(242, 76, 1)
                await b.click(200, 130, 2)  # weather stations only: the box ticked, the menu open
                await b.shot(out("phone-filter", lang, theme))
                await b.key("Escape", 2)
            if want("phone-profiles"):
                await b.click(80, 32, 2)
                await b.shot(out("phone-profiles", lang, theme))
                await b.key("Escape", 2)
            if want("phone-menu"):
                await b.click(24, 32, 2)
                await b.shot(out("phone-menu", lang, theme))
                await b.key("Escape", 2)
            if want("phone-more"):  # More opened in the phone's menu
                await b.click(24, 32, 2)
                await b.click(100, DRAWER["more"], 2)
                await b.shot(out("phone-more", lang, theme))
                await b.click(100, DRAWER["more"], 1)  # closed again
                await b.key("Escape", 2)
            if want("phone-help"):  # the help from the menu: a chapter list above the text
                await b.click(24, 32, 2)
                await b.click(100, DRAWER["help"], 3)
                await b.shot(out("phone-help", lang, theme))
                await b.key("Escape", 2)
            if want("phone-messages"):
                await b.click(24, 32, 2)
                await b.click(100, DRAWER["messages"], 3)
                await b.shot(out("phone-messages", lang, theme))
            if want("phone-ota") or want("phone-ota-ops") or want("phone-ota-log"):  # More › APRS OTA (the third line under More)
                await b.click(24, 32, 2)
                await b.click(100, DRAWER["more"], 2)
                await b.click(100, DRAWER["more"] + 3 * 48, 3)
                await b.shot(out("phone-ota", lang, theme))
                if want("phone-ota-log"):  # the log (the book up in the header)
                    await b.click(334, 74, 3)
                    await b.shot(out("phone-ota-log", lang, theme))
                    await b.key("Escape", 2)
                if want("phone-ota-ops"):  # Who is on the air: the window
                    await b.click(240, 122, 3)
                    await b.shot(out("phone-ota-ops", lang, theme))
                    await b.key("Escape", 2)
            if want("phone-bulletins"):
                await b.click(24, 32, 2)  # More is still open after APRS OTA: Bulletins right under it
                await b.click(100, DRAWER["bulletins"], 3)
                await b.shot(out("phone-bulletins", lang, theme))
    if want("phone-settings"):  # a run of its own: the menu as it opens, More closed
        async with Run(lang, theme, phone=True) as b:
            await b.click(24, 32, 2)  # the first click of a run is lost …
            await b.click(24, 32, 2)  # … so the menu again (if it is open already, its header takes it)
            await b.click(100, DRAWER["settings"], 3)
            await b.click(200, 382, 3)  # the tracker section (under the search box)
            await b.shot(out("phone-settings", lang, theme))
    if want("phone-tnc"):
        # every way to a TNC on a phone: TCP/IP, USB (serial), Bluetooth and Bluetooth LE
        async with Run(lang, theme, phone=True, usb=True, connection="ble") as b:
            await b.click(24, 32, 2)  # the first click of a run is lost …
            await b.click(24, 32, 2)  # … so the menu again
            await b.click(100, DRAWER["settings"], 3)
            await b.click(300, 126, 3)  # the TNC section (under the search box; its ? opens the help)
            await b.click(150, 314, 2)  # the connection list, open (under the state and its buttons)
            await b.shot(out("phone-tnc", lang, theme))
    if want("phone-tak") or want("phone-tak-chat"):
        async with Run(lang, theme, phone=True, tak=True, tak_enabled=True) as b:
            await b.wait(25)
            if want("phone-tak"):
                await b.shot(out("phone-tak", lang, theme))
            if want("phone-tak-chat"):
                await b.click(73, 68, 3)  # the GeoChat tab
                await b.call("Input.dispatchMouseEvent", type="mouseMoved", x=200, y=820)  # no tooltip
                await b.wait(2)
                await b.shot(out("phone-tak-chat", lang, theme))


async def phone_new(lang, theme, only):
    """New in 2.0 on the phone: the assistant, the map search, APRS Thursday with the one message field."""
    want = lambda name: not only or name in only  # noqa: E731
    if want("phone-wizard"):
        async with Run(lang, theme, phone=True, callsign="") as b:
            await b.wait(3)
            await b.type("OK1SIM-7", 1)
            await b.key("Enter", 3)
            await b.shot(out("phone-wizard", lang, theme))
    if want("phone-search"):
        async with Run(lang, theme, phone=True) as b:
            await b.wait(4)
            await b.click(110, 76, 2)
            await b.click(110, 76, 2)  # the first click of a run is lost
            await b.click(150, 126, 1)
            await b.type("OK1", 4)
            await b.shot(out("phone-search", lang, theme))
    if want("phone-thursday"):
        async with Run(lang, theme, phone=True) as b:
            await b.wait(3)
            await b.click(24, 32, 2)
            await b.click(24, 32, 2)
            await b.click(100, DRAWER["more"], 2)
            await b.click(100, DRAWER["more"] + 2 * 48, 3)
            await b.shot(out("phone-thursday", lang, theme))


async def main(only):
    langs = os.environ.get("SHOTS_LANG", "cs,en").split(",")  # e.g. SHOTS_LANG=cs SHOTS_THEME=dark: only those
    themes = os.environ.get("SHOTS_THEME", "dark,light").split(",")
    for lang in langs:
        for theme in themes:
            print(lang, theme)
            await desktop(lang, theme, only)
            await phone(lang, theme, only)
            await phone_new(lang, theme, only)
        if not only or "schemes" in only:
            await schemes(lang)


if __name__ == "__main__":
    asyncio.run(main(set(sys.argv[1:])))
