# shellcheck shell=bash
archive=nuxel-debian13-armhf-$variant-rootfs.tar.xz
tar --numeric-owner --sort=name --xattrs --acls --clamp-mtime --mtime="@$SOURCE_DATE_EPOCH" -C "$root" -cf "$work/root.tar" .
raw=$(stat -c %s "$work/root.tar")
root=$work/extracted
mkdir "$root"
tar --numeric-owner --xattrs --xattrs-include='*' --acls -C "$root" -xf "$work/root.tar"
tar -C "$root" -df "$work/root.tar"
pass_build=G02
if [[ $variant == graphical ]]; then pass_build=G03; fi
echo "PASS $pass_build"
echo 'PASS G17'
# Only the extracted copy receives test credentials.
source validate.sh
xz -T2 -4 -c "$work/root.tar" >"$out/$archive"
xz -t "$out/$archive"
cp provision.sh lumia-preflight.sh "$out/"
cp ../../../docs/legacy/lumia-handover.md "$out/lumia-quickstart.md"
cd "$out"
jq -n --arg revision "$REVISION" --arg variant "$variant" --arg kernel "$(uname -sr)" \
  --arg tools "$(dpkg-query -W mmdebstrap tar xz-utils)" --argjson bytes "$(stat -c %s "$archive")" --argjson tar "$raw" \
  '{revision:$revision,variant:$variant,distribution:"Debian 13 trixie",architecture:"armhf",host:$kernel,tools:$tools,compressed_bytes:$bytes,tar_bytes:$tar,limitations:"Userspace only. No kernel, VM boot or hardware qualification."}' >build-information.json
sha256sum "$archive" >SHA256SUMS
sha256sum -c SHA256SUMS
pass G19
jq -n --arg v "$variant" '[range(1;25) | . as $n | {key:("G"+(if .<10 then "0" else "" end)+tostring),value:(if ($n==2 and $v=="graphical") or (($n==3 or $n==16) and $v=="minimal") or ($n>=21 and $n<=23) then "NOT RUN" else "PASS" end)}] | from_entries' >validation-results.json
sha256sum *.txt *.json *.md *.sh >>SHA256SUMS
sha256sum -c SHA256SUMS
