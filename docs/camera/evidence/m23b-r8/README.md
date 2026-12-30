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
