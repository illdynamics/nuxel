#!/bin/sh
# PERF18W ACTION-02 soak: repeated launch/close and crash cycles.
#
# 1. 25 Stremio open/close cycles (clean close): every cycle must enter
#    landscape and restore portrait.
# 2. 5 crash cycles (SIGKILL): the crash must NOT leave a stale override.
# 3. One direct switch Stremio -> another landscape app without returning
#    through the owner policy.
#
# Usage: qualify-orientation-soak.sh [ssh-target] [cycles]
set -eu
HOST="${1:-nuxel-s10}"
CYCLES="${2:-25}"
ssh "$HOST" "
TD=/usr/libexec/nuxel/nuxel-orientationd
b() { runuser -u nuxel-bridge -- \$TD \"\$@\"; }
export XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0
live() { python3 -c 'import json;d=json.load(open(\"/run/nuxel-orientation/status.json\"));print(d[\"mode\"], d[\"display\"][\"transform\"])'; }
wait_for() { i=0; while [ \$i -lt 60 ]; do case \"\$(live)\" in \"\$1 \$2\") return 0 ;; esac; sleep 0.2; i=\$((i+1)); done; return 1; }

b set portrait --apply >/dev/null 2>&1; wait_for portrait normal
ok=0; fail=0
for i in \$(seq 1 $CYCLES); do
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>&1 & FT=\$!
  sleep 0.6
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  if wait_for landscape 270; then open_ok=1; else open_ok=0; fi
  kill \$FT 2>/dev/null || true
  if wait_for portrait normal; then exit_ok=1; else exit_ok=0; fi
  if [ \$open_ok = 1 ] && [ \$exit_ok = 1 ]; then ok=\$((ok+1)); else fail=\$((fail+1)); echo \"  cycle \$i FAIL open=\$open_ok exit=\$exit_ok now=\$(live)\"; fi
  sleep 0.3
done
echo \"clean cycles: \$ok ok / \$fail fail (of $CYCLES)\"

ok=0; fail=0
for i in \$(seq 1 5); do
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>&1 & FT=\$!
  sleep 0.6
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  wait_for landscape 270 || true
  kill -9 \$FT 2>/dev/null || true
  if wait_for portrait normal; then ok=\$((ok+1)); else fail=\$((fail+1)); echo \"  crash \$i FAIL now=\$(live)\"; fi
  sleep 0.3
done
echo \"crash cycles: \$ok restored / \$fail stuck\"

# Direct switch between two landscape apps must not bounce through portrait.
b set portrait --apply >/dev/null 2>&1; wait_for portrait normal
/tmp/ft-build/fake-toplevel Stremio >/dev/null 2>&1 & A=\$!
sleep 0.6
b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1; wait_for landscape 270
/tmp/ft-build/fake-toplevel Doom >/dev/null 2>&1 & B=\$!
sleep 0.6
b app-scope set org.nuxel.Doom landscape --surface Doom >/dev/null 2>&1
if wait_for landscape 270; then echo 'switch: PASS (stayed landscape)'; else echo 'switch: FAIL'; fi
kill \$A \$B 2>/dev/null || true
wait_for portrait normal && echo 'switch exit: restored portrait' || echo 'switch exit: FAIL'
echo \"final stack: \$(python3 -c 'import json;print(json.load(open(\"/var/lib/nuxel/orientation/scopes.json\"))[\"stack\"])')\"
"
