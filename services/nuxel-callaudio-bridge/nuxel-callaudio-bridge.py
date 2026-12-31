#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nuxel-callaudio-bridge — expose org.mobian_project.CallAudio for GNOME Calls.

GNOME Calls' in-call mute/speaker controls go through callaudiod, which owns
org.mobian_project.CallAudio.  The stock callaudiod crashes here ("No suitable
card found") because PipeWire exposes only a raw ALSA sink (hw:0,1), not a
mobile-audio card profile.  radiod is the SOLE owner of the call audio route and
mic mute, and already exposes the exact verbs needed:

  nl.nuxel.Radio1Control.SetAudioRoute("speaker"|"earpiece")
  nl.nuxel.Radio1Control.SetMute(true|false)

This small, truthful relay owns org.mobian_project.CallAudio on the SESSION bus
(uid 1000, where the Flatpak GNOME Calls talks) and translates each callaudio
verb into the corresponding radiod control verb on the SYSTEM bus.  It never
opens the modem, never touches pulse/card profiles, and never duplicates routing
— radiod remains the single audio owner.

Runs as the nuxel session user via a systemd user unit (nuxel-wayland.target).
"""

import os
import sys
import signal

import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib

BUS_NAME = "org.mobian_project.CallAudio"
OBJ_PATH = "/org/mobian/project/CallAudio"
IFACE = "org.mobian_project.CallAudio"

SYSTEM_BUS_DEST = "nl.nuxel.Radio1Control"
SYSTEM_BUS_PATH = "/nl/nuxel/Radio1Control"
SYSTEM_BUS_IFACE = "nl.nuxel.Radio1"


class CallAudioService(dbus.service.Object):
    def __init__(self, bus):
        self._mode = 1        # voice call mode (GNOME Calls is in-call)
        self._speaker = False  # handset-first policy; refreshed from radiod when active
        self._mic = True      # unmuted by default
        self._sysb = dbus.SystemBus()
        super().__init__(bus, OBJ_PATH)

    def _radio(self, method, signature, *args):
        """Call a nl.nuxel.Radio1Control verb on the system bus; True/False."""
        try:
            obj = self._sysb.get_object(SYSTEM_BUS_DEST, SYSTEM_BUS_PATH)
            iface = dbus.Interface(obj, SYSTEM_BUS_IFACE)
            fn = getattr(iface, method)
            ok = fn(*args)
            return bool(ok)
        except Exception as e:  # noqa: BLE001
            print("nuxel-callaudio-bridge: %s failed: %s" % (method, e), file=sys.stderr)
            return False

    def _refresh_speaker(self):
        """Use the shared read-only provider, not a second routing owner."""
        self._speaker = False
        try:
            obj = self._sysb.get_object("nl.nuxel.Radio1Bridge", "/nl/nuxel/Radio1")
            status = dbus.Interface(obj, SYSTEM_BUS_IFACE).GetVoiceStatus(timeout=2)
            if (str(status.get("calls", "")) == "active" and
                    str(status.get("audio_route_verified", "")) == "true"):
                route = str(status.get("audio_route", ""))
                if route in ("earpiece", "speaker"):
                    self._speaker = route == "speaker"
                    return route
        except dbus.DBusException:
            pass  # Do not advertise a stale speaker selection.

    @dbus.service.method(IFACE, in_signature="u", out_signature="b")
    def SelectMode(self, mode):
        # 0 = default, 1 = voice call mode. radiod owns the real call mode;
        # we only track it truthfully and never reset the modem.
        if int(mode) not in (0, 1):
            return False
        self._mode = int(mode)
        self._refresh_speaker()
        self.PropertiesChanged(IFACE, {"AudioMode": dbus.UInt32(self._mode),
                                      "SpeakerState": dbus.UInt32(int(self._speaker))}, [])
        return True

    @dbus.service.method(IFACE, in_signature="b", out_signature="b")
    def EnableSpeaker(self, enable):
        route = "speaker" if enable else "earpiece"
        ok = self._radio("SetAudioRoute", "s", route)
        if ok:
            ok = self._refresh_speaker() == route
            self.PropertiesChanged(IFACE, {"SpeakerState": dbus.UInt32(int(self._speaker))}, [])
        return ok

    @dbus.service.method(IFACE, in_signature="b", out_signature="b")
    def MuteMic(self, mute):
        ok = self._radio("SetMute", "b", bool(mute))
        if ok:
            self._mic = not bool(mute)
        return ok

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="ss", out_signature="v")
    def Get(self, iface, prop):
        if iface == IFACE:
            if prop == "AudioMode":
                return dbus.UInt32(self._mode)
            if prop == "SpeakerState":
                self._refresh_speaker()
                return dbus.UInt32(1 if self._speaker else 0)
            if prop == "MicState":
                return dbus.UInt32(1 if self._mic else 0)
        raise dbus.exceptions.DBusException(
            "org.freedesktop.DBus.Error.UnknownProperty: unknown CallAudio property: %s" % prop)

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="s", out_signature="a{sv}")
    def GetAll(self, iface):
        if iface == IFACE:
            self._refresh_speaker()
            return {
                "AudioMode": dbus.UInt32(self._mode),
                "SpeakerState": dbus.UInt32(1 if self._speaker else 0),
                "MicState": dbus.UInt32(1 if self._mic else 0),
            }
        return {}

    @dbus.service.signal(dbus.PROPERTIES_IFACE, signature="sa{sv}as")
    def PropertiesChanged(self, iface, changed, invalidated):
        pass


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    session = dbus.SessionBus()
    name = dbus.service.BusName(BUS_NAME, session, do_not_queue=True)
    CallAudioService(session)
    loop = GLib.MainLoop()
    signal.signal(signal.SIGTERM, lambda *_: loop.quit())
    signal.signal(signal.SIGINT, lambda *_: loop.quit())
    loop.run()


if __name__ == "__main__":
    main()
