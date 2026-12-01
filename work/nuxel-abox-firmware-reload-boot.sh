#!/usr/bin/env bash
# Boot-time wrapper for nuxel-abox-firmware-reload.sh.
#
# The Wayland session starts PipeWire and the audio-route service opens the ALSA
# card; both can hold an ABOX runtime-PM reference.  The core-firmware reload
# must run without that reference, so this wrapper stops them, waits for the
# audio processes to exit, reloads the blobs, then restarts them.  Boot sound is
# ordered after this unit, so it only plays once the DSP is ready.
#
# 2026-10-29: this used to trust the reload script's exit code, which is 0 even
# when `calliope_version` is still empty (the script reports "readiness not yet
# confirmed").  Wait until 2026-11-30 the wrapper ALSO restarted the
# "keep-awake" unit only AFTER the audio session, so the RDMA/effect RPM pins
# were never re-asserted (the script's own restore runs before start_session).
# Re-pin FIRST, then the session.
#
# 2026-11-30: a boot where the PM cycle does not reach MUB0 now leaves the unit
# FAILED and the timer (OnUnitInactiveSec, plus the health-unit's on-demand
# retry) re-runs it, so sound converges instead of staying dead for the boot.
set -uo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

ABOX=/sys/devices/platform/18c50000.abox
VERSION="$ABOX/calliope_version"
RELOAD=/usr/lib/nuxel/nuxel-abox-firmware-reload.sh
ATTEMPTS=${NUXEL_ABOX_RELOAD_ATTEMPTS:-4}

log() { printf 'nuxel-abox-firmware-reload-boot: %s\n' "$*" >&2; }

calliope_ready() {
    # MUB0 (the live Calliope core version).  The file is a raw u32; an
    # uninitialised DSP reads back empty or all zero.
    timeout 2 grep -aq 'MUB0' "$VERSION" 2>/dev/null
}

stop_session() {
    # PWNAGE-43000: stop ONLY the audio stack.  The compositor and the single
    # framebuffer bridge must stay alive; tearing them down was the measured
    # cause of the 30-second spinning-penguin / black-screen boot storm.
    systemctl stop nuxel-audio-route.service 2>/dev/null || true
    systemctl stop nuxel-audio-route-retry.service 2>/dev/null || true
    systemctl stop nuxel-audio-session.service 2>/dev/null || true
    systemctl stop nuxel-flatpak-pulse-relay.service 2>/dev/null || true
    local n=0
    while systemctl is-active nuxel-audio-session.service >/dev/null 2>&1; do
        n=$((n + 1))
        [ "$n" -lt 80 ] || break
        sleep 0.1
    done
    n=0
    while pgrep -x pipewire >/dev/null 2>&1 || pgrep -x wireplumber >/dev/null 2>&1 || pgrep -x pipewire-pulse >/dev/null 2>&1; do
        if [ "$n" -ge 30 ]; then
            pkill -9 -x pipewire 2>/dev/null || true
            pkill -9 -x wireplumber 2>/dev/null || true
            pkill -9 -x pipewire-pulse 2>/dev/null || true
            break
        fi
        n=$((n + 1))
        sleep 0.1
    done
    sleep 0.2
}

start_session() {
    log "restarting Nuxel standalone audio session"
    # Re-assert the RDMA/effect runtime-PM pins BEFORE PipeWire opens the card;
    # the keep-awake unit is a oneshot and, on a later boot, already "active" so
    # a plain `systemctl start` is a no-op.  Restart it so the pins are live.
    systemctl restart nuxel-abox-keepawake.service 2>/dev/null || \
        systemctl start nuxel-abox-keepawake.service 2>/dev/null || true
    # Start the audio session (its own cgroup) FIRST: it publishes the PipeWire
    # runtime/socket the route script verifies.  Never start/stop wayland here.
    systemctl --no-block start nuxel-audio-session.service 2>/dev/null || true
    n=0
    while [ "$n" -lt 100 ]; do
        [ -S /run/nuxel-wayland/pipewire-0 ] && break
        n=$((n + 1))
        sleep 0.1
    done
    if [ -S /run/nuxel-wayland/pipewire-0 ]; then
        log "PipeWire session socket ready; applying the audio route"
    else
        log "PipeWire session socket not ready after 10s; route will rely on its retry timer"
    fi
    # Synchronous and bounded by the route unit's TimeoutStartSec.  The boot cue
    # is ordered After=this unit; returning before the route has applied made a
    # one-shot 45 s cue fail on a cold boot even though the route succeeded
    # ~27 s later.
    systemctl start nuxel-audio-route.service 2>/dev/null || \
        log "audio route not ready yet; retry timer will re-apply it"
    systemctl --no-block start nuxel-audio-route-health.service 2>/dev/null || true
    # A88: the Flatpak Pulse relay is PartOf=nuxel-audio-session.service, so
    # stop_session above stopped it.  Nothing started it again (measured on the
    # 2026-11-14 clean reboot: relay inactive while its unit was enabled), and
    # Flatpak apps then lost the microphone/Pulse socket.  Start it explicitly.
    systemctl --no-block start nuxel-flatpak-pulse-relay.service 2>/dev/null || \
        log "flatpak pulse relay did not start"
}

# Fast path: the kernel already loaded the core blobs (CONFIG_EXTRA_FIRMWARE, or
# a normal warm resume).  Never cycle the DSP for nothing.  Still make sure the
# keep-awake pins are live before returning.
if calliope_ready; then
    systemctl is-active nuxel-abox-keepawake.service >/dev/null 2>&1 || \
        systemctl start nuxel-abox-keepawake.service 2>/dev/null || true
    log "Calliope core firmware already loaded (version=MUB0); no PM cycle needed"
    exit 0
fi

log "stopping Nuxel audio session/route before ABOX firmware reload"
stop_session

rc=1
attempt=0
while [ "$attempt" -lt "$ATTEMPTS" ]; do
    attempt=$((attempt + 1))
    log "ABOX firmware reload attempt $attempt/$ATTEMPTS"
    if [ -x "$RELOAD" ]; then
        timeout 60 "$RELOAD" >&2 || log "reload script returned $?"
    else
        log "reload script absent: $RELOAD"
        break
    fi
    # BOOT_DONE IPC is asynchronous after the resume; poll instead of guessing.
    n=0
    # The first PM cycle can return before calliope_sram_2/dram_2 are ready;
    # retry promptly instead of burning 10 s on the known-incomplete attempt.
    while [ "$n" -lt 20 ]; do
        if calliope_ready; then rc=0; break; fi
        n=$((n + 1))
        sleep 0.25
    done
    [ "$rc" -eq 0 ] && break
    log "calliope_version still not MUB0 after attempt $attempt"
    # A later attempt needs the session gone again (PipeWire may have grabbed the
    # card between attempts on a retry path).
    stop_session
    sleep 0.3
done

if [ "$rc" -eq 0 ]; then
    log "Calliope core firmware READY (version=MUB0) after $attempt attempt(s)"
else
    log "Calliope core firmware NOT ready after $attempt attempt(s); restoring session honestly"
fi

start_session
exit "$rc"
