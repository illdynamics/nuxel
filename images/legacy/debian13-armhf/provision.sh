#!/bin/bash
set -euo pipefail
usage() { echo "sudo bash $0 ROOT USER [--sudo] [--key FILE] [--ssh]" >&2; exit 2; }
(( $# >= 2 )) || usage
root=$(realpath -e "$1")
user=$2
shift 2
[[ $EUID == 0 && $root != / && $user =~ ^[a-z][a-z0-9_-]{0,30}$ ]] || usage
grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
admin=no ssh=no key=
while (($#)); do
  case $1 in
    --sudo) admin=yes ;;
    --ssh) ssh=yes ;;
    --key) key=$(realpath -e "$2"); shift ;;
    *) usage ;;
  esac
  shift
done
[[ $ssh == no || -n $key ]] || usage
if [[ -n $key ]]; then
  [[ $(awk 'END{print NR}' "$key") == 1 ]]
  grep -Eq '^(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp[0-9]+) ' "$key"
  ssh-keygen -lf "$key" >/dev/null
fi
run() { chroot "$root" "$@"; }
[[ $(run dpkg --print-architecture) == armhf ]]
run useradd -m -U -s /bin/bash -G netdev,audio,video "$user"
# Interactive passwd uses the controlling terminal. For automation accept a secret on stdin.
if [[ -t 0 ]]; then
  run passwd "$user"
else
  IFS= read -r secret
  [[ -n $secret ]]
  printf '%s:%s\n' "$user" "$secret" | run chpasswd
  unset secret
fi
if [[ $admin == yes ]]; then run usermod -aG sudo "$user"; fi
if [[ -n $key ]]; then
  dir=/home/$user/.ssh
  run install -d -m700 -o "$user" -g "$user" "$dir"
  touch "$root$dir/authorized_keys"
  run chmod 600 "$dir/authorized_keys"
  run chown "$user:$user" "$dir/authorized_keys"
  cat "$key" >"$root$dir/authorized_keys"
fi
if [[ $ssh == yes ]]; then systemctl --root="$root" enable ssh.service; fi
