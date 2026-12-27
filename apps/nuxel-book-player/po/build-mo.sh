#!/bin/sh
# Compile po/*.po to po/*.gmo (the Makefile installs them into share/locale).
set -e
cd "$(dirname "$0")"
for f in *.po; do
  [ -e "$f" ] || continue
  base="${f%.po}"
  if command -v msgfmt >/dev/null 2>&1; then
    msgfmt -o "$base.gmo" "$f"
  else
    echo "msgfmt (gettext) not installed; $base.po not compiled" >&2
  fi
done
ls -la *.gmo 2>/dev/null || true
