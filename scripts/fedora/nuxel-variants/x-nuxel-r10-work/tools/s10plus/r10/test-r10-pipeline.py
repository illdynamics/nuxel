#!/usr/bin/env python3
"""R10 deterministic checks: wallpaper, dock artwork, alpha/colour contract.

This is a SOURCE/LAYOUT test.  It does not claim the S10+ panel has been
observed.  It checks:

  * canonical asset hashes, dimensions and colour models (PNG/JPEG headers);
  * the wallpaper is a fixed sibling layer, not a body background;
  * only .app-list can be transformed by a desktop-page transition;
  * one dock artwork layer, with BG1/BG2 selectable and BG2 screen-blended;
  * the colour-test page still carries the expected primaries and R/G/B order;
  * the service-worker cache namespace includes both dock assets.

The optional final block simulates the 1440x3040 physical dock composite with
PIL.  It is labelled SIMULATED and is not hardware evidence.
"""
import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(HERE, "asset-manifest.json")
failures = 0


def check(name, cond, extra=""):
    global failures
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        failures += 1
    return cond


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def png_info(path):
    data = read(path)
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
        ">IIBBBBB", data[16:29]
    )
    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "compression": compression,
        "filter": filter_method,
        "interlace": interlace,
        "icc_profile": b"iCCP" in data,
    }


def jpeg_info(path):
    data = read(path)
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        if marker == 0xDA:  # start of scan; no SOF after this for baseline
            break
        length = struct.unpack(">H", data[i:i + 2])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", data[i + 3:i + 7])
            components = data[i + 7]
            return {
                "width": width,
                "height": height,
                "components": components,
                "icc_profile": b"ICC_PROFILE" in data,
            }
        i += length
    raise ValueError("no SOF marker")


def strip_comments(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def rule_block(css, selector):
    match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return match.group(1) if match else ""


def keyframes_block(css, name):
    match = re.search(r"@keyframes\s+" + re.escape(name) + r"\s*\{(.*?)\n\}", css, re.S)
    return match.group(1) if match else ""


def main():
    manifest = json.loads(read(MANIFEST).decode("utf-8"))
    assets = manifest["assets"]
    print("R10 source/layout checks")
    print("root:", ROOT)

    # ── 1. Source fidelity ────────────────────────────────────────────────
    for key, spec in assets.items():
        path = os.path.join(ROOT, spec["path"])
        if not check("asset exists: " + spec["path"], os.path.isfile(path)):
            continue
        check("sha256 " + key, sha256(path) == spec["sha256"], sha256(path))
        if spec["format"] == "PNG":
            info = png_info(path)
            check(key + " width", info["width"] == spec["width"], info)
            check(key + " height", info["height"] == spec["height"], info)
            check(key + " bit depth", info["bit_depth"] == spec["bit_depth"], info)
            check(key + " PNG colour type", info["color_type"] == spec["color_type"], info)
            check(key + " has no alpha channel", spec["has_alpha"] is False and info["color_type"] in (0, 2))
            check(key + " ICC profile present?", info["icc_profile"] == spec["icc_profile"], info)
        else:
            info = jpeg_info(path)
            check(key + " width", info["width"] == spec["width"], info)
            check(key + " height", info["height"] == spec["height"], info)
            check(key + " components", info["components"] == spec["components"], info)
            check(key + " ICC profile present?", info["icc_profile"] == spec["icc_profile"], info)

        runtime = os.path.join(ROOT, spec["runtime_path"])
        if os.path.isfile(runtime):
            check("runtime copy byte-identical: " + spec["runtime_path"], sha256(runtime) == spec["sha256"])
        elif key == "background":
            # pwa/**/assets/nuxel-background.png is deliberately gitignored and
            # regenerated by tools/dedupe-assets.sh before packaging.
            check("runtime wallpaper is build-generated", True)
        else:
            check("runtime dock asset present: " + spec["runtime_path"], False)

    dedupe = read(os.path.join(ROOT, "tools/dedupe-assets.sh")).decode("utf-8", "replace")
    check("dedupe-assets targets the home runtime wallpaper",
          "pwa/nuxel-home/assets" in dedupe and "nuxel-background.png" in dedupe)

    # ── 2. CSS layer separation ───────────────────────────────────────────
    css = strip_comments(read(os.path.join(ROOT, "pwa/nuxel-home/css/style.css")).decode("utf-8"))
    launcher = strip_comments(read(os.path.join(ROOT, "pwa/nuxel-home/css/launcher.css")).decode("utf-8"))
    index = read(os.path.join(ROOT, "pwa/nuxel-home/index.html")).decode("utf-8")
    js = read(os.path.join(ROOT, "pwa/nuxel-home/js/launcher.js")).decode("utf-8")
    sw = read(os.path.join(ROOT, "pwa/nuxel-home/sw.js")).decode("utf-8")
    manifest_js = json.loads(read(os.path.join(ROOT, "pwa/nuxel-home/manifest.json")).decode("utf-8"))

    check("wallpaper element exists", 'id="wallpaper"' in index)
    check("wallpaper is before the boot splash",
          index.find('id="wallpaper"') < index.find('id="boot-splash"'))
    check("wallpaper is a sibling of the launcher", index.find('id="wallpaper"') < index.find('id="app-grid"'))
    wall = rule_block(css, ".wallpaper")
    check("wallpaper is position:fixed", "position: fixed" in wall, wall)
    check("wallpaper covers the viewport", "inset: 0" in wall, wall)
    check("wallpaper uses cover", "background-size: cover" in wall, wall)
    check("wallpaper is centred", "background-position: center" in wall, wall)
    check("wallpaper does not repeat", "background-repeat: no-repeat" in wall, wall)
    check("wallpaper is not hit-testable", "pointer-events: none" in wall, wall)
    check("wallpaper has no transform", "transform" not in wall, wall)
    check("body has no background-attachment", "background-attachment" not in css)
    check("body has no wallpaper image",
          not re.search(r"html,\s*body\s*\{[^}]*background-image", css, re.S))
    check("landscape wallpaper rule exists", "@media (orientation: landscape)" in css)

    app_grid = rule_block(launcher, ".app-grid")
    dock = rule_block(launcher, ".dock")
    app_list = rule_block(launcher, ".app-list")
    slide = rule_block(launcher, ".app-list.page-slide")
    frames = keyframes_block(launcher, "nuxel-page-slide")
    check("app-grid has no transform", "transform" not in app_grid, app_grid)
    check("dock has no transform", "transform" not in dock, dock)
    check("only .app-list carries the page animation", "animation: nuxel-page-slide" in slide, slide)
    check("page animation exists", bool(frames))
    check("page animation translates", "translate3d" in frames, frames)
    check("page animation does not name wallpaper", "wallpaper" not in frames, frames)
    check("page animation does not name dock", ".dock" not in frames, frames)
    check("app-list animation is restartable", "will-change: transform" in slide, slide)

    # ── 3. Dock artwork ──────────────────────────────────────────────────
    check("dock defaults to BG2", 'id="dock" class="dock" data-background="bg2"' in index)
    check("dock has a paint-only artwork layer", "pointer-events: none" in rule_block(launcher, ".dock::before"))
    check("dock artwork is one full-width layer",
          "background-size: 100% auto" in rule_block(launcher, ".dock::before"))
    check("dock artwork is centred",
          "background-position: center center" in rule_block(launcher, ".dock::before"))
    check("dock has no opaque fill", "background: transparent" in dock, dock)
    check("dock has no backdrop-filter", "backdrop-filter" not in dock, dock)
    check("dock has no border-top artwork", "border-top: 0" in dock, dock)
    bg1 = rule_block(launcher, '.dock[data-background="bg1"]::before')
    bg2 = rule_block(launcher, '.dock[data-background="bg2"]::before')
    none = rule_block(launcher, '.dock[data-background="none"]::before')
    check("BG1 selectable", "nuxel-bottom-bar.jpg" in bg1 and "mix-blend-mode: normal" in bg1, bg1)
    check("BG2 selectable", "nuxel-bottom-bar2.png" in bg2, bg2)
    check("BG2 black matte is screen-blended", "mix-blend-mode: screen" in bg2, bg2)
    check("dock artwork can be disabled", "display: none" in none, none)
    check("dock items sit above the artwork", "z-index: 1" in rule_block(launcher, ".dock-items"))

    # ── 4. Launcher JS contract ──────────────────────────────────────────
    check("launcher initialises dock selection", "this._initDockBackground();" in js)
    check("dock selection accepts BG1/BG2/none",
          "['bg1', 'bg2', 'none']" in js and "setDockBackground" in js)
    check("dock selection is exposed for deterministic tests",
          "window.nuxelDockBackground" in js)
    check("page swipe animates the icon list", "this._animatePageSlide(direction);" in js)
    slide_body = re.search(r"_animatePageSlide\(direction\)\s*\{(.*?)\n    \}", js, re.S)
    check("page animation method found", bool(slide_body))
    if slide_body:
        body = slide_body.group(1)
        check("page animation touches appList only",
              "this.appList" in body and "app-grid" not in body and "dock" not in body, body)
        check("page animation does not touch wallpaper", "wallpaper" not in body, body)

    # ── 5. Colour page and cache ─────────────────────────────────────────
    colour = read(os.path.join(ROOT, "pwa/nuxel-home/colour-test.html")).decode("utf-8")
    for css_colour in ("#ff0000", "#00ff00", "#0000ff"):
        check("colour-test carries " + css_colour, css_colour in colour)
    check("colour-test thirds are R,G,B",
          colour.find('class="r"') < colour.find('class="g"') < colour.find('class="b"'))
    check("colour-test reports to the host", "COLOURTEST mode=" in colour)

    check("service-worker cache bumped for R10", "v12-r10" in sw)
    check("manifest cache version matches", manifest_js.get("nuxel", {}).get("cache_version") == "v12-r10")
    check("service-worker precaches BG1", "./assets/nuxel-bottom-bar.jpg" in sw)
    check("service-worker precaches BG2", "./assets/nuxel-bottom-bar2.png" in sw)

    # ── 6. Optional 1440x3040 composite simulation ──────────────────────
    print("\nSIMULATED 1440x3040 dock composite (not hardware evidence)")
    try:
        from PIL import Image, ImageChops, ImageStat
        import numpy as np
    except Exception as exc:  # pragma: no cover - environment dependent
        print("SKIPPED PIL simulation:", exc)
    else:
        W, H = manifest["panel"]["width"], manifest["panel"]["height"]
        wall = Image.open(os.path.join(ROOT, assets["background"]["path"])).convert("RGB")
        scale = max(W / wall.width, H / wall.height)
        wall = wall.resize((round(wall.width * scale), round(wall.height * scale)), Image.LANCZOS)
        left = (wall.width - W) // 2
        top = (wall.height - H) // 2
        wall = wall.crop((left, top, left + W, top + H))
        art = Image.open(os.path.join(ROOT, assets["bg2"]["path"])).convert("RGB")
        art = art.resize((W, round(art.height * W / art.width)), Image.LANCZOS)
        # CSS height is 80 CSS px at 4x DPR = 320 physical rows; the CSS layer
        # is centre-positioned inside the dock.
        dock_h = 80 * (W // 360)
        top = (art.height - dock_h) // 2
        art = art.crop((0, top, W, top + dock_h))
        wall_dock = wall.crop((0, H - dock_h, W, H))
        screen = ImageChops.screen(wall_dock, art)
        # Screen never darkens: every output channel >= the wallpaper channel.
        delta = np.asarray(screen, dtype=np.int16) - np.asarray(wall_dock, dtype=np.int16)
        check("SIMULATED screen blend never darkens the wallpaper", int(delta.min()) >= 0,
              "min delta %s" % int(delta.min()))
        # The top row of BG2 is black matte.  With screen it becomes exactly the
        # wallpaper, so no black fringe can be painted at the dock's edge.
        top_row_delta = np.abs(np.asarray(screen)[0].astype(int) - np.asarray(wall_dock)[0].astype(int))
        check("SIMULATED black matte row has no fringe", int(top_row_delta.max()) <= 1,
              "max diff %s" % int(top_row_delta.max()))
        # Normal blending (the pre-fix path) does paint black there; record the
        # contrast so the test proves it is testing the right defect.
        normal_top = np.asarray(art)[0]
        check("SIMULATED normal blend would paint black matte", int(normal_top.max()) <= 4,
              "max %s" % int(normal_top.max()))
        print("SIMULATED composite: wallpaper %dx%d, dock strip %dpx, screen-blend OK" % (W, H, dock_h))

    print("\n%d failure(s)" % failures)
    return failures


if __name__ == "__main__":
    sys.exit(main())
