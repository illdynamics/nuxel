# M23B R12 build and runtime manifest

Use [R12 evidence](evidence/m23b-r12/README.md) for hashes, captures and
rollback locations. Kernel and modules remain the [R9 set](evidence/m23b-r9/README.md#installed-files)
with the R11 ISP superseded by f120071e. Only that ISP was built in R12.

| Component | Source and installation |
|---|---|
| Firefox | ff893bef run 52828975942, 157.0.1-1.fc43.nuxel.r8.1 aarch64 with nspr 4.41.0-1.fc43. Signed stock rollback retained. |
| Chrome | Unchanged 157.0.8103.50 R9 binary, normal UID 1000 profile. |
| Snapshot | System stable ea4d2863b393, UID 1000. |
| COSMIC | R9 c6484af8 bundle 140d0af7…, m23b-r9 77670cff748d, UID 1000. System current and exported desktop Exec both select m23b-r9. R11 clean CI rebuild 1eca0e54 had binary 60ddee58…, distinct from physical 7e77585d…. |
| ISP | f120071e, GCC command and verified source/header in evidence. |
| Portal and role switching | 50edb1f3 and 4c502c6f unchanged. Front JSON mirror flags d892a4f2. |
| Camera Web | d892a4f2 HTML and JS, f8cf5ba5 recording helper. |
| HTTP API and GTK | R9 merged runtime bases plus R12 edits below. The handset GTK base uses one JPEG for the view and shutter. The repository GTK uses separate branches. |

## Reproduce the two deployed merges

Use the verified R9 runtime snapshots cd383ecc… and 70fd06ea… as
inputs. On the handset these are /root/m23b-r12/api.r11 and
/root/m23b-r12/mirror/native.py.before. With copies in an empty scratch
directory, run from repository root. Verified byte-for-byte in R12.

```sh
mkdir -p "$scratch/services/nuxel-bridge/src"
cp "$scratch/api.r11" "$scratch/services/nuxel-bridge/src/api.py"
cp "$scratch/native.py.before" "$scratch/nuxel_camera_native.py"
git diff 8703713f d892a4f2 -- services/nuxel-bridge/src/api.py | (cd "$scratch" && patch -p1)
(cd "$scratch" && patch -p0) <docs/camera/evidence/m23b-r12/gtk-runtime.patch
shasum -a 256 "$scratch/services/nuxel-bridge/src/api.py" "$scratch/nuxel_camera_native.py"
```

## COSMIC packaging

[Recipe](evidence/m23b-r9/cosmic-build.sh) and
[workflow](../../.github/workflows/m23b-cosmic.yml) pin the source and patch.
With the qualified bundle already staged, select the candidate using
`flatpak make-current --system io.github.cosmic_utils.camera m23b-r9`.
Run as the session user with
`flatpak run --branch=m23b-r9 --nodevice=all --device=dri io.github.cosmic_utils.camera`.
The original stable rollback uses the same make-current command with
`stable`. The shipped XDG Pictures/Videos binds reach the user's actual
media directories. Use the public PipeWire socket only. Camera node
removal and reappearance were verified in the running app.
