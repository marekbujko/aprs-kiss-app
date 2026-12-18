"""APRS symbols people use most (table + code) with an emoji to recognise them, the aprs.fi pictures of them
for the map, and SSID conventions."""

from functools import lru_cache
from importlib import resources

# (symbol, emoji, English, Czech)
SYMBOLS: list[tuple[str, str, str, str]] = [
    ('/-', '🏠', 'House', 'Dům'),
    ('/>', '🚗', 'Car', 'Auto'),
    ('/[', '🚶', 'Person (jogger)', 'Osoba (chodec)'),
    ('/b', '🚲', 'Bicycle', 'Kolo'),
    ('/<', '🏍️', 'Motorcycle', 'Motorka'),
    ('/k', '🛻', 'Pickup truck', 'Pick-up'),
    ('/u', '🚚', 'Truck (18-wheeler)', 'Kamion'),
    ('/v', '🚐', 'Van', 'Dodávka'),
    ('/j', '🚙', 'Jeep', 'Terénní auto'),
    ('/R', '🚌', 'Recreational vehicle', 'Obytný vůz'),
    ('/U', '🚌', 'Bus', 'Autobus'),
    ('/s', '🚤', 'Ship, power boat', 'Loď (motorová)'),
    ('/Y', '⛵', 'Yacht (sail)', 'Plachetnice'),
    ("/'", '✈️', 'Small aircraft', 'Malé letadlo'),
    ('/X', '🚁', 'Helicopter', 'Vrtulník'),
    ('/O', '🎈', 'Balloon', 'Balón'),
    ('/;', '⛺', 'Campground, portable', 'Kemp, portable'),
    ('/y', '📡', 'House with yagi', 'Dům s anténou'),
    ('/r', '🗼', 'Antenna, repeater', 'Anténa, převaděč'),
    ('/#', '🔁', 'Digipeater', 'Digipeater'),
    ('I&', '🌐', 'iGate (RX and TX)', 'iGate (RX i TX)'),
    ('R&', '📥', 'iGate, receive only', 'iGate jen příjem'),
    ('/_', '🌦️', 'Weather station', 'Meteostanice'),
    ('/a', '🚑', 'Ambulance', 'Sanitka'),
    ('/f', '🚒', 'Fire truck', 'Hasiči'),
    ('/+', '➕', 'Red Cross', 'Červený kříž'),
    ('/h', '🏥', 'Hospital', 'Nemocnice'),
    ('/o', '🏢', 'EOC (emergency centre)', 'Krizové centrum'),
    ('/E', '👁️', 'Eyeball (event)', 'Akce, pozorování'),
    ('/$', '☎️', 'Phone', 'Telefon'),
]

# The whole APRS symbol set (APRS 1.2 symbol tables): primary "/x", alternate "\x", and the
# overlaid alternate symbols with their own meaning ("I&" iGate, "L#" LoRa digi, ...).
# symbol: (emoji, English, Czech)
ALL: dict[str, tuple[str, str, str]] = {
    # primary table
    "/!": ("🚓", "Police station", "Policie"),
    "/#": ("🔁", "Digipeater", "Digipeater"),
    "/$": ("☎️", "Phone", "Telefon"),
    "/%": ("📊", "DX cluster", "DX cluster"),
    "/&": ("🌐", "HF gateway", "HF brána"),
    "/'": ("✈️", "Small aircraft", "Malé letadlo"),
    "/(": ("🛰️", "Mobile satellite station", "Mobilní satelitní stanice"),
    "/)": ("♿", "Wheelchair", "Vozíčkář"),
    "/*": ("🛷", "Snowmobile", "Sněžný skútr"),
    "/+": ("➕", "Red Cross", "Červený kříž"),
    "/,": ("⚜️", "Boy Scouts", "Skauti"),
    "/-": ("🏠", "House", "Dům"),
    "/.": ("❌", "X", "Křížek"),
    "//": ("🔴", "Red dot", "Červená tečka"),
    "/:": ("🔥", "Fire", "Požár"),
    "/;": ("⛺", "Campground, portable", "Kemp, portable"),
    "/<": ("🏍️", "Motorcycle", "Motorka"),
    "/=": ("🚂", "Railroad engine", "Lokomotiva"),
    "/>": ("🚗", "Car", "Auto"),
    "/?": ("🗄️", "File server", "Souborový server"),
    "/@": ("🌀", "Hurricane forecast", "Předpověď hurikánu"),
    "/A": ("⛑️", "Aid station", "Stanoviště první pomoci"),
    "/B": ("📋", "BBS", "BBS"),
    "/C": ("🛶", "Canoe", "Kánoe"),
    "/E": ("👁️", "Eyeball (event)", "Akce, pozorování"),
    "/F": ("🚜", "Farm vehicle", "Traktor"),
    "/G": ("🗺️", "Grid square", "Čtverec lokátoru"),
    "/H": ("🏨", "Hotel", "Hotel"),
    "/I": ("💻", "TCP/IP", "TCP/IP"),
    "/K": ("🏫", "School", "Škola"),
    "/L": ("💻", "PC user", "Uživatel PC"),
    "/M": ("🍎", "MacAPRS", "MacAPRS"),
    "/N": ("📨", "NTS station", "Stanice NTS"),
    "/O": ("🎈", "Balloon", "Balón"),
    "/P": ("🚓", "Police", "Policie"),
    "/R": ("🚐", "Recreational vehicle", "Obytný vůz"),
    "/S": ("🚀", "Space shuttle", "Raketoplán"),
    "/T": ("📺", "SSTV", "SSTV"),
    "/U": ("🚌", "Bus", "Autobus"),
    "/V": ("📺", "ATV", "ATV"),
    "/W": ("🌩️", "Weather service site", "Meteorologická služba"),
    "/X": ("🚁", "Helicopter", "Vrtulník"),
    "/Y": ("⛵", "Yacht (sail)", "Plachetnice"),
    "/Z": ("🪟", "WinAPRS", "WinAPRS"),
    "/[": ("🚶", "Person (jogger)", "Osoba (chodec)"),
    "/\\": ("🔺", "DF station", "Zaměřovací stanice"),
    "/]": ("📮", "Post office", "Pošta"),
    "/^": ("✈️", "Large aircraft", "Velké letadlo"),
    "/_": ("🌦️", "Weather station", "Meteostanice"),
    "/`": ("📡", "Dish antenna", "Parabola"),
    "/a": ("🚑", "Ambulance", "Sanitka"),
    "/b": ("🚲", "Bicycle", "Kolo"),
    "/c": ("🏕️", "Incident command post", "Velitelské stanoviště"),
    "/d": ("🚒", "Fire station", "Hasičská stanice"),
    "/e": ("🐎", "Horse", "Kůň"),
    "/f": ("🚒", "Fire truck", "Hasiči"),
    "/g": ("🪂", "Glider", "Kluzák"),
    "/h": ("🏥", "Hospital", "Nemocnice"),
    "/i": ("🏝️", "Island (IOTA)", "Ostrov (IOTA)"),
    "/j": ("🚙", "Jeep", "Terénní auto"),
    "/k": ("🛻", "Pickup truck", "Pick-up"),
    "/l": ("💻", "Laptop", "Notebook"),
    "/m": ("🗼", "Mic-E repeater", "Převaděč Mic-E"),
    "/n": ("🎯", "Node", "Nod"),
    "/o": ("🏢", "EOC (emergency centre)", "Krizové centrum"),
    "/p": ("🐕", "Rover (dog)", "Pes"),
    "/q": ("🗺️", "Grid square", "Čtverec lokátoru"),
    "/r": ("🗼", "Antenna, repeater", "Anténa, převaděč"),
    "/s": ("🚤", "Ship, power boat", "Loď (motorová)"),
    "/t": ("⛽", "Truck stop", "Odpočívadlo pro kamiony"),
    "/u": ("🚚", "Truck (18-wheeler)", "Kamion"),
    "/v": ("🚐", "Van", "Dodávka"),
    "/w": ("💧", "Water station", "Vodárna"),
    "/x": ("🐧", "Unix (xAPRS)", "Unix (xAPRS)"),
    "/y": ("📡", "House with yagi", "Dům s anténou"),
    "/0": ("0️⃣", "Numbered circle 0", "Kroužek s číslem 0"),
    "/1": ("1️⃣", "Numbered circle 1", "Kroužek s číslem 1"),
    "/2": ("2️⃣", "Numbered circle 2", "Kroužek s číslem 2"),
    "/3": ("3️⃣", "Numbered circle 3", "Kroužek s číslem 3"),
    "/4": ("4️⃣", "Numbered circle 4", "Kroužek s číslem 4"),
    "/5": ("5️⃣", "Numbered circle 5", "Kroužek s číslem 5"),
    "/6": ("6️⃣", "Numbered circle 6", "Kroužek s číslem 6"),
    "/7": ("7️⃣", "Numbered circle 7", "Kroužek s číslem 7"),
    "/8": ("8️⃣", "Numbered circle 8", "Kroužek s číslem 8"),
    "/9": ("9️⃣", "Numbered circle 9", "Kroužek s číslem 9"),
    # alternate table
    "\\!": ("🆘", "Emergency", "Nouze"),
    "\\#": ("🔁", "Digipeater (overlay)", "Digipeater"),
    "\\$": ("🏧", "Bank, ATM", "Banka, bankomat"),
    "\\%": ("🏭", "Power plant", "Elektrárna"),
    "\\)": ("🛰️", "Firenet (MEO, MODIS)", "Firenet (MEO, MODIS)"),
    "\\&": ("🌐", "Gateway", "Brána"),
    "\\'": ("💥", "Crash site", "Místo nehody"),
    "\\(": ("☁️", "Cloudy", "Oblačno"),
    "\\*": ("❄️", "Snow", "Sníh"),
    "\\+": ("⛪", "Church", "Kostel"),
    "\\,": ("⚜️", "Girl Scouts", "Skautky"),
    "\\-": ("🏡", "House (HF)", "Dům (KV)"),
    "\\.": ("❓", "Unknown position", "Nejistá poloha"),
    "\\/": ("🏁", "Destination", "Cíl"),
    "\\0": ("⭕", "Circle (IRLP, EchoLink, WIRES)", "Kruh (IRLP, EchoLink, WIRES)"),
    "\\8": ("📶", "Wi-Fi network node", "Uzel Wi-Fi sítě"),
    "\\9": ("⛽", "Gas station", "Čerpací stanice"),
    "\\:": ("🌨️", "Hail", "Kroupy"),
    "\\;": ("🌳", "Park, picnic", "Park, piknik"),
    "\\<": ("🚩", "Advisory", "Výstraha"),
    "\\=": ("☎️", "APRStt (DTMF users)", "APRStt (uživatelé DTMF)"),
    "\\>": ("🚗", "Car (overlay)", "Auto"),
    "\\?": ("ℹ️", "Info kiosk", "Informace"),
    "\\@": ("🌀", "Hurricane", "Hurikán"),
    "\\A": ("📦", "Box (DTMF, RFID)", "Box (DTMF, RFID)"),
    "\\B": ("🌬️", "Blowing snow", "Zvířený sníh"),
    "\\C": ("⚓", "Coast guard", "Pobřežní stráž"),
    "\\D": ("🌦️", "Drizzle", "Mrholení"),
    "\\E": ("💨", "Smoke", "Kouř"),
    "\\F": ("🧊", "Freezing rain", "Mrznoucí déšť"),
    "\\G": ("🌨️", "Snow shower", "Sněhová přeháňka"),
    "\\H": ("🌫️", "Haze", "Opar"),
    "\\I": ("🌧️", "Rain shower", "Přeháňka"),
    "\\J": ("⚡", "Lightning", "Blesky"),
    "\\K": ("📻", "Kenwood radio", "Rádio Kenwood"),
    "\\L": ("🗼", "Lighthouse", "Maják"),
    "\\M": ("🎖️", "MARS", "MARS"),
    "\\N": ("🛟", "Navigation buoy", "Bóje"),
    "\\O": ("🚀", "Rocket", "Raketa"),
    "\\P": ("🅿️", "Parking", "Parkoviště"),
    "\\Q": ("🌋", "Earthquake", "Zemětřesení"),
    "\\R": ("🍴", "Restaurant", "Restaurace"),
    "\\S": ("🛰️", "Satellite", "Satelit"),
    "\\T": ("⛈️", "Thunderstorm", "Bouřka"),
    "\\U": ("☀️", "Sunny", "Slunečno"),
    "\\V": ("🧭", "VORTAC", "VORTAC"),
    "\\W": ("🌩️", "Weather service site", "Meteorologická služba"),
    "\\X": ("💊", "Pharmacy", "Lékárna"),
    "\\Y": ("📻", "Radios and devices", "Rádia a zařízení"),
    "\\[": ("🌪️", "Wall cloud", "Bouřkový oblak"),
    "\\\\": ("📍", "GPS symbol (overlay)", "Symbol GPS (s překryvem)"),
    "\\^": ("✈️", "Aircraft (overlay)", "Letadlo"),
    "\\_": ("🌦️", "Weather site", "Meteostanice"),
    "\\`": ("🌧️", "Rain", "Déšť"),
    "\\a": ("🔶", "ARES, WinLink", "ARES, WinLink"),
    "\\b": ("🏜️", "Blowing dust, sand", "Prach, písek"),
    "\\c": ("🛡️", "Civil defence", "Civilní ochrana"),
    "\\d": ("🎯", "DX spot", "DX spot"),
    "\\e": ("🌨️", "Sleet", "Plískanice"),
    "\\f": ("🌪️", "Funnel cloud", "Nálevkovitý oblak"),
    "\\g": ("🚩", "Gale flags", "Vichřice"),
    "\\h": ("🏪", "Store", "Obchod"),
    "\\i": ("📌", "Point of interest", "Zajímavé místo"),
    "\\j": ("🚧", "Work zone", "Stavba"),
    "\\k": ("🚙", "SUV, ATV", "SUV, čtyřkolka"),
    "\\l": ("📍", "Area location", "Oblast"),
    "\\m": ("🪧", "Milepost", "Milník"),
    "\\n": ("🔺", "Triangle", "Trojúhelník"),
    "\\o": ("⚪", "Small circle", "Kroužek"),
    "\\p": ("⛅", "Partly cloudy", "Polojasno"),
    "\\r": ("🚻", "Restrooms", "Toalety"),
    "\\s": ("🚤", "Boat (overlay)", "Loď"),
    "\\t": ("🌪️", "Tornado", "Tornádo"),
    "\\u": ("🚚", "Truck (overlay)", "Nákladní auto"),
    "\\v": ("🚐", "Van (overlay)", "Dodávka"),
    "\\w": ("🌊", "Flooding", "Povodeň"),
    "\\x": ("⚠️", "Wreck or obstruction", "Vrak, překážka"),
    "\\y": ("🌩️", "Skywarn", "Skywarn"),
    "\\z": ("🏚️", "Shelter", "Úkryt"),
    "\\{": ("🌫️", "Fog", "Mlha"),
    # overlaid alternate symbols with a meaning of their own
    "I&": ("🌐", "iGate (RX and TX)", "iGate (RX i TX)"),
    "R&": ("📥", "iGate, receive only", "iGate jen příjem"),
    "T&": ("📤", "iGate, transmit", "iGate s vysíláním"),
    "L&": ("🌐", "LoRa iGate", "LoRa iGate"),
    "L#": ("🔁", "LoRa digipeater", "LoRa digipeater"),
    "1#": ("🔁", "Digipeater (WIDE1)", "Digipeater (WIDE1)"),
    "S#": ("🔁", "Digipeater (SSn-N)", "Digipeater (SSn-N)"),
    "D&": ("🌐", "D-STAR gateway", "Brána D-STAR"),
    "W0": ("⭕", "WIRES-X node", "Nod WIRES-X"),
    "E0": ("⭕", "EchoLink node", "Nod EchoLink"),
    "I0": ("⭕", "IRLP node", "Nod IRLP"),
}

UNKNOWN = "📍"



def symbol_info(table: str | None, code: str | None, language: str = "en") -> tuple[str, str, bool]:
    """(emoji, name, known) of a station's symbol. An overlay character on the alternate table keeps
    the alternate symbol's picture unless the combination has a meaning of its own (I&, L#, ...)."""
    if not code:
        return UNKNOWN, "", False
    table = table or "/"
    cs = language == "cs"
    found = ALL.get(table + code)
    if found is None and table not in "/\\":
        base = ALL.get("\\" + code)
        if base:
            name = base[2] if cs else base[1]
            name = name.removesuffix(" (overlay)").removesuffix(" (s překryvem)")  # 'Car (overlay 3)'
            name = f"{name} ({'overlay' if not cs else 'překryv'} {table})"
            return base[0], name, True
    if found is None:
        return UNKNOWN, f"{table}{code}", False
    return found[0], found[2] if cs else found[1], True

# SSID conventions (APRS SSID recommendations by Bob Bruninga, WB4APR).
SSIDS = {
    "en": ["0 – no SSID, home station, primary", "1 – generic additional station, digi, mobile, wx", "2 – generic additional station", "3 – generic additional station", "4 – generic additional station", "5 – other networks (D-STAR, iPhone, Android…)", "6 – special activity, satellite, camping", "7 – handheld, walkie-talkie", "8 – boat, sailboat, RV, second main mobile", "9 – primary mobile (car)", "10 – internet, iGate, EchoLink, Winlink", "11 – balloon, aircraft, spacecraft", "12 – APRStt, DTMF, one-way tracker", "13 – weather station", "14 – truck", "15 – generic additional station"],
    "cs": ["0 – bez SSID, domácí stanice, hlavní", "1 – další stanice, digi, mobil, meteo", "2 – další stanice", "3 – další stanice", "4 – další stanice", "5 – jiné sítě (D-STAR, iPhone, Android…)", "6 – zvláštní akce, satelit, kempování", "7 – ruční stanice (ručka)", "8 – loď, karavan, druhé auto", "9 – hlavní mobilní (auto)", "10 – internet, iGate, EchoLink, Winlink", "11 – balón, letadlo, kosmická loď", "12 – APRStt, DTMF, jednosměrný tracker", "13 – meteostanice", "14 – nákladní auto", "15 – další stanice"],
}


def emoji(table: str | None, code: str | None) -> str:
    """An emoji for a station's symbol."""
    return symbol_info(table, code)[0]


# The map's station icons: the aprs.fi symbol set (github.com/michalsiman/aprs-symbols, a fork of
# hessu/aprs-symbols), cut by tools/aprs_symbols.py into aprs_symbols/p (primary table), s (alternate table)
# and o (overlay characters). The emoji above stay for the lists and as the map's old look (a map setting).
OVERLAYS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@lru_cache(maxsize=512)
def _png(folder: str, char: str) -> bytes | None:
    if len(char) != 1 or not 33 <= ord(char) <= 126:
        return None
    try:
        return resources.files("aprs_kiss_app").joinpath(f"aprs_symbols/{folder}/{ord(char):02x}.png").read_bytes()
    except (FileNotFoundError, OSError):
        return None


def picture(table: str | None, code: str | None) -> tuple[bytes, bytes | None] | None:
    """The aprs.fi picture of a station's symbol: (symbol PNG, overlay character PNG or None), or None when
    the set has none (then the emoji). An overlay character (I&, L#, 3>, ...) is drawn over the alternate
    table's symbol, as aprs.fi does."""
    if not code:
        return None
    table = table or "/"
    if table == "/":
        base = _png("p", code)
        return (base, None) if base else None
    base = _png("s", code)
    if not base:
        return None
    return base, (_png("o", table) if table in OVERLAYS else None)


# Choosing a symbol (the icon picker): an overlay character (0-9, A-Z) takes the place of the alternate table's
# "\" (APRS12c ch. 20 and Appendix 2: since 2007 every alternate symbol may take one of 36 overlays), so "3>" is
# the alternate car with a 3 on it. Primary-table symbols take none.

def takes_overlay(symbol: str) -> bool:
    """Whether the symbol ('\\>', '3>', '/>') can carry an overlay character: the alternate table's can."""
    return len(symbol or "") == 2 and (symbol[0] == "\\" or symbol[0] in OVERLAYS)


def split_symbol(symbol: str) -> tuple[str, str]:
    """'3>' → ('\\>', '3'); '/>' → ('/>', ''); '\\>' → ('\\>', ''). Anything else as it is, without an overlay."""
    if len(symbol or "") == 2 and symbol[0] in OVERLAYS:
        return "\\" + symbol[1], symbol[0]
    return symbol or "", ""


def join_symbol(base: str, overlay: str = "") -> str:
    """The symbol as it is sent: ('\\>', '3') → '3>'. An overlay on a primary-table symbol is dropped."""
    overlay = (overlay or "").strip().upper()
    if overlay and len(overlay) == 1 and overlay in OVERLAYS and len(base or "") == 2 and base[0] == "\\":
        return overlay + base[1]
    return base


def _fold(text: str) -> str:
    """Lower case without accents: 'Dům' → 'dum', so a search finds Czech names typed without them."""
    import unicodedata  # noqa: PLC0415

    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


def search(query: str, language: str = "en") -> list[str]:
    """The symbols (keys of ALL) whose name, in English or Czech, or code matches every word of `query`; the
    common ones (SYMBOLS) first, then the rest in table order. Names starting with the query come first."""
    words = _fold(query or "").split()
    common = [s[0] for s in SYMBOLS]
    order = common + [k for k in ALL if k not in common]
    if not words:
        return order
    cs = language == "cs"
    hits: list[tuple[int, int, str]] = []
    for i, key in enumerate(order):
        _pic, en, czech = ALL[key]
        names = _fold(f"{en} {czech}")
        if not all(w in names or w == _fold(key) for w in words):
            continue
        shown = _fold(czech if cs else en)
        hits.append((0 if shown.startswith(words[0]) else 1, i, key))
    return [key for *_rank, key in sorted(hits)]
