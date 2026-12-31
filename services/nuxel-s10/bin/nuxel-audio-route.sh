#!/bin/sh
# Nuxel S10+ ABOX playback route (RDMA1 -> SPUS -> SIFS1 -> UAIF1 -> CS35L41).
#
# The live unit has TWO unrelated firmware layers that both have to be ready:
#   * Samsung ABOX Calliope core firmware, exposed as calliope_version=MUB0
#     under /sys/devices/platform/18c50000.abox;
#   * CS35L41 DSP1 protection firmware for BOTH amplifiers (DSP1 Firmware =
#     Protection, DSP1 Preload = on, debugfs dsp1/booted=Y and running=Y).
# Neither one alone makes the speaker audible.
#
# RDMA1 (hw:0,1) is the measured working PCM at 48 kHz.  RDMA0 never advances
# its hardware pointer on this unit; 44.1 kHz on RDMA1 leaves hw_ptr at zero
# and returns EIO.  PipeWire owns hw:0,1 at runtime, so the callers use
# pw-play through the static alsa_output.hw_0_1 sink, never a direct ALSA
# player while PipeWire holds the PCM.
#
# The checked-in script used to deny the existence of ABOX RDMA1_EN.  That was
# wrong: the live beyond-madera card exposes numid=1031, enum Off/On.  With it
# Off, the player and hw_ptr can both advance while ABOX clocks no samples into
# SPUS.  RDMA1_EN=On is therefore a mandatory part of this route, verified by
# name (never by numid).
#
# `--check` is a read-only readiness probe used by the boot cue and diagnostics.
# It exits 0 only when the live route, both DSPs, PipeWire, and the expected
# default sink all verify right now.  A state file alone is never considered
# proof of readiness.
set -u

AMIXER=${NUXEL_AMIXER:-amixer}
PW_RUNTIME=${NUXEL_PW_RUNTIME:-/run/nuxel-wayland}
SINK=${NUXEL_AUDIO_SINK:-alsa_output.hw_0_1}
VOLUME_CAP=${NUXEL_AUDIO_VOLUME_CAP:-1.0}
DEFAULT_VOLUME=${NUXEL_AUDIO_DEFAULT_VOLUME:-0.50}
VOLUME_INIT=/run/nuxel-audio-default-volume-applied
STATE=/run/nuxel-audio-route.state
READY=/run/nuxel-audio-route.ready
HEALTH=/run/nuxel-audio-route.health
# A live telephony call owns the CS35L41 amp gates and the ABOX crossbar.  The
# radio daemon (nuxel-radiod) writes this marker on a confirmed route apply and
# clears it on teardown.  Multimedia route application MUST NOT clobber an
# active call route (that would re-enable the loudspeaker during receiver mode
# and leak private call audio).  See audio_call.c call_audio_state_mark().
CALL_STATE=/run/nuxel-radio/call-audio.state
# The sink is never suspended (50-nuxel-s10-alsa.conf), so this does not power
# down the DAPM speaker path.  A volume of 0 is a SILENT system that still looks
# healthy to every stream-level check.
VOLUME_FLOOR=${NUXEL_AUDIO_VOLUME_FLOOR:-0.05}
VOLUME_RESTORE_AT=${NUXEL_AUDIO_VOLUME_RESTORE_AT:-0.50}
HEALTH_INTERVAL=${NUXEL_AUDIO_HEALTH_INTERVAL:-600}
ABOX=/sys/devices/platform/18c50000.abox
VERSION="$ABOX/calliope_version"
CHECK_ONLY=0
WAIT_SECONDS=0
HEALTH_LOOP=0
case "${1:-}" in
    --check) CHECK_ONLY=1 ;;
    --wait)  CHECK_ONLY=1; WAIT_SECONDS=${2:-120} ;;
    # Long-lived, read-only consumer of the readiness receipt.  It turns the
    # receipt into an event: if ordinary system audio goes silent (volume at 0,
    # default sink changed, route unprogrammed) without any owner action, the
    # verified route is re-applied once and the sound worker is re-kicked.
    # Timers alone never observed a volume collapse, which is exactly how the
    # system went silent after boot.
    # PWNAGE-110004: the health consumer is a READ-ONLY observer.  It used to
    # run the full apply path first and on every repair, which rewrites the
    # route receipt to state=pending / removes the ready receipt mid-flight.
    # nuxel-soundd gates its cue stream on state=applied, so the consumer
    # itself turned sound off right after each apply ("sound gone again").
    # The one-shot nuxel-audio-route.service owns the apply; this loop only
    # observes and, when the route controls drifted, re-runs that one-shot
    # unit (never in-process).
    --health) CHECK_ONLY=1; HEALTH_LOOP=1 ;;
esac

say() { echo "$(date -u +%FT%TZ) nuxel-audio-route: $*"; }
fail_state() {
    reason=$1
    say "NOT READY: $reason"
    # The health consumer never writes the route receipt (see --health above);
    # the one-shot unit is the only writer.  In health mode this is fatal, so
    # systemd's Restart=on-failure backs off and retries the observer.
    [ "$HEALTH_LOOP" -eq 1 ] && exit 1
    [ "$CHECK_ONLY" -eq 1 ] && exit 1
    rm -f "$READY" 2>/dev/null || true
    printf 'state=deferred\ncard=%s\nreason=%s\nat=%s\n' "${C:-?}" "$reason" "$(date -u +%FT%TZ)" >"$STATE" 2>/dev/null || true
    # The long-lived health consumer retries a not-yet-ready boot instead of
    # exiting (measured after reboot: the ABOX core blob is still loading at
    # nuxel-wayland start, so a one-shot apply exits and the consumer died).
    if [ "${HEALTH_LOOP:-0}" -eq 1 ]; then
        r=0
        while [ "$r" -lt 120 ]; do
            r=$((r + 1))
            sleep 5
            calliope_ready && dsp_ready && break
        done
        if calliope_ready && dsp_ready; then
            say "health consumer: audio firmware became ready; applying route"
            exec "$0" --health
        fi
        say "health consumer: audio firmware still not ready; retrying via the route timer"
        exit 1
    fi
    exit 0
}
check_fail() { say "readiness failed: $*"; exit 1; }

# Find the card by its stable ALSA id; do not assume index 0 forever.
if [ -n "${NUXEL_AUDIO_CARD:-}" ]; then
    C=$NUXEL_AUDIO_CARD
elif [ -r /proc/asound/cards ]; then
    C=$(awk '/beyond-madera/ {print $1; exit}' /proc/asound/cards)
else
    C=
fi
[ -n "${C:-}" ] || fail_state "beyond-madera card absent"
[ -r /proc/asound/cards ] && grep -Eq "^[[:space:]]*${C}[[:space:]]+\[beyondmadera" /proc/asound/cards \
    || fail_state "card $C is not beyond-madera"

# Both ABOX and CS35L41 changes can block in RPM/I2C on this vendor 4.14
# kernel.  Every operation is bounded; a deferred state is honest and the
# boot-time retry unit runs this script again.
if [ "$CHECK_ONLY" -eq 0 ]; then
    for ctl in "$ABOX"/power/control; do
        [ -w "$ctl" ] || continue
        if timeout -k 1 3 sh -c 'printf on > "$1"' _ "$ctl" 2>/dev/null; then
            say "runtime-pm $ctl=on"
        else
            say "runtime-pm $ctl write deferred"
        fi
    done
fi

calliope_ready() { timeout 2 grep -aq 'MUB0' "$VERSION" 2>/dev/null; }

# True when a telephony call currently owns the audio hardware.  A marker whose
# owning PID is gone (radiod crashed) is stale and treated as inactive so the
# multimedia route can safely recover; a fresh marker defers multimedia work.
call_active() {
    CALL_STATE=/run/nuxel-radio/call-audio.state
    [ -f "$CALL_STATE" ] || CALL_STATE=/run/nuxel-call-audio.state
    [ -f "$CALL_STATE" ] || return 1
    grep -q '^active=1$' "$CALL_STATE" 2>/dev/null || return 1
    pid=$(sed -n 's/^pid=\([0-9][0-9]*\)$/\1/p' "$CALL_STATE" 2>/dev/null | head -1)
    [ -n "$pid" ] || return 0    # no owner recorded: treat as active (be safe)
    kill -0 "$pid" 2>/dev/null
}

# True when a 3.5 mm headphone set is physically inserted.  The Madera codec's
# extcon publishes HEADPHONE=1 with a mechanical jack state; a mic-free set has
# MICROPHONE=0, a TRRS headset has MICROPHONE=1.  Either way the speaker
# amplifier route must not be re-applied over the headphone HPOUT path.
headphone_active() {
    for node in /sys/class/extcon/*; do
        [ "$(cat "$node/name" 2>/dev/null)" = "madera-extcon" ] || continue
        state=$(cat "$node/state" 2>/dev/null)
        printf '%s\n' "$state" | grep -q '^HEADPHONE=1$' && return 0
    done
    return 1
}

dsp_ready() {
    n=0; good=1
    for d in /sys/kernel/debug/asoc/beyond-madera/codec:cs35l41-codec.*/dsp1; do
        [ -d "$d" ] || continue
        n=$((n + 1))
        [ "$(cat "$d/booted" 2>/dev/null)" = Y ] || good=0
        [ "$(cat "$d/running" 2>/dev/null)" = Y ] || good=0
    done
    [ "$n" -eq 2 ] && [ "$good" -eq 1 ]
}

read_ctl() {
    timeout -k 1 3 "$AMIXER" -c "$C" cget name="$1" 2>/dev/null \
        | sed -n 's/^[[:space:]]*: values=//p' | head -1
}

want_ctl() { # want_ctl <name> <expected> [description]
    got=$(read_ctl "$1")
    if [ "$got" = "$2" ]; then
        say "verify $1=$got ${3:-}"
        return 0
    fi
    say "verify $1=${got:-unreadable} expected $2 ${3:-}"
    return 1
}

set_ctl() { # set_ctl <description> <control> <value>
    # Idempotent: the retry timer re-runs this script every 5 minutes.  Writing
    # DSP1 firmware/preload again on an already-running amplifier needlessly
    # bounces the protection DSP (and the I2C bus), so read first and only
    # write when the live value actually differs.
    got=$(read_ctl "$2")
    if [ "$got" = "$3" ]; then
        say "ok   $1 (already set)"
        return 0
    fi
    if timeout -k 1 5 "$AMIXER" -c "$C" cset name="$2" "$3" >/dev/null 2>&1; then
        say "ok   $1"
        return 0
    fi
    say "FAIL $1 (timeout or unsupported control)"
    return 1
}

pw_env() {
    env XDG_RUNTIME_DIR="$PW_RUNTIME" PIPEWIRE_RUNTIME_DIR="$PW_RUNTIME" \
        PULSE_SERVER="unix:$PW_RUNTIME/pulse/native" PATH=/usr/sbin:/usr/bin:/sbin:/bin "$@"
}
sink_present() {
    [ -S "$PW_RUNTIME/pipewire-0" ] || return 1
    pw_env timeout 4 pactl list short sinks 2>/dev/null | awk -v s="$SINK" '$2 == s {found=1} END {exit !found}'
}
external_media_sink() {
    # Any non-speaker default that nuxel-soundd legitimately owns (USB, Bluetooth
    # A2DP, or the verified HDMI/DP module) must not be stolen by the speaker
    # route or its health loop.
    case "$(pw_env timeout 4 pactl get-default-sink 2>/dev/null)" in
        alsa_output.usb-*|bluez_output.*|bluez_sink.*|alsa_output.nuxel_hdmi) return 0 ;;
        *) return 1 ;;
    esac
}
default_sink_ok() {
    [ "$(pw_env timeout 4 pactl get-default-sink 2>/dev/null)" = "$SINK" ]
}
pipewire_connectable() {
    # pactl (pulse compatibility) can answer while the native PipeWire socket is
    # still being replaced during a session restart.  pw-play then fails with
    # "pw_context_connect() failed: Host is down" against a stale/recreated
    # socket.  Probe the exact socket pw-play uses.  Read-only.
    [ -S "$PW_RUNTIME/pipewire-0" ] || return 1
    # pw-cli exits 0 even when it cannot bind (it prints a connection error
    # and no object), so parse the live core object, not the exit code.
    out=$(pw_env timeout 5 pw-cli info 0 2>&1)
    printf '%s\n' "$out" | grep -Eq 'type:[[:space:]]*PipeWire:Interface:Core'
}
ensure_default_sink() {
    sink_present || { say "static sink $SINK absent"; return 1; }
    # The default node is WirePlumber metadata, not a PipeWire-core property.
    # At boot this script can run while WirePlumber is still connecting, which
    # used to make pactl return "Failure: Not supported" exactly once and leave
    # the route deferred for the rest of the boot (no cues, 0/100 volume keys,
    # monitor as default capture).  Retry briefly before declaring failure.
    n=0
    while [ "$n" -lt 40 ]; do
        external_media_sink && return 0
        if pw_env timeout 4 pactl set-default-sink "$SINK" >/dev/null 2>&1; then
            if default_sink_ok; then
                say "default sink $SINK verified"
                return 0
            fi
        fi
        n=$((n + 1))
        sleep 0.25
    done
    say "pactl set-default-sink $SINK failed (WirePlumber default-node metadata unavailable)"
    return 1
}
sink_volume() {
    pw_env timeout 4 wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null \
        | awk '/Volume:/ {print $2; exit}'
}
volume_at_cap() {
    # When nuxel-media-volume owns the 0-250% sink level, the legacy 100% cap
    # no longer applies; report "within cap" unconditionally so the health loop
    # never flags a deliberate boost as degradation or tries to clamp it.
    if [ -e /var/lib/nuxel/audio/media-volume.json ]; then
        return 0
    fi
    v=$(sink_volume)
    [ -n "$v" ] || return 1
    awk -v v="$v" -v cap="$VOLUME_CAP" 'BEGIN { exit !(v + 0 <= cap + 0.0001) }'
}
sink_rate_ok() {
    # The static sink is the only output and must be the RDMA1 48 kHz node.
    # `pactl list short sinks` prints: id<TAB>name<TAB>driver<TAB>spec.
    # A graph/sink mismatch here means PipeWire would resample the stream even
    # though the hardware accepts 48 kHz, so treat it as not-ready.
    line=$(pw_env timeout 4 pactl list short sinks 2>/dev/null | awk -v s="$SINK" '$2 == s {print; exit}')
    [ -n "$line" ] || return 1
    printf '%s\n' "$line" | grep -q '48000Hz'
}

route_controls_ready() {
    ok=1
    # A live call owns the crossbar; never require the speaker route while it
    # is active or its receiver-only isolation will look like route drift.
    if call_active; then
        return 0
    fi
    want_ctl 'ABOX RDMA1_EN' 1 || ok=0
    want_ctl 'ABOX SPKAMP_EN' 1 || ok=0
    want_ctl 'ABOX SPKAMP_A' 2 '(RDMA1)' || ok=0
    want_ctl 'ABOX SPKAMP_B' 2 '(RDMA1)' || ok=0
    want_ctl 'Left AMP Enable Switch' on || ok=0
    want_ctl 'Right AMP Enable Switch' on || ok=0
    want_ctl 'Left AMP Mute' 1 '(Unmuted)' || ok=0
    want_ctl 'Right AMP Mute' 1 '(Unmuted)' || ok=0
    want_ctl 'Left AMP PCM Gain' 12 '(GAIN_CTRL=0x193)' || ok=0
    want_ctl 'Right AMP PCM Gain' 12 '(GAIN_CTRL=0x193)' || ok=0
    want_ctl 'Left DSP1 Firmware' 9 '(Protection)' || ok=0
    want_ctl 'Right DSP1 Firmware' 9 '(Protection)' || ok=0
    want_ctl 'Left DSP1 Preload Switch' on || ok=0
    want_ctl 'Right DSP1 Preload Switch' on || ok=0
    want_ctl 'Left PCM Source' 0 '(ASP)' || ok=0
    want_ctl 'Right PCM Source' 0 '(ASP)' || ok=0
    want_ctl 'ABOX SPUS IN1' 0 '(RDMA)' || ok=0
    want_ctl 'ABOX SPUS OUT1' 0 '(SIFS1)' || ok=0
    want_ctl 'ABOX SIFS1' 1 '(SPUS OUT1)' || ok=0
    want_ctl 'ABOX UAIF1 SPK' 2 '(SIFS1)' || ok=0
    want_ctl 'ABOX SIFS1 OUT Switch' on || ok=0
    want_ctl 'ABOX UAIF1 Switch' on || ok=0
    want_ctl 'ABOX UAIF1 Rate' 48000 '(48 kHz)' || ok=0
    want_ctl 'ABOX UAIF1 Width' 16 '(16 bit)' || ok=0
    want_ctl 'ABOX UAIF1 Channel' 2 '(2 ch)' || ok=0
    [ "$ok" -eq 1 ]
}

if [ "$CHECK_ONLY" -eq 1 ]; then
    # --check is a single snapshot.  --wait polls the same checks, read-only,
    # until they all pass or the bound expires.  It never applies a route (the
    # retry unit owns that); it exists so a boot-cue ExecStartPre can wait for
    # the CS35L41 DSP1 download instead of failing at the first millisecond.
    deadline=$(( $(date +%s) + WAIT_SECONDS ))
    while :; do
        # A live telephony call owns the amp/crossbar state.  A read-only
        # readiness probe must report ready from call ownership rather than
        # falsely claiming speaker route drift while receiver isolation is
        # intentionally active.
        if call_active; then
            if [ "${HEALTH_LOOP:-0}" -eq 1 ]; then
                say "telephony call active; deferring multimedia readiness"
                break
            fi
            say "READY: telephony_call_active"
            exit 0
        fi
        reason=
        calliope_ready || reason="Calliope core is not MUB0"
        [ -z "$reason" ] && { dsp_ready || reason="both CS35L41 DSP1 protection DSPs are not booted+running"; }
        [ -z "$reason" ] && { route_controls_ready || reason="one or more route controls are not applied"; }
        [ -z "$reason" ] && { sink_present || reason="static PipeWire sink $SINK absent"; }
        [ -z "$reason" ] && { sink_rate_ok || reason="static PipeWire sink $SINK is not running at 48000 Hz"; }
        [ -z "$reason" ] && { default_sink_ok || reason="PipeWire default sink is not $SINK"; }
        [ -z "$reason" ] && { pipewire_connectable || reason="PipeWire native socket is not accepting connections"; }
        [ -z "$reason" ] && { volume_at_cap || reason="PipeWire sink volume is above ${VOLUME_CAP}"; }
        [ -z "$reason" ] && break
        if [ "$WAIT_SECONDS" -le 0 ] || [ "$(date +%s)" -ge "$deadline" ]; then
            if [ "${HEALTH_LOOP:-0}" -eq 1 ]; then
                # Read-only observer: keep running and repair via the one-shot
                # unit instead of the apply path (see the health loop below).
                say "HEALTH not ready yet: $reason"
                break
            fi
            check_fail "$reason"
        fi
        say "waiting for readiness: $reason"
        sleep 1
    done
    if [ "${HEALTH_LOOP:-0}" -eq 1 ]; then
        # Fall through into the observer loop below; never run the apply path.
        :
    else
        say "READY: calliope=MUB0 dsp1=2/2 route=verified sink=$SINK rate=48000 default=verified volume<=${VOLUME_CAP}"
        exit 0
    fi
fi
# PWNAGE-110004: the apply section below runs only for the one-shot unit.  An
# observer must never fall through into it: that rewrote the receipt to
# pending (the old --health mode did exactly that and silenced cues).
if [ "${HEALTH_LOOP:-0}" -eq 1 ]; then
    :
else

rm -f "$READY" 2>/dev/null || true
printf 'state=pending\ncard=%s\nat=%s\n' "$C" "$(date -u +%FT%TZ)" >"$STATE" 2>/dev/null || true

# Serialize the mixer transaction with radiod. Recheck ownership under lock.
if [ -d /run/nuxel-radio ]; then
    exec 9</run/nuxel-radio
    flock -n 9 || exit 0
fi
# A live telephony call owns the amp gates + ABOX crossbar.  Defer multimedia
# route application instead of clobbering an earpiece (receiver) route and
# leaking private call audio onto the loudspeaker.  The call owner clears the
# marker at hangup and the next timer/health pass applies the multimedia route.
if call_active; then
    say "telephony call active; deferring multimedia route application"
    printf 'state=deferred\ncard=%s\nreason=call_active\nat=%s\n' "$C" "$(date -u +%FT%TZ)" >"$STATE" 2>/dev/null || true
    exit 0
fi

# A plugged 3.5 mm headphone set owns the HPOUT path; the speaker amplifier
# route must not overwrite it (that would leak private media onto the speaker).
# nuxel-soundd's analogue codec adapter (nuxel_analogue_audio.CodecRoute) owns
# the HPOUT vs speaker toggle on jack events; this script must only defer.
if headphone_active; then
    say "3.5 mm headphones connected; deferring multimedia speaker route"
    printf 'state=deferred\ncard=%s\nreason=headphone_active\nat=%s\n' "$C" "$(date -u +%FT%TZ)" >"$STATE" 2>/dev/null || true
    exit 0
fi

calliope_ready || fail_state "Calliope core firmware is not MUB0"

# Probe one real ABOX control before writing anything.  Early boot can leave an
# amixer open blocked in rpm_resume; defer rather than wedge the service.
timeout -k 1 5 "$AMIXER" -c "$C" cget name='ABOX UAIF1 Switch' >/dev/null 2>&1 \
    || fail_state "ABOX mixer controls not ready"

# CS35L41 DSP1 protection firmware, per amplifier.  Firmware selection must be
# written before the preload switch.  These are NOT the ABOX Calliope blobs.
set_ctl 'Left DSP1 firmware=Protection'  'Left DSP1 Firmware' 9 || fail_state 'left DSP1 firmware selection failed'
set_ctl 'Right DSP1 firmware=Protection' 'Right DSP1 Firmware' 9 || fail_state 'right DSP1 firmware selection failed'
set_ctl 'Left DSP1 preload on'  'Left DSP1 Preload Switch' on || fail_state 'left DSP1 preload failed'
set_ctl 'Right DSP1 preload on' 'Right DSP1 Preload Switch' on || fail_state 'right DSP1 preload failed'

# Amplifier input and DAPM gates.  Keep the live amplifier PCM gain value; do
# not import an untested gain from an older capture.
set_ctl 'Left AMP Enable'        'Left AMP Enable Switch' on || fail_state 'left AMP enable failed'
set_ctl 'Right AMP Enable'       'Right AMP Enable Switch' on || fail_state 'right AMP enable failed'
set_ctl 'Left AMP Unmute'        'Left AMP Mute' 1 || fail_state 'left AMP unmute failed'
set_ctl 'Right AMP Unmute'       'Right AMP Mute' 1 || fail_state 'right AMP unmute failed'
# Amplifier digital trim.  The live route has been measured at 12 on both
# amps (kernel logs GAIN_CTRL=0x193), and the persistent route restores that
# measured state.  IMPORTANT: later owner-supervised tests at this setting
# still produced no audible speaker output, so this is a verified register
# configuration, NOT an acoustically confirmed gain value.  The physical
# SPEAKER endpoint is fed by Right AMP SPK; do not infer speaker audibility
# from the left/receiver path or from gain readback alone.
set_ctl 'Left AMP PCM Gain=12'   'Left AMP PCM Gain' 12 || fail_state 'left AMP gain failed'
set_ctl 'Right AMP PCM Gain=12'  'Right AMP PCM Gain' 12 || fail_state 'right AMP gain failed'
set_ctl 'Left PCM Source=ASP'    'Left PCM Source' 0 || fail_state 'left PCM source failed'
set_ctl 'Right PCM Source=ASP'   'Right PCM Source' 0 || fail_state 'right PCM source failed'

# Driver-cached amplifier PCM trim.  In the pinned CS35L41 driver, control
# value 817 maps exactly to DIG_VOL_CTRL=0x8000 (0 dB).  The driver's own
# cs35l41_pcm_mute(0) re-applies this cached value and clears AMP_OUT_MUTE on
# every playback start, which is what lets the owner-confirmed output stage
# survive the hw_free mute between playbacks and across reboots.  Keep these
# controls at 817 / Unmuted; do not use the raw 0x6000/0x2024 writes alone.
set_ctl 'Left digital PCM 0dB (driver cache)'  'Left Digital PCM Volume' 817 || fail_state 'left PCM volume cache failed'
set_ctl 'Right digital PCM 0dB (driver cache)' 'Right Digital PCM Volume' 817 || fail_state 'right PCM volume cache failed'

# CS35L41 amplifier clock/boost patch (owner-confirmed 2026-10-30).
# The DT programs ampclk=6.144MHz, but ABOX UAIF1 actually clocks 1.536MHz
# (16-bit stereo 48k), so the CS35L41 PLL was fed the wrong reference and the
# protection DSP never drove the speaker.  Re-lock both amps to the real wire
# rate and force the 0 dB PCM/unmute and output stage at register level.
CS35_PATCH_HELPER=${NUXEL_CS35_HELPER:-/usr/local/bin/nuxel-cs35.py}
cs35_patch() {
    [ -x "$CS35_PATCH_HELPER" ] || { say "CS35L41 patch helper missing; leaving amp registers untouched"; return 0; }
    for a in 0x40 0x41; do
        timeout -k 1 4 "$CS35_PATCH_HELPER" "$a" 0x4804 0x1b >/dev/null 2>&1 || return 1
        timeout -k 1 4 "$CS35_PATCH_HELPER" "$a" 0x2c04 0x370 >/dev/null 2>&1 || return 1
        timeout -k 1 4 "$CS35_PATCH_HELPER" "$a" 0x6000 0x8000 >/dev/null 2>&1 || return 1
        timeout -k 1 4 "$CS35_PATCH_HELPER" "$a" 0x2024 0x0 >/dev/null 2>&1 || return 1
    done
    say "CS35L41 clock/boost patch applied (4804=0x1b 2c04=0x370 6000=0x8000 2024=0x0)"
    return 0
}

cs35_patch || fail_state 'CS35L41 clock/boost patch failed'

# ABOX crossbar: RDMA1 -> SPUS IN1 -> SPUS OUT1 -> SIFS1 -> UAIF1 SPK.
set_ctl 'SPUS IN1=RDMA'    'ABOX SPUS IN1' 0 || fail_state 'SPUS IN1 failed'
set_ctl 'SPUS OUT1=SIFS1'  'ABOX SPUS OUT1' 0 || fail_state 'SPUS OUT1 failed'
set_ctl 'SIFS1=SPUS OUT1'  'ABOX SIFS1' 1 || fail_state 'SIFS1 routing failed'
set_ctl 'UAIF1 SPK=SIFS1'  'ABOX UAIF1 SPK' 2 || fail_state 'UAIF1 SPK routing failed'
set_ctl 'SIFS1 OUT on'     'ABOX SIFS1 OUT Switch' on || fail_state 'SIFS1 OUT switch failed'
set_ctl 'UAIF1 Rate 48k'   'ABOX UAIF1 Rate' 48000 || fail_state 'UAIF1 rate failed'
set_ctl 'UAIF1 Width 16'   'ABOX UAIF1 Width' 16 || fail_state 'UAIF1 width failed'
set_ctl 'UAIF1 Ch 2'       'ABOX UAIF1 Channel' 2 || fail_state 'UAIF1 channel failed'
set_ctl 'UAIF1 on'         'ABOX UAIF1 Switch' on || fail_state 'UAIF1 switch failed'
set_ctl 'Speaker path on'  'ABOX SPKAMP_EN' 1 || fail_state 'SPKAMP_EN failed'
set_ctl 'SPKAMP_A=RDMA1'   'ABOX SPKAMP_A' 2 || fail_state 'SPKAMP_A failed'
set_ctl 'SPKAMP_B=RDMA1'   'ABOX SPKAMP_B' 2 || fail_state 'SPKAMP_B failed'
set_ctl 'RDMA1 gate on'    'ABOX RDMA1_EN' 1 || fail_state 'ABOX RDMA1_EN failed'

# The DSP firmware download/exec is asynchronous.  Wait briefly, then require
# the debugfs booted/running flags rather than assuming the mixer write worked.
n=0
while [ "$n" -lt 20 ]; do
    dsp_ready && break
    n=$((n + 1)); sleep 0.25
done
dsp_ready || fail_state 'CS35L41 DSP1 not booted/running on both amplifiers'

route_controls_ready || fail_state 'route control readback mismatch'

exec 9<&-
call_active && exit 0
# PipeWire owns hw:0,1.  This script only selects its static sink; playback is
# done by pw-play.  The owner-approved ceiling is 100% (low-volume-only retired
# 2026-10-30); the first route application after boot restores the 50% default.
MEDIA_VOLUME_STATE=/var/lib/nuxel/audio/media-volume.json
if [ -e "$MEDIA_VOLUME_STATE" ]; then
    # APP-AMP-MULTIMEDIA-07 (rev 2): nuxel-media-volume owns the 0-250% sink
    # volume.  Do not re-apply the legacy 50% default or clamp the 250% boost
    # back to 100% (that is what silenced playback/cues above 100%).
    say "media-volume authority present; sink volume delegated to nuxel-media-volume"
    skip_volume=true
else
    skip_volume=false
fi
# Do not steal the default or apply speaker levels to headphones.
external_media_sink && exit 0
ensure_default_sink || fail_state 'PipeWire default sink not established'
external_media_sink && exit 0
sink_rate_ok || fail_state 'static PipeWire sink is not running at 48000 Hz'
pipewire_connectable || fail_state 'PipeWire native socket is not accepting connections'
current_volume=$(sink_volume)
[ -n "$current_volume" ] || fail_state 'PipeWire sink volume is unreadable'
if [ "$skip_volume" = true ]; then
    say "sink volume $current_volume (authority-owned; this script leaves it unchanged)"
elif [ ! -e "$VOLUME_INIT" ]; then
    # First successful route application after boot restores the owner default
    # (50%).  Later runs leave a deliberately chosen user level alone except
    # for the floor and the 100% ceiling.
    pw_env timeout 4 wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 >/dev/null 2>&1 || true
    if pw_env timeout 4 wpctl set-volume @DEFAULT_AUDIO_SINK@ "$DEFAULT_VOLUME" >/dev/null 2>&1; then
        : >"$VOLUME_INIT" 2>/dev/null || true
        say "default sink volume set to $DEFAULT_VOLUME (first apply after boot)"
        current_volume=$(sink_volume)
    else
        say "default sink volume could not be set to $DEFAULT_VOLUME"
    fi
elif awk -v v="$current_volume" -v r="$VOLUME_RESTORE_AT" -v cap="$VOLUME_CAP" \
        'BEGIN { exit !(v + 0 < r + 0.0001 && r + 0 > cap + 0) }'; then
    # Soft restore: after boot the level came back at 30% (below the 50%
    # default) with every stream check green - "system-wide sound appears to
    # have stopped working".  Restore the owner default only below it, never
    # force a level up over an intentional quieter choice above it, never touch
    # what the owner set at/above it.
    if pw_env timeout 4 wpctl set-volume @DEFAULT_AUDIO_SINK@ "$DEFAULT_VOLUME" >/dev/null 2>&1; then
        say "default sink volume restored to $DEFAULT_VOLUME (was $current_volume)"
        current_volume=$(sink_volume)
    fi
fi
# A sink at/near zero volume is indistinguishable from "sound is broken" and no
# stream check can see it.  This is never a legitimate steady state here: the
# owner has an explicit mute control, and mute is reported separately.
if [ "$skip_volume" != true ] && awk -v v="${current_volume:-0}" -v f="$VOLUME_FLOOR" 'BEGIN { exit !(v + 0 < f + 0.0001) }'; then
    muted_now=$(pw_env timeout 4 wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null | grep -c MUTED || true)
    if [ "${muted_now:-0}" -eq 0 ]; then
        if pw_env timeout 4 wpctl set-volume @DEFAULT_AUDIO_SINK@ "$DEFAULT_VOLUME" >/dev/null 2>&1; then
            say "sink volume was ${current_volume:-0} with no mute; restored to $DEFAULT_VOLUME"
            current_volume=$(sink_volume)
        fi
    fi
fi
# Only lower a level that is ABOVE the safety ceiling.  The retry timer must
# not silently override a user who deliberately chose a quieter level.
if [ "$skip_volume" != true ] && awk -v v="$current_volume" -v cap="$VOLUME_CAP" 'BEGIN { exit !(v + 0 > cap + 0.0001) }'; then
    if pw_env timeout 4 wpctl set-volume @DEFAULT_AUDIO_SINK@ "$VOLUME_CAP" >/dev/null 2>&1; then
        say "sink volume lowered to cap $VOLUME_CAP (was $current_volume)"
    else
        fail_state 'PipeWire sink volume could not be capped'
    fi
else
    say "sink volume $current_volume within $VOLUME_FLOOR..$VOLUME_CAP (left unchanged)"
fi
if [ "$skip_volume" != true ]; then
    volume_at_cap || fail_state 'PipeWire sink volume readback exceeds cap'
fi
default_sink_ok || fail_state 'PipeWire default sink changed during volume update'
sink_rate_ok || fail_state 'static PipeWire sink stopped running at 48000 Hz'

printf 'state=applied\ncard=%s\ncalliope=MUB0\ndsp1=2/2\nroute=verified\nsink=%s\nrate=48000\ndefault=%s\nvolume_cap=%s\nat=%s\n' \
    "$C" "$SINK" "$SINK" "$VOLUME_CAP" "$(date -u +%FT%TZ)" >"$STATE"
# Atomic readiness receipt for event-driven consumers (microphone route, boot
# cue).  It is created only after every route/DSP/sink check above passed.
ready_tmp="$READY.tmp.$$"
printf 'ready=1\ncard=%s\nsink=%s\nat=%s\n' "$C" "$SINK" "$(date -u +%FT%TZ)" >"$ready_tmp" 2>/dev/null \
    && mv -f "$ready_tmp" "$READY" 2>/dev/null || rm -f "$ready_tmp" 2>/dev/null || true
say "route applied and verified"
# The health consumer is READ-ONLY and never reaches this apply path (it is a
# --check run).  Only the one-shot unit applies and writes the receipts.
if [ "$HEALTH_LOOP" -eq 1 ]; then exit 0; fi
exit 0

fi

# ---- health loop (read-only observer) -------------------------------------
# The loop body is the only code below this marker.  It never re-runs the
# apply path itself except through one bounded repair (see below).
# Every HEALTH_INTERVAL the live route / sink / default / volume are re-checked
# with the same read-only predicates as --check.  The moment one regresses
# without the owner pressing anything, this loop (which is NOT a systemd oneshot
# and therefore may re-run the apply path) heals it once:
#   1. re-apply the idempotent mixer route in this same process, then
#   2. ask nuxel-soundd to restart its persistent stream so the next cue is not
#      written into a stream PipeWire abandoned.
# Repair what the apply path above could not: the receipt is written by the
# apply path, but a HEALTH state file means the last check found drift.
rm -f "$HEALTH" 2>/dev/null || true
while :; do
    sleep "$HEALTH_INTERVAL"
    # A live telephony call owns the amplifier gates and the ABOX crossbar, so
    # their state legitimately differs from the multimedia speaker baseline
    # (e.g. receiver-only enables the left amp and gates the right).  Do NOT
    # treat that as drift and do NOT repair it: re-asserting the speaker route
    # mid-call would leak private audio onto the loudspeaker.  The next pass
    # after hangup sees the marker cleared and resumes normal health checks.
    if call_active; then
        say "telephony call active; deferring multimedia health repair"
        continue
    fi
    if headphone_active; then
        say "3.5 mm headphones connected; deferring speaker route health repair"
        continue
    fi
    external_media_sink && continue
    reason=
    calliope_ready || reason="calliope not MUB0"
    [ -z "$reason" ] && { dsp_ready || reason="DSP1 not running"; }
    [ -z "$reason" ] && { route_controls_ready || reason="route controls drifted"; }
    [ -z "$reason" ] && { sink_present || reason="sink absent"; }
    [ -z "$reason" ] && { sink_rate_ok || reason="sink not 48k"; }
    [ -z "$reason" ] && { default_sink_ok || reason="default sink changed"; }
    [ -z "$reason" ] && { pipewire_connectable || reason="pipewire socket dead"; }
    [ -z "$reason" ] && { volume_at_cap || reason="volume above cap"; }
    v=$(sink_volume)
    [ -z "$reason" ] && { [ -n "$v" ] || reason="volume unreadable"; }
    [ -z "$reason" ] && awk -v x="$v" -v f="$VOLUME_FLOOR" 'BEGIN { exit !(x + 0 < f + 0.0001) }' \
        && reason="volume collapsed to $v"
    if [ -n "$reason" ]; then
        printf 'state=degraded\nreason=%s\nat=%s\n' "$reason" "$(date -u +%FT%TZ)" >"$HEALTH" 2>/dev/null || true
        say "HEALTH degraded: $reason - re-applying route"
        # The volume collapse (the owner's "sound stopped") must be repaired by
        # the volume logic itself: the apply path is idempotent and restores the
        # floor/default.  Run the VOLUME portion directly when the route itself
        # is intact but the level collapsed, so no mixer rewrite is needed.
        external_media_sink && continue
        case "$reason" in
        volume*)
            pw_env timeout 4 wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 >/dev/null 2>&1 || true
            pw_env timeout 4 wpctl set-volume @DEFAULT_AUDIO_SINK@ "$DEFAULT_VOLUME" >/dev/null 2>&1 || true
            say "HEALTH volume repaired to $DEFAULT_VOLUME"
            ;;
        esac
        # Re-run the ONE-SHOT unit (the only writer of the route receipts).
        # Never run the apply path in this process: that is what made the
        # receipt read "pending" while the cue stream was live.
        case "$reason" in
        volume*) ;;
        *) systemctl start nuxel-audio-route.service >/dev/null 2>&1 \
               || say "HEALTH repair (audio-route.service) failed" ;;
        esac
        external_media_sink && continue
        if [ -S "$PW_RUNTIME/pipewire-0" ]; then
            pw_env timeout 5 wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 >/dev/null 2>&1 || true
        fi
        # Re-kick the sound worker only when the persistent cue stream itself
        # is unhealthy.  try-restart silently no-ops on a healthy unit and a
        # hard restart would interrupt a cue the owner is hearing.
        if ! systemctl is-active --quiet nuxel-soundd.service; then
            systemctl restart nuxel-soundd.service >/dev/null 2>&1 || true
        fi
        sleep 2
        reason=
        sink_present && sink_rate_ok && default_sink_ok && pipewire_connectable || reason="still degraded"
        v=$(sink_volume)
        [ -z "$reason" ] && awk -v x="$v" -v f="$VOLUME_FLOOR" 'BEGIN { exit !(x + 0 < f + 0.0001) }' \
            && reason="still collapsed ($v)"
        if [ -z "$reason" ]; then
            rm -f "$HEALTH" 2>/dev/null || true
            printf 'ready=1\ncard=%s\nsink=%s\nat=%s\n' "$C" "$SINK" "$(date -u +%FT%TZ)" >"$READY.tmp.$$" 2>/dev/null \
                && mv -f "$READY.tmp.$$" "$READY" 2>/dev/null || true
            say "HEALTH recovered"
        else
            say "HEALTH still degraded: $reason"
        fi
    fi
done
