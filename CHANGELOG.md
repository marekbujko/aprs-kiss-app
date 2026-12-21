# Changelog

Stable versions are 1.0.0, 1.1.0, 1.2.0 …; between them come **betas** (1.0.1, 1.0.2 …, tagged
`vX.Y.Z-beta`, pre-releases on GitHub) for testers. The app tells about a new beta only when
*Also offer beta versions* is ticked in Settings; Flatpak and Linux Mint's update manager get stable ones only.

## 2.15.0 – 2026-12-21

The packet terminal of 2.14.0 was tested on the air against a LinBPQ node (#115); from that, and:

- **Packet terminal: no second RR after answering a poll** (#115): when the node polls while our acknowledgement
  is still waiting for T2, the answer to the poll carries it, and the waiting one is no longer sent a moment later.
- **Raspberry Pi e-paper display**: the counters no longer run over their frames – a five- or six-digit number
  gets a smaller font, and a bigger one is shortened (1.2M).
- Help: a node's FRACK at 1200 Bd has to be longer than the airtime of its whole window plus our answer (three
  236-byte frames take 5–6 s), or it polls and sends again before our acknowledgement arrives.

## 2.14.0 – 2026-12-18

- **Packet terminal: no reply into a node's burst of frames** (#115): each frame that comes starts the wait before
  answering (T2) again, and it is long enough for another frame of the same length at 1200 Bd (1–3 s), so the
  acknowledgement goes once the node has stopped, not after its first frame. What you type waits for it too and
  carries the acknowledgement. *Settings › TNC* sets the wait by hand (0 = automatic).
- **Persistence and slot time** for the TNC (*Settings › TNC*), sent with the TX delay; 0 leaves the TNC's own.
- **Bluetooth serial ports on a Mac** (#111, William McKeehan; `/dev/cu.ICOMBTID-5200` and the like, #6): when the radio isn't there the
  app now waits longer and longer between tries (up to a minute) instead of paging it every 3 seconds. A link that
  drops right after opening backs off the same way instead of being reopened every 2 seconds.
- **"Data arrives, but no KISS frames"**: a serial TNC that sends bytes for 30 s without one KISS frame gets a note
  on what usually helps (the speed, the radio's KISS mode, another program on the port).
- **Serial ports open exclusively** on macOS and Linux: a second program on the same port is reported ("in use by
  another program") instead of the two silently stealing each other's bytes. A port that does not open within
  20 s is given up and tried again later.
- **Not connected: why, and when the next try comes**: the TNC status (its tooltip, a tap on a phone, *Settings ›
  TNC*) adds "again in 16 s" to the reason; "in use by another program" and "did not open within 20 s" are
  translated.
- **Bluetooth switched off** is waited out: the app looks every 5 seconds and connects soon after Bluetooth is back,
  instead of backing off to a minute.
- **Android, classic Bluetooth**: when neither serial-port socket connects, RFCOMM channel 1 is tried directly (for
  radios with a missing or wrong service record); a dropped link keeps Android's reason in app.log.
- **Bluetooth LE**: every step (finding the services, the MTU, notifications, each write) has its own time limit, so
  a radio that stops answering fails fast; a device without the KISS service lists the services it has; a dropped
  link logs the platform's reason with its code (Android's GATT status, Apple's CBError).
- **Bluetooth LE device list**: only what looks like a TNC – a device offering KISS (or a BLE UART), a Benshi radio, a
  TNC's name – is listed; watches, earbuds and phones (Apple's devices always) are left out. *Show all devices* lists
  the rest without a new scan. app.log says what each TNC found advertises.
- **Picking a Bluetooth LE device is smoother**: while the scan runs (a few seconds) the list is locked and a ring
  turns where the refresh button was, instead of a message on top and a list that closed by itself when the devices
  came in.
- The Bluetooth, Bluetooth LE and USB device lists can only be picked from, no longer typed into (a serial port can
  still be typed).
- *Settings › TNC*: switching **Use a TNC** off disconnects at once, so the Disconnect button (which stayed even with
  the TNC off) is gone. Switched on, the TNC connects only with Save or *Save and connect*, shown as soon as the
  switch is on; *Save and reconnect* applies changed settings.
- **Link details** in *Settings › TNC*: the connection in plain lines to copy into a bug report (what it is, how long
  it has been up, bytes and KISS frames, the last error and the next try), also written to app.log. On Android with a
  classic Bluetooth TNC also the phone's view of the device and **Scan channels**, which tries every Bluetooth serial
  channel of the radio and only listens – nothing is ever sent.
- Help: why the radio may not transmit although packets go out (the radio's own KISS or data settings).
- app.log says what the TNC connection is ("serial /dev/cu.…, 9600 Bd, Bluetooth"), how long a lost link lasted and
  how many bytes and KISS frames came, and each new reason a TNC is unreachable once.
- **Area objects** (APRS 1.2, chapter 11; #114, William McKeehan): circles, ellipses, boxes, triangles (open or filled) and lines with a
  corridor, in the 16 colours of the specification. Received ones are drawn on the map and a tap shows what they
  are; they go when killed or too old. *My APRS objects* can make one: pick the shape, colour, fill and size, and
  see it on the map before sending.
- **A preview of a new object**, any object: *How others will see it* in the dialog shows its symbol, name and
  tag as other maps will, and *Preview on map* draws it there (an amber ring) before anything is sent. The
  button is never greyed out: with something missing, a tap says what.
- Under an area's sizes, *sent as*: the spec sends a size in steps (0.5 mi goes as 0.41 mi), a corridor in whole
  miles.
- The object dialog scrolls on a phone and with the keyboard up; it no longer runs under Cancel and Send.
- The object dialog fits its fields: no empty band under them on a tall window, the frequency, tone and offset
  labels on one line, the templates' button inside the dialog. *My APRS objects* is only as tall as its list.
- **Items** (`)NAME!…`) are read too: aprslib skipped them, so they never reached the map.
- **An icon picker** (#112, William McKeehan) for my station (*Settings › Station*, each profile) and for objects, instead of the short lists:
  search by name (English or Czech) or by code, the whole primary and alternate tables, and **overlays** (0–9, A–Z)
  on the alternate table's symbols, sent in plain and compressed positions and in objects and shown on the map.
- **The window comes back where it was** on a computer (#110, William McKeehan): its place, size and whether it was maximized. A place on a
  screen that is gone is not used.
- **Map trails keep their shape on a long drive** (#108, William McKeehan): past the limit, the points nearest a straight line go first (the
  start and the newest quarter stay); our own trail keeps up to 1,000 points. Before, a long drive kept almost
  nothing of its first hours.
- *Who hears me › My track (GPX)* saves every recorded point of the last 24 hours, not the map's thinned trail.
- **Tracker on an iPhone or iPad** (#109, William McKeehan): with *More accurate (the GPS all the time)* off (the new default), the GPS rests
  between beacons while the app is on screen and comes back before each beacon or as soon as you move. Off screen
  the trail no longer has holes. The first beacon waits up to 30 s for a good fix.
- **Transmitting on without a TNC**: a beacon that went out over APRS-IS counts as sent, instead of being tried again
  at every tick.
- app.log says each position sent (where to, and the fix's accuracy and age) or refused and why, and what the tracker
  waits for.
- **Quit on Android** too (#113, William McKeehan): at the bottom of the menu, as on an iPhone. It asks first, then closes the TNC, GPS and
  internet connections, saves everything and ends the app, its notification and its place in the recent apps.

## 2.13.0 – 2026-12-15

Stable version with the betas 2.12.1 – 2.12.3 below, and:

- **How the map draws the stations** (#101, William McKeehan) moved from the map's menu to *Settings › Appearance*:
  APRS icons, coloured tags, spreading out overlapping stations and the station tags (now right in the block, no
  dialog of their own); kept with Save like the rest of Settings.
- **Routes, one by one** (#102, William McKeehan): every file, route and waypoint has an eye to show or hide it;
  *Follow* and *Follow backwards* for a single route; a colour per route; a tap on a route on the map opens a box
  with its length and buttons; *Settings › Routes and markers* lists the same, in an order set by dragging.
- **Monitor search and filters** (#107, William McKeehan): only the matching lines are shown, also as new ones
  arrive; besides any text, `source:`, `to:`, `path:`, `type:`, `object:` and `port:` terms, a comma for either,
  a minus to leave out, `*` and `?`. *Show packets* in a station's details opens the Monitor filtered to it, with
  its last packet kept from before a restart.
- **Hide unverified stations** (#106, William McKeehan; off by default): stations that logged in to the internet
  without a passcode, e.g. CWOP weather stations, are left off the map and the station list. Never a station heard
  on the radio; the packet log still shows them.
- **Keep the screen on while plugged in** (#105, William McKeehan): a new choice in *Settings › App* – handy in a
  car; a computer without a battery counts as plugged in.
- **BTECH UV-PRO, Vero VR-N76 and other Benshi radios pair from the app** on an iPhone, iPad or Mac (#103, William
  McKeehan): before, they connected over Bluetooth LE but never transmitted. The radio has to be in pairing mode the
  first time. Bluetooth LE errors now say what to do and go to app.log.
- Tests pass without Flet again, as CI runs them, and on macOS (#104, William McKeehan).

## 2.12.3 – 2026-12-14 (beta)

- **Settings in a new order** (#99, William McKeehan): what most people set first comes first – App, Station,
  My Location, Tracker, TNC connection, APRS-IS, Digipeater, Messaging – and the "set once" blocks at the end.
- **A new Appearance block** with the theme (light, dark, as the system), the colour scheme and the menu hidden
  behind ☰; App keeps the language, units, formats, the start, updates and the background. The light/dark choice
  is now called *Theme*.
- **Save floats** at the bottom of the screen while something in Settings is changed and not saved, wherever the
  form is scrolled to; if saving fails, the reason shows right there.
- The README (English and Czech) brought up to date (#100, William McKeehan).

## 2.12.2 – 2026-12-13 (beta)

- **Station profiles** (#79, #96, #98, William McKeehan): each profile has a **name** (Home, Mobile, En Route…),
  several may share an **SSID** (only one is active at a time), and there can be **as many as you like**, in the
  order you drag them to. The top bar shows the active profile's name with its callsign-SSID under it.
- **Each profile sends its own way**: *Sends my position* – only when I send it, a beacon every N minutes, the
  tracker at a fixed interval or with SmartBeaconing; *My position from* – a fixed position (typed in or picked on
  the map) or the GPS; the **position format** (plain, compressed, Mic-E) with its **Mic-E status**. Switching to a
  profile starts or stops the tracker as it says; the position button in the top bar still does in between.
  **Mic-E EMERGENCY** is one switch for all profiles and stays on across a switch until it is ended.
  *Settings › My Location* now holds only the GPS and the privacy settings.
- Settings saved before carry over: every profile starts with what was in use so far, named after its
  callsign-SSID. A profile from before with the beacon on becomes a *Beacon* profile, so switching to it stops a
  running tracker.
- **First start** (#97, William McKeehan): the app's logo behind its dialogs, one dialog at a time without a flash
  of the one before, and the assistant scrolls on a short screen (a phone with its keyboard up).
- **Run the setup assistant again**: *Settings › Station*, filled in with what is set now.
- **Erase everything and start over** (*Settings › Backup and restore*, at the bottom): all settings, profiles,
  messages and history erased, the app starts as if new. It says what will be lost and wants a word typed
  (ERASE, or the word in your language) first; the offline maps stay, and what it erased is kept once more in
  before-restore.zip. Not on the station server.
- The assistant closed any other way (e.g. Android's back gesture) no longer leaves only the logo on screen.
- **About**: co-authors Russell KV4S and William McKeehan KI4HDU.

## 2.12.1 – 2026-12-13 (beta)

- **Map trails in colour** (#94, William McKeehan): every station's trail has a colour of its own, chosen from its
  callsign (a colour picked by hand in the station's details still wins; your own trail stays red). With *Fade
  stations not heard for* on, a faded station's trail is dashed and faint like its symbol. A **Track** box in the
  station's details keeps its trail on the map even with the trails off; stations that had a colour chosen before
  are tracked already.
- **Position from gpsd** (#80, William McKeehan): *Settings › My Location › gpsd* – on Linux, a Raspberry Pi or a
  Mac with gpsd running, or another computer's gpsd on the network; which gpsd and whether it answers is shown.
- **macOS, iPhone and iPad** are used every day (William McKeehan) – the README and the guides say so now.
- Serbian: one more text in Cyrillic.

## 2.12.0 – 2026-12-12

Stable version with the betas 2.11.1 – 2.11.10 below, and:

- **The Raspberry Pi's e-paper display in the KISS TNC server mode**: KISS TNC SERVER with the address and port,
  the TNC and TX lamps, frames received, sent and dropped, the programs connected and the last 10 frames. The local
  API now runs in that mode too, for reading only (GET /status tells the mode and the server's state).
- **Serbian all in Cyrillic**: some 400 texts were still in Latin script. Danish and German name a digipeated
  frame right.
- **Guides**: the network KISS TNC server, the Raspberry Pi's update from the web and its e-paper KISS screen, and
  the API's mode in docs/RASPBERRY.md and docs/API.md; new screenshots.

## 2.11.10 – 2026-12-12 (beta)

- **Weather alerts** (#85): the NWS alert feed's area lists are read whole (numbers without leading zeros, a list
  going on into another state), the full statements sent to SKY are recognised, and the alerts have a screen of
  their own instead of being mixed with the bulletins.
- **Tracker on a phone** (#91): a long press on the position button opens the tracker menu – on a touch screen its
  tooltip took the press and the tracker could not be started or stopped.
- **Tracker settings…** (#93) in that menu opens Settings at the Tracker block, not at the top.
- **Quit on iOS** (#92): at the bottom of the menu; it stops the TNC, GPS, APRS-IS and sessions, saves everything
  and ends the app (with *Keep running in the background* iOS would keep it going).
- **Network KISS server** on the station server's web opened on a phone: the setting is there now (it was hidden by
  the phone's browser).
- **About**: Russell, KV4S as co-author; William McKeehan among those who helped with the code.

## 2.11.9 – 2026-12-12 (beta)

- **Network KISS TNC server** (Settings › TNC): other programs (YAAC, Xastir, APRSIS32, Pat …) use the app's TNC over
  the network like Direwolf's KISS port – TCP, port 8001 by default, only from the local network. *Off*; *On – frames
  heard only* (every frame heard goes to the programs, what they send is dropped, the app goes on as usual); *Only the
  KISS TNC server* (the programs receive and transmit through it, the TX switch still rules, and the app does nothing
  else – no APRS, APRS-IS, beacon, digipeater; the web and the Pi's display show only KISS TNC SERVER with the
  programs connected and the frames, until switched back).
- **Fix**: the station server's page no longer ends with *Timeout waiting for invoke method listener for
  Map.center_on* when the map was asked to move while the browser tab was in the background.

## 2.11.8 – 2026-12-12 (beta)

- **Update from the web on a Raspberry Pi**: the station server's *new version* button no longer only opens the
  release page – it downloads the new version, checks it against the SHA-256 GitHub publishes and, after *Install*,
  installs it and restarts (about a minute off the air; settings and data stay). No SSH and no installer run needed.
  Works on a Pi set up with the Raspberry Pi installer; betas when *Also offer beta versions* is ticked.

## 2.11.7 – 2026-12-12 (beta)

- **Compressed position** (Settings › Location › Position format: Plain, Compressed or Mic-E): a compressed beacon
  is shorter on air and exact to about 1 m, with course and speed. A less exact position chosen for privacy goes
  plain, as compression has no way to blur it.
- **Messages without numbers** (Settings › Messaging › Number messages and wait for an acknowledgement, on by
  default): off, each message goes once, without a number, and nobody acknowledges it – for old radios and services
  that do not cope with message numbers.

## 2.11.6 – 2026-12-12 (beta)

- **Services in groups** (#89, Messages › Services): Stations, Weather, Time and sky, Repeaters, Mail, Nets and
  groups, each folded with its services listed. Every service has a one-line summary, its details under ⓘ and all
  its documented commands. New services: WHOIS, ECHOMY (the way your message went), WXBOT (NWS forecast, USA),
  EMAIL-2, QRX (messages missed while off the air), ANSRVR and CQSRVR.
- **Commands with arguments in a small form**: the words the service knows to pick from (a day, a band, REPEAT's
  features), fields for the rest (a place, a callsign, an address), the message as it will go and its length.
  FIND and WHOIS also offer the stations you wrote to lately; in a conversation with a service its commands are
  buttons above the message field.
- **iOS: keep running in the background** (#90, Settings › App): receiving, beacons, messages and TAK go on with
  the phone locked. iOS shows the blue location indicator meanwhile; the app asks for a rough position unless the
  tracker or navigation runs, to spare the battery.

## 2.11.5 – 2026-12-11 (beta)

- **A weather report station among the Services** (Messages › Services): one message brings the weather at your
  position (WRH) or in a city (W city), earthquakes near you (?EQ) or HF band conditions towards a direction and
  distance (?HFR NE 3000). Your position has to be on aprs.fi; it is a single station, so it may not always answer.
- **?WX? answered by your weather station**: when one of your objects carries a WXNOW.TXT file, a ?WX? query heard
  by radio gets its weather, read fresh, by radio.
- **?APRSV answered** with the app's name and version.

## 2.11.4 – 2026-12-11 (beta)

- **Last heard box on the map** (#88, off by default; Settings › App): a small box in the map's bottom left corner
  with the last station or object heard, as a Kenwood radio shows it – the symbol, the callsign and the radio it
  sends with, the time, how far and which way, speed and course, the Mic-E status, a weather station's readings,
  the comment and the way it came (the digipeaters, the iGate). *Details* and *Message* buttons; × hides it until
  the next station. Stations heard by radio, or by radio and the internet.

## 2.11.3 – 2026-12-11 (beta)

- **No grey screen when an EMERGENCY bar shows on a phone** (#86): on a narrow screen the bar now has the text on
  one line and its buttons under it.
- **Mic-E comments without the radio's marks** (#87): a Kenwood or Yaesu handheld puts its own marks around the
  comment (`>testing^` from a TH-D74); only the text is shown now.

## 2.11.2 – 2026-12-10 (beta)

- **Position button: a tap sends your position**: the button in the top bar now sends your position right away
  (by radio when transmitting is on, over the internet when chosen there). Hold it (or right-click it) for its menu
  with the tracker and the rest; a tap anywhere outside closes the menu.
- **E-paper status on a Raspberry Pi**: the app's name in two lines in the middle of the header, and the display
  follows the app's language (Settings › App).
- **Station server (Raspberry Pi)**: the app's own icon and name when you add it to a phone's home screen (it was
  Flet's); a phone's tab in the background no longer fills the log with errors on every packet heard.

## 2.11.1 – 2026-12-10 (beta)

- **Your weather station on the map** (#84, computers): an APRS object can take the **WXNOW.TXT** file your weather
  station program writes (Cumulus, Weather Display, WeeWX, Meteobridge…). Each time it goes out the weather is read
  fresh and sent with the weather symbol; a file not updated for 30 minutes is not sent. Weather objects from
  others now show their wind (it was read as the object's course and speed).
- **Trails over APRS-IS**: a tracker beaconing more often than once a minute kept only a few points; now only real
  copies from other iGates (the same position) are left out.
- **APRS-IS filter without the message groups**: the automatic filter no longer asks for ALL, QST and CQ from the
  whole world. Type `g/ALL/QST/CQ` into your own filter in Settings › APRS-IS if you want them.
- **Quit button** on computers, at the bottom of the left bar (and in the ☰ menu), asking like closing the window
  (#67).
- **Fade quiet stations**: the clock menu on the map has *Fade stations not heard for* (never by default) – a quiet
  station is drawn faded until heard again (#8).
- **⌘Q quits on a Mac from the map too**: the map keeps only the arrow keys (letters used to turn or zoom it).

## 2.11.0 – 2026-12-10

Stable version with the beta 2.10.1 below, and:

- **No crash when the keyboard opens over APRS Thursday** (a phone): the keyboard resized the map under the screen,
  and redrawing it stopped the app with "Control must be added to the page first".

## 2.10.1 – 2026-12-10 (beta)

- **Message groups are off by default**: over APRS-IS, messages to ALL, QST and CQ came from the whole world. A new
  install reads none; an update from 2.10.0 clears the ALL, QST, CQ it set by itself. Add groups in Settings ›
  Messaging when you want them.
- **A message to a group opens the group**: its notification says "N0CALL → CQ", and a tap on it (or on the bar in
  the window) opens the group's conversation instead of a private one with the sender.
- **Radar strength** in the map menu under *Weather radar* (10–90 %, 35 % by default instead of a fixed 60 %): rain
  over the whole country no longer hides the roads.
- **ISS passes**: the next one "in 14 h 5 min" instead of "in 845 min"; on a phone the last column is no longer cut
  off.
- **Help in Settings**: every block has its ? in every language (Online logbooks and Weather alerts got chapters,
  Backup and restore is found in all 20 languages), and every chapter describes all of its block's fields.

## 2.10.0 – 2026-12-10

Stable version:

- **A station sending EMERGENCY is not missed**: a Mic-E EMERGENCY from any other station sounds a siren, gives
  the system's notification and puts a red bar over every screen – who, how far, since when, with **Show** and
  **Acknowledge** – until it is acknowledged or the station sends another kind of position. Settings ›
  Notifications can switch it off. REST API: `GET /api/v1/status` lists them (`emergencies`),
  `POST /api/v1/emergencies/ack` acknowledges.
- **A highlighted station that goes silent** (Settings › Notifications › *When it goes silent for* 10 min – 2 h):
  one alert when a station heard since the start has gone quiet, another when it is back.
- **Raspberry Pi: its own Wi-Fi in the field** – install with `--hotspot`: no network for about two minutes and
  the Pi makes its own Wi-Fi *APRS-(the Pi's name)* (the app at `http://10.42.0.1:8080`), and goes back to a known
  Wi-Fi when it is in reach.
- **Raspberry Pi: a status e-paper display** (Waveshare 3.7" HAT, optional): callsign, lamps, counters, the
  last stations heard – and an EMERGENCY over everything until acknowledged. Script and steps in
  [the Raspberry Pi guide](docs/RASPBERRY.md#a-status-e-paper-display-optional).
- **Map: dead reckoning** (thanks to mckeehan): from a moving station's last course and speed, a dotted line to
  a faded symbol where it would be now, with a widening arc of uncertainty, for 10 minutes.
- **Message groups** (APRS 1.2 ch. 14, thanks to mckeehan): ALL, QST and CQ by default (Settings › Messaging),
  each in its own conversation with the sender over each message, never acknowledged; send to a group from
  *New message*.
- **Messages** (thanks to mckeehan): cancel pending, Re-TX with the same number, edit; an unacknowledged message
  marked red with Re-TX; the new message number format `{MM}AA` with reply-acks.
- **Queries as APRS 1.2 ch. 15 says** (thanks to mckeehan): sent once, without a number, never acknowledged;
  `?APRS?` answered with position and status; *Additional queries…* (`?APRSO`, `?APRSM`, `?APRSH CALL`, `?APRST`).
- **Settings regrouped** (thanks to mckeehan): *My Location*, *Messaging* and *Notifications* blocks.

## 2.9.0 – 2026-12-09

Stable version:

- **Raspberry Pi: a USB TNC that drops off after transmitting comes back by itself** (Settings › TNC, a serial or
  USB TNC on a Pi: *Recover the TNC after a USB dropout*). RF in the USB cable can knock the TNC off USB until
  the Pi restarts. 30 s after it is gone the Pi's USB controllers are reset; if it is still gone a minute later,
  the Pi restarts – at most once in 30 minutes, and only after the TNC has worked since the app started.
  See [the Raspberry Pi guide](docs/RASPBERRY.md).
- **Restart the Raspberry Pi now** (same place): from anywhere over the web, asked first.
- **The time in the top bar** (hours:minutes) before the TNC lamp, on a computer and the Raspberry Pi's web.
- The Raspberry Pi installer lets the app's user run exactly the USB reset and `systemctl reboot` as root
  (`/etc/sudoers.d/aprs-kiss`); run it again on an existing install.

## 2.8.0 – 2026-12-09

Stable version:

- **A USB TNC is found again in another socket** (Linux, Raspberry Pi): when the saved USB serial port is gone and
  exactly one USB serial port is there, the app opens that one. With two or more (a GPS, a radio's CAT port) it
  does not guess and says the saved one is missing.
- **Raspberry Pi 5: its debug connector is no longer offered as a TNC port** (`/dev/ttyAMA10`). With the TNC
  unplugged it was the only port in the list; chosen, it opened without error and the TNC looked connected
  while nothing came in.
- **REST API**: `GET /api/v1/status` also says how long ago the TNC sent its last frame (`tnc_last_frame`) and
  how long it has been connected (`tnc_connected_for`), so a display can tell a silent port from a working TNC.

## 2.7.0 – 2026-12-09

Stable version with the betas 2.6.1–2.6.2 below, and:

- **Raspberry Pi installer**: its closing summary (the web address, how to change the password) is printed again;
  run without a terminal (over SSH with a command), it says how to set the web password later instead of an
  error.

## 2.6.2 – 2026-12-09 (beta)

- **The REST API tells the station's counters**: `GET /api/v1/status` now also says whether the TNC and APRS-IS
  are connected, how long the app has run, and what it has counted since: frames heard, decoded, duplicates,
  unreadable, digipeated, sent, the iGate's traffic and the stations heard. A script of your own can show them,
  for example on a small e-paper display on the Raspberry Pi. See [the API guide](docs/API.md).

## 2.6.1 – 2026-12-09 (beta)

- **Web addresses without https:// are links** (#70): an address with a known ending, such as `aprsota.org/…` from
  the APRS OTA bot or `aprs.fi`, opens like other links (after the same question) in messages, the chat, bulletins,
  MesNet and the nets. Callsigns, locators, frequencies and file names stay plain text.
- **Phone: the welcome assistant fits the screen in every step** (#69): the texts of step 3's checkboxes ran off
  the right edge of the dialog.

## 2.6.0 – 2026-12-08

Stable version with the betas 2.5.1–2.5.3 below, and:

- **Older hardware TNCs** (Settings › TNC connection, serial port): an MFJ-1270/1278, TAPR TNC-2, AEA/Timewave
  PK-232/PK-88/PK-900 or Kantronics KPC/KAM that wakes up in its command mode is now typed into KISS each time the
  app connects – pick the TNC (*Older TNC*) or type its commands, one per line. A TNC already in KISS ignores them.
  *Leave KISS mode when disconnecting* gives the TNC back to its command mode, for programs that expect it there.

## 2.5.3 – 2026-12-08 (beta)

- **Windows: the update installs itself** (#65): the update dialog downloads the new version's installer, checks it
  against the SHA-256 GitHub publishes (without one, the release page opens as before), and after *Install* the app
  closes, the installer puts the new version in and starts it again. Settings and data stay.
- **The app really ends when it is closed** (#67): on Windows it could stay running in the background after Quit,
  to be ended only in the Task Manager. Now the process ends a few seconds after the window closes, once everything
  is saved.
- **APRS OTA: plan an op ahead** (#68): *Plan an op* (the day, the start in local time, a description) with the bot's
  rules checked before sending, the planned ops listed with *Cancel plan*; *Ping*, and while hosting *Time left*
  and *Blast* (one message to everyone on the op).
- **Settings › TNC connection:** Connect and Disconnect that cannot save (an invalid field elsewhere in the settings)
  put the switch back and say why, instead of seeming to do nothing (#66).

## 2.5.2 – 2026-12-07 (beta)

- **US weather service alerts (NWS) by their areas** (#64): an alert to NWS-WARN, NWS-WATCH, NWS-ADVIS … is judged on
  the Bulletins screen by how far its counties and zones are, not its sender; the map fills them red, yellow or blue
  (Settings › Weather alerts: on/off, the fill, clearing them). A cancel ends an alert, and it leaves at its end time.
  The outlines of all US counties and forecast zones come with the app and are refreshed once a month. The alerts
  are asked from APRS-IS only while the station is in or near the US; an alert for zones the app has no outline of
  (marine zones) is shown within the board's distance only when heard by radio.
- **Weather warning areas** (multiline objects) count as Warnings in the station filter, and are shown however far
  they are.
- **New versions are looked for while the app runs too** (once a day), not only after the start: an app left running
  for days (an iGate, a digipeater) did not hear of a new version until it was started again.

## 2.5.1 – 2026-12-07 (beta)

- **Message history from aprs.fi:** with your own aprs.fi API key (Settings › Message history), messages that arrived
  while this device was off, or were exchanged on another device with an SSID of the same callsign, are merged into
  the conversations. Asked at the start and when messages are looked at (at most once in 10 minutes, longer after
  failures) and from the Messages menu; nothing is transmitted or acknowledged. A failed fetch is shown under the
  aprs.fi link.

## 2.5.0 – 2026-12-06

Stable version with the betas 2.4.1–2.4.2 below, and:

- **Dialogs close reliably:** Close (and the like) closes the dialog even while a message bar is shown over it. Before,
  it closed the message bar and the dialog stayed open; switching an ended object on in the object list could also
  open the list twice.

## 2.4.2 – 2026-12-06 (beta)

- **One station filter for the map and the station list:** a filter button on both screens with the same choices –
  sources (radio, radio via iGate, APRS-IS, TAK on the network, TAK over the radio) and types (warnings, weather
  stations, repeaters, digipeaters and iGates, moving stations, other stations), each with All / None, plus objects
  and the distance limits. Everything is shown by default; a change shows on both screens. Each station has exactly
  one type. A saved "show only these kinds" map filter is turned into the matching hidden types. On the station list
  the filter button replaces the globe button (APRS-IS is now one of the sources).
- **TAK users in the station list:** ATAK, WinTAK and iTAK heard on the network and TAK / UV-CORE users heard over
  the radio are listed with the APRS stations – team colour, distance, team, role, speed and battery; a tap shows
  them on the map.
- **First start: Done closes the assistant** even when the update notice appeared behind it; the update notice now
  disappears by itself after ten seconds.

## 2.4.1 – 2026-12-06 (beta)

- **MesNet on HF: the tip corrected** (as the author explained, specification section 9): with adaptive speed HAM
  Radio Control sends CQ and group messages at 62 Bd and starts at 62 Bd with a station not heard for an hour, so
  its users should always fix 300 Bd to work a TNC station – not only on weak signals.
- **MesNet on Python 3.10:** sending a longer (compressed) message failed with an error; the packaged builds were
  not affected.

## 2.4.0 – 2026-12-06

Stable version:

- **MesNet follows the official MesNet protocol specification 1.0** (github.com/ia5krohrc/mesnet-protocol), linked
  from *About* and the MesNet screen; tested against its reference frames.
- **MesNet has its own line in the menu** (under Packet Radio, after Chat), with the count of unread messages – it
  was a tab of the Chat screen, easy to miss.

## 2.3.0 – 2026-12-06

Stable version with everything of the betas 2.2.1–2.2.2:

- **MesNet chat** (*Chat › MesNet*), compatible with the MesNet mode of HAM Radio Control by IA5KRO: private messages
  with delivery confirmation, groups and CQ, the stations heard with their locators, over the TNC at 1200 Bd FM or
  300 Bd on HF. An independent implementation, not developed or endorsed by IA5KRO; compatibility with HAM Radio
  Control "as is", without any guarantee (agreed with the author). On HF the other station should set a fixed
  300 Bd. The robust 62-baud mode and file transfer stay in HAM Radio Control.
- **Network analysis** (*More › Network analysis*): how the stations heard reach you – directly by radio, via
  digipeaters, from an iGate, or from the internet only – what would be left with the internet down, the
  digipeaters bringing the most stations, a query by radio over the path back, and a CSV export.
- **The API for scripts of your own** instead of plug-ins: stations, the network analysis, the frames on the air
  and (when allowed in Settings) sending messages and queries; an example script in docs/examples.
- **The map: TAK users from the network drawn again** as a coloured square with the callsign, not a grey box.
  Thanks to a contributor.

## 2.2.2 – 2026-12-06 (beta)

- **MesNet chat** (*Chat › MesNet*), compatible with the MesNet mode of HAM Radio Control by IA5KRO: private messages
  with delivery confirmation, groups and CQ, the stations heard with their locators, over the TNC at 1200 Bd FM or
  300 Bd on HF. Experimental: the robust 62-baud mode and file transfer stay in HAM Radio Control.

## 2.2.1 – 2026-12-06 (beta)

- **Network analysis** (*More › Network analysis*): how the stations heard reach you in the last 1, 6 or 24 hours –
  directly by radio, by radio via digipeaters, by radio from an iGate, or from the internet only – what would be
  left with the internet down, the digipeaters bringing the most stations, a query to a station by radio over the
  path back, and a CSV export (#59).
- **The API for scripts of your own** instead of plug-ins (#60): `GET /stations` and `/network` (the same
  analysis), `GET /packets` (the frames heard and sent, followed by long polling) and, only when *Settings › API ›
  Also send messages and queries* is ticked, `POST /send` (a message or a query, also over a chosen path; at most
  10 in 10 minutes). An example script in docs/examples/network_report.py.
- **The map: TAK users from the network drawn again** as a coloured square with the callsign, not a grey box.
  Thanks to a contributor.

## 2.2.0 – 2026-12-05

Stable version with everything of the betas 2.1.1–2.1.2:

- **Monitor: search.** The magnifier opens a search field: every hit is highlighted, the arrows (or Enter) go from
  one to the next (*2/10*), and the funnel shows only the lines with the text.
- **APRS OTA log to QRZ Logbook and eQSL**: *Upload to QRZ* / *Upload to eQSL* in the log send the QSOs not there
  yet, with the band you pick (2 m or 70 cm), and mark them. The login goes in *Settings › Online logbooks*
  (QRZ needs a subscription with the Logbook API). Thanks to a contributor.
- **Linux: the window's title bar dark with the dark look** on X11 desktops (Cinnamon, MATE, Xfce).
- **Monitor › Packets on a phone**: the buttons as icons and the note on its own line – the note no longer runs
  down the screen one letter a line.

## 2.1.2 – 2026-12-05 (beta)

- **Linux: the window's title bar dark with the dark look** (X11 desktops such as Cinnamon, MATE, Xfce): the bar
  drawn by the desktop follows the app's appearance, not only the desktop's theme.

## 2.1.1 – 2026-12-05 (beta)

- **Monitor: search.** The magnifier opens a search field: every hit is highlighted, the arrows (or Enter) go from
  one to the next (*2/10*), and the funnel shows only the lines with the text.
- **APRS OTA log to QRZ Logbook and eQSL**: *Upload to QRZ* / *Upload to eQSL* in the log send the QSOs not there
  yet, with the band you pick (2 m or 70 cm), and mark them (*QRZ ✓*, *eQSL ✓*). The login goes in
  *Settings › Online logbooks* (QRZ needs a subscription with the Logbook API). Thanks to a contributor.

## 2.1.0 – 2026-12-04

Stable version with everything of the betas 2.0.1–2.0.3:

- **Android: the update downloads in the app** even when the app saw a new release before its Android package was
  uploaded – a tap on *Update* asks GitHub again, and such a release is looked at again in 10 minutes, not a day.
- **The map**: the bar in one line on a phone (slightly smaller buttons on a narrow screen); search across the
  whole width on a phone with the ✕ inside the field; search finds your own station, and the map count includes
  it, so *Found* and *On the map* agree.
- **One look**: the message field the same in Messages, the chat, the terminal, APRS Thursday, APRS OTA and
  GeoChat (the terminal's field no longer has a typewriter font); the same slightly rounded corners on *More* in a
  station's details, the "back to my position" button, the navigation panel, the zoom buttons and the side rail.
- **Stations**: *151 of 371* instead of *151 / 371* (or just the number when all are shown), and a tap on it says
  why the rest are hidden; the queries menu wraps its long lines on a phone.

## 2.0.3 – 2026-12-04 (beta)

- **Android: the update downloads in the app again** when the app saw a new release before its Android package was
  uploaded (it then opened the release page in the browser and looked again only a day later). A tap on *Update*
  now asks GitHub again, and a release without its package is looked at again in 10 minutes.
- **Map search across the whole width on a phone**, the ✕ inside the field at its end, next to the count found.
- **The map count includes your own station** – it is on the map too (while searching, when its callsign has the
  text), so *Found* and *On the map* agree; the details behind the count include it as well.
- **The same corners everywhere**: *More* in a station's details has the corners and the height of the buttons
  beside it; the "back to my position" button, the navigation panel, the distance chips in the filter, the zoom
  buttons and the side rail's highlight are slightly rounded like the rest.

## 2.0.2 – 2026-12-04 (beta)

- **Stations: a clearer count**: instead of *151 / 371* it says *151 of 371* when some heard stations are hidden,
  or just the number when all are shown. A tap on it says why the rest are hidden: their age (the clock button on
  the map), the map filter, the search or the globe button. The phone has no tooltips, so this was not explained.
- **The queries menu in Stations** (*Stations around*, *iGates around*): long lines wrap inside the menu instead
  of running out of it.

## 2.0.1 – 2026-12-04 (beta)

- **The map bar in one line on a phone**: its buttons are a little smaller on a narrow screen (40 instead of 48
  points), so all eight fit a 360-point wide phone; on a computer they stay as they were.
- **Map search finds your own station** too, and the number found sits inside the field, so *Nothing found* no
  longer runs off the screen.
- **The message field looks the same everywhere**: the terminal's field no longer has a typewriter font, and
  Messages has the same height on a phone as everywhere else – one look in Messages, the chat, the terminal,
  APRS Thursday, APRS OTA and GeoChat.

## 2.0.0 – 2026-12-03

The second big version: everything of the betas 1.19.1–1.19.18, and more. In short:

- **A new look**: four quiet colour schemes to choose from (Sage, Slate, Sand and the Classic indigo), slightly
  rounded corners on every button, field and dialog, and **one message field on every screen** – the field across
  the width, the icons, the counter and the send button under it, in Messages, the packet chat, the terminal, APRS
  Thursday, APRS OTA and TAK GeoChat. Days are marked in every message list (*Today*, *Yesterday*, the date).
- **Much faster**: the app sends the phone only what changed on the screen shown, not the whole app – APRS Thursday
  and APRS OTA answer a tap at once even with hundreds of messages (sending: 177 → 16 ms; on a phone many times
  less waiting); their bubbles are kept and the newest 150 drawn.
- **20 languages**: Japanese, Chinese (Simplified), Hindi and Vietnamese are new.
- **A first-start assistant** (callsign, position – typed, on the map or from GPS –, APRS-IS and/or a TNC, the TX
  button) and **restore from a backup** in it; **backup and restore** of everything, once a day by itself on a
  computer.
- **The map**: search (from 3 characters it shows only the matching stations and brings them into view; ✕ goes
  back), trails of the length you choose (#54), weather warnings' areas (NWS multiline objects, #27), the most
  detailed imported map on top (#1), radio paths and digipeater coverage, ISS passes, stations exactly where they
  are (#14), the counter and overview of the whole map, the map opens where you left it.
- **Messages and services**: delivery shown as *sent* and *repeated by a digipeater*, message templates in every
  message field, APRS nets (aprsnets.com), MAIL, messages without accents, a sound when a message is acknowledged,
  OTA bot answers as notifications.
- **Stations**: search behind a magnifier, *Forget all heard stations* (#38).
- **BBS SERVER without a text editor**: tabs with its settings as a form, users and files.
- **Radios and links**: files and packet chat over VARA and Data2G, LoRa APRS trackers over Bluetooth LE (Nordic
  UART), TAK on the network (ATAK, WinTAK, iTAK) with our APRS icons (#44), the fill-in digipeater's viscous delay,
  your own APRS-IS filter (#13), start straight into the tracker, digipeater, iGate or BBS, a macOS hint for silent
  Bluetooth ports (#6), Icom serial ports at 38400 Bd, a clear pick list for the digipeater path with your own paths.
- **Monitor**: a packet log with fields and hex, saved and opened as a Wireshark .pcap.
- **Android**: the app updates itself (download, check, one tap), one app instead of two after an update, unread
  messages stay in the notifications, longer battery life.
- **Raspberry Pi**: the installer uses a browser already there (Chromium or Firefox, `--browser`).
- **Settings**: the appearance and colours are kept only with Save (leaving asks), the disk never fills up by itself.

## 1.19.18 – 2026-12-03 (beta)

- **One message field everywhere**: the packet chat, the terminal, APRS Thursday, APRS OTA and TAK GeoChat look
  like Messages – the field across the whole width, under it the icons on the left and the counter and the round
  send button on the right.

## 1.19.17 – 2026-12-03 (beta)

- **Search on the map**: a magnifier in the map bar opens a field. From the third character the map shows only
  the stations and objects whose callsign or name has the text – among all on the map, not only those on screen
  – and brings them into view: it only moves when they fit at the present zoom, and zooms out when they do not.
  The ✕ or the back gesture closes the search and the map goes back to where it was.
- **Stations: search behind a magnifier** too – it opens a field with a ✕; neither search closes with a tap
  elsewhere.
- **Appearance and colours are saved with Save**: they show at once when picked, but leaving Settings without
  saving asks, and Discard brings the saved look back.
- **Slightly rounded corners** for every button, chip and form field instead of round pills; the ⋮ sits at the
  right end of a line; the map bar's buttons keep the same spacing when lit.

## 1.19.16 – 2026-12-03 (beta)

- **Colour schemes**: Settings › App › Colours offers four – Sage (soft green, the new default), Slate (muted
  blue), Sand (warm beige) and Classic (the indigo the app had so far). Quiet surfaces, warm in the light and a
  calm blue-grey in the dark, cards with a thin frame instead of a shadow; the change shows at once.
- **Four more languages**: Japanese, Chinese (Simplified), Hindi and Vietnamese – 20 in all, picked by the system
  language or in Settings.
- **Days in the message lists**: a faint line with *Today*, *Yesterday* or the date where a new day begins – in
  Messages, APRS Thursday, APRS OTA, TAK GeoChat and the packet chat; the messages themselves show only the time.
- **Map trails of the length you choose** (#54, thanks to Russell): the trails button offers Off and 15 min to
  24 h (30 min as before by default); stations' tracks are kept for a day, older parts thinned out.

## 1.19.15 – 2026-12-03 (beta)

- **Map counter counts the whole map**: *On the map: N* and the map overview (farthest station, counts) now take
  every station on the map that passes its filters, not only those around the part on screen – zooming in or
  moving the map no longer changes them.

## 1.19.14 – 2026-12-03 (beta)

- **Weather warnings' areas on the map** (#27): the NWS warnings and watches of the US weather servers (WXSVR,
  SPCSVR) carry the outline of the warned area in the object (APRS multiline objects); it is now drawn on the map
  in its colour and line style – red tornado, yellow severe thunderstorm, blue test, green mesoscale discussion;
  warnings solid, watches dashed, areas with a faint fill. A tap inside one says what it is and who sent it. The
  object's comment is shown without the encoded outline, and a cancelled or old warning takes its area with it.
  The map menu's *Weather warnings (areas)* switches them off.

## 1.19.13 – 2026-12-03 (beta)

- **Imported offline maps: the most detailed one on top** (#1): where imported maps overlap, the one with the most
  detail shows where it has tiles, and the broader one around it and when zoomed out – whatever order they were
  imported in. Settings › Offline maps › *The most detailed map on top* is on by default; switched off, the order
  of the list counts (the first map on top) and arrows move the maps.

## 1.19.12 – 2026-12-03 (beta)

- **Message templates everywhere**: your own ready-made texts for every field where a message is written – the
  packet chat, messages (and SOTA/POTA spots), bulletins, APRS Thursday, APRS OTA (commands, chase, QSL, going on
  the air, signing off), TAK GeoChat, Winlink e-mail, object comments and the terminal. The text-icon button next
  to the field puts one in; nothing is sent by itself (the terminal still sends at once while connected). One list
  for the whole app, in Settings › Message templates or *Manage templates…* under any template button. Variables
  are filled in when picked: {me} your callsign, {call} the other station, {grid} your locator, {dist} the
  distance to the other station, {time} local time, {utc} UTC time, {date} today, {greeting} GM / GA / GE. The
  terminal's old quick texts are kept, first in the list.
- **Android: the app updates itself**: *Update* downloads the new version in the app (with progress, checked
  against the release's checksum), the first time asks to allow *Install unknown apps* for APRS & Packet, and
  then Android asks *Update?* – one tap, settings and data stay. If the download fails, the browser is offered as
  before. Works from this version on, so try it with the next one. (The Google Play version is updated by Google
  Play.)
- **Android: one app, not two**: opening the app from the installer after an update (or from a notification or
  a plugged-in radio) brings the running app to the front instead of starting a second copy next to it.

## 1.19.11 – 2026-12-03 (beta)

- **Longer battery life on phones** – the app wakes up much less while it waits:
  - in the background the phone's GPS gives a fix every 20 s instead of 10 s unless the tracker or navigation runs;
    without background running, the location stream stops while the app is off screen (it stays when the
    tracker, timed beacons, navigation or TAK mode needs it);
  - the background service holds the Wi-Fi awake only for connections inside the local network (a network TNC,
    TAK on the network, the API for other computers) – not for APRS-IS;
  - a Bluetooth or BLE TNC that is switched off or out of range is tried again less and less often (2 s up to
    60 s) instead of every 3 s; USB and serial ports stay quick, and coming back to the app tries at once;
  - a USB TNC on Android is read with fewer wake-ups, without receiving any later;
  - the tracker, bulletins, the TAK gateway and the map's camera and radar wait for something to happen instead
    of checking every few seconds; the heard stations are saved only when they changed;
  - the app's watchdog sleeps while the app is not on screen, and short sounds free the phone's audio player.
- Not yet tried on many phones: if packets stop coming with the screen locked on Wi-Fi, please tell us.

## 1.19.10 – 2026-12-03 (beta)

- **Our APRS icons in ATAK and WinTAK** (#44): Settings › TAK › *Save the icon set for TAK* saves the map's APRS
  symbols as an icon set (a ZIP) – import it once into ATAK (*Import › Local SD*) or WinTAK (drag it onto the map),
  and *TAK on the network* draws every station with the same symbol as our map. Without the set, TAK shows its usual
  marker as before.
- **Map overview counts the whole map**: the nearest and the furthest station (and the number of points and
  callsigns) in the *On the map* overview now come from everything on the map, not only from the part on screen.
- **TX and IS lamps stay red twice as long** after sending, so they are easier to notice.
- **macOS, Bluetooth serial port**: when a Bluetooth port (such as an Icom radio's) stays silent for 30 seconds
  after connecting, the app says what usually helps – disconnect the radio in macOS Bluetooth settings (keep it
  paired), switch Bluetooth off and on, make sure no phone holds the radio, check the speed.
- **Fixes and polish**: the TAK gateway checks the values it sends and receives and closes its sockets cleanly;
  cancelling a file over VARA before it starts and a failed VARA connection are cleaned up; the station list
  refreshes at once after *Forget all heard stations*; saving the chat on a computer no longer holds the screen;
  closing the APRS OTA dialog while a command is sending is safe; the Files connection choice follows VARA being
  switched on or off.
- **Android in the background**: when the phone's GPS is not the position source, the background service asks only
  for passive location (saves battery); while the app is not on screen it no longer redraws its screen, polls the
  map or downloads weather radar. Answers of the APRS OTA bot arriving meanwhile stay unread until you come back.

## 1.19.9 – 2026-12-02 (beta)

- **Files over VARA and Data2G**: Files › *Connection* **VARA · Data2G** sends the file through a VARA session
  (VARA FM, VARA HF or Data2G's VARA port) instead of AX.25 packet – the modem checks every block and repeats what
  did not arrive, much faster than 1200 Bd. With *Accept files* on, the app also answers VARA connect requests, so
  files and keyboard chats over VARA come in too.
- **Packet chat over VARA FM**: Settings › TNC › *VARA FM (KISS)* connects the TNC to VARA FM's KISS port (check its
  number in VARA FM), so the packet chat and APRS go over VARA FM; *Data2G (HF)* does the same for Data2G.
- **No VARA or Data2G on phones**: they are programs for a computer, so the phone version no longer shows their
  settings, buttons or connection choices (the generic TCP connection to a TNC stays).

## 1.19.8 – 2026-12-02 (beta)

- **TAK on the network (ATAK, WinTAK, iTAK)** – Settings › TAK › *TAK on the network*, without TAK mode:
  - the heard APRS stations go to TAK clients as Cursor on Target: on a computer or a Raspberry Pi to the
    multicast group 239.2.3.1:6969 (WinTAK, ATAK and iTAK on the network hear it without any setup), on a phone to
    ATAK on the same phone (127.0.0.1:4242). Each one a neutral unit by its APRS symbol (car, plane, helicopter,
    ship, weather station, digipeater, house) with its callsign, comment, speed and course; TAK greys it out
    30 minutes after it was last heard. *Only those heard by radio* leaves out internet stations.
  - TAK users on the network (their positions on the multicast group) show on the map as small squares in their
    team's colour. Nothing of it goes over the radio. More in docs/TAK.md.

## 1.19.7 – 2026-12-02 (beta)

- **APRS OTA is quicker and shows it is working**: *Chase* (and every command to the bot) puts a spinner on the
  button and in the header at once and locks the dialog, so a second tap sends nothing twice; the dialog closes
  once the command went out, or stays with the reason when it could not. The screen no longer rebuilds its whole
  feed and the list of ops on every bot answer and every 20 seconds – only what changed is sent to the phone.
- **The position button only fills in, never sends**: in the packet chat and in Messages it asks *My current
  position* or *Pick a place on the map…* and puts the coordinates into the text; you send it yourself. The map's
  long-press *into the chat* items work the same way now.
- **Packet chat**: a bigger input (two to five lines, the text wraps; Enter sends, Shift+Enter a new line) with a
  character count – past one frame it says into how many frames the text goes. The ⋮ menu saves the conversation
  as a .txt file and deletes the whole chat after a question (it cannot be undone).

## 1.19.6 – 2026-12-02 (beta)

- **APRS OTA answers as notifications**: a chaser on your op, a QSL or an award from the OTA bot now comes as a
  notification like a message (a tap opens APRS OTA; on Android it stays until APRS OTA is opened), and as a bar
  when another screen is open. Before, only the count in the menu showed it.
- **Forget all heard stations** (#38): a button in Stations clears the list and the map after a question – handy
  at a new place or for a test. New stations fill in again as they are heard; messages, objects and history stay.
- **Many fixes from a code review** (thanks to a contributor): config saves no longer race, the phone's GPS retries
  after an error and stops on exit, the menu toggle no longer rebuilds the whole window, map follow and the scale
  bar's edge case, TAK labels upright on a rotated map, missing screen refreshes, the terminal's `-0` SSID and VARA
  choice, saving files on the desktop and the web, object delete dialogs, field labels kept; the low-disk notice
  now also shows right after boot.

## 1.19.5 – 2026-12-02 (beta)

- **Message delivery**: besides delivered / rejected / not delivered, a message now shows *sent* and *repeated by a
  digipeater* – the app heard its own message come back, so it is on its way (which digipeater, how many tries).
  The retry gaps are set in Settings › Station (30, 60, 120, 240 s by default).
- **Packet log** (Monitor › Packets): every frame heard and sent, field by field with a hex dump; *Save capture* writes
  a .pcap that Wireshark decodes (AX.25, APRS), *Open capture* loads one back to look through – never transmitted.
- **APRS nets** (Messages › Services): the nets of aprsnets.com – on now or next, how many checked in – and *Check in*
  puts the net's message ready to send, with your locator for your town.
- **LoRa APRS trackers over Bluetooth LE**: the Nordic UART service (CA2RXU firmware and other BLE bridges), in KISS or
  TNC2 text – the app tells by itself. The **fill-in digipeater waits 5 s** and stays quiet when a wide digipeater
  repeated the packet first (viscous delay, on by default).
- **Radio paths on the map** (map menu): green lines to the stations heard directly, each digipeater's coverage in its
  colour, and a packet's way through digipeaters drawn hop by hop for a few seconds.
- **Trails as GPX or KML** from a station's card (More), your own GPS track from *Who hears me*.
- **ISS passes** (map menu): the next 48 hours above 10° – when, how long, how high, from where to where; *Send my
  position via the ISS* (path ARISS, radio only) and *Tune 145.825 MHz*. The orbit from CelesTrak, worked out in the
  app (within seconds of the full SGP4 model).
- **Safer EMERGENCY**: it cannot be switched on without a real callsign (not N0CALL). Map markers and the EMERGENCY
  chip carry labels for screen readers.
- **The disk never fills up by itself**: what the app writes on its own has limits – terminal logs (180 days, 100 MB),
  the BBS log (rotated at 1 MB), the recorded track (a week, 50,000 points), received files (refused when they would
  not fit, cut off when bigger than announced), daily backups (never without end). Under 300 MB free all of it pauses,
  the station goes on, and the app says so – for unattended stations on an old PC or a Raspberry Pi.
- **Restore from a backup in the first-start assistant**: moving to a new computer or phone takes one button.
- **Unread messages stay in the phone's notifications** until they are read (also those that came while the app was on
  screen); the notification goes once everything is read.
- **Fixed**: with internet stations hidden, a station heard by radio yesterday and on APRS-IS now showed as heard
  minutes ago; the map and the list now count only what the radio heard.
- **MAIL** (aprs.wiki/mail) in Messages › Services: mail and groups between APRS stations.
- A KML trail is one line (it was imported back as two).

## 1.19.4 – 2026-12-02 (beta)

- **Stations exactly where they are** (#14): *Spread out overlapping stations* in the map menu (on by default, as
  before) can be switched off – every marker then stays on its station's position, over each other if need be, with
  no grey lines. A tap on markers lying over each other lists every station there to pick from (your own included).
- **Your own APRS-IS filter** (#13): Settings › APRS-IS takes a whole filter instead of the radius, e.g.
  `m/100 p/OK t/n -p/CW`, sent to the server as it is; each server remembers its own (handy for special servers).
- **After the start** (computers and the Raspberry Pi, Settings › App): as it was left, or straight into the tracker,
  the digipeater, the iGate, both, or BBS SERVER – with Transmit on where it needs it. For one run only:
  `aprs-kiss --start digi` (`tracker`, `igate`, `digigate`, `bbs`), also for `aprs-kiss-server` and through
  `APRS_KISS_START`; such a run leaves the saved settings as they were.

## 1.19.3 – 2026-12-02 (beta)

- **Backup and restore** (Settings › Backup and restore): one zip with everything the app keeps – settings and
  profiles, messages and history, routes, Winlink, the BBS (offline maps are left out). On a computer it is saved where
  you say, and with *A backup once a day* ticked the app saves one by itself into a folder you pick (a cloud or NAS
  folder is best), keeping the newest ones. A phone offers the zip to download. *Restore from a backup…* checks the zip,
  asks, and starts the app again with its data; what it replaced is kept in `before-restore.zip`. A backup from a
  computer restores on a phone and back.

## 1.19.2 – 2026-12-02 (beta)

- **BBS SERVER without a text editor**: the BBS screen has tabs. *Settings* is all of `bbs.toml` as a form (the name,
  sysop, address, limits, how long messages are kept, who may connect, blocked callsigns, the beacon; the comments in
  the file stay). *Users* lists everyone who has connected: add a callsign, give the sysop's rights, block, unblock or
  delete. *Files* is an editor for `bbs.toml`, `welcome.txt`, `help.txt`, `info.txt` and `users.toml` – placeholders
  put in at the cursor, a preview of what a caller sees, the default text back with one button, and a file with a
  mistake is never saved. A running BBS takes every change at once, connected users stay. Settings › BBS SERVER keeps
  the SSID and a button to these tabs.

## 1.19.1 – 2026-12-02 (beta)

- **A first-start assistant**: after the language and the warning, four short steps – the callsign, where the station
  is (coordinates, a locator, a place picked on the map or a GPS) and how it connects (APRS-IS with a server suggested for your region,
  the passcode worked out by itself; a TNC, whose settings then open; or both) and, last, the TX button: the app
  transmits by radio only while TX in the top right corner is on. *Skip* leaves Settings as before.
- **The map opens where you left it**, at the same scale (with the tracker on, at you, as before). The first time,
  with no position known, over the country the device is set to – not over Czechia for everybody.
- **Pick your position on the map** (Settings › Station › *Pick on the map*, and in the assistant): zoom and move
  the map, tap the place, OK – the coordinates go into the fields. The assistant also offers the phone's GPS or, on a
  computer, a GPS receiver on USB.
- **Messages without accents** (Settings › Station): for radios that show only plain letters – many Kenwoods and
  Yaesus turn "Děkuji" into garbage. With it on, messages, bulletins, APRS Thursday and OTA go as "Dekuji";
  Cyrillic and other scripts stay as they are. Off by default.
- **Icom radios over a serial port**: picking a port whose name says ICOM (e.g. an ID-5200's Bluetooth port on a Mac)
  fills in 38400 baud, with a note that this is only what worked with some Icom radios – not confirmed for every model.
- **A sound when your message is acknowledged** (Settings › Sounds, on by default): a short high "ding-ding".
- **Sturdier in many corners**, thanks to a contributor: the BBS server (a typo in its files, Ctrl-Z, `LL 0`), Winlink
  (the telnet login, B2F proposals, the mailbox), Android USB and Bluetooth and Bluetooth LE reconnects, VARA after an
  error, Direwolf, GPS sentences, YAPP file transfers, the APRSLink login challenge, notifications and update checks.

## 1.19.0 – 2026-12-01

Everything from the 1.18.1 – 1.18.3 betas:

- **Weather radar on the map** (map menu → *Weather radar*): live rain over the online map – the NEXRAD mosaic in
  the US, LibreWXR elsewhere (the EUMETNET OPERA radars in Europe), to zoom 12, a new picture every 5 minutes.
  Thanks to a contributor!
- **APRS OTA: the position for a chase goes the way the CHASE went** – over the internet too, also without a TNC.
- **A tap on Chase, Send or the like is answered at once**: the dialog closes and the line clears right away, and a
  second tap while the message is still on its way no longer sends it again (APRS OTA, messages, APRS Thursday).
- **Transmit stays as it was when switching profiles**: on stays on, off stays off.
- **Sturdier packet connections**: the wait for an answer grows with the digipeaters on the way and with each
  repeat in a row; a FRMR from the other side sets the link up again instead of leaving it hanging.
- **Letters from older BBSes and nodes** (CP852, ISO 8859-2, Windows-1250) read right, and ours go out in their
  code page too.
- **Terminal**: *Heard on packet* (nodes, BBSes and links, a tap to connect), *quick texts* ("73 de {me}") and
  *save to a file*; *:BELL* from the other side rings.
- **Monitor**: hide repeated copies, the nodes' NODES/BEACON/ID broadcasts and a link's acknowledgements; NET/ROM
  decoded.
- **BBS SERVER** tells a caller "All BBS lines are busy" instead of a silent refusal.
- **Menus open under their buttons**; sturdier input checks (thanks to a contributor).

## 1.18.3 beta – 2026-12-01

- **Letters from older BBSes and nodes**: text that is not UTF-8 is read in the code page it reads best in (CP852,
  ISO 8859-2 or Windows-1250 – Czech, Slovak and other BBSes), shown in the link's state, and our text goes out in
  it too; a letter split between two frames no longer turns into "�".
- **Terminal**:
  - *Heard on packet* (MHEARD): nodes, BBSes and links heard on packet, with the way and the frames; a tap fills
    in the callsign and path.
  - *Quick texts*: prepared lines ("73 de {me}") sent with one tap, editable.
  - *Save to a file*: each connection's text in logs/DATE_CALL.txt.
- **Monitor**: a third filter hides a connected link's acknowledgements (RR, RNR, REJ); on a phone the hint gives
  way to the buttons.

## 1.18.2 beta – 2026-12-01

- **Weather radar on the map** (map menu → *Weather radar*): live rain over the online map – the NEXRAD
  mosaic (Iowa Environmental Mesonet) in the US, LibreWXR elsewhere (the EUMETNET OPERA composite in Europe).
  A new picture every 5 minutes while the map is shown; its time is in the map's corner, and a picture older
  than 30 minutes is not shown. Thanks to a contributor!
- **Sturdier packet connections**: the wait for an answer grows with the digipeaters on the way (10 s direct,
  15 s over one, 20 s over two) and with each repeat in a row (up to 3×), so a busy channel gets fewer needless
  repeats; a FRMR from the other side sets the link up again instead of leaving it hanging.
- **Monitor**: hide repeated copies (the same frame from more digipeaters) and the nodes' NODES, BEACON and ID
  broadcasts – two buttons beside the internet one; NET/ROM frames are decoded (the nodes' route lists, network
  packets) instead of showing as raw bytes.
- **BBS SERVER**: when every line is taken, a caller hears "All BBS lines are busy" instead of a silent refusal.
- **:BELL** on a connected link: when the other side sends *:BELL* (or *:RING*) on a line of its own, the app rings.

## 1.18.1 beta – 2026-12-01

- **APRS OTA: the position for a chase goes the way the CHASE went** – by the internet too, also without a TNC.
  It used to go by radio unless beacons to APRS-IS were on, so with no TNC the bot said "No position report".
- **Transmit stays as it was when switching profiles** (another callsign or SSID): on stays on, off stays off.
- **Menus open under their buttons** (tracker, map age, filter, map source), so the buttons beside stay seen.
- **Sturdier input checks**: nonsense numbers (NaN, infinity) in the position, the objects API and local weather
  are refused or skipped; a bad Content-Length or a date at the end of the calendar no longer breaks the objects
  API; an object can be renamed also with the most objects out; APRSdos maps may start with a comment line.
  Thanks to a contributor!

## 1.18.0 – 2026-12-01

Everything from the 1.17.1 – 1.17.5 betas:

- **APRS queries**: in a station's details (*More*) ask where it is, its status, whom it hears directly and which
  way your packet goes to it; *Stations* asks everyone around (?APRS?, ?IGATE?). The app answers such queries
  itself too (Settings → Station), at most once in 5 minutes.
- **Alerts about highlighted stations**: when one comes on the air after an hour's silence, comes near you, or is
  heard directly – a notice, a sound and a system notification.
- **Weather and telemetry graphs** of the last day in a station's details.
- **The packet's way on the map**: the station, the digipeaters that repeated it, the iGate and you.
- **Digipeater path from a list** in Settings → Station; any other path can still be typed in.
- **APRSOTA**: a host's "@CALL QSL" is a QSL, logged with the chaser; "waiting for QSL" ends with the activation;
  the screen is quicker on a phone.
- **Czech and other non-Latin letters go out right** (UTF-8) in own packets, messages and RF-to-IS gating.
- **Bluetooth LE TNC** no longer crashes the app when the link drops; KISS writes no longer interleave.
- **Web server: /display needs the password** from another computer too.
- Sturdier AX.25 connections, offline maps, routes and TAK; our own packet gated back from the internet is
  ignored; spots above 1 GHz keep their frequency.
- **About** lists a contributor who helped with the code – thanks!

## 1.17.5 beta – 2026-12-01

- **Bluetooth LE TNC no longer crashes the app** on a phone when the link drops or data comes in
  ("on_lost: tuple index out of range").

## 1.17.4 beta – 2026-12-01

- **APRS queries**: in a station's details (*More*) ask where it is, its status, whom it hears directly and which
  way your packet goes to it (?APRSP, ?APRSS, ?APRSD, ?APRST). *Stations* asks everyone around (?APRS?, ?IGATE?).
  The app answers such queries itself too (can be turned off in Settings → Station), at most once in 5 minutes.
- **Alerts about highlighted stations**: when one comes on the air after an hour's silence, comes near you, or
  is heard directly – a notice, a sound and a system notification (Settings → Station).
- **Weather and telemetry graphs** of the last day in a station's details (the graph button in the title);
  telemetry uses the station's own channel names, units and equations.
- **The packet's way on the map**: *More* → *Packet's way on the map* draws the station, the digipeaters that
  repeated it, the iGate and you, with the hops and distance listed below.
- **APRSOTA**: "waiting for QSL" ends with the activation (or after its longest time); the empty feed no longer
  points to a button that is not there.
- **About** lists a contributor who helped with the code.

## 1.17.3 beta – 2026-12-01

- **Czech and other non-Latin letters go out right**: own comments, messages and packets gated from radio to
  APRS-IS are sent as UTF-8 (they turned into "?" before).
- **Packet radio (AX.25 connections)**: an acknowledgement outside the window is ignored, and a repeated frame
  that asks for an answer gets one, so a stalled link recovers sooner.
- **Offline maps**: files are closed when a map fails to open (Windows kept them locked), names with "#" or "?"
  open, and removing a map can never remove the maps folder itself.
- **Routes**: a KMZ is unpacked only up to 20 MB, and the library never reads or deletes files outside its folder.
- **TAK and UV-CORE**: broken or oversized data from the network is skipped instead of upsetting the app.

Thanks again to a new contributor for all of these.

## 1.17.2 beta – 2026-12-01

- **APRSOTA screen is quicker on a phone**: the talk with the bot is no longer built anew every 20 seconds; only
  new messages are added.
- **APRSOTA "@CALL QSL"**: the QSO is logged with the chaser (not "QSL") and the chaser leaves the waiting list.
- **Web server: /display needs the password** from another computer too (it could show traffic and switch TX
  on); the password file is created readable by you only.
- **Our own packet gated back from the internet** is recognised and ignored.
- **KISS writes no longer interleave** (beacon, ACK, digipeated packet at once – mattered over Bluetooth LE);
  a TNC that fails right after connecting is reconnected cleanly, as is APRS-IS.
- **Spots above 1 GHz**: "1296.200 MHz" stays 1296.2 MHz.

Thanks to a new contributor for the last five fixes.

## 1.17.1 beta – 2026-11-30

- **Digipeater path from a list**: in Settings → Station the path field has a ▾ with the usual paths
  (WIDE1-1,WIDE2-1, WIDE1-1, WIDE2-1, WIDE2-2, WIDE1-1,WIDE2-2); any other path can still be typed in.
- **APRSOTA: a host's "@CALL QSL …" is a QSL**, not a chase, so the app no longer holds it back with the bot's
  chase limit (8 per 10 minutes); QSL has no limit.

## 1.17.0 – 2026-11-30

Everything from the 1.16.1 – 1.16.5 betas:

- **Markers spread out only from a 500 m scale in**: further out every station's marker is where the station is,
  over each other if so, without the grey lines. The locator grid's names no longer run over each other.
- **Navigation**: the bar is at the bottom, across the screen, so it covers nothing; ⛶ keeps you and the goal in
  view as you come closer or as the station moves on; navigating to a station, the bar says how old its position
  is (orange past 15 minutes) and how fast and which way it goes.
- **Where you go is up**: a tap on the map's compass turns the map with you while the tracker runs and you move;
  symbols and names stay upright.
- **Show on map blinks** a red ring around the station, so it is easy to spot.
- **APRSOTA watch** (the bell): asks the bot at most every 30 minutes over APRS-IS and notifies about operations
  you have not worked yet; the notifications go when the operation ends; the watch turns itself off after 12 hours.
- **A simpler station's details**: its comment, how far and how long ago, the weather and the speed, with *Show on
  map*, *Navigate in the app* and *Send a message*; the rest under *More*, the finer points behind ⓘ. Its symbol
  is drawn as on the map.
- The TNC line in Settings shows a connection error in full; the hint under *Tune* says which radios ignore it.

## 1.16.5 beta – 2026-11-30

- **Fixed:** 1.16.4 stopped at start with "'>' not supported between instances of 'str' and 'float'" once its
  settings had been saved (the APRSOTA watch's time came back as text).
- **A simpler station's details:** at first only what matters – its comment, how far, how long ago and how
  it was heard, the weather, its speed – and three buttons: *Show on map*, *Navigate in the app* and *Send a
  message*. *More* holds navigating in another app or on a web map, sharing the place, following its trail
  and the callbooks. ⓘ beside the callsign opens the finer points: the exact time, the iGate, the symbol's
  name, the device, the altitude, the path, the raw packet and the trail colour.
- On a phone the buttons are one under another, all as wide as the dialog, and the dialog is only as tall as
  it needs.

## 1.16.4 beta – 2026-11-30

- **Show on map blinks**: a red ring blinks a few times around the station (or object, or message's sender)
  so it is easy to spot among the others.
- **APRSOTA watch** (the bell in the APRSOTA screen): while it is on, the app asks the bot for operations on air
  at most every 30 minutes (over APRS-IS only) and notifies about each one you have not worked yet; the
  notification disappears when the operation ends or you work it. The watch turns itself off after 12 hours.
- The TNC line in Settings shows a connection error in full (wrapped, and it can be copied).
- The hint under *Tune* says plainly that radios other than VR-N76, UV-PRO and GA-5WB (Kenwood, Yaesu…) ignore
  the command, even though the app sends it.

## 1.16.3 beta – 2026-11-30

- **Where you go is up**: a tap on the map's compass switches between north up and where you go up (the compass
  tinted). While the tracker runs and you move (from 5 km/h), the map turns with you as in a navigation; standing,
  it stays as it was. Moved by hand, it waits a moment, as following you does.
- On a turned map the symbols, tags and names stay upright, and the arrows of moving stations still point the way
  they go.

## 1.16.2 beta – 2026-11-30

- The navigation bar spans the screen's width, over the zoom buttons: a long line (a station's position age and
  speed) wraps inside it instead of running off the screen, and ⛶ and ✕ always show.
- A station's details show its symbol as the map draws it (the aprs.fi picture), not the emoji.

## 1.16.1 beta – 2026-11-30

- **Markers spread out only from a 500 m scale in**: further out every station's marker is where the station is,
  over each other if so, without the grey lines – a whole town zoomed out is no web of lines any more.
- **Navigation keeps you and the goal in view** (the ⛶ button in the navigation bar): the map moves and zooms by
  itself as you come closer, or as a station you go to moves on; moved by hand, it waits a moment.
- **How old the goal's position is**: navigating to a station, the bar says when its position was heard (orange
  past 15 minutes) and how fast and which way it goes.
- The navigation bar is at the bottom, in the middle: at the top it covered the count and the weather on a phone.
- The locator grid's names no longer run over each other at the map's edge.
- A station's details scroll on a phone: the raw packet no longer runs under the buttons.

## 1.16.0 – 2026-11-30

Everything from the 1.15.1 – 1.15.4 betas (APRS OTA answers counted in the menu, the Radtel RT-950 Pro with the
Ferrite firmware over Bluetooth LE, your choice of what a station's tag says and an arrow the way a moving station
goes, navigation in the app with an arrow and a distance, routes from GPX, KML and KMZ to follow, a station's way to
follow, your own way saved as GPX, the tracker offering to switch off after a long stop, the Maidenhead locator grid
on the map) and:

- **APRS OTA log as ADIF**: the log's *Export ADIF* saves an .adi file for other logbooks – times in UTC, mode PKT,
  the activity as SIG APRSOTA, callsigns without the APRS SSID; the band (2 m) only when you pick it, as a QSO may
  have gone over the internet and the APRS frequency differs by region.
- **Worked once per op**: points count for each op of a host, so *Who is on the air* ticks a host as *Worked* only
  for its op on the air now – a new op of the same host, even right after the last one, is offered again, with a
  grey *in the log 29.11.* by its callsign.
- Czech: "V éteru" instead of "Na vzduchu", *Zahájit operaci*, *Prodloužit operaci*.

## 1.15.4 beta – 2026-11-30

- **The locator grid on the map**: the map's menu (the cloud) › *Locator grid (QTH)* draws faint red lines of the
  Maidenhead locators with each square's name in its corner – fields (JN) from far away, squares (JN69), and
  zoomed in subsquares (JN69qr). Off by default.

## 1.15.3 beta – 2026-11-30

- **Navigation in the app**: an arrow and a distance to where you want to go – not a way along the roads. From a
  long press on the map (*Navigate in the app*), from a station's details (it follows the station as it moves: a
  friend, a support vehicle) or from a route's point. A bar over the map says how far, the direction and, moving,
  about how long; the arrow turns with where you go. A sound at the goal; ✕ ends it.
- **Routes from GPX, KML and KMZ** (#5): the map's menu › *Routes (GPX, KML)…* imports a race's course, a friend's
  walk or a track from another tracker, with its points, each in its own colour, shown or hidden, kept for good.
  *Follow* (or backwards): how much is left and which way along it, and a sound when you are more than 50 m off it
  and when you are back.
- **Follow a station's way**: in its details, where it went becomes the route to follow.
- **Save my way as GPX**: where you went (from the GPS, the last week) as a file for others to follow.
- **The tracker offers to switch off** when you have stood in one place for an hour and a half (a GPS wandering
  100 m and more still counts as one place); once a stop, as a notification when the app is in the background.
  Both offers – this one and switching the tracker on while driving – have *Don't ask again*, and are in
  Settings › Tracker.

## 1.15.2 beta – 2026-11-30

- **What a station's tag says, your choice** (#4): the map's menu (the cloud) › *Station tags…* – under the
  callsign, for every station alike: speed and direction ("45 km/h ↗"), altitude, weather (the temperature, as
  before) and how long ago the station was heard ("12 min"). Only what the station itself sends is shown; by
  default the tags stay as they were.
- **Arrow the way a moving station goes**: a small red arrowhead at the symbol of a station heard moving in the
  last half hour. The symbol itself is not turned – aprs.fi's pictures are drawn from the side and would stand on
  their heads.
- On a red or blue tag (your own station, a tracked callsign) the second line is white too, readable again.

## 1.15.1 beta – 2026-11-30

- **APRS OTA: unread answers in the menu.** What the bot sends while APRS OTA is not open – a chaser on your op,
  a QSL, an award – is counted by APRS OTA, by *More* and on the phone's ☰, so after going away from the radio you
  see that something came. Opening APRS OTA reads them. The bot's lists of ops and chasers are not counted.
- **Radtel RT-950 Pro with the Ferrite firmware over Bluetooth LE** ([ferritefw.dev](https://ferritefw.dev)):
  besides the standard KISS over BLE, the app now talks to a "BLE UART" module (service FFE0, characteristic FFE1),
  which is how Ferrite offers its KISS TNC – 20 bytes a write, paced for the module's 9600-baud line. Nobody has
  tried it with the radio yet: **testers wanted**. Over the cable Ferrite's KISS works as any serial TNC.

## 1.15.0 – 2026-11-29

Everything from the 1.14.1 – 1.14.4 betas (the standard aprs.fi APRS symbols on the map, fewer tags over each other
in a crowd, a clearer map legend, long OTA and Thursday messages wrapping, the APRS OTA log with statistics and
awards, *Who is on the air* in a window, ops already worked ticked, the radio frequency button called *Original*)
and:

- **No TNC, or disconnect it** (Settings › TNC, issue #10): *Use a TNC* off means no TNC at all (APRS-IS only, say),
  its settings kept; the top bar's TNC lamp is grey then, not an error.
- **Connect from the TNC block** (issue #9): the link's state right there (connected, connecting… with the reason,
  off), **Save and connect** and **Disconnect**; *Tune* is greyed until the TNC is connected (it failed with
  "not connected" before).
- **A trail colour per station** (its details, issue #3): red, or one of eight colours; a station with its own colour
  has its trail on the map even with the trails off – a way to follow a few stations among many. Kept over a restart.
- **TAK talks to ATAK with the UV-CORE plugin** (BTECH UV-PRO radios, issue #11): the plugin sends packets of its
  own (to OPENRL) instead of TAK Protocol, so its stations never showed up. Now its positions (also CoT events, in
  fragments too) put them on the TAK map and in the station list, its chat comes into GeoChat and a private message
  is acknowledged as the plugin expects; a ping is answered with our position. Our position and messages to all go
  in both formats, a message to a UV-CORE station in its own; TAK asks who is in range when it starts. Encrypted
  packets of the plugin are not read (amateur radio). *Settings › TAK*: on by default.
- **GeoChat on a phone: always a way back** (issue #11): an arrow at its top leads to the map, and the header with
  the tabs comes back after sending (it stayed hidden when Android kept the keyboard up, so there was no way out).
  A message to a UV-CORE station shows ✓✓ when it was delivered.
- **Switching TAK on no longer crashes** (IndexError in current_key, issue #12): the screen open is looked up again
  in the new, shorter list of screens.
- **Settings open on Windows with a Bluetooth COM port** (WinError 121, issue #7): the list of serial ports no
  longer asks Windows for the port's real path, which hung and failed on such a port.
- **Sounds in the Flatpak**: the Flatpak had no access to the sound system, so its sounds (*Play* in Settings, a
  message coming in, a transmission) were silent; it now asks for PulseAudio / PipeWire.
- README and the web page: what came lately, with APRS OTA up front; new screenshots (APRS OTA, *Who is on the air*,
  the OTA log, the map legend) and all the others taken anew with the aprs.fi symbols.

## 1.14.4 beta – 2026-11-29

- APRS OTA: *Who is on the air* is a button next to *Host an op* that opens the list in a window (it took half of
  a phone's screen); a list older than 5 minutes is asked anew when it opens, *Chase* closes the window. Ops whose
  QSL you already have are marked *Worked* with a green tick and listed last (also after a restart).
- APRS OTA: a **log** of every QSO, kept for good (the book in the top line): the QSL of an op you chased and each
  QSL you sent on your own op, with the time, locator and distance, and the statistics on top (QSOs, chased, on your
  ops, different stations, today, the furthest) with the awards the bot gave you. The QSOs still in the talk with
  the bot come into it at once.

## 1.14.3 beta – 2026-11-29

- APRS OTA and APRS Thursday: a long message (the bot's answers with a link) wraps in its bubble, as in Messages,
  instead of running off the right edge of the screen.

## 1.14.2 beta – 2026-11-29

- Map: in a thick crowd of stations (a city full of digipeaters, iGates and repeaters) tags no longer lie over
  each other where a free spot further out exists: a tag may rather cover the end of another station's line, and
  with no free spot at all the least covered one of every circle is taken, not only of the nearest.
- Map legend: the first two lines say what they are about, the colour of the letters (*Blue letters: your radio
  heard it*, *Grey letters: from the internet only, never by radio*); they read as if about the tag's colour, which
  the lines under them explain. The symbols shown are drawn as on the map (the aprs.fi pictures).

## 1.14.1 beta – 2026-11-29

- Map: the stations' icons are the standard aprs.fi APRS symbols (the set most APRS programs use), overlay
  characters included (a digipeater's or gateway's letter on its symbol). The earlier emoji stay: map menu (the
  cloud) › *APRS icons (aprs.fi)* off. Lists and the object editor keep the emoji.
- Radio frequency (Settings › TNC): the button that puts the radio back on its own frequency is called *Original*
  (was *Its own*).

## 1.14.0 – 2026-11-29

Everything from the 1.13.5 and 1.13.6 betas (heard stations kept over a restart, how old the stations shown may be,
tags coloured by how a station was heard, a pause on *Back to me*) and:

- **APRS OTA** (APRS On The Air, aprsota.org) under *More*: who is on the air (callsign, locator, distance, minutes
  left, what the op is) with *Chase* by each; hosting your own op (*Host an op*, +30 min, who waits for your QSL with
  *QSL* by each, *End*); the position report the bot asks for goes out by itself (by radio only for your own op);
  the whole talk with the bot underneath and a field for any command. Commands the bot would not answer yet (its
  rate limits) are not sent. In the help too.
- ***Back to me*** without the seconds in words: the ring running out is the countdown.

## 1.13.6 beta – 2026-11-29

- **A pause on *Back to me*** (the tracker running, the map moved by hand): the button's right end is a ring
  running out with the 15 s; tapped, it pauses – the map stays where it is and never goes back by itself until
  ▶ is tapped (the countdown starts again) or *Back to me*.

## 1.13.5 beta – 2026-11-29

- **Stations heard are remembered**: saved every 5 minutes and when the app stops (heard.json); after a restart
  or an update those heard in the last day are back on the map and in the list, with their trails.
- **How old the stations shown may be** (the clock on the map's bar, instead of *Last 2 h*): heard in the last
  30 min, 1, 2, 6 or 24 h, or all – 2 h at first, remembered, for the Stations list too. Before, a station
  stayed on the map until the app was closed.
- **The tag says how a station was heard** in the last hour: green by radio only, light green by radio and from
  the internet, white from the internet only (in the legend too); your own station's tag is red and a tracked callsign's blue, both with white letters. *Coloured tags* in
  the map's menu (the cloud) switches it off: all tags white, as before.

## 1.13.4 – 2026-11-29

Everything from the 1.13.3 beta (the folded map bar is a map with a small gear) and:

- Examples in the texts, the help and the guides use made-up callsigns only.

## 1.13.3 beta – 2026-11-29

- **The folded map bar is a map with a small gear** (was a gear alone, easily taken for the app's Settings).

## 1.13.2 – 2026-11-29

- **More in the APRS menu**: Bulletins and APRS Thursday moved under it, with *Who hears me* and *My APRS objects*
  (on a phone it opens below itself, on a computer a menu by the rail); the count of new bulletins shows on More.
  *My APRS objects* left Settings › Station; *Who hears me* left Monitor (a packet radio screen; it is about APRS).
- **A station's dot is never under another station's symbol**: when tags step apart, no tag may cover the place
  another station's line points to; about ten times fewer such cases on
  a crowded phone map, and none apart from right by your own station (which never moves; its dot shows on top).
- The search box in Settings is slim again (its clear button is beside it, while something is typed); on a phone
  its hint is short.
- **A ? by each block of Settings** opens the help right at that block's chapter.
- Bulletins: on a phone the title ("Bulletins within 150 km") wraps to a second line instead of being cut off.

## 1.13.1 – 2026-11-29

- *API for other programs* is in Settings on computers only (on a phone or tablet it made no sense).

## 1.13.0 – 2026-11-29

Everything from the 1.12.1 and 1.12.2 betas (which device a station sends with; help in the app; search and
colours in Settings) and:

- **Map filter: Show objects** (ticked at first): untick it and all APRS objects leave the map, whatever the other
  filters. It replaces 1.12.2's "objects only".
- **My APRS objects** is no longer a button on the map's bar: it is in the long-press menu on the map (always, also
  before the first object) and in Settings › Station.
- **Tags no longer pile up** in a crowd on a phone with larger text: the circles where a tag looks for room grow
  with the text, there are more of them, and a tag with no free spot goes where it covers the least instead of
  staying under the others. Measured on a crowd like Plzeň's: about 10 overlaps per map before, none now.
- *Who hears me*: the period buttons say 1 h and 24 h (the words wrapped on a phone).

## 1.12.2 beta – 2026-11-29

- **Help**: a manual of every screen and every block of Settings, in the app (Czech and English; the other
  languages show the English one): the **?** in the top bar, *Help* in the phone's menu, and the **?** by the
  search in Settings (it opens the chapters about Settings, searched for what was typed). Its own search finds the
  chapters with all the words.
- **Search in Settings**: a box above the blocks; a word anywhere in a block (its title, a field's name, a hint,
  a choice in a list) leaves only the blocks that say it, opened. Accents do not matter.
- **Settings in colours**: each block on a faint tint of its own, its icon in the same colour.
- **Map filter: objects only** (repeaters, events, places put on the map as APRS objects), with the other kinds.
- The phone's menu without lines above Settings and About: the tinted sections part it.

## 1.12.1 beta – 2026-11-29

- **Which device a station sends with**, in the station list and the station's details ("Kenwood TH-D75",
  "APRSdroid", "Yaesu FTM-400DR"…): from its destination (tocall) or, for Mic-E, from its comment, by the APRS
  device identification database (aprs-deviceid, CC BY-SA 2.0). A copy comes with the app; a fresh one is fetched
  once a week (only when *Check for updates* is on).

## 1.12.0 – 2026-11-28

- **Data2G, the free HF modem**: one tap fills it in – Settings › TNC *Data2G (HF)* (its KISS port 8100: APRS
  over HF) and Settings › VARA · Data2G *Fill in Data2G* (its VARA-compatible port 8300: terminal sessions).
  Tried with two Data2G 0.5.3 modems joined by audio pipes: a position in about 5 s, a message and its
  acknowledgement in about 9 s, a connected session both ways. A guide: docs/DATA2G.md.
- **Who hears me** (the ear in Monitor, or a tap on your own station on the map): the digipeaters that repeated
  your packets and the iGates that took them to the internet, in the last hour or day – how many of yours each,
  when last, how far and which way – and your last packets each with who passed it on (or "heard by nobody").
  Digipeaters from your packets heard back by radio; iGates from APRS-IS (qAR), for packets sent by radio only.
- **The menu's sections on a faint tint each**: APRS on a light teal, packet radio on a light indigo – on the
  computer's rail and in the phone's menu alike, in the light and the dark look.
- **Map tags with larger text on the phone**: when the phone is set to larger text, the tags are wider and
  taller than the map reckoned – they covered each other and long ones were cut off. The map now measures a tag
  as drawn and spreads the stations (and sizes their boxes) by that.
- **Maps from APRSdos** (the 1990s APRS for DOS): import its `*.MAP` files, or a ZIP of them, in Settings ›
  Offline maps – their lines in the APRSdos colours (interstates green, major roads red, rivers cyan,
  railroads grey…) and their labels from the zoom their range asks for, over the offline map. **APRSdos look**
  (a box there): on black, with nothing else under them, as APRSdos drew it. `tools/aprsdos_sample.py` makes
  one of any area from the bundled map, to try it.

## 1.11.1 – 2026-11-28

- **Raspberry Pi 2, 3 and Zero: no more white screen** – Chromium cannot draw the app with their graphics chip;
  the installer now has it drawn in software on these models (thanks to the first tester with a Pi 2B).
- **Raspberry Pi: no more "Internal Server Error"** on systems that take packages from piwheels (32-bit
  Raspberry Pi OS): piwheels builds flet-web without its web app; the installer now checks it and takes the
  package from PyPI when it is missing.
- **Digipeated frames count as transmitted** (TX frames on the dashboard showed 0 next to 4 digipeated), and
  telemetry reports (`T#…`) show as Telemetry, not Other.
- **Number fields in Settings open the phone's number keyboard** (beacon interval, ports, TX delay, radius,
  passcode): on the letter keyboard a digit typed by a long press or a swipe did not get in.

## 1.11.0 – 2026-11-28

Everything from the 1.10.1 beta (APRS objects of your own, each with its rate and a switch) and:

- **APRS objects with dates**: *Send from* and *Send until* (both optional, typed as 10.5.2027 or picked from a
  calendar) – an object waits for its first day, goes out from the start of it, and switches itself off after
  the last one (sent as killed a few times, so it leaves the maps; it stays in the list to be used again). The
  list shows "from …", "until …" and "ended".
- **An API for other programs** (Settings › API for other programs): a REST API (JSON, described by OpenAPI
  3.1) through which another program – on the same computer, a Raspberry Pi or a server – makes, changes,
  switches on and off and deletes the APRS objects, with their dates too. Off by default; this computer only
  unless the network is allowed; every call needs the key shown there. How to use it: docs/API.md.
- **The menu on a computer in sections**: small APRS and PACKET RADIO headings over the icons, as in the phone's
  menu; **Settings pinned at the bottom**, always in sight – on a low window it was below the edge, reachable
  only by scrolling the menu.
- **Transmitting on after every start** (Settings › TNC, off by default): for a digipeater or an iGate nobody
  switches on by hand – after a power cut or a restart it transmits again by itself.
- **Date and time format** (Settings › App): as the system has it, or chosen – 28.11.2026, 28/11/2026,
  11/28/2026 or 2026-11-28, and a 24- or 12-hour clock (2:30 PM). Times across the app follow it; the calendar
  speaks the app's language and starts its week on Monday, or on Sunday with the US format.

## 1.10.1 beta – 2026-11-28

- **APRS objects of your own**: long-press (or right-click) the map › *Place an APRS object here* – a repeater,
  an event, a meeting point under a name of its own (up to 9 characters), with a symbol, a comment and, for a
  repeater, the frequency, tone and offset in the standard form (`145.600MHz T088 -060`) that maps and radios
  read. It goes out at once by radio, over the internet or both, again after 1 and 5 minutes, then every
  10 minutes to 2 hours (each object its own; every 5 minutes over the internet only), and comes back after a
  restart. *Move … here* in the same menu moves it; its card (a tap on the map) changes or deletes it – a
  deleted one is sent as killed a few times, so it leaves other maps and aprs.fi too. **My APRS objects** (a
  button on the map's bar, and in Settings › Station) lists them, up to 20, each with a **switch**: prepare
  several and send only those needed now – one switched off leaves the maps but keeps all it says. Accents are
  dropped from the name and the comment (APRS objects are plain ASCII).
- **Winlink e-mail over the internet (telnet), ready but not shown yet**: inbox, outbox, sent and archive,
  new message, reply, forward and attachments, B2F with compression and secure login. Tried with the Winlink
  test server (login, sending); the main servers turn programs they do not know away, so the screen stays
  hidden until APRS & Packet is registered with the Winlink Development Team.
- **The rail scrolls** on a low window instead of cutting off Settings.

## 1.10.0 – 2026-11-28

- **Station telemetry for a digipeater or an iGate** (Settings › Station telemetry): every 10–60 minutes five
  numbers – packets heard by radio, digipeated, gated RF→internet and internet→RF, and the farthest station
  heard directly (without a digipeater) in km – plus digipeater/iGate/APRS-IS/Transmit bits, as APRS telemetry
  (T#, with PARM/UNIT/EQNS/BITS every few reports) over the internet, by radio or both. aprs.fi draws graphs of
  them (a button in the settings opens them).

## 1.9.1 – 2026-11-27

- **Map tags no longer cover each other**: markers are spread by the real size of their tags – a repeater's
  long second line ("438.525 · 70 cm · D-Star") is two or three times a callsign's width, and was counted as
  one (four DL2XYZ repeaters on one mast covered their neighbours).
- **Bulletins: New bulletin at the top**, by the title (a round + on a phone) – at the bottom it sat on the
  phone's gesture bar.

## 1.9.0 – 2026-11-27

- **Raspberry Pi as a station with a touch screen** – one command installs it on Raspberry Pi OS
  (`curl -fsSL https://michalsiman.github.io/aprs-kiss-app/pi.sh | bash`, a guide step by step at
  https://michalsiman.github.io/aprs-kiss-app/raspberry.html and in docs/RASPBERRY.md): the station runs from
  power-on (TNC, APRS-IS, iGate, digipeater, beacon; Transmit is remembered), the whole app on the Pi's touch
  screen, and over the web from a phone or a computer behind a password. `--touch-5inch` for the cheap 5" HDMI
  touch displays, `--dashboard` for a plain monitor, `--no-display` for a Pi without a screen.
- **Coloured icons in the menu** – each screen in a colour of its own (the map green, messages blue, bulletins
  orange…), in the phone's menu and on the computer's rail.
- **The menu hidden behind ☰ on a computer too** when chosen (Settings › App); low screens (a Raspberry Pi's
  800×480 or 1024×600) get the phone's menu by themselves.

## 1.8.1 beta – 2026-11-27

- **Raspberry Pi as a station server with a display**: `aprs-kiss-server` runs one engine for as long as the
  computer runs (the TNC, APRS-IS, iGate, digipeater and beacon need no window; Transmit is remembered over a
  restart) and serves the whole app as a web page – set everything from a phone or a computer in the same
  network, behind a password (`--set-password`; the Pi's own screen needs none). `/display` is a dashboard
  for a plain monitor: TNC, APRS-IS, DIGI and TX lamps, counters (received, sent, to
  APRS-IS, digipeated, stations) and the last frames, stations, messages or bulletins by a tap; hold TX to
  switch transmitting. `packaging/raspberry/install.sh` sets it all up on Raspberry Pi OS: the app, a systemd
  service, a kiosk browser that shows **the whole app on the Pi's touch screen** (or `--dashboard`),
  `--touch-5inch` for the touch of the cheap 5" HDMI displays (XPT2046), a keyboard on the screen. Each
  release now also carries a Python wheel. A step-by-step guide: docs/RASPBERRY.md and
  https://michalsiman.github.io/aprs-kiss-app/raspberry.html – one command:
  `curl -fsSL https://michalsiman.github.io/aprs-kiss-app/pi.sh | bash`.
- **Low screens get the phone's layout** (the ☰ menu): below 640 px of height too, not only when narrow – a
  Raspberry Pi's 5" or 7" display (800×480, 1024×600).
- **The menu hidden behind ☰ on a computer too** (Settings › App, when wanted): it slides in from the side as
  on a phone, and the map gets the whole width.

## 1.8.0 – 2026-11-27

- **Bulletins** – a new screen in the APRS part of the menu: APRS messages to everybody from the stations around
  you – BLN0–9 news for a few hours (a net tonight, a repeater down), BLNA–Z announcements (a hamfest, a contest)
  kept for days, group bulletins like BLN1WX and NWS weather alerts. Those heard by radio are always shown, those
  from the internet when their sender is within 50, 150 or 500 km (or from anywhere); a repeat is counted, not
  shown again, and a new text with the same number replaces the old one. A red count in the menu and NEW on the
  ones not seen yet; a tap on the sender opens its details, ⋮ replies or deletes. **Your own bulletin or
  announcement**: pick the number (and a group), write the text, choose for how long (1–48 h) – the app shows
  what goes on air and how many times, sends it at once and then repeats it by itself (after 1, 5 and 10 min,
  then every 20 min; an announcement every hour) until the time is up or you stop it. With APRS-IS the server is
  asked for bulletins too.
- **Position privacy** (a new section in Settings): your position less exact – about 200 m, 2 km, 20 km or
  110 km (APRS position ambiguity: the last digits are left out, others' maps show the square you are in), for
  the beacon, the tracker and Mic-E; and whether speed and course, and altitude, go with it. EMERGENCY always
  goes exact, with speed and altitude.
- Everything from the betas 1.7.1 and 1.7.2: **Mic-E with EMERGENCY**, **Winlink e-mail over APRS (WLNK-1)**,
  **OpenTopoMap**, **stations sorted** by time, distance or callsign, **Navigate here / Share this place**,
  *road incidents* are now **Warnings**, **pictures made smaller** before they go over packet radio (with the
  time each size takes), **a photo from the phone's camera**, other files **zipped**, **Direwolf as a sound-card
  modem** on computers, and **the phone's menu redrawn** – see below.
- All screenshots redone (README, the website).

## 1.7.2 beta – 2026-11-27

- **Files: pictures made smaller before they go** – a picked picture is offered in several sizes (1280, 800, 480,
  320 px, 160 px grey) with the size and the time each takes at 1200 Bd, and a preview; a big photo starts at
  480 px. EXIF (the camera's GPS position too) is left out. **On a phone: Take a photo** straight from the
  camera. Any other file can go **zipped** when that makes it smaller.
- **Sound-card modem (Direwolf)** – a new TNC connection on computers: pick the sound card (an AIOC cable, a
  DigiRig, a SignaLink…) and the PTT (VOX, the sound card's CM108 GPIO, RTS or DTR of a serial port); the app
  writes Direwolf's configuration, starts it with the connection and stops it with the app; *Direwolf's log*
  shows its output. Direwolf must be installed (Linux: `sudo apt install direwolf`); in the Flatpak it is
  started by hand and reached over KISS TCP/IP.
- **The phone's menu redrawn**: flat rows, the chosen one with a coloured bar at the left edge and a faint tint
  (no more rounded pill), small grey section headings, the version under the title, the unread count as a red
  pill at the right of Messages; very slightly see-through.

## 1.7.1 beta – 2026-11-27

- **Mic-E** (Settings › Station): the position goes shorter on air, with speed, course and altitude packed in and
  a status – Off duty, En route, In service … and **EMERGENCY**. EMERGENCY asks first, always goes as Mic-E and
  stays on with a red SOS in the top bar until a tap ends it. Received Mic-E stations show their status in the
  details; one in EMERGENCY is red with 🆘 EMERGENCY on the map.
- **Winlink e-mail over APRS (APRSLink, WLNK-1)** – in Messages › Services or a conversation with WLNK-1: *Log in*
  answers the gateway's challenge by itself (only three characters of your Winlink password go on air, with three
  random ones; the password is kept in Settings › Station), then buttons for the list, read, reply, forward,
  delete, a new e-mail (each further message a line, *Send e-mail* = /EX), a short one, play back and help. Lines
  to WLNK-1 are not numbered "1/3" (they would end up in the e-mail). Needs a Winlink account (Winlink Express, Pat).
- **Topographic map (OpenTopoMap)** as another online map in the map menu: contour lines and hill shading, to
  zoom 17 (also on the TAK map).
- **Stations in order**: last heard first, nearest first or by callsign – the sort button above the list,
  remembered.
- **"Road incidents" are now "Warnings"** (map filter, tracker alerts, sounds): besides crashes and road works
  they are fires, floods and fog too, and not only in Czechia – the same objects come from the US, Australia
  or Portugal.
- **Navigate here / Share this place** – in a station's details and in the map's long-press menu: on a phone
  the place opens in a navigation or map app (Android asks which: Google Maps, Mapy.com, Waze, OsmAnd…; an
  iPhone opens Apple Maps) or goes to another app through the share sheet (name, coordinates, locator, a map
  link); on a computer it opens on a web map, and sharing copies the text.

## 1.7.0 – 2026-11-27

- **Station details** say altitude, speed and course in your language and units (they said `speed: 89`).
- **Callbooks in the station's details**: besides QRZ.com also HamQTH and QRZCQ (the operator), and aprs.fi
  (this station's track and packets) – one *Callbooks* menu.
- **Web links in messages, APRS Thursday and the chat are clickable** – a tap first shows where the link leads and
  warns that nobody vouches for the page (it may be harmful); then *Open* or *Cancel*.
- **The menu in sections**: APRS (map, messages, APRS Thursday, stations), packet radio (terminal, chat, files,
  monitor, BBS, TAK), then the settings – headings on a phone, gaps on a computer.
- **Stations a message mentions** (e.g. OK2DE-6 in a WXNOW answer): a small button at the message lists those
  heard with a position, with how far and which way; a tap shows one on the map.
- **A tap on "On the map: 18"**: how many points, how many different callsigns (and without the SSID), the
  nearest and the furthest one (a tap opens it). *Number of points on the map* in the map menu hides the line.
- **Map: the grey lines no longer cross** – where two would, the two markers swap places.
- **Map: the grey dot no longer sits inside another station's symbol.** Two stations a little apart (not at
  one place, e.g. OK1GHI-1 and OK1GHI-2) – one stayed, and the other one's dot (where it really is) fell on the
  first one's symbol. Now both move aside, as stations at one place do.
- **A tap on the temperature around you** lists the weather stations it is the average of – nearest first, each
  with its temperature, humidity and pressure, how far and in which direction, how old; a tap on one opens it.

## 1.6.0 – 2026-11-27

- **Kilometres or miles, °C or °F, hPa or inHg** – Settings › App; by default as the phone or computer is set
  (miles in the US and the UK, Fahrenheit and inches of mercury in the US). Distances everywhere, the map scale,
  the filter's how-far (10 / 30 / 60 mi), the APRS-IS radius, the look-ahead of road alerts, speeds, altitudes,
  temperatures and pressure follow it.
- **Temperature around you on the map** – top right corner: the average of the weather stations within 20 km
  (reports at most 2 hours old), humidity and pressure too when sent; every 5 minutes; under the map buttons
  while they are open; *Temperature around me* in the map menu switches it off.
- **Phone: IS and GPS lamps together exactly as wide as TNC below them.**

## 1.5.2 beta – 2026-11-27

- **Messages: All / Unread count conversations** – the lines of the list – not every message sent and received
  (it said 61 with 17 conversations on screen).

## 1.5.1 beta – 2026-11-27

- **Messages, APRS Thursday, Monitor, chat, terminal and BBS open straight on the last line** – no more slow
  scrolling down through the whole history.
- **The bars at the bottom** (sent, TNC not connected, new message, hazard on the road) have the same thin grey
  frame and shadow as the menus and dialogs.
- **"You seem to be driving"** comes at most once an hour (stops on the way do not bring it back sooner), and has a
  new **Not today** button. It also says where to switch the offer off for good (Settings › Tracker).
- **Map filter: how far.** Internet stations up to 20, 50 or 100 km – the APRS-IS server is asked for the new
  area at once (the same setting as in Settings › APRS-IS) – and radio stations up to 20, 50, 100 km or with
  no limit (the default).
- **"On the map: 17"** – a small line under the map buttons: how many stations are in the part of the map on
  screen; it follows the panning, zooming and filters.
- **What is new**: after an update to a new stable version, the first start shows the changes since the
  version used before (once; a Close button). Betas do not; the next stable version lists their changes too.
- **The handheld radio icon** wherever the radio is meant (map filter, VARA FM, the first-start warning, About).
- **About**: the thanks now say what for – support in amateur radio – and include the OK1STU radio club.

## 1.5.0 – 2026-11-26

- **Phone: back on the same screen** after Android restarts the app's screen part in the background (it did
  that after a few minutes away; the app came back on the map).

## 1.4.0 – 2026-11-26

- **Radio frequency from the app** for radios with a built-in KISS TNC over Bluetooth (VGC VR-N76, BTECH
  UV-PRO, Radioddity GA-5WB, firmware 0.7.11+): *Settings › TNC connection*, *Tune* and *Its own* (KISS
  SetHardware). The power cannot be set this way.
- **QRZ.com** in a station's details (the base callsign, without SSID or /P).
- **The profile's symbol** next to the callsign in the top bar.
- **Menus stay open** after a choice (the map, Show all stations, the tracker's send and start/stop); back or a
  tap outside closes them.
- APRS Thursday back in the main menu.

## 1.3.0 – 2026-11-26

The betas 1.2.1–1.2.4 as a stable version:

- **Messages look and work better**: a coloured circle with a letter for each conversation and its count of
  unread messages; *All / Unread* filter with counts and a full-text search; *⋮ › Mark all as read*;
  unread messages stay unread after a restart or an update; the new-message form shows at once.
- **Radio and internet** as two remembered icons (a walkie-talkie and a globe) in Messages and APRS Thursday.
- **Notifications** say how many messages are unread in all.
- **APRS Thursday**: ANSRVR's relays ("N:HOTG …") go to its screen, not to Messages.
- **Menus**: boxes and round marks with an empty frame, ticking keeps the menu open, long texts in other
  languages wrap; dialogs framed like the menus.
- **Map**: the offline map is light in the dark mode too.
- **Stations** say why the list is empty; the TAK explanation is shown whole.
- **Reliability**: a log (*About › Copy log*) with a watchdog that records what blocks the app; on a phone,
  when Android restarts the screen part, the old session is stopped before the new one starts.

## 1.2.4 beta – 2026-11-26

- **Messages: All / Unread** filter, each with its count of messages in a circle, and a **search** field
  next to them: only conversations whose callsign or messages have the text (case and accents ignored),
  with the message found shown under the callsign.
- **APRS Thursday moved to Messages › Services** (first there), out of the menu; its radio/internet choice
  is the same two remembered icons as in Messages. (Back in the menu in 1.3.0.)
- **ANSRVR's relays ("N:HOTG …") go to APRS Thursday**, not to Messages as one conversation per station;
  the ones already in Messages are moved there.
- **Radio is a walkie-talkie icon** (our own drawing) in the radio/internet choice.
- **The offline map is light in the dark mode too**, like the OSM and imported maps.
- **Menus**: the map choice has round marks (an empty ring when not chosen); long texts in other languages
  (French, Slovenian, …) wrap instead of running out of the menu.

## 1.2.3 beta – 2026-11-26

- **Messages: radio and internet as two icons** (an antenna and a globe) instead of a drop-down: one or
  both on, remembered until changed; the last one on cannot be switched off.
- **The new-message form shows at once** after a tap on +, then the cursor goes to To (before, the screen
  changed only after the keyboard came up, so a tap looked missed).
- **On/off lines in menus are boxes** (map filters, Muted map, the tracker's alerts): an empty faint frame
  when off, and ticking one keeps the menu open; back or a tap outside closes it.
- **Dialogs and bottom sheets have the same thin grey frame** and shadow as the menus.
- **A log for finding faults**: the app writes a small log file (lifecycle, back, errors, and what blocks
  the app when it stops answering for 10 s); *About › Copy log* puts its end in the clipboard. The app's
  clock no longer stops after an error, and the screen is sent again when the app comes back on screen.

## 1.2.2 beta – 2026-11-26

- **Stations: why the list is empty** – "No station matches the filter", or "All 13 stations were heard only
  on the internet (APRS-IS); the globe button shows them" instead of "No stations heard yet". The count
  (shown / all heard) has a tooltip.
- **TAK switched off**: the whole explanation is shown, wrapped, not cut off.

## 1.2.1 beta – 2026-11-26

- **Messages look nicer**: each conversation has a coloured circle with a letter – the suffix's first
  (OK1VWX → T; the prefix is the same for a whole country), the first one for a service (REPEAT → R); the same
  letter always the same colour. An unread conversation shows how many messages are unread in a red count on
  the circle, its callsign and text in bold. On a computer the list is wider so callsigns don't break.
- **The total in a notification**: a message notification says how many messages are unread in all
  (Android in the notification's header, with the number on the app's icon where the launcher shows it).
  The count on Messages and ☰ is now messages, not conversations.
- **A ⋮ menu in Messages** with *Mark all as read*.
- **Unread stays unread** after a restart or an update (it was kept only in memory before).

## 1.2.0 – 2026-11-26

The betas 1.1.1–1.1.3 as a stable version:

- **Notifications of new messages and chat lines**: Android while the app is in the background (a tap opens
  the conversation), Linux, Windows and macOS while the window is not in front.
- **Messages**: back from an open conversation goes to the list first; a round + for a new message; unread
  conversations marked with a red dot and counted until read; the REPEAT service works; accented letters
  read right.
- **Profiles**: each with its own position comment and tracker way (fixed interval or SmartBeaconing).
- **Menus stand out** with a frame and a shadow; serial TNC errors said plainly.

## 1.1.3 beta – 2026-11-26

- **A notification for a new message or chat line** when you are not looking at the app: on Android while
  it is in the background (silent, the app beeps itself; a tap opens that conversation or the chat; Android
  13+ asks once for the permission), on a computer while its window is not in front – Linux (also the
  Flatpak, through the notification portal), Windows (a toast, shown under Windows PowerShell) and macOS.
  An incoming file is announced the same way. Not on iPhone: iOS stops the app in the background.
- **Back from a conversation on a phone**: the back gesture in an open conversation goes to the list of
  conversations first; only the next one goes to the previous screen.
- **Services › REPEAT works**: it wants `n 3 2m`, `n 3 70cm` (how many, which band), not "nearest", which it
  answered with "Unknown command!".
- **Messages: one line on top** – a round **+** for a new message, then Spot and Services.
- **Letters with accents read right**: UTF-8 heard over the radio is read as UTF-8 (it was Latin-1), and text
  broken on the way ("TURKÄ°YE") is put right ("TURKİYE").
- A reject or ack with a garbled message number (e.g. "rejÊ") is no longer shown as a message.

## 1.1.2 beta – 2026-11-25

- **Each profile has its own position comment** (Settings › Station, under its SSID and icon); switching the
  profile in the top bar switches the comment too. Profiles saved before start with the comment used so far.
- **Each profile has its own tracker way**: a fixed interval, or SmartBeaconing and how you move (on foot,
  by bike, by car) – a car profile can beacon smartly, a handheld one every few minutes. The interval when
  standing still stays one for all (Settings › Tracker).
- **"Active profile"** is written next to the number of the profile in use.
- **Menus stand out**: pop-up menus (map tools, filters, ⋮) and drop-down lists have a lighter background, a
  thin grey frame and a shadow, so they no longer blend with the bar or the map under them.

## 1.1.1 beta – 2026-11-25

- **Unread messages stay counted while Messages is open**: the red number in the menu (and on the
  selected Messages item) goes away only when the messages are read, not as soon as the screen opens.
- **A red dot on the envelope of an unread conversation** (on the left), besides the bold callsign.
- **A serial TNC that is not there is said plainly**: instead of "Could not configure port: (5, …)" the app
  says the port does not answer (probably not the radio's), is not there, is not allowed (the dialout group)
  or is not chosen – in the app's language, with what to do. The Linux ports ttyS0…ttyS31 with nothing
  behind them are no longer offered.

## 1.1.0 – 2026-11-24

The betas 1.0.1–1.0.3 as a stable version:

- **TNC over Bluetooth LE** (KISS over BLE) on every platform, iPhone included: a LoRa APRS tracker,
  Mobilinkd TNC4, PicoAPRS, B.B. Link and others, found by a scan in Settings › Connection.
- **Spotting an activation** (Messages › Spot): SOTA, POTA, WWFF, SIOTA, GMA, WCA castles, IOTA and
  lighthouses, by radio through APRS2SOTA, Camilla or APSPOT.
- **Services on APRS** (Messages › Services): FIND, REPEAT, WXNOW, UTC, satellite passes (9M2PJU-4) and
  e-mail (MAILMY), one tap each.
- **Android**: a radio plugged in opens the app; the map edge to edge; the notification's own icon; the
  Files screen fitted to a phone.

## 1.0.3 beta – 2026-11-24

- **TNC over Bluetooth LE** (KISS over BLE, the standard of aprs.fi, Mobilinkd and others): Settings ›
  Connection › *TNC over Bluetooth LE* finds the devices around (those offering KISS first) and connects to
  the one picked, with reconnecting as for the other connections. For the CA2RXU LoRa APRS Tracker (Bluetooth
  set to KISS), Mobilinkd TNC3/TNC4, PicoAPRS, B.B. Link, Vero VR-N76, BTECH UV-Pro and the like; on Android,
  iPhone (its only Bluetooth for a TNC), Linux, Windows and macOS. Made with universal_ble (a Flet extension of
  the app's own, packages/flet-ble-kiss).

## 1.0.2 beta – 2026-11-24

- **Services on APRS**: Messages › Services lists the services that answer a message – FIND (where a
  station was last heard), REPEAT (the nearest repeaters), WXNOW (the nearest weather), UTC (the time),
  9M2PJU-4 (satellite passes, sunrise and sunset) and MAILMY (e-mail from the radio). A tap on a command
  puts it in a new message to the service, ready to send; the answer comes in that conversation.
- **Android**: the map goes edge to edge (no frame around it); the "Running" notification has its own icon
  instead of a white square; the "Accept files" switch on Files wraps its label on a phone, and the "Open the folder"
  button (which cannot open the app's private folder on a phone) is gone: a received file has its own
  "save a copy" button.
- **Spotting an activation (SOTA, POTA, WWFF, SIOTA, GMA, WCA castles, IOTA, lighthouses)**: Messages ›
  Spot sends a self-spot by radio as an APRS message to a gateway – APRS2SOTA (SOTAwatch; the callsign is
  registered with its operator first), Camilla DL0QW-12 (GMA, and SOTAwatch for a SOTA summit; registered
  GMA users) or APSPOT (pota.app, SOTAwatch, ParksnPeaks; an account there). The reference is checked, kHz is turned
  into MHz, the comment is shortened to fit one message, a test spot can be sent; the dialog shows the
  message before it goes and the gateway's answer comes in its conversation. The last spot is remembered.

## 1.0.1 beta – 2026-11-24

- **Android: a radio plugged in opens the app.** When a TNC is plugged into the phone (the Quansheng with
  the F4HWN KISS TNC, other USB CDC TNCs, FTDI / CP210x / CH340 / PL2303 cables), Android offers
  "Open APRS & Packet to handle …"; with *always* ticked the app opens by itself and gets the USB access.

## 1.0.0 – 2026-11-24

- **The first stable version** – the same as 0.1.55, plus:
- **A radio plugged in is connected by itself**: a TNC on USB, Bluetooth or a serial port is looked for every
  3 seconds (it was up to a minute), and at once when the app comes back to the screen – no need to
  save the settings again.
- **Beta versions for testers**: Settings › App › *Also offer beta versions*. From now on new features come
  as betas first and now and then as a new stable version.

## 0.1.55 – 2026-11-24

- **Positions in the chat and in messages**:
  - send yours to the chat (a button by the text), or put it into a message being written;
  - on the map, a long press (right click) on any place: send that position to the chat or in a message,
    as coordinates ("QTH 49.74750, 13.37760") or as a locator ("LOC JN69QR");
  - the map's menu shows the place's Maidenhead locator (a tap copies it);
  - a position written in a message or a chat line gets a map button: the map shows it with a red pin and
    the sender's callsign. Understood are decimal degrees, degrees and minutes (or seconds) with N/E,
    APRS's own "4944.85N/01322.66E" and six-character locators.

## 0.1.54 – 2026-11-24

- **Files** (new section): send a file to another station over packet radio and receive files – YAPP, the
  packet radio standard (BPQ, WinPack, Paxon), over a connected AX.25 link that acknowledges and repeats
  frames. Before sending, an estimate of the time (in excellent conditions, longer through digipeaters);
  while it runs the progress, the speed, the bytes and time still to go; it can be cancelled. Receiving is
  switched on in the section, every file is offered first (a dialog on any screen, a notification in the
  background). An interrupted transfer goes on from where it stopped when the same file is sent again.
- **Messages**:
  - a longer text goes as several messages numbered 1/2, 2/2 … (up to five); the counter says how many;
  - the conversation shows the station's distance and direction now and a button to see it on the map;
    each received message keeps how far the sender was when it came;
  - a conversation can be deleted (⋮ in the list);
  - long messages wrap in their bubble; the radio / internet choice fits on a phone;
  - the "new message" bar goes away by itself (it stayed on Android) and as soon as its conversation is open.

## 0.1.53 – 2026-11-24

- **Phone: "You seem to be driving – switch the tracker on?"** When the app sees from the phone's GPS that
  you are on the move with the tracker off, it asks (in the background with a notification; a tap opens
  the app and asks). Once per trip; again only after standing still for a quarter of an hour or after two
  hours. Needs running in the background; can be switched off in Settings › Tracker. Not on computers.
- **Weather stations show their temperature** on the map, in the second line of their tag (like a
  repeater's frequency).
- New screenshots (`tools/screenshots.py` takes them all, `tests/fake_tnc.py --scene` plays a busy area).

## 0.1.52 – 2026-11-24

- **Phone top bar**: the text in the small TNC and IS lamps sits in the middle of its frame.

## 0.1.51 – 2026-11-24

- **Computer top bar** (Linux, Windows, macOS): the same lamps as on a phone – TNC, IS, GPS, the position /
  tracker button and TX – larger, side by side on the right; the callsign stays on the left. Hovering a
  lamp tells its state (TNC error, APRS-IS server, GPS satellites); a click on TX switches transmitting.
- **"Back to me"** (the map follows you while the tracker runs): the button with its countdown is now in
  the bottom left corner, above the scale.

## 0.1.50 – 2026-11-24

- **Phone top bar**: TNC, IS and GPS share one small block (IS and GPS above, TNC below), so the whole
  callsign with its SSID fits again (since 0.1.49 the SSID was cut off).
- **Map filter menu**: one line per filter, nothing cut off on a phone.
- **TNC errors in your language**: USB and Bluetooth TNC messages (no TNC plugged in, permission,
  Bluetooth off, not paired, …) are shown translated instead of in English.

## 0.1.49 – 2026-11-24

- **Station profiles**: one callsign, up to three SSIDs, each with its own symbol (Settings › Station).
  A tap on the callsign in the top bar picks one; from then on everything (position, tracker, messages,
  terminal, chat, APRS-IS) goes out under it.
- **Map**: the grey line to a moved station's real place now starts in the middle of its symbol's disc.

## 0.1.48 – 2026-11-24

- **Map filters** (funnel button): only weather stations, only moving stations (moved in the last 10
  minutes; a station just heard stays until it is clear it stands still), only repeaters, only road
  incidents (crash, emergency, work zone, flooding, fog, snow) – any mix; remembered.
- **Repeaters show their frequency** in their map tag, with the band (2 m green, 70 cm magenta) and the
  digital mode when the comment says it (DMR, D-Star, C4FM, NXDN, TETRA).
- **The map follows you while the tracker runs**, at zoom 13, like a navigation. Moved or zoomed by hand,
  a **"Back to me"** button counts down 15 s and the map then comes back by itself (or at once on a tap).
- **Warnings ahead while the tracker runs** (off until switched on in the position menu or Settings ›
  Tracker): road incidents, and other moving stations (going your way, coming towards you or crossing)
  in a lobe ahead of you – long and narrow when fast, wide in town, never behind; a bubble and a sound
  (each sound can be switched off).

## 0.1.47 – 2026-11-23

- **One switch for the internet** (Settings › APRS-IS): "Send over the internet too: my position (now,
  regular, tracker) and messages". It now also governs *Send my position now* (before, that always went
  to APRS-IS) and sets the default way for messages (radio and internet, or radio only; each message can
  still choose). Transmit (TX) stays the radio's switch: with TX off and this on, everything goes over the
  internet only – the app works with APRS-IS alone.
- **The IS lamp turns red for a second** when something goes out over APRS-IS, like TX on air.
- **Stations sharing one place** (a digipeater, an iGate and their objects on one mast): all of them now
  move off the place, which stays free for its grey dot; before, the first marker covered it and you could
  not tell where the group really is. The dots are drawn on top.

## 0.1.46 – 2026-11-23

- **Fix: the .flatpak file from the release could not be installed** ("GPG verification enabled, but no
  signatures found"): it carries our repository's key, so Flatpak wants a signed build, and the build was
  not signed. It is now signed with the repository key when it is built, and installs both on its own and
  over an installation from our repository.
- **Settings in a wide window**: an open block's fields are on the left, no longer centred.

## 0.1.45 – 2026-11-23

- **Fix: the map was not redrawn after zooming with the fingers**: the new zoom was asked for only once,
  just after the fingers lifted; a fling going on (or a question still pending) left the markers, the
  lines and the scale as they were (grey lines over half of Europe, "10 km" at continent size). While the
  map is on screen it is now asked every second where it looks, and redrawn when that changed.

## 0.1.44 – 2026-11-23

- **Your own trail**: with trails on, your station gets one too, from the GPS (the last half hour, in
  memory only).
- **Trails** red and a pixel thicker than the grey lines to moved markers.
- **Fix: long lines across the map**: APRS objects (repeaters, events…) are now places of their own under
  their names ("object of DB0AB" in the details); before, they moved the sending station between all its
  objects and the trail joined them across the country. A killed object goes away; a jump no vehicle can
  make starts a trail again.
- **Fix: stray lines and lost markers**: two moved stations at one place shared one dot, which confused the
  map (old lines stayed, markers – even your own – disappeared).
- Zoomed far out (a whole region on screen) the markers are no longer spread: it made a web of lines.

## 0.1.43 – 2026-11-23

- **Measure a distance on the map**: long press › *Measure distance from here* and tap the other point (or
  *Distance from my position*): a dashed line and the distance with the direction in degrees from north
  (handy for pointing an antenna). Another tap moves the far end, ✕ ends it.
- **Station symbols on a small light disc** with a soft shadow: they no longer melt into green forests or
  brown hills.
- **A grey dot** at the end of the line from a moved marker: where the station really is.

## 0.1.42 – 2026-11-23

- **Android back gesture**: closes the open menu, otherwise goes back to the screen shown before (Settings
  → Messages → Map …) and only from the first one leaves the app (to the background; receiving goes on).
- **Unsaved changes in Settings**: leaving them with something changed and not saved asks: Save or Discard.
- **Station labels**: always light tags with deeper colours and a soft shadow, also in the dark theme
  (the map itself is light); the same in TAK and in the legend.
- **Fix: markers jumped by kilometres when zooming**: overlapping markers now move only a little around
  their own place (a chain of nearby stations no longer becomes one big group); the line to the real
  place is clearer.

## 0.1.41 – 2026-11-23

- **Fix: APRS-IS went quiet after saving the settings** (e.g. a new SSID or symbol): the app logged in
  again without the area around your position, and the server sends nothing without one; only a restart
  helped. The GPS position now carries over and the area is always set by the first fix. The stations
  heard also stay on the map after saving.
- **Overlapping markers spread out**: stations at the same or nearly the same place (a digipeater and
  an iGate on one mast) are laid out in a small circle, each with a thin line to where it really is; your
  own station stays in place. Zooming in they return to their places.
- **Map menu**: long names (Online map / OpenStreetMap) on two lines, so they stay inside the menu.

## 0.1.40 – 2026-11-23

- **Tracker**: the position button in the top bar now opens a menu: send the position now, or start the
  tracker (▶) – the GPS position then goes out by itself, by radio while TX is on (and over the internet
  when chosen). Green ▶ while it sends, amber while it waits for the GPS or for TX; ⏸ stops it. Kept
  across restarts.
- **Settings › Tracker**: a fixed interval (1–30 min), or **smart (SmartBeaconing)** like the APRS and LoRa
  APRS trackers: standing still once in 10–60 min (60 by default), moving more often the faster you go,
  at once on a turn; profiles on foot, bike and car. Positions carry course and speed.
- **Fix: APRS-IS could not be switched on**: the field for the licence sentence never appeared, so the
  sentence could not be typed. The sentence is now also written out above the field (and can be copied).
- **Fix: "no internet" after the background**: phones that cut an app off the network for a while in the
  background (Xiaomi) made the map flip to the offline map and back. The app no longer checks while in
  the background or just after it returns, and goes offline only after three failed checks in a row.
- **Map bar fits on a phone**: the muted map and the legend moved into the map menu.

## 0.1.39 – 2026-11-23

- **Your own offline maps** (Settings › Offline maps): import a better map, e.g. a topographic one, from
  wherever you get it: raster tile maps in MBTiles, PMTiles (v3), SQLiteDB (OsmAnd, Locus), a ZIP of
  z/x/y tiles (osmdroid/MOBAC), or a ZIP/7z with such files inside (7z on a computer with 7-Zip).
  Several files at once; on a computer the map is used where it lies, on a phone it moves into the app.
  Vector maps (Mapsforge, vector MBTiles) are not supported and are refused with a reason.
- **Map menu**: the map button now chooses between the online map (OpenStreetMap), the imported map and
  the basic offline map, on the APRS map and on the TAK map; without internet the imported map is used
  when there is one. Where the imported map has no tiles the basic map shows under it; past its most
  detailed zoom its tiles are enlarged.
- **Station trails** (map, the line icon): where each moving station went in the last half hour, a red
  line like on aprs.fi; off by default, kept in memory only.
- **Foldable map toolbar**: the bar folds into a gear button and stays folded next time.
- **APRS Thursday**: one short line ("next one in …"), the rest behind an ⓘ button.
- **Messages**: the To field and the text each on their own full-width line, the character count by Send.
- The walking person is back for the `/[` symbol.

## 0.1.38 – 2026-11-23

- **APRS-IS with the phone's GPS**: the area the server sends stations from ("within 50 km of my position")
  now comes from the GPS, not only from a position typed in; with only the phone's GPS nothing came
  before. When you move by more than a tenth of the radius, the server gets the new area.
- **Phone top bar**: all lamps in the same frame and spacing, a satellite icon instead of "GPS", the
  "send my position" button framed too, and the TX lamp a little away from the edge.

## 0.1.37 – 2026-11-23

- **APRS digipeater** (Settings › Digipeater): fill-in (WIDE1-1, for a home station) or full (WIDEn-N
  with a hop limit, 2 by default), frames addressed to your callsign or aliases (e.g. RELAY) too; the
  same packet only once in 30 seconds, never your own; only while transmitting is on.
- **Android: a TNC over Bluetooth** (Settings › Connection › TNC over Bluetooth): a paired TNC or radio
  with the serial port profile (SPP), e.g. Mobilinkd TNC3 or a handheld with a Bluetooth KISS TNC.
  Android asks once for "Nearby devices". Bluetooth Low Energy-only TNCs are not supported.
- README: verified also with the VGC VR-N76 and AnyTone UV890 handhelds.

## 0.1.36 – 2026-11-23

- **Offline map with roads and more places** (Europe): motorways (from the whole country's view) and main
  roads (closer up) from Natural Earth; places of 1,000 people and more (one level smaller than before,
  shown close up) and each country's 30 highest peaks (before 15). About 0.9 MB more in the packages.
- SSID 0 is labelled "no SSID" too (on air it is the same).
- README with new screenshots from the computer and the phone, and all the features described again;
  macOS and iOS are built but untested: testers wanted.

## 0.1.35 – 2026-11-23

- **Android: keeps running in the background** (Settings › Background and screen): receiving, beacons,
  messages and TAK go on when the app is not on screen or the phone is locked, with a notification
  ("Running: receiving and transmitting go on") and a wake lock. Needs the location permission (Android
  allows this kind of service only so). Uses more battery; off by default.
- **Keep the screen on**: never, while TAK runs, or always while the app is open; on phones and computers.

## 0.1.34 – 2026-11-23

- **The callsign is required**: until one is saved, its field in Settings is framed red and has the
  cursor, and the app stays in Settings (another screen brings you back to the field with a message).
- **Offline map with more detail** (Europe): some 17,000 towns of 5,000 people and more and each
  country's highest peaks (▲ with the height), from GeoNames (CC BY 4.0); more appear as you zoom in.
  Names are drawn only around what is on screen, so phones stay quick. About 275 kB more in the packages.
- **A scale bar** in the lower left corner of the maps ("5 km", "200 m").
- **The map turns less easily**: two fingers either zoom or turn it, and turning needs a clear twist
  (60° instead of 20°).
- **TX lamp**: a red frame and red text while transmitting is on, all red only while a frame goes out
  on air (estimated from its length at 1200 Bd).
- Settings: the first field's label in each block is no longer cut off; shorter GPS choices on phones.
- Android backs up the app's settings again (switched off in 0.1.33 for a clean first-start test).

## 0.1.33 – 2026-11-23

- **Confirmation sentences only once**: the sentences typed to switch on TAK, BBS SERVER and APRS-IS
  (the licence) are asked for the first time only; afterwards, and after updates, switching on just works.
- **Phone GPS by default**: on a phone with no position typed in, the app uses the phone's GPS.
- **Settings show the GPS position**: with the phone's (or a USB) GPS chosen, the latitude and longitude
  fields are greyed out and the position from the GPS (with its accuracy) is shown under them.
- **Android keeps no backup of the app's settings**: an uninstall really starts afresh (a restored old
  settings file had skipped the language question and the licence warning).
- **TAK on a phone**: who you are, the team and the number of stations are on their own line, whole.
- **Handheld radio** in the APRS symbols: "/[" is the person / handheld (HT) symbol, now shown as 📻.

## 0.1.32 – 2026-11-23

- **The phone's language is recognised**: the app asks the device for its languages (Android and iOS do
  not tell them the way computers do), so a phone set to Czech starts in Czech.
- **The very first start asks for the language**: the one the device uses is offered ("System"), any other
  can be picked; then the licence warning comes in that language. Asked once.
- **Settings are folded up in blocks** (TNC, Station, GPS, APRS-IS, VARA FM, TAK, Sounds, App); a tap on
  a block opens it. The first time, the blocks that must be filled in are open.
- **Sounds**: a short beep when the radio transmits, and sounds for a new APRS message, packet chat line
  and TAK GeoChat message; each can be switched on or off in Settings › Sounds, with a button to hear
  them. On phones and computers.
- The map no longer logs errors every few seconds after the browser of the web version went away.

## 0.1.31 – 2026-11-23

- **TAK takes less room**: while TAK runs, its header is one slim line – who you are, the team and the
  number of stations, a warning icon when transmitting is off, "send my position" and a small switch.
- **TAK on a phone: the map and GeoChat are two screens**, switched by two icons in that line. On the map
  a number on the GeoChat icon and a short message tell about new messages.
- **The team's moves in GeoChat**: who appeared on the map and who moved how far (at least 200 m, at
  most every 2 minutes per station), between the messages.
- TAK frames are at most 220 bytes, so they also fit LoRa KISS modems (MeshCore's "KISS Radio Modem").

## 0.1.30 – 2026-11-23

- **Phone top bar as a dashboard**: TNC, IS, GPS and TX are small lamps – green when working, grey when
  not, TX red while transmitting is on; a tap on TX switches transmitting, a tap on TNC or GPS tells
  their state. A long callsign is shortened instead of pushing the switch off the screen.
- **The same on/off icons on every screen**: Monitor (stations from the internet, pause, clear) and
  Stations now use the lit / crossed-out icons of the map.
- **Terminal**: just the list of saved BBSes and the connect / disconnect icons; "New station…" in the
  list opens the fields for a callsign and path (and saving it).
- **TAK on a phone**: while typing a GeoChat message the map and the station list step aside, so the
  keyboard does not cover the text.
- The Android .apk is now signed with the project's permanent key (uninstall the old app once; from
  now on new versions install over it), and the release has the .aab for Google Play.

## 0.1.29 – 2026-11-23

- **A warning at the first start**, to be accepted before the app can be used: the app makes a radio
  transmit, transmitting needs an amateur radio licence, wrong use can interfere with other services
  (also emergency ones) and put people at risk, you are responsible for what you transmit. Shown once.
  The checks inside the app (the Transmit switch, the licence sentence for APRS-IS…) stay as they were.
- **Ready for Google Play** (not published yet): each release also has a signed `.aab` for Google Play
  (once the signing key is in the GitHub secrets), without the app's own update check, which Google
  Play does not allow; growing build numbers, Android 16 as the target, a privacy policy page and the
  store texts and pictures in `packaging/play`.
- Serbian texts added in the last versions are in Cyrillic like the rest.

## 0.1.28 – 2026-11-23

- **New versions on phones too**: the check once a day now works on Android and iOS (it could not
  verify GitHub's HTTPS certificate there). On Android "Download" fetches the new .apk straight away;
  open it to install. A small icon in the top bar shows a new version.
- **Phone: About is in the ☰ menu** (with "New version …" when there is one, and "Check now" inside),
  so the top bar has room.

## 0.1.27 – 2026-11-23

- **Map: zoom buttons and a compass** in the lower right corner, small so they take little of the map
  (on the APRS and the TAK map, on phones and computers). The compass needle shows where north is when
  the map has been turned; a tap turns it north up again.
- **Android: the app icon is blue to the edges**, with no white margin around it; the launcher shapes
  it (circle, rounded square…) like the other icons.

## 0.1.25 – 2026-11-23

- **Phone: the screens are in a menu again**, sliding in from the left with the ☰ button in the top bar
  and hiding when a screen is picked, so the whole screen below the top bar is for the content. Unread
  messages show on the ☰ button.

## 0.1.24 – 2026-11-23

- **A much faster map, above all on phones**:
  - the offline map sends only the area around what is on screen (at least ~300 km each way), thinned
    out to what the zoom can show, instead of the whole world (hundreds to a few thousand points
    instead of ~50,000); it is refilled when the map is moved far or zoomed;
  - only the stations in that area are drawn (at most 150 on a phone), and a station that did not
    change keeps its marker, so nothing is sent again for it;
  - the map no longer reports every frame of a pan or zoom to the app; where it looks is asked for
    after a gesture;
  - switching to another screen and back no longer throws the map away and builds it again.

## 0.1.23 – 2026-11-23

- **The phone's own GPS** (Settings › GPS: The phone's GPS): the map and the beacon use the phone's
  location; Android asks for the permission once. A tap on "GPS" in the top bar tells its state.
- **Map**: the "Stations from the internet" and "Last 2 hours" filters are icons next to the map buttons
  (lit when on), so the bar takes one line; the OpenStreetMap credit is a small line in the corner.
- **Switching between the offline and the online map is immediate**: the offline map is sent to the
  screen once and then only shown or hidden.
- **"Centre on my position" with no position** now says how to set one instead of doing nothing.

## 0.1.22 – 2026-11-23

- **Android: a TNC on the phone's USB port** (Settings › Connection: TNC on USB, through an OTG cable):
  CDC-ACM devices such as the Quansheng with the F4HWN KISS firmware, CP210x and FTDI cables. Android
  asks to allow the app to use the device.
- **Phone layout fixed**: smaller type and denser fields (fit also with a large system font), dialogs and
  fields no wider than the screen, long checkbox and field labels wrap instead of running off the screen,
  the APRS Thursday, Stations and map bars fit. A tap on "TNC" in the top bar tells its state or error.
- **Callsigns are always capitals**, whatever the phone keyboard types.

## 0.1.21 – 2026-11-23

- **Phone: the screens are in a bar along the bottom** instead of a side menu that covered half of the
  screen. The bar scrolls sideways when the screens do not fit, and the open one stays in sight.

## 0.1.20 – 2026-11-23

- **New platforms**: every release now also has
  - **Android** (`…-android.apk`), tried in the Android 17 emulator: connects to the TNC over the network
    (KISS over TCP);
  - **macOS** (`…-macos.dmg` and `.zip`, not signed by Apple: the first time right-click › Open);
  - **iOS** as an unsigned `.ipa` for sideloading (AltStore, Sideloadly).
  The macOS and iOS builds are made on GitHub and not tried on Apple hardware yet.
- **Phone layout**: on a narrow screen a menu replaces the side bar, the top bar is slimmer, Messages show the
  list or one conversation with a back button, TAK puts its map above the stations and GeoChat, and the map and
  monitor toolbars fit. BBS SERVER, the serial port and USB GPS are left out on phones.
- **Switching TAK or BBS SERVER on and off is fast again**: the screens are now built the first time they are
  opened instead of all at once (this also makes the app start faster).
- Back to the desktop layout when a narrow window is made wide again.

## 0.1.19 – 2026-11-22

- Fix: outside TAK mode, TAK frames heard on the radio (binary, to `TAK`) were read as APRS and could
  add a bogus station to the map and the station list. They are now left to TAK mode (the monitor still
  shows them decoded).
- The VARA FM hint in Settings names the terminal's *Connection* choice.
- The simulated TNC can send TAK stations and GeoChat (`tests/fake_tnc.py --tak`).
- README: all features described, new screenshots (offline map, terminal over VARA FM, TAK, more settings).

## 0.1.18 – 2026-11-22

- **Terminal over VARA FM**: with VARA FM's address set in Settings › VARA FM, the terminal offers
  *Connection: Packet (AX.25) / VARA FM*. Over VARA it connects to BBSes and nodes that take VARA FM
  (BPQ, RMS gateways…), through VARA's TCP interface (command port 8300, data 8301 by default), with
  digipeaters if given. The state line shows VARA's progress, PTT and the transmit buffer; *Stop
  connecting* aborts a connect at once. VARA runs on its own (Windows, or Wine on Linux) with the radio
  on a sound card, e.g. an AIOC cable. A pretend VARA for trying it without a radio: `tests/fake_vara.py`.
- Tests: the offline map test also runs where Flet is not installed.

## 0.1.17 – 2026-11-22

- **Offline map** bundled with the app: country borders, coastlines and about 1,000 bigger cities
  (Natural Earth, public domain), for the APRS map and for TAK. More and smaller cities appear as you
  zoom in. A button on the map switches to it; **with no internet the map switches to it by itself**
  and says so, and back to OpenStreetMap when the internet returns.
- The map can no longer be zoomed out so far that the world repeats.

## 0.1.16 – 2026-11-22

- **USB GPS module** as the source of your position (Settings › GPS): NMEA from u-blox, VK-172 and
  similar modules, the speed found automatically, reconnecting when unplugged. With a fix the map,
  the station list, the beacon (with the APRS altitude extension) and TAK use the GPS position; without
  one, the position typed in Settings. The top bar shows the GPS state; the map centres on the first fix.
- **TAK**: a new section that turns the app into a TAK station over the radio – positions (PLI) and
  GeoChat in TAK Protocol v1 (protobuf) in AX.25 UI frames, compatible with ATAK, WinTAK and iTAK.
  The TAK stations on the map, coloured by team and faded when stale; a station list; GeoChat to
  everybody or to one station; your position every N minutes and with a button. Callsign, team, role
  and interval in Settings › TAK. Switching it on takes a typed sentence ("TAK must have another
  frequency than APRS") and, like BBS SERVER, turns everything else off. The monitor shows TAK frames
  decoded. [Specification](docs/TAK.md).

## 0.1.15 – 2026-11-22

- Chat: a message that starts with a character APRS uses (`?`, `:`, `>`, `!`, `@`…, e.g. a smiley
  `:-)`) gets a leading space on the air, so other stations no longer take it for APRS and drop it.
- Chat: a message longer than 256 bytes is sent as several frames, split between words, instead of
  one frame some TNCs would drop.
- [Packet chat specification](docs/CHAT.md) (also [in Czech](docs/CHAT.cs.md)), for using the chat
  from other software.

## 0.1.14 – 2026-11-22

- **BBS SERVER guide** in English and Czech ([docs/BBS.md](docs/BBS.md), [docs/BBS.cs.md](docs/BBS.cs.md)):
  switching it on, the settings, where the files are, every option in bbs.toml, the placeholders in the
  texts, users.toml, the message files and the user commands, with screenshots. The BBS SERVER section
  has a *Guide* button that opens it.
- **README in Czech** ([README.cs.md](README.cs.md)) with Czech screenshots; both READMEs link to each other.
- New screenshots in English and Czech, light and dark, now with BBS SERVER.
- The BBS folder is shown with ~ for your home folder.

## 0.1.13 – 2026-11-22

- **BBS SERVER**: the app can run its own packet BBS on your callsign with its own SSID. Users get the
  classic W0RLI / MBL / FBB commands (L, LM, LB, R, RM, S, SP, SB, K, KM, N, NQ, NH, I, H, J, B), personal
  messages and bulletins. Everything lives in files in the BBS folder: bbs.toml (with comments),
  welcome.txt, help.txt, info.txt, users.toml, and one text file per message. The BBS SERVER section shows
  who is connected, the messages (read, delete) and a log.
- Switching BBS SERVER on takes a typed sentence ("BBS SERVER must have another frequency than APRS"),
  and while it runs everything else is off: APRS, APRS-IS, iGate, beacon, messages, APRS Thursday,
  terminal and chat. The monitor stays.
- Settings › BBS SERVER: SSID, clients at the same time, inactivity timeout (seconds), maximum TX time per
  connection, maximum stored messages and the welcome message (ASCII art welcome), written to the BBS files.
- Terminal: while connecting, the attempts are shown with their times ("attempt 3/9"), and the Disconnect
  button becomes *Stop connecting*, which stops the attempts at once.

## 0.1.12 – 2026-11-22

- **APRS Thursday**: a new section for the weekly #APRSThursday net. Shows whether the net is on
  (Thursday, UTC) or when the next one starts, and whether you are in the HOTG group. Check in with
  one button ("CQ HOTG …" to ANSRVR, by radio or over the internet, with the delivery state), read
  the group's messages in their own feed (they no longer fill your inbox), leave the group
  ("U HOTG"), open the map of check-ins on aprs.to. ANSRVR's one message per 30 minutes is shown.
- Terminal: a list of **saved BBSes and nodes** (callsign and digipeater path): save the station
  you typed, pick one from the list to fill in the fields, remove it again.
- New screenshots; README describes the new features and the Windows install.

## 0.1.11 – 2026-11-22

- Map: callsign labels have a thin dark frame, so they stand out on a colourful map.
- Map: a *Muted map* button fades the map tiles; the stations keep their colours. The choice is saved.

## 0.1.10 – 2026-11-22

- Polish: 16 languages in all.
- Chat shows only text meant for people: frames to CQ, QST, ALL or your own callsign. Automatic
  frames, such as a digipeater's "DX de …" report of the farthest station it heard or station IDs,
  stay in the monitor.

## 0.1.9 – 2026-11-22

- Third-party packets (`}`), which an iGate uses to put an internet station on the air, are now
  unpacked: the station inside shows on the map at its position, marked *iGate OK0XYZ* in the
  station list until your radio hears it directly.
- Messages for you that an iGate relays from the internet by radio are now received and
  acknowledged (the ack goes back by radio for the iGate to pass on). Before, they were dropped
  unless the app was also connected to APRS-IS.

## 0.1.8 – 2026-11-22

- Monitor: a *Stations from the internet* switch hides the APRS-IS lines (`[IS]`) and leaves only
  what the radio heard and sent. The choice is saved. The radio's frames are kept apart, so a busy
  APRS-IS feed no longer pushes them out of the monitor history.
- Windows: an installer and a zip are built with every release; serial ports are listed as
  "COM5 – USB-SERIAL CH340" instead of repeating the port.

## 0.1.7 – 2026-11-17

- 13 more languages, 15 in all: Brazilian Portuguese, Croatian, Czech, Danish, English, French, German, Italian, Norwegian (Bokmål), Serbian (Cyrillic), Slovak, Slovenian, Spanish, Swedish and Ukrainian. The app picks the system language,
  Settings › App › Language picks another. APRS symbol names stay in English outside Czech.
- The APRS-IS licence statement can be typed in any of these languages.

## 0.1.6 – 2026-11-17

- Settings › App › Appearance: as the system, light or dark.
- "As the system" now also sees a dark desktop that only says so through its theme (Linux Mint's
  dark themes and the like leave the light/dark preference unset), and follows changes within 30 s.

## 0.1.5 – 2026-11-17

- Own Flatpak repository with automatic updates:
  [michalsiman.github.io/aprs-kiss-app](https://michalsiman.github.io/aprs-kiss-app/). The `.flatpak`
  file from a release now also takes its updates from there.
- Right-click the map (long press on a touch screen): *Set as my position* or copy the coordinates,
  so you no longer need to type them in.
- Settings are more compact: smaller text and input boxes.

## 0.1.4 – 2026-11-17

- Tells you when a new version is out: once a day at most it asks GitHub for the latest release
  (nothing about you is sent). A button in the top bar opens the download page; a short notice is
  shown once per version. The About window shows the last check and can check now; Settings can
  switch it off.

## 0.1.3 – 2026-11-17

- Closing the window asks first and says what would stop (receiving, the beacon, the iGate,
  connected sessions); it can also just minimise the window.
- README links to the F4HWN firmware and its KISS TNC app.

## 0.1.2 – 2026-11-17

- Legend for the map and the station list: what the callsign colours mean (heard by the radio,
  internet only, tracked, you) and which symbols are shown, with their names.
- The whole APRS symbol set with names in English and Czech, including LoRa iGates and
  digipeaters; 📍 is left only for symbols that are not in the table.
- "Stations from the internet" on the map and in the station list (one shared, saved choice).
- The station list says "radio" / "internet" and the symbol's name; the station window shows the
  symbol's name and code.

## 0.1.1 – 2026-11-17

- Install with one click: a Flatpak and a `.deb` with every release, besides the tarball.
- App icon, desktop entry and AppStream metainfo (app id `io.github.michalsiman.aprs_kiss_app`).
- About window (ⓘ in the top bar, or Settings): what the app does, version, links to the source,
  issues, new versions, the F4HWN firmware and its KISS TNC app, the author.

## 0.1.0 – 2026-11-17

First standalone version, for Linux.

- The radio core of the Home Assistant integration 0.3.4 (KISS, AX.25, APRS, APRS-IS, iGate,
  sessions) without Home Assistant; `Engine` replaces the integration's hub and announces events
  to listeners.
- TNC transports are pluggable (TCP and serial built in), ready for Android USB and Bluetooth.
- Settings and message history saved as JSON in the user's data folder.
- Flet desktop app: map, messages, stations, terminal, chat, monitor, settings; English and Czech.
- Tests of the core and of the engine against the simulated TNC; CI and a Linux build workflow.
- Light and dark mode following the system; screenshots in the README.
- The simulated TNC has more stations and `--message-every` (0 = no messages).
