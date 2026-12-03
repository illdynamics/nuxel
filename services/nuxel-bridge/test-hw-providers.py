#!/usr/bin/env python3
"""Offline tests for the privileged audio/display/bluetooth hardware providers.

No real hardware, no shell-out: the test injects fixture roots and canned
amixer/systemctl results, and proves the providers report missing hardware,
discover controls from observed names only, clamp volume to the low-volume cap,
and never invent a monitor or a radio.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)
MODULE = os.path.join(SRC, "hw_providers.py")
spec = importlib.util.spec_from_file_location("hw_providers", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

FAILURES = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


def write(root, rel, text):
    path = os.path.join(root, rel.lstrip("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


def test_audio_inventory():
    root = tempfile.mkdtemp(prefix="nx-audio-")
    write(root, "proc/asound/cards",
          " 0 [beyondmadera   ]: beyond-madera - beyond-madera\n"
          "                      beyond-madera\n")
    write(root, "proc/asound/pcm",
          "00-00: RDMA0 (*) :  : playback 1\n"
          "00-12: WDMA0 (*) :  : capture 1\n")

    ap = mod.AudioProvider(root=root, card=0)
    # No amixer on the offline host: _run_amixer returns (None, err).
    ap._run_amixer = lambda *a: (None, "no amixer")
    st = ap.get_status()
    check(st["success"] is True, "audio status reports success for inventory")
    check(st["state"] == "present", "a real card in /proc/asound is present")
    check(len(st["cards"]) == 1, "one ALSA card parsed")
    check(st["cards"][0]["name"].startswith("beyond-madera"), "card name parsed from /proc/asound")
    check(st["playback_devices"][0]["id"] == "RDMA0", "playback PCM parsed")
    check(st["capture_devices"][0]["id"] == "WDMA0", "capture PCM parsed")
    check(st["volume_supported"] is False, "no volume control is invented without amixer")


def test_audio_volume_discovery_and_clamp():
    root = tempfile.mkdtemp(prefix="nx-audio-")
    write(root, "proc/asound/cards", " 0 [beyondmadera   ]: beyond-madera - beyond-madera\n")
    write(root, "proc/asound/pcm", "00-00: RDMA0 (*) :  : playback 1\n")
    ap = mod.AudioProvider(root=root, card=0, volume_cap=25)

    def fake_amixer(*args):
        # args[0] is always "sget" or "sset" now; args[1] is the control name.
        control = args[1] if len(args) > 1 else None
        if args and args[0] == "sget":
            if control == "HPOUT1 Digital":
                return ("Simple mixer control 'HPOUT1 Digital',0\n"
                        "  Capabilities: pvolume pswitch\n"
                        "  Playback channels: Front Left - Front Right\n"
                        "  Front Left: Playback 60 [60%]\n", None)
            return ("amixer: Unable to find simple control '%s',0\n" % control, None)
        if args and args[0] == "sset":
            return "", None
        return None, "unexpected"
    ap._run_amixer = fake_amixer

    st = ap.get_status()
    check(st["volume_control"] == "HPOUT1 Digital", "discovers the observed playback control")
    check(st["volume_supported"] is True, "volume is supported when a real control exists")
    check(st["volume_percent"] == 60, "current volume percent read from mixer")

    # APP-AMP-MULTIMEDIA-07: above the cap the ONE media-volume authority owns
    # the request (and asks the owner once); it can never be clamped silently to
    # a different value and reported as that value.
    ap._media_volume_authority = lambda: False
    r = ap.set_volume(100)
    check(r.get("success") is False and r.get("error_code") == "AUTHORITY_MISSING",
          "an above-cap request without the authority is refused, never silently clamped")
    ap._media_volume_authority = lambda: True
    ap._run_bounded = lambda argv, timeout=None, env=None: (
        type("P", (), {"returncode": 0,
                       "stdout": '{"volume_percent": 25, "effective_percent": 25}\n'})(), None)
    r = ap.set_volume(50)
    check(r["requested_percent"] == 25 and r["control"] == "nuxel-media-volume",
          "below-cap requests inside the capped profile go through the authority")


def test_audio_scontrols_discovers_real_madera_name():
    """The S10+ exposes HPOUT1 Digital Volume, not HPOUT1 Digital."""
    root = tempfile.mkdtemp(prefix="nx-audio-")
    write(root, "proc/asound/cards", " 0 [beyondmadera   ]: beyond-madera - beyond-madera\n")
    write(root, "proc/asound/pcm", "00-00: RDMA0 (*) :  : playback 1\n")
    ap = mod.AudioProvider(root=root, card=0, volume_cap=25)

    def fake_amixer(*args):
        if args and args[0] == "scontrols":
            return ("Simple mixer control 'FM IN',0\n"
                    "Simple mixer control 'HPOUT1 Digital Volume',0\n"
                    "Simple mixer control 'HPOUT1 EDRE Switch',0\n", None)
        if args and args[0] == "sget" and args[1] == "HPOUT1 Digital Volume":
            return ("Simple mixer control 'HPOUT1 Digital Volume',0\n"
                    "  Playback channels: Front Left - Front Right\n"
                    "  Front Left: Playback 15 [15%]\n", None)
        return (None, "not found")
    ap._run_amixer = fake_amixer
    st = ap.get_status()
    check(st["volume_control"] == "HPOUT1 Digital Volume",
          "scontrols discovery picks the real HPOUT1 Digital Volume control")
    check(st["volume_percent"] == 15, "real control volume read back")
    check(st["volume_supported"] is True, "real control marks volume supported")

def test_audio_numid_path_avoids_hanging_name_sget():
    """Name-based sget hangs ~50 s on MADERA; cget/cset numid is instantaneous."""
    root = tempfile.mkdtemp(prefix="nx-audio-")
    write(root, "proc/asound/cards", " 0 [beyondmadera   ]: beyond-madera - beyond-madera\n")
    write(root, "proc/asound/pcm", "00-00: RDMA0 (*) :  : playback 1\n")
    ap = mod.AudioProvider(root=root, card=0, volume_cap=25)
    calls = []
    state = {"raw": 29}

    def fake_amixer(*args):
        calls.append(args)
        if args and args[0] == "controls":
            return ("numid=387,iface=MIXER,name='HPOUT1 Digital Volume'\n"
                    "numid=395,iface=MIXER,name='HPOUT1 EDRE Switch'\n", None)
        if args and args[0] == "cget" and args[1] == "numid=387":
            v = state["raw"]
            return ("numid=387,iface=MIXER,name='HPOUT1 Digital Volume'\n"
                    "  ; type=INTEGER,access=rw---R--,values=2,min=0,max=191,step=0\n"
                    "  : values=%d,%d\n" % (v, v), None)
        if args and args[0] == "cset" and args[1] == "numid=387":
            state["raw"] = int(str(args[2]).split(",")[0])
            return "", None
        if args and args[0] == "sget":
            raise AssertionError("name-based sget must not be used when a numid is known")
        return (None, "unexpected")
    ap._run_amixer = fake_amixer
    st = ap.get_status()
    check(st["volume_control"] == "HPOUT1 Digital Volume", "numid discovery picks the real control")
    check(st["volume_percent"] == 15, "numid cget computes the real percentage (29/191)")
    check(st["volume_supported"] is True, "numid control marks volume supported")
    r = ap.set_volume(25)
    check(r["success"] is True, "numid cset succeeds")
    check(any(c and c[0] == "cset" and c[1] == "numid=387" for c in calls),
          "volume write uses cset numid, not the hanging name path")

def test_audio_unmute_refused():
    root = tempfile.mkdtemp(prefix="nx-audio-")
    write(root, "proc/asound/cards", " 0 [beyondmadera   ]: beyond-madera - beyond-madera\n")
    write(root, "proc/asound/pcm", "00-00: RDMA0 (*) :  : playback 1\n")
    ap = mod.AudioProvider(root=root, card=0, volume_cap=25)
    r = ap.set_muted(False)
    check(r["success"] is False, "unmute is refused rather than wedging the codec")
    check(r.get("error_code") == "UNMUTE_UNSUPPORTED", "unmute refusal is typed")


def test_audio_missing_hardware():
    root = tempfile.mkdtemp(prefix="nx-audio-")
    ap = mod.AudioProvider(root=root, card=0)
    ap._run_amixer = lambda *a: (None, "no amixer")
    st = ap.get_status()
    check(st["state"] == "unavailable", "no card -> unavailable state")
    check(st["cards"] == [], "no fabricated card")
    check(st["volume_supported"] is False, "no fabricated volume control")


def _display_fixture(pd=False, dp=False):
    root = tempfile.mkdtemp(prefix="nx-display-")
    write(root, "sys/class/typec/port0/data_role", "host [device]\n")
    write(root, "sys/class/typec/port0/power_role", "source [sink]\n")
    write(root, "sys/class/typec/port0-partner/supports_usb_power_delivery",
          "yes\n" if pd else "no\n")
    write(root, "sys/class/extcon/extcon0/name", "130b0000.displayport\n")
    write(root, "sys/class/extcon/extcon0/state", "DP=%d\n" % (1 if dp else 0))
    write(root, "sys/class/switch/secdp/state", "1\n" if dp else "0\n")
    write(root, "sys/class/switch/ch_hdmi_audio/state", "0\n")
    write(root, "sys/class/sec/ccic/state", "3\n")
    write(root, "sys/class/sec/ccic/usbpd_ids",
          "18d1:4ee7\n" if pd else "0000:0000\n")
    write(root, "sys/class/sec/ccic/usbpd_type", "200\n" if pd else "0\n")
    write(root, "sys/class/dp_sec/dex", "0\n")
    write(root, "sys/class/dp_sec/monitor_info", "BNQ,0x7f54,0x5445\n" if dp else ",0x0,0x0\n")
    write(root, "proc/asound/pcm",
          "00-22: DP Audio snd-soc-dummy-dai-22 :  : playback 1\n")
    link = os.path.join(root, "sys/class/graphics/fb1/device")
    os.makedirs(os.path.dirname(link), exist_ok=True)
    os.symlink("../../devices/platform/19050000.decon_t", link)
    write(root, "sys/class/graphics/fb1/virtual_size", "640,960\n")
    write(root, "sys/class/graphics/fb1/stride", "2560\n")
    write(root, "sys/class/graphics/fb1/bits_per_pixel", "32\n")
    write(root, "sys/class/graphics/fb1/modes", "U:640x480p-0\n")
    return root


def test_display_partner_without_pd_blocker():
    root = _display_fixture(pd=False, dp=False)
    dp = mod.DisplayProvider(root=root,
                             control_status_path=os.path.join(root, "no-status.json"))
    st = dp.get_status()
    check(st["drm_present"] is False, "no DRM entries on the S10+ path")
    check(st["state"] == "PARTNER_NO_PD", "partner without PD is named exactly")
    check(st["mirror_supported"] is False, "Mirror is not offered without the DP link")
    check(st["desktop_supported"] is False, "Desktop is not offered without a second output")
    check("USB-PD identity" in (st["blocker"] or ""),
          "blocker names the missing USB-PD identity")
    check(st["external_fb_present"] is True, "decon_t fb1 is reported")
    check(st["external_fb"]["device"] == "19050000.decon_t", "fb1 is tied to decon_t")
    check(st["display_name"] is None, "monitor_info is not trusted without a DP link")
    check(len(st["type_c_ports"]) == 1, "Type-C port evidence is reported")


def test_display_dp_ready_model():
    root = _display_fixture(pd=True, dp=True)
    control = os.path.join(root, "status.json")
    with open(control, "w") as f:
        json.dump({
            "success": True,
            "state": "DP_LINK_READY",
            "mode": "off",
            "generation": 1,
            "desktop_supported": True,
            "desktop_blocker": None,
            "outputs": {"primary": {"name": "HEADLESS-1"},
                        "external": {"name": "HEADLESS-2"},
                        "enabled_names": ["HEADLESS-1", "HEADLESS-2"]},
        }, f)
    dp = mod.DisplayProvider(root=root, control_status_path=control)
    st = dp.get_status()
    check(st["state"] == "DP_LINK_READY", "DP+fb1 is ready")
    check(st["mirror_supported"] is True, "Mirror is offered when DP+fb1 are ready")
    check(st["desktop_supported"] is True, "Desktop is offered when a second output is known")
    check(st["display_name"] == "BenQ 0x7f54", "live monitor identity is used")
    check(st["supported_modes"] and st["supported_modes"][0]["width"] == 640,
          "fbdev mode list is exposed")
    check("DP Audio" in (st["audio"] or {}).get("pcm", ""), "DP Audio PCM is reported")


def test_bluetooth_power_rfkill_and_service():
    root = tempfile.mkdtemp(prefix="nx-bt-")
    write(root, "sys/class/rfkill/rfkill0/type", "bluetooth\n")
    write(root, "sys/class/rfkill/rfkill0/soft", "1\n")

    calls = []
    real_run = mod.subprocess.run
    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        class R:
            returncode = 0
            stdout = ""
            stderr = ""
        return R()
    mod.subprocess.run = fake_run
    try:
        r = mod.bluetooth_set_power(True, root=root)
    finally:
        mod.subprocess.run = real_run

    check(r["success"] is True, "power bring-up succeeds when rfkill + systemctl work")
    with open(os.path.join(root, "sys/class/rfkill/rfkill0/soft")) as f:
        check(f.read().strip() == "0", "rfkill soft block is cleared on enable")
    check(any(c and c[0].endswith("systemctl") and c[1] == "start" for c in calls), "bluetooth.service is started")


def main():
    test_audio_inventory()
    test_audio_volume_discovery_and_clamp()
    test_audio_scontrols_discovers_real_madera_name()
    test_audio_numid_path_avoids_hanging_name_sget()
    test_audio_missing_hardware()
    test_audio_unmute_refused()
    test_display_partner_without_pd_blocker()
    test_display_dp_ready_model()
    test_bluetooth_power_rfkill_and_service()
    print("\n" + ("ALL PASS" if not FAILURES else "%d FAILURES" % len(FAILURES)))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
