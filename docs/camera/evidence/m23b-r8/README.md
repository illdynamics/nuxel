# R8 Firefox build input · unbuilt

Installed Fedora 43 aarch64 firefox-157.0.1-1.fc43, libxul.so SHA256
690a871da5b99163bf0f3d48b4f84ee848212b1477b3c5a55ef1f1394ade4338.
The [R7 trace](../../mission23b-r7-checkpoint.md) places StopCapture inside
hook removal while OnStreamProcess takes the checker at line 428. PipeWire
1.4.11 stream.c lines 440–447 and 1735–1766 dispatch the saved process
callback and clear it by blocking data-loop invocation on listener removal.
Moving removal ahead of the checker leaves the object and stream alive during
drain. Assumes successful invocation. Both process and teardown checks remain.
No proof yet against a live stop, callback reentry or another race.

Fedora f43 dist-git 1465e7dfc36e96ec3825c12f3dbed41c426e080d
(157.0.1) and 0f14f59c4aaca6ab770c37f8b4ed6d38fffb1a8c
(161.0) have no spec patch for this teardown. The stored stride patch
does not implement it. Both R7 release source files accepted the candidate
and produced remove → checker → destroy at lines 266/269/271. The spec
delta applied to 157 and matched the intended versioned recipe byte for byte.
No full source extraction, RPM build or installation.

Start from the repository root on an authorized native Fedora ARM64 builder
with fedpkg and mock configured for Fedora 43. Use an empty working directory
for the clone. Retain the signed original RPM before an upgrade.

```sh
set -eu
evidence="$PWD/docs/camera/evidence"
git clone -b f43 https://src.fedoraproject.org/rpms/firefox.git firefox-r8
cd firefox-r8
git switch --detach 1465e7dfc36e96ec3825c12f3dbed41c426e080d
fedpkg --release f43 sources
cp "$evidence/m23b-r7/firefox-stop-candidate.patch" .
patch -p1 < "$evidence/m23b-r8/firefox.spec.patch"
fedpkg --release f43 srpm
mock -r fedora-43-aarch64 --rebuild firefox-157.0.1-1.fc43.nuxel.r8.1.src.rpm
```

[Mozilla Linux build requirements](https://source.firefox.dev/docs/setup/linux_build.html)
give a 30 GB free floor for a source build. Allow additional room for mock,
dependencies, PGO, RPMs and logs. Actual peak unknown. Mac 6.8 GiB,
handset 11 GiB, only internal Mac volume, no matching object tree or registered
repository runner. R7 downloads together occupy under 230 MiB. No cache purge.

## Rollback and runtime manifest

Recovered /root/m23b-r8/firefox-157.0.1-1.fc43.aarch64.rpm from the
[Fedora Koji build](https://kojipkgs.fedoraproject.org/packages/firefox/157.0.1/1.fc43/).
Combined aarch64 payload with its matching data/sigcache/31645531/aarch64
signature header. rpmkeys -Kv verified key C6E7F081CF80E13146676E88829B606631645531
and both SHA256 digests. rpm -qp --dump matched rpm -q --dump firefox.
RPM SHA256 c29695e35d7a6ee97ccc63886437321c313c7d9625ec7ca8a60e129f959eefc0.
R5 core hash still matches R7. No browser package changed.

The nine R7 artifacts matched at entry. Additional device SHA256 values follow.

| Artifact | SHA256 |
|---|---|
| /usr/lib/nuxel/nuxel-bridge/api.py before | 4b58fd32a0f47498fecee76a4ca2f8a247cd9e537ea4f49f61762977c401d59d |
| api.py after | 8fd07788f1a70144da35f005a758bee44ffb22fbaf5962a3b4c9bac389e6fe80 |
| bridge.py | 21e3b7532f80c196822d06f95b804bbda78749c65009ab0b21ea23d57cb0cf9f |
| camera-gallery/js/camera.js | f76a22ca90de6fe3b8d18a2e9b1089d22567c38f43860fd6b485c6c7d2ca888e |
| nuxel-camera-preview-stream.py | 994ebde20b954ccf717c22b1643e79709aadc3fba561d97328bc698edf89afbc |
| nuxel_camera_native.py | 806cb51d6f7b72d8315c7adce40678708a5a46b5599458eb0ece948f70e24fc0 |
| /opt/google/chrome/chrome 157.0.8103.50 | 65eab00291754ed6202768bef157dde14215c5dd4ea2e48d7a0738706ad0e388 |

Flatpak commits Snapshot ea4d2863b3936e46ae3706adedbf5bf5f02e6be2ec9b68e65c0fc97f567994fe
and COSMIC c290b236dd354eb6db1e76830578d545df152d78448e7261eafc44f86d00a906.
To reproduce the camera-only HTTP repair insert the f1a1f19c api.py section
from def _query_session_token up to but excluding def _send_storage_thumbnail
immediately before def _send_storage_thumbnail in /root/m23b-r8/api.orig,
including indentation. Restart nuxel-http-bridge. The deployed bridge.py,
camera.js and surrounding api.py differ from branch source. Preserve the
non-camera runtime changes. Whole-file parity remains unverified.
