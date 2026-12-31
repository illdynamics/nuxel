#!/usr/bin/env python3
"""SMOOTHAGEDDON: the native top bar must not repaint a static bar.

`nuxel-statusbar` refreshes every 10 s and on every `bar_set_level()` call.  It
used to allocate a fresh wl_shm pool, paint the full bar with cairo and commit
a new shm buffer every time even when the model was identical.

The render path computes a 4096-byte signature of every input the bar draws
(raw canonical model document, HH:MM minute, sysfs fallbacks, geometry, scale
and bar level) and skips the allocation/paint/commit when it matches the last
*completed* paint.  A failed paint leaves the signature un-committed so the
next call retries, and every new surface (hide/show, configure/recreate,
compositor layer-close recovery, output scale/mode change) invalidates it.

This test combines source-contract assertions with a host-compiled harness
that includes the real production C file and calls its real `render_signature`
and `invalidate_render_cache` helpers against a fixture model document.
"""
from pathlib import Path
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "tools/s10plus/a45/nuxel-statusbar.c"
PROTO_XML = ROOT / "tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml"
XDG_XML = ROOT / "tools/s10plus/a45/xdg-shell.xml"
fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


def c_string(path: Path) -> str:
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


src = SRC.read_text()

# 1) Signature helpers and state exist, and render() consults them first.
check("render_signature exists", "static void render_signature(char *out, size_t n)" in src)
check("last render signature state exists",
      "static char last_render_sig[4096];" in src and "static int last_render_ok = 0;" in src)
check("cache invalidation helper exists",
      "static void invalidate_render_cache(void)" in src)
render = src[src.index("static void render(void) {"):]
render_head = render[:render.index("int bw = width * scale")]
check("render() compares the signature before allocating shm",
      "render_signature(sig, sizeof sig)" in render_head
      and "strcmp(sig, last_render_sig) == 0" in render_head
      and "create_shm(" not in render_head)
check("skip path returns before create_shm", render_head.index("strcmp(") < render_head.index("create_shm(")
      if "create_shm(" in render_head else True)

# 2) Signature covers every state and fallback input the bar draws.
sig = src[src.index("static void render_signature"):src.index("static void render(void) {")]
for token in ("MODEL_FILE", "timebuf", "battery_level()", "battery_charging()",
              "location_enabled()", "wifi_up()", "fallback_wq =", "wifi_link_quality()",
              "bar_level", "width", "height", "scale", "is_landscape()"):
    check("signature includes %s" % token, token in sig)
check("expensive iw fallback is skipped when the model supplies wifi_quality",
      "model_get(\"wifi_quality\"" in sig and "? -1 : wifi_link_quality()" in sig)

# Every model_get key used by render() is covered by the raw model capture.
# There is no runtime theme file in the product: palette/fonts are compiled-in
# constants, while any model-delivered theme/state field is in the raw model.
render_body = render[:render.index("static const struct zwlr_layer_surface_v1_listener layer_listener;")]
model_keys = set()
for chunk in render_body.split("model_get(\"")[1:]:
    model_keys.add(chunk.split('"', 1)[0])
check("model parser covers the expected top-bar state keys",
      {"time", "battery", "charging", "wifi_on", "location", "wifi",
       "wifi_quality", "mobile", "signal", "bluetooth", "bluetooth_state",
       "sound", "usb", "hotspot", "usb_tether", "bt_tether",
       "notifications"}.issubset(model_keys),
      sorted(model_keys))
check("signature carries the complete raw model document (not key-filtered)",
      "char model[2048]" in sig and "model=%s" in sig)
check("no separate runtime theme input exists outside model/compiled palette",
      "model_get(\"theme\"" not in render_body and "theme" not in model_keys)

# 3) Only a completed paint marks the signature live.
body = render_body
check("last_render_ok is cleared before painting and set only after the commit",
      "last_render_ok = 0;" in body and "last_render_ok = 1;" in body
      and body.index("last_render_ok = 0;") < body.index("create_shm(")
      and body.rindex("last_render_ok = 1;") > body.rindex("wl_surface_commit("))

# 4) Every surface lifecycle/recovery path invalidates the cache.
hide = src[src.index("static void bar_hide(void) {"):]
hide = hide[:hide.index("static void bar_create(void)")]
check("bar_hide invalidates before its early-return guard",
      hide.index("invalidate_render_cache();") < hide.index("if (!layer_surface) return;"))
create = src[src.index("static void bar_create(void) {"):]
create = create[:create.index("static void bar_show(void)")]
check("bar_create invalidates a newly-created layer surface",
      "invalidate_render_cache();" in create and
      create.index("invalidate_render_cache();") > create.index("zwlr_layer_shell_v1_get_layer_surface"))
closed = src[src.index("static void layer_closed(void *d"):]
closed = closed[:closed.index("static const struct zwlr_layer_surface_v1_listener layer_listener = {")]
check("layer_closed recovery invalidates the cached signature",
      "invalidate_render_cache();" in closed)
mode = src[src.index("static void output_mode(void *d"):]
mode = mode[:mode.index("static const struct wl_output_listener output_listener = {")]
check("output resize/scale callbacks trigger a signature-checked render",
      "out_w = w; out_h = h; render();" in mode
      and "scale = s; render();" in mode)

# 5) The signature buffers fit prefix + the full fixed model document.
check("signature buffers fit the full fixed model doc",
      "char model[2048]" in sig and "char sig[4096]" in render_head
      and "static char last_render_sig[4096];" in src)

# 6) Real-path harness: compile the production C helper and mutate fixture state.
with tempfile.TemporaryDirectory(prefix="smooth-statusbar-") as tmp:
    td = Path(tmp)
    model = td / "statusbar-model.json"
    lock = td / "lock-state.json"
    loc = td / "location-policy.json"
    log = td / "statusbar.log"
    state = td / "statusbar.state"
    header = td / "wlr-layer-shell-unstable-v1-client-protocol.h"
    proto = td / "wlr-layer-shell-unstable-v1-protocol.c"
    xdg_header = td / "xdg-shell-client-protocol.h"
    xdg_proto = td / "xdg-shell-protocol.c"
    scanner = shutil.which("wayland-scanner")
    generators = []
    if scanner:
        generators = [
            [scanner, "client-header", str(PROTO_XML), str(header)],
            [scanner, "private-code", str(PROTO_XML), str(proto)],
            [scanner, "client-header", str(XDG_XML), str(xdg_header)],
            [scanner, "private-code", str(XDG_XML), str(xdg_proto)],
        ]
    gen_results = [subprocess.run(cmd, capture_output=True, text=True) for cmd in generators]
    gen_ok = bool(gen_results) and all(r.returncode == 0 for r in gen_results)
    check("Wayland layer-shell + xdg-shell protocols generated for harness",
          gen_ok,
          "wayland-scanner not installed (Ubuntu package: libwayland-bin)" if not scanner
          else "".join(r.stderr for r in gen_results))

    harness = td / "statusbar_signature_harness.c"
    harness.write_text(f'''
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define main nuxel_statusbar_program_main
#define MODEL_FILE {c_string(model)}
#define LOCK_STATE {c_string(lock)}
#define LOCATION_POLICY {c_string(loc)}
#define LOG_FILE {c_string(log)}
#define STATE_FILE {c_string(state)}
#define CMD_FIFO {c_string(td / "statusbar.cmd")}
#define FG_STATE {c_string(td / "foreground.state")}
#define HOST_FIFO {c_string(td / "host.cmd")}
#include "{SRC}"
#undef main

static void put_model(const char *s) {{
  FILE *f = fopen(MODEL_FILE, "w");
  assert(f != NULL);
  fputs(s, f);
  fclose(f);
}}

static void expect_diff(const char *label, const char *a, const char *b) {{
  if (strcmp(a, b) == 0) {{
    fprintf(stderr, "signature did not change for %s\\n", label);
    assert(0);
  }}
}}

int main(void) {{
  char a[4096], b[4096];
  bar_level = 1; width = 360; height = 36; scale = 2; out_w = 720; out_h = 1520;
  put_model("{{\\"time\\":\\"12:34\\",\\"battery\\":50,\\"charging\\":false,"
            "\\"wifi_on\\":true,\\"location\\":true,\\"wifi\\":\\"connected\\","
            "\\"wifi_quality\\":80,\\"mobile\\":\\"home\\",\\"signal\\":70,"
            "\\"bluetooth\\":true,\\"bluetooth_state\\":\\"on\\","
            "\\"sound\\":\\"normal\\",\\"usb\\":\\"none\\",\\"theme\\":\\"dark\\"}}");
  render_signature(a, sizeof a);
  render_signature(b, sizeof b);
  assert(strcmp(a, b) == 0);

  /* Model-delivered theme/state changes must invalidate the skip cache. */
  put_model("{{\\"time\\":\\"12:34\\",\\"battery\\":50,\\"charging\\":false,"
            "\\"wifi_on\\":true,\\"location\\":true,\\"wifi\\":\\"connected\\","
            "\\"wifi_quality\\":80,\\"mobile\\":\\"home\\",\\"signal\\":70,"
            "\\"bluetooth\\":true,\\"bluetooth_state\\":\\"on\\","
            "\\"sound\\":\\"normal\\",\\"usb\\":\\"none\\",\\"theme\\":\\"light\\"}}");
  render_signature(b, sizeof b);
  expect_diff("model theme", a, b);

  /* A field after byte 1024 of the model document must still be seen. */
  char long_model[2048];
  size_t n = (size_t)snprintf(long_model, sizeof long_model,
      "{{\\"time\\":\\"12:34\\",\\"wifi_quality\\":80,\\"pad\\":\\"");
  while (n < 1500 && n + 2 < sizeof long_model) long_model[n++] = 'A';
  snprintf(long_model + n, sizeof(long_model) - n, "\\",\\"theme\\":\\"dark\\"}}");
  put_model(long_model);
  render_signature(a, sizeof a);
  char *theme = strstr(long_model, "dark");
  assert(theme != NULL);
  memcpy(theme, "ligh", 4);
  put_model(long_model);
  render_signature(b, sizeof b);
  expect_diff("model field beyond 1024 bytes", a, b);

  /* Geometry, scale, orientation and bar-level changes are all draw inputs. */
  put_model("{{\\"time\\":\\"12:34\\",\\"wifi_quality\\":80}}");
  render_signature(a, sizeof a);
  width += 1; render_signature(b, sizeof b); expect_diff("width resize", a, b); width -= 1;
  height += 1; render_signature(b, sizeof b); expect_diff("height resize", a, b); height -= 1;
  scale = 3; render_signature(b, sizeof b); expect_diff("scale", a, b); scale = 2;
  out_w = 1520; out_h = 720; render_signature(b, sizeof b); expect_diff("landscape", a, b);
  out_w = 720; out_h = 1520;
  bar_level = 2; render_signature(b, sizeof b); expect_diff("bar level", a, b); bar_level = 1;

  /* Recovery invalidation clears both the completed flag and cached bytes. */
  last_render_ok = 1;
  strncpy(last_render_sig, a, sizeof last_render_sig - 1);
  last_render_sig[sizeof last_render_sig - 1] = 0;
  invalidate_render_cache();
  assert(last_render_ok == 0 && last_render_sig[0] == 0);
  return 0;
}}
''')
    pkg_config = shutil.which("pkg-config")
    cflags_r = (subprocess.run(
        [pkg_config, "--cflags", "wayland-client", "cairo", "pangocairo", "pango"],
        capture_output=True, text=True) if pkg_config else None)
    libs_r = (subprocess.run(
        [pkg_config, "--libs", "wayland-client", "cairo", "pangocairo", "pango"],
        capture_output=True, text=True) if pkg_config else None)
    deps_ok = bool(pkg_config and cflags_r and libs_r
                   and cflags_r.returncode == 0 and libs_r.returncode == 0)
    check("Wayland/Cairo/Pango development dependencies available for harness",
          deps_ok,
          "pkg-config not installed" if not pkg_config else
          ((cflags_r.stderr if cflags_r else "") + (libs_r.stderr if libs_r else ""))[-1200:])
    if gen_ok and deps_ok:
        cflags, libs = cflags_r.stdout, libs_r.stdout
        def build_and_run(label, extra_flags=(), env=None):
            exe = td / ("statusbar_signature_harness" + ("_san" if extra_flags else ""))
            cc = subprocess.run(
                ["cc", "-std=gnu11", *extra_flags, "-Wall", "-Wextra",
                 "-Wno-unused-parameter", "-I", str(td), "-I", str(SRC.parent),
                 str(harness), str(proto), str(xdg_proto), *shlex.split(cflags),
                 "-o", str(exe), *shlex.split(libs), "-lm"],
                capture_output=True, text=True)
            check(f"{label} harness compiles", cc.returncode == 0, cc.stderr[-1200:])
            if cc.returncode != 0:
                return
            rr = subprocess.run([str(exe)], capture_output=True, text=True, env=env)
            check(f"{label} catches state/resize/scale/theme/recovery inputs",
                  rr.returncode == 0, rr.stderr[-1200:])

        build_and_run("production statusbar parser/signature", ("-O2",))
        san_env = dict(os.environ)
        san_env["ASAN_OPTIONS"] = "detect_leaks=1:abort_on_error=1"
        if os.environ.get("NUXEL_SMOOTH_ASAN_SAFE") == "1":
            san_env["ASAN_OPTIONS"] = "abort_on_error=1"
        san_env["UBSAN_OPTIONS"] = "halt_on_error=1:print_stacktrace=1"
        build_and_run("ASan+UBSan production statusbar signature",
                      ("-O1", "-g", "-fsanitize=address,undefined",
                       "-fno-omit-frame-pointer"), env=san_env)

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
