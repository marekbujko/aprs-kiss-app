# APRS & Packet – standalone app

**English** · [Česky](README.cs.md)

[![stable](https://img.shields.io/github/v/release/michalsiman/aprs-kiss-app?label=stable&color=2ea043)](https://github.com/michalsiman/aprs-kiss-app/releases/latest)
[![beta](https://img.shields.io/github/v/release/michalsiman/aprs-kiss-app?include_prereleases&label=beta&color=d29922)](https://github.com/michalsiman/aprs-kiss-app/releases)
[![downloads](https://img.shields.io/github/downloads/michalsiman/aprs-kiss-app/total?label=downloads)](https://github.com/michalsiman/aprs-kiss-app/releases)
[![tests](https://img.shields.io/github/actions/workflow/status/michalsiman/aprs-kiss-app/tests.yml?branch=main&label=tests)](https://github.com/michalsiman/aprs-kiss-app/actions/workflows/tests.yml)
[![licence](https://img.shields.io/github/license/michalsiman/aprs-kiss-app?label=licence)](LICENSE)
[![platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20Windows%20%7C%20Android%20%7C%20macOS%20%7C%20iOS-3D46B2)](#platforms)
![languages](https://img.shields.io/badge/languages-20-3D46B2)
[![python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![flet](https://img.shields.io/badge/Flet-1.1.2-5C2D91)](https://flet.dev/)
![ham](https://img.shields.io/badge/ham%20radio-APRS%20%C2%B7%20AX.25%20%C2%B7%20KISS-e8590c)

<p align="center"><a href="assets/map.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-light.png"><img src="assets/map.png" width="50%" alt="APRS & Packet on a computer: the map with stations, repeaters and trails"></picture></a></p>

An APRS station and packet radio terminal for a radio with a **KISS TNC**, as a normal application for
computers and **Android phones** – no Home Assistant, no web server. It is the standalone sibling of the
[APRS & Packet Home Assistant integration](https://github.com/michalsiman/aprs-kiss-ha) and shares
its radio core.

Made for the Quansheng UV-K1/UV-K5 V3 with the [F4HWN firmware](https://github.com/armel/uv-k1-k5v3-firmware-custom)
and its [KISS TNC app](https://github.com/armel/uv-k1-k5v3-firmware-custom/wiki/App-KISS-TNC), but any KISS TNC works
(Direwolf, a hardware TNC, the radio's USB serial port, or the KISS TCP bridge from the integration).
Verified also with the **VGC VR-N76** and **AnyTone UV890** handhelds.

> **📻 VGC VR-N76 (and its twins BTECH UV-PRO, Radioddity GA-5WB):** tried on the air over Bluetooth with the
> radio's built-in KISS TNC – no cable, no extra TNC. **The app tunes the radio** – type a
> frequency in *Settings › TNC connection* and tap *Tune* (firmware 0.7.11 or newer).

**Status: version 2.15, actively developed.** Stable versions (1.0 … 1.19, 2.0 … 2.15) now and then; between them
**beta versions** for testers – tick *Also offer beta versions* in Settings (see [CHANGELOG](CHANGELOG.md)).
Ready for **Linux**, **Windows** and **Android**; **macOS**, **iPhone** and **iPad** are used every day too, by
[William McKeehan](https://github.com/mckeehan) (see [Platforms](#platforms)) – reports on our ready-made macOS and iOS builds are still welcome.

**Tried on the air** (thank you!): Linux and Windows with a **Quansheng** on a USB cable; Windows with a
**VGC VR-N76** and an **AnyTone 890** over Bluetooth; **Direwolf** over TCP/IP from another computer; the
Android **tracker** in a car with a Quansheng on a USB cable, and on its own over the internet (APRS-IS).
**New testers and feedback are very welcome** – any radio, any TNC, any platform: write an
[issue](https://github.com/michalsiman/aprs-kiss-app/issues).

## New in 2.14

<table><tr>
<td width="50%" align="center"><a href="assets/object-area.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/object-area-light.png"><img src="assets/object-area.png" alt="Area objects"></picture></a><br><b>Area objects and a preview</b></td>
<td width="50%" align="center"><a href="assets/object-new.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/object-new-light.png"><img src="assets/object-new.png" alt="Icon picker"></picture></a><br><b>An icon picker with overlays</b></td>
</tr></table>

- **🔵 Area objects** (APRS 1.2): circles, ellipses, boxes, triangles and lines, open or filled, in 16 colours –
  received and drawn on the map, and sent from the object dialog. **Every new object has a preview**: how others
  will see it, also on the map, before anything is sent.
- **🎨 An icon picker** for your station and objects: search by name or code, the whole symbol set and **overlays**.
- **📶 Sturdier TNC links**: Bluetooth (classic and LE) and serial ports retry calmly, say why they are not
  connected and when the next try comes, and *Link details* give the connection in lines to copy into a report.
- **📟 The packet terminal no longer transmits into a node's burst of frames** – it answers once the node has
  stopped; the TNC's **persistence and slot time** can be set.
- **🪟 The window opens where it was**, **map trails keep their shape on a long drive**, the iPhone tracker rests
  the GPS between beacons, and **Quit** is on Android too.

## New in 2.13

<table><tr>
<td width="50%" align="center"><a href="assets/phone-profiles.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-profiles-light.png"><img src="assets/phone-profiles.png" alt="Station profiles" width="260"></picture></a><br><b>Station profiles</b></td>
<td width="50%" align="center"><a href="assets/settings.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-light.png"><img src="assets/settings.png" alt="Settings in a new order"></picture></a><br><b>Settings in a new order</b></td>
</tr></table>

- **👤 Station profiles** with names (Home, Mobile, En Route…), as many as you like, the same SSID in several: each
  sends its own way (only when you send it, a beacon, the tracker or SmartBeaconing), with its own position (fixed or
  the GPS) and format (plain, compressed, Mic-E).
- **⚙️ Settings in a new order** – what most people set first at the top, a new **Appearance** block (the theme,
  colours and how the map draws the stations) and a **Save that floats** on screen while something is changed. The
  setup assistant can be **run again**, and everything can be **erased to start over**.
- **🧭 Routes one by one**: show, hide, colour and follow each route of a GPX or KML file; a tap on a route on the map
  tells its length.
- **🔎 Monitor search with filters** – `source:`, `to:`, `path:`, `type:`, `object:`, `port:`; *Show packets* from a
  station's details.
- **🌈 Trails in colour**, **gpsd** as the position, **unverified stations (CWOP) hidden** if you like, the **screen
  kept on while plugged in**, and **BTECH UV-PRO / VR-N76 pairing** on iPhone, iPad and Mac.

## New in 2.11 and 2.12

<table><tr>
<td width="50%" align="center"><a href="assets/kiss.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/kiss-light.png"><img src="assets/kiss.png" alt="The network KISS TNC server"></picture></a><br><b>The network KISS TNC server</b></td>
<td width="50%" align="center"><a href="assets/map-lastheard.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-lastheard-light.png"><img src="assets/map-lastheard.png" alt="The last heard station on the map"></picture></a><br><b>The last heard station on the map</b></td>
</tr></table>

- **🔌 A network KISS TNC server** (*Settings › TNC*, computers and the Raspberry Pi): YAAC, Xastir, APRSIS32, Pat
  and other programs use the app's TNC over the network, like Direwolf's KISS port. *Frames heard only* – the app
  goes on as usual and the programs listen; or *Only the KISS TNC server* – they receive and transmit through it and
  the app does nothing else (its screen, and the Pi's displays, show KISS TNC SERVER).
- **📻 The last heard station on the map**, as a Kenwood radio shows it: a small box in the map's corner with the last
  station or object heard – its symbol, callsign and radio, how far and which way, speed, the Mic-E status, a weather
  station's readings, the comment and the digipeaters it came through (*Settings › App › Last heard box*).
- **⬆️ Update from the web on a Raspberry Pi**: the new version's button downloads it, checks it and installs it.
- **🗜️ A compressed position** for the beacon (shorter, exact to about a metre) and **messages without numbers**
  for old radios and services.
- **🧰 Services in groups** with every command's arguments in a small form; **weather alerts** on a screen of their
  own; **iOS** keeps running in the background and has *Quit*.

## New in 2.0

<p align="center"><a href="assets/schemes.png"><img src="assets/schemes.png" width="90%" alt="The four colour schemes: Sage, Slate, Sand and Classic, dark and light"></a></p>

- **🎨 A new look** – four quiet **colour schemes** (Sage, Slate, Sand and the Classic indigo; *Settings › App ›
  Colours*), slightly rounded corners everywhere, and **one message field on every screen**: the field across the
  width, the icons, the counter and the send button under it. Message lists mark the days (*Today*, *Yesterday*).
- **⚡ Much faster** – only what changed on the screen shown is sent to the phone, not the whole app: APRS Thursday
  and APRS OTA answer a tap at once even with hundreds of messages.
- **🧭 A first-start assistant** – callsign, position (typed, picked on the map or from GPS), APRS-IS and/or a TNC,
  and the TX button explained; a backup can be restored right there.
- **💾 Backup and restore** of everything the app keeps, once a day by itself on a computer.
- **🔍 Search on the map and in Stations** – from the third character only the matching stations, brought into view;
  ✕ takes the map back where it was.
- **🗺️ The map**: trails of the length you choose, NWS weather warnings' areas, the most detailed imported map on top,
  radio paths and digipeater coverage, ISS passes, stations exactly where they are.
- **✉️ Messages**: *sent* and *repeated by a digipeater* states, templates in every message field, APRS nets, MAIL,
  OTA answers as notifications.
- **🗄️ BBS SERVER without a text editor** – its settings as a form, users and files in tabs.
- **📡 Links**: files and chat over VARA and Data2G, LoRa APRS trackers over Bluetooth LE, TAK on the network
  (ATAK, WinTAK, iTAK) with our APRS icons, a Wireshark packet log.
- **🌍 20 languages** – Japanese, Chinese, Hindi and Vietnamese are new.
- **📱 Android** updates itself in one tap; **Raspberry Pi** installer uses the browser you already have.

Everything in the [CHANGELOG](CHANGELOG.md).

<table>
<tr><td width="33%" align="center"><a href="assets/phone-wizard.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-wizard-light.png"><img src="assets/phone-wizard.png" width="200" alt="The first-start assistant"></picture></a><br><b>The first-start assistant</b></td><td width="33%" align="center"><a href="assets/phone-search.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-search-light.png"><img src="assets/phone-search.png" width="200" alt="Search on the map"></picture></a><br><b>Search on the map</b></td><td width="33%" align="center"><a href="assets/phone-thursday.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-thursday-light.png"><img src="assets/phone-thursday.png" width="200" alt="One message field everywhere"></picture></a><br><b>One message field everywhere</b></td></tr>
</table>

## Features at a glance

<table>
<tr><td width="33%" valign="top"><h3>🗺️ Live map</h3>Stations with the standard aprs.fi APRS symbols, trails, repeaters with their frequency; OpenStreetMap, OpenTopoMap or offline.</td><td width="33%" valign="top"><h3>✉️ Messages</h3>Conversations with unread counts and search; positions, links and mentioned stations open on the map.</td><td width="33%" valign="top"><h3>📧 Winlink e-mail</h3>Read and send e-mail over APRS through WLNK-1 – the login answered by itself.</td></tr>
<tr><td width="33%" valign="top"><h3>🚗 Tracker</h3>Fixed rate or SmartBeaconing-like; the map follows you like a navigation.</td><td width="33%" valign="top"><h3>⚠️ Warnings ahead</h3>Crashes, road works, fires, floods and oncoming stations in a lobe ahead of you.</td><td width="33%" valign="top"><h3>🆘 Mic-E & EMERGENCY</h3>Shorter positions with a status; EMERGENCY asked first and shown in red.</td></tr>
<tr><td width="33%" valign="top"><h3>🌡️ Weather around you</h3>The average of weather stations within 20 km in the map's corner.</td><td width="33%" valign="top"><h3>📻 Any KISS TNC</h3>TCP/IP, USB serial, Bluetooth and Bluetooth LE; tunes VR-N76 / UV-PRO radios.</td><td width="33%" valign="top"><h3>🔁 Digipeater & iGate</h3>Fill-in or wide digipeater; RX and TX iGate to APRS-IS; telemetry graphs on aprs.fi.</td></tr>
<tr><td width="33%" valign="top"><h3>💻 Packet terminal</h3>AX.25 connected mode to BBSes and nodes, also over VARA FM.</td><td width="33%" valign="top"><h3>📁 Files</h3>Send and receive files over packet radio (YAPP), with progress and time left.</td><td width="33%" valign="top"><h3>🗄️ BBS SERVER</h3>Your own packet BBS – W0RLI / MBL / FBB style commands.</td></tr>
<tr><td width="33%" valign="top"><h3>🎯 TAK</h3>ATAK-compatible positions and GeoChat over the radio, also with ATAK's UV-CORE plugin (BTECH UV-PRO).</td><td width="33%" valign="top"><h3>🏔️ Spot & services</h3>SOTA, POTA, WWFF … self-spots; FIND, REPEAT, WXNOW and more.</td><td width="33%" valign="top"><h3>📅 #APRSThursday</h3>The weekly HOTG net on its own screen.</td></tr>
<tr><td width="33%" valign="top"><h3>🧭 Navigate & share</h3>Open any station or point in a navigation app, or share it.</td><td width="33%" valign="top"><h3>🌍 20 languages</h3>km or miles, °C or °F, hPa or inHg – as your phone or computer is set.</td><td width="33%" valign="top"><h3>🖥️ Everywhere</h3>Linux, Windows, macOS, Android, iOS – one app, light and dark.</td></tr>
<tr><td width="33%" valign="top"><h3>📢 Bulletins</h3>Bulletins and announcements from the stations around you; yours repeat by themselves.</td><td width="33%" valign="top"><h3>🔒 Position privacy</h3>Your position less exact (200 m – 110 km), without speed or altitude; EMERGENCY always exact.</td><td width="33%" valign="top"><h3>🔊 Sound-card modem</h3>Direwolf instead of a TNC: a radio on a sound card (AIOC, DigiRig), set up and started by the app.</td></tr>
<tr><td width="33%" valign="top"><h3>🧭 Assistant & backup</h3>Set up in four steps at the first start; back up and restore everything.</td><td width="33%" valign="top"><h3>🎨 Colour schemes</h3>Sage, Slate, Sand or Classic, light and dark – quiet and easy on the eyes.</td><td width="33%" valign="top"><h3>🔍 Search</h3>Find a station on the whole map or in the list as you type.</td></tr>
<tr><td width="33%" valign="top"><h3>🏔️ APRS OTA</h3>Chase and host APRS On The Air ops: the bot's commands made into buttons, a log with statistics and awards.</td><td width="33%" valign="top"><h3>👂 Who hears me</h3>The digipeaters and iGates that carried your packets, on the map.</td><td width="33%" valign="top"><h3>📍 APRS objects</h3>Your own repeaters, events and places on the map, with dates.</td></tr>
<tr><td width="33%" valign="top"><h3>🔌 KISS TNC server</h3>Other programs (YAAC, Xastir, Pat …) use the app's TNC over the network – only listening, or the app as only the TNC.</td><td width="33%" valign="top"><h3>🗜️ Compressed position</h3>A shorter beacon, exact to about a metre, with course and speed.</td><td width="33%" valign="top"><h3>🍓 Raspberry Pi</h3>A station server set over the web, with a touch screen or an e-paper display; updates itself from the web.</td></tr>
</table>

## What it does

### APRS

- **Map** of heard stations (OpenStreetMap) with APRS symbols and framed callsign labels, your own
  position, tracked callsigns highlighted. Buttons to centre on you, a *Muted map* that fades the map
  so the stations stand out, stations from the internet on or off, *Last 2 hours* only, and a legend
  of the symbols – small icons that light up when on. Zoom buttons, a compass that turns the map north
  up again, a scale bar; two fingers turn the map only with a clear twist. **Menus stay open** while you tick their boxes or pick a map (an empty frame shows what is off); back or a tap outside closes them. Right-click (long press on a
  phone) the map: *Set as my position*. Only the stations around what is on screen are drawn, so the map
  stays quick also on a phone.
- **Online maps**: OpenStreetMap, or the **topographic OpenTopoMap** (contour lines, hill shading).
- **Offline map** bundled with the app: country borders, coastlines and about 1,000 bigger cities
  (Natural Earth); in Europe also motorways and main roads (Natural Earth), some 67,000 places of 1,000
  people and more and each country's 30 highest peaks (GeoNames) – more of them as you zoom in. Light in the dark mode too, like the online maps. One button switches to it; **with no internet the map
  switches to it by itself** and tells you so, and goes back to OpenStreetMap when the internet returns.
- **Map filters** (the funnel): only **weather stations**, only **moving** stations (moved in the last
  10 minutes; a station just heard stays until it is clear it stands still), only **repeaters**, only
  **warnings** (crashes, road works, fires, floods, fog, snow – in Czechia, the US, Australia, Portugal…) – any mix, remembered. In the same menu,
  **how far**: internet stations up to 20, 50 or 100 km or with no limit (the APRS-IS server is asked for that area
  at once) and radio stations the same – in miles when miles are chosen. Under the map buttons a small line says how
  many stations are **on the map** right now; a tap on it tells the different callsigns and the nearest and
  furthest one (*Number of points on the map* in the map menu hides the line).
- **Repeaters show their frequency** right in their tag – band in colour (2 m green, 70 cm magenta) and the
  digital mode when the comment says it (DMR, D-Star, C4FM, NXDN, TETRA). **Weather stations show their
  temperature** in the same way.
- **Kilometres or miles, °C or °F, hPa or inHg** (Settings › App): as the phone or computer is set (miles in the
  US and the UK, Fahrenheit and inches of mercury in the US), or chosen. Distances, the map scale, the filter's
  how-far, speeds, altitudes, temperatures and pressure all follow it.
- **Temperature around you** in the map's corner: the average of the weather stations within 20 km
  (reports up to 2 hours old), with humidity and pressure when they send them; updated every 5 minutes,
  moves under the map buttons while they are open, switched off in the map menu. A tap on it lists the stations
  it comes from: their values, how far and in which direction, how old.
- **Weather radar** over the online map (map menu): the NEXRAD mosaic in the US (Iowa Environmental Mesonet),
  LibreWXR elsewhere (the EUMETNET OPERA radars in Europe); a new picture every 5 minutes while the map is shown, its time in the map's corner.
- **Markers never cover each other**: stations at one place or close together move apart, a thin grey line
  leads from the middle of the symbol to a dot where the station really is – the lines never cross and no
  dot hides under another station's symbol. *Spread out overlapping stations* in Settings › Appearance switches it off
  (every marker exactly on its place); a tap on markers lying over each other lists every station there. **Trails** (off until chosen in
  the map's trail menu: the last 15 minutes up to 24 hours; also your own from the GPS), APRS **objects** as places of their own, impossible jumps ignored.
  **Measure a distance** by a long press on two points.
- **Last heard box** (*Settings › App*, off until chosen; by radio, or by radio and the internet): a small box in the
  map's bottom left corner with the last station or object heard, as a Kenwood radio shows it – the symbol, the
  callsign and the radio or program it sends with, the time, how far and which way (an arrow), speed and course, the
  Mic-E status (EMERGENCY in red), a weather station's readings, the comment and the way it came (the digipeaters,
  or the iGate over the internet). *Details* and *Message* buttons; × hides it until the next station.
- **Navigation-like map while the tracker runs**: you stay in the middle at a street zoom; move the map and
  a **Back to me** button counts down 15 s, then the map comes back by itself.
- **Warnings ahead while the tracker runs** (off until you switch them on): **warnings** and
  **other moving stations** (going your way, coming towards you or crossing) in a lobe ahead of you –
  long and narrow when you drive fast, wide in town, never behind; a bubble and a sound.
- **Profiles**: as many as you like (Home, Mobile, En Route…), each with its own name, SSID (several may share
  one), symbol, comment, way of sending your position (by hand, beacon, tracker or SmartBeaconing), position
  (fixed or GPS) and format (plain, compressed, Mic-E with its status); the top bar shows the active one's symbol
  and name, a tap on it switches – position, messages, terminal, everything goes under it.
- **APRS-IS**: one switch sends your position (now, regular, tracker) and messages over the internet too;
  with transmitting off it all goes over the internet only.
- **Mic-E**: the position shorter on air, with a status – and **EMERGENCY** (asked first, a red SOS in the top
  bar until ended); stations in emergency stand out in red on the map.
- **Position privacy** (Settings › My Location): your position less exact – about 200 m, 2 km, 20 km or
  110 km (APRS position ambiguity: the last digits are left out, others' maps show only the square you are
  in), for the beacon, the tracker and Mic-E; and whether speed and course, and altitude, go with it.
  EMERGENCY always goes exact.
- **Tracker**: the position button in the top bar sends your position once, or starts the tracker (▶) –
  your GPS position then goes out by itself, at a fixed interval or **smart (SmartBeaconing)** like the APRS
  and LoRa APRS trackers: rarely when standing, more often the faster you go, at once on a turn; course and
  speed included. It sends by radio while TX is on (and over the internet when chosen).
- **Your own offline map** (Settings › Offline maps): import a better map, e.g. a topographic one, from
  wherever you get it – raster tile maps in **MBTiles, PMTiles, SQLiteDB** (OsmAnd, Locus), a **ZIP** of z/x/y
  tiles, or a ZIP/7z with such files inside (7z on a computer with 7-Zip). Several maps at once; the map
  button chooses between *online*, *imported* and *basic offline*. Vector maps (Mapsforge, vector MBTiles)
  are not supported. **APRSdos maps** (the *.MAP files of the 1990s APRS for DOS, or a ZIP of them) are drawn
  as lines and labels in APRSdos colours, with an *APRSdos look* on black if you like.
- **Messages** as conversations: each with a **coloured circle and a letter** (the suffix's first, OK1ABC → A)
  and a **red count of its unread messages**; **All / Unread** filters with their counts and a **search** in
  callsigns and texts (case and accents ignored); *⋮ › Mark all as read*. Unread stays unread after a restart
  or an update. Retried until acknowledged, delivery state shown, incoming messages acknowledged
  automatically; a new message to any callsign with the round **+**. **Radio and internet** are two icons
  (a walkie-talkie and a globe), one or both, remembered. A longer text goes as several messages numbered
  1/2, 2/2 …; the conversation shows how far the station is (and how far it was when each message came) with a
  button to see it on the map; back from a conversation goes to the list first; conversations can be deleted.
- **Notifications** of a new message or chat line while you are not looking: on Android in the background (a
  tap opens the conversation; it says how many messages are unread in all), on Linux, Windows and macOS while
  the window is not in front.
- **Stations a message mentions** (OK2DE-6 in a WXNOW answer, "say hi to OK1ABC"): a small button at the
  message lists those heard with a position, how far and which way they are; a tap shows one on the map.
- **Web links** in messages, APRS Thursday and the chat are clickable; a tap first shows where the link leads
  and warns that nobody vouches for the page (it may be harmful).
- **Navigate here / Share this place** for a station or any point on the map: a navigation or map app on the
  phone (Android asks which one), or the share sheet to send it on; a web map and a copied text on a computer.
- **Positions in messages and the chat**: send yours, or any place picked on the map – as coordinates or as
  a Maidenhead locator (the map's menu shows the locator of every place); a position written in a message
  or a chat line (decimal degrees, degrees and minutes, APRS's own, a locator) opens on the map with a pin.
- **APRS OTA** (APRS › More › APRS OTA): APRS On The Air ([aprsota.org](https://aprsota.org)) made easy –
  who is on the air with distance and minutes left, a chase in one tap with the position report the bot asks for
  sent by itself, your own op (by radio) with the chasers waiting on your QSL, and a log of every QSO kept for good
  with statistics and the awards the bot gave you.
- **Spotting an activation** (Messages › Spot): SOTA, POTA, WWFF, SIOTA, GMA, WCA castles, IOTA and
  lighthouses – a self-spot goes by radio as an APRS message to APRS2SOTA, Camilla (GMA) or APSPOT, checked
  and shortened to fit, with the gateway's answer in its conversation.
- **Winlink e-mail** (APRSLink, WLNK-1): log in with one button (only three characters of the Winlink password
  go on air), list, read, reply, forward and delete e-mails, write a new one line by line – all as APRS messages.
- **Services on APRS** (Messages › Services): FIND (where a station was last heard), REPEAT (the nearest
  repeaters), WXNOW (the nearest weather), UTC, satellite passes and sunrise (9M2PJU-4), e-mail (MAILMY) –
  a tap puts the command in a message, the answer comes back as one.
- **Bulletins**: APRS messages to everybody from the stations around you – BLN0–9 news for a few hours,
  BLNA–Z announcements kept for days, group bulletins (BLN1WX) and NWS weather alerts. Those heard by radio
  always, those from the internet when the sender is within 50, 150 or 500 km (or from anywhere); a repeat is
  only counted, a new text with the same number replaces the old one; a red count in the menu and NEW on the
  unseen ones. **Your own bulletin or announcement**: the number (and a group), the text and how long (1–48 h)
  – the app shows what goes on air and how many times, then repeats it by itself (after 1, 5 and 10 min, then
  every 20 min; an announcement every hour) until the time is up or you stop it.
- **#APRSThursday**: its own section for the weekly HOTG net through ANSRVR – check in with one
  button, read the group's messages apart from your inbox (ANSRVR's relays never land in Messages), see when
  the next net starts, leave the group; by radio, internet or both, remembered.
- **Stations** heard on the radio or seen on APRS-IS: distance, direction, comment, weather, the path;
  in order of last heard, distance or callsign; a filter and a legend; the count says how many are shown of all, and an empty list says why. A station's
  details offer the map, a message and the **callbooks** (QRZ.com, HamQTH, QRZCQ – the base callsign – and aprs.fi). Stations an iGate relays from the internet by radio (third-party packets)
  show up too.
- **Position beacon** every N minutes and a *Send position now* button in the top bar; status and
  unproto. Icon (APRS symbol), comment, SSID and path in Settings.
- **Digipeater**: fill-in (WIDE1-1, for a home station) or full (WIDEn-N with a hop limit), frames
  addressed to your callsign or aliases (e.g. RELAY), the same packet only once in 30 seconds.
- **APRS-IS** (internet) with an optional RX and TX **iGate**; messages an iGate relays to you by
  radio are received and acknowledged. Instead of the area around you, a **whole APRS-IS filter** can be typed in
  (e.g. `m/100 p/OK t/n -p/CW`), remembered for each server.
- **Station telemetry** for a digipeater or an iGate (Settings › Digipeater): every 10–60 minutes the
  packets heard by radio, digipeated, gated RF→internet and internet→RF and the farthest station heard
  directly (km), as APRS telemetry over the internet, by radio or both – aprs.fi draws graphs of them.
- **Your position from a GPS**: the phone's own GPS (the default on a phone with no position typed in;
  Settings shows where it says you are), or a **USB GPS module** (NMEA, u-blox/VK-172 and the like, speed found automatically): with a fix the map,
  the beacon (with altitude) and TAK use its position; the GPS state is shown in the top bar.

### Packet radio

- **Terminal**: AX.25 connected mode to BBSes and nodes, through digipeaters if you like; a list of
  **saved BBSes** to pick from; the connect attempts with their times and a *Stop connecting* button;
  optional incoming connections. **Heard on packet** lists the nodes, BBSes and links heard (a tap to connect);
  **quick texts** go out with one tap ("73 de {me}"); each connection can be **saved to a file**; *:BELL* from the
  other side rings. Older BBSes and nodes that send **CP852, ISO 8859-2 or Windows-1250** are read right (found by
  themselves) and get our text in their code page. The link waits longer over digipeaters and on repeats, and a
  FRMR sets it up again.
- **Terminal over VARA FM**: the same terminal over VARA FM instead of AX.25 – *Connection: VARA FM*.
  VARA runs on its own (Windows, or Wine on Linux) with the radio on a sound card such as an AIOC cable;
  the app talks to it over its TCP interface (ports 8300/8301) and shows its progress, PTT and the
  transmit buffer.
- **MesNet**: the chat mode of HAM Radio Control – private messages with delivery confirmation, groups and CQ,
  through the TNC at 1200 Bd FM or 300 Bd on HF. Follows the [MesNet protocol specification](https://github.com/ia5krohrc/mesnet-protocol)
  (version 1.0). An independent implementation, not developed or endorsed by the author of MesNet; compatibility
  with HAM Radio Control "as is".
- **Files**: send a file to another station and receive files over packet radio – YAPP (the standard of
  BPQ, WinPack, Paxon) over a connected AX.25 link; a time estimate before sending, progress, speed and the
  time left while it runs; every incoming file is offered first; an interrupted transfer resumes.
- **Pictures made smaller for the air**: a photo (picked, or taken with the phone's camera) offered at several
  sizes with the size and time of each – 4 MB in an hour becomes 12 kB in two minutes; other files zipped.
- **Chat**: plain text to CQ, QST, ALL or you, heard by everybody on the frequency; automatic frames
  such as digipeater DX reports stay out. See the **[chat specification](docs/CHAT.md)** to use it
  from other software.
- **Monitor**: every frame received and sent, TNC style, with pause and clear; it can hide the APRS-IS
  lines, repeated copies (the same frame from more digipeaters), the nodes' NODES/BEACON/ID broadcasts and a
  link's acknowledgements (RR, RNR, REJ); TAK and NET/ROM frames are shown decoded.
- **BBS SERVER**: run your own packet BBS on your callsign with its own SSID – classic W0RLI / MBL / FBB
  commands, personal messages and bulletins, limits for clients, idle time, airtime and stored messages;
  settings and texts in plain files (bbs.toml, welcome.txt, …), one text file per message. While it runs,
  everything else in the app is off (the radio sits on the BBS frequency, never on 144.800); switching
  it on takes a typed confirmation. When every line is taken, a caller hears "All BBS lines are busy". The BBS
  screen edits it all without a text editor: **Settings** (bbs.toml as a form), **Users** (sysop rights, blocking)
  and **Files** (the texts with placeholders and a preview). See the
  **[BBS SERVER guide](docs/BBS.md)**.
- **TAK**: the app as a TAK station over the radio – ATAK-compatible positions and GeoChat (TAK Protocol v1
  in AX.25 UI frames), its own map with the stations coloured by team, a list of stations, messages to
  everybody or one station, your team, role and callsign in Settings; who appeared on the map and who
  moved how far is shown in GeoChat. On a phone the map and GeoChat are two screens, with the number of
  unread messages on the GeoChat icon. Its frames fit LoRa KISS modems too (MeshCore). Like BBS SERVER
  it switches everything else off. See the **[TAK specification](docs/TAK.md)**.
- **Network KISS TNC server** (computers and the Raspberry Pi): other programs – YAAC, Xastir, APRSIS32, Pat – use the
  app's TNC over TCP like Direwolf's KISS port (port 8001 by default, only from the local network). *Frames heard
  only*: everything the radio hears goes to them, what they send is dropped and the app goes on as usual. *Only the
  KISS TNC server*: they receive and transmit through it (the TX switch still rules) and the app does nothing else
  until switched back – its screen shows the programs connected and the frames that went through.

### The app

- **Delivery you can see**: a message shows sent, **repeated by a digipeater** (heard coming back), delivered,
  rejected or not delivered; the retry gaps can be set.
- **Packet log** (Monitor › Packets): every frame field by field with a hex dump; saved as a **.pcap for Wireshark**
  and opened again to look through.
- **APRS nets** from aprsnets.com in Messages › Services: which are on, who checked in, check in with one message.
- **Message history from aprs.fi** (Settings › Message history): with your own aprs.fi API key, messages written
  while this device was off, or on your other devices, are fetched into the conversations.
- **Online logbooks** (Settings › Online logbooks): QSOs from the APRS OTA log uploaded to QRZ.com (with a QRZ
  subscription's API key) and eQSL.
- **An API for other programs** (Settings › API for other programs, off until allowed): a small REST API (JSON,
  OpenAPI 3.1) to make, change and delete APRS objects and read stations and frames – a club's repeater list, a
  logger, a script. See the **[API guide](docs/API.md)**.
- **Radio paths on the map**: stations heard directly, each digipeater's coverage, packet paths drawn hop by hop.
- **ISS passes** with a one-tap position via the ISS (ARISS, 145.825 MHz); **trails as GPX / KML**.
- **LoRa APRS trackers** over Bluetooth LE (CA2RXU, Nordic UART; KISS or text); a **viscous** fill-in digipeater.
- EMERGENCY only with a real callsign; screen-reader labels on the map and the top bar.
- **Backup and restore** (Settings › Backup and restore): everything the app keeps in one zip; on a computer saved
  where you say or **once a day by itself** into a folder (a cloud or NAS folder), keeping the newest; a phone offers
  it to download. Restoring checks it, asks and starts the app again with its data – also from a computer to a phone.
  **Erase everything and start over** (with a warning and a word to type) starts the app as if new; the setup
  assistant can also be run again from Settings › Station.
- **After the start** (computers and the Raspberry Pi, Settings › App): as it was left, or straight into the
  **tracker**, the **digipeater**, the **iGate**, both, or **BBS SERVER** – or for one run `aprs-kiss --start digi`
  (also `aprs-kiss-server`, e.g. in a systemd unit).
- **The menu in sections**: APRS (map, messages, bulletins, APRS Thursday, stations), packet radio (terminal, chat,
  files, monitor, BBS, TAK) and the settings – headings in the phone's menu, gaps on a computer.
- **Top bar as a dashboard**, on a computer and on a phone: **TNC**, **IS** and **GPS** lamps green when
  working, the position / tracker button, **TX** with a red frame while transmitting is on and all red while
  a frame goes out on air (IS red for a second when something goes to APRS-IS). On a computer the lamps
  are larger and tell their state when you point at them; on a phone TNC, IS and GPS share one small block
  so the whole callsign fits.
- **Four ways to the TNC**: **KISS over TCP/IP** (Direwolf, a network bridge, a Wi-Fi TNC), a **serial/USB
  port** (the list shows the ports, with stable `/dev/serial/by-id` names on Linux; on a phone the USB port
  through an OTG cable), **Bluetooth** (a paired TNC or radio, serial port profile) and **Bluetooth LE** (KISS
  over BLE); TX delay for the TNC; reconnects by itself.
- **Sound-card modem (Direwolf)** on a computer: no TNC needed – a radio on a sound card (AIOC, DigiRig,
  SignaLink…); the app sets Direwolf up (sound card, PTT by VOX, CM108 or a serial port), starts and stops it.
- **Tune the radio from the app**: radios with a built-in KISS TNC over Bluetooth – **VGC VR-N76, BTECH
  UV-PRO, Radioddity GA-5WB** (firmware 0.7.11+) – take a frequency from *Settings › TNC connection*
  (*Tune*, and *Its own* to go back), through the KISS SetHardware command. The power cannot be set this way.
- In **20 languages**: Brazilian Portuguese, Chinese (Simplified), Croatian, Czech, Danish, English, French,
  German, Hindi, Italian, Japanese, Norwegian (Bokmål), Polish, Serbian (Cyrillic), Slovak, Slovenian, Spanish,
  Swedish, Ukrainian and Vietnamese;
  it follows the system language or you pick one in Settings.
- **Light and dark** appearance, following the system or chosen in Settings.
- **Sounds**: a beep when the radio transmits, sounds for a new APRS message, chat line and TAK GeoChat
  message – each on or off in Settings.
- **Keep the screen on**: never, while TAK runs, or always.
- **Settings in folded blocks**; the callsign is required (framed red until it is saved). The
  confirmation sentences (TAK, BBS SERVER, the licence for APRS-IS) are typed once, not every time.
- **The first start** asks for the language (the device's is offered) and shows a warning that has to
  be accepted: transmitting needs an amateur radio licence.
- Tells you when a new version is out: asks GitHub at most once a day for the latest release,
  sends nothing about you; can be switched off in Settings. On Android *Download* fetches the new .apk.
- **A log for finding faults**: *About › Copy log* puts the end of a small log in the clipboard (what went
  on before a freeze; a watchdog writes down what blocks the app). On a phone, when Android restarts the
  app's screen part in the background, it comes back on the screen you had open.

### On a phone (Android)

- The screens are in a menu that slides in from the side (☰); the top bar is a dashboard: **TNC**, **IS**
  and **GPS** lamps green when working, **TX** with a red frame while transmitting is on and all red while
  a frame goes out on air – a tap on TX switches transmitting, a tap on TNC or GPS tells their state.
- **The TNC on the phone's USB port** (OTG cable): the Quansheng with the F4HWN KISS firmware and other
  CDC-ACM TNCs, CP210x and FTDI cables; **over Bluetooth** (a paired TNC or radio with the serial port
  profile, e.g. Mobilinkd TNC3 or a handheld with a Bluetooth KISS TNC); **over Bluetooth LE** (KISS over
  BLE: a LoRa APRS tracker, Mobilinkd TNC4, PicoAPRS …, and – new, testers wanted – the Radtel RT-950 Pro with the
  [Ferrite](https://ferritefw.dev) firmware; found by a scan in Settings); or over the network.
- **The phone's GPS** as your position.
- **Running in the background** (Settings › App): receiving, beacons, messages and TAK
  go on when the app is not on screen or the phone is locked – on Android with a notification, on an iPhone or
  iPad with the blue location indicator (both need the location permission).

> **Transmitting is off by default.** Switch *Transmit* on in the top bar only if you hold an amateur
> radio licence. APRS-IS can be switched on only after typing the licence statement.

## Screenshots

Taken with the simulated TNC (`tests/fake_tnc.py --scene --tak`, `tools/screenshots.py`); click for
full size. They follow your GitHub theme, and so does the app: it uses the system's light or dark mode.

### Video

<p align="center"><a href="https://aprs.ok1sim.cz/demo.mp4"><img src="assets/demo-video.jpg" width="260" alt="Demo video: APRS & Packet on a phone"></a></p>

An 80-second tour on a phone (with the simulated TNC): the live map with trails, the way a packet came, messages,
the monitor, a BBS on packet, a picture over YAPP, APRS OTA, the digipeater and the tracker warning of a car coming
towards you. [Watch the video](https://aprs.ok1sim.cz/demo.mp4) (MP4, 14 MB).

### On a phone

<table>
<tr><td width="33%" align="center"><a href="assets/phone-map.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-map-light.png"><img src="assets/phone-map.png" width="200" alt="The map"></picture></a><br><b>The map</b></td><td width="33%" align="center"><a href="assets/phone-filter.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-filter-light.png"><img src="assets/phone-filter.png" width="200" alt="Filters and how far"></picture></a><br><b>Filters and how far</b></td><td width="33%" align="center"><a href="assets/phone-menu.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-menu-light.png"><img src="assets/phone-menu.png" width="200" alt="The menu in sections"></picture></a><br><b>The menu in sections</b></td></tr>
<tr><td width="33%" align="center"><a href="assets/phone-messages.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-messages-light.png"><img src="assets/phone-messages.png" width="200" alt="Messages"></picture></a><br><b>Messages</b></td><td width="33%" align="center"><a href="assets/phone-profiles.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-profiles-light.png"><img src="assets/phone-profiles.png" width="200" alt="Profiles (SSIDs)"></picture></a><br><b>Profiles (SSIDs)</b></td><td width="33%" align="center"><a href="assets/phone-tnc.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-tnc-light.png"><img src="assets/phone-tnc.png" width="200" alt="TNC: TCP/IP, USB, Bluetooth, BLE"></picture></a><br><b>TNC: TCP/IP, USB, Bluetooth, BLE</b></td></tr>
<tr><td width="33%" align="center"><a href="assets/phone-settings.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-settings-light.png"><img src="assets/phone-settings.png" width="200" alt="Settings"></picture></a><br><b>Settings</b></td><td width="33%" align="center"><a href="assets/phone-tak.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-tak-light.png"><img src="assets/phone-tak.png" width="200" alt="TAK map"></picture></a><br><b>TAK map</b></td><td width="33%" align="center"><a href="assets/phone-bulletins.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-bulletins-light.png"><img src="assets/phone-bulletins.png" width="200" alt="Bulletins"></picture></a><br><b>Bulletins</b></td></tr>
<tr><td width="33%" align="center"><a href="assets/phone-ota.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-ota-light.png"><img src="assets/phone-ota.png" width="200" alt="APRS OTA"></picture></a><br><b>APRS OTA</b></td><td width="33%" align="center"><a href="assets/phone-ota-ops.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-ota-ops-light.png"><img src="assets/phone-ota-ops.png" width="200" alt="Who is on the air"></picture></a><br><b>Who is on the air</b></td><td width="33%" align="center"><a href="assets/phone-ota-log.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/phone-ota-log-light.png"><img src="assets/phone-ota-log.png" width="200" alt="OTA log and statistics"></picture></a><br><b>OTA log and statistics</b></td></tr>
</table>

### On a computer

<table>
<tr>
<td colspan="2"><a href="assets/map.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-light.png"><img src="assets/map.png" alt="Map: symbols, repeaters with their frequency, a road incident, trails"></picture></a><br><sub>Map: symbols, repeaters with their frequency, a road incident, trails</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/map-search.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-search-light.png"><img src="assets/map-search.png" alt="Search on the map: only the matching stations, all in view"></picture></a><br><sub>Search on the map: only the matching stations, all in view</sub></td>
<td width="50%"><a href="assets/wizard.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/wizard-light.png"><img src="assets/wizard.png" alt="The first-start assistant"></picture></a><br><sub>The first-start assistant</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/backup.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/backup-light.png"><img src="assets/backup.png" alt="Backup and restore, once a day by itself"></picture></a><br><sub>Backup and restore, once a day by itself</sub></td>
<td width="50%"><a href="assets/bbs-tabs.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/bbs-tabs-light.png"><img src="assets/bbs-tabs.png" alt="BBS SERVER: its settings as a form, users and files in tabs"></picture></a><br><sub>BBS SERVER: its settings as a form, users and files in tabs</sub></td>
</tr>
<tr>
<td colspan="2"><a href="assets/map-radar.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-radar-light.png"><img src="assets/map-radar.png" alt="Weather radar over the map: EUMETNET OPERA radars in Europe"></picture></a><br><sub>Weather radar over the map: EUMETNET OPERA radars in Europe</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/map-filter.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-filter-light.png"><img src="assets/map-filter.png" alt="Map filters: the menu stays open while you tick"></picture></a><br><sub>Map filters: the menu stays open while you tick</sub></td>
<td width="50%"><a href="assets/map-repeaters.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-repeaters-light.png"><img src="assets/map-repeaters.png" alt="Only repeaters, with frequency, band and mode"></picture></a><br><sub>Only repeaters, with frequency, band and mode</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/map-source.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-source-light.png"><img src="assets/map-source.png" alt="Choosing the map: online, imported, basic offline"></picture></a><br><sub>Choosing the map: online, imported, basic offline</sub></td>
<td width="50%"><a href="assets/map-offline.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-offline-light.png"><img src="assets/map-offline.png" alt="Basic offline map (no internet needed)"></picture></a><br><sub>Basic offline map (no internet needed)</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/messages.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/messages-light.png"><img src="assets/messages.png" alt="Messages: conversations with unread counts, filters and search"></picture></a><br><sub>Messages: conversations with unread counts, filters and search</sub></td>
<td width="50%"><a href="assets/messages-unread.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/messages-unread-light.png"><img src="assets/messages-unread.png" alt="Only the unread conversations"></picture></a><br><sub>Only the unread conversations</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/tracker-menu.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/tracker-menu-light.png"><img src="assets/tracker-menu.png" alt="The position and tracker menu"></picture></a><br><sub>The position and tracker menu</sub></td>
<td width="50%"><a href="assets/station.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/station-light.png"><img src="assets/station.png" alt="A station's details: map, message, callbooks"></picture></a><br><sub>A station's details: map, message, callbooks</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/bulletins.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/bulletins-light.png"><img src="assets/bulletins.png" alt="Bulletins: mine going out and those heard around"></picture></a><br><sub>Bulletins: mine going out and those heard around</sub></td>
<td width="50%"><a href="assets/bulletin-new.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/bulletin-new-light.png"><img src="assets/bulletin-new.png" alt="A new bulletin: what goes on air and how many times"></picture></a><br><sub>A new bulletin: what goes on air and how many times</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/thursday.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/thursday-light.png"><img src="assets/thursday.png" alt="#APRSThursday"></picture></a><br><sub>#APRSThursday</sub></td>
<td width="50%"><a href="assets/stations.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/stations-light.png"><img src="assets/stations.png" alt="Stations with distance and direction"></picture></a><br><sub>Stations with distance and direction</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/terminal.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/terminal-light.png"><img src="assets/terminal.png" alt="Terminal: connected to a BBS over AX.25"></picture></a><br><sub>Terminal: connected to a BBS over AX.25</sub></td>
<td width="50%"><a href="assets/chat.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/chat-light.png"><img src="assets/chat.png" alt="Packet chat"></picture></a><br><sub>Packet chat</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/monitor.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/monitor-light.png"><img src="assets/monitor.png" alt="Frame monitor"></picture></a><br><sub>Frame monitor</sub></td>
<td width="50%"><a href="assets/settings-tracker.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-tracker-light.png"><img src="assets/settings-tracker.png" alt="Tracker and warnings ahead"></picture></a><br><sub>Tracker and warnings ahead</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/files.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/files-light.png"><img src="assets/files.png" alt="Files: a picture coming in over packet radio, progress and time left"></picture></a><br><sub>Files: a picture coming in over packet radio, progress and time left</sub></td>
<td width="50%"><a href="assets/files-offer.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/files-offer-light.png"><img src="assets/files-offer.png" alt="A file from another station is offered first"></picture></a><br><sub>A file from another station is offered first</sub></td>
</tr>
<tr>
<td colspan="2"><a href="assets/tak.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/tak-light.png"><img src="assets/tak.png" alt="TAK: stations by team and GeoChat"></picture></a><br><sub>TAK: stations by team and GeoChat</sub></td>
</tr>
<tr>
<td colspan="2"><a href="assets/map-lastheard.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/map-lastheard-light.png"><img src="assets/map-lastheard.png" alt="The last heard station in the map's corner, as a Kenwood shows it"></picture></a><br><sub>The last heard station in the map's corner, as a Kenwood shows it</sub></td>
</tr>
<tr>
<td colspan="2"><a href="assets/kiss.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/kiss-light.png"><img src="assets/kiss.png" alt="Only the network KISS TNC server: the programs connected and the frames"></picture></a><br><sub>Only the network KISS TNC server: the programs connected and the frames</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/bbs.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/bbs-light.png"><img src="assets/bbs.png" alt="BBS SERVER"></picture></a><br><sub>BBS SERVER</sub></td>
<td width="50%"><a href="assets/bbs-confirm.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/bbs-confirm-light.png"><img src="assets/bbs-confirm.png" alt="BBS SERVER is switched on with a typed sentence"></picture></a><br><sub>BBS SERVER is switched on with a typed sentence</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/settings.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-light.png"><img src="assets/settings.png" alt="Settings: station and profiles"></picture></a><br><sub>Settings: station and profiles</sub></td>
<td width="50%"><a href="assets/settings-tnc.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-tnc-light.png"><img src="assets/settings-tnc.png" alt="TNC: connect and disconnect right here, with the state of the link"></picture></a><br><sub>TNC: connect and disconnect right here, with the state of the link</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/settings-privacy.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-privacy-light.png"><img src="assets/settings-privacy.png" alt="Position privacy: a less exact position, no speed or altitude"></picture></a><br><sub>Position privacy: a less exact position, no speed or altitude</sub></td>
<td width="50%"><a href="assets/settings-more.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-more-light.png"><img src="assets/settings-more.png" alt="Settings: background and screen, sounds"></picture></a><br><sub>Settings: background and screen, sounds</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/settings-telemetry.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/settings-telemetry-light.png"><img src="assets/settings-telemetry.png" alt="Station telemetry for a digipeater or an iGate"></picture></a><br><sub>Station telemetry for a digipeater or an iGate</sub></td>
<td width="50%"><a href="assets/ota.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/ota-light.png"><img src="assets/ota.png" alt="APRS OTA: who is on the air, a chase, the talk with the bot"></picture></a><br><sub>APRS OTA: who is on the air, a chase, the talk with the bot</sub></td>
</tr>
<tr>
<td width="50%"><a href="assets/legend.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/legend-light.png"><img src="assets/legend.png" alt="Map legend: tags and the aprs.fi symbols shown"></picture></a><br><sub>Map legend: tags and the aprs.fi symbols shown</sub></td>
<td width="50%"><a href="assets/hearing.png"><picture><source media="(prefers-color-scheme: light)" srcset="assets/hearing-light.png"><img src="assets/hearing.png" alt="Who hears me: the digipeaters and iGates that carried your packets"></picture></a><br><sub>Who hears me: the digipeaters and iGates that carried your packets</sub></td>
</tr>
</table>

## Install (Windows)

Download **`aprs-kiss-…-windows-x64-setup.exe`** from the
[latest release](https://github.com/michalsiman/aprs-kiss-app/releases/latest) and run it, or take the
**`…-windows-x64.zip`** and unpack it anywhere. The radio on USB shows up as a COM port in Settings.

## Install (macOS)

Download **`aprs-kiss-…-macos.dmg`** from the
[latest release](https://github.com/michalsiman/aprs-kiss-app/releases/latest), open it and drag
*APRS & Packet* to Applications. The app is not signed by Apple (no paid developer account), so the
first time **right-click it › Open › Open**, or allow it in *System Settings › Privacy & Security ›
Open Anyway*. The radio on USB shows up as `/dev/cu.usbserial…` / `/dev/cu.usbmodem…` in Settings.
The app is used every day on macOS by [William McKeehan](https://github.com/mckeehan). The disk image is made on GitHub; if it gives you any
trouble, tell us in the [issues](https://github.com/michalsiman/aprs-kiss-app/issues).

## Install (Android)

Download **`aprs-kiss-…-android.apk`** on the phone from the
[latest release](https://github.com/michalsiman/aprs-kiss-app/releases/latest) and open it; Android asks
to allow installing apps from the browser or file manager once. On the phone the app reaches the TNC
**on the phone's USB port** (Settings › Connection: TNC on USB, through an OTG cable or adapter; the
Quansheng with the F4HWN KISS firmware and other CDC-ACM TNCs, CP210x and FTDI cables; Android asks once
to allow the app to use it) or **over the network (KISS over TCP)**: Direwolf on a computer, the radio
shared with [`kiss_tcp_bridge.py`](https://github.com/michalsiman/aprs-kiss-ha/tree/main/bridge), or a
Wi-Fi TNC. The screens fit a phone and are switched in a menu that slides in from the side (☰). Your position can come
from **the phone's GPS** (Settings › My Location). BBS SERVER and USB GPS modules are for computers only.
The .apk is signed with the project's own key, so a new version installs over the previous one (from
0.1.30 on; an older one has to be uninstalled once); the app tells you when one is out and downloads it.
A Google Play release is being prepared.

## Install (iPhone, iPad)

Apple lets apps onto an iPhone only through the App Store or signed by a developer account, which this
project does not have. The release has an **unsigned `aprs-kiss-…-ios-unsigned.ipa`** that you can put on
your device with a sideloading tool such as [AltStore](https://altstore.io/) or
[Sideloadly](https://sideloadly.io/), which signs it with your own Apple ID (with a free Apple ID it has
to be refreshed every 7 days). The TNC is reached over the network or over **Bluetooth LE** (KISS over
BLE – iOS lets apps use no classic serial Bluetooth).
**Used every day on an iPhone and an iPad** by [William McKeehan](https://github.com/mckeehan). Tell us how it went for you in the
[issues](https://github.com/michalsiman/aprs-kiss-app/issues), especially if something does not work.

**Step by step (Sideloadly, about 15 minutes): [docs/IOS.md](docs/IOS.md)** · also on the
**[website](https://aprs.ok1sim.cz/ios.html)**.

## Install (Linux)

**With automatic updates (Flatpak):** open
**[aprs.ok1sim.cz](https://aprs.ok1sim.cz/)** and click
*Install*, or run

```bash
flatpak install https://aprs.ok1sim.cz/aprs-kiss.flatpakref
```

(Without `--user`: Linux Mint's Update Manager and Software Manager only see the system-wide
installation, so that is where the updates show up.) It works on any distribution with Flatpak (Linux Mint, Fedora, Ubuntu with Flatpak, …). New versions
then come with your other updates, from our own signed Flatpak repository
(key fingerprint `0E31 685C C5D6 4B8C 7837  B62F 66ED ABD8 50DC 14BD`).

**Or download a package** from the [latest release](https://github.com/michalsiman/aprs-kiss-app/releases/latest)
and double-click it:

- **`aprs-kiss-…-x86_64.flatpak`**: the same Flatpak as a single file; it also updates from the
  repository above (releases from 0.1.5 on).
- **`aprs-kiss_…_amd64.deb`**: Debian, Ubuntu, Linux Mint (22.04 / Debian 12 and newer).
- **`aprs-kiss-…-linux-x86_64.tar.gz`**: unpack anywhere and run `./aprs-kiss`.

None of them needs Python. For a TNC on a USB serial port your user needs to be in the `dialout`
group: `sudo usermod -aG dialout $USER`, then log in again.

### With Python

Python 3.10 or newer.

```bash
pipx install "aprs-kiss[desktop] @ git+https://github.com/michalsiman/aprs-kiss-app"
aprs-kiss
```

Or from a checkout:

```bash
git clone https://github.com/michalsiman/aprs-kiss-app && cd aprs-kiss-app
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/flet run src/main.py      # or: .venv/bin/aprs-kiss
```

The first start opens the **setup assistant** (it can be run again from Settings › Station): your callsign,
your position and how to reach the TNC:

- **KISS over TCP** – Direwolf (port 8001), or the radio shared on the network with
  [`kiss_tcp_bridge.py`](https://github.com/michalsiman/aprs-kiss-ha/tree/main/bridge)
- **Serial port** – the radio plugged into this computer; pick it from the list
  (`/dev/serial/by-id/...` names stay the same after replugging). Your user needs to be in the
  `dialout` group: `sudo usermod -aG dialout $USER`, then log in again.

Settings and message history live in `~/.local/share/aprs-kiss/` (`APRS_KISS_DATA` overrides it).

### Trying it without a radio

```bash
.venv/bin/python tests/fake_tnc.py --port 8001 --mycall OK1SIM-7
```

A simulated TNC: stations, a weather report and messages arrive every few seconds, it acknowledges
your messages, answers chat and runs a small BBS (`OK0BBS`: H, L, B). Point the app at
`127.0.0.1:8001`. With `--tak` it also sends TAK stations and GeoChat for TAK mode.

```bash
.venv/bin/python tests/fake_vara.py --port 8300
```

A pretend VARA FM for the terminal: set Settings › VARA FM to `127.0.0.1`, port 8300, and connect
with *Connection: VARA FM* to any callsign (a small BBS answers: L, B; `NOANSWER` never answers).

### Packages

The *Release packages* workflow runs `flet build linux` once and makes the tarball, the `.deb`
(`packaging/deb/build-deb.sh`) and the Flatpak (`packaging/flatpak/`) from it, attached to each
`v*` release. The desktop entry, AppStream metainfo and icons are in `packaging/linux/`.

## Raspberry Pi: a station server with a display

A Raspberry Pi 3B, 4 or 5 next to the radio runs the app by itself – the TNC, APRS-IS, the iGate, the
digipeater and the beacon go on with no window open, and come back after a power cut (Transmit too).
**Everything is set over the web**: open `http://<the Pi>:8080` on a phone or a computer in the same network
and you get the whole app – map, messages, bulletins, settings. On the Pi's **touch screen** (5" or 7", HDMI or
DSI, 800×480 and up) the whole app runs on the whole screen – on a low screen with the phone's ☰ menu, with a
keyboard on the screen. For a plain monitor pick the dashboard (`--dashboard`): the lamps, the counters and
the last frames, stations, messages or bulletins.

<table><tr>
<td width="50%"><img src="assets/pi-app.png" alt="The whole app on a 5-inch screen (800×480)"><br><sub>The whole app on a 5" screen (800×480)</sub></td>
<td width="50%"><img src="assets/display.png" alt="The dashboard on a 5-inch screen (800×480)"><br><sub>The dashboard on a 5" screen (800×480)</sub></td>
</tr></table>

**One command to install** – a step-by-step guide (the card, the first start, the screen, the settings,
troubleshooting) is in **[docs/RASPBERRY.md](docs/RASPBERRY.md)** and on the
**[website](https://aprs.ok1sim.cz/raspberry.html)**. In short, on Raspberry Pi OS:

```bash
curl -fsSL https://aprs.ok1sim.cz/pi.sh | bash              # a screen or a monitor
curl -fsSL https://aprs.ok1sim.cz/pi.sh | bash -s -- --touch-5inch   # 5" HDMI with touch
curl -fsSL https://aprs.ok1sim.cz/pi.sh | bash -s -- --no-display    # no screen
sudo reboot
```

Then open `http://aprs.local:8080` on a phone and set up the TNC and the station. The script installs the app
into `/opt/aprs-kiss`, a systemd service `aprs-kiss`, a kiosk browser for the screen, and asks for the web
password (every browser but the Pi's own screen needs it). Run it again to update – or, since 2.11.8, tap the new
version's button in the web: the Pi downloads it, checks it, installs it and restarts by itself. On any other Linux:
`pipx install "aprs-kiss[server]"` from the release's `.whl` and `aprs-kiss-server`.

**A status e-paper display** (optional, Waveshare 3.7" HAT): the callsign, lamps, counters and the last
stations heard – and a station sending **EMERGENCY** over everything until someone acknowledges it in the app.
Set up in [docs/RASPBERRY.md](docs/RASPBERRY.md#a-status-e-paper-display-optional).

<table><tr>
<td width="50%"><img src="assets/epaper-normal.png" alt="The e-paper status display"></td>
<td width="50%"><img src="assets/epaper-sos.png" alt="The e-paper display with an EMERGENCY"></td>
</tr></table>

## How it is built

```
src/
  aprs_kiss_core/   the radio, no user interface: KISS, AX.25 (UI + connected mode), APRS,
                    APRS-IS/iGate, the station (acks, retries, limits), the BBS server (bbs/),
                    TAK (tak.py), USB GPS (gps.py), VARA FM (vara.py), APRS Thursday (thursday.py),
                    bulletins (bulletins.py), spots (spotting.py), APRS services (services.py), the TNC transports
                    (android_usb.py, android_bt.py, ble.py) and the Engine that ties it together
                    and announces events to listeners
  aprs_kiss_app/    the Flet user interface: one view per screen; the offline map data (offline/)
  main.py           entry point for `flet run` / `flet build`
packages/
  flet-ble-kiss/    a Flet extension of our own: KISS over Bluetooth LE in Dart (universal_ble)
tests/              unit tests, engine tests against fake_tnc.py and fake_vara.py
```

- **Flet** (Python, drawn by Flutter): one code base for desktop and mobile, a native window,
  no web server.
- **Transports are pluggable** (`aprs_kiss_core.connection.register_transport`): TCP and
  serial are built in; Android USB host, classic Bluetooth (SPP) and Bluetooth LE are transports of
  their own, without touching the KISS/AX.25 code. Bluetooth LE goes through the app's own Flet
  extension (`packages/flet-ble-kiss`), which `flet build` puts into every platform's build; a run from
  source without it simply does not offer Bluetooth LE.
- The core modules are the same as in the Home Assistant integration (`hub.py` there,
  `engine.py` here). The plan is to publish the core as one package both use.

Privacy: the app collects nothing; see the [privacy policy](https://aprs.ok1sim.cz/privacy.html).

## Platforms

Linux, Windows and Android are used every day; macOS, iPhone and iPad too (William McKeehan).

| | Linux | Windows | macOS | Android | iOS |
|---|---|---|---|---|---|
| KISS over TCP | ✅ | ✅ | ✅ | ✅ | ✅ (sideloaded) |
| USB serial | ✅ | ✅ (COM ports) | ✅ | ✅ (OTG: CDC-ACM, CP210x, FTDI) | ❌ (iOS) |
| Bluetooth TNC (SPP) | ✅ (as a serial port: rfcomm) | ✅ (as a COM port) | – | ✅ (paired, in Settings) | ❌ (BLE only) |
| Bluetooth LE TNC (KISS over BLE) | ✅ | ✅ | ✅ | ✅ | ✅ |
| USB GPS module | ✅ | ✅ (COM ports) | ✅ | – | ❌ |
| Phone's own GPS | – | – | – | ✅ | ✅ |
| VARA FM | ✅ (VARA in Wine) | ✅ | VARA on another computer | VARA on another computer | VARA on another computer |
| BBS SERVER | ✅ | ✅ | ✅ | – (computers only) | – (computers only) |
| Running in the background | ✅ | ✅ | ✅ | ✅ (Settings, with a notification) | ✅ (Settings, with the location indicator) |
| Keep the screen on, sounds | ✅ | ✅ | ✅ | ✅ | ✅ |

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

## Credits and licence

- Written by [Michal Šiman](https://github.com/michalsiman) ([OK1SIM](https://ok1sim.cz/)) together with
  [Claude Code](https://claude.com/claude-code); co-authors **[Russell, KV4S](https://github.com/Russell-KV4S)** and
  **[William McKeehan, KI4HDU](https://github.com/mckeehan)** (macOS, iPhone and iPad).
- User interface by [Flet](https://flet.dev) (Flutter), maps by [flutter_map](https://github.com/fleaflet/flutter_map)
  through flet-map, map data © OpenStreetMap contributors.
- Offline map from [Natural Earth](https://www.naturalearthdata.com/) (public domain) and
  [GeoNames](https://www.geonames.org/) (CC BY 4.0).
- APRS parsing by [aprslib](https://github.com/rossengeorgiev/aprs-python).
- Which device a station sends with, from the [APRS device identification database](https://github.com/aprsorg/aprs-deviceid)
  (OH7LZB and volunteers, CC BY-SA 2.0).
- Station icons on the map from the [aprs.fi APRS symbol set](https://github.com/hessu/aprs-symbols) by OH7LZB
  ([our fork](https://github.com/michalsiman/aprs-symbols)); where each symbol comes from and its licence: its COPYRIGHT.md.
- [F4HWN firmware](https://github.com/armel/uv-k1-k5v3-firmware-custom) for the Quansheng UV-K1/K5 V3 by **Armel F4HWN**,
  its [KISS TNC app](https://github.com/armel/uv-k1-k5v3-firmware-custom/wiki/App-KISS-TNC) by **F4WAT**.
- **MesNet by IA5KRO Alessandro**: the [MesNet protocol specification](https://github.com/ia5krohrc/mesnet-protocol) (CC BY 4.0;
  [our fork](https://github.com/michalsiman/mesnet-protocol)) and its reference program
  [HAM Radio Control](https://sourceforge.net/projects/hamradio-control/). Our MesNet chat is an independent
  implementation, not developed or endorsed by IA5KRO; compatibility with HAM Radio Control is provided "as is".

MIT licence, see [LICENSE](LICENSE).
