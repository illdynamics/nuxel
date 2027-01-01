#!/usr/bin/env bash
# Run in dist after verifying the original archive manifest. Keep whole-file
# hashes so the reassembled download can be checked independently.
set -euo pipefail
limit=${PART_BYTES:-1900000000}
: > upload.list
for archive in *.tar.gz; do
    if (( $(stat -c %s "$archive") > limit )); then
        split -b "$limit" -d -a 3 "$archive" "$archive.part"
        sha256sum "$archive".part??? >> SHA256PARTS.txt
        printf '%s\n' "$archive".part??? >> upload.list
    else
        echo "$archive" >> upload.list
    fi
done
if [[ -s SHA256PARTS.txt ]]; then
    echo SHA256PARTS.txt >> upload.list
    echo 'For numbered parts, verify SHA256PARTS.txt, join in numeric order and verify the assembled archive against SHA256SUMS.txt. See the installation guide below.' >> RELEASE-NOTES.md
fi
awk '$2 !~ /[.]tar[.]gz$/ {print $2}' SHA256SUMS.txt >> upload.list
echo SHA256SUMS.txt >> upload.list
