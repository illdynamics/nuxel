# shellcheck shell=bash
archive=nuxel-debian13-armhf-rootfs.tar.xz
awk -v root="$root" '$5 == root || index($5, root "/") == 1 {exit 1}' /proc/self/mountinfo
pass G21
pass G02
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
# Exercise the separate R4 overlay only on the disposable extracted copy.
bash package-home-r4.sh "$out"
tar -C "$root" --keep-old-files -xJf "$out/nuxel-home-r4-armhf.tar.xz"
target /usr/lib/nuxel-home-r4/home.py --check
cp ../../../docs/legacy/home-r4.md "$out/"
echo 'PASS R4 ARMHF Home overlay'
bash package-home-r4.sh "$out" r5
tar -C "$root" --keep-old-files -xJf "$out/nuxel-home-r5-armhf.tar.xz"
target /usr/lib/nuxel-home-r5/home.py --check
target test -x /usr/bin/wpctl
cp ../../../docs/legacy/home-r5.md "$out/"
echo 'PASS R5 ARMHF Home overlay'
xz -T2 -4 -c "$work/root.tar" >"$out/$archive"
xz -t "$out/$archive"
cp provision.sh lumia-preflight.sh lumia-ui.sh "$out/"
cp ../../../docs/legacy/lumia-handover.md "$out/lumia-quickstart.md"
cd "$out"
jq -n --arg revision "$REVISION" --argjson size "$size" --arg kernel "$(uname -sr)" \
  --arg tools "$(dpkg-query -W mmdebstrap tar xz-utils)" --argjson bytes "$(stat -c %s "$archive")" --argjson tar "$raw" \
  '{revision:$revision,filesystem_apparent_bytes:$size,distribution:"Debian 13 trixie",architecture:"armhf",host:$kernel,tools:$tools,compressed_bytes:$bytes,tar_bytes:$tar,limitations:"Userspace only. No kernel, VM boot or hardware qualification."}' >build-information.json
sha256sum "$archive" nuxel-home-r4-armhf.tar.xz nuxel-home-r5-armhf.tar.xz >SHA256SUMS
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
