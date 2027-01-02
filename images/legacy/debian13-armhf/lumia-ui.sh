#!/bin/bash
# Operate on a trusted, offline Linux root. No target execution required.
set -euo pipefail
usage() { echo "sudo bash $0 ROOT enable USER [software|auto] | ROOT disable" >&2; exit 2; }
(( $# >= 2 )) || usage
root=$(realpath -e "$1")
[[ $EUID == 0 && $root != / ]] || usage
grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
units=$root/etc/systemd/system
drop=$units/phosh.service.d/80-nuxel-lumia.conf
report=$units/nuxel-lumia-report.service
case $2 in
disable)
  systemctl --root="$root" set-default multi-user.target
  systemctl --root="$root" disable phosh.service
  if [[ -f $report ]]; then systemctl --root="$root" disable nuxel-lumia-report.service; fi
  rm -f "$drop" "$report" "$root/usr/local/sbin/nuxel-lumia-report"
  exit 0 ;;
enable) (( $# == 3 || $# == 4 )) || usage ;;
*) usage ;;
esac
user=$3
mode=${4:-software}
[[ $user =~ ^[a-z][a-z0-9_-]{0,30}$ && ( $mode == software || $mode == auto ) ]] || usage
awk -F: -v u="$user" '$1==u && $3>=1000 && $3<65534 && $6=="/home/"u {ok=1} END{exit !ok}' "$root/etc/passwd"
[[ -d $root/home/$user && -s $root/usr/lib/systemd/system/phosh.service ]]
for cmd in phosh-session phoc capsh; do
  [[ -x $root/usr/bin/$cmd || -x $root/usr/sbin/$cmd ]] || { echo "Missing $cmd" >&2; exit 1; }
done
install -d "$units/phosh.service.d" "$root/usr/local/sbin"
cat >"$drop" <<EOF
[Service]
User=$user
Restart=no
Environment=GSK_RENDERER=cairo
EOF
if [[ -x $root/usr/bin/chvt ]]; then
  echo "ExecStopPost=-+/usr/bin/chvt 1" >>"$drop"
else
  # Older minbase images lack kbd. Stay on the active VT instead of switching.
  printf "%s\n" "TTYPath=/dev/tty1" "UtmpIdentifier=tty1" "ExecStartPost=" >>"$drop"
  printf '%s\n' '[Unit]' 'Conflicts=getty@tty1.service' 'After=getty@tty1.service' '[Service]' >>"$drop"
fi
if [[ $mode == software ]]; then
  echo 'Environment=LIBGL_ALWAYS_SOFTWARE=1 WLR_RENDERER_ALLOW_SOFTWARE=1 LP_NUM_THREADS=2' >>"$drop"
fi
cat >"$report" <<'EOF'
[Unit]
Description=Record Lumia display and USB state for offline inspection
After=systemd-udevd.service
[Service]
Type=simple
UMask=0077
ExecStart=/usr/local/sbin/nuxel-lumia-report
[Install]
WantedBy=multi-user.target
EOF
cat >"$root/usr/local/sbin/nuxel-lumia-report" <<'EOF'
#!/bin/sh
set -u
umask 077
dir=/var/log/nuxel-lumia
install -d -m700 "$dir" || exit 1
exec >"$dir/last-boot.log" 2>&1
uname -rm
cat /etc/debian_version
dpkg --print-architecture
for delay in 5 30 55; do
  sleep "$delay"
  cat /proc/uptime
  for path in /dev/dri/card* /dev/dri/render* /dev/fb* /dev/input/event* /sys/class/net/usb0; do
    if [ -e "$path" ]; then echo "$path"; fi
  done
  for path in /sys/class/drm/card*-*/status /sys/class/udc/*/state; do
    if [ -r "$path" ]; then echo "$path: $(cat "$path")"; fi
  done
  for unit in phosh saimaa-usb NetworkManager ssh; do
    echo "$unit: $(systemctl is-active "$unit")"
  done
  loginctl show-seat seat0 -p ActiveSession -p CanGraphical
  timeout 4 libinput list-devices | grep -E '^Capabilities:'
  journalctl -b -n 60 --no-pager -u phosh.service -u saimaa-usb.service + SYSLOG_IDENTIFIER=phoc
done
EOF
chmod 755 "$root/usr/local/sbin/nuxel-lumia-report"
systemctl --root="$root" enable phosh.service nuxel-lumia-report.service
systemctl --root="$root" set-default graphical.target
echo "Lab autologin enabled for $user. Keep physical control of this card."
