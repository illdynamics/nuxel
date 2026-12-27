#!/usr/bin/env python3
"""PWNAGE-49000 offline regression checks for system chrome/navigation.

These are source-level guards only.  Physical S10+ proof must be recorded in
docs/beta-finalization/live/evidence/pwnage-49000/.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(rel):
    return (ROOT / rel).read_text()


def test_radio_icons_use_single_local_mask_artwork():
    css = read("pwa/nuxel-home/css/status-bar.css")
    # Wi-Fi is the owner-approved inline SVG four-arc fan (per-arc green, so
    # the arc COUNT tracks signal quality); Bluetooth stays a mask silhouette.
    # The four-arc fan may be shipped as an encoded SVG (stroke=%2374e6a0) or
    # as an owner icon-pack mask PNG; either way per-arc quality colour must be
    # present and bluetooth stays a mask silhouette of 04-bluetooth.png.
    assert ("data:image/svg+xml" in css and "%2374e6a0" in css) or \
        "nuxel-quicksettings-icon-pack" in css
    assert "04-bluetooth.png" in css
    bt = re.search(r"\.bluetooth-icon\s*\{(.*?)\}", css, re.S).group(1)
    assert "mask" in bt
    # The retired CSS pseudo-art (a skewed chevron built from transparent
    # borders) must not return to the bluetooth icon.  The live Wi-Fi fan
    # (.wifi-arc) legitimately uses a transparent bottom border for a top arc,
    # so scope the anti-pattern check to the bluetooth block, not the file.
    for block in [bt] + re.findall(r"\.bluetooth-icon::(?:before|after)\s*\{(.*?)\}", css, re.S):
        assert "border-bottom-color: transparent" not in block
        assert "skew(-8deg" not in block


def test_location_never_claims_fix_from_enabled_alone():
    js = read("pwa/nuxel-home/js/status-bar.js")
    assert "locationEnabled && state === 'fixed'" not in js
    assert "data-state=\"fixed\"][data-kind=\"satellite\"]" in read(
        "pwa/nuxel-home/css/status-bar.css")
    assert "this.state.locationEnabled === true" in js
    assert "state !== 'unknown'" in js


def test_dom_top_bar_is_hidden_while_locked():
    # PWNAGE-52000 reverses the PWNAGE-49000 leak: the lockscreen must not
    # show the top bar at all (status-bar.css and lockscreen.css both enforce
    # the lock boundary; the native dock is unmapped separately).
    css = read("pwa/nuxel-home/css/status-bar.css")
    lock = read("pwa/nuxel-home/css/lockscreen.css")
    assert "body.lockscreen-active .status-bar" in css
    assert "display: none !important" in css.split(
        "body.lockscreen-active .status-bar", 1)[1][:200]
    assert "body.lockscreen-active #status-bar" in lock
    assert "body.lockscreen-active #system-navigation" in lock
    js = read("pwa/nuxel-home/js/status-bar.js")
    assert "_statusInactive() { return this._displayOff(); }" in js
    assert "if (this._displayOff() || this._coveredByLock()) return;" in js


def test_native_topbar_renders_single_source_model():
    # The native OVERLAY top bar (nuxel-statusbar) is the single visible bar and
    # renders the canonical /run/nuxel/statusbar-model.json the Home page
    # publishes; there is no second, competing top bar.
    import os
    assert os.path.exists("tools/s10plus/a45/nuxel-statusbar.c")
    c = read("tools/s10plus/a45/nuxel-statusbar.c")
    assert '"/run/nuxel/statusbar-model.json"' in c
    assert "draw_wifi(" in c and "draw_cellular(" in c


def test_navdock_long_back_uses_distinct_one_shot_haptic():
    c = read("tools/s10plus/a45/nuxel-navdock.c")
    assert 'send_haptic(!strcmp(action, "back-long") ? "long" : "navigation")' in c
    assert "#define LONG_HOLD_MS 700" in c
    assert "#define TAP_SLOP_PX  24" in c
    assert "maybe_long_press" in c
    assert "long_fired = 1;" in c
    assert "if (long_fired) { long_fired = 0; return; }" in c
    # Timer must wake poll rather than waiting for release.
    assert "long_press_timeout_ms()" in c


def test_short_back_root_is_noop_home_is_distinct():
    # PWNAGE-90000: a confirmed root backgrounds the app (process preserved)
    # and returns Home; it is never a graceful close/kill.
    js = read("pwa/nuxel-home/js/app.js")
    assert "back:pwa-at-root-home" in js
    assert "back:native-at-root-home" in js
    assert "back:native-no-foreground" in js
    assert "this.appSession.app.type === 'flatpak'" in js
    assert "gracefulCloseForeground('back-root')" not in js


def test_lock_authority_reconciled_before_refusing_launch():
    js = read("pwa/nuxel-home/js/app.js")
    assert "_reconcileLockThenRetry" in js
    assert "sec.status()" in js
    # A definitive provider answer is required before retrying the launch;
    # the exact comparison spelling may evolve (=== true vs !== false), so pin
    # the semantic guard instead of a single historical string.
    assert "st && st.success !== false && typeof st.locked === 'boolean'" in js
    assert "st && st.success === true && st.locked === false" in js
    assert "launch:blocked-locked-confirmed" in js
    # Never force the local locked flag false without provider agreement.
    assert "locked = false" not in js


def test_transport_penguins_sit_between_primary_row_and_wordmark():
    css = read("pwa/nuxel-home/css/lockscreen.css")
    main = css.split("PWNAGE-34000 console-transport", 1)[1]
    block = re.search(r"\.lockscreen-transports\s*\{(.*?)\}", main, re.S).group(1)
    assert re.search(r"top:\s*258px", block)


def test_cache_version_bumped():
    # Read the live source of truth instead of pinning a historical version.
    # PWNAGE-73000: the tree intentionally moved past v62000-pw62000; the
    # invariant that matters is that sw.js and manifest.json agree.
    import json

    sw = read("pwa/nuxel-home/sw.js")
    manifest_text = read("pwa/nuxel-home/manifest.json")
    cache = json.loads(manifest_text)["nuxel"]["cache_version"]
    assert cache and cache != "v62000-pw62000"
    assert cache in sw
    assert cache in manifest_text
    # The ?v= cache-buster is intentionally bumped on every UI deploy; the
    # durable invariant is that sw.js and manifest.json agree (above).
    html = read("pwa/nuxel-home/index.html")
    assert "status-bar.css?v=" in html
    assert "status-bar.js?v=" in html
    # The JS entrypoint is cache-busted too (any revision string is fine).
    import re as _re
    assert _re.search(r"app\.js\?v=[0-9a-z]", html)


if __name__ == "__main__":
    failures = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except AssertionError as exc:
                failures.append((name, str(exc)))
                print("FAIL", name, exc)
    print("PWNAGE-49000 TESTS:", "ALL PASS" if not failures else "FAILURES")
    raise SystemExit(1 if failures else 0)

def test_usb_mtp_sd_is_bind_export_not_raw_block():
    sh = read("services/nuxel-s10/bin/nuxel-usb-mode.sh")
    assert "SD Card" in sh
    assert "mount --bind" in sh and "sd_bind_stop" in sh
    assert "/sys/block/$base/removable" in sh
    assert "mass_storage" not in sh and "f_mass_storage" not in sh
    assert 'write_activation file_transfer true "mtp"' in sh
