#!/usr/bin/env bash
# Stage the Exynos phone binaries for both Samsung models.
set -euo pipefail
stage="${1:?expected staging directory}"
repo="${2:?expected checkout directory}"
[[ -d "$stage/usr/bin" && ! "$stage" -ef / ]] || {
    echo 'ERROR: expected an offline Fedora staging tree' >&2
    exit 1
}

for name in nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge nuxel-messages; do
    src="$repo/build/out/$name"
    # Developer builds may use existing binaries. CI must use this run's builds.
    if [[ ! -x "$src" && "${NUXEL_RELEASE:-0}" != 1 ]]; then
        case "$name" in
            nuxel-radiod) src="$repo/tools/s10plus/s5000ap-05/$name" ;;
            nuxel-radio-bridge) src="$repo/services/nuxel-radio-bridge/$name" ;;
            nuxel-messages) src="$repo/shell/nuxel-shell/nuxel-messages/$name" ;;
        esac
    fi
    [[ -f "$src" && -s "$src" ]] || { echo "ERROR: missing $src" >&2; exit 1; }
    if [[ "${NUXEL_RELEASE:-0}" == 1 && ! -x "$src" ]]; then
        echo "ERROR: $src is not executable" >&2
        exit 1
    fi
    dst="$stage/usr/libexec/nuxel/$name"
    link="$stage/usr/bin/$name"
    # GNU/BSD `install -D` create parents differently; do not rely on either.
    install -d "$(dirname "$dst")"
    install -m0755 "$src" "$dst"
    # Absolute links resolve on the builder during the pre-chroot checks.
    ln -sfn "../libexec/nuxel/$name" "$link"
    [[ -x "$link" && "$link" -ef "$dst" ]] || {
        echo "ERROR: invalid staged link $link" >&2
        exit 1
    }
done
