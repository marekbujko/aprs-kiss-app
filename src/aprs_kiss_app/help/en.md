# Help

## Getting started

On the first start an **assistant** sets up the basics in four steps: the callsign, the position (coordinates, a
locator, a place picked on the map or a GPS), the connection (APRS-IS over the internet with a server suggested for
your region, a TNC, or both) and the **TX** button: the app transmits by radio only while TX in the top right corner
is on (it is off after every start). *Skip* leaves it all to Settings, as below. Later the assistant can be run
again from *Settings › Station › Run the setup assistant again*.
Moving from another computer or phone? The first step has **Restore from a backup…** – settings, messages and
everything else come back.

The map opens where you left it, at the same scale (with the tracker on, at your position). The first time, with no
position known, it opens over the country the device is set to.

1. **Callsign.** Fill in your callsign in *Settings › Station* and save. Nothing works without it (the field is framed
   red until it is saved).
2. **The radio.** In *Settings › TNC connection* choose how the TNC or radio is connected: network (KISS over TCP),
   USB / serial port, Bluetooth, Bluetooth LE, the Direwolf sound-card modem (on a computer) or Data2G. The **TNC** lamp
   in the top bar turns green once it is connected.
3. **Your position.** In *Settings › Station*, in your profile: type it in (degrees, e.g. 49.7458 and 13.3772), use
   *Pick on the map* there (zoom, tap the place, OK), take it from a GPS (the phone's, a USB GPS), or long-press
   (right-click) the map › *Set as my position*.
4. **Transmitting** is **off** at first – the app only listens. The **TX** button in the top bar switches it on; only
   licensed radio amateurs may transmit.
5. **The internet (APRS-IS)** is optional: *Settings › APRS-IS*. Without a radio the app works over the internet alone.

Any setting is quickly found with **Search settings** at the top of Settings (e.g. "password", "sound", "digipeater").

## The top bar

- **The active profile's name** (its callsign, unless you named it) with its icon. Under it, in small letters: the
  callsign-SSID (under a name of your own) and, beside it, the profile's **Mic-E status** – or, when it does not send
  Mic-E, the start of its **position comment**, as much as there is room for.
  A tap switches the profile (each with its own name, SSID, icon, comment and tracker) – from then on everything goes
  out under it; *Edit profiles* there opens Settings › Station.
- **TNC, IS and GPS lamps** are green when they work. A tap (on a computer, the mouse over them) tells their state.
  IS turns red for a second when something goes to the internet.
- **The position button**: a **tap sends your position** at once (by radio when transmitting is on, over the
  internet when chosen). **Hold it** (or right-click) for its menu: *Send my position now*, start or stop the
  **tracker** (▶ / ■), the tracker's warnings and settings; a tap anywhere outside closes the menu.
  EMERGENCY can be switched on only with a real callsign (not N0CALL or empty) – help has to know who calls. The map
  and the top bar carry labels for screen readers (TalkBack, VoiceOver).
- **TX** switches transmitting on and off. A red frame = transmitting is on; all red = a frame is going on air now.
- **ⓘ** (on a computer) *About*: the version, what is new, copying the log for a bug report. On a phone *About* and
  *Help* are at the end of the ☰ menu.

## The menu

The screens are in two tinted sections: **APRS** (Map, Messages, Stations and **More**: Bulletins, Weather alerts, APRS Thursday, APRS OTA,
*Who hears me*, *Network analysis* and *My APRS objects*) and **Packet
Radio** (Terminal, Chat, MesNet, Files, Monitor, BBS SERVER, TAK). Settings is always last. On a phone the menu slides in with
☰; on a computer it is the bar on the left (it can hide behind ☰ there too: *Settings › Appearance*). On a computer
*Quit* at the bottom of the menu ends the app (it asks first, as closing the window does). On a phone or tablet
*Quit* is there too: it closes the TNC, GPS and internet connections, saves everything and ends the app – with
*Keep running in the background* on, the phone would otherwise keep it going after you leave it.

## The map

### The map's buttons
- **Search** (the magnifier): a field opens under the bar; from the third character the map shows only the stations
  and objects whose callsign or name has the text – among all on the map, not only those on screen – with how many
  were found, and brings them into view (it only moves when they fit at the present zoom, else it zooms out). The ✕
  or the back gesture closes it and the map goes back to where it was; a tap elsewhere does not.
- **Centre on me**, **zoom in / out**, the **compass**, the scale. A tap on the compass switches *north up* and
  *where you go up* (tinted): while the tracker runs and you move (from 5 km/h) the map turns so that where you go
  is up, as in a navigation; standing, it stays turned. Symbols and names stay upright.
- **The map**: OpenStreetMap, topographic OpenTopoMap, the **basic offline map** (borders, roads, towns, peaks – works
  without the internet) and your **imported maps**. When the internet goes, the map switches to offline by itself.
- **Filter** (the funnel): weather stations only, moving stations only, repeaters only, warnings only – in any
  mix; **Show objects** (untick it and all APRS objects leave the map); **Hide unverified stations** (no passcode,
  e.g. CWOP weather; also in *Settings › APRS-IS*). In the same menu, **how far**: internet stations within 20/50/100 km, radio ones within
  20/50/100 km or any distance.
- Buttons on the bar: *Internet stations*, the **clock** – how old the stations shown may be (heard in the last 30 min,
  1, 2, 6 or 24 h, or all; 2 h at first, the Stations list too; in the same menu
  *Fade stations not heard for* 15 min to 6 h: they stay on the map faded until they go, and come back to full
  colour when heard again; never at first, and an emergency does not fade; a faded station's trail is drawn dashed
  and fainter too), *Trails* (where stations went: off, or the last 15 or 30 min, 1, 3, 6, 9, 12 or 24 h; 30 min at
  first; every station's trail in a colour of its own, the same each time for its callsign). The
  map source menu also has *Muted map* (stations stand out more), *Nearby temperature*, *Weather radar* (live rain
  over the online map: NEXRAD in the US, LibreWXR elsewhere (OPERA radars in Europe), its time in the corner; *Radar strength* below it, 10–90 %, so the roads still show through), *Points on the map* and
  *Legend*.
- Menus stay open while you choose; a tap outside or back closes them.

### On the map
- **A tap on a station** opens its details. A tap on **your own station** shows *Who hears me*.
- **Long-press / right-click** anywhere: the coordinates and the locator (copy), *Measure distance from here*,
  *Distance from my position*, *Navigate here*, *Share this place*, send the place or its locator in a message or the
  chat, *Set as my position*, *Place an APRS object here*, *Move an object here*.
- **A tag's colour** tells where the station's packets came from in the last hour: **green** by radio only, **light
  green** by radio and from the internet, **white** from the internet only; your own station's is **red** and a tracked callsign's **blue**, both with white letters (the legend
  in the Stations list). *Coloured tags* in *Settings › Appearance* switches it off.
- **Radio paths** (map menu): *Stations heard directly* – green lines from you to the stations your radio heard with
  no digipeater (the last hour); *Digipeater coverage* – from each digipeater lines in its colour to the stations it
  was the first to repeat (how far it reaches); *Packet paths* – a packet that came through digipeaters shows its
  way hop by hop for a few seconds.
- **ISS passes** (map menu): when the ISS passes over you in the next 48 hours (above 10°), how high and from where to
  where; whether it is up now. The ISS digipeats APRS on **145.825 MHz with the path ARISS**: *Send my position via
  the ISS* (radio only, TX on) and *Tune 145.825 MHz* (radios with the KISS frequency command). The orbit from
  CelesTrak, once a day.
- **A trail to a file**: on a station's card *More › Save the trail as GPX / KML*; your own GPS track in *Who hears me ›
  My track (GPX)*: the last 24 hours, every point recorded (one each 15 m), not the map's simplified trail.
- **Where a moving station would be now** (dead reckoning, as Xastir draws it): from a station's last position that
  gave a course and speed, a **dotted line** runs to a **faded symbol** where it would be by now, and a **dashed arc**
  through that symbol, round the last position, shows how unsure that is – it widens as time goes (a quarter circle
  every 5 minutes, half on each side of the course). Pointing at the faded symbol (a long press on a phone) says whose it is and how old. Shown for 10 minutes
  after the last position; a station standing, without a course, or with an ambiguous position gets none.
- **Stations close together**: zoomed in (a 500 m scale or less), markers that would cover each other are spread around
  the real place, and a grey line with a dot shows where the station really is. *Spread out overlapping stations* in
  *Settings › Appearance* switches it off: every marker is then exactly where its station is, over each other if need be.
  A tap on markers lying over each other lists every station there to pick from.
- **Locator grid (QTH)** in the map's menu (the cloud): faint red lines of the Maidenhead locators with each
  square's name in its corner – fields (JN), squares (JN69) and, zoomed in, subsquares (JN69qr), the finer the closer.
- **What a tag says** under the callsign is chosen in *Settings › Appearance* › *Station tags*, for every station alike: speed and direction ("45 km/h ↗"), altitude, weather (the temperature, as before) and how long ago the station was heard ("12 min"); only what the station itself sends. *Arrow the way a moving station goes* puts a small red arrowhead at the symbol of a station heard moving in the last half hour (the symbol itself is not turned).
- **Station icons** come from the standard aprs.fi set (the same as on aprs.fi and in most APRS programs). For the earlier emoji on a white disc, switch off *APRS icons (aprs.fi)* in *Settings › Appearance*.
- **Stations heard are remembered**: after a restart or an update those heard in the last day come back.
- **Tags do not overlap**: stations close together step apart, a thin line shows where they really are.
- **Repeaters** show their frequency in the tag (2 m green, 70 cm purple), **weather stations** the temperature,
  stations in an **emergency** are red.
- The **On the map: N** line under the buttons – a tap tells how many callsigns, the nearest and the farthest station.
- **Nearby temperature**: the mean of weather stations within 20 km; a tap shows which stations.
- **Last heard box** (*Settings › App*, off until chosen): the last station or object heard in the map's bottom left
  corner, as a Kenwood radio shows it – how far and which way, its radio, speed, the comment and the way it came.
- **While the tracker runs** the map follows you like a navigation app; moved by hand, it comes back after 15 s
  (*Back to me*). The ring with a pause at the button's end stops the countdown: the map stays where it is until
  you tap ▶ (the countdown starts again) or *Back to me*.

## APRS objects

An object is a place under a name of its own – a repeater, an event, a meeting point, a checkpoint. Other maps and
aprs.fi show it on its own, not as your station.

- **A new object**: long-press the map › *Place an APRS object here*. A name (up to 9 characters), an icon (the same picker as for your
  station, with the search and overlays), a comment;
  for a repeater the frequency, tone (CTCSS) and offset in the standard form `145.600MHz T088 -060`.
- **Before sending**: *How others will see it* at the bottom of the dialog shows its symbol, name and tag as
  other maps will (read back from the very packet that goes out), and the packet itself. *Preview on map* draws it
  on the map with an amber ring – an area's shape dashed – without sending anything; *Back to the object* returns
  to the dialog with everything as you left it.
- **How and how often**: by radio, over the internet or both; at once, again after 1 and 5 minutes, then every
  10 minutes to 2 hours (an internet-only object can go every 5 minutes).
- **Valid from – until**: an object can start on a given day and end by itself (the calendar follows your country:
  weeks from Monday or Sunday, the date format from *Settings › App*).
- **My APRS objects** (Menu › More, or the long-press menu on the map): up to 20 objects, each with a
  **switch** – prepare several and send only those needed now.
- **Change / move / delete**: tap the object on the map. A deleted one is sent as killed a few times, so it leaves
  other maps too.
- **Your weather station** (computers): give the object the **WXNOW.TXT** file your weather station program writes
  for APRS (Cumulus, Weather Display, WeeWX, Meteobridge…) and name it e.g. `CALL-WX`. Each time it goes out, the
  weather is read fresh from the file and sent with the weather symbol – on other maps and aprs.fi it shows as a
  weather station with its wind, temperature, rain, humidity and pressure. A file not updated for 30 minutes is not
  sent (the station program has stopped); the dialog shows what the file says now. Every 10 minutes or more by
  radio is plenty.
- **Area objects** (APRS 1.2, chapter 11): tick *Area object* in the object's dialog to send a shape instead of a
  point – a circle, ellipse, box or triangle, open or filled, or a line (drawn down and right or down and left) with
  an optional corridor either side, in one of 8 colours, bright or dark. Give its size in your distance unit; the
  position is the centre of a circle or ellipse, the lower right corner of a box or triangle, the lower end of a
  line. *Preview on map* draws it dashed before anything is sent. A size goes out in steps (small ones fine, large
  ones coarse: 0.5 mi goes as 0.41 mi, 1 mi as 1.15 mi), a corridor in whole miles; under each size, *sent as* is
  what others will draw.
  The size is sent rounded (two digits), most closely for small areas; the largest is some 700 km. Use filled shapes
  sparingly: they cover the map under them.
- **Areas from others** are drawn on the map in their colours (a filled one half see-through); a tap inside one, or
  on a line, shows its name, shape, size and owner. They leave the map like other objects: when killed or too old.
- Other programs can manage the objects through the **API** (*Settings › API for other programs*).

## Messages

- **Conversations** with a coloured circle and the number of unread messages; *All / Unread*, **search** in
  callsigns and text, *⋮ › Mark all as read*.
- **Writing**: the field across the width, under it the via (radio / internet), the position and the **templates**
  buttons, the counter and *Send* – the same in every place a message is written (chat, terminal, APRS Thursday,
  APRS OTA, GeoChat). **Templates**: your own ready texts with {me}, {call}, {grid}, {dist}, {time}, {utc}, {date},
  {greeting}; *Manage templates…* under the button or in Settings › Messaging. Days are marked in the list
  (*Today*, *Yesterday*, the date).
- **A new message**: the round **+**. A message is repeated until the other side acknowledges it; its delivery state
  shows by it: 🕓 waiting, ✓ sent, 📡 **repeated by a digipeater** (the app heard its message come back – it is on its
  way; hover for which one and how many tries), ✓✓ delivered, ⛔ rejected, ⚠ not delivered. The retry gaps (30, 60,
  120, 240 s by default) are set in *Settings › Messaging › Message retries*. A longer text goes as several messages (1/2, 2/2…). When the other side acknowledges it, a short
  "ding-ding" sounds (*Settings › Notifications*).
- **Cancel pending**: while messages to the station are still repeated, *Cancel pending (n)* above the conversation
  stops them all; they show as cancelled (an ack that still comes marks one delivered).
- **Not acknowledged**: a message of yours that got no ack after all its retries has a red outline, *Not
  acknowledged* and a *Re-TX* button (also after a restart); the conversation has a red mark in the list.
- **A message's own actions** (⋯ by it): *Re-TX* sends one of yours again with its own message number and repeats it
  until acknowledged – a station that has it already (only its ack got lost) just acknowledges it again, it does not
  show it twice; *Edit* puts its text into the message field to change and send; *Cancel sending* stops repeating one
  that is still waiting.
- **Message numbers** follow the new format of the APRS specification (APRS 1.2, chapter 14, "New Message Number
  Format"): two characters and a "}" (`{0A}`); when the other station uses the format too, each of your messages
  also carries the number of its latest message (`{0B}3F`) – a free ack. Its free acks acknowledge your messages, and
  its messages are acknowledged exactly as they came (`ack3F}0A`). Stations that do not know the format are not
  affected.
- **Without accents**: radios like many Kenwoods and Yaesus garble accented letters. *Settings › Messaging › Send
  messages without accents* sends "Děkuji" as "Dekuji" (bulletins, APRS Thursday and OTA too).
- **Message groups**: once set in *Settings › Messaging* (e.g. ALL, QST, CQ; none by default), messages to them are read too, each
  group in its own conversation under the group's name, marked with a group icon; the sender stands over every
  message – a tap on it opens its station panel. Whatever you write in a group's conversation goes to the group. To
  start one: **+** and a group under *Or to a group*. Group messages are never acknowledged; one you send to a group
  goes once, without a message number.
- **By radio / over the internet**: two icons by the message field (a handheld and a globe), one or both; remembered.
- **A position in a message**: yours or a place picked on the map, as coordinates or a locator. A position written in
  a message opens on the map. Stations mentioned in the text are offered by a small button by the message.
- **Spot**: announce a SOTA, POTA, WWFF, GMA, castle, lighthouse… activation via APRS2SOTA, Camilla or APSPOT.
- **MAIL** (aprs.wiki/mail) in Services: mail and groups between APRS stations (@CALL text, APRSM, del, join).
- **APRS nets** (in Services › Nets and groups): the nets of aprsnets.com – which are on now, how many checked in, when the
  next starts. *Check in* puts the net's message ready in the conversation (your locator for your town); just send it.
- **Services**: the APRS services that answer a message, in groups – Stations (FIND, WHOIS, ECHOMY), Weather
  (WXNOW, WXBOT, a weather report station: weather at your position or in a city, earthquakes near you, HF bands), Time and sky (UTC, satellite passes), Repeaters (REPEAT), Mail (EMAIL-2, MAILMY, MAIL, QRX,
  Winlink) and Nets and groups (aprsnets.com, ANSRVR, CQSRVR). Each has a line, its details under ⓘ, and all its commands:
  a tap puts a plain command in the message; one with arguments (…) opens a small form – the words the service knows
  to pick from (WXBOT's day and forecast, REPEAT's band and features…) and fields for the rest (a place, a callsign,
  an address) – with the message as it will go and its length. FIND and WHOIS also offer the stations you wrote to
  lately. In a conversation with a service its commands are buttons above the message field.
- **Winlink over APRS (WLNK-1)**: log in with one button (the password in *Settings › Messaging*; only three of its
  characters go on air), list, read, reply to and write e-mails.
- **Notifications**: on Android also in the background, on a computer when the window is not in front.

## Bulletins

APRS messages for everybody: bulletins BLN0–9 (news for a few hours), announcements BLNA–Z (events, for days) and group
bulletins. From the radio always, from the internet from stations within the chosen distance. **Your own bulletin**: a
number, the text and for how long (1–48 h) – the app shows how many times it will go on air and repeats it by itself.

## Weather alerts

The US National Weather Service's alerts, on a screen of their own so they do not bury the bulletins: warnings (red),
watches (yellow) and advisories (blue) to NWS-WARN, NWS-WATCH, NWS-ADVIS…, their cancels, and the full-text statements
to SKY plus the office (SKYFWD). Each shows when it ends; the map draws its counties and zones. The distance (the tune
button) is the same as on Bulletins, measured to the alert's nearest area. With *Settings › Weather alerts (NWS)* off
they are ordinary bulletins, on the Bulletins screen.

## APRS Thursday

The #APRSThursday net via ANSRVR: join with one button, the group's messages apart from your other Messages, when the
next round starts, leave. By radio, over the internet or both.

## APRS OTA

**APRS On The Air** (aprsota.org): one station hosts an "op" from a hill, a park or anywhere, and others chase it with
APRS messages through the **OTA** bot, which logs every contact on the website's map. No account.

- **Who is on the air** opens a window with the ops on the air: callsign, locator, distance from you, minutes left and
  what the op is. A list older than 5 minutes is asked anew when it opens, else by *Refresh*. ⓘ by an op asks for
  its details. Ops whose QSL you already have are at the end with a green tick, *Worked*. Points count per op: a
  host you have in the log from an earlier op only shows a grey *in the log 11/29*, and a new contact scores
  again. *Chase* closes the window.
- **The bell** in the header turns on new-op notifications for 12 hours (then it ends by itself): every 30 minutes the
  app asks (over the internet, not by radio, gentle on the bot) who is on the air and tells of an op you have not worked yet with a notification – in the background
  too. It goes by itself when the op ends or once you work it, so none are waiting in the morning.
- **Upload to QRZ / eQSL** in the log sends the QSOs not yet there to your QRZ.com logbook (its API key; needs a
  QRZ subscription) or to eQSL.cc, with the band you pick (2 m or 70 cm) – upload only contacts made by radio on
  that band. Logins: Settings › *Online logbooks*. An uploaded QSO is marked *QRZ ✓* / *eQSL ✓*.
- **The log** has *Export ADIF*: an .adi file for other logbooks (times in UTC, mode PKT, activity SIG APRSOTA;
  callsigns without the SSID, the band only when you pick *Band 2 m* – a QSO may have gone over the internet and the APRS frequency
  differs by region, so no frequency).
- **Log** (the book up by ⓘ) keeps every QSO for good: the QSL of an op you chased and each QSL you sent on your own
  op, with the time, locator and distance. On top: the statistics (QSOs, chased, on your ops, different stations,
  today, the furthest) and the awards the bot gave you.
- **Chase** sends `CHASE` with a short greeting. The bot then wants your position: the app sends it by itself
  (*Position report sent*). The top line says *Chasing … · waiting for the QSL* until the host confirms the contact.
- **Host an op** sends `HOST` with what the op is, and the position goes out by itself, by **radio** only (rule 3: a
  host sends and receives by radio). Transmit must be on. The op runs 60 minutes, each QSO adds time, at most 2 hours.
  While it runs: **+30 min** (`STAY`), **Waiting** (who waits for your QSL), **QSL** by each of them and **End**
  (`DONE`, with a sign-off for the log).
- Underneath is the whole talk with the bot and a field for any command (`PING`, `HELP`, `INFO`, `BLAST`, `PLAN`…),
  with the radio / internet choice. The bot answers each callsign only so often; a command it would not answer is not
  sent, and the app says when it can go again.
- **Unread**: what the bot sends while APRS OTA is not open (a chaser on your op, a QSL, an award…) is counted in the
  menu – by APRS OTA, by *More* and on ☰ on a phone – until you open APRS OTA. Its lists of ops are not counted.

## Stations

**Search**: the magnifier opens a field with a ✕ (closed only by the ✕ or back). Stations heard by radio or seen on the internet: distance, direction, how heard, **device** (Kenwood TH-D75,
APRSdroid… from the APRS device database), icon and comment. Sort by time, distance or callsign, search, the colour
legend. **A station's details**: its last packet, path, weather, speed and altitude, *Show on map* (the map
moves there and a red ring blinks round it five times), *Send message*, callbooks (QRZ.com, HamQTH, QRZCQ, aprs.fi). **Track**: the station's trail is on the map always, even with the trails off – an easy way to follow a few
stations. **Trail colour** (behind ⓘ): its own colour (marked A, chosen by its callsign), or another from the palette;
the colour alone no longer keeps the trail on the map (stations given a colour before keep Track ticked).

**Graphs** (the curve button in the details' header, only when there is something to draw): a weather station's
last 24 hours (temperature, humidity, pressure, wind, gusts, rain) and a station's telemetry (the channels with the
names and units the station itself sends). Drawn from what the app heard over the day; kept with the stations, so
they survive a restart.

**The packet's way on the map** (a station's details, under *More*): how its last packet came – the station, the digipeaters that repeated it, the iGate and you – as a line through those whose position is known, and the whole way in words at the bottom of the map (unknown ones in brackets) with its length. The cross hides it.

**APRS queries**: in a station's details under *More* ask it for its position (?APRSP), its status (?APRSS) or whom it
hears directly (?APRSD); the answer comes to Messages, a position to the map. *Additional queries…* there (and in the *Network analysis*, by radio over the way back)
has the rest of the directed queries of the APRS specification (APRS 1.2, chapter 15): by which route your packet reaches it (?APRST), its objects (?APRSO), messages
it has waiting for you (?APRSM) and whether it heard a station – yours, or one you type (?APRSH CALL); a tap sends
one and closes it. A query goes out once, without a message number (nobody acknowledges it: the answer is the
reply); a station with nothing to report, or that does not know the query, does not answer.
The megaphone button above the list asks everyone around
by radio: *Stations around* (?APRS? – they send their positions), *iGates around* (?IGATE?) and *Weather stations
around* (?WX?) – each at most once in 5 minutes. The app answers others' queries
itself (can be switched off in *Settings › Messaging*), after a random wait and only so often, so it never floods the
channel.

## Who hears me

Menu › More › *Who hears me*, or a tap on your own station on the map. In the last hour or day: which **digipeaters**
repeated your packets and which **iGates** took them to the internet, how many times, when last, how far and which
way; and your last packets, each with who passed it on (or "heard by nobody"). Only what went out by radio counts.

## Network analysis

Menu › More › *Network analysis*. For the last 1, 6 or 24 hours, how the stations heard reach you: **directly by
radio**, **by radio via digipeaters**, by radio but from an **iGate** (the internet on the way), or from the **internet
only** (on the air elsewhere, or never). With the internet down only the first two groups are left. Below: the
digipeaters that bring the most stations, and the stations of each group; a tap opens a station, ⋮ asks it
(position, status, whom it hears, route) by radio over the **path back** – its digipeaters the other way round.
*Save as CSV* saves the list. It is always what your own station hears. Your own scripts get the same through the
API (*Settings › API for other programs*, docs/API.md).

## Terminal

A packet connection (AX.25) to a BBS or a node, also via digipeaters. **Saved BBSs** to pick from, *New station…*, the
connection attempts and *Stop connecting*. *Connection: VARA* goes through VARA FM or Data2G (*Settings › VARA ·
Data2G*). Incoming connections are allowed in *Settings › Messaging*. When the other side sends *:BELL* (or *:RING*) on a line
of its own, the app rings and tells you.

- **Heard on packet** (the mast icon): nodes, BBSes and links heard on packet (not APRS), with the way, the number of
  frames and the time. A tap fills in the callsign and the digipeater path, ready to connect.
- **Quick texts** (the bolt left of the input line): a prepared text sent with one tap, such as "73 de {me}".
  *Edit quick texts…*: one text per line, {me} is your callsign, {remote} the other station.
- **Save to a file** (the floppy): each connection's text goes to the `logs` folder in the app's data, a file per
  day and station (`2026-12-01_OK0BBS.txt`).
- **Older BBSes' letters**: when a station does not send UTF-8, the app finds its code page (CP852, ISO 8859-2 or
  Windows-1250), shows it in the link's state and sends your text in it too.

## Chat

Plain text to CQ, QST, ALL or your callsign – everybody on the frequency hears it. A place or a locator can be sent
from the map's menu.


## MesNet

The chat mode of HAM Radio Control by IA5KRO: **private messages** with delivery
confirmation (✓✓; repeated up to three times, a red mark to send again), **groups** (⋮ › *Join a group*) and **CQ**.
The menu picks the chat; 👤+ starts one with a station; 👥 lists the stations heard, with their locators. ⋮ ›
*Announce me* sends your locator to CQ. MesNet frames are plain AX.25, so the TNC does it: **1200 Bd FM** (e.g.
144.650 MHz) or **300 Bd on HF** with a TNC that does 300 Bd (Direwolf, 7.043 MHz USB) – set which in ⋮. The robust
62-baud mode and file transfer are only in HAM Radio Control (a file offered is declined, and said in the chat).
Experimental, like the mode itself. On HF, HAM Radio Control with adaptive speed sends CQ and group messages
at 62 Bd and starts at 62 Bd with a station not heard for an hour – a TNC receives neither: its users should fix the
speed at 300 Bd (for the chat with you and for CQ and groups). FM is not affected.

*An independent implementation, written from the MesNet technical manual: not developed or endorsed by IA5KRO.
Compatibility with HAM Radio Control is provided as is, without any guarantee. MesNet and HAM Radio Control are by
IA5KRO Alessandro.*

## Files

Sending and receiving files over packet (YAPP, as BPQ, WinPack, Paxon). Before sending, the time it will take; while
sending, the progress and time left; an incoming file is offered first; a broken transfer resumes. **Photos** are
offered smaller in several sizes (each with its transfer time), other files zipped.

## Monitor

Every frame received and sent, as on a TNC. *Pause*, *Clear*, hide the internet lines; hide repeated copies (the
same frame from more digipeaters within 30 s), the nodes' NODES, BEACON and ID broadcasts, and a connected link's
acknowledgements (RR, RNR, REJ). TAK and NET/ROM frames
(the nodes' route lists, network packets) are decoded.

**Search** (the magnifier): only the lines that match are shown, the new ones as they come; clearing the box (or ✕)
shows every line again. With the **funnel** off every line stays and the matches are highlighted instead; the arrows
(or Enter) go from one to the next and show *2/10*. Capitals never matter.

Besides plain text, the search takes **fields** – `name: value`, the space after the colon optional:

- `source:` (`from:`) the sender. Without an SSID it means every SSID: `source: N2CALL` shows N2CALL, N2CALL-9, …;
  `source: N2CALL-9` only that one, `source: N2CALL-0` only the call without an SSID. For third-party traffic (`}`,
  an iGate passing on an internet packet) the station inside counts too.
- `destination:` (`to:`) the AX.25 destination (APRS, APDW17, …) or a message's addressee.
- `path:` (`via:`) a digipeater or iGate in the path.
- `type:` position, weather, message, bulletin, object, item, status, telemetry, query, capabilities, thirdparty,
  nmea, other – the beginning of the word is enough (`type: pos`, `type: wx`, `type: msg`).
- `object:` (`item:`) an object's or item's name: every packet that carries it, whoever sent it. A name with a
  space in quotes: `object: "NET 2M"`.
- `port:` `rf` (heard or sent on the radio) or `is` (APRS-IS, the internet).

Several terms must all match: `source: N2CALL type: pos` is N2CALL's positions. A comma means either:
`source: N2CALL,N0CALL`. A minus in front leaves lines out: `-type: weather`, `-port: is`. `*` stands for any
letters (`to: APDW*`). A value the search does not understand (`type: banana`) is said under the box, and nothing is
shown until it is fixed. **Show packets** (under *More* in a station's details) opens the Monitor with the search for
that station already set – for an object or area, the packets that carry its name, whoever sent them. The Monitor
keeps only the last 500 lines since the app started, but the map keeps each station's last packet (also across
restarts): when the lines no longer have it, it is shown above them with the time it was heard.

The **Packets** tab: every frame received and sent, raw; a tap shows it field by field (destination, source, path,
type, PID, contents) and as a **hex dump**. **Save capture (.pcap)** saves up to the last 2,000 frames for
**Wireshark** (it decodes AX.25 and APRS) – handy for finding faults and reporting problems. **Open capture** loads
such a file back to look through only; nothing in it is transmitted or acted on.

## BBS SERVER

Your own packet BBS on your callsign (computers only): W0RLI / MBL / FBB commands, personal messages and bulletins,
limits on clients and transmit time. While it runs everything else is off (the radio must be off the APRS frequency);
switching it on asks for a sentence to be typed. Details in the BBS.md guide. When every line is taken, a caller is told
"All BBS lines are busy" before the link ends.

The screen has four tabs: **Overview** (who is connected, messages, log), **Settings** (all of bbs.toml as a form:
name, sysop, limits, how long messages are kept, who may connect, blocked callsigns, the beacon), **Users** (add,
sysop's rights, block, delete) and **Files** (an editor for bbs.toml, welcome.txt, help.txt, info.txt and users.toml with
the placeholders and a preview). A running BBS takes every change at once; a file with a mistake is not saved.

## TAK

The app as a TAK station over the radio: positions and GeoChat that ATAK understands, a map with stations by team,
messages to all or one station. Team, role and callsign in *Settings › TAK*. Like BBS SERVER it switches everything
else off.

**ATAK with the UV-CORE plugin** (BTECH UV-PRO radios) sends packets of its own instead of TAK Protocol; the app
understands them (*Settings › TAK*, on): its stations are on the map and in the list, its messages in GeoChat, a
private one is acknowledged (✓✓ by your message = delivered). Your position and messages to all go in both formats,
a message to a UV-CORE station only in its own. When TAK starts, the app asks who is in range. The plugin's
encrypted packets cannot be read (amateur radio is not encrypted). On a phone the arrow at the top of GeoChat
leads back to the map.

## Navigation and routes

Not a way along the roads: an **arrow and a distance**, as with geocaching.

- **Navigate in the app**: long press (right click) on the map › *Navigate in the app*, or in a station's details
  (it follows the station as it moves – a friend, a support vehicle), or at a route's point. A bar on the map shows
  the arrow, how far, the direction in degrees and, moving, about how long; a dashed line leads to the goal. The bar
  is at the bottom, over the scale; its ⛶ button keeps you and the goal in view – the map moves and zooms by itself
  as you come closer (moved by hand, it waits a moment). For a station the bar also says how old its position is
  (in orange past 15 minutes) and how fast and which way it goes. The arrow
  turns with where you go while you move; standing still it points from north (↑ north). Near the goal (30 m) a
  sound says you are there; ✕ ends it, a tap on the bar shows the goal.
- **Routes (GPX, KML)**: the map's menu (the cloud) › *Routes (GPX, KML)…* imports GPX, KML and KMZ files – a race's
  course, a friend's walk, a track from another tracker – with their points (⚑). Each file has an **eye** that shows
  or hides all of it (a faint eye: only some of it is shown) and ⋮ › *Show on the map* or *Delete*. Opened, it
  lists its **routes** (the file's tracks and routes, each a line on the map) and its **Waypoints**. Each route has its
  own eye, its colour (tap the dot to change it) and ⋮ › *Follow*, *Follow backwards* or *Show on the map*; the
  Waypoints eye switches them all, and opened, each waypoint has its own. The files come in the order set in
  *Settings › Routes and markers* (the arrange button at the top goes there).
  **Tap a route on the map** for its box: how long it is and how far its nearest point is, the file it is in with
  its other routes (tap one to open it) and waypoints, *Follow*, *Follow backwards* and *Hide*. A tapped waypoint's
  box names its file too. In both, the gear (⚙) opens that file in *Settings › Routes and markers*.
  Following a route: the bar says how much of it is left and leads along it, and a sound and a line say when you are
  more than 50 m off it and when you are back.
- **Follow its way**: in a station's details – the way it went (its positions of the last hour) becomes the route.
- **Save my way as GPX**: the app records where you went from the GPS (the last week); the Routes window saves the last
  3 hours, day or week as a GPX file for others to follow.

## Tracker and alerts

The tracker (▶ in the position button) sends your GPS position by itself: at a fixed interval or **smart**
(SmartBeaconing – rarely when standing, the faster the more often, at once in a turn). *Settings › Notifications* has
**alerts** for warnings and **other moving stations** ahead of you (a bubble and a sound); *Settings › Tracker* offers
the tracker when it looks like you are driving. The other way round: with the tracker on and you standing in one place (within some
150 m) for **an hour and a half**, the app offers to switch it off – once a stop; on a phone in the background as a
notification.

## Settings › App

Language (20), units (km / mi, °C / °F, hPa / inHg), **date and time
format** – all from the system or chosen. Checking for new versions once a day, and offering betas to testers.
On a Raspberry Pi station server the new version's button installs it from the web: the package is downloaded and
checked, *Install* puts it in and the station restarts (about a minute off the air; settings and data stay).

**Last heard box** (off unless chosen): a small box in the map's bottom left corner, always the same size, with the last
station or object heard – as a Kenwood radio shows it. Its symbol and callsign (and under it the radio or program it sends with, e.g.
*Kenwood TH-D72*, or whose object it is), the time, how far and which way from you (the red
arrow), its speed and course, the Mic-E status (*[In Service]*, EMERGENCY in red), a weather station's readings
(rain, temperature, wind direction and speed, pressure, humidity; --- for what it does not send), the comment, and the way it came:
the digipeaters that relayed it (*via N1CALL-1, N2CALL-1*, or *direct*) and, over the internet, the iGate. *Details*
opens the station, *Message* writes to it (not to an object). *Stations heard by radio* or *Heard by radio or
internet* (busy: over the internet a station comes every few seconds). Only stations and objects with a position
show (not services such as ANSRVR, heard only by their messages). × hides it until the next station is heard.

**After the start** (computers and the Raspberry Pi only): what the app does right after it starts – *As it was left*
(the default; tracker, digipeater, iGate and BBS remember being on), *Tracker*, *Digipeater*, *iGate*, *Digipeater
and iGate* or *BBS SERVER*. Tracker, digipeater and BBS switch Transmit on too; the iGate only when it sends
internet messages to the radio. The iGate needs the licence sentence confirmed once, the BBS its sentence typed once.
For one run (a desktop shortcut, autostart, systemd) the mode can be given on the command line: `aprs-kiss --start
tracker` (or `digi`, `igate`, `digigate`, `bbs`, `last`), the same for `aprs-kiss-server`, or the environment variable
`APRS_KISS_START`. Such a run leaves the saved settings as they were.

**Background and screen**: **Keep running in the background** (Android, iOS): receiving, beacons and messages go on
with the phone locked (more battery). Android shows a notification meanwhile. iOS keeps an app running only while it
follows the location, so the blue location indicator shows; to spare the battery the app asks iOS for a rough
position (about 100 m from Wi-Fi and the mobile network, or about 3 km when the position comes from another GPS) and
uses the GPS only while the tracker or navigation runs. On iOS the app shows no notifications of its own yet: new
messages wait in the app. **Keep the screen on**: never, while TAK runs, while plugged in, or always. *While plugged
in* keeps the screen on only while external power is connected (charging, full or on the cable), handy in a car: plugging
in or out switches it while the app runs (Android, iOS, macOS, Windows, Linux). A computer that cannot tell (one
without a battery, the browser) counts as plugged in.

*About* shows the version, the licence and the credits.

## Settings › Station

The **callsign** (without the SSID) and your **profiles**. A new installation starts with one, made from what the
first start asked for; **Add a profile** adds another (a copy of the active one, to change what differs). Each profile
is a block of its own: the active one is open, the others show their name, callsign and icon – a tap opens them.
Drag a profile by the handle at its left (⠿) to change the order; the top bar's list shows them in that order (on
**Save**).
Each profile has:

- **Name** (Home, Mobile, Walking, En route…), shown when you switch. Left empty, the profile is named after its
  callsign (e.g. OK1ABC-9), and that name follows a new SSID or callsign; profiles from older versions get theirs so.
- **SSID** (with what it usually means: -7 handheld, -9 car, -10 internet…). Several profiles may share an SSID: only
  one is active at a time, so to others you stay the same station and only the icon, comment and beacons change.
- **Icon (APRS symbol)** shown on the maps of others. A tap opens the whole APRS symbol set (primary and alternate
  tables) with a search: type *car*, *house*, *weather*, *digi* or a code such as `/>`. The alternate table's icons
  can carry an **overlay** – a digit or letter drawn on the icon (a car with a 3, a digipeater with an L); it is sent
  in place of the table character (`3>`), as the APRS 1.2 spec says.
- **Comment** sent with the position (up to 43 characters).
- **Sends my position**: *Only when I send it* (nothing by itself; the position button still sends it once);
  *Beacon* – every N minutes (at least 10), the typed-in position or the GPS's, for a station that stays put (Home);
  *Tracker – fixed interval* – the GPS position every N minutes (from 1); or *Tracker – SmartBeaconing* by how you
  travel (**I travel**: on foot, by bike, by car) – rarely when standing, more often when moving fast, at once in a
  turn. Switching to the profile starts or stops the tracker as chosen here; the position button in the top bar still
  starts and stops it in between (while the tracker runs, the beacon waits).
- **My position from**: *Fixed* – its **latitude and longitude** in degrees, or *Pick on the map* (also: right-click
  the map › Set as my position, for the active profile) – or *GPS*: the one set up in *Settings › My Location*
  (without a fix, the fixed position, if the profile has one).
- **Position format**: *Plain* (readable by every program), *Compressed* (shorter and exact to about 1 m, course and
  speed included; a less exact position from the privacy setting goes plain) or *Mic-E*: the position in the shortest
  packet (less time on air) with a **Mic-E status** (Off duty, En route, In service, Returning, Committed, Special,
  Priority) – e.g. *In service* for one profile, *Committed* for another at a public service event.
- **Make active** switches to it at once: the settings are saved with it as the active one (with anything else
  changed in the form). **Remove** deletes it on **Save** (there is always at least one).

The active profile is marked *Active profile*. A tap on your callsign in the top bar switches at once too. From then on everything (position, messages, terminal, chat) goes out under its SSID. Messages, conversations
and heard stations stay as they were.

**Mic-E EMERGENCY** (under the profiles) is one for all of them: it asks first, then goes with every position, always
as Mic-E and exact, and stays on when you switch profiles until you end it – here, or with the red chip in the top bar.

## Settings › My Location

Each profile chooses whether its position is fixed or from the GPS, and how it goes out (*Settings › Station*). Here,
the GPS – one for every profile that uses it:

- On a phone, the **phone's GPS**: the app asks for the location permission the first time.
- On a computer, **My GPS**: a **USB GPS module** (NMEA; its port, and the speed – *Automatic* finds it by itself; the
  refresh button looks for ports again), or **gpsd** (Linux, the Raspberry Pi, a Mac with Homebrew): the service that
  already owns the GPS and shares it, on this computer at port 2947 – or another computer's address, when its gpsd
  listens on the network (`gpsd -G`).

When the active profile uses a GPS, where it says you are shows in bold. With a fix the map and the beacon use the GPS
position (and its altitude).

**Position privacy**: how exactly your position goes out: exact, or about 200 m, 2 km, 20 km, 110 km (others see only
a square). **Send speed and course**, **Send altitude**. An EMERGENCY always goes exact.

## Settings › Tracker

The tracker's own settings (how often and how it sends is per profile, in Settings › Station):

- **Standing still, once in**: how often the position goes while you do not move.
- **More accurate (the GPS all the time)** (iPhone, iPad): off, the phone's GPS rests while you stand still and between
  fixed-interval beacons – the position then comes from Wi-Fi and the mobile network, to about 100 m – and comes back
  shortly before each beacon and, with SmartBeaconing, as soon as you move. It also rests while nothing can be sent
  (transmitting off and no APRS-IS beacon). It rests only while the app is on screen: iOS does not let the app
  switch the GPS back on once it is off screen, so as the app leaves the screen the GPS takes over until you open it
  again. It saves much of the battery; on, the GPS runs all the time the tracker does. Either way, the first position after the tracker starts waits up to 30 seconds for a GPS fix (to about 50 m).
- **Offer the tracker when I seem to be driving** (a phone; needs running in the background).
- **Offer to switch the tracker off when I have stood still for 1.5 hours**.

Alerts for warnings and stations ahead are in Settings › Notifications.

## Settings › TNC connection

- **Use a TNC**: switched on, the TNC's settings can be edited and **Save and connect** (or Save) connects it; off
  disconnects at once (APRS-IS only, say), its settings kept. Under it the **state** (connected, connecting… with the
  reason, off); with the TNC connected the button reads **Save and reconnect**, for changed settings. *Tune* works only with the TNC connected.
- **Link details**: the connection in plain lines to copy into a bug report – what it is (port, speed, Bluetooth),
  how long it has been up, the bytes and KISS frames received, when the last ones came, the last error and the next
  try. They go into app.log too (*About › Copy log*). On Android with a classic Bluetooth TNC also the phone's view of
  the device (bond, type, services) and **Scan channels**: every Bluetooth serial channel of the radio is tried and
  only listened to – nothing is sent – while the TNC connection pauses; a channel that opens and brings bytes is
  usually the KISS TNC.
- **KISS over TCP**: Direwolf, a network bridge, a Wi-Fi TNC – address and port. On a computer the **Data2G (HF)**
  button fills in 127.0.0.1:8100 and **VARA FM (KISS)** fills in VARA FM's KISS port (APRS and the packet chat over
  VARA FM).
- **Serial port (USB)**: pick the port and the speed; *Look for serial ports* refreshes the list. On Windows only one
  program at a time can have a port open – close others that use it. For a port that looks like an Icom radio the
  speed is filled in as 38400 Bd (a note says so) – try another one when nothing comes in.
- **Raspberry Pi** (a serial or USB TNC): **Recover the TNC after a USB dropout** – 30 s after the TNC is gone from USB
  (RF in the cable, often after transmitting) the USB controllers are reset; still gone a minute later, the Pi
  restarts (at most once in 30 minutes, only after the TNC has worked since the start). **Restart the Raspberry Pi
  now** restarts it from anywhere over the web, asked first.
- **Network KISS server** (a computer and the Raspberry Pi): other programs – YAAC, Xastir, APRSIS32, Pat – use this
  TNC over the network, as Direwolf's KISS port (TCP, port 8001 by default; only programs in the local network are let
  in). *On – frames heard only*: every frame the radio hears goes to them, what they send is dropped and the app goes
  on as usual. *Only the KISS TNC server*: the programs receive and transmit through it (the TX switch still rules) and
  the app does nothing else – no APRS, APRS-IS, beacon, digipeater; the screen and the Pi's display show only
  **KISS TNC SERVER** with the programs connected and the frames that went through, until it is switched back.
- **USB TNC (OTG cable)** on a phone, **Bluetooth** (a paired TNC, serial profile) and **Bluetooth LE** (KISS over BLE,
  found by a scan; only devices that look like a TNC are listed – *Show all devices* adds watches, earbuds, phones). Also **LoRa APRS trackers** with the CA2RXU firmware and other Nordic UART (BLE) devices – in KISS
  or text (TNC2) mode, the app tells by itself.
- **Sound-card modem (Direwolf)** on a computer: the sound card and PTT (VOX, CM108, serial port); the app sets
  Direwolf up and starts it. *Direwolf log* shows its output.
- **Older TNC** (serial): an MFJ, AEA or Kantronics TNC that wakes up in its command mode is typed into KISS on every connect – pick it, or type its commands; *Leave KISS mode when disconnecting* gives it back to its command mode.
- **TX delay** for the TNC; **Switch transmitting on after every start** (an unattended digipeater or iGate).
- **Persistence** and **Slot time**: how the TNC shares a busy channel (often 63 and 100 ms); 0 leaves the TNC's own.
  Some radios' built-in TNCs ignore them.
- **Wait before answering in a connection (T2)**: a node often sends several frames in a row; the terminal answers
  (and sends what you typed) only once none has come for this long, so it does not transmit into the node's burst.
  Automatic (0) waits as long as another frame of the same length takes at 1200 Bd, 1–3 s.
  If you run the node: at 1200 Bd with long frames its **FRACK** (how long it waits for our answer) has to be longer
  than the airtime of its whole window plus our answer – three 236-byte frames take 5–6 s. A shorter one makes the
  node poll or send again before our acknowledgement can arrive; MAXFRAME 2 or FRACK of 10–12 s helps.
- The **path via digipeaters** your packets go out with (e.g. WIDE1-1,WIDE2-1): pick a usual one from the list in the
  field (the button at its end; paths you typed before are there too), or type your own.
- **Radio frequency**: VR-N76, UV-PRO and GA-5WB radios are tuned from the app (*Tune*, *Original*). Other radios (Kenwood TH-D74/D75, Yaesu…) ignore the command in KISS mode, even though the app says it was sent.

## Settings › APRS-IS

The internet APRS network. **Connect to APRS-IS**: switching it on asks for the licence sentence, typed once.

- **Send over the internet too**: your position (now, regular, tracker) and your messages go to APRS-IS as well as by
  radio.
- **Server** and **port** (e.g. euro.aprs2.net 14580), **passcode** (empty = worked out from your callsign).
- **Receive packets within** (km or mi of your position, 0 = none).
- **iGate: send packets heard on the radio to APRS-IS** and **iGate: send internet messages to local stations by
  radio** (only while transmitting).

Under it the state; the *IS* lamp lights when the login is verified.

**Own APRS-IS filter** (advanced): instead of the area around you, the server gets the whole filter as you type it,
e.g. `m/100 p/OK t/n -p/CW` (100 km around your position, callsigns starting OK, NWS objects, without the prefix
CW). Useful with special servers (e.g. firenet.aprs2.net). Each server remembers its own filter: change the server
and the filter you typed for it before comes back. Empty = the area as before. The filters: aprs-is.net › Filters.

**Hide unverified stations (no passcode, e.g. CWOP weather)** (off at first): stations logged in to APRS-IS without
a passcode, which APRS-IS marks in the path (`TCPXX*` or `qAX`, as in `TCPXX*,qAX,CWOP-4`). APRS-IS servers do not
pass such packets on, but the CWOP servers do, so nearly all of them are the Citizen Weather Observer Program's
weather stations, not hams'. A ham's own weather station sent to CWOP with a passcode stays. Ticked, the map and
the Stations list leave them out; the server still sends them (no filter term is added) and the packet log still
shows them. A station heard on the radio is never hidden by it.

## Settings › Digipeater

**Digipeater**: *Off*, **fill-in** (WIDE1-1 – the right choice for a home station) or **full** (WIDEn-N up to the
**Max hops** chosen – only as agreed with the local network). **Aliases** it answers to too (e.g. RELAY). It repeats only
while transmitting is on; frames addressed to your callsign too; the same packet at most once in 30 s. The **viscous
delay** for fill-in (on by default): the digipeater waits 5 s, and when a wide digipeater repeats the packet meanwhile,
it stays quiet – a calmer network.

**Station telemetry**: for a digipeater or an iGate. **Send telemetry** *Off*, *Over the internet* (nothing on the air),
*By radio* or *Both*, **Every** 10–60 minutes: five numbers (heard by radio, digipeated, radio → internet, internet →
radio, the farthest station heard directly in km) as APRS telemetry; by radio also their names every few hours. Under
it the line sent last; aprs.fi draws graphs of them (*Graphs on aprs.fi*).

## Settings › Messaging

- **Accept incoming packet connections**: another station may connect to your callsign over packet (an AX.25
  connection, as to a BBS or a node) – from its terminal, say – and the session shows in the *Terminal*, where you
  write to each other; over VARA FM too. Only while transmitting. Off: the connection is refused. APRS messages are not
  affected, they always come. Receiving files has its own switch on the *Files* screen (it allows connections too).
- **Answer APRS queries** (?APRS?, ?APRSP, ?APRSS …): the app answers by itself; by radio only while transmitting.
  ?APRSV gets the app's name and version; ?WX? is answered when one of your objects is a weather station
  (a WXNOW.TXT file): its weather, read fresh, goes out by radio.
- **Send messages without accents**: for radios that show only plain letters – "Děkuji" goes out as "Dekuji".
- **Number messages and wait for an acknowledgement** (on by default): off, each message goes once without a number
  ({01}) and nobody acknowledges it – for old radios and services that do not cope with message numbers.
- **Message retries**: the gaps in seconds between tries until a message is acknowledged, e.g. 30, 60, 120, 240 (1–10
  waits of 10 s to 1 h).
- **Winlink password** for the WLNK-1 gateway: only three of its characters go on air at each login.

**Message groups** (APRS 1.2, chapter 14): addressees read besides your own callsign, separated by commas, e.g. *ALL, QST,
CQ*. None by default: over the internet they come from the whole world. Each group has its own conversation in Messages, with the sender over every message. A message to a
group is never acknowledged – only one to your own callsign is – and one you send to a group goes once, without a
message number. By radio they come from what your radio hears. Over the internet the app does not ask for them:
`g/ALL` would bring every ALL message in the world, with no way to keep it to your region. To get them anyway, type a
filter in *Settings › APRS-IS* that asks for them, e.g. your area plus `g/ALL/QST/CQ`. Bulletins (BLN…) and weather alerts (NWS…) have
their own board and are not groups here.

**Message templates**: your own ready texts for every field where a message is written (messages, chat, terminal,
bulletins, APRS OTA, GeoChat, Winlink, objects), *Manage templates…*. The text button next to a field puts one in;
nothing is sent by itself.

## Settings › Message history

With your own **aprs.fi API key** (free, shown in your aprs.fi account) your conversations are completed from aprs.fi:
messages that came while this device was off, and those on your other devices. Enter the same key on each device and
list their callsigns (e.g. N0CALL-7 N0CALL-10; the one in use and the one without SSID are included). The app asks
aprs.fi when it starts and when you look at Messages, at most once in 10 minutes, and on *⋮ › Get messages from
aprs.fi* (with a conversation open, also your messages in it). Fetched messages are marked *aprs.fi*; nothing is
acknowledged or transmitted. Limits: aprs.fi only has what reached the internet; one request gives the latest 10
messages, so a long absence may not be filled completely; messages you wrote on another device are found only for the
stations you have lately talked with; they show no delivery state.

*Get a key: your aprs.fi account* opens the page where the key is.

## Settings › Online logbooks

For the **Upload** buttons in the APRS OTA log: your contacts go to the online logbooks.

- **QRZ logbook API key**: from your QRZ logbook's settings (the API needs a QRZ subscription).
- **eQSL user** (empty = your callsign), **eQSL password**, and the **eQSL QTH nickname** only if your eQSL account has
  more than one QTH.

The key and the password stay on this device (and in its backups).

## Settings › TAK

For TAK mode (the TAK screen, TAK over the radio):

- **TAK callsign** (empty = yours), **team** (the colour) and **role**.
- **Send my position every** N minutes (0 = only with the button).
- **Also ATAK with the UV-CORE plugin** (BTECH UV-PRO): its positions and chat are read and shown too.

**TAK on the network (ATAK, WinTAK, iTAK)** – works without TAK mode, nothing goes over the radio:

- **Send the heard APRS stations to TAK**: as CoT to TAK clients in the local network (multicast 239.2.3.1:6969 – they
  hear it without setting anything up); **Only those heard by radio**; **Where to** (host:port, empty = the usual
  place).
- **Show TAK users from the network on the map**.
- **Draw the stations with our APRS icons**: first *Save the icon set for TAK* and import the ZIP into ATAK (Import ›
  Local SD) or drag it onto WinTAK's map.

## Settings › VARA · Data2G

Computers only. The **address** and **port** of the VARA FM or Data2G modem for Terminal sessions and files (an empty
address = off). VARA FM runs on its own (Windows, or Wine on Linux) with the radio on a sound card. *Fill in Data2G*
sets 127.0.0.1:8300; *Data2G guide* opens DATA2G.md. Packet chat and APRS over VARA FM go through its KISS port instead:
Settings › TNC connection › *VARA FM (KISS)*.

## Settings › BBS SERVER

The BBS's SSID and the button *BBS settings*, which opens the tabs on the BBS SERVER screen (settings, users, files).

## Settings › Offline maps

Import your own maps for use without the internet (*Import map…*): raster **MBTiles, PMTiles, SQLiteDB** (OsmAnd,
Locus), a ZIP of z/x/y tiles or a ZIP/7z of such files (7z on a computer with 7-Zip), and **APRSdos** maps (*.MAP).
Vector maps are not supported. They are chosen with the map button; where an imported map has no tiles the basic map
shows.

The list shows each map with what it covers; the arrows move it up or down, the bin removes it. **The most detailed
map on top**: where maps overlap, the one with most detail shows (off: the first in the list is on top). **APRSdos
look**: black background and nothing else under APRSdos maps.

## Settings › Routes and markers

The GPX, KML and KMZ files imported here or in the map's *Routes (GPX, KML)…* window, listed the same way as there:
each with its eye, its routes and Waypoints, colours, *Follow* and *Show on the map*. **Drag a file by its handle**
(⋮⋮ at its left) to another place: the Routes window lists them in that order. **Import** adds more. These are files,
not settings: a change applies at once, without *Save*.

## Settings › Weather alerts

**Use the US weather service's alerts (NWS)**: the NWS alerts (NWS-WARN, NWS-WATCH, NWS-ADVIS…) name the counties and
zones they cover. On: the Bulletins screen judges them by how far those areas are, the map draws them (*Weather
warnings (areas)* in the map's menu), and a cancel ends them. Off: they are ordinary bulletins. The area outlines come
with the app; a fresh copy is downloaded once a month while alerts arrive (the line under it says how many areas are
known).

**Fill of the warning areas on the map** (0–60 %), shown at once. **Clear all weather alerts** removes them from the
board and the map, asked first.

## Settings › API for other programs

Computers and the Raspberry Pi. A REST API (JSON) for other programs: make, change, switch and delete your APRS objects;
read the state, the stations heard, the frames on the air and stations sending EMERGENCY (and acknowledge them).
**Allow the API**; **Also from other computers in the network** (otherwise this computer only) and its **port**
(8765); **Also send messages and queries** (POST /send, at most 10 in 10 minutes). It needs the **key** (*Copy key*,
*New key* – the old one stops working). Under it the address and whether it runs. *How to use it (API.md)*.

## Settings › Appearance

Theme (light / dark / system) and the menu behind ☰.

**Colours**: four schemes – Sage (soft green, the default), Slate (muted blue), Sand (warm beige) and Classic
(indigo). The appearance and the colours show at once when picked, but are kept only with *Save*; leaving Settings
without saving asks, and *Discard* brings the saved look back.

**How the map draws the stations** (kept with *Save*, the map shows it at once):

- **APRS icons (aprs.fi)**: the standard aprs.fi symbols; off, the earlier emoji on a white disc.
- **Coloured tags**: a tag's colour tells how its station was heard (green by radio, white from the internet, your own
  red, a tracked callsign blue); off, every tag is white.
- **Spread out overlapping stations**: zoomed in, markers that would cover each other move apart, with a grey line to
  where the station really is.
- **Station tags**: what the tag says under the callsign, for every station alike – speed and direction, altitude,
  weather, how long ago it was heard – and *Arrow the way a moving station goes*.

## Settings › Notifications

The **callsigns highlighted on the map**, and **alerts about them**: when one comes on the air after an hour of
silence, when it comes closer than the distance chosen, or when it is heard directly without a digipeater – a bubble
with a sound, and the system's notification while the app is not in front. A callsign without an SSID stands for all
its SSIDs.

**When one goes silent**: a highlighted callsign heard since the app started and then not heard for the minutes
chosen (10 min to 2 hours) – told once, and again when it is heard back. For your own trackers and digipeaters, or a
net where everybody beacons.

**A station sending EMERGENCY** (on by default): when any station sends a Mic-E EMERGENCY, a siren sounds and a
**red bar** stays over every screen – who, how far and which way, since when – with *Show* (on the map) and
*Acknowledge*. It goes away when acknowledged or when the station sends another kind of position; the station stays
red on the map while it is in EMERGENCY. On a Raspberry Pi the API has it too (`GET /status`, `emergencies`), for a
display next to the radio.

**Alert me to warnings ahead** (crashes, road works, fires, floods… in a lobe ahead of you) and **Warn about other
moving stations ahead** (you catch one up, or it comes towards you), while the tracker runs; **Look ahead**: how far.

**Sounds**: a beep when the radio transmits, a new APRS message, my message acknowledged, the packet chat, TAK
GeoChat, a warning ahead and a moving station ahead – each on its own, *Play them* to hear them. The EMERGENCY siren
goes with *A station sending EMERGENCY* above.

## Settings › Backup and restore

One zip with everything the app keeps (settings and profiles, messages and history, routes, Winlink, the BBS; offline
maps are left out). It holds the passcode and passwords too, so keep it safe. **On a computer**: *Save a backup…* into a
file you pick, and with *A backup once a day while the app runs* ticked the app saves one into the folder you choose (a
cloud or NAS folder is best) and keeps the newest (*Keep the newest*, 0 = all); *Back up now* and *Open the folder*
beside it, and when the last one was made under it. **On a phone**: *Download a backup* offers the zip to save
(Downloads, a cloud drive). *Restore from a backup…* checks it, asks, and starts the app again with the backup's data;
what it replaced stays in before-restore.zip in the data folder. A computer's backup restores on a phone and back.

**Erase everything and start over** (at the bottom) erases all settings, profiles, messages and history, and the
app starts as if new: the language, the warning and the assistant. It warns what will be lost and wants a word
typed (ERASE) before it does it; save a backup first if you may want it back. The offline maps stay, and the data
it erased is kept once more in before-restore.zip in the data folder. Not on the station server (others use it).

## Disk space

What the app writes by itself has limits: terminal logs (180 days, at most 100 MB), the BBS log (rotated at 1 MB), the
recorded track (a week, at most 50,000 points), received files (refused when they would not fit), daily backups (never
without end). With under 300 MB free all of it pauses, the station goes on and the app says so – what matters for
unattended stations on an old PC or a Raspberry Pi.

## Troubleshooting

- **TNC not green**: check the port and speed, the cable, that the TNC is in KISS mode. On Windows only one program can
  have a COM port open (close e.g. HT Commander); for Bluetooth use the **outgoing** COM port, or Bluetooth LE.
- **TNC green, packets go out, but the radio never transmits**: the app hands the packet to the TNC; whether the
  radio keys up is the radio's business and the app cannot see it. On radios with a built-in TNC (Icom, Kenwood,
  Yaesu…) KISS over Bluetooth or USB usually has to be set up in the radio's own menus – its data or KISS mode, the
  band or channel it transmits on – see the radio's manual. A digipeater repeating you, or aprs.fi showing your
  packet, confirms that it went out.
- **TNC green but nothing comes in**: the radio on the right frequency (144.800 in Europe, 144.390 in North America),
  squelch open, the volume and the radio's KISS settings.
- **IS "unverified"**: a wrong passcode – leave it empty, it is worked out from your callsign.
- **An antivirus flags the installer**: the program is not signed with a certificate; it is a false alarm, the source
  code is public.
- **Something got stuck**: *About › Copy log* and send it to the author (GitHub issues).
