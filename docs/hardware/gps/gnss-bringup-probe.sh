#!/usr/bin/env bash
# Passive GNSS/SSP snapshot; no hardware trial is authorized by this script.
# The historical probe toggled GPS_PWR_EN and enable_irq. Do not reproduce it.
# Do not read factory test/reset attributes: sysfs show handlers can have
# side effects. Do not open BBD character devices or start/stop services.
set -u

RAIL=/sys/devices/virtual/sec/gps/GPS_PWR_EN/value
SSP=/sys/devices/virtual/sensors/ssp_sensor
snapshot() {
    local label="$1" path="$2" value
    if [ -r "$path" ] && value=$(cat -- "$path" 2>/dev/null); then
        printf '%s: %s\n' "$label" "$value"
    else
        printf '%s: unavailable\n' "$label"
    fi
}

echo '=== PASSIVE SNAPSHOT (no device I/O, no power or reset operation) ==='
uname -r
snapshot 'board' /proc/device-tree/model
snapshot 'GPS_PWR_EN' "$RAIL"
snapshot 'hub diagnostic' "$SSP/nuxel_hub_diag"
for node in /dev/ttyBCM /dev/bbd_patch /dev/bbd_control /dev/bbd_sensor /dev/bbd_urgent_patch; do
    if [ -e "$node" ]; then
        printf '%s present (not opened)\n' "$node"
    else
        printf '%s missing\n' "$node"
    fi
done
if [ -L /sys/bus/spi/devices/spi17.0/driver ]; then
    readlink /sys/bus/spi/devices/spi17.0/driver
fi
if command -v systemctl >/dev/null 2>&1; then
    systemctl show --no-pager -p Id -p ActiveState -p SubState -p UnitFileState \
        nuxel-gnss-lhd.service nuxel-geoclue-source-config.path geoclue.service || true
fi
echo '=== existing kernel messages (no new factory test) ==='
dmesg 2>/dev/null | grep -E 'SSPBBD|lhd is NULL|chip ID retry|fail to initialize mcu|MCU Bin is crashed' | tail -20 || true
echo 'RESULT: snapshot only; no ROM identity, firmware execution, or fix asserted.'
