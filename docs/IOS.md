# APRS & Packet on an iPhone or iPad

*[Česky](IOS.cs.md) · also on the [website](https://aprs.ok1sim.cz/ios.html)*

The app is not in the App Store yet. You can try it right now, though: a computer signs it with your own
Apple ID and puts it on your phone. With a free Apple ID it runs for **7 days**, then you refresh it with one
click. It takes about 15 minutes.

**Used every day on an iPhone and an iPad** by [William McKeehan](https://github.com/mckeehan). Please tell us how it went for you in the
[issues](https://github.com/michalsiman/aprs-kiss-app/issues), especially if it does not work.

## What you need

- **An iPhone or iPad** with iOS 15 or later, and a USB cable
- **A Windows or macOS computer** (from Linux only with [xtool](#another-way-xtool-macos-linux), see below)
- **An Apple ID**: a normal free one is enough. Consider a spare Apple ID for this, since its password goes
  into a third-party app.
- **A TNC on the network or over Bluetooth LE**: iOS lets apps use no USB serial port and no classic
  Bluetooth. KISS over TCP works (Direwolf, a network TNC,
  [kiss_tcp_bridge](https://github.com/michalsiman/aprs-kiss-ha/tree/main/bridge)), and so does KISS over BLE
  (VR-N76, UV-PRO, Mobilinkd TNC4…). APRS-IS works without a TNC.

## 1. Download the app

From the [latest release](https://github.com/michalsiman/aprs-kiss-app/releases/latest), download
`aprs-kiss-…-ios-unsigned.ipa` to the computer.

## 2. Install Sideloadly

- Download [Sideloadly](https://sideloadly.io/) for Windows or macOS and install it.
- **Windows:** it also needs **iTunes** and **iCloud**. Get them **straight from Apple's website**, because
  the Microsoft Store versions do not work. Sideloadly's page links them.
- Connect the iPhone with the cable, unlock it and confirm *Trust This Computer*.

## 3. Put the app on the phone

1. Start Sideloadly and pick your iPhone at the top.
2. Drag the downloaded `.ipa` into the window (or click the IPA icon).
3. Enter your Apple ID e-mail under *Apple ID* and click **Start**. It asks for the password and maybe a
   verification code.
4. Wait for *Done*. APRS & Packet appears on the phone's home screen.

## 4. Allow the app on the phone

1. Go to **Settings › General › VPN & Device Management**, tap your Apple ID and choose **Trust**.
2. **iOS 16 and later:** switch on **Settings › Privacy & Security › Developer Mode** and restart the phone.
   The item shows up only after the first app is installed.
3. Start APRS & Packet, allow Bluetooth and location, and pick the TNC in **Settings › Connection**.

## 5. After 7 days

With a free Apple ID the app stops starting after 7 days (its data stays). Connect the phone and click
**Start** in Sideloadly again with the same file. Or switch on *automatic refresh* in Sideloadly and it does
this by itself while the computer is on and the phone is on the same Wi-Fi. A new version goes on the same
way. With a paid Apple developer account (99 USD a year) the app lasts a year.

## Another way: xtool (macOS, Linux)

[xtool](https://github.com/xtool-org/xtool) does the signing and installing from the command line, without
Sideloadly and without opening Xcode. Steps 1, 4 and 5 stay the same; instead of steps 2 and 3:

```sh
# macOS: Xcode has to be installed (and opened once) for the iOS SDK; Linux: see xtool's guide
brew install xtool-org/tap/xtool

# once: log in with your Apple ID ("Password" works with a free one)
xtool setup

# the newest stable .ipa (for a beta, pick it on the releases page)
curl -LO "$(curl -s https://api.github.com/repos/michalsiman/aprs-kiss-app/releases/latest \
  | grep -o 'https://[^"]*ios-unsigned\.ipa' | head -1)"

# the iPhone on USB, unlocked, "Trust This Computer" confirmed
xtool devices
xtool install aprs-kiss-*-ios-unsigned.ipa
```

Not tried by us yet: please check `xtool install --help` first. The `.ipa` is **unsigned** and has to be
signed with your Apple ID on the way; if `xtool install` does not do that by itself, use Sideloadly or
AltStore. If it works, tell us the exact commands in the
[issues](https://github.com/michalsiman/aprs-kiss-app/issues) and we will put them here.

### For an AI coding agent

If you let an agent (Zed, Claude Code, Cursor…) do it, give it this file's address
(`https://raw.githubusercontent.com/michalsiman/aprs-kiss-app/main/docs/IOS.md`) and say which tool to use.
Things it cannot do for you: type the Apple ID password or the verification code, confirm *Trust* on the
phone, and steps 4 and 5 there.

## When something does not work

- **Sideloadly does not see the phone:** on Windows, iTunes has to come from Apple's website, not the
  Microsoft Store. Unlock the phone, try another cable and confirm *Trust*.
- **"Maximum number of apps" or "App ID limit":** a free Apple ID can have at most 3 sideloaded apps at a
  time and 10 new App IDs a week. Delete another sideloaded app or wait a week.
- **The app closes at once:** check step 4 (Trust and Developer Mode). If that does not help, send us the iOS
  version and the phone model in the issues.
- **Without Sideloadly:** [AltStore](https://altstore.io/) works the same way. Run AltServer on a Windows or
  macOS computer, then open the `.ipa` in the AltStore app on the phone, which refreshes it over Wi-Fi.
