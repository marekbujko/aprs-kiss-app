# Bluetooth review: APRS++ 1.0.9 compared with APRS & Packet

*Written 2026-12-16. Background: upstream issue #6 (macOS, Icom radio on `/dev/cu.ICOMBTID-5200`). It worked at 9600 baud and not at 19200. Later macOS would not reconnect. TX never keyed the radio.*

## How APRS++ was read

- **What it is:** APRS++ (`com.michael.aprsplus`, versionName 1.0.9, versionCode 10, min SDK 26, target SDK 35). It is a Kotlin Android app and only an APK was available. It is not open source.
- **How it was read:** the APK was unzipped in a scratch folder and `classes.dex` was disassembled with the Android SDK's `dexdump` (build-tools 36.0.0). Nothing was installed or run, and no code was copied.
- **Obfuscation:** R8 renamed the classes, so APRS++ references below read **`Class.method @offset`**. The offset is the bytecode offset in that method from `dexdump -d`; the Bluetooth code is all in package `D1`.
- **Permissions in its manifest:** `BLUETOOTH_CONNECT`, but no `BLUETOOTH_SCAN`. It only ever uses devices that are already bonded, and never scans.

| APRS++ class | Role (inferred) |
|---|---|
| `D1/H` | Classic SPP link: write, read loop, close, description |
| `D1/F` | Classic connect, which tries several socket factories in turn |
| `D1/H1`, `D1/G1` | Socket factories: secure SPP UUID, insecure SPP UUID, `createRfcommSocket(n)` by reflection |
| `D1/J1` | Diagnostic "channel scan": probes RFCOMM channels one by one |
| `D1/E` | BLE link: connect, MTU, characteristics, chunked writes, read loop |
| `D1/t` | `BluetoothGattCallback` for `D1/E` |
| `D1/B1.i` | Radio supervisor: builds the link, reconnects with backoff, handles "Bluetooth is off" |
| `D1/Q1` | One session: logs "Connected over …", runs the reader, logs the summary when the link closes |
| `D1/O0` | The same loop for APRS-IS (shown here only for its backoff) |

On our side the files are:

- [connection.py](../src/aprs_kiss_core/connection.py): the reconnect loop and the serial transport, which covers macOS `/dev/cu.*` Bluetooth ports.
- [android_bt.py](../src/aprs_kiss_core/android_bt.py): Android classic SPP.
- [ble.py](../src/aprs_kiss_core/ble.py), [ble_flet.py](../src/aprs_kiss_app/ble_flet.py) and [ble_kiss.dart](../packages/flet-ble-kiss/src/flutter/flet_ble_kiss/lib/src/ble_kiss.dart): BLE.
- [app.py:1485](../src/aprs_kiss_app/app.py:1485) `_bt_silent_check`: the "Nothing comes from the Bluetooth port" note.

## Comparison, point by point

### 1. Transports and platforms

| | APRS++ | Ours |
|---|---|---|
| Classic SPP | Android only (`D1/H`) | Android (`android_bt.py`); macOS, Linux and Windows through the OS serial port (`connection.py:76` `_open_serial`) |
| BLE, KISS service `00000001-ba2a-…` | Yes (`D1/E.<clinit>`, UUIDs `…0001/0002/0003-ba2a…`) | Yes (`ble_kiss.dart:30-32`), plus BLE UART FFE0/FFE1 and Nordic UART (`ble_kiss.dart:33-38`) |
| Benshi control service `00001100-d102-…` | Used as a whole **"radio protocol" link** (`D1/E.d @00d3`, chosen when `c=true`): frames carry a 4-byte header `FF 01 00 len` (`D1/E.b @0066-007c`) and are stripped of it on write (`D1/E.a @0009-0013`). It can then read and set the radio's channel, GPS and so on (strings in `D1/U0`, `D1/B1`). | Used only to trigger LE pairing on Apple, with one `GET_DEV_INFO` write (`ble_kiss.dart:292-307`) |
| Discovery | None: bonded devices only, BLE by MAC via `getRemoteDevice` (`D1/B1.i @00ab`) | BLE scan (`ble_kiss.dart:141`) and a short scan to find the device on Apple (`ble_kiss.dart:178`); Android classic lists bonded devices (`android_bt.py:75`) |

### 2. Classic SPP connect

| | APRS++ | Ours (Android) |
|---|---|---|
| Socket order | If the user set an RFCOMM channel: only `createRfcommSocket(channel)` by reflection (`D1/F.m @000e-0018`). Otherwise secure SPP, then insecure SPP, then `createRfcommSocket(1)` by reflection (`D1/F.m @001c-0034`, `D1/H1.a`). | Secure SPP, then insecure SPP (`android_bt.py:112`). No reflection fallback and no channel setting. |
| `cancelDiscovery()` before connecting | Not called (no reference in the dex) | Called (`android_bt.py:108`) ✔ |
| Connect timeout | None on the normal path: a blocking `connect()` on an IO thread. The channel scan uses 8 s per channel (`D1/J1.m @00b0`). | None: a blocking `connect()` in `asyncio.to_thread` (`android_bt.py:184`) |
| Error when nothing works | Throws the last exception, or "Could not connect" (`D1/F.m @006c`) | "Could not connect to NAME (ADDR): <last error>" (`android_bt.py:123`) ✔ |
| Diagnostics | "Scan channels (disconnects the radio for a minute)". It tries each RFCOMM channel with an 8 s timeout, writes a probe, reads for up to 5 s, and logs `ch N: OPEN, got X bytes` or `ch N: closed` (`D1/J1.m`; strings in `D1/U0`). It also has a "Bluetooth radio" diagnostic dump: bond state, type, UUIDs, first bytes received (`D1/U0`). | None |

### 3. BLE connect

| | APRS++ (`D1/E.d`) | Ours (`ble_kiss.dart:_connect`) |
|---|---|---|
| Connect | `connectGatt(ctx, autoConnect=false, cb, TRANSPORT_LE)` with a 20 s timeout (`@0076`, `@0089`) | `UniversalBle.connect(id, timeout: 20 s)` (`:200`) |
| Service discovery | 15 s timeout (`@00a1`) | **No timeout** (`:202`). The only bound is the 120 s Python `CONNECT_TIMEOUT` (`ble_flet.py:21`). |
| MTU | `requestMtu(247)`, waits up to 5 s, falls back to 23 if there is no answer (`@00ab-00cf`) | `requestMtu(517)` for KISS (`:254`) and 247 for NUS (`:245`), with **no timeout**; errors are swallowed |
| Service missing | "The radio has no KISS BLE service. Services: <list of UUIDs found>" (`@0100-0137`) | "The device offers no KISS over Bluetooth LE: switch KISS on…" (`:222`), without the list of services found |
| Notify or indicate | Chosen from the characteristic's properties (`0x20` → indication) and written to CCCD 2902 by hand; waits up to 5 s for `onDescriptorWrite` (`@0154-0184`) | `subscribeNotifications` (`:275`); universal_ble chooses; no timeout |
| Pairing / bonding | Nothing in the code: it relies on the user bonding in Android settings | Benshi pairing on Apple (`:292`) and pairing-error explanations (`:63-76`) ✔ (better) |
| Cleanup on failure | `close()` → `disconnect()` + `close()` (`@01a2`, `D1/E.close`) | Cancels the subscriptions and calls `disconnect` (`:277-286`) ✔ |

### 4. Writes: MTU, chunking, with or without response

| | APRS++ (`D1/E.a`) | Ours (`ble_kiss.dart:_write`, `:311-324`) |
|---|---|---|
| Chunk size | MTU − 3 (`@001f-0023`) | `max(20, MTU − 3)` (`:249`, `:258`); 20 bytes plus a 50 ms gap for a BLE UART ✔ |
| Write type | With response if the characteristic has WRITE (`0x08`), otherwise without (`@0059-0065`) | The same for KISS (`:252`) |
| Flow control | With response: blocks up to **3 s** per chunk for `onCharacteristicWrite` (`D1/D.m @0022`), but **ignores the status**. Without response: no pacing. | Awaits universal_ble's write future with **no timeout** of its own. The Python `_call` timeout is 30 s (`ble_flet.py:80`), and `KissConnection._write_lock` (`connection.py:257`) is held for that time. |
| Write refused | `writeCharacteristic()` returning false → `IOException("BLE write refused")` (`@008f`) | The universal_ble exception goes through `explain()` (`:319`) ✔ |
| Thread safety | `synchronized` (`monitor-enter`) | One `_write_lock` in Python ✔ |

### 5. Detecting a lost link

| | APRS++ | Ours |
|---|---|---|
| BLE | `onConnectionStateChange`: newState 0 → "disconnected" or "disconnected (GATT status N)" completes the "closed" signal (`D1/t.onConnectionStateChange @0014-002f`). The reader polls the receive channel with a 1 s timeout and checks that signal (`D1/E.b @0042-005a`), then throws "BLE <reason>". | `connectionChangeStream` → `lost` event with `change.error` or "Bluetooth LE link lost" (`ble_kiss.dart:268-274`) → `reader.set_exception(ConnectionResetError)` (`ble.py:202`) ✔. The GATT status code only appears if universal_ble puts it in `error`. |
| Classic | A blocking `InputStream.read` (1024 bytes) throws (`D1/G`) | A blocking read; **the exception text is thrown away** and the reason becomes "Bluetooth TNC gone" (`android_bt.py:136-138`, `:202`) |
| macOS serial (`/dev/cu.*`) | n/a | `reader.read` → EOF or `OSError` (`connection.py:198-210`). A port that opens but never delivers anything is caught only by the 30 s UI check (`app.py:1485`). |
| Keep-alives | None for KISS. In radio-protocol mode it polls the radio over its control protocol; the status shows "waiting for the radio…" until it answers (`D1/E0 @005e`). | None. KISS has no keep-alive, so silence is the only signal. |

### 6. Reconnect and backoff

| | APRS++ (`D1/B1.i`) | Ours (`connection.py:_run`, `:176-218`) |
|---|---|---|
| First retry | 5 s (`@009a`) | 2 s (`RECONNECT_MIN`, `:27`) |
| Growth and cap | ×2, capped at 60 s (`@01d6-01dc`) | ×2, capped at 60 s, but **only for kinds outside `LOCAL_KINDS`**. `serial`, which includes **macOS Bluetooth `/dev/cu.*` ports**, retries **every 3 s forever** (`:185`, `:31-32`), even though the comment at `:29-30` says Bluetooth backs off. |
| After a session ends | Delay reset to 5 s (`@017c`) | A fixed 2 s sleep and the backoff reset to 2 s (`:189`, `:218`). A link that opens and drops at once therefore cycles every 2 s with no backoff. |
| Bluetooth off | Checked before each try (`BluetoothAdapter.isEnabled`, `@00c2`); shown as status "Bluetooth is off"; checked again every 5 s and not counted as a failure (`@025c-0279`) | Android classic: "Bluetooth is off: switch it on" is an `OSError` and goes through the normal backoff (`android_bt.py:174`). BLE: the same, from `_ready()` (`ble_kiss.dart:129`). |
| Status shown | A live status chip: "Connecting…", "Connected · KISS TNC", or "Reconnecting · <last error, 40 chars> · in N s" (`@01b2`, `@01f4-022e`) | `last_error` reaches the UI as the engine status `tnc_error` (`engine.py:1053`): the tooltip, a tap on a phone, and *Settings › TNC* show it, translated. Before P2 there was no countdown to the next try. *(Corrected: the first version of this review said the error was not shown.)* |
| Retry now | — | `retry_now()` when the app comes to the foreground (`:232`) ✔ |

### 7. Edge cases

| Situation | APRS++ | Ours |
|---|---|---|
| Radio switched off or out of range (classic) | `connect()` fails after the stack's page timeout; backoff up to 60 s | Android: the same. macOS: `open()` of `/dev/cu.*` pages the radio **every 3 s** (see 6). |
| The OS drops the link | BLE: GATT status in the reason. Classic: read throws. | BLE ✔. Classic: reason lost (see 5). |
| Another app holds the port | Not handled explicitly (Android allows one RFCOMM socket per channel; `connect()` fails) | macOS/Linux: pyserial opens **without `exclusive=True`** (`connection.py:83`), so two programs can open the same `/dev/cu.*` and steal bytes from each other with no error |
| A port that opens but stays silent | Radio-protocol mode shows "waiting for the radio…"; KISS mode has nothing | `_bt_silent_check` dialog after 30 s without a byte, macOS only, once per connection (`app.py:1485-1500`) ✔ (APRS++ has nothing like it) |
| Wrong baud rate or garbage | Nothing | Nothing. `bytes_in` is counted (`connection.py:201`), but nobody checks "bytes arrive and no frame decodes". |

### 8. Logging and errors for the user

| | APRS++ | Ours |
|---|---|---|
| On connect | "Connected over Bluetooth LE (KISS, MTU 247)" or "Connected over Bluetooth Classic channel N" (`D1/Q1.m @0062`, `D1/E.c`, `D1/H.c`) | "Connected to KISS TNC" (`connection.py:192`), with no transport, port, baud or MTU. BLE also logs "Bluetooth LE TNC connected: … (MTU n)" (`ble.py:212`). |
| On close | "Radio closed the link after N s, X bytes received" or "Radio link closed by the app after …" (`D1/Q1.m @00e4-0120`) | "KISS TNC connection lost: <err>" (`connection.py:210`), with no duration or byte count |
| Failed attempts | "Radio: <message>" in the app log on every failure (`D1/B1.i @01c7-01d3`) | `debug` level only (`connection.py:183`). BLE failures are logged once each through `ble._log_error` (`ble.py:50-57`) ✔ (less noise). |
| Error wording | Short technical text ("BLE write refused", "Could not connect") | BLE pairing and hang-up explanations (`ble_kiss.dart:63-76`) and serial errors (`connection.py:85-94`) are friendlier ✔ |

## What APRS++ does better, and what we do better

**APRS++ is better at:**

- bounded timeouts at every BLE step;
- a backoff that also covers Bluetooth serial and treats "Bluetooth off" as a waiting state;
- a visible reconnect status with the last error and a countdown;
- a per-session summary (duration and bytes);
- a third classic socket fallback (`createRfcommSocket(1)`);
- a classic channel-scan diagnostic;
- listing the services found when the KISS service is missing.

**We are better at:**

- cross-platform BLE with Apple LE pairing for Benshi radios;
- BLE UART and NUS support;
- friendly pairing errors;
- macOS serial-port support at all, and the silent-port hint;
- the last error shown, translated, in the TNC status;
- de-duplicated error logging;
- `retry_now` on foreground;
- `cancelDiscovery` before an RFCOMM connect.

## Recommendations for our code, in priority order

### P1: likely to matter for issue #6 (macOS and Icom over `/dev/cu.*`)

*All six are implemented in `connection.py` and `app.py` and tested in `tests/test_link_health.py`. Two details differ from the text below:*

- *The backoff resets after a link that lasted 30 s or brought a **KISS frame**. Bytes alone don't count, because the wrong baud rate also brings bytes.*
- *The "no KISS" note is limited to serial and USB ports, the only ones with a speed to set.*

1. **Back off on macOS Bluetooth serial ports.** In `connection.py:185`, treat `mac_bluetooth_port(kind, device, sys.platform)` as non-local, so it uses the 2 → 60 s exponential backoff and not the fixed 3 s.
   - Every `open()` of `/dev/cu.ICOMBTID-…` makes macOS page the radio. Doing that every 3 s forever while the radio is off or held by a phone is a plausible cause of "macOS wouldn't reconnect to the radio at all".
   - This is also what the comment at `:29-30` already promises.
2. **Don't reset the backoff for links that drop at once.** At `connection.py:189` and `:218`, reset `delay` only when the session lasted at least about 30 s **or** delivered bytes. Otherwise keep growing it. APRS++ resets after any clean session, so this goes one better and stops a flapping link from cycling every 2 s.
3. **Log one session summary, and say what was connected.**
   - "Connected to KISS TNC (serial /dev/cu.X, 9600 Bd)", "(Bluetooth LE NAME, MTU n)" or "(Bluetooth NAME)". Keep "Connected to KISS TNC" as the prefix so existing log searches still match.
   - On loss: "KISS TNC connection lost after N s, X bytes, Y frames: <err>".
   - This answers the question every issue-#6 log raises, "did anything at all come in?", without a second round-trip to the user.
4. **Detect "bytes but no frames".** Count decoded frames next to `bytes_in`. If more than about 200 bytes arrive and no valid KISS frame decodes within 30 s, show a sibling of the `_bt_silent_check` note: "Data arrives but isn't KISS: check the baud rate and that the radio's KISS mode is on". That matches the "works at 9600, not at 19200" report directly. Neither app has this today.
5. **Open serial ports exclusively.** Pass `exclusive=True` to `open_serial_connection` (`connection.py:83`), so pyserial takes a `flock` on POSIX. Map the resulting error to "The port DEVICE is in use by another program" (covers the "another app holds the port" case). Check on Linux that this doesn't break the ModemManager or udev cases first.
6. **Bound the serial open.** Wrap `_open_serial` in `asyncio.wait_for(…, 20)` like `_open_tcp` (`:55`).
   - The open already runs in an executor (`serial_asyncio_fast/__init__.py:526`), so the UI doesn't freeze, but a stuck RFCOMM page currently stalls the whole retry loop with no message.
   - The executor thread itself can't be cancelled, so log it and move on.

### P2: robustness and diagnosis on all platforms

*All implemented. Where it differs from the text below:*

- *7 adds only the countdown, because the error was already shown.*
- *9 adds the channel-1 fallback but no RFCOMM channel setting.*
- *13 is done on the Dart side: the reason, with `errorCode` and `nativeErrorCode`, ends up in the existing "KISS TNC connection lost" line.*

7. **Show the connection state in the UI.** Add the next retry time to the TNC status, e.g. "The serial port … is not there · again in 16 s", as APRS++ does. The error itself is already shown.
8. **Android classic: keep the error text.** At `android_bt.py:136-138`, keep the Java exception's message ("Software caused connection abort", "bt socket closed, read return: -1") instead of the bare "Bluetooth TNC gone".
9. **Android classic: add a third socket fallback.** Try `createRfcommSocket(1)` by reflection after secure and insecure SPP (`android_bt.py:112`), and optionally a "RFCOMM channel" advanced setting.
   - APRS++ does both (`D1/F`, `D1/H1`). This helps radios whose SDP record is missing or wrong.
   - Reflection on a hidden API: it works on current Android, but log when it is the variant that succeeded.
10. **"Bluetooth is off" is a waiting state, not a failure.** In `_run`, recognise the off state (Android `adapter.isEnabled()`; BLE `poweredOff`), poll it about every 5 s without growing the backoff, and show it as a status. Then connect at once when Bluetooth comes back.
11. **BLE: add timeouts to every GATT step** in `ble_kiss.dart`:
    - `discoverServices` (15 s);
    - `requestMtu` (5 s, falling back to 23);
    - `subscribeNotifications` (5 s);
    - each chunk in `_write` (3–5 s).

    A stuck write then fails fast instead of holding `_write_lock` for 30 s (`ble_flet.py:80`).
12. **BLE: list the services found when the KISS service is missing** (`ble_kiss.dart:222`), as APRS++ does. That one line turns "KISS is off on the radio" and "this isn't a KISS device" into something a log can answer.
13. **BLE: put the reason for a dropped link into the log.** Pass the universal_ble disconnect error or status code through `lost`, and log it in `ble.py:on_lost` through `_log_error`, so the GATT status (8 = timeout or out of range, 19 = remote closed, 22 = local close…) reaches app.log.

### P3: nice to have

*All implemented:*

- *14 and 15 are the **Link details** dialog in Settings › TNC (`KissConnection.diagnostics`, `android_bt.device_info`, `android_bt.scan_channels`). The scan is receive-only and never opens the output stream.*
- *16 is a Troubleshooting entry in both help files.*

14. **A Bluetooth diagnostic for the "Copy diagnostics" or log path:**
    - macOS/Linux: device, baud, whether the port is open exclusively, bytes and frames since connect, seconds since the last byte.
    - Android: bond state, device type and SDP UUIDs (APRS++ shows these in `D1/U0`).
15. **Android classic channel scan** (APRS++ `D1/J1`): useful for exotic radios, but it pages the radio for a minute. Make it a manual button in a diagnostic screen, never automatic, and **receive only**. APRS++ writes a probe byte string to each channel. If we copy the idea, the probe must not be a KISS data frame, because that could key a transmitter.
16. **Explain TX not keying.** Neither app can see whether the radio actually keyed. For Icom radios, KISS over Bluetooth needs the radio's data or KISS mode set up in the radio's own menus. Add that to the help or the silent-port note rather than trying to detect it.

### Not recommended to copy

- **APRS++'s full Benshi "radio protocol" mode** (channel and GPS control over `00001100-d102-…`). It is large, and the plain KISS service covers our use.
- **Ignoring the `onCharacteristicWrite` status.** APRS++ waits for the callback but never looks at the result.
- **Logging every failed attempt at warning level.** `ble._log_error`'s once-per-message rule is better. Extend that idea to the serial path instead (see 3).

---

*Not verified on hardware. The APRS++ behaviour is read from bytecode and its constants (timeouts, UUIDs, strings) are exact, but its runtime behaviour wasn't observed. No code was changed and nothing was transmitted.*
