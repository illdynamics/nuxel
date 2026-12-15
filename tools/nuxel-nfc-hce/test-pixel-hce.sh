#!/usr/bin/env bash
# Owner-run hardware acceptance helper.  It never claims success without the
# positive/negative responses recorded by run-hce-test.py.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/evidence/$(date -u +%Y%m%dT%H%M%SZ)}"
mkdir -p "$OUT"
printf 'Run positive taps 1..10 with Pixel HCE open, then negative controls.\n'
: > "$OUT/positive.jsonl"
: > "$OUT/negative.jsonl"
i=1
while [ "$i" -le 10 ]; do
  printf '[%s] tap #%d then press Enter: ' "$(date -u +%FT%TZ)" "$i"
  read -r _
  "$HERE/run-hce-test.py" --timeout 10 2>&1 | tee -a "$OUT/positive.jsonl"
  rc=${PIPESTATUS[0]}
  printf 'tap %d rc=%d\n' "$i" "$rc" >> "$OUT/positive-rc.txt"
  [ "$rc" -eq 0 ] || printf 'tap %d failed rc=%d\n' "$i" "$rc" >&2
  i=$((i + 1))
done
printf 'Negative controls: disable NFC on Pixel (or remove it), tap once per Enter.\n'
for i in 1 2 3; do
  printf 'negative #%d: ' "$i"; read -r _
  "$HERE/run-hce-test.py" --timeout 10 2>&1 | tee -a "$OUT/negative.jsonl" || true
done
