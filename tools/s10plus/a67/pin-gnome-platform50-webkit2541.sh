#!/usr/bin/env bash
# PERF18W: pin the GNOME Platform 50 runtime to the WebKitGTK 2.54.1 commit.
#
# WHY: the 2026-11-25 Platform 50 runtime update to WebKitGTK 2.54.3
# (libwebkitgtk-6.0.so.4.19.6) breaks Stremio 1.2.2's shell<-WebView JS bridge
# on this device: the shell logs
#   "Failed to send message: TypeError: undefined is not a function"
# (window.webkit.messageHandlers.ipc undefined), the WebProcess commits one
# frame then stalls, and the WebView stays blank.  This reproduces with a bare
# `flatpak run com.stremio.Stremio`, so it is the runtime, not the launcher.
#
# The previous commit ca8d07f0… (GNOME 50.6-20) ships WebKitGTK 2.54.1
# (libwebkitgtk-6.0.so.4.19.4, JavaScriptCore .1.8.8) with ICU 77, which is
# ABI-compatible with Stremio on Platform 50 and renders the WebView with the
# Mali-G76 kbase panfrost stack (verified: 926 DMA-BUF commits / 651 completed
# draws / 0 import failures in the compositor surface evidence).
#
# This script is idempotent and does NOT reboot or rebuild anything.  Run it on
# the device as root.  It downgrades the runtime if needed and masks the ref so
# flatpak auto-update cannot silently pull 2.54.3 back.  Keep the mask only as
# long as upstream 2.54.3+ remains incompatible with Stremio on this image.
set -euo pipefail

RUNTIME="org.gnome.Platform//50"
PIN_COMMIT="ca8d07f0b914369998cbed69f43c307959bd9b9314eb7473778cd81eb7cce759"  # GNOME 50.6-20, WebKitGTK 2.54.1, ICU 77
EXPECT_SONAME="libwebkitgtk-6.0.so.4.19.4"

cur="$(flatpak info --show-commit "$RUNTIME" 2>/dev/null || true)"
echo "current $RUNTIME commit: ${cur:-<unknown>}"

if [ "$cur" != "$PIN_COMMIT" ]; then
  echo "downgrading $RUNTIME -> $PIN_COMMIT (WebKitGTK 2.54.1)"
  flatpak update --commit="$PIN_COMMIT" "$RUNTIME" -y
else
  echo "$RUNTIME already at pinned commit"
fi

# Prevent auto-update from re-pulling 2.54.3.  Idempotent.
if ! flatpak mask 2>/dev/null | grep -qx "$RUNTIME"; then
  flatpak mask "$RUNTIME" || true
fi

# Verify the ABI we depend on is actually present.
loc="$(flatpak info --show-location "$RUNTIME" 2>/dev/null || true)"
if [ -n "$loc" ] && [ -e "$loc/files/lib/aarch64-linux-gnu/$EXPECT_SONAME" ]; then
  echo "PASS: $EXPECT_SONAME present in $RUNTIME"
else
  echo "WARN: $EXPECT_SONAME not found under $loc — verify the runtime ABI" >&2
fi
