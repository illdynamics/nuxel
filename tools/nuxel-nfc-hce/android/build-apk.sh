#!/usr/bin/env bash
# Build a minimal, non-payment HCE test APK using the user's installed SDK.
# Usage: ANDROID_BUILD_TOOLS=/path/build-tools/35.0.0 \
#        ANDROID_PLATFORM=/path/platforms/android-35/android.jar build-apk.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
BT="${ANDROID_BUILD_TOOLS:-$ANDROID_HOME/build-tools/35.0.0}"
PLATFORM="${ANDROID_PLATFORM:-$ANDROID_HOME/platforms/android-35/android.jar}"
OUT="${OUT:-$HERE/build}"
KEYSTORE="${HCE_KEYSTORE:-$HOME/.android/debug.keystore}"
KEYSTORE_PASS="${HCE_KEYSTORE_PASS:-android}"
KEYALIAS="${HCE_KEYALIAS:-androiddebugkey}"
mkdir -p "$OUT/res" "$OUT/classes" "$OUT/dex"
"$BT/aapt2" compile --dir "$HERE/res" -o "$OUT/res.zip"
"$BT/aapt2" link -I "$PLATFORM" --manifest "$HERE/AndroidManifest.xml" \
  -o "$OUT/unsigned.apk" "$OUT/res.zip" --java "$OUT/gen" --auto-add-overlay
javac -source 8 -target 8 -encoding UTF-8 -cp "$PLATFORM" \
  -d "$OUT/classes" $(find "$HERE/src" "$OUT/gen" -name '*.java')
"$BT/d8" --min-api 28 --lib "$PLATFORM" --output "$OUT/dex" \
  $(find "$OUT/classes" -name '*.class')
cp "$OUT/unsigned.apk" "$OUT/with-dex.apk"
( cd "$OUT/dex" && zip -q -j "$OUT/with-dex.apk" classes.dex )
"$BT/zipalign" -f 4 "$OUT/with-dex.apk" "$OUT/aligned.apk"
if [ -f "$KEYSTORE" ]; then
  "$BT/apksigner" sign --ks "$KEYSTORE" --ks-pass "pass:$KEYSTORE_PASS" \
    --ks-key-alias "$KEYALIAS" --out "$OUT/nuxel-hce-test.apk" "$OUT/aligned.apk"
  "$BT/apksigner" verify --verbose "$OUT/nuxel-hce-test.apk"
else
  cp "$OUT/aligned.apk" "$OUT/nuxel-hce-test.apk"
  echo "WARNING: no $KEYSTORE; output is unsigned" >&2
fi
sha256sum "$OUT/nuxel-hce-test.apk"
