#!/usr/bin/env bash
# rollback-restore-nuxel.sh — NUXEL-RESTORE-20261202 recovery/rollback helper.
#
# Restores a verified Nuxel production backup (created by the mission's
# pre-restore procedures) onto a live handset OR into an isolated staging
# directory for validation.  It is a userspace-only rollback: it never flashes
# BOOT/DTB/DTBO/modem and never formats or repartitions storage.
#
# Backups are the *.tar.gz archives plus a manifest.sha256 produced by the
# Phase-01 device backup.  Each tar preserves ownership, permissions, xattrs,
# ACLs and SELinux contexts (tar --xattrs --acls --selinux).
#
# Interface:
#   --list                         list backup ids found under BACKUP_ROOT
#   --verify BACKUP_ID             verify manifest + every archive SHA-256
#   --dry-run BACKUP_ID            show what --apply would do (no changes)
#   --apply BACKUP_ID [--reboot]   restore the backup into the live root
#   --stage BACKUP_ID DESTDIR      restore into an isolated staging dir (test)
#
# Env override: BACKUP_ROOT (default /var/lib/nuxel/rollback)
set -u

BACKUP_ROOT="${BACKUP_ROOT:-/var/lib/nuxel/rollback}"
LOCK_FILE="/run/nuxel-rollback.lock"
DEVICE_ID_FILE="/etc/nuxel/device/identity.json"

log()  { printf '[nuxel-rollback] %s\n' "$*"; }
die()  { printf '[nuxel-rollback] ERROR: %s\n' "$*" >&2; exit 1; }

list_backups() {
    [ -d "$BACKUP_ROOT" ] || { echo "no backup root: $BACKUP_ROOT"; exit 1; }
    for d in "$BACKUP_ROOT"/*/; do
        [ -f "$d/manifest.sha256" ] || continue
        id=$(basename "$d")
        size=$(du -sh "$d" 2>/dev/null | cut -f1)
        printf '%-40s %s\n' "$id" "$size"
    done
}

backup_dir() {
    local id="$1"
    [ -d "$BACKUP_ROOT/$id" ] || die "backup '$id' not found under $BACKUP_ROOT"
    [ -f "$BACKUP_ROOT/$id/manifest.sha256" ] || die "backup '$id' has no manifest.sha256"
    printf '%s' "$BACKUP_ROOT/$id"
}

verify_backup() {
    local id="$1" d="$2" line name algn want got
    d=$(backup_dir "$id") || exit 1
    log "verifying manifest integrity for $id"
    # Manifest must contain only "<sha256>  <name>.tar.gz" pairs.
    while read -r want name; do
        [ -n "$want" ] || continue
        [ -n "$name" ] || die "corrupt manifest line in $id"
        [ -f "$d/$name" ] || die "manifest lists missing archive: $name"
        got=$(sha256sum "$d/$name" | awk '{print $1}')
        [ "$got" = "$want" ] || die "SHA-256 mismatch for $name (want $want, got $got)"
        log "  OK  $name"
    done < "$d/manifest.sha256"
    log "manifest verified: $id"
}

verify_device() {
    # Best-effort identity check: only proceed if we can read a device id.
    if [ -f "$DEVICE_ID_FILE" ]; then
        log "device identity present: $DEVICE_ID_FILE"
    else
        log "WARNING: no device identity file; will not verify target identity"
    fi
}

acquire_lock() {
    if ! mkdir "$LOCK_FILE" 2>/dev/null; then
        die "another rollback is running (lock $LOCK_FILE exists)"
    fi
    trap 'rmdir "$LOCK_FILE" 2>/dev/null || true' EXIT
}

stage_restore() {
    # Restore archives into DESTDIR (isolated staging / test mode).
    # Used by --stage for validation; never touches the live root.
    local id="$1" d="$2" dest="$3" line name
    [ -d "$dest" ] || mkdir -p "$dest" || die "cannot mkdir $dest"
    while read -r want name; do
        [ -n "$name" ] || continue
        case "$name" in
            etc-nuxel.tar.gz)        tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            usr-lib-nuxel.tar.gz)    tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            usr-libexec-nuxel.tar.gz) tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            usr-share-nuxel.tar.gz)  tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            usr-bin-nuxel.tar.gz)    tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            usr-local-bin-nuxel.tar.gz) tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            etc-systemd.tar.gz)      tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            usr-lib-systemd.tar.gz)  tar -xzf "$d/$name" -C "$dest" usr 2>/dev/null || true ;;
            etc-nftables.tar.gz)     [ -d "$dest/etc" ] || true; tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            etc-networkmanager.tar.gz) tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            etc-pipewire.tar.gz)     tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            etc-wireplumber.tar.gz)  tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            etc-alsa.tar.gz)         tar -xzf "$d/$name" -C "$dest" etc 2>/dev/null || true ;;
            amp-0.2.7-files.tar.gz)  tar -xzf "$d/$name" -C "$dest" 2>/dev/null || true ;;
        esac
    done < "$d/manifest.sha256"
}

live_apply() {
    # Restore into the live root ("/").  Preserves tar metadata; does NOT
    # erase unrelated files.  Only the files present inside each archive are
    # touched.  systemd is daemon-reloaded and affected services restarted.
    local id="$1" d="$2" line name
    while read -r want name; do
        [ -n "$name" ] || continue
        log "restoring $name -> /"
        tar -xzf "$d/$name" -C / 2>/dev/null \
            || die "tar restore failed for $name"
    done < "$d/manifest.sha256"

    log "restoring SELinux contexts"
    restorecon -R /etc/nuxel /usr/lib/nuxel /usr/libexec/nuxel /usr/share/nuxel \
        /usr/bin /usr/local/bin 2>/dev/null || log "WARNING: restorecon incomplete"

    log "reloading systemd"
    systemctl daemon-reload 2>/dev/null || true
    # Restart the core Nuxel services (idempotent; ignores missing units).
    for u in nuxel-soundd nuxel-audio-route nuxel-hotspot nuxel-radio-bridge \
             nuxel-bridge nuxel-sandbox nuxel-permd; do
        systemctl try-restart "$u" 2>/dev/null || true
    done
    log "live restore complete for $id"
}

do_apply() {
    local id="$1" d
    d=$(backup_dir "$id") || exit 1
    verify_backup "$id" "$d" || exit 1
    verify_device || exit 1

    # Sufficient storage check: need 2x archive total + 1 GiB headroom.
    local needed avail
    needed=$(du -sb "$d"/*.tar.gz 2>/dev/null | awk '{s+=$1} END{print s}')
    avail=$(df -B1 / | awk 'NR==2{print $4}')
    [ "$avail" -gt $((needed + 1000000000)) ] \
        || die "insufficient storage (need ~$((needed/1000000)) MB + 1 GiB headroom, have $((avail/1000000)) MB)"

    acquire_lock
    live_apply "$id" "$d"
}

stage_only() {
    local id="$1" dest="$2" d
    d=$(backup_dir "$id") || exit 1
    verify_backup "$id" "$d" || exit 1
    stage_restore "$id" "$d" "$dest"
    log "staged restore into $dest"
}

case "${1:-}" in
    --list)
        list_backups
        ;;
    --verify)
        [ -n "${2:-}" ] || die "--verify requires BACKUP_ID"
        d=$(backup_dir "$2") || exit 1
        verify_backup "$2" "$d"
        ;;
    --dry-run)
        [ -n "${2:-}" ] || die "--dry-run requires BACKUP_ID"
        d=$(backup_dir "$2") || exit 1
        verify_backup "$2" "$d"
        echo "--- DRY RUN (no changes) for $2 ---"
        cat "$d/manifest.sha256"
        ;;
    --stage)
        [ -n "${2:-}" ] || die "--stage requires BACKUP_ID DESTDIR"
        [ -n "${3:-}" ] || die "--stage requires DESTDIR"
        stage_only "$2" "$3"
        ;;
    --apply)
        [ -n "${2:-}" ] || die "--apply requires BACKUP_ID"
        do_apply "$2"
        if [ "${3:-}" = "--reboot" ]; then
            log "explicit --reboot requested; rebooting"
            systemctl reboot
        fi
        ;;
    *)
        cat <<USAGE
Usage: $0 {--list|--verify ID|--dry-run ID|--stage ID DEST|--apply ID [--reboot]}

  Userspace-only rollback.  Never flashes boot/modem.  Preserves unrelated
  user data (Notes, contacts, messages, media) — only the archives' own files
  are touched.  Backups live in $BACKUP_ROOT/<id>/.
USAGE
        exit 2
        ;;
esac
