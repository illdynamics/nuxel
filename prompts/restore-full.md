# NUXEL — FULL STABLE STATE RECONSTRUCTION AND GUARDED LIVE RECOVERY

**Mission ID:** NUXEL-RESTORE-20261202  
**Priority:** CRITICAL  
**Repository:** https://github.com/illdynamics/nuxel  
**Target:** Samsung Galaxy S10+ / beyond2lte / SM-G975F  
**Execution mode:** Autonomous backup, Git integration, conflict resolution, on-device compilation, live deployment, reboot, regression testing and Git push.

---

# 1. PRIMARY DIRECTIVE

Stop experimental feature development immediately.

The owner's Nuxel handset was in its best working condition shortly after the successful 3.5 mm analogue headphone audio implementation.

Subsequent USB-C audio experimentation, kernel deployment and firewall changes caused numerous regressions.

A repository investigation has identified that important improvements from December 1 and December 2 were never merged into main.

PR #62 was closed without merging its 28 commits.

The USB-C audio branch was created from main, which lacked significant previously implemented functionality.

Your assignment is to reconstruct the best working Nuxel state by combining two precisely identified repository checkpoints, while retaining Nuxel Amp v0.2.7.

Before modifying anything, create a complete recovery checkpoint of the current repository and live handset, including current compiled binaries and installed production artifacts.

Then implement a verified rollback script.

Only after the backup and rollback acceptance gates pass may you proceed with the restoration.

This is an execution assignment, not a planning assignment.

---

# 2. EXACT SOURCE REFERENCES

## Base commit — Working jack audio

```text
63aede16d24663ad4773a725bd276ef7b297de9d
```

Commit description:

```text
feat(audio): 3.5mm jack audio working + amp lockscreen mission docs
```

Source:

https://github.com/illdynamics/nuxel/commit/63aede16d24663ad4773a725bd276ef7b297de9d

This MUST be the foundation of the new recovery branch.

Preserve its working analogue headphone implementation.

## Integration source — Complete PR #62 history

```text
3aa3defcc5b9acc26b873a94a8f702623f78a786
```

Commit description:

```text
feat(v0.9.7-beta): unlock edge pulse + tether/hotspot Quick Settings parity
```

Source:

https://github.com/illdynamics/nuxel/commit/3aa3defcc5b9acc26b873a94a8f702623f78a786

Original PR:

https://github.com/illdynamics/nuxel/pull/62

Original branch:

```text
cs/telephony-audio
```

PR #62 was CLOSED WITHOUT MERGING.

The final PR head includes the cumulative changes from all 28 commits.

**Do not cherry-pick only the final PR commit.**

Perform a proper three-way merge using the complete history up to the exact pinned PR head.

Resolve conflicts carefully to preserve functionality from both sides.

---

# 3. BRANCH STRATEGY

Create two new branches.

## Backup branch

```text
backup/pre-restore-20261202
```

Purpose:

- Preserve the current repository state.
- Preserve current completed source changes.
- Preserve current experimental work.
- Preserve current firewall repair work.
- Provide a repository-level recovery point.

## Restore branch

```text
restore/known-good-20261202
```

Purpose:

- Start from the exact jack audio checkpoint.
- Integrate the complete PR #62 history.
- Reconcile conflicting implementations.
- Retain Nuxel Amp v0.2.7.
- Restore working Nuxel functionality.
- Become the candidate for the next stable main branch.

Do not modify main.

Do not merge the restore branch into main.

Do not delete existing branches.

Do not force-push.

Do not reopen or merge PR #62 directly into main.

The owner will decide when the restore branch is ready to merge.

---

# 4. ABSOLUTE PROTECTION REQUIREMENTS

Preserve:

- Working 3.5 mm headphone output.
- Internal microphone.
- Existing native audio architecture.
- Cellular modem initialization.
- LTE data connectivity.
- SMS.
- Native telephony and VoLTE functionality.
- Existing telephony audio improvements.
- Wi-Fi.
- Hotspot.
- Bluetooth.
- USB tethering.
- Bluetooth tethering.
- SSH.
- ZeroTier.
- Authentication credentials.
- Existing PIN and pattern configuration.
- User data.
- Notes.
- Contacts.
- Messages.
- Call history.
- Music.
- Playlists.
- Vault and authenticator data.
- Existing recovery mechanisms.

Do not:

- Flash a kernel.
- Flash BOOT.
- Flash DTB or DTBO.
- Flash modem firmware.
- Repartition storage.
- Format the root filesystem.
- Factory-reset the device.
- Resume USB-C audio development.
- Activate an experimental USB-C kernel configuration.
- Disable SELinux or authentication.
- Disable firewalling globally.
- Introduce Android userspace dependencies.
- Replace working subsystems unnecessarily.

This is a flash-free userspace recovery mission.

An unexpected reboot into TWRP is a failure.

---

# 5. PHASE 00 — PRESERVE THE CURRENT GIT STATE

Before switching branches, fetching changes into the working tree or altering source files, inspect:

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git remote -v
git log -20 --oneline
git diff --stat
git diff --cached --stat
```

Record the exact original branch and HEAD.

Create a private local backup directory outside the repository.

Preserve:

- Staged changes.
- Unstaged changes.
- Untracked project source files.
- Relevant ignored build artifacts.
- Existing repository configuration.
- Relevant submodule state.
- Existing local commits.

Create separate patches for staged and unstaged modifications.

Create a Git bundle containing all current refs and reachable repository history:

```bash
git bundle create "$BACKUP_DIR/nuxel-pre-restore.bundle" --all
git bundle verify "$BACKUP_DIR/nuxel-pre-restore.bundle"
```

The bundle alone does not preserve uncommitted changes. Back those up separately.

Create the backup branch from the actual current HEAD.

Inspect all current modifications and commit the intended project changes to the backup branch.

Do not blindly stage private files.

Do not commit:

- Credentials.
- SSH keys.
- ZeroTier identity secrets.
- Hotspot passwords.
- Authentication secrets.
- Personal MP3/WAV files.
- Private device backups.
- Unredacted sensitive diagnostics.
- Unnecessary large binary artifacts.

Preserve excluded files securely outside Git.

Push the backup branch:

```bash
git push -u origin backup/pre-restore-20261202
```

Verify the remote branch SHA matches the local backup commit.

If the proposed branch name already exists, preserve it and create a unique timestamped branch instead.

Do not proceed until the backup branch and local backup have been verified.

---

# 6. PHASE 01 — BACK UP THE ACTUAL LIVE DEVICE

A Git branch is NOT a complete device backup.

Previous investigations demonstrated significant differences between the repository source and installed production artifacts.

Therefore, the actual currently running handset must be backed up independently.

Create a protected backup directory, for example:

```text
/var/lib/nuxel/rollback/pre-restore-20261202/
```

Create a corresponding host-side backup outside Git.

The host backup must remain accessible even if the handset fails to boot or loses network connectivity.

Inspect available storage capacity before creating large archives.

Preserve ownership, permissions, symlinks, extended attributes, ACLs and SELinux contexts where applicable.

## Back up actual installed Nuxel artifacts

Include applicable production files from:

```text
/usr/bin/
/usr/local/bin/
/usr/libexec/nuxel/
/usr/lib/nuxel/
/usr/share/nuxel/
/etc/nuxel/
/etc/systemd/system/
/usr/lib/systemd/system/
/etc/NetworkManager/
/etc/pipewire/
/etc/wireplumber/
/etc/alsa/
/etc/nftables/
/etc/dbus-1/
/usr/share/dbus-1/
```

Determine the actual Nuxel-owned files and dependencies.

Do not indiscriminately overwrite or archive unrelated system components without reason.

Specifically preserve:

- Native statusbar executable.
- Native navdock executable.
- Native Phone executable.
- Native Contacts and Messages executables.
- Radio daemon.
- Radio bridge.
- Native telephony audio components.
- Audio routing scripts.
- Sound daemon.
- USB audio helper.
- Analogue audio detection module.
- Incoming-call watcher.
- Hotspot helper.
- Hotspot systemd units.
- Tethering providers.
- Nuxel bridge.
- Security provider.
- Application launch registry.
- Edge FX assets and implementation.
- Entire deployed Home frontend.
- Service-worker files and relevant application caches.
- Firewall scripts and configuration.
- Nuxel Amp v0.2.7 installation.

Also preserve relevant configuration databases and persistent service state.

Use application-consistent backups for databases.

Do not publish private backup data.

---

# 7. PHASE 02 — PRESERVE CURRENT BUILDS AND PACKAGES

Back up existing locally compiled and installed production artifacts.

This includes:

- Native ARM64 executables.
- Shared libraries.
- Built RPM packages.
- Live deployment archives.
- Build manifests.
- Package installation receipts.
- Existing rootfs artifacts, where available.
- Current Nuxel Amp v0.2.7 RPM.
- Previously working deployment artifacts.
- Relevant prior rollback directories.

Record:

```bash
rpm -qa | sort
uname -a
git rev-parse HEAD
systemctl --failed
```

Record package versions and hashes.

Create a manifest mapping:

```text
Production path
Source path, if known
Installed SHA-256
Backup SHA-256
Owner
Group
Permissions
SELinux context
Package ownership
Related service
```

Explicitly identify live files whose hashes differ from the current repository or local build.

These differences are potentially important working changes that were never committed.

Preserve them rather than silently discarding them.

Locate any existing pre-USB-C-flash or pre-regression deployment backups.

Previous missions recorded USB-C rollback directories and a backed-up original BOOT image.

Inspect those backups without modifying or restoring them yet.

---

# 8. PHASE 03 — RECORD AND PROTECT BOOT STATE

The expected previously working kernel is:

```text
4.14.253-gf7194c1d15ed-dirty
```

A later repository commit, `f5229685`, records that the pre-USB-C kernel had already been restored.

Verify this independently.

Record:

- Running kernel version.
- Kernel configuration hash.
- Current boot partition identity.
- Current boot-image hash.
- Existing original boot-image backup hash.
- Current DTB/DTBO provenance where available.
- Current root filesystem identity.
- Available recovery access.

Read-only backups and verification are permitted.

Do not write boot partitions.

Do not assume that two kernels are identical merely because their release strings match.

If a discrepancy is discovered, report it and preserve the current boot state.

Kernel restoration is outside this mission.

The existing 3.5 mm audio implementation required no kernel changes.

---

# 9. PHASE 04 — CREATE THE ROLLBACK SCRIPT

Create the following repository file:

```text
./scripts/rollback-restore-nuxel.sh
```

The script must be functional, tested and usable independently of the restored Nuxel graphical environment.

It must not be a placeholder.

It must support an interface equivalent to:

```bash
./scripts/rollback-restore-nuxel.sh --list
./scripts/rollback-restore-nuxel.sh --verify BACKUP_ID
./scripts/rollback-restore-nuxel.sh --dry-run BACKUP_ID
./scripts/rollback-restore-nuxel.sh --apply BACKUP_ID
./scripts/rollback-restore-nuxel.sh --apply BACKUP_ID --reboot
```

Implement suitable host-side and local-device execution paths.

The script must be able to operate through the established SSH management connection or locally on the handset if networking is unavailable.

Do not require the damaged graphical shell to run.

## Required rollback behavior

- Verify backup manifest integrity.
- Verify SHA-256 of every required backup artifact.
- Verify target device identity.
- Verify sufficient available storage.
- Acquire an exclusive recovery lock.
- Display the planned restoration.
- Preserve changes made since the original backup where possible.
- Restore backed-up production files.
- Restore original ownership and permissions.
- Restore required SELinux contexts.
- Restore relevant package state.
- Restore systemd units and enablement state.
- Remove only files known to have been introduced by this recovery deployment.
- Restore firewall configuration safely.
- Restore previous service configuration.
- Restore the previous frontend bundle and associated cache version.
- Reload systemd.
- Restart appropriate affected services.
- Verify management connectivity.
- Verify restored file hashes.
- Produce a clear rollback result.
- Reboot only when explicitly requested or under the documented guarded recovery policy.

Do not erase arbitrary files.

Do not recursively restore unrelated user data over newer user changes.

Do not overwrite newer Notes, messages, contacts or authentication credentials during an ordinary userspace rollback.

Do not automatically flash a boot image.

The rollback script must distinguish between restoring userspace and performing a separate emergency boot recovery.

## Rollback acceptance

Before deploying the new recovery branch:

- Verify the backup archives.
- Test rollback argument handling.
- Test invalid backup rejection.
- Test corrupted manifest rejection.
- Test dry-run behavior.
- Test restoration into an isolated staging directory.
- Verify ownership and permission restoration.
- Verify rollback inventory completeness.
- Verify firewall rollback behavior.

Do not falsely claim full physical recovery has been rehearsed unless it actually has.

Copy the tested rollback script to the host backup and an appropriate protected device recovery location.

The script must remain accessible if the repository checkout is subsequently broken.

---

# 10. PHASE 05 — CREATE THE RESTORE BRANCH

Use the exact base SHA.

```bash
BASE_SHA=63aede16d24663ad4773a725bd276ef7b297de9d
PR62_SHA=3aa3defcc5b9acc26b873a94a8f702623f78a786

git fetch origin

git cat-file -e "${BASE_SHA}^{commit}"
git cat-file -e "${PR62_SHA}^{commit}"
```

If the PR head is not locally available, fetch the exact PR head or source branch.

Verify the fetched SHA matches the pinned expected SHA.

Do not silently substitute a newer branch HEAD.

Prefer using a separate Git worktree so the existing development checkout remains untouched.

For example:

```bash
git worktree add \
    -b restore/known-good-20261202 \
    ../nuxel-restore-20261202 \
    "$BASE_SHA"
```

Perform the remaining integration in that worktree.

Verify:

```bash
git rev-parse HEAD
git branch --show-current
```

HEAD must initially equal the exact base commit.

---

# 11. PHASE 06 — ANALYZE THE COMPLETE MERGE

Before merging, inspect:

```bash
git merge-base "$BASE_SHA" "$PR62_SHA"

git log --left-right --cherry-pick \
    --oneline "$BASE_SHA...$PR62_SHA"

git diff --stat "$BASE_SHA" "$PR62_SHA"

git diff --name-status "$BASE_SHA" "$PR62_SHA"
```

Inspect relevant changes across both histories.

The branches diverged and contain overlapping modifications.

Do not assume that Git's automatic merge result is necessarily functionally correct.

Create a component-level integration ledger.

For every important subsystem, record:

```text
Base implementation
PR #62 implementation
Current live implementation
Chosen merged implementation
Conflict resolution reasoning
Required regression tests
```

Pay particular attention to components modified by both branches.

---

# 12. PHASE 07 — MERGE THE COMPLETE PR #62 HISTORY

Perform a controlled merge:

```bash
git merge --no-ff --no-commit "$PR62_SHA"
```

If conflicts occur, inspect and resolve each conflict individually.

Never use a blanket:

```text
-X ours
-X theirs
```

Do not blindly choose the base branch for every audio-related file.

Do not blindly choose PR #62 for every networking-related file.

The correct implementation may require combining both versions.

The merge must retain both histories.

Do not squash away the provenance of the recovered changes.

Before committing, verify:

- All conflicts resolved.
- No conflict markers remain.
- No required files disappeared.
- No duplicate competing services were introduced.
- No newer working analogue audio behavior was overwritten.
- No earlier telephony improvements were lost.
- No experimental kernel changes become active.

A successful textual merge is not a successful functional integration.

---

# 13. MANDATORY FUNCTIONALITY TO RECOVER FROM PR #62

Recover the complete applicable functionality, including these verified commits:

| Commit | Required functionality |
|---|---|
| `2e58d941` | Hotspot DHCP, NAT, watchdog, boot recovery and IMS connectivity |
| `c279aa5f` | Prevent hotspot start-job deadlock |
| `c4de7fcc` | Correct AP interface creation and rfkill ordering |
| `1cfe1736` | Preserve hotspot enablement across shutdown |
| `e59eb572` | Hotspot/USB/BT statusbar icons and Edge FX improvements |
| `82ba17dd` | Correct Wi-Fi arcs and canonical topbar behavior |
| `08f5e001` | Actual LTE Quick Settings state and navdock |
| `8914cb07` | Speaker calling and unlock animation |
| `df861997` | VoLTE SIP re-registration after PDN flap |
| `19f9b9e5` | Re-arm voice capability after SIP re-registration |
| `feb674ec` | Preserve typed dialer numbers during idle refresh |
| `6115e1ad` | Dialer fixes and call audio tones |
| `8fc1968e` | Incoming-call watcher |
| `e9d403ff` | Connected call-leg controls |
| `bd8b40d4` | Authentication mode reconciliation |
| `3aa3defc` | Final Edge FX, Quick Settings and release integration |

These commits are already included in the PR head's cumulative history.

Do not cherry-pick them again unnecessarily.

Use them as functional verification references.

---

# 14. PHASE 08 — PRESERVE JACK AUDIO FROM THE BASE

The exact base commit contains the newly working analogue headphone implementation.

Inspect and reconcile at least:

```text
services/nuxel-sound/nuxel_analogue_audio.py
services/nuxel-sound/nuxel_audio_outputs.py
services/nuxel-sound/nuxel-soundd.py
services/nuxel-sound/nuxel-usb-audio
services/nuxel-s10/bin/nuxel-audio-route.sh
services/nuxel-s10/bin/nuxel-audio-status
```

Preserve:

- Analogue jack detection.
- Headphone classification.
- Correct codec routing.
- Speaker amplifier isolation.
- Internal microphone selection.
- Automatic route switching.
- Existing media playback.
- Existing call audio behavior.

The working analogue route is documented as:

```text
RDMA1/SIFS1 -> UAIF0/AIF1 -> HPOUT2L/R
```

The internal microphone must remain active when microphone-free headphones are connected.

PR #62 contains additional telephony audio changes.

Reconcile those changes without replacing the newly working analogue route.

Do not allow multiple routing authorities to compete.

Do not resume USB-C experimentation.

The USB-C kernel fragment may remain in repository history, but must not be activated by this build or deployment.

No USB-C candidate kernel shall be installed.

---

# 15. PHASE 09 — RESTORE COMPLETE HOTSPOT FUNCTIONALITY

This is one of the primary reasons for the recovery.

The base commit contains the older approximately 447-line hotspot implementation.

The PR #62 branch contains the much more developed approximately 1,074-line implementation.

Recover the complete newer hotspot behavior.

Important files include:

```text
services/nuxel-network/nuxel-hotspot.py
services/nuxel-network/nuxel-hotspot.service
services/nuxel-network/nuxel-hotspot-watchdog.service
services/nuxel-network/nuxel-hotspot-watchdog.timer
services/nuxel-bridge/src/network_manager.py
```

Also recover all associated:

- Quick Settings integration.
- Statusbar integration.
- DHCP corrections.
- NAT rules.
- Firewall exceptions.
- Boot ordering.
- Service enablement handling.
- Client monitoring.
- Deployment mappings.
- Packaging mappings.
- Automated regression tests.

Required behavior:

- Hotspot starts normally.
- Client associates.
- Client receives DHCP configuration.
- DNS works.
- Internet forwarding works.
- Hotspot survives reboot when enabled.
- Explicitly disabling hotspot persists.
- Temporary shutdown does not disable boot restoration.
- Missing upstream at initial boot is recovered automatically.
- Watchdog handles PHY reset and temporary failures.
- Existing credentials are preserved.

Do not declare success simply because hostapd starts.

Use a real client wherever available.

---

# 16. PHASE 10 — RESTORE THE EXACT WORKING NETWORK ICONS

Restore the actual PR #62 visual implementations and state contracts.

Do not redesign the icons.

## Cellular networking

Required behavior:

- Disconnected: neutral/grey signal bars with a small red cross.
- Connected: one to four green bars according to actual signal quality.
- No fabricated signal measurements.
- LTE connectivity and voice registration must not be incorrectly conflated.

Reconcile the different signal-value contracts.

The previous investigation identified a mismatch between percentage-based quality and direct 0–4 bar values.

Normalize the provider contract so all consumers agree.

## Wi-Fi

Restore:

- Four-arc signal representation.
- Correct strength levels.
- Previously working colors.
- Previously working spacing.
- Correct connected/disconnected behavior.

## Hotspot

Restore the proper broadcast-beacon icon:

- Disabled: hidden according to previous behavior.
- Enabled, zero clients: blue.
- Enabled, connected clients: green.
- Last client disconnects: blue.

## USB and Bluetooth tethering

Restore the corresponding previous statusbar glyphs and client-state behavior.

## Quick Settings

Respect the final PR #62 design:

- Quick Settings tiles follow the common enabled/accent color contract.
- Blue/green client-state colors remain on the top statusbar icons.

Do not confuse the final Quick Settings tile design with the topbar design.

Reconcile at least:

```text
pwa/nuxel-home/js/status-bar.js
pwa/nuxel-home/css/status-bar.css
pwa/nuxel-home/js/qs.js
pwa/nuxel-home/index.html
pwa/nuxel-common/statusbar-icons.js
configs/nuxel/display/statusbar-icons.json
tools/s10plus/a45/nuxel-statusbar.c
```

Include required icon assets and deployment mappings.

Ensure Home and native applications present consistent icon states.

Do not reintroduce duplicate visible topbars or navdocks.

---

# 17. PHASE 11 — RESTORE AUTHENTICATION AND EDGE FX

Preserve the actual configured pattern authentication method.

Required:

- Pattern authentication is immediately available.
- PIN fallback button is available.
- Incorrect PIN-first flickering is eliminated.
- Existing PIN and pattern credentials remain unchanged.
- Authentication remains authoritative and mandatory.

Merge the previously implemented mode reconciliation fixes.

If the merged code still renders a guessed PIN method while the security provider initializes, correct that specific behavior.

Use authoritative persisted authentication metadata.

Never expose raw credentials.

Restore the complete Edge FX unlock behavior from PR #62.

Pay attention to:

- Document-level event listeners.
- Non-bubbling CustomEvents.
- Default lifecycle preferences.
- Legacy preference documents.
- Stale display-off classes.
- Actual authoritative unlock transitions.
- Animation visibility.
- Reduced-motion behavior.

Physically verify that the owner can see the configured Edge FX animation after unlocking.

Do not trigger the animation on failed authentication.

---

# 18. PHASE 12 — RESTORE NATIVE PHONE AND TELEPHONY

Preserve the complete PR #62 telephony fixes.

Restore:

- Native Phone launch.
- Dial pad behavior.
- Clear/backspace.
- Call controls.
- Speaker routing.
- Earpiece routing.
- Incoming-call handling.
- Ring and ringback behavior.
- Call-state transitions.
- IMS re-registration.
- Voice capability recovery following PDN changes.

Previous investigation identified a specific native application identity mismatch:

```text
Frontend identity: org.nuxel.Dialer
Trusted launcher identity: nuxel-dialer
```

Verify this in the merged implementation.

If still present, normalize the trusted Phone identity correctly.

Do not disable native launch validation.

Do not globally allow unknown applications.

The following error must be eliminated:

```text
not_native_or_unknown
```

Ensure there is exactly one authoritative incoming-call watcher and one authoritative modem owner.

Both branches contain incoming-call work.

Reconcile them rather than running both implementations independently.

Do not overwrite a working radio binary with an older one simply because a source merge succeeded.

Compare source provenance, build hashes and currently deployed capabilities.

Compile the correct reconciled implementation on-device.

---

# 19. PHASE 13 — FIREWALL RECOVERY WITHOUT NEW EXPERIMENTATION

Restore the previously functional networking arrangement.

Do not undertake another firewall architecture redesign.

Previous investigation established:

- nftables filtering works on the current kernel.
- Required nftables IPv4/IPv6 NAT hooks are missing.
- Existing working LTE CLAT uses legacy NAT.
- The previous hotspot implementation used scoped legacy NAT fallback when nftables NAT was unavailable.
- Recent firewall changes blocked essential network traffic.

Preserve the previously functional compatibility arrangement:

```text
nftables:
    Filtering and supported application firewall mechanisms.

Scoped legacy NAT:
    Existing CLAT and tethering compatibility where required
    by the limitations of the current kernel.
```

This does not constitute a completed pure-nftables NAT migration.

Do not claim otherwise.

Do not disable nftables filtering.

Do not forcibly migrate NAT on a kernel that cannot support it.

Do not introduce a new kernel for firewalling during this recovery.

## Required connectivity protection

Preserve:

- Fresh SSH connections.
- Existing SSH connections.
- Authorized ZeroTier interfaces.
- LTE rmnet0 connectivity.
- IMS rmnet1 connectivity.
- Existing CLAT translation.
- Localhost provider communication.
- DHCP for hotspot.
- DHCP for USB tethering.
- DHCP for Bluetooth tethering.
- Required DNS.
- Required forwarding.

Inspect later firewall fixes individually.

In particular, prevent the historical always-active VPN rejection rule from blocking ordinary application egress when the VPN is disabled.

Preserve verified atomic firewall reload and rollback improvements if they can be integrated cleanly without expanding the recovery scope.

Do not blindly restore every later firewall experiment.

Use a timed independent firewall rollback before changing the effective ruleset.

Verify a fresh SSH connection before cancelling the rollback.

Do not rely only on an already-established SSH session.

Preserve working per-application firewall functionality where demonstrable.

If reliable per-app enforcement remains limited by the actual cgroup identity architecture, document the limitation and defer redesign.

---

# 20. PHASE 14 — PRESERVE AND INTEGRATE NUXEL AMP v0.2.7

The owner wants the newest Nuxel Amp v0.2.7 retained.

Verify the current installed package:

```bash
rpm -q nuxel-amp
rpm -V nuxel-amp
```

Locate and preserve the actual v0.2.7 RPM and corresponding source where available.

Do not rebuild an older tracked v0.2.3 source tree and accidentally overwrite v0.2.7.

Do not downgrade the application.

Preserve playlists, preferences and music.

The application upgrade/integration must remain isolated from USB-C hardware development.

Recover only the required later Amp integration fixes.

Useful references include:

```text
0a90b4a1 — Correct per-user MPRIS session bus
8cc47a4b — Live lockscreen visualizer and metadata
```

Inspect the targeted later stabilization changes for authentication visibility and asynchronous rendering.

Do not import unrelated firewall or experimental hardware changes with these fixes.

## Required Amp functionality

- Native application launches.
- MP3 playback works.
- Analogue headphones receive audio.
- Music continues in the background.
- Music continues when the display is off.
- Initial lockscreen displays the media player.
- Initial lockscreen displays live music visualizations.
- Lockscreen play/pause works.
- Media player and visualization disappear completely when PIN or pattern authentication is displayed.
- Returning to the initial lockscreen restores the player.
- Existing persistent Quick Settings player remains functional where supported.
- Existing extended-volume consent and clipping protection remain functional where supported.

Use the actual existing v0.2.7 interfaces.

Do not replace them with incompatible older implementations.

Keep one MPRIS playback authority.

Do not introduce another audio pipeline.

---

# 21. PHASE 15 — RECONCILE BUILD AND DEPLOYMENT INFRASTRUCTURE

Previous investigations demonstrated that live deployment drift contributed to the regressions.

The new merged repository must correctly package every recovered production component.

Inspect:

```text
images/s10plus/build-phone-rootfs-inside-fedora.sh
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
tools/s10plus/a43/package-live.py
```

Also inspect all active package manifests, install scripts and systemd enablement paths.

Verify that the payload contains:

- Reconciled native binaries.
- Reconciled audio helpers.
- Reconciled hotspot helper.
- Hotspot watchdog service.
- Hotspot watchdog timer.
- Correct statusbar implementation.
- Correct navdock implementation.
- Correct Home frontend.
- Required icons.
- Correct authentication implementation.
- Correct Edge FX implementation.
- Correct launcher registry.
- Correct telephony implementation.
- Correct bridge and providers.
- Correct firewall configuration.
- Compatible Amp lockscreen integration.
- Rollback script.

Check that later installation stages do not overwrite corrected artifacts with older copies.

Do not use a historical prebuilt binary merely because it exists in a release directory.

Ensure source and deployed artifacts belong to the same recovery revision.

Introduce a unique new service-worker cache namespace for the integrated recovery build.

Do not reuse either branch's old cache namespace.

Verify that the actual device loads the merged frontend rather than stale cached files.

---

# 22. PHASE 16 — OFFLINE MERGE VALIDATION

Before touching production files, run relevant regression suites from both histories.

Include:

- Jack audio tests.
- Hotspot DHCP and boot tests.
- Firewall tests.
- Statusbar icon tests.
- Wi-Fi icon tests.
- Native application registry tests.
- Authentication reconciliation tests.
- PIN fallback tests.
- Edge FX tests.
- Telephony tests.
- Incoming-call tests.
- Amp lockscreen tests.
- Service-worker tests.
- Package inclusion tests.
- Deployment mapping tests.

Run syntax checks and native compilation checks.

Inspect the full staged merge diff.

Do not remove failing tests simply to obtain green results.

Do not proceed with unresolved merge conflicts or failed critical tests.

If additional targeted corrections are required, implement them now.

---

# 23. PHASE 17 — BUILD ON THE ACTUAL DEVICE

The owner requires all affected production components to be built and deployed on the handset.

Transfer the reconciled source tree or appropriate build payload.

Use the actual on-device native toolchain.

Build all affected compiled components.

Validate interpreted components using their appropriate language tooling.

For every built artifact, record:

```text
Source revision
Build command
Build result
Artifact SHA-256
Target installation path
```

Preserve existing working build artifacts until the replacement build has succeeded.

Do not overwrite production files during an incomplete compilation.

Stage completed artifacts before installation.

Do not claim that a host-side ARM64 build satisfies the on-device compilation requirement.

If a component cannot be built on-device, report the actual blocker rather than silently substituting an old binary.

Do not build or install a new kernel.

---

# 24. PHASE 18 — GUARDED LIVE DEPLOYMENT

Before applying the recovery payload, confirm:

- Backup branch pushed.
- Host backup verified.
- Device backup verified.
- Rollback script verified.
- Existing management access works.
- Independent recovery access exists.
- Required artifacts are built.
- Required regression tests pass.
- All payload hashes match.

If any mandatory protection gate fails, do not deploy.

Deploy the reconciled userspace in controlled stages.

Suggested order:

1. Required packaging and service configuration.
2. Networking and firewall compatibility.
3. Hotspot and tethering providers.
4. Native telephony components.
5. Native shell components.
6. Home frontend and statusbar integration.
7. Authentication and Edge FX.
8. Audio routing preservation.
9. Nuxel Amp integration.

Adapt this order to actual dependency relationships.

Do not interrupt an active call.

Use atomic file replacement where applicable.

Preserve file ownership and permissions.

Apply correct SELinux contexts.

Reload systemd.

Restart only the necessary services.

Verify each stage before proceeding.

If a deployment stage breaks an existing working component, stop and repair or roll back that stage.

Do not continue stacking unverified changes.

---

# 25. PHASE 19 — VERIFY ACTUAL RUNNING ARTIFACTS

For each affected component, compare:

```text
Built artifact hash
Installed artifact hash
Running executable hash
```

Verify:

- Correct executable paths.
- Correct systemd unit paths.
- Correct active drop-ins.
- Correct package versions.
- Correct frontend assets.
- Correct service-worker cache.
- Correct application registry.
- Correct provider versions.
- Correct firewall loader.
- Correct hotspot watchdog enablement.

Inspect running processes to ensure old executables are not still active.

The actual live device must use the merged implementation.

A successful Git merge alone is not sufficient.

---

# 26. PHASE 20 — PRE-REBOOT ACCEPTANCE GATE

Before rebooting, verify:

- Fresh SSH connection works.
- ZeroTier works.
- LTE internet works.
- Wi-Fi works.
- Native Phone launches.
- Cellular registration is functional.
- Existing SMS and telephony interfaces remain available.
- Authentication works.
- Edge FX implementation is loaded.
- Correct network status icons are present.
- Hotspot starts.
- Hotspot watchdog is installed.
- DHCP and forwarding work where physical clients are available.
- Nuxel Amp v0.2.7 is installed.
- Jack audio is preserved.
- Rollback remains available.
- No new critical service failures exist.
- No boot partitions were modified.

Where physical owner confirmation is unavailable, distinguish that from a proven functional failure.

Do not fabricate PASS results.

Any confirmed critical management, boot, authentication or networking failure must be repaired before reboot.

---

# 27. PHASE 21 — PERFORM A GUARDED REBOOT

The owner explicitly authorizes a normal Nuxel reboot after deployment.

Record the current boot ID.

Prepare the independent recovery mechanism.

Where practical, implement a narrowly scoped boot-health guard that restores the pre-deployment userspace backup if critical recovery health checks fail.

The rollback mechanism must not depend entirely on the newly deployed graphical session.

Do not create a reboot loop.

Do not treat temporary LTE or hotspot initialization delays as immediate permanent failures.

Use appropriate bounded readiness checks.

Reboot normally.

After reboot, establish a new management connection.

Verify:

- Boot ID changed.
- Device booted into Nuxel.
- Correct original kernel remains running.
- Correct root filesystem remains mounted.
- Graphical session starts.
- SSH works.
- ZeroTier works.
- Native modem initializes.
- LTE reconnects.
- Required providers start.
- Firewall loads.
- Hotspot restores its enabled state.
- No unexpected recovery mode.

Unexpected TWRP is a failed reboot.

If the device becomes unbootable or critical management connectivity fails, invoke the verified recovery procedure rather than applying speculative additional changes.

---

# 28. PHASE 22 — MANDATORY POST-REBOOT TEST MATRIX

Complete the following tests after reboot.

| ID | Test |
|---|---|
| R01 | Normal Nuxel boot |
| R02 | Original kernel preserved |
| R03 | Fresh SSH connection |
| R04 | ZeroTier connectivity |
| R05 | Firewall loaded |
| R06 | LTE registration |
| R07 | LTE internet |
| R08 | Mobile icon green signal bars |
| R09 | Mobile disconnected red cross |
| R10 | Wi-Fi connectivity |
| R11 | Correct four-arc Wi-Fi icon |
| R12 | Hotspot enabled-state persistence |
| R13 | Hotspot blue icon without clients |
| R14 | Hotspot green icon with clients |
| R15 | Hotspot DHCP |
| R16 | Hotspot DNS |
| R17 | Hotspot internet forwarding |
| R18 | Hotspot watchdog operational |
| R19 | USB tethering DHCP and internet |
| R20 | Bluetooth tethering DHCP and internet |
| R21 | Pattern authentication available immediately |
| R22 | PIN fallback button |
| R23 | PIN fallback authentication |
| R24 | Visible Edge FX after unlock |
| R25 | Native Phone launches |
| R26 | Dialer digit entry and Clear/backspace |
| R27 | Existing cellular calling |
| R28 | Speaker/earpiece switching |
| R29 | SMS functionality |
| R30 | Analogue headphone detection |
| R31 | Analogue headphone playback |
| R32 | Internal microphone retained |
| R33 | Nuxel Amp v0.2.7 |
| R34 | Nuxel Amp live visualizations |
| R35 | Initial lockscreen media player |
| R36 | Initial lockscreen visualization |
| R37 | No media player during pattern/PIN entry |
| R38 | Lockscreen pause/resume |
| R39 | Screen-off music playback |
| R40 | Persistent Quick Settings media controls |
| R41 | No duplicate topbars |
| R42 | No duplicate navdocks |
| R43 | Native applications launch |
| R44 | No new critical service failures |
| R45 | All production artifact hashes verified |
| R46 | No experimental USB-C kernel deployed |
| R47 | Rollback still available |
| R48 | No unrelated functionality regressions detected |

Use actual statuses:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

Do not pre-populate PASS.

---

# 29. PHASE 23 — PHYSICAL AUDIO AND TELEPHONY TESTING

Locate the existing test track:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Play it in Nuxel Amp v0.2.7.

With the analogue headphones connected, verify:

- Clean audible playback.
- Correct output route.
- No internal speaker leakage.
- Foreground visualizations.
- Lockscreen visualizations.
- Lockscreen play/pause.
- Music during screen-off.
- Correct behavior after wake.
- Internal microphone retained.

Use the established scoped Notes confirmation mechanism where available.

Allow 30 seconds for fresh owner feedback after each applicable test.

```text
yes = PASS
no = FAIL
empty = UNCONFIRMED
```

Do not inspect unrelated private Notes.

For cellular telephony, use the authorized test number 1200 when the owner is available.

Use the existing local DTMF feedback mechanism:

```text
* = Audio confirmed working
# = Audio failure
```

Do not generate owner feedback programmatically.

Do not treat remote tones as local owner confirmation.

Do not repeatedly initiate unattended calls.

Preserve call audio routing and all existing telephony improvements.

---

# 30. PHASE 24 — HANDLE ANY REMAINING REGRESSIONS

If any required test fails:

1. Identify the actual failing component.
2. Compare the merged implementation with both original references.
3. Inspect the pre-restore live backup.
4. Identify missing or incompatible functionality.
5. Apply the smallest justified correction.
6. Build the corrected component on-device.
7. Deploy it.
8. Verify the actual installed artifact.
9. Repeat the affected tests.
10. Reboot again if persistent behavior was affected.

Do not redesign functioning components.

Do not resume USB-C development.

Do not perform unrelated performance optimization.

Do not introduce a new firewall architecture.

Do not trade a previously working feature for another feature.

If the recovery becomes worse than the starting state, invoke the verified rollback.

Preserve all diagnostic evidence.

---

# 31. PHASE 25 — DOCUMENT THE RECOVERED BASELINE

Create:

```text
docs/recovery/20261202/
├── SOURCE_REFERENCES.md
├── BACKUP_MANIFEST.md
├── BRANCH_INTEGRATION.md
├── MERGE_CONFLICTS.md
├── LIVE_DEVICE_DRIFT.md
├── JACK_AUDIO_PRESERVATION.md
├── HOTSPOT_RESTORATION.md
├── NETWORK_ICONS.md
├── AUTHENTICATION_AND_EDGE_FX.md
├── TELEPHONY_RESTORATION.md
├── FIREWALL_COMPATIBILITY.md
├── NUXEL_AMP_027.md
├── BUILD_AND_DEPLOYMENT.md
├── PRE_REBOOT_TESTS.md
├── POST_REBOOT_TESTS.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Keep documentation factual.

Record:

- Exact source SHAs.
- Common merge ancestor.
- Actual merge conflicts.
- Conflict resolution decisions.
- Files recovered from each history.
- Files preserved from the live device.
- Additional targeted corrections.
- Compiled artifacts.
- Installed artifact hashes.
- Backup identifiers.
- Rollback verification.
- Reboot evidence.
- Physical owner confirmations.
- Remaining limitations.

Do not publish backup credentials, personal information or private device files.

---

# 32. PHASE 26 — FINAL GIT COMMIT AND PUSH

Ensure the recovery branch contains the complete merge history.

Verify both required commits are ancestors of the final recovery HEAD:

```bash
git merge-base --is-ancestor \
    63aede16d24663ad4773a725bd276ef7b297de9d HEAD

git merge-base --is-ancestor \
    3aa3defcc5b9acc26b873a94a8f702623f78a786 HEAD
```

Both commands must succeed.

If the integration used a still-uncommitted merge, create the merge commit before additional follow-up commits as appropriate.

Preserve the two-parent merge provenance.

Review the final working tree:

```bash
git status --short
git diff --stat
git diff --check
```

Stage all intended completed recovery changes:

```bash
git add -A
```

Inspect staged content.

Remove any accidentally staged private backup files without deleting them from disk.

Ensure no credentials, personal music files or private device artifacts are staged.

Create a descriptive final commit, for example:

```bash
git commit -m "fix(restore): reconcile working jack audio with PR62 and restore stable Nuxel userspace"
```

Push the recovery branch:

```bash
git push -u origin restore/known-good-20261202
```

Verify:

- Recovery branch exists remotely.
- Remote SHA matches local HEAD.
- Backup branch still exists remotely.
- Both pinned source commits are ancestors.
- Actual deployed production code corresponds to the recovery revision.
- Final tests correspond to the final deployed implementation.
- Main has not been modified.
- Existing branches remain intact.

If production code changes after physical reboot verification, rebuild, redeploy and repeat the applicable acceptance tests.

Do not force-push.

Do not merge into main.

Do not enable auto-merge.

Do not create a public release.

The owner will confirm the recovered handset is in its best shape before authorizing the main merge.

---

# 33. REQUIRED FINAL REPORT

Produce a final recovery report containing:

## Git status

```text
Original branch:
Original HEAD:
Backup branch:
Backup branch SHA:
Backup push result:

Restore branch:
Base SHA:
PR62 head SHA:
Merge commit SHA:
Final restore SHA:
Restore push result:

Main modified: NO
USB-C development resumed: NO
```

## Backup and rollback

```text
Host backup path:
Device backup path:
Backup size:
Manifest verification:
Current builds backed up:
Nuxel Amp v0.2.7 backed up:
Rollback script path:
Rollback dry-run:
Isolated rollback test:
Emergency recovery instructions:
```

## Device state

```text
Nuxel version:
Kernel version:
Boot partition modified: NO
Nuxel Amp version:
Jack audio:
LTE:
SMS:
Telephony:
Wi-Fi:
Hotspot:
Hotspot reboot persistence:
USB tethering:
Bluetooth tethering:
SSH:
ZeroTier:
Firewall backend:
Pattern authentication:
PIN fallback:
Edge FX:
Mobile icon:
Wi-Fi icon:
Hotspot icon:
Lockscreen media player:
Lockscreen visualizer:
Screen-off playback:
Final reboot:
```

## Recovery result table

For every required component, include:

- Source of restored functionality.
- Fixed or not fixed.
- Build status.
- Deployment status.
- Post-reboot status.
- Physical verification status.
- Remaining limitations.

## WoNQ sQore

Provide evidence-based completion scores:

```text
Repository backup: 0–100%
Live device backup: 0–100%
Rollback readiness: 0–100%
Merge completeness: 0–100%
Jack audio preservation: 0–100%
Telephony restoration: 0–100%
LTE restoration: 0–100%
Hotspot restoration: 0–100%
Networking icons: 0–100%
Authentication: 0–100%
Edge FX: 0–100%
Nuxel Amp integration: 0–100%
Firewall compatibility: 0–100%
Build and deployment: 0–100%
Post-reboot verification: 0–100%
Overall recovery: 0–100%
```

Use exactly one final mission status:

```text
BLOCKED_BACKUP_INCOMPLETE
BLOCKED_MERGE_INCOMPLETE
BLOCKED_BUILD_FAILED
DEPLOYMENT_FAILED_ROLLED_BACK
POST_REBOOT_VERIFICATION_FAILED
RESTORE_DEPLOYED_VERIFICATION_PENDING
RESTORE_BRANCH_READY_FOR_OWNER_ACCEPTANCE
```

Only use the final status when the required recovery work is complete, the device boots normally and the restore branch has been successfully pushed.

Do not claim owner acceptance before it has actually been given.

---

# 34. FINAL EXECUTION DIRECTIVE

Begin immediately.

First preserve the complete current repository state.

Create and push the backup branch.

Back up the actual live device.

Back up all current builds, installed binaries, configurations, services and Nuxel Amp v0.2.7.

Verify the host-side and device-side backups.

Implement and test:

```text
./scripts/rollback-restore-nuxel.sh
```

Then create:

```text
restore/known-good-20261202
```

Use this exact base:

```text
63aede16d24663ad4773a725bd276ef7b297de9d
```

Merge the complete history of PR #62 through this exact head:

```text
3aa3defcc5b9acc26b873a94a8f702623f78a786
```

Preserve the working jack audio.

Recover the complete hotspot implementation.

Recover the previously working icons.

Recover Wi-Fi, LTE, telephony and tethering improvements.

Recover authentication and Edge FX.

Retain Nuxel Amp v0.2.7.

Repair only required integration defects.

Do not continue USB-C audio development.

Do not flash anything.

Build the recovered components on the handset.

Deploy all recovered production components live.

Verify actual production artifact hashes.

Reboot normally into Nuxel.

Verify all required functionality after reboot.

If necessary, repair and retest.

If necessary, use the verified rollback.

Git add, commit and push the complete recovery branch.

Leave main untouched.

Present the recovered device to the owner for final acceptance.

**BACK UP FIRST. MERGE BOTH HISTORIES. RESTORE WHAT WORKED. PRESERVE JACK AUDIO. KEEP AMP 0.2.7. NO USB-C EXPERIMENTS. NO FLASHING. BUILD. DEPLOY. REBOOT. VERIFY. COMMIT. PUSH.**

Begin execution now.

# END OF MISSION NUXEL-RESTORE-20261202

you can connect to nuxel over root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa, fix all these issues and do not stop until you confirmed all back working...

DO reboot to verify persistence
