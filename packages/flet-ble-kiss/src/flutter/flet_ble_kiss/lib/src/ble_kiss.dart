// A KISS TNC over Bluetooth Low Energy, for the Python side of the app (aprs_kiss_app/ble_flet.py).
//
// KISS over BLE (github.com/hessu/aprs-specs, BLE-KISS-API.md): one GATT service; the app writes KISS
// bytes to one characteristic and gets the TNC's by notifications on another, cut into pieces as the
// link allows: the Python side puts the frames back together like from a serial line.
// Used by Mobilinkd TNC3/TNC4, PicoAPRS, the CA2RXU LoRa APRS Tracker, B.B. Link, VR-N76 / UV-Pro …
//
// Also a "BLE UART" module (service FFE0, one characteristic FFE1 both ways), as in the Radtel RT-950 Pro
// with the Ferrite firmware (ferritefw.dev): the KISS bytes in writes without response of at most 20 bytes,
// paced for the module's 9600-baud UART (20 bytes, then 50 ms), the TNC's in notifications on FFE1.
//
// BTECH UV-PRO, Vero VR-N76 and other Benshi radios take KISS writes only on an encrypted (paired) link, and on
// iOS/macOS they refuse LE pairing that a KISS write starts ("Pairing Not Supported"), but accept it when it is
// started by their own control service, as the maker's app does: so on Apple platforms a harmless query
// (GET_DEV_INFO) is written there first, and the system shows its pairing prompt when the radio is not paired yet.
// The radio must be in its Bluetooth pairing mode for that first pairing; later connections need nothing.
//
// Methods: scan, connect, write, disconnect, ping. Events: "data" (base64 of the bytes received),
// "lost" (the link dropped, with the reason).

import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:universal_ble/universal_ble.dart';

const kissService = "00000001-ba2a-46c9-ae49-01b0961f68bb";
const kissWrite = "00000002-ba2a-46c9-ae49-01b0961f68bb"; // to the TNC
const kissNotify = "00000003-ba2a-46c9-ae49-01b0961f68bb"; // from the TNC
const uartService = "0000ffe0-0000-1000-8000-00805f9b34fb"; // a BLE UART module (BT513 …): Ferrite
const uartChar = "0000ffe1-0000-1000-8000-00805f9b34fb"; // both ways
// the Nordic UART service: LoRa APRS trackers (CA2RXU firmware) and other BLE serial bridges; KISS or TNC2 text
const nusService = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";
const nusWrite = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"; // to the device
const nusNotify = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"; // from the device
const uartGap = Duration(milliseconds: 50); // after each 20 bytes: the module's UART runs at 9600 baud
// a Benshi radio's own control service (UV-PRO, VR-N76, GA-5WB …): commands in, replies by indications
const benshiService = "00001100-d102-11e1-9b23-00025b00a5a5";
const benshiCommand = "00001101-d102-11e1-9b23-00025b00a5a5";
// GET_DEV_INFO (command group BASIC 2, command 4, argument 3): only asks the radio about itself
final benshiDevInfo = Uint8List.fromList([0x00, 0x02, 0x00, 0x04, 0x03]);
const pairingWait = Duration(seconds: 60); // for the user to answer the system's pairing prompt
// each GATT step has its own limit: a radio that stops answering fails fast and the app tries again
const discoverWait = Duration(seconds: 15);
const mtuWait = Duration(seconds: 5);
const subscribeWait = Duration(seconds: 10);
const writeWait = Duration(seconds: 5); // per piece; the first write of a link may start pairing: pairingWait
// Benshi radios by their advertised name, for when one hangs up before its services can be seen
final benshiNames = RegExp(r"UV-?PRO|GMRS-?PRO|UV-?50 ?PRO|VR-?N7[56]|VR-?N7500|GA-?5WB", caseSensitive: false);
// TNCs and radios by their advertised name, for those that leave their service out of the advertisement (31 bytes:
// a 128-bit UUID takes 18 of them): Mobilinkd, PicoAPRS, LoRa APRS trackers, B.B. Link, Ferrite …
final tncNames = RegExp(
    r"TNC|KISS|APRS|Mobilinkd|PicoAPRS|LoRa|B\.? ?B\.? ?Link|Ferrite|RT-?950|BTECH|Vero|Radioddity|BT513",
    caseSensitive: false);
const appleCompanyId = 0x004C; // in every Apple device's advertisement: Watch, AirPods, iPhone, Mac

const _needsPairing = {
  UniversalBleErrorCode.insufficientEncryption,
  UniversalBleErrorCode.insufficientAuthentication,
  UniversalBleErrorCode.notPaired,
  UniversalBleErrorCode.pairingFailed,
  UniversalBleErrorCode.pairingNotAllowed,
  UniversalBleErrorCode.protectionLevelNotMet,
};
const _hungUp = {
  UniversalBleErrorCode.deviceDisconnected,
  UniversalBleErrorCode.connectionTerminated,
};

/// The universal_ble error turned into one the user can act on (the Python side shows and logs it).
Exception explain(Object e, {required bool connecting, bool benshi = false}) {
  if (e is UniversalBleException) {
    if (_needsPairing.contains(e.code)) {
      return Exception("The Bluetooth LE TNC wants to be paired, and pairing did not happen: put the radio in "
          "Bluetooth pairing mode, connect again and accept the system's pairing request (${e.code.name})");
    }
    if (connecting && benshi && _hungUp.contains(e.code)) {
      return Exception("The Bluetooth LE TNC hung up while connecting: it may remember an old pairing. Forget it in "
          "the system's Bluetooth settings, put the radio in Bluetooth pairing mode, then connect again "
          "(${e.code.name})");
    }
  }
  return e is Exception ? e : Exception(e.toString());
}

/// Why the link dropped, for the log: the platform's words, the error class and the raw code (Android's GATT status,
/// Apple's CBError) – "Connection timeout (connectionTimeout, status 8)".
String lostReason(BleConnectionChange change) {
  final parts = <String>[
    if (change.errorCode != null) change.errorCode!.name,
    if (change.nativeErrorCode != null) "status ${change.nativeErrorCode}",
  ];
  final text = change.error ?? "Bluetooth LE link lost";
  return parts.isEmpty ? text : "$text (${parts.join(", ")})";
}

class BleKissService extends FletService {
  BleKissService({required super.control});

  String? _device; // the one connected
  int _chunk = 20; // bytes per write: the ATT MTU less 3
  bool _withResponse = true;
  String _service = kissService; // the one in use: KISS over BLE, or a BLE UART
  String _out = kissWrite;
  String _in = kissNotify;
  Duration? _gap; // a pause after each piece (a BLE UART), none for KISS over BLE
  bool _firstWrite = true; // the first KISS write of a link may make the system ask for pairing
  StreamSubscription<Uint8List>? _values;
  StreamSubscription<BleConnectionChange>? _connection;
  final Map<String, BleDevice> _seen = {};
  final Set<String> _benshi = {}; // devices that showed a Benshi control service in this run

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    debugPrint("BleKiss.$name");
    switch (name) {
      case "ping":
        return "ok";
      case "scan":
        return await _scan(((args?["seconds"] ?? 6) as num).toDouble());
      case "connect":
        return await _connect(args["id"] as String);
      case "write":
        await _write(base64Decode(args["data"] as String));
        return null;
      case "disconnect":
        await _disconnect();
        return null;
      default:
        throw Exception("Unknown BleKiss method: $name");
    }
  }

  Future<void> _ready() async {
    await UniversalBle.requestPermissions();
    var state = await UniversalBle.getBluetoothAvailabilityState();
    if (state == AvailabilityState.unknown || state == AvailabilityState.resetting) {
      // iOS and macOS know only a moment after the start
      state = await UniversalBle.availabilityStream
          .firstWhere((s) => s != AvailabilityState.unknown && s != AvailabilityState.resetting)
          .timeout(const Duration(seconds: 5), onTimeout: () => state);
    }
    switch (state) {
      case AvailabilityState.poweredOff:
        throw Exception("Bluetooth is off: switch it on");
      case AvailabilityState.unauthorized:
        throw Exception("Not allowed to use Bluetooth: allow it for the app in the system settings");
      case AvailabilityState.unsupported:
        throw Exception("This device has no Bluetooth LE");
      default:
        return;
    }
  }

  /// The devices around for `seconds`: those offering KISS first, then the others with a name.
  Future<List<Map<String, dynamic>>> _scan(double seconds) async {
    await _ready();
    final found = <String, BleDevice>{};
    final sub = UniversalBle.scanStream.listen((d) {
      found[d.deviceId] = d;
      _seen[d.deviceId] = d;
    });
    try {
      await UniversalBle.startScan();
      await Future.delayed(Duration(milliseconds: (seconds * 1000).round()));
    } finally {
      try {
        await UniversalBle.stopScan();
      } catch (_) {}
      await sub.cancel();
    }
    final list = found.values
        .where((d) => _offersKiss(d) || (d.name ?? "").isNotEmpty)
        .map((d) => {
              "id": d.deviceId,
              "name": d.name ?? "",
              "rssi": d.rssi,
              "kiss": _offersKiss(d),
              "likely": _likelyTnc(d), // the settings list these; the rest behind "Show all devices"
              "services": d.services, // what it advertises, for the log
            })
        .toList();
    int rank(Map<String, dynamic> d) => d["kiss"] == true ? 2 : d["likely"] == true ? 1 : 0;
    list.sort((a, b) {
      final k = rank(b) - rank(a);
      return k != 0 ? k : ((b["rssi"] as int?) ?? -999) - ((a["rssi"] as int?) ?? -999);
    });
    return list;
  }

  /// A TNC or a radio with one, by what it advertises: the KISS, UART or Benshi service, or a TNC's name. Apple's own
  /// devices never are.
  bool _likelyTnc(BleDevice d) {
    if (d.manufacturerDataList.any((m) => m.companyId == appleCompanyId)) return false;
    final name = d.name ?? "";
    return _offersKiss(d) ||
        d.services.any((s) => BleUuidParser.compareStrings(s, benshiService)) ||
        benshiNames.hasMatch(name) ||
        tncNames.hasMatch(name);
  }

  bool _offersKiss(BleDevice d) => d.services.any(
      (s) => BleUuidParser.compareStrings(s, kissService) || BleUuidParser.compareStrings(s, uartService) ||
          BleUuidParser.compareStrings(s, nusService));

  /// Finds the device by a short scan when this run has not seen it yet (iOS/macOS need this; Android connects by MAC).
  Future<void> _find(String id) async {
    if (defaultTargetPlatform == TargetPlatform.android || _seen.containsKey(id)) return;
    final done = Completer<void>();
    final sub = UniversalBle.scanStream.listen((d) {
      _seen[d.deviceId] = d;
      if (d.deviceId == id && !done.isCompleted) done.complete();
    });
    try {
      await UniversalBle.startScan();
      await done.future.timeout(const Duration(seconds: 10), onTimeout: () {});
    } finally {
      try {
        await UniversalBle.stopScan();
      } catch (_) {}
      await sub.cancel();
    }
  }

  Future<Map<String, dynamic>> _connect(String id) async {
    await _disconnect();
    await _ready();
    await _find(id);
    await UniversalBle.connect(id, timeout: const Duration(seconds: 20));
    try {
      final services = await UniversalBle.discoverServices(id, timeout: discoverWait);
      // KISS over BLE first; else a BLE UART module (Ferrite on the RT-950 Pro)
      BleService? service;
      for (final s in services) {
        if (BleUuidParser.compareStrings(s.uuid, kissService)) service = s;
      }
      var nus = false;
      if (service == null) {
        for (final s in services) {
          if (BleUuidParser.compareStrings(s.uuid, nusService)) service = s;
        }
        nus = service != null;
      }
      final uart = service == null;
      if (uart) {
        for (final s in services) {
          if (BleUuidParser.compareStrings(s.uuid, uartService)) service = s;
        }
      }
      if (service == null) {
        // which services it has tells "KISS is off on the radio" from "not a KISS device" in a log
        final found = services.map((s) => s.uuid).join(", ");
        throw Exception("The device offers no KISS over Bluetooth LE: switch KISS on in its Bluetooth settings "
            "(services: ${found.isEmpty ? "none" : found})");
      }
      _service = nus ? nusService : uart ? uartService : kissService;
      _out = nus ? nusWrite : uart ? uartChar : kissWrite;
      _in = nus ? nusNotify : uart ? uartChar : kissNotify;
      BleCharacteristic? out;
      BleCharacteristic? inp;
      for (final c in service.characteristics) {
        if (BleUuidParser.compareStrings(c.uuid, _out)) out = c;
        if (BleUuidParser.compareStrings(c.uuid, _in)) inp = c;
      }
      if (out == null || inp == null) {
        throw Exception("The device's KISS service is incomplete");
      }
      var mtu = 23;
      if (uart) {
        // writes without response, 20 bytes each, paced: the module passes them on at 9600 baud
        _withResponse = !out.properties.contains(CharacteristicProperty.writeWithoutResponse);
        _chunk = 20;
        _gap = uartGap;
      } else if (nus) {
        _withResponse = !out.properties.contains(CharacteristicProperty.writeWithoutResponse);
        try {
          mtu = await UniversalBle.requestMtu(id, 247, timeout: mtuWait);
        } catch (e) {
          debugPrint("BleKiss: MTU $e");
        }
        _chunk = max(20, mtu - 3);
        _gap = null;
      } else {
        _withResponse = out.properties.contains(CharacteristicProperty.write);
        try {
          mtu = await UniversalBle.requestMtu(id, 517, timeout: mtuWait);
        } catch (e) {
          debugPrint("BleKiss: MTU $e");
        }
        _chunk = max(20, mtu - 3);
        _gap = null;
      }
      await _pairBenshi(id, services);
      _device = id;
      _values = UniversalBle.characteristicValueStream(id, _in).listen((value) {
        if (_device == id && value.isNotEmpty) {
          control.triggerEvent("data", base64Encode(value));
        }
      });
      _connection = UniversalBle.connectionChangeStream(id).listen((change) {
        if (!change.isConnected && _device == id) {
          _device = null;
          _values?.cancel();
          control.triggerEvent("lost", lostReason(change));
        }
      });
      await UniversalBle.subscribeNotifications(id, _service, _in, timeout: subscribeWait);
      _firstWrite = true;
      return {"mtu": mtu, "name": _seen[id]?.name ?? "", "uart": uart};
    } catch (e) {
      _device = null;
      await _values?.cancel();
      await _connection?.cancel();
      _values = null;
      _connection = null;
      try {
        await UniversalBle.disconnect(id);
      } catch (_) {}
      throw explain(e, connecting: true, benshi: _isBenshi(id));
    }
  }

  /// On iOS/macOS, a Benshi radio pairs when its control service asks for it (see the top of this file): writing a
  /// harmless query there makes the system pair (and show its prompt) if the link is not encrypted yet.
  Future<void> _pairBenshi(String id, List<BleService> services) async {
    final benshi = services.where((s) => BleUuidParser.compareStrings(s.uuid, benshiService)).firstOrNull;
    if (benshi == null || !benshi.characteristics.any((c) => BleUuidParser.compareStrings(c.uuid, benshiCommand))) {
      return;
    }
    _benshi.add(id);
    if (defaultTargetPlatform != TargetPlatform.iOS && defaultTargetPlatform != TargetPlatform.macOS) return;
    try {
      await UniversalBle.write(id, benshiService, benshiCommand, benshiDevInfo, withoutResponse: false)
          .timeout(pairingWait);
      debugPrint("BleKiss: Benshi radio paired (or was already)");
    } catch (e) {
      // not fatal here: the KISS writes tell, with an error the user can act on
      debugPrint("BleKiss: Benshi pairing query: $e");
    }
  }

  bool _isBenshi(String id) => _benshi.contains(id) || benshiNames.hasMatch(_seen[id]?.name ?? "");

  Future<void> _write(Uint8List data) async {
    final id = _device;
    if (id == null) throw Exception("Bluetooth LE TNC not connected");
    for (var i = 0; i < data.length; i += _chunk) {
      final part = data.sublist(i, min(i + _chunk, data.length));
      final wait = _firstWrite ? pairingWait : writeWait;
      try {
        await UniversalBle.write(id, _service, _out, part, withoutResponse: !_withResponse, timeout: wait)
            .timeout(wait + const Duration(seconds: 1));
      } on TimeoutException {
        throw Exception("The Bluetooth LE TNC did not take a write within ${wait.inSeconds} s");
      } catch (e) {
        throw explain(e, connecting: false);
      }
      _firstWrite = false;
      final gap = _gap;
      if (gap != null && i + _chunk < data.length) await Future.delayed(gap);
    }
  }

  Future<void> _disconnect() async {
    final id = _device;
    _device = null;
    await _values?.cancel();
    await _connection?.cancel();
    _values = null;
    _connection = null;
    if (id == null) return;
    try {
      await UniversalBle.unsubscribe(id, _service, _in);
    } catch (_) {}
    try {
      await UniversalBle.disconnect(id);
    } catch (_) {}
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    _disconnect();
    super.dispose();
  }
}
