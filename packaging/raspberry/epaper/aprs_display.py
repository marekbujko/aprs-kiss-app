#!/usr/bin/env python3
"""APRS & Packet status on a Waveshare 3.7" e-Paper HAT (480x280).

Reads the app's local REST API (Settings › API for other programs › Allow the API) and shows the callsign, TNC / APRS-IS / TX
lamps, the counters, the last stations heard on the radio and – over everything – a station sending
Mic-E EMERGENCY until someone acknowledges it in the app, or a box when the TNC is unplugged or silent. With only the
network KISS TNC server running: KISS TNC SERVER, its address, the programs connected and the last frames.

Quick black-and-white refresh without flashing; a full refresh now and then clears the ghosting.

    python3 aprs_display.py                 # daemon (the systemd service runs this)
    python3 aprs_display.py --once [--full] # draw once and exit
    python3 aprs_display.py --png out.png   # render to a PNG, no display needed

Optional environment: EPAPER_LANG=cs|en (when no language is chosen in the app's settings), EPAPER_HA_URL + EPAPER_HA_ENTITY (+ token in ~/.config/ha-token)
for an outdoor temperature from Home Assistant, APRS_KISS_CONFIG for a non-default config.json path.
"""
import json, os, socket, sys, urllib.request
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 480, 280
BLACK, WHITE = 0, 255
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
APP_CONFIG = os.environ.get("APRS_KISS_CONFIG") or os.path.expanduser("~/.local/share/aprs-kiss/config.json")
HA_URL = os.environ.get("EPAPER_HA_URL", "").rstrip("/")
HA_ENTITY = os.environ.get("EPAPER_HA_ENTITY", "")
HA_TOKEN = os.path.expanduser("~/.config/ha-token")
STATE_FILE = os.path.expanduser("~/.cache/epaper-status")
PREV_FILE = os.path.expanduser("~/.cache/epaper-status.prev")
SILENT = 15 * 60  # TNC connected but nothing for this long: probably not a TNC, or the radio is off
POLL = 5  # how often to ask the app (a TNC change redraws at once)
REDRAW = 120  # otherwise redraw every 2 minutes
MIN_GAP = 20  # a new packet redraws, but at most once in 20 s
FULL_EVERY = 30  # a full (flashing) refresh once in 30 redraws = hourly at 2 minutes

TEXT = {
    "en": {
        "api_off": "Local API in the app is off", "no_conf": "the app is not set up",
        "no_answer": "the app does not answer", "tnc_off": "TNC not connected",
        "tnc_off2": "check the USB cable and the TNC", "silent": "TNC sends no data",
        "silent_since": "nothing since connecting ({m} min)", "silent_last": "last frame {m} min ago",
        "outdoor": "outdoor {t} °C", "heard": "last heard on the radio", "none": "nothing yet",
        "cells": ("heard", "decoded", "digi", "sent", "iGate", "stations"),
        "sos_ago": "{m} min ago · acknowledge in the app", "no_net": "no network",
        "days": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
        "date": "{wd} {y}-{mo:02d}-{d:02d}", "comma": False,
        "kiss_cells": ("RX", "TX", "dropped", "programs"), "kiss_clients": "programs connected",
        "kiss_none": "no program connected", "kiss_frames": "last frames", "kiss_no_frames": "no frames yet",
        "kiss_error": "the server did not start",
    },
    "cs": {
        "api_off": "API v aplikaci je vypnuté", "no_conf": "aplikace není nastavená",
        "no_answer": "aplikace neodpovídá", "tnc_off": "TNC nepřipojeno",
        "tnc_off2": "zkontroluj USB kabel a TNC", "silent": "TNC neposílá data",
        "silent_since": "od připojení ({m} min) nic nepřišlo", "silent_last": "poslední rámec před {m} min",
        "outdoor": "aktuálně venku {t} °C", "heard": "naposledy slyšené z rádia", "none": "zatím nic",
        "cells": ("přijato", "dekód.", "opak.", "odesl.", "iGate", "stanic"),
        "sos_ago": "před {m} min · potvrď v aplikaci", "no_net": "bez sítě",
        "days": ("pondělí", "úterý", "středa", "čtvrtek", "pátek", "sobota", "neděle"),
        "date": "{wd} {d}. {mo}. {y}", "comma": True,
        "kiss_cells": ("přijato", "odesláno", "zahozeno", "programů"), "kiss_clients": "připojené programy",
        "kiss_none": "žádný program není připojený", "kiss_frames": "poslední rámce", "kiss_no_frames": "zatím žádné rámce",
        "kiss_error": "server se nespustil",
    },
}


def lang():
    """The language chosen in the app (Settings › App, read each time: a change shows on the next redraw); with
    none chosen there ("from the system" – in the web UI that is the browser's), EPAPER_LANG, then the system's.
    English for a language the display does not have."""
    code = ""
    try:
        with open(APP_CONFIG, encoding="utf-8") as fh:
            code = json.load(fh).get("language") or ""
    except (OSError, ValueError, AttributeError):
        pass
    code = (code or os.environ.get("EPAPER_LANG") or os.environ.get("LANG") or "en")[:2].lower()
    return TEXT.get(code, TEXT["en"])


T = lang()


def font(path, size): return ImageFont.truetype(path, size)


def get_json(url, token, timeout=5):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def app_status():
    try:
        conf = json.load(open(APP_CONFIG))
        if not (conf.get("api_enabled") and conf.get("api_key")):
            return None, T["api_off"]
        port = int(conf.get("api_port") or 8765)
        base, key = f"http://127.0.0.1:{port}/api/v1", conf["api_key"]
        st = get_json(f"{base}/status", key)
        # last heard on the radio: from received frames (own calls too, which network analysis leaves out),
        # filled in with older ones from the station list (after an app restart the frame list is empty)
        heard = {}
        try:
            packets = get_json(f"{base}/packets?after=0", key)["packets"]
            st["frames"] = packets[-10:]  # the KISS TNC server's screen
            for pk in packets:
                if not pk["out"] and ">" in pk["tnc2"]:
                    heard[pk["tnc2"].split(">", 1)[0]] = pk["time"][:19]
        except Exception:
            pass
        try:
            for x in get_json(f"{base}/stations?seconds=86400", key):
                if x.get("last_rf") and x["call"] not in heard:
                    heard[x["call"]] = x["last_rf"][:19]
        except Exception:
            pass
        st["heard_rf"] = [{"call": c, "last_rf": t} for c, t in sorted(heard.items(), key=lambda i: i[1],
                                                                        reverse=True)]
        return st, None
    except FileNotFoundError:
        return None, T["no_conf"]
    except Exception:
        return None, T["no_answer"]


def outdoor_temp():
    if not (HA_URL and HA_ENTITY):
        return None
    try:
        return float(get_json(f"{HA_URL}/api/states/{HA_ENTITY}", open(HA_TOKEN).read().strip())["state"])
    except Exception:
        return None


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return T["no_net"]


def tnc_problem(st):
    """None when the TNC is fine, else (title, detail) for the box."""
    if st is None:
        return None
    if not st.get("tnc_connected"):
        return T["tnc_off"], T["tnc_off2"]
    last, since = st.get("tnc_last_frame"), st.get("tnc_connected_for") or 0
    if last is None and since >= SILENT:
        return T["silent"], T["silent_since"].format(m=since // 60)
    if last is not None and last >= SILENT:
        return T["silent"], T["silent_last"].format(m=last // 60)
    return None


def lamp(d, x, y, label, on):
    r = 6
    if on: d.ellipse((x, y + 3, x + 2 * r, y + 3 + 2 * r), fill=BLACK)
    else: d.ellipse((x, y + 3, x + 2 * r, y + 3 + 2 * r), outline=BLACK, width=2)
    d.text((x + 2 * r + 5, y), label, font=font(BOLD, 15), fill=BLACK)


def fit(d, text, fnt, width):
    """The text cut to the width (an ellipsis at the end)."""
    if d.textlength(text, font=fnt) <= width:
        return text
    while text and d.textlength(text + "…", font=fnt) > width:
        text = text[:-1]
    return text + "…"


def compact(value):
    """A count too long for its cell, shorter: 123456 → 123k, 1234567 → 1.2M."""
    if value >= 10_000_000:
        return f"{value // 1_000_000}M"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    return f"{value // 1000}k"


def number(d, value, cx, y, width, size, smallest=14):
    """A counter centred in its cell: the font shrinks until the number fits the cell's width (17797 at 20 pt
    instead of running over the frame), and a number too long even then is shortened (1.2M)."""
    if value is None:
        d.text((cx, y), "–", font=font(BOLD, size), fill=BLACK, anchor="ma")
        return
    text, s = str(value), size
    while s > smallest and d.textlength(text, font=font(BOLD, s)) > width:
        s -= 1
    if d.textlength(text, font=font(BOLD, s)) > width and isinstance(value, int):
        text, s = compact(value), size
        while s > smallest and d.textlength(text, font=font(BOLD, s)) > width:
            s -= 1
    d.text((cx, y + (size - s) * 2 // 3), text, font=font(BOLD, s), fill=BLACK, anchor="ma")


def render_kiss(d, st, now, ip):
    """Only the network KISS TNC server runs (Settings › TNC): its address, the programs connected, the counters
    and the last frames – the app itself does nothing else then."""
    ks = st.get("kiss_server") or {}
    d.rectangle((0, 0, W, 34), fill=BLACK)
    d.text((8, 3), "KISS TNC SERVER", font=font(BOLD, 24), fill=WHITE)
    d.text((W - 8, 3), now.strftime("%H:%M"), font=font(BOLD, 24), fill=WHITE, anchor="ra")
    y = 38
    lamp(d, 10, y, "TNC", st.get("tnc_connected"))
    lamp(d, 80, y, "TX", st.get("transmit"))
    addr = f"{ip or local_ip()}:{ks.get('port', 8001)}"
    if ks.get("error"):
        addr = f"{T['kiss_error']}: {ks['error']}"
    d.text((W - 8, y - 2), fit(d, addr, font(BOLD, 18), W - 150), font=font(BOLD, 18), fill=BLACK, anchor="ra")
    clients = ks.get("clients") or []
    c = st.get("counters") or {}
    values = (c.get("decoded"), c.get("sent"), sum(x.get("dropped", 0) for x in clients), len(clients))
    cw, top, ch = W // 4, 58, 34
    for i, (label, value) in enumerate(zip(T["kiss_cells"], values)):
        x = i * cw
        d.rectangle((x + 2, top, x + cw - 2, top + ch), outline=BLACK, width=2)
        d.text((x + cw // 2, top + 2), label, font=font(FONT, 12), fill=BLACK, anchor="ma")
        number(d, value, x + cw // 2, top + 14, cw - 12, 17, smallest=12)
    y = top + ch + 2
    names = ", ".join(c["peer"].rsplit(":", 1)[0] for c in clients[:4]) + (f" +{len(clients) - 4}" if len(clients) > 4 else "")
    d.text((8, y), fit(d, f"{T['kiss_clients']}: {names}" if clients else T["kiss_none"], font(BOLD, 14), W - 16),
           font=font(BOLD, 14), fill=BLACK)
    y += 18
    frames = list(reversed(st.get("frames") or []))[:10]  # the newest first
    for i, pk in enumerate(frames):
        yy = y + i * 13
        d.text((8, yy), pk["time"][11:16] + (" TX" if pk.get("out") else " RX"), font=font(BOLD, 12), fill=BLACK)
        d.text((72, yy), fit(d, pk.get("tnc2") or "", font(FONT, 12), W - 80), font=font(FONT, 12), fill=BLACK)
    if not frames:
        d.text((10, y + 2), T["kiss_no_frames"], font=font(FONT, 16), fill=BLACK)


def render(st=None, err=None, now=None, temp=None, ip=None):
    global T
    T = lang()
    img = Image.new("1", (W, H), WHITE)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    now = now or datetime.now()
    if st is None and err is None:
        st, err = app_status()
    if st and st.get("mode") == "kiss":
        render_kiss(d, st, now, ip)
        footer(d, now, ip)
        return img

    # header: callsign and time
    d.rectangle((0, 0, W, 34), fill=BLACK)
    call = (st or {}).get("callsign") or ""
    d.text((8, 3), call, font=font(BOLD, 24), fill=WHITE)
    d.text((W - 8, 3), now.strftime("%H:%M"), font=font(BOLD, 24), fill=WHITE, anchor="ra")
    # the app's name in two lines in the middle, where the callsign and the time leave room
    left = 8 + d.textlength(call, font=font(BOLD, 24)) + 10
    right = W - 8 - d.textlength("00:00", font=font(BOLD, 24)) - 10
    if right - left >= d.textlength("& PACKET", font=font(BOLD, 14)):
        d.text((W // 2, 2), "APRS", font=font(BOLD, 14), fill=WHITE, anchor="ma")
        d.text((W // 2, 17), "& PACKET", font=font(BOLD, 14), fill=WHITE, anchor="ma")

    y = 38
    if st:
        lamp(d, 10, y, "TNC", st.get("tnc_connected") and not tnc_problem(st))
        lamp(d, 80, y, "APRS-IS", st.get("aprsis_connected"))
        lamp(d, 190, y, "TX", st.get("transmit"))
    else:
        d.text((10, y), err, font=font(BOLD, 18), fill=BLACK)
    out = outdoor_temp() if temp is None else temp
    if out is not None:
        t = f"{out:.1f}".replace(".", ",") if T["comma"] else f"{out:.1f}"
        d.text((W - 8, y - 2), T["outdoor"].format(t=t), font=font(BOLD, 16), fill=BLACK, anchor="ra")

    # counters in one row
    c = (st or {}).get("counters", {})
    keys = ("heard", "decoded", "digipeated", "sent", "rf_to_is", "stations")
    cw, top, ch = W // 6, 60, 46
    for i, (label, k) in enumerate(zip(T["cells"], keys)):
        x, value = i * cw, c.get(k)
        d.rectangle((x + 2, top, x + cw - 2, top + ch), outline=BLACK, width=2)
        d.text((x + cw // 2, top + 3), label, font=font(FONT, 13), fill=BLACK, anchor="ma")
        number(d, value, x + cw // 2, top + 18, cw - 16, 22)

    # last 12 stations from the radio: two columns of six
    heard = (st or {}).get("heard_rf", [])[:12]
    ly = top + ch + 4
    d.text((8, ly), T["heard"], font=font(FONT, 13), fill=BLACK)
    for i, x in enumerate(heard):
        col, row = divmod(i, 6)
        xx, yy = 8 + col * (W // 2), ly + 17 + row * 19
        d.text((xx, yy), x["call"], font=font(BOLD, 16), fill=BLACK)
        d.text((xx + W // 2 - 20, yy + 1), x["last_rf"][11:16], font=font(FONT, 15), fill=BLACK, anchor="ra")
    if not heard and st:
        d.text((10, ly + 18), T["none"], font=font(FONT, 18), fill=BLACK)

    sos = [e for e in (st or {}).get("emergencies") or [] if not e.get("acknowledged")]
    if sos:  # a station in distress (Mic-E EMERGENCY): black box until someone acknowledges it
        bx, by, bw, bh = 30, 90, W - 60, 104
        d.rectangle((bx - 4, by - 4, bx + bw + 4, by + bh + 4), fill=WHITE)
        d.rectangle((bx, by, bx + bw, by + bh), fill=BLACK)
        d.text((W // 2, by + 10), "EMERGENCY", font=font(BOLD, 34), fill=WHITE, anchor="ma")
        more = f" (+{len(sos) - 1})" if len(sos) > 1 else ""
        d.text((W // 2, by + 54), sos[0]["call"] + more, font=font(BOLD, 26), fill=WHITE, anchor="ma")
        d.text((W // 2, by + 84), T["sos_ago"].format(m=(sos[0].get("since") or 0) // 60), font=font(FONT, 14),
               fill=WHITE, anchor="ma")
    problem = tnc_problem(st)
    if problem and not sos:
        bx, by, bw, bh = 50, 96, W - 100, 92
        d.rectangle((bx - 4, by - 4, bx + bw + 4, by + bh + 4), fill=WHITE)
        d.rectangle((bx, by, bx + bw, by + bh), fill=WHITE, outline=BLACK, width=5)
        d.text((W // 2, by + 14), problem[0], font=font(BOLD, 30), fill=BLACK, anchor="ma")
        d.text((W // 2, by + 56), problem[1], font=font(FONT, 16), fill=BLACK, anchor="ma")

    footer(d, now, ip)
    return img


def footer(d, now, ip):
    """The web address, the day and the date."""
    d.line((0, H - 22, W, H - 22), fill=BLACK, width=1)
    d.text((8, H - 19), f"web {ip or local_ip()}:8080", font=font(FONT, 14), fill=BLACK)
    date = T["date"].format(wd=T["days"][now.weekday()], d=now.day, mo=now.month, y=now.year)
    d.text((W - 8, H - 19), date, font=font(FONT, 14), fill=BLACK, anchor="ra")


def quick_update(epd, new, old):
    """Quick refresh without a flash: the controller compares the old image (RAM 0x26) with the new one
    (0x24). Without the old one (lost in deep sleep) changed digits would leave ghosts."""
    for cmd, data in ((0x26, old), (0x24, new)):
        epd.send_command(0x4E); epd.send_data(0x00); epd.send_data(0x00)
        epd.send_command(0x4F); epd.send_data(0x00); epd.send_data(0x00)
        epd.send_command(cmd)
        epd.send_data2(data)
    epd.load_lut(epd.lut_1Gray_DU)
    epd.send_command(0x20)
    epd.ReadBusy()


def draw(img, full=False):
    sys.path.insert(0, HERE)
    from waveshare_epd import epd3in7  # Waveshare's driver, copied next to this script
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    try: n = int(open(STATE_FILE).read())
    except Exception: n = 0
    try: prev = list(open(PREV_FILE, "rb").read())
    except Exception: prev = None
    epd = epd3in7.EPD()
    buf = epd.getbuffer(img)
    full = full or n % FULL_EVERY == 0 or prev is None or len(prev) != len(buf)
    if full:  # the same black-and-white image, only with a full waveform: clears ghosting
        epd.init(0)
        epd.display_4Gray(epd.getbuffer_4Gray(img.convert("L")))
    else:
        epd.init(1)
        quick_update(epd, buf, prev)
    epd.sleep()
    open(PREV_FILE, "wb").write(bytes(buf))
    open(STATE_FILE, "w").write(str(n + 1))


def state_key(st, err):
    """What must redraw at once: the TNC (connected / silent), the app (answers / not), stations in distress."""
    sos = tuple(e["call"] for e in (st or {}).get("emergencies") or [] if not e.get("acknowledged"))
    kiss = (st or {}).get("kiss_server") or {}
    return (err, bool(tnc_problem(st)), (st or {}).get("tnc_connected"), sos, (st or {}).get("mode"),
            tuple(c["peer"] for c in kiss.get("clients") or []))


def main():
    if "--png" in sys.argv:
        render().save(sys.argv[-1])
        return
    if "--once" in sys.argv:
        draw(render(), full="--full" in sys.argv)
        return
    import time
    last_key, last_draw, last_counts = None, 0.0, ()
    while True:
        st, err = app_status()
        key = state_key(st, err)
        counts = tuple(sorted(((st or {}).get("counters") or {}).items()))
        since = time.monotonic() - last_draw
        if key != last_key or since >= REDRAW or (counts != last_counts and since >= MIN_GAP):
            try:
                draw(render(st, err), full=last_key is None)
            except Exception as e:  # the display must not bring the service down
                print("draw failed:", e, flush=True)
            last_key, last_draw, last_counts = key, time.monotonic(), counts
        time.sleep(POLL)


if __name__ == "__main__":
    main()
