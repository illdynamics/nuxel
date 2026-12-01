#!/bin/bash
TARGET=$(md5sum /usr/libexec/nuxel/nuxel-radiod | awk '{print $1}')
echo "installed md5=$TARGET"
for d in /root/nx-radio-build /root/nuxel-build/final /root/nuxel-build /root/nx-radio-full /var/lib/nuxel/src/s5000ap-05 /var/tmp/nuxel-endgame/s5000ap-05 /var/tmp/nuxel-volte-build/s5000ap-05 /var/tmp/r30/src-upload/tools/s10plus/s5000ap-05; do
  [ -d "$d" ] || continue
  b="$d/nuxel-radiod"
  [ -f "$b" ] && echo "$(md5sum "$b" | awk '{print $1}')  $b"
done
echo "--- radiod.c mtimes for candidate dirs ---"
for d in /root/nx-radio-build /root/nuxel-build/final /root/nuxel-build /root/nx-radio-full /var/lib/nuxel/src/s5000ap-05 /var/tmp/nuxel-endgame/s5000ap-05 /var/tmp/nuxel-volte-build/s5000ap-05; do
  [ -f "$d/src/radiod.c" ] && ls -la --time-style=+%F_%T "$d/src/radiod.c"
done
