#!/usr/bin/env bash
# Run in a fresh checkout after downloading artifacts without merging directories.
set -euo pipefail
mkdir -p dist
devices=$(jq -er '.[]' <<< "$DEVICES")
for device in $devices; do
    dir="incoming/nuxel-$device"
    if [[ "$QUALIFICATION" == true ]]; then
        dir="incoming/qualification-$device-$SOURCE_SHA"
    fi
    archive="nuxel-$TAG-$device.tar.gz"
    test -s "$dir/$archive" || { echo "::error::Missing $archive"; exit 1; }
    (cd "$dir" && awk -v file="$archive" '$2 == file { print }' SHA256SUMS.txt | sha256sum --strict -c -)
    mv "$dir/$archive" dist/
done
