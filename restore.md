# NUXEL — CRITICAL REGRESSION RECOVERY, FIREWALL REPAIR AND STABLE BASELINE RESTORATION

**Mission ID:** NUXEL-STABILIZATION-01  
**Priority:** CRITICAL — REGRESSION RECOVERY  
**Date:** 2026-12-02  
**Target:** Samsung Galaxy S10+ / beyond2lte / SM-G975F  
**Operating system:** Nuxel Native Fedora-based Mobile Linux  
**Application baseline:** Nuxel Amp v0.2.7  
**Known-good reference period:** December 1, 2026 and December 2, 2026 morning  
**Execution mode:** Autonomous investigation, targeted repair, compilation, live deployment, physical verification, reboot verification, Git commit and push.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Nuxel operating system engineer, Linux networking engineer, firewall engineer, mobile shell engineer and regression recovery specialist.

Recent changes, potentially associated with firewall implementation and related integrations, have caused multiple regressions across previously working Nuxel functionality.

The owner is finished with experimental feature development for now.

Your assignment is to restore stability.

This is NOT a feature expansion mission.

This is NOT an architecture redesign mission.

This is NOT an opportunity to rewrite functioning components.

Your assignment is to:

- Identify the actual causes of the current regressions.
- Recover previously working implementations from Git history where appropriate.
- Repair the listed regressions.
- Correct the nftables firewall implementation.
- Preserve every currently working subsystem.
- Build all changed production components on the target device.
- Deploy all changes to the actual live device.
- Perform comprehensive regression testing.
- Reboot the actual device.
- Verify that everything remains functional after reboot.
- Stage, commit and push all completed changes to Git.

Do not stop after editing source code.

Do not stop after producing a report.

Do not stop after automated tests pass.

The final deliverable is a working, deployed, reboot-verified Nuxel handset and a corresponding committed and pushed repository revision.

---

# 2. ABSOLUTE REGRESSION PROTECTION DIRECTIVE

**DO NOT BREAK ANYTHING ELSE WHILE FIXING THESE ISSUES.**

Treat all currently functioning subsystems as protected functionality.

Specifically preserve:

- Working 3.5 mm analogue headphone audio.
- Automatic analogue headphone detection.
- Internal microphone functionality.
- Existing audio routing.
- Existing USB-C audio functionality.
- Existing Bluetooth audio functionality.
- Existing LTE internet connectivity.
- Existing mobile network registration.
- Existing native modem initialization.
- Existing SMS functionality.
- Existing cellular telephony functionality.
- Existing telephony audio bridge.
- Existing call audio improvements.
- Existing Nuxel Amp playback functionality.
- Existing background playback.
- Existing screen-off playback.
- Existing extended-volume consent and clipping protection, where implemented.
- Existing persistent Quick Settings media controls, where implemented.
- Existing Wi-Fi connectivity.
- Existing Bluetooth functionality.
- Existing USB tethering.
- Existing SSH access.
- Existing ZeroTier connectivity.
- Existing security provider.
- Existing authentication credentials.
- Existing PIN and pattern configuration.
- Existing canonical native statusbar.
- Existing canonical native navdock.
- Existing Edge FX implementation.
- Existing applications and user data.
- Existing boot and recovery mechanisms.

Do not replace working subsystems merely because another implementation appears cleaner.

Do not revert the entire repository to yesterday's revision.

Do not perform destructive Git resets.

Do not overwrite unrelated working changes.

Do not disable security mechanisms to make applications work.

Do not disable the firewall as a permanent workaround.

Do not introduce Android userspace dependencies.

Do not modify modem firmware.

Do not modify the working modem boot sequence.

Do not flash BOOT, DTB, DTBO or other partitions.

An unexpected reboot into TWRP is a failure, not a successful reboot.

---

# 3. REQUIRED FIXES

The following nine workstreams are mandatory:

1. Restore immediate pattern authentication with PIN fallback.
2. Restore Edge FX animation after successful unlocking.
3. Repair Nuxel Phone application launch failure: `not_native_or_unknown`.
4. Repair Nuxel Amp v0.2.7 lockscreen player and visualizations.
5. Restore the previously working mobile networking status icon.
6. Restore the previously working hotspot implementation and icon behavior.
7. Restore the previously working Wi-Fi signal strength icon.
8. Repair and consolidate nftables firewalling, SSH, ZeroTier and tethering connectivity.
9. Protect and regression-test the currently working analogue headphone audio.

All nine workstreams must be addressed.

---

# 4. PHASE 00 — ESTABLISH A RECOVERY CHECKPOINT

Before changing anything, capture the actual current device and repository state.

Record:

- Current repository branch.
- Current HEAD commit.
- Current remote.
- Current working-tree changes.
- Current Nuxel version.
- Installed package versions.
- Installed Nuxel Amp version.
- Current kernel version.
- Current boot state.
- Current systemd service state.
- Current failed services.
- Current firewall configuration.
- Current nftables ruleset.
- Current network interfaces.
- Current routing tables.
- Current SSH connectivity.
- Current ZeroTier connectivity.
- Current mobile network registration.
- Current LTE connectivity.
- Current Wi-Fi state.
- Current hotspot state.
- Current audio routing.
- Current authentication configuration.

Use read-only diagnostics initially.

Suggested commands:

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git remote -v
git log -30 --oneline

uname -a
cat /etc/os-release

systemctl --failed
systemctl list-units --type=service
systemctl --user list-units --type=service

ip -br link
ip -br address
ip route
ip -6 route
ip rule

sudo nft list ruleset
sudo nft -a list ruleset

ss -lntup
```

Where applicable:

```bash
nmcli device status
nmcli connection show
zerotier-cli status
zerotier-cli listnetworks
wpctl status
pactl info
aplay -l
arecord -l
```

Inspect the actual available tools rather than assuming every command exists.

Create a secure rollback checkpoint containing relevant production files, package versions, firewall configuration and service definitions.

Do not include authentication secrets, private keys or sensitive user data in Git.

Preserve a known-working device management and recovery path before modifying firewall rules.

---

# 5. PHASE 01 — RECOVER KNOWN-GOOD IMPLEMENTATIONS FROM GIT HISTORY

The owner explicitly confirms that several affected features worked correctly yesterday and this morning.

Investigate the repository history from:

```text
2026-12-01 00:00 CET
through
2026-12-02 12:00 CET
```

Also inspect earlier revisions if necessary.

Use:

```bash
git log --all --since="2026-12-01T00:00:00+01:00" --date=iso --stat
git reflog --date=iso
git log --all --oneline
```

Inspect relevant file histories using:

```bash
git log -p -- path/to/relevant/file
git show COMMIT:path/to/relevant/file
git diff KNOWN_GOOD_COMMIT..HEAD -- path/to/relevant/file
```

Identify the actual known-good implementations for:

- Pattern authentication initialization.
- Edge FX unlock animation.
- Native Phone application registration.
- Mobile networking icon.
- Wi-Fi signal strength icon.
- Hotspot functionality.
- Hotspot icon.
- Hotspot persistence.
- Firewall integration.
- Network provider state propagation.

Determine which commits introduced each regression.

Do not assume that one single commit contains all known-good implementations.

Do not assume that the latest firewall changes are responsible for every regression.

Establish actual causality through source differences, runtime diagnostics and regression testing.

Restore individual known-good functions, state models, styles, assets and configurations where appropriate.

Adapt recovered implementations only where necessary to remain compatible with current production architecture.

Do not restore entire old files if doing so would remove unrelated working improvements.

Create a recovery matrix:

| Component | Known-good commit | Regression commit | Root cause | Recovery action |
|---|---|---|---|---|

---

# 6. FIX 01 — IMMEDIATE PATTERN LOCKSCREEN WITH PIN FALLBACK

## Current failure

When the device boots or the authentication screen is opened, the lockscreen initially displays PIN authentication.

After waiting several seconds, it switches to the actual configured pattern authentication.

This is incorrect.

The owner has configured pattern authentication as the primary authentication method.

## Required behavior

Immediately after boot:

- The initial lockscreen appears normally.
- When authentication is requested, the pattern grid is immediately available.
- The PIN fallback button is available.
- The owner does not see an incorrect PIN authentication screen first.
- The authentication method does not visibly switch after several seconds.

The required state is:

```text
Configured primary method: Pattern
Configured fallback method: PIN

Authentication screen:
    Pattern grid immediately visible
    PIN fallback button available
```

## Investigation

Inspect:

- Authoritative security provider.
- Authentication method persistence.
- Authentication configuration loading.
- Security provider readiness.
- Lockscreen startup.
- Initial DOM rendering.
- Initial authentication state.
- Default authentication mode.
- Asynchronous provider initialization.
- Authentication mode reconciliation.
- Service startup ordering.
- Cached authentication configuration.
- Firewall-related provider communication failures, if applicable.

Determine why PIN is being rendered before the configured pattern method becomes available.

## Implementation requirements

Use the authoritative persisted authentication configuration.

Do not hardcode pattern authentication globally.

If another user configures PIN as their primary method, PIN must remain the correct primary method.

Do not render PIN merely because the security provider has not responded yet.

If the authoritative method is temporarily unavailable:

- Keep the device securely locked.
- Use a neutral authentication-loading state if absolutely necessary.
- Do not display the wrong authentication method.
- Resolve the configured method before rendering the authentication interface.

Prefer making the persisted authentication method available early enough that no visible loading delay is necessary.

Never fail open.

Do not reset or change the owner's existing PIN or pattern.

Do not store raw authentication credentials in frontend-accessible files.

## Acceptance tests

- Cold boot.
- Warm reboot.
- First authentication request after boot.
- Repeated lock/unlock cycles.
- Screen-off and wake.
- Pattern authentication.
- PIN fallback.
- Return from PIN fallback to pattern.
- Delayed security provider startup.
- Security provider restart.

Perform at least ten normal lock/unlock cycles.

The incorrect PIN-first flicker must never occur.

---

# 7. FIX 02 — RESTORE EDGE FX ON SUCCESSFUL UNLOCK

## Current failure

The previously working Edge FX animation is no longer visible when the device is unlocked.

## Required behavior

After successful authentication:

1. Authentication succeeds.
2. The authoritative security provider confirms the unlocked state.
3. The normal unlock transition occurs.
4. The configured Edge FX animation becomes visibly active.
5. The animation completes normally.
6. The device remains responsive.

The owner must physically see the Edge FX animation.

## Investigation

Recover the previously working Edge FX implementation from Git history.

Inspect:

- Unlock event emission.
- Authoritative lock-state transitions.
- Edge FX event subscriptions.
- Animation lifecycle.
- Animation assets.
- Canvas or native rendering.
- CSS visibility.
- Z-index and layer ordering.
- Compositor surface ordering.
- Display power state.
- Authentication overlay teardown.
- Existing Edge FX preferences.
- Duplicate event suppression.
- Startup readiness.

Determine whether the animation is:

- Never triggered.
- Triggered before the visible surface is available.
- Hidden behind another surface.
- Terminated prematurely.
- Blocked by incorrect lock-state propagation.
- Broken by a changed event name or provider contract.

Restore the known-good visual appearance and behavior.

Do not create a second Edge FX implementation.

Do not trigger the animation on failed authentication.

Do not trigger it merely because an application reports an unlocked state.

Only the actual successful authoritative unlock transition may trigger the unlock animation.

## Acceptance tests

- Successful pattern unlock.
- Successful PIN fallback unlock.
- Repeated lock/unlock cycles.
- Screen-off and wake followed by unlock.
- First unlock after reboot.
- Failed authentication does not trigger Edge FX.
- No duplicate animation.
- No animation remaining permanently visible.

Require physical owner confirmation that the Edge FX animation is visible.

---

# 8. FIX 03 — REPAIR NUXEL PHONE APPLICATION LAUNCH

## Current failure

Attempting to open the native Nuxel Phone application produces:

```text
not_native_or_unknown
```

## Required behavior

Opening Phone from the normal Nuxel launcher must immediately launch the correct native Phone application.

The application must remain integrated with the existing native telephony backend.

## Investigation

Search the actual repository for the exact error:

```bash
rg -n 'not_native_or_unknown' .
```

If ripgrep is unavailable, use an equivalent search.

Trace the complete launch path:

```text
Launcher application entry
    ↓
Application identifier
    ↓
Application registry
    ↓
Native application classification
    ↓
Trusted launch provider
    ↓
Installed executable or desktop entry
    ↓
Native Phone application
```

Inspect:

- Native application registry.
- Application allowlist.
- Application identifier.
- Desktop entry.
- Executable path.
- Package installation.
- Launcher metadata.
- Native application discovery.
- Application firewall identity.
- Per-application policy registration.
- Host launch API.
- Provider authorization.
- Cached application registry.
- Application manifest generation.
- Build and deployment paths.

Compare with the known-good Phone application registration from yesterday and this morning.

Determine whether firewall-related changes introduced inconsistent application identity handling.

## Implementation requirements

Restore the correct native application identity and trusted launch registration.

Do not bypass the native application validation mechanism.

Do not allow arbitrary executable paths.

Do not globally accept unknown applications.

Do not replace Nuxel Phone with GNOME Calls.

Do not rewrite the modem backend.

Preserve the existing working telephony stack.

## Acceptance tests

- Phone launches from the normal launcher.
- Phone launches after reboot.
- Phone launches after locking and unlocking.
- Dial pad works.
- Call history loads where supported.
- Contacts integration works.
- Existing network registration is displayed correctly.
- Existing call state is displayed correctly.
- No `not_native_or_unknown` error.
- No incorrect locked-device error when the device is unlocked.
- Other native applications continue launching.

Perform a live call to 1200 only when the owner is available to verify it and the test is appropriate.

Use the existing owner feedback protocol:

```text
* = Working audio
# = Failed audio
```

Do not claim physically verified call audio without actual owner confirmation.

---

# 9. FIX 04 — NUXEL AMP v0.2.7 LOCKSCREEN INTEGRATION

## Required application version

```text
Nuxel Amp v0.2.7
```

Verify the actual installed RPM version.

If v0.2.7 is already installed, preserve it and repair its integration.

If it is not installed, locate the correct supplied package or corresponding source and install/build the correct version.

Do not downgrade to an earlier version.

Preserve playlists, preferences and user data.

## Critical lockscreen visibility requirement

Nuxel has two distinct locked UI states:

```text
STATE A — Initial lockscreen
    Clock
    Existing lockscreen information
    Nuxel Amp player
    Live Nuxel Amp visualization

STATE B — Authentication screen
    Pattern grid or PIN keypad
    Authentication controls
    PIN fallback button where appropriate
    NO Nuxel Amp player
    NO Nuxel Amp visualization
```

The Nuxel Amp player must appear ONLY on the initial lockscreen.

It must NEVER appear on the PIN or pattern authentication screen.

Do not merely place the authentication controls above the media player.

Actually hide and disable the media widget and its rendering while the authentication screen is active.

## Required initial lockscreen player functionality

- Correct track title.
- Artist information where available.
- Playback state.
- Play/pause.
- Previous/next where supported.
- Playback progress.
- Live audio-reactive visualizations.
- Existing visualization preference.
- Correct Nuxel styling.

Reuse the existing MPRIS and visualization architecture.

Do not implement another independent player.

Do not create another audio stream.

## Required visibility state machine

| Device/UI state | Media widget | Visualization | Music |
|---|---|---|---|
| Initial lockscreen, display on | Visible | Visible when enabled | Continues |
| Pattern authentication | Hidden | Suspended | Continues |
| PIN authentication | Hidden | Suspended | Continues |
| Return to initial lockscreen | Visible | Resumes when enabled | Continues |
| Display off | Hidden | Suspended | Continues |
| Wake to initial lockscreen | Visible | Resumes when enabled | Continues |
| Device unlocked | Lockscreen widget hidden | Lockscreen rendering stopped | Continues |

The initial lockscreen must remain genuinely locked.

Media interaction must not bypass authentication.

## Investigation

Inspect:

- Nuxel Amp v0.2.7 MPRIS registration.
- Existing visualization IPC.
- Media-session discovery.
- Lockscreen state machine.
- Authentication screen transitions.
- Visualization subscriptions.
- Display visibility state.
- Firewall restrictions affecting local IPC, if applicable.
- Session D-Bus permissions.
- Existing shell/provider integration.

Do not assume nftables is responsible for a Unix-domain socket or D-Bus authorization failure.

Determine the actual cause.

## Physical playback test

Use the existing track:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Play it through the connected analogue headphones.

Verify:

- Music plays normally.
- Nuxel Amp visualizations work.
- Initial lockscreen player appears.
- Initial lockscreen visualizations are physically visible.
- Play/pause works.
- Entering pattern authentication hides the player.
- Entering PIN authentication hides the player.
- Returning to the initial lockscreen restores the player.
- Music continues during authentication.
- Music continues when the display is off.
- Waking restores the appropriate media widget.
- No unnecessary visualization rendering occurs while hidden.

Preserve the existing persistent Quick Settings media card and extended-volume functionality if already implemented.

---

# 10. FIX 05 — RESTORE MOBILE NETWORKING ICON

## Current failure

The device has working LTE internet connectivity, but the mobile networking status icon displays greyed-out signal bars.

This is incorrect.

The owner confirms that the previous mobile networking icon worked correctly yesterday and this morning.

Restore that implementation.

## Required appearance

### Disconnected

- Existing grey signal bar representation.
- Small red cross indicating disconnected mobile networking.
- No false green connectivity indication.

### Connected

- Green signal strength bars.
- One, two, three or four illuminated bars according to actual measured signal strength.
- Existing unfilled bars remain appropriately subdued.
- No red cross while connected.

Restore the previous visual assets, dimensions, spacing, colors and behavior.

Do not design an unrelated new icon.

## Investigation

Inspect:

- Native modem state.
- Network registration.
- Mobile data bearer state.
- LTE connection state.
- Actual signal strength.
- Signal strength freshness.
- Existing modem provider.
- Existing mobile networking provider.
- Statusbar canonical model.
- Native statusbar rendering.
- Home statusbar model publication.
- Provider event propagation.
- Firewall-related connectivity detection.
- Stale or missing runtime state files.

Distinguish:

- Modem online.
- SIM available.
- Network registered.
- Mobile data enabled.
- Mobile bearer connected.
- Actual internet reachability.
- Signal strength available.

Do not conflate these into one arbitrary boolean.

Recover the exact known-good connectivity and signal strength mapping from Git history.

Use actual modem measurements.

Do not hardcode four bars merely because LTE internet works.

Do not use Wi-Fi signal strength as mobile signal strength.

Do not mark LTE disconnected merely because an external connectivity-check endpoint is blocked by firewall policy.

The icon must reflect the authoritative mobile networking state.

If the signal measurement is temporarily unavailable, represent that condition accurately and repair the underlying provider rather than inventing a signal value.

## Acceptance tests

- Mobile data connected.
- Actual LTE internet connectivity.
- Green signal bars.
- Signal strength changes reflected.
- Mobile data disconnected.
- Grey bars with red cross.
- Mobile data reconnects.
- Icon updates without restarting the shell.
- Correct icon after reboot.
- Consistent rendering across Home and native applications.
- No legacy statusbar reintroduced.

---

# 11. FIX 06 — RESTORE HOTSPOT FUNCTIONALITY AND ICON

## Current requirement

Restore the hotspot implementation that worked correctly yesterday and this morning.

Do not replace it with an experimental new hotspot implementation.

## Required functionality

- Hotspot can be enabled from the existing Nuxel Quick Settings.
- Hotspot can be disabled.
- Clients can discover the hotspot.
- Clients can connect.
- Clients receive an IP address through DHCP.
- Clients receive the appropriate gateway configuration.
- Clients receive working DNS configuration.
- Clients can access the internet through the active upstream connection.
- Hotspot state is correctly reported.
- Hotspot client count is correctly reported.
- Existing hotspot configuration survives reboot.
- Enabled-state persistence is restored according to the previously working behavior.

## Required icon states

```text
Hotspot disabled:
    Existing disabled/hidden icon behavior.

Hotspot enabled, zero connected clients:
    Blue hotspot icon.

Hotspot enabled, one or more connected clients:
    Green hotspot icon.
```

When the final client disconnects:

```text
Green → Blue
```

When the first client connects:

```text
Blue → Green
```

Use actual associated-client information.

Do not use a stale DHCP lease as definitive evidence that a client remains connected.

Do not infer client count solely from the existence of the hotspot interface.

## Investigation

Recover the previous hotspot implementation from Git history.

Inspect:

- NetworkManager hotspot configuration.
- Existing AP management implementation.
- Existing DHCP service.
- Existing DNS service.
- Existing IP forwarding configuration.
- Existing NAT implementation.
- Existing hotspot interface.
- Existing upstream interface selection.
- Existing hotspot provider.
- Existing client monitoring.
- Existing statusbar icon model.
- Existing persistence mechanism.
- Existing systemd dependencies.
- Firewall rules.
- Boot-time restoration.

Determine which changes broke the previously working behavior.

Preserve the original SSID, credentials and configuration.

Do not expose hotspot passwords in logs or Git.

## Mandatory live testing

1. Enable hotspot.
2. Verify blue icon with no connected clients.
3. Connect an actual client device.
4. Verify DHCP address assignment.
5. Verify gateway and DNS.
6. Verify internet connectivity through the hotspot.
7. Verify green icon.
8. Disconnect the client.
9. Verify blue icon returns.
10. Reconnect the client.
11. Reboot the Nuxel handset.
12. Verify hotspot restoration after reboot.
13. Verify client reconnection.
14. Verify DHCP still works.
15. Verify internet forwarding still works.
16. Verify the correct icon state.

A running hotspot service alone is not sufficient evidence.

A client must actually obtain connectivity.

If a second physical device requires owner interaction, request that interaction.

Do not mark the physical client test as passed without evidence.

---

# 12. FIX 07 — RESTORE WIFI SIGNAL STRENGTH ICON

Restore the previously working Wi-Fi icon from yesterday and this morning.

The icon must use the existing four-arc signal strength representation.

Required behavior:

- Correct disabled state.
- Correct disconnected state.
- Correct connected state.
- One, two, three or four active arcs according to actual Wi-Fi signal strength.
- Existing Nuxel colors.
- Existing dimensions.
- Existing positioning.
- Existing transition behavior.

Recover the exact known-good assets and signal-strength mapping.

Do not substitute a generic unrelated Wi-Fi icon.

Inspect:

- NetworkManager Wi-Fi state.
- Actual active connection.
- Access point signal strength.
- Existing Wi-Fi provider.
- Canonical statusbar model.
- Native statusbar rendering.
- State update subscriptions.
- Firewall-related state detection.
- Stale runtime data.

Use actual Wi-Fi signal strength.

Do not hardcode full signal strength.

Verify the icon updates when the connection changes.

Verify consistent rendering across the launcher and native applications.

Verify correct behavior after reboot.

---

# 13. FIX 08 — NFTABLES FIREWALL ARCHITECTURE

## Primary requirement

Nuxel must use nftables as its authoritative firewall technology.

The firewall must support the existing and future per-application firewall functionality.

Do not fall back to an iptables-legacy-based architecture.

Do not disable firewalling to make networking work.

Do not leave multiple independent firewall managers competing over the same policy.

## Important architectural distinction

The `iptables-nft` compatibility frontend may also create nftables rules.

Its presence does not automatically mean that the system uses iptables-legacy.

Inspect the actual active kernel ruleset and rule ownership before making changes.

Determine whether any existing NetworkManager, firewalld, container or tethering integrations legitimately create nftables rules.

Do not remove their rules blindly.

The goal is coordinated nftables policy ownership, not arbitrary removal of every networking component that uses a compatibility frontend.

## Investigation

Inspect:

```bash
sudo nft list ruleset
sudo nft -a list ruleset
sudo nft list tables

iptables --version
ip6tables --version

systemctl status nftables
systemctl status firewalld
systemctl status NetworkManager

ip -br link
ip -br address
ip route
ip -6 route
ip rule

ss -lntup
```

Inspect relevant configuration files, services and actual production scripts.

Inspect kernel support:

- nf_tables.
- nftables inet family.
- Connection tracking.
- NAT.
- Masquerading.
- IPv4 forwarding.
- IPv6 forwarding where applicable.
- nftables socket and application identity mechanisms.
- cgroup support.
- Actual cgroup version.
- Network namespace support where applicable.

The target currently uses an older Samsung kernel.

Do not assume that modern nftables expressions or cgroup matching features are supported by this kernel.

Validate actual kernel and userspace compatibility.

Do not modify or flash the kernel during this stabilization mission.

If a required advanced firewall feature is unavailable, preserve working firewall functionality and document the specific kernel limitation.

---

# 14. FIREWALL — PROTECT SSH ACCESS BEFORE ANY CHANGES

The current SSH management connection is a critical recovery mechanism.

Before modifying firewall rules:

- Identify the active SSH session.
- Identify the interface carrying that session.
- Identify the relevant SSH listener ports.
- Identify management access through USB, Wi-Fi, ZeroTier and other configured interfaces.
- Preserve established and related connections.
- Prepare an automatic rollback mechanism.
- Preserve an independent recovery path where available.

Use an atomic nftables ruleset transaction.

Validate candidate rules before applying:

```bash
sudo nft -c -f candidate-ruleset.nft
```

Do not blindly execute:

```bash
nft flush ruleset
```

Do not flush unrelated tables.

Do not remove the currently working firewall configuration before the replacement is ready.

Use a timed rollback mechanism that automatically restores the previous known-working configuration if post-application connectivity verification fails.

After applying changes:

1. Verify the existing SSH session remains active.
2. Establish a new independent SSH connection.
3. Verify commands execute successfully.
4. Verify ZeroTier management access where available.
5. Cancel the rollback timer only after successful verification.

An existing SSH connection remaining active is not sufficient.

New SSH connections must also work.

Allow all configured SSH management connections as requested by the owner.

Preserve existing SSH authentication and listener configuration.

Do not enable password authentication or root login merely to make firewall testing easier.

Do not unnecessarily expose SSH on public cellular interfaces if the service was not previously intended to listen there.

---

# 15. FIREWALL — ZEROTIER TRUSTED INTERFACE POLICY

The owner explicitly requires all traffic to be allowed on ZeroTier.

Identify the actual authorized ZeroTier virtual interfaces and network memberships.

Do not assume a fixed interface name.

Implement a trusted ZeroTier interface policy permitting traffic on those authorized interfaces.

Required behavior:

- Inbound traffic from authorized ZeroTier interfaces allowed.
- Outbound traffic through authorized ZeroTier interfaces allowed.
- SSH over ZeroTier works.
- Existing management connections work.
- Existing ZeroTier peer connectivity works.
- Required ZeroTier transport traffic on underlying interfaces works.
- ZeroTier connectivity survives firewall reload.
- ZeroTier connectivity survives reboot.

Allow forwarding involving ZeroTier where required by existing configured routing behavior.

Do not accidentally create an unrestricted transit router between ZeroTier and unrelated networks unless that routing is explicitly configured.

The trusted-interface exception must apply only to actual authorized ZeroTier interfaces.

Do not trust arbitrary interfaces merely because their names resemble ZeroTier interfaces.

Preserve ZeroTier membership authorization and existing network-level access controls.

Document that the trusted ZeroTier exception intentionally takes precedence over ordinary per-application restrictions for traffic covered by that exception.

---

# 16. FIREWALL — DHCP, DNS AND TETHERING

The owner explicitly requires DHCP to work for:

- USB tethering.
- Wi-Fi hotspot.
- Bluetooth tethering.

Inspect the actual implementations and interface names.

Potential interfaces may include USB gadget networking interfaces, hotspot/AP interfaces and Bluetooth PAN interfaces.

Do not hardcode historical names without verification.

## DHCP requirements

Permit required DHCPv4 traffic:

```text
UDP 67 — DHCP server
UDP 68 — DHCP client
```

Scope the rules to the actual tethering interfaces and required traffic directions.

Support DHCP broadcast traffic.

Where the existing implementation supports IPv6, preserve required DHCPv6 and IPv6 neighbor discovery behavior.

## DNS requirements

Permit the actual configured tethering DNS service:

```text
UDP 53
TCP 53
```

Do not unnecessarily expose the local DNS service on unrelated interfaces.

## Forwarding requirements

Ensure tethered clients can forward traffic through the selected upstream connection.

Support:

- Established and related return traffic.
- Appropriate tethering-interface forwarding.
- Appropriate upstream-interface forwarding.
- NAT or masquerading where required.
- Existing IPv4 forwarding.
- Existing IPv6 routing where supported.
- Dynamic upstream changes.
- Correct cleanup when tethering stops.

Do not enable unrestricted forwarding between every network interface.

Do not create duplicate NAT rules that conflict with NetworkManager or existing tethering services.

## Required physical tests

### USB tethering

- Enable USB tethering.
- Connect a client.
- Verify DHCP.
- Verify gateway.
- Verify DNS.
- Verify internet access.
- Verify disable/re-enable.
- Verify behavior after reboot.

### Wi-Fi hotspot

- Enable hotspot.
- Connect a client.
- Verify DHCP.
- Verify gateway.
- Verify DNS.
- Verify internet access.
- Verify correct blue/green icon transitions.
- Verify reboot persistence.

### Bluetooth tethering

- Enable Bluetooth tethering.
- Connect an authorized Bluetooth PAN client.
- Verify DHCP.
- Verify gateway.
- Verify DNS.
- Verify internet access.
- Verify disable/re-enable.
- Verify behavior after reboot.

Do not mark tethering as functional merely because an interface exists.

Verify actual client traffic.

---

# 17. FIREWALL — PRESERVE SYSTEM AND LOCAL PROVIDER COMMUNICATION

Investigate whether the recent firewall implementation incorrectly blocks essential Nuxel communication.

Inspect actual use of:

- Loopback IPv4.
- Loopback IPv6.
- Local HTTP providers.
- Local WebSocket providers.
- Local application APIs.
- Native application launch services.
- Statusbar providers.
- Security providers.
- Media providers.
- MPRIS bridges.
- Network providers.
- Hotspot providers.

Allow required loopback traffic while preserving application authorization and service-level access controls.

Do not expose loopback-only services on external interfaces.

Distinguish network sockets from:

- Unix-domain sockets.
- D-Bus.
- Local files.
- Shared memory.
- Other local IPC.

nftables does not directly filter ordinary Unix-domain socket or D-Bus communication.

If those mechanisms are failing, investigate their actual permissions, ownership, service availability and application identity.

Do not add irrelevant firewall exceptions to conceal unrelated bugs.

---

# 18. FIREWALL — PER-APPLICATION POLICY

Preserve and repair the existing per-application firewall architecture.

The firewall must be capable of distinguishing application traffic through a reliable, supported identity mechanism.

Investigate:

- Existing application identity model.
- Native application registry.
- PWA application identity.
- Flatpak application identity.
- Process ownership.
- Dedicated application UIDs where applicable.
- Cgroup-based identity where supported.
- Network namespaces where applicable.
- Socket marks or packet marks.
- Existing trusted application launch provider.
- Actual kernel nftables expression support.

Do not use unreliable process-name matching as a security boundary.

Do not claim that all applications can be independently filtered merely because nftables is installed.

Applications sharing a UID or a common browser/network process may require additional isolation to achieve reliable per-application policy.

Determine what is already implemented and repair it without redesigning unrelated subsystems.

## Required policy behavior

- Existing permitted applications retain connectivity.
- Explicitly blocked applications cannot access covered network destinations.
- Application identity is assigned consistently.
- Policy changes apply correctly.
- Application restart does not bypass policy.
- Unknown applications follow the documented default policy.
- Essential Nuxel system services retain required connectivity.
- Trusted ZeroTier exceptions work as explicitly requested.
- Existing application launch validation remains intact.

Do not implement a global accept-all policy and call it per-application firewalling.

Do not implement a global deny-all policy that breaks essential system services.

## Mandatory validation

Use controlled test applications or processes with verified distinct identities.

Demonstrate:

1. Allowed application can connect.
2. Blocked application cannot connect.
3. Allowed application remains unaffected by the blocked application's policy.
4. Policy changes take effect.
5. Existing Nuxel applications remain functional.
6. Rules survive firewall reload.
7. Rules survive reboot.

If the existing kernel cannot support the intended isolation mechanism, report the exact limitation rather than claiming success.

---

# 19. FIREWALL — RULE OWNERSHIP AND PERSISTENCE

Establish a clear, documented nftables ownership model.

Inspect all components that may modify firewall rules:

- nftables service.
- firewalld.
- NetworkManager.
- Hotspot management.
- USB tethering management.
- Bluetooth tethering management.
- ZeroTier.
- Nuxel firewall provider.
- Application firewall provider.
- Existing deployment scripts.
- Boot scripts.

Prevent conflicting rule ownership.

Use dedicated Nuxel-managed tables and chains where appropriate.

Do not blindly delete dynamically managed tables.

Inspect hook priorities and verdict behavior.

An accept verdict in one nftables base chain does not necessarily override a drop in another base chain attached to the same hook.

Ensure the complete effective ruleset permits required traffic.

Preserve:

- Established and related traffic.
- Loopback.
- Required SSH.
- Authorized ZeroTier interfaces.
- Required DHCP.
- Required DNS.
- Required tethering forwarding.
- Required NAT.
- Existing essential system traffic.
- Existing per-application policy.

Use counters and narrowly scoped diagnostics to identify actual dropped packets.

Avoid excessive firewall logging.

Do not log sensitive traffic payloads.

Ensure the final configuration:

- Loads automatically at boot.
- Loads at the appropriate service initialization stage.
- Supports interfaces appearing dynamically.
- Handles hotspot activation and deactivation.
- Handles USB tethering activation and deactivation.
- Handles Bluetooth tethering activation and deactivation.
- Handles ZeroTier interface creation.
- Handles mobile network initialization.
- Survives firewall reload.
- Survives reboot.

---

# 20. FIX 09 — PROTECT WORKING 3.5 MM JACK AUDIO

The owner explicitly confirms that analogue headphone audio currently works.

This is a protected known-good subsystem.

Do not modify:

- Working headphone codec routing.
- Working headphone detection.
- Working ALSA mixer configuration.
- Working headphone amplifier configuration.
- Working audio server configuration.
- Working internal microphone selection.
- Working headphone playback path.

Unless a specific regression is demonstrated and a minimal correction is necessary.

Do not reinstall or replace the audio stack.

Do not change gain staging merely because firewall or lockscreen integration is being repaired.

Before other changes, capture the working audio baseline.

Record:

- Active playback device.
- Active output route.
- Active input route.
- Audio server state.
- Relevant mixer configuration.
- Nuxel Amp playback behavior.

After all changes, play:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Verify:

- Music is audible through the connected analogue headphones.
- Internal speaker is not unexpectedly active.
- Playback is clean.
- Existing volume control works.
- Music continues while locked.
- Music continues while the display is off.
- Headphone detection remains functional.
- Internal microphone remains selected for microphone-free headphones.

Repeat this test after the final reboot.

Require physical owner confirmation.

Do not consider jack audio preserved merely because the ALSA device still exists.

---

# 21. EXECUTION ORDER

Perform repairs in controlled stages.

## Stage A — Baseline and rollback

- Capture repository and device state.
- Identify known-good revisions.
- Preserve management access.
- Prepare rollback.

## Stage B — Firewall stabilization

- Diagnose actual firewall regressions.
- Restore SSH connectivity.
- Restore ZeroTier connectivity.
- Restore local provider communication.
- Repair nftables rule ownership.
- Restore tethering DHCP, DNS, NAT and forwarding.
- Verify existing LTE connectivity.

Do not proceed until device management access is stable.

## Stage C — Authentication and Edge FX

- Restore immediate configured pattern authentication.
- Restore PIN fallback.
- Restore Edge FX unlock animation.
- Verify authoritative lock-state behavior.

## Stage D — Native Phone application

- Repair application identity and launch registration.
- Verify native Phone launches.
- Verify existing telephony integration.

## Stage E — Statusbar networking icons

- Restore mobile networking icon.
- Restore Wi-Fi icon.
- Restore hotspot icon.
- Verify actual state propagation.

## Stage F — Hotspot persistence

- Restore working hotspot functionality.
- Verify client connectivity.
- Verify client-state icon transitions.
- Prepare reboot persistence testing.

## Stage G — Nuxel Amp

- Verify v0.2.7.
- Repair initial lockscreen media widget.
- Repair live visualization.
- Hide both during authentication.
- Preserve playback and headphone routing.

## Stage H — Full regression testing

- Build all modified components.
- Deploy all modified components.
- Verify actual live production paths.
- Perform pre-reboot tests.

## Stage I — Final reboot and verification

- Reboot actual handset.
- Verify normal Nuxel boot.
- Repeat all mandatory acceptance tests.

## Stage J — Git completion

- Review final changes.
- Stage all intended changes.
- Commit.
- Push.
- Verify remote commit.
- Produce final report.

Do not combine all changes into one untested live deployment.

Validate each stage before proceeding.

---

# 22. BUILD EVERYTHING ON THE ACTUAL DEVICE

The owner explicitly requires all changed production components to be built on the device and deployed to the live device.

For every modified component:

1. Identify the actual production source.
2. Identify the actual build system.
3. Identify the installed production artifact.
4. Build the modified component on the target handset.
5. Verify successful compilation.
6. Install the newly built artifact.
7. Verify file permissions and ownership.
8. Verify relevant SELinux contexts.
9. Restart or reload only necessary services.
10. Verify the actual running component uses the newly built artifact.

This includes applicable changes to:

- Native GTK applications.
- Native shell components.
- Native statusbar.
- Native navdock, only if actually affected.
- Security providers.
- Application launch providers.
- Network providers.
- Firewall providers.
- Nuxel Amp.
- Edge FX.
- Native libraries.
- Systemd services.
- PWA assets.
- Frontend bundles.
- Runtime configuration.

For interpreted components, perform the appropriate validation, asset generation and deployment rather than inventing a compilation step.

If native RPM packaging is required, build and install the appropriate RPM.

Do not claim that a host-side build satisfies the owner's on-device build requirement.

If a specific build cannot run on the handset because of a genuine resource or toolchain limitation, document the blocker and obtain approval before substituting a different build strategy.

---

# 23. VERIFY LIVE DEPLOYMENT — NO STALE BINARIES OR ASSETS

Source changes are not sufficient.

Verify that the live device is actually running the repaired implementation.

Inspect:

- Running executable paths.
- Executable hashes.
- Installed package versions.
- Systemd unit paths.
- Systemd drop-ins.
- Actual loaded configuration.
- Runtime state.
- Installed frontend assets.
- Web application cache.
- Service worker cache.
- Native application registry cache.
- Statusbar model cache.

Where relevant, compare hashes between:

```text
Built artifact
Installed artifact
Running artifact
```

Ensure old processes are not still running deleted or replaced executables.

Ensure stale frontend assets are not hiding successful repairs.

Use targeted cache invalidation.

Do not erase user application data.

Do not erase authentication configuration.

Do not erase playlists or user settings.

Do not clear unrelated browser or application data.

---

# 24. AUTOMATED REGRESSION TESTS

Create or extend regression tests under an appropriate existing test structure.

Suggested location:

```text
tests/stabilization/20261202/
```

Required coverage:

## Authentication

- Configured pattern available immediately.
- No PIN-first flicker.
- PIN fallback works.
- Authentication remains mandatory.
- Delayed provider startup fails closed.
- Correct authoritative lock-state propagation.

## Edge FX

- Successful unlock triggers animation.
- Failed authentication does not.
- No duplicate animation.
- Correct animation lifecycle.

## Native Phone

- Native application identity recognized.
- Launcher accepts the correct Phone identifier.
- Unknown applications remain rejected.
- Firewall identity integration does not break launch.
- Existing telephony backend remains accessible.

## Nuxel Amp

- v0.2.7 package verification.
- Initial lockscreen player visible.
- Initial lockscreen visualization visible.
- Pattern authentication hides player.
- PIN authentication hides player.
- Music continues while hidden.
- Display-off playback.
- No unnecessary hidden rendering.

## Mobile networking icon

- Disconnected grey bars with red cross.
- Connected green signal bars.
- Actual signal strength mapping.
- State updates.
- Stale state handling.

## Wi-Fi icon

- Four-arc representation.
- Actual signal strength mapping.
- Correct connection state.
- State updates.

## Hotspot

- Enable.
- Disable.
- DHCP.
- DNS.
- NAT.
- Forwarding.
- Zero clients produces blue icon.
- Connected clients produce green icon.
- Final client disconnect restores blue icon.
- Configuration persistence.
- Enabled-state restoration.

## Firewall

- nftables syntax validation.
- Effective rule ordering.
- SSH established connections.
- SSH new connections.
- Authorized ZeroTier traffic.
- Loopback communication.
- USB DHCP.
- Hotspot DHCP.
- Bluetooth tethering DHCP.
- Required DNS.
- Required NAT.
- Required forwarding.
- Per-application allow.
- Per-application deny.
- Dynamic interface handling.
- Firewall reload.
- Persistence.

## Audio

- Existing headphone route preserved.
- Existing microphone route preserved.
- Media playback.
- Background playback.
- Locked playback.
- Display-off playback.

Run relevant existing regression suites as well.

Do not remove or weaken existing tests merely to obtain passing results.

Clearly distinguish mocked tests from physical hardware verification.

---

# 25. PRE-REBOOT ACCEPTANCE GATE

Before the final reboot, verify:

- No unexpected failed critical systemd services.
- SSH works through a fresh connection.
- ZeroTier works.
- nftables rules are loaded.
- Existing LTE connectivity works.
- Existing Wi-Fi connectivity works.
- Native Phone launches.
- Pattern authentication appears immediately.
- PIN fallback works.
- Edge FX visibly plays.
- Nuxel Amp v0.2.7 works.
- Initial lockscreen media player works.
- Initial lockscreen visualization works.
- Authentication screens contain no media widget.
- Mobile networking icon works.
- Wi-Fi icon works.
- Hotspot works.
- Hotspot client icon transitions work.
- Tethering DHCP and forwarding work.
- Analogue headphone audio works.
- All changed components are built and deployed.
- Rollback remains available.

Do not reboot into an unverified configuration.

---

# 26. MANDATORY FINAL PHYSICAL REBOOT

The owner explicitly requires a final reboot and verification afterward.

Perform a normal reboot into Nuxel.

Do not reboot into recovery.

Do not reboot into TWRP.

Do not flash anything.

After reboot, establish a new management connection.

Verify:

- Normal Nuxel boot completed.
- Correct kernel remains active.
- Correct root filesystem remains active.
- Correct graphical session starts.
- Required providers start.
- nftables rules load automatically.
- SSH is reachable.
- ZeroTier reconnects.
- LTE reconnects.
- Wi-Fi reconnects according to existing configuration.
- Hotspot restores its configured state.
- No unexpected recovery mode.
- No boot loop.

If the device unexpectedly returns to TWRP or fails to boot normally:

- Mark the reboot as FAILED.
- Use the established recovery procedure.
- Restore the last safe configuration.
- Investigate the cause.
- Do not declare mission completion.

---

# 27. MANDATORY POST-REBOOT PHYSICAL ACCEPTANCE MATRIX

Complete every applicable test after the final reboot.

| ID | Test | Required result |
|---|---|---|
| R01 | Normal Nuxel boot | PASS |
| R02 | Fresh SSH connection | PASS |
| R03 | ZeroTier connectivity | PASS |
| R04 | nftables active | PASS |
| R05 | Firewall persistence | PASS |
| R06 | Per-application allow/deny | PASS |
| R07 | Immediate pattern authentication | PASS |
| R08 | PIN fallback button | PASS |
| R09 | PIN fallback authentication | PASS |
| R10 | Edge FX visible after unlock | PASS |
| R11 | Native Phone launches | PASS |
| R12 | No not_native_or_unknown error | PASS |
| R13 | Existing telephony preserved | PASS |
| R14 | Existing SMS preserved | PASS |
| R15 | LTE registration | PASS |
| R16 | LTE internet connectivity | PASS |
| R17 | Mobile icon green signal bars | PASS |
| R18 | Mobile disconnected red cross | PASS |
| R19 | Wi-Fi four-arc icon | PASS |
| R20 | Wi-Fi connectivity | PASS |
| R21 | Hotspot enabled-state persistence | PASS |
| R22 | Hotspot blue icon without clients | PASS |
| R23 | Hotspot green icon with clients | PASS |
| R24 | Hotspot DHCP | PASS |
| R25 | Hotspot DNS | PASS |
| R26 | Hotspot internet forwarding | PASS |
| R27 | USB tethering DHCP | PASS |
| R28 | USB tethering internet forwarding | PASS |
| R29 | Bluetooth tethering DHCP | PASS |
| R30 | Bluetooth tethering internet forwarding | PASS |
| R31 | Nuxel Amp v0.2.7 installed | PASS |
| R32 | Nuxel Amp playback | PASS |
| R33 | Initial lockscreen player | PASS |
| R34 | Initial lockscreen live visualization | PASS |
| R35 | Pattern screen has no player | PASS |
| R36 | PIN screen has no player | PASS |
| R37 | Lockscreen pause/resume | PASS |
| R38 | Screen-off music playback | PASS |
| R39 | Analogue headphone audio preserved | PASS |
| R40 | Internal microphone route preserved | PASS |
| R41 | No duplicate topbar/navdock | PASS |
| R42 | Existing native applications launch | PASS |
| R43 | No new critical service failures | PASS |
| R44 | All changed components deployed | PASS |
| R45 | No unrelated functionality regressions detected | PASS |

Use actual statuses:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

The required result column describes the target, not a preapproved test result.

Do not fabricate PASS results.

Tests requiring a physical client or owner interaction must receive actual physical verification.

If the owner is unavailable, mark those tests as BLOCKED or NOT_RUN and continue everything else that can be verified.

---

# 28. OWNER PHYSICAL CONFIRMATION PROTOCOL

Reuse the existing scoped Nuxel Notes feedback mechanism where available.

Create or reuse a dedicated test note:

```text
NUXEL FINAL STABILIZATION TEST
```

Do not inspect unrelated notes.

For each physical test, clearly announce what the owner must verify.

Allow 30 seconds for feedback once the test is ready.

Accept:

```text
yes = PASS
no = FAIL
empty = UNCONFIRMED
```

Use fresh attempt identifiers.

Do not reuse old confirmation.

Mandatory owner-visible confirmations include:

- Pattern authentication appears immediately.
- Edge FX visibly plays after unlock.
- Native Phone opens.
- Nuxel Amp player appears on initial lockscreen.
- Nuxel Amp visualization appears on initial lockscreen.
- Media widget is absent from authentication screens.
- Mobile networking icon looks correct.
- Wi-Fi icon looks correct.
- Hotspot icon looks correct.
- Analogue headphone audio remains audible and clean.
- Screen-off playback remains working.

For tests requiring the device to remain locked or the display to remain off, complete the test first and allow the owner to unlock afterward to enter feedback.

---

# 29. AUTONOMOUS FAILURE-REPAIR LOOP

If any mandatory test fails:

1. Record the failure.
2. Determine which recent change caused it.
3. Collect relevant diagnostics.
4. Identify the actual root cause.
5. Implement the smallest justified correction.
6. Build the corrected component on the device.
7. Deploy the corrected component.
8. Verify the actual running artifact.
9. Repeat the failed test.
10. Repeat affected regression tests.

If a correction introduces a new regression:

- Stop advancing the mission.
- Roll back the offending correction where appropriate.
- Restore the protected functionality.
- Investigate a safer implementation.

Do not trade one working feature for another.

Do not stop after the first successful test.

Do not repeatedly apply speculative changes.

If any production change is made after the final reboot, repeat the affected tests and perform another final reboot before declaring completion.

The final verified reboot must correspond to the final deployed implementation.

---

# 30. REQUIRED DOCUMENTATION

Create:

```text
docs/stabilization/20261202/
├── BASELINE.md
├── KNOWN_GOOD_COMMITS.md
├── REGRESSION_ROOT_CAUSES.md
├── AUTHENTICATION_RECOVERY.md
├── EDGE_FX_RECOVERY.md
├── PHONE_LAUNCH_RECOVERY.md
├── NUXEL_AMP_LOCKSCREEN.md
├── NETWORK_STATUS_ICONS.md
├── HOTSPOT_RECOVERY.md
├── NFTABLES_ARCHITECTURE.md
├── FIREWALL_RULE_OWNERSHIP.md
├── PER_APP_FIREWALL.md
├── TETHERING_VERIFICATION.md
├── AUDIO_REGRESSION_PROTECTION.md
├── BUILD_AND_DEPLOYMENT.md
├── PRE_REBOOT_TESTS.md
├── POST_REBOOT_TESTS.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Keep documentation factual and evidence-based.

Record:

- Known-good commits.
- Regression-introducing commits where identified.
- Actual root causes.
- Files changed.
- Components built.
- Artifacts deployed.
- Test commands.
- Test results.
- Physical owner confirmations.
- Final reboot results.
- Remaining limitations.

Do not commit private credentials, SSH keys, ZeroTier identity secrets, hotspot passwords, authentication secrets, personal media files or unredacted sensitive diagnostics.

---

# 31. GIT ADD, COMMIT AND PUSH — MANDATORY

The owner explicitly authorizes staging, committing and pushing the completed changes.

Do not leave completed work uncommitted.

Before committing:

```bash
git status --short
git diff --stat
git diff --check
git diff
```

Review all intended changes.

Ensure:

- No accidental unrelated file modifications.
- No sensitive credentials.
- No private keys.
- No personal MP3 or WAV files.
- No unintended generated artifacts.
- No massive unnecessary binary files.
- No temporary debugging files.
- No broken symlinks.
- No unresolved merge conflicts.

Preserve pre-existing owner changes.

Include all intended project changes, including existing owner work that is clearly meant to be committed.

Do not discard ambiguous unrelated changes. Identify them explicitly before staging.

Stage the completed changes:

```bash
git add -A
```

Review the staged content:

```bash
git diff --cached --stat
git diff --cached --check
git status --short
```

If any sensitive or unintended files were staged, unstage them without deleting the owner's files.

Create a descriptive commit, for example:

```bash
git commit -m "fix(nuxel): restore stable lockscreen, telephony, networking and nftables integration"
```

Determine the correct configured remote and current branch.

Push to the existing authorized branch:

```bash
git push
```

If the branch has no upstream, establish the correct upstream only after verifying the intended remote and branch.

Do not force-push.

Do not rewrite published history.

Do not silently switch branches.

Do not create a release or tag unless separately requested.

If the remote rejects the push because of concurrent changes, reconcile safely without discarding local or remote work.

If reconciliation changes production code, rebuild, redeploy and repeat affected tests and the final reboot.

Verify:

- Commit exists locally.
- Push succeeded.
- Remote branch contains the final commit.
- Final deployed source corresponds to the committed revision.
- Working tree is clean, apart from explicitly documented excluded local files.

Report the final commit SHA and remote branch.

---

# 32. FINAL REPORT

Produce a concise but complete recovery report.

## Regression recovery table

| Issue | Root cause | Known-good revision | Fixed | Built on device | Live deployed | Post-reboot verified |
|---|---|---|---|---|---|---|
| Pattern lock PIN-first flicker | | | | | | |
| Edge FX unlock animation | | | | | | |
| Phone not_native_or_unknown | | | | | | |
| Nuxel Amp initial lockscreen | | | | | | |
| Nuxel Amp visualization | | | | | | |
| Media hidden during authentication | | | | | | |
| Mobile networking icon | | | | | | |
| Hotspot functionality | | | | | | |
| Hotspot blue/green icon | | | | | | |
| Hotspot reboot persistence | | | | | | |
| Wi-Fi four-arc icon | | | | | | |
| nftables firewall | | | | | | |
| SSH | | | | | | |
| ZeroTier | | | | | | |
| USB tethering | | | | | | |
| Bluetooth tethering | | | | | | |
| Per-application firewall | | | | | | |
| Analogue headphone preservation | | | | | | |

## Final device state

Report:

```text
Nuxel version:
Kernel version:
Nuxel Amp version:
Authentication primary method:
PIN fallback:
Edge FX:
Native Phone:
LTE:
SMS:
Telephony:
Wi-Fi:
Hotspot:
USB tethering:
Bluetooth tethering:
SSH:
ZeroTier:
Firewall backend:
Per-application firewall:
Analogue headphone audio:
Initial lockscreen media player:
Initial lockscreen visualization:
Final reboot:
```

## Git state

Report:

```text
Repository:
Branch:
Remote:
Previous commit:
Final commit:
Push result:
Remote verification:
Working-tree status:
```

## Evidence-based WoNQ sQore

Provide:

```text
Authentication stability: 0–100%
Edge FX restoration: 0–100%
Native Phone recovery: 0–100%
Nuxel Amp integration: 0–100%
Mobile networking icon: 0–100%
Wi-Fi icon: 0–100%
Hotspot functionality: 0–100%
Hotspot persistence: 0–100%
nftables correctness: 0–100%
Per-application firewall: 0–100%
SSH reliability: 0–100%
ZeroTier reliability: 0–100%
Tethering functionality: 0–100%
Audio regression protection: 0–100%
Build and deployment: 0–100%
Post-reboot verification: 0–100%
Overall stabilization confidence: 0–100%
```

Do not assign 100% to unverified functionality.

## Final mission status

Use exactly one:

```text
BLOCKED
REGRESSION_RECOVERY_INCOMPLETE
FIREWALL_RECOVERY_INCOMPLETE
BUILD_OR_DEPLOYMENT_INCOMPLETE
DEVICE_VERIFICATION_PENDING
POST_REBOOT_VERIFICATION_FAILED
GIT_PUSH_FAILED
STABLE_BASELINE_RESTORED
```

Only use `STABLE_BASELINE_RESTORED` when all mandatory requirements have been completed, physically verified where applicable, reboot-verified, committed and pushed.

---

# 33. FINAL EXECUTION DIRECTIVE

Begin immediately.

Stop experimental feature development.

Recover the previously working Nuxel functionality from yesterday and this morning.

Fix the authentication initialization so that pattern authentication is available immediately, with PIN fallback.

Restore the visible Edge FX animation after successful unlocking.

Repair the native Phone application and eliminate the `not_native_or_unknown` error.

Ensure Nuxel Amp v0.2.7 is installed.

Make its player and live visualization visible ONLY on the initial lockscreen.

Hide both completely during PIN and pattern authentication.

Restore the previously working mobile networking icon.

Grey bars with a red cross when disconnected.

Green signal strength bars when connected.

Restore the previously working Wi-Fi four-arc icon.

Restore the previously working hotspot implementation.

Blue hotspot icon without clients.

Green hotspot icon with connected clients.

Verify actual DHCP, DNS and internet connectivity.

Verify hotspot persistence through reboot.

Repair nftables firewalling properly.

Preserve all configured SSH management connections.

Allow traffic on authorized ZeroTier interfaces.

Allow required DHCP, DNS, NAT and forwarding for USB tethering, Wi-Fi hotspot and Bluetooth tethering.

Preserve reliable per-application firewalling.

Protect the currently working analogue headphone audio.

DO NOT BREAK ANYTHING ELSE.

Build all changed production components on the actual device.

Deploy all changed components to the actual live device.

Verify that the live device uses the repaired artifacts.

Run automated and physical regression tests.

Perform the mandatory final reboot.

Confirm everything works after reboot.

Repair and retest any failures.

Stage all intended changes.

Commit all completed changes.

Push to the configured remote branch.

Verify the remote commit.

Deliver the final stabilization report.

**NO NEW EXPERIMENTS. NO UNNECESSARY REWRITES. NO REGRESSION TRADING. RESTORE WHAT WORKED. PROTECT WHAT WORKS. BUILD. DEPLOY. REBOOT. VERIFY. COMMIT. PUSH.**

Begin execution now.

# END OF MISSION NUXEL-STABILIZATION-01

make sure everything is built an deployed to the live phone and DO reboot it to confirm persistence.
