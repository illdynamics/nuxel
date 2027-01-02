# shellcheck shell=bash
archive=nuxel-debian13-armhf-rootfs.tar.xz
awk -v root="$root" '$5 == root || index($5, root "/") == 1 {exit 1}' /proc/self/mountinfo
pass G21
# Verify init and the hard-float loader from inside the untouched image.
target test -x /sbin/init
target test -x /lib/ld-linux-armhf.so.3
[[ ! -e $root/usr/bin/qemu-arm-static ]]
pass G02
# Install on the clean tree BEFORE snapshotting. No provisioning or lab
# settings until the disposable extraction below.
overlay=nuxel-graphical-overlay-armhf.tar.xz
bash package-home-r4.sh "$out" r6
bash package-apps-r7.sh "$out"
bash package-graphical.sh "$out"
cp ../../../docs/legacy/graphical.md "$out/"
tar -C "$root" --keep-old-files --numeric-owner -xJf "$out/$overlay"
size=$(du -sb "$root" | cut -f1)
tar --numeric-owner --sort=name --xattrs --acls --clamp-mtime --mtime="@$SOURCE_DATE_EPOCH" -C "$root" -cf "$work/root.tar" .
raw=$(stat -c %s "$work/root.tar")
root=$work/extracted
mkdir "$root"
tar --numeric-owner --xattrs --xattrs-include='*' --acls -C "$root" -xf "$work/root.tar"
tar -C "$root" -df "$work/root.tar"
pass G19
# Only the extracted copy receives test credentials.
source validate.sh
# Verify the integrated installation before adding historical profiles.
target test -x /usr/bin/wpctl
target /usr/lib/nuxel-home-r6/home.py --check
cp ../../../docs/legacy/home-r6.md "$out/"
echo 'PASS R6 ARMHF Home overlay'
target /usr/lib/nuxel-apps-r7/apps.py --check
target env XDG_DATA_DIRS=/usr/share python3 -c '
import sys
sys.path.insert(0, "/usr/lib/nuxel-home-r6")
from gi.repository import Gio
import home
expected = {"org.nuxel.LegacyR7." + name + ".desktop" for name in
            ("Calculator", "Notes", "Contacts", "Files", "Settings", "Browser")}
found = {app.id for app in home.installed(Gio)}
assert expected <= found, expected - found
assert "org.nuxel.HomeLegacyR6.desktop" in {i.get_id() for i in Gio.AppInfo.get_all() if i.should_show()}
'
cp ../../../docs/legacy/apps-r7.md "$out/"
echo 'PASS R7 ARMHF imports and R6 discovery'
echo 'PASS integrated graphical overlay and seven launchers'
for profile in r4 r5; do
  bash package-home-r4.sh "$out" "$profile"
  tar -C "$root" --keep-old-files -xJf "$out/nuxel-home-$profile-armhf.tar.xz"
  target "/usr/lib/nuxel-home-$profile/home.py" --check
  cp "../../../docs/legacy/home-$profile.md" "$out/"
  echo "PASS ${profile^^} ARMHF Home overlay"
done
xz -T2 -4 -c "$work/root.tar" >"$out/$archive"
xz -t "$out/$archive"
cp provision.sh lumia-preflight.sh lumia-ui.sh "$out/"
cp ../../../docs/legacy/lumia-handover.md "$out/lumia-quickstart.md"
cd "$out"
jq -n --arg revision "$REVISION" --argjson size "$size" --arg kernel "$(uname -sr)" \
  --arg tools "$(dpkg-query -W mmdebstrap tar xz-utils)" --argjson bytes "$(stat -c %s "$archive")" --argjson tar "$raw" \
  '{revision:$revision,filesystem_apparent_bytes:$size,distribution:"Debian 13 trixie",architecture:"armhf",host:$kernel,tools:$tools,compressed_bytes:$bytes,tar_bytes:$tar,limitations:"Userspace only. No kernel, VM boot or hardware qualification."}' >build-information.json
sha256sum "$archive" "$overlay" nuxel-home-{r4,r5,r6}-armhf.tar.xz nuxel-apps-r7-armhf.tar.xz >SHA256SUMS
sha256sum -c SHA256SUMS
pass G22
cmp lumia-quickstart.md "$root/usr/share/doc/nuxel/lumia-quickstart.md"
pass G25
# Import the host-side checks only when provided by the workflow.
if [[ -f /src/gates.log ]]; then
  awk '/^PASS G26$/ {print $2}' /src/gates.log >>"$work/gates"
fi
jq -Rn '[inputs] as $done | [range(1;27) |
  ("G"+(if .<10 then "0" else "" end)+tostring) as $gate |
  {key:$gate,value:(if $done | index($gate) then "PASS" else "NOT RUN" end)}] |
  from_entries' <"$work/gates" >validation-results.json
if [[ -f /src/gates.log ]]; then
  jq -e 'length == 26 and all(.[]; . == "PASS")' validation-results.json
fi
sha256sum *.txt *.json *.md *.sh >>SHA256SUMS
sha256sum -c SHA256SUMS
