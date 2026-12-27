#!/usr/bin/env python3
"""SMOOTHAGEDDON: the native top bar must not repaint a static bar.

`nuxel-statusbar` refreshes every 10 s and on every `bar_set_level()` call.  It
used to allocate a fresh wl_shm pool, paint the full bar with cairo and commit
a new shm buffer every time even when the model was identical: a per-second
class CPU + GPU upload + compositor recomposite of a static 720x72 strip.

The render path now computes a compact signature of every input the bar draws
(raw model doc, the HH:MM minute, the sysfs battery/location/wifi fallbacks,
geometry/scale) and skips the allocation/paint/commit when it matches the last
completed paint.  A failed paint leaves the signature un-committed so the next
call retries.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "tools/s10plus/a45/nuxel-statusbar.c"
fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


src = SRC.read_text()

# 1) Signature helpers and state exist, and render() consults them first.
check("render_signature exists", "static void render_signature(char *out, size_t n)" in src)
check("last render signature state exists",
      "static char last_render_sig[1024];" in src and "static int last_render_ok = 0;" in src)
render = src[src.index("static void render(void) {"):]
render_head = render[:render.index("int bw = width * scale")]
check("render() compares the signature before allocating shm",
      "render_signature(sig, sizeof sig)" in render_head
      and "strcmp(sig, last_render_sig) == 0" in render_head
      and "create_shm(" not in render_head)
check("skip path returns before create_shm", render_head.index("strcmp(") < render_head.index("create_shm(")
      if "create_shm(" in render_head else True)

# 2) Signature covers the volatile inputs the bar draws.
sig = src[src.index("static void render_signature"):src.index("static void render(void) {")]
for token in ("MODEL_FILE", "timebuf", "battery_level()", "battery_charging()",
              "location_enabled()", "wifi_up()", "wifi_link_quality()",
              "bar_level", "width", "height", "scale", "is_landscape()"):
    check("signature includes %s" % token, token in sig)

# 3) Only a completed paint marks the signature live.
body = src[src.index("static void render(void) {"):]
body = body[:body.index("static const struct zwlr_layer_surface_v1_listener layer_listener;")]
check("last_render_ok is cleared before painting and set only after the commit",
      "last_render_ok = 0;" in body and "last_render_ok = 1;" in body
      and body.index("last_render_ok = 0;") < body.index("create_shm(")
      and body.rindex("last_render_ok = 1;") > body.rindex("wl_surface_commit("))

# 4) A destroyed/recreated surface invalidates the cached signature so the new
#    surface is always painted.
hide = src[src.index("static void bar_hide(void) {"):]
hide = hide[:hide.index("static void bar_create(void)")]
check("bar_hide invalidates the cached signature", "last_render_ok = 0;" in hide
      and "last_render_sig[0] = 0;" in hide)

# 5) The signature buffer is big enough to hold the raw model doc + fields.
check("signature buffers fit the fixed model doc",
      "char model[2048]" in sig and "char sig[1024]" in render_head)

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
