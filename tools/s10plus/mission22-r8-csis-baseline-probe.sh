#!/bin/bash
# Bounded, device-side receiver probe. Candidate is never installed on disk.
# This is an eight-frame rear-main baseline test, not A06 qualification.
set -euo pipefail

[[ ${1:-} == --exclusive-handover && $# == 3 ]] || {
    echo 'usage: probe --exclusive-handover CANDIDATE_KO RAWCAP' >&2; exit 2;
}
candidate=$2
rawcap=$3
moddir=/lib/modules/$(uname -r)/extra
boot=$(cat /proc/sys/kernel/random/boot_id)
expected_cis=c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623
expected_csis=29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f
[[ $(id -u) == 0 && -f $candidate && -x $rawcap ]] || exit 2
[[ $(systemctl is-active nuxel-camera-provider.service) == active ]] || exit 2
[[ $(sha256sum "$moddir/s5k-cis.ko" | cut -d' ' -f1) == "$expected_cis" ]] || exit 2
[[ $(sha256sum "$moddir/exynos9820-csis.ko" | cut -d' ' -f1) == "$expected_csis" ]] || exit 2
[[ $(modinfo -F vermagic "$candidate") == "$(modinfo -F vermagic "$moddir/exynos9820-csis.ko")" ]] || exit 2
for t in /sys/class/thermal/thermal_zone*/temp; do
    [[ $(cat "$t") -lt 75000 ]] || { echo "thermal preflight $t" >&2; exit 2; }
done

changed=0
restore() {
    rc=$?
    trap - EXIT INT TERM
    set +e
    cis_rc=0; csis_rc=0
    if ((changed)); then
        rmmod exynos9820_csis 2>/dev/null
        for d in /sys/bus/i2c/drivers/s5k-cis/[0-9]*-[0-9]*; do
            [[ -e $d ]] && printf '%s' "${d##*/}" > /sys/bus/i2c/drivers/s5k-cis/unbind 2>/dev/null
        done
        rmmod s5k_cis 2>/dev/null
        insmod "$moddir/s5k-cis.ko" rear_only=1 rear_extra=1 rear_tele=1 \
            front_main=1 front_aux=1 rear_main_60=0 maximum_modes=0
        cis_rc=$?
        insmod "$moddir/exynos9820-csis.ko"
        csis_rc=$?
    fi
    systemctl start nuxel-camera-provider.service
    provider_rc=$?
    test "$(cat /proc/sys/kernel/random/boot_id)" = "$boot"
    boot_rc=$?
    printf 'restore test_rc=%s cis_rc=%s csis_rc=%s provider_rc=%s boot_rc=%s gate=%s cma_kb=%s\n' \
        "$rc" "$cis_rc" "$csis_rc" "$provider_rc" "$boot_rc" \
        "$(cat /sys/module/s5k_cis/parameters/rear_main_60 2>/dev/null)" \
        "$(awk '/^CmaFree:/ {print $2}' /proc/meminfo)"
    if ((cis_rc || csis_rc || provider_rc || boot_rc)); then exit 1; fi
    exit "$rc"
}
trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

systemctl stop nuxel-camera-provider.service
if fuser /dev/video0 /dev/video1 /dev/video2 /dev/video3 2>/dev/null; then
    echo 'camera node still owned after provider stop' >&2; exit 2
fi
cma=$(awk '/^CmaFree:/ {print $2}' /proc/meminfo)
(( cma >= 16384 )) || { echo "CMA preflight $cma kB" >&2; exit 2; }
rmmod exynos9820_csis
changed=1
for d in /sys/bus/i2c/drivers/s5k-cis/[0-9]*-[0-9]*; do
    [[ -e $d ]] && printf '%s' "${d##*/}" > /sys/bus/i2c/drivers/s5k-cis/unbind
done
rmmod s5k_cis
insmod "$moddir/s5k-cis.ko" rear_only=1 rear_extra=1 rear_tele=1 \
    front_main=1 front_aux=1 rear_main_60=0 maximum_modes=0
insmod "$candidate"
sleep 1
sensor=''
csis=''
for p in /sys/class/video4linux/v4l-subdev*/name; do
    name=$(cat "$p")
    if [[ $name == 's5k2l4 0-0010' ]]; then sensor=/dev/"$(basename "${p%/name}")"; fi
    if [[ $name == 'csis-17030000.camera-csis' ]]; then csis=/dev/"$(basename "${p%/name}")"; fi
done
[[ -n $sensor && -n $csis ]] || { echo 'rear-main subdevices unavailable' >&2; exit 2; }
/root/cam-m07-final/subfmt set "$sensor" 2016 1512 0x300a
/root/cam-m07-final/subfmt set "$csis" 2016 1512 0x300a
/root/cam-m07-final/vfmt set /dev/video0 2016 1512 BA10
rawout=$(timeout -s TERM 20 "$rawcap" 8 4 /dev/video0 4 1)
printf '%s\n' "$rawout"
for token in 'measured=8' 'timeouts=0' 'badbuf=0' 'errbuf=0' 'gaps_steady=0' 'distinct_first64=8'; do
    [[ $rawout == *"$token"* ]] || { echo "RAW gate failed: $token" >&2; exit 1; }
done
receiver=$(head -1 /sys/kernel/debug/17030000.camera-csis/regs)
printf 'receiver: %s\n' "$receiver"
[[ $receiver == *'dma_errors=0'* && $receiver == *'receiver_errors=0'* ]] || exit 1
[[ $(cat /proc/sys/kernel/random/boot_id) == "$boot" ]] || exit 1
