#!/usr/bin/env bash
# =============================================================================
# Nuxel release packager
#
# Collects the per-device build outputs under build/out/<device>/ and turns
# them into release-ready assets:
#
#   dist/nuxel-<version>-<device>.tar.gz   one archive per device
#   dist/nuxel-<version>-flashable.tar.gz  build/out/flashable/ (if present)
#   dist/SHA256SUMS.txt                    checksums for every asset
#   dist/RELEASE-NOTES.md                  CHANGELOG excerpt + manifest
#
# It is deliberately self-contained (pure bash + tar/sha256sum) so it runs both
# in GitHub Actions and locally against an existing build/out tree:
#
#   tools/package-release.sh --version v0.5.2-beta
#   tools/package-release.sh --version "$(cat VERSION)" --out build/dist
#
# Exit code is non-zero if no device output was found (nothing to release).
# =============================================================================
set -euo pipefail

NUXEL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

IN_DIR="${NUXEL_ROOT}/build/out"
OUT_DIR="${NUXEL_ROOT}/dist"
VERSION=""
DEVICES=()
FROM_ASSETS=0

usage() {
    grep '^#' "$0" | sed 's/^# \{0,1\}//' | sed -n '1,30p'
    cat <<'USAGE'

Flags:
  --version V     version/tag used in asset names (default: contents of VERSION)
  --in DIR        source dir (default: build/out)
  --out DIR       destination dir (default: dist)
  --device KEY    only package this device (repeatable); default: all found
  --from-assets   don't read build/out; aggregate nuxel-<ver>-*.tar.gz already
                  present in --out (used by CI to build checksums + notes)
  -h, --help      show this help
USAGE
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --version) VERSION="$2"; shift 2 ;;
        --in)      IN_DIR="$2";  shift 2 ;;
        --out)     OUT_DIR="$2"; shift 2 ;;
        --device)
            case "$2" in
                s10plus) DEVICES+=("beyond2lte") ;;
                beyond1lte) DEVICES+=("beyond1ltexx") ;;
                *) DEVICES+=("$2") ;;
            esac
            shift 2 ;;
        --from-assets) FROM_ASSETS=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
    esac
done

# Portable sha256 (coreutils sha256sum, else BSD shasum, else openssl).
sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$@"
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$@"
    else
        for f in "$@"; do
            printf '%s  %s\n' "$(openssl dgst -sha256 -r "$f" | awk '{print $1}')" "$f"
        done
    fi
}

if [[ -z "${VERSION}" ]]; then
    VERSION="$(cat "${NUXEL_ROOT}/VERSION" 2>/dev/null || echo unknown)"
fi
# Sanitise: asset names must not contain spaces or path separators.
VERSION="${VERSION// /-}"
VERSION="${VERSION##*/}"
VER_TAG="${VERSION%-pre-alpha}"  # keep names short but recognisable

# Reproducible tarball flags when GNU tar is available (Linux CI); bsdtar
# (macOS) lacks --sort/--owner, so fall back to a plain archive there.
TAR_REPRO=()
if tar --version 2>/dev/null | grep -q 'GNU tar'; then
    TAR_REPRO=(--sort=name --owner=0 --group=0 --numeric-owner)
fi

mkdir -p "${OUT_DIR}"
OUT_DIR="$(cd "${OUT_DIR}" && pwd)"
if [[ "${FROM_ASSETS}" -eq 1 ]]; then
    IN_DIR=""
else
    [[ -d "${IN_DIR}" ]] || { echo "[package-release] no build output dir: ${IN_DIR}" >&2; exit 1; }
    IN_DIR="$(cd "${IN_DIR}" && pwd)"
fi

if [[ "${FROM_ASSETS}" -eq 1 ]]; then
    # Aggregate pre-built asset tarballs already in OUT_DIR.
    found=0
    : > "${OUT_DIR}/.manifest"
    for f in "${OUT_DIR}"/nuxel-"${VER_TAG}"-*.tar.gz; do
        [[ -e "$f" ]] || continue
        base="$(basename "$f")"
        dev="${base#nuxel-${VER_TAG}-}"; dev="${dev%.tar.gz}"
        printf '%s\t%s\n' "${dev}" "${base}" >> "${OUT_DIR}/.manifest"
        found=$((found + 1))
    done
    if [[ ${found} -eq 0 ]]; then
        echo "[package-release] --from-assets: no nuxel-${VER_TAG}-*.tar.gz in ${OUT_DIR}" >&2
        rm -f "${OUT_DIR}/.manifest"
        exit 1
    fi
    packed="${found}"
else
# Devices to package: explicit list, else every subdir of build/out that is not
# the shared rootfs staging dirs.
if [[ ${#DEVICES[@]} -eq 0 ]]; then
    for d in "${IN_DIR}"/*/; do
        [[ -d "$d" ]] || continue
        name="$(basename "$d")"
        case "$name" in rootfs|system.img) continue ;; esac
        DEVICES+=("$name")
    done
    if [[ ${#DEVICES[@]} -gt 1 ]]; then
        IFS=$'\n' DEVICES=($(printf '%s\n' "${DEVICES[@]}" | sort)); unset IFS
    fi
fi

packed=0
: > "${OUT_DIR}/.manifest"
for dev in "${DEVICES[@]}"; do
    src="${IN_DIR}/${dev}"
    if [[ ! -d "${src}" ]]; then
        echo "[package-release] skip '${dev}' (no ${src})"
        continue
    fi
    # Skip empty dirs (nothing to ship).
    if [[ -z "$(find "${src}" -type f -print -quit)" ]]; then
        echo "[package-release] skip '${dev}' (empty)"
        continue
    fi
    if [[ "$dev" == beyond1ltexx ]]; then
        [[ -s "$src/candidate.json" ]] || { echo "Missing verified S10 candidate manifest" >&2; exit 1; }
    fi
    asset="nuxel-${VER_TAG}-${dev}.tar.gz"
    echo "[package-release] packaging ${dev} -> ${asset}"
    members=("$dev")
    if [[ "$dev" == beyond1ltexx ]]; then
        # Ship only the files named by the gate. Never include a stale single
        # boot image, debug candidate, or intermediate build directory.
        members=("$dev/candidate.json" "$dev/nuxel-$dev-rootfs-fedora-phone.img" "$dev/README.md")
        for rev in 17 18 19 20 21 22 23 24 26; do
            members+=("$dev/nuxel-$dev-eur-open-$rev-boot.img")
        done
    fi
    ( cd "${IN_DIR}" && COPYFILE_DISABLE=1 tar ${TAR_REPRO[@]+"${TAR_REPRO[@]}"} -czf "${OUT_DIR}/${asset}" "${members[@]}" )
    printf '%s\t%s\n' "${dev}" "${asset}" >> "${OUT_DIR}/.manifest"
    packed=$((packed + 1))
done

if [[ ${packed} -eq 0 ]]; then
    echo "[package-release] no device artifacts found under ${IN_DIR}" >&2
    rm -f "${OUT_DIR}/.manifest"
    exit 1
fi
fi

# Checksums over every asset produced, including the captured installed-phone
# image and its provenance manifest when the release job has staged them.
(
    cd "${OUT_DIR}" || exit 1
    assets=( *.tar.gz )
    for extra in *.img.gz *.txt.gz INSTALLED-IMAGES.json; do
        [[ -e "${extra}" ]] && assets+=( "${extra}" )
    done
    sha256_of "${assets[@]}" > SHA256SUMS.txt
)

# Release notes: version + changelog excerpt (if present) + artifact manifest.
{
    echo "# Nuxel ${VERSION}"
    echo
    echo "Build artifacts for **Nuxel ${VERSION}** (Phase-1 bring-up images)."
    echo
    echo "## Artifacts"
    echo
    while IFS=$'\t' read -r dev asset; do
        echo "- \`${asset}\` (device: \`${dev}\`)"
    done < "${OUT_DIR}/.manifest"
    if [[ -f "${OUT_DIR}/INSTALLED-IMAGES.json" ]]; then
        echo
        echo "## Historical S10+ handset capture"
        echo
        echo "These files record an earlier installation on the owner's"
        echo "Samsung Galaxy S10+ (SM-G975F), byte-for-byte:"
        echo
        python3 - "${OUT_DIR}/INSTALLED-IMAGES.json" <<'PYJSON'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
print("Captured version: `%s`. For historical comparison only." % m["source"]["installed_version"])
b = m.get("installed_boot_image", {})
u = m.get("installed_userspace_manifest", {})
print("- `%s` — the installed boot image" % b.get("file", "nuxel-installed-s10plus-boot.img.gz"))
print("  (sha256 `%s`," % b.get("sha256", "unknown"))
print("  %s bytes). The CI source rebuild inside the device archive is" %
      format(int(b.get("bytes", 0)), ","))
print("  **not** byte-identical to this installed image.")
print("- `%s` — SHA-256 inventory" % u.get("file", "nuxel-installed-s10plus-userspace-files.txt.gz"))
ent = u.get("entries", {})
print("  of the installed userspace files (%s entries: %s files + %s symlinks)." %
      (u.get("lines", "?"), ent.get("files", "?"), ent.get("symlinks", "?")))
print("- `INSTALLED-IMAGES.json` — capture provenance, header fields, kernel")
print("  and ramdisk hashes, and the full BOOT-partition readback hash.")
PYJSON
        echo
    fi
    echo "## Checksums"
    echo
    echo '```'
    cat "${OUT_DIR}/SHA256SUMS.txt"
    echo '```'
    if [[ -f "${NUXEL_ROOT}/CHANGELOG.md" ]]; then
        echo
        echo "## Changelog"
        echo
        # Current release section only.  A fixed `sed -n 1,60p` used to print
        # whatever happened to be at the top of the file rather than this
        # release's notes (it shipped a stale A39 block before the title).
        python3 - "${NUXEL_ROOT}/CHANGELOG.md" "${VER_TAG}" <<'PYCHANGELOG'
import re, sys
path, version = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
tag = "v" + version.lstrip("v")
# Keep-a-Changelog releases use "## [vX] - date"; recent entries also use a
# plain "## <date> — vX: title" heading.  Accept both (the bracket-only form
# silently produced "no changelog section found" for v0.9.70-v0.9.72).
m = re.search(r"^## \[" + re.escape(tag) + r"\].*$|^## [^\n]*\b" + re.escape(tag) + r"\b.*$",
              text, re.M)
if not m:
    print("(no changelog section found for this exact release)")
    raise SystemExit(0)
rest = text[m.start():]
nxt = re.search(r"^## ", rest[1:], re.M)
print(rest[:nxt.start() + 1].rstrip() if nxt else rest.rstrip())
PYCHANGELOG
    fi
} > "${OUT_DIR}/RELEASE-NOTES.md"

rm -f "${OUT_DIR}/.manifest"
echo "[package-release] wrote ${packed} device archive(s) + SHA256SUMS.txt + RELEASE-NOTES.md to ${OUT_DIR}"
ls -lh "${OUT_DIR}"
