"""A notification on Android (through pyjnius): a tap opens the app.

Used when the app runs in the background and has something to ask (you seem to be driving: switch the
tracker on?). Android 13 and newer want the "notifications" permission, asked for while the app is on
screen. Anywhere else this does nothing.
"""

from __future__ import annotations

import logging
import os

_LOGGER = logging.getLogger(__name__)

CHANNEL = "aprs_kiss_ask"
NOTIFICATION_ID = 4242
PERMISSION = "android.permission.POST_NOTIFICATIONS"
SMALL_ICON = "ic_stat_aprs"  # src/android_res/drawable: white on clear, as the status bar wants it
GEOLOCATOR_NOTIFICATION_ID = 75415  # geolocator_android's foreground service ("Running: …")


def _activity():
    import jnius  # noqa: PLC0415 - only on Android

    host = os.getenv("MAIN_ACTIVITY_HOST_CLASS_NAME")
    if not host:
        raise OSError("no Android activity")
    return jnius, jnius.autoclass(host).mActivity


def _sdk() -> int:
    import jnius  # noqa: PLC0415

    return jnius.autoclass("android.os.Build$VERSION").SDK_INT


def ask_permission() -> None:
    """Android 13+: ask for notifications once (the app must be on screen)."""
    try:
        jnius, activity = _activity()
        if _sdk() < 33:
            return
        granted = jnius.autoclass("android.content.pm.PackageManager").PERMISSION_GRANTED
        if activity.checkSelfPermission(PERMISSION) != granted:
            activity.requestPermissions([PERMISSION], 4243)
    except Exception as err:  # noqa: BLE001 - not Android, or no permission dialog: no notification then
        _LOGGER.debug("Notification permission: %s", err)


def _small_icon(activity) -> int:
    """Our monochrome icon; the app icon (a white square in the status bar) only when it is missing."""
    found = activity.getResources().getIdentifier(SMALL_ICON, "drawable", activity.getPackageName())
    return found or activity.getApplicationInfo().icon


def restyle_service_notification() -> bool:
    """Give the background service's notification our icon: geolocator_android always shows the app's
    launcher icon there, which Android draws as a white square. The notification is posted again with
    the same id, everything else kept (Android 7+). True once done."""
    try:
        jnius, activity = _activity()
        if _sdk() < 24:
            return True
        manager = activity.getSystemService(jnius.autoclass("android.content.Context").NOTIFICATION_SERVICE)
        icon = _small_icon(activity)
        for active in manager.getActiveNotifications():
            if active.getId() != GEOLOCATOR_NOTIFICATION_ID:
                continue
            notification = active.getNotification()
            try:
                if notification.getSmallIcon().getResId() == icon:
                    return True  # already ours
            except Exception:  # noqa: BLE001 - getResId is Android 9+: post it again anyway
                pass
            Builder = jnius.autoclass("android.app.Notification$Builder")
            builder = Builder.recoverBuilder(activity, notification)
            builder.setSmallIcon(icon)
            manager.notify(GEOLOCATOR_NOTIFICATION_ID, builder.build())
            return True
    except Exception as err:  # noqa: BLE001 - not Android: nothing to do
        _LOGGER.debug("Service notification icon: %s", err)
        return True
    return False  # not posted yet


def finish_app() -> None:
    """Quit: the app's screen closed and taken out of the recent apps, before the process ends (ended with the
    screen still up, Android starts the app again). Anywhere else this does nothing."""
    try:
        _jnius, activity = _activity()
        activity.finishAndRemoveTask()
    except Exception as err:  # noqa: BLE001 - not Android: the process ends anyway
        _LOGGER.debug("Finishing the activity: %s", err)


MESSAGES_CHANNEL = "aprs_kiss_messages"  # a message or a chat line came in (the app beeps itself: silent channel)
MESSAGE_ID = 4250
CHAT_ID = 4251
OTA_MSG_ID = 4252  # the APRS OTA bot answered (a chaser on our op, a QSL, an award…)
WATCH_CHANNEL = "aprs_kiss_watch"  # a highlighted station came on the air, near, or is heard directly
WATCH_ID = 4260
OTA_CHANNEL = "aprs_kiss_ota"  # APRS OTA: a new op on the air
OTA_ID = 4300  # + a number per station (OTA_IDS of them)
OTA_IDS = 500


def notify(title: str, text: str, channel_name: str, channel: str = CHANNEL, nid: int = NOTIFICATION_ID,
           silent: bool = False, sub: str | None = None, number: int = 0, timeout_ms: int = 0) -> bool:
    """Show a notification that opens the app when tapped; False when it could not.
    `sub`: a short line in the header (e.g. how many unread), `number`: the count on the app's icon."""
    try:
        jnius, activity = _activity()
        Context = jnius.autoclass("android.content.Context")
        manager = activity.getSystemService(Context.NOTIFICATION_SERVICE)
        sdk = _sdk()
        if sdk >= 26:
            NotificationChannel = jnius.autoclass("android.app.NotificationChannel")
            NotificationManager = jnius.autoclass("android.app.NotificationManager")
            ch = NotificationChannel(channel, channel_name, NotificationManager.IMPORTANCE_HIGH)
            if silent:
                ch.setSound(None, None)  # the app plays its own beep (Settings → sounds)
            manager.createNotificationChannel(ch)
            builder = jnius.autoclass("android.app.Notification$Builder")(activity, channel)
        else:
            builder = jnius.autoclass("android.app.Notification$Builder")(activity)
        PendingIntent = jnius.autoclass("android.app.PendingIntent")
        intent = activity.getPackageManager().getLaunchIntentForPackage(activity.getPackageName())
        flags = PendingIntent.FLAG_UPDATE_CURRENT | (PendingIntent.FLAG_IMMUTABLE if sdk >= 23 else 0)
        pending = PendingIntent.getActivity(activity, 0, intent, flags)
        builder.setSmallIcon(_small_icon(activity))
        builder.setContentTitle(title)
        builder.setContentText(text)
        style = jnius.autoclass("android.app.Notification$BigTextStyle")()
        style.bigText(text)
        builder.setStyle(style)  # a long message whole when pulled down
        if sub:
            builder.setSubText(sub)
        if number:
            builder.setNumber(number)
        builder.setAutoCancel(True)
        if timeout_ms and sdk >= 26:  # gone by itself when it no longer holds (an op off the air), app or not
            builder.setTimeoutAfter(int(timeout_ms))
        builder.setContentIntent(pending)
        manager.notify(nid, builder.build())
        return True
    except Exception as err:  # noqa: BLE001 - not Android or not allowed
        _LOGGER.info("Notification not shown: %s", err)
        return False


def cancel(nid: int = NOTIFICATION_ID) -> None:
    try:
        jnius, activity = _activity()
        manager = activity.getSystemService(jnius.autoclass("android.content.Context").NOTIFICATION_SERVICE)
        manager.cancel(nid)
    except Exception:  # noqa: BLE001
        pass


_multicast_lock = None


def multicast(on: bool) -> bool:
    """Android drops multicast packets unless an app holds a Wi-Fi multicast lock: held while TAK users are
    heard on the network (WinTAK, ATAK on other phones). False when it could not be taken."""
    global _multicast_lock
    try:
        jnius, activity = _activity()
        if on and _multicast_lock is None:
            Context = jnius.autoclass("android.content.Context")
            wifi = activity.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
            lock = wifi.createMulticastLock("aprs_kiss_tak")
            lock.setReferenceCounted(False)
            lock.acquire()
            _multicast_lock = lock
        elif not on and _multicast_lock is not None:
            _multicast_lock.release()
            _multicast_lock = None
        return True
    except Exception:  # noqa: BLE001 - not on Android, or no Wi-Fi service
        return False
