# NUXEL — Official Application Icon Replacement Mission

## 1. Mission objective

Implement the complete new official Nuxel penguin-themed application icon collection across the entire Nuxel operating system.

The repository root contains `nuxel-appicons-complete.zip`, containing 35 official application icons with transparent backgrounds, each at 1254 × 1254 resolution.

These icons must become the official application icons throughout Nuxel, not merely cosmetic replacements within the app drawer.

This mission explicitly includes the Nuxel Phone application.

## 2. STRICT EXCLUSION — Nuxel Amp

Nuxel Amp is a separate application with its own independent branding and visual identity.

**DO NOT MODIFY ANYTHING RELATED TO NUXEL AMP.**

This includes:

- Application icon.
- Application logo.
- Branding.
- Source code.
- User interface.
- Desktop entries.
- Application manifests.
- Application ID.
- Packaging.
- Build scripts.
- Launcher configuration.
- App drawer icon mapping.
- Task switcher icon mapping.
- Existing assets.
- External Nuxel Amp repository.

The supplied `nuxel-media-player-appicon.png` is NOT a replacement for the Nuxel Amp icon.

Only apply this icon to the original Nuxel Media Player if it exists as a separate application. If Nuxel Amp has replaced the original Media Player, retain the supplied Media Player icon as an unused asset.

Ensure shared icon resolution changes do not indirectly override Nuxel Amp's existing icon.

Nuxel Amp must look and behave exactly as it did before this mission.

This exclusion takes precedence over every other instruction in this prompt.

## 3. Repository investigation

Before implementing any changes, deeply analyze the current Nuxel repository and identify:

- Application drawer implementation.
- Application registry.
- Native GTK applications.
- PWA applications and manifests.
- Flatpak applications.
- Existing application icon storage locations.
- Desktop entries and launchers.
- Application IDs.
- Task switcher and running application icon resolution.
- Application headers and about dialogs.
- Nuxtore application listings.
- Icon caching mechanisms.
- Build, packaging, installation and deployment scripts.
- Hardcoded emojis, SVGs, generic icons and legacy PNG application icons.

Determine the actual application IDs and icon resolution paths before making changes.

Do not assume the filenames of the new icons exactly match the internal application IDs.

Identify and document the Nuxel Amp exclusion before implementing any shared application icon changes.

## 4. Import the official icon collection

Extract `nuxel-appicons-complete.zip` and import all 35 PNG files.

All icons follow this naming convention:

`nuxel-<appname>-appicon.png`

Requirements:

- Preserve the original 1254 × 1254 PNG master assets.
- Preserve RGBA transparency.
- Preserve original aspect ratios.
- Preserve the original artwork and neon cyan frames.
- Do not add black, white or colored backgrounds.
- Do not recolor the artwork.
- Do not apply additional rounded masks that crop the neon frames.
- Do not stretch or regenerate the icons.
- Maintain lowercase, dash-separated filenames.
- Do not import unnecessary archive metadata.

Use a centralized, authoritative application icon asset location compatible with the existing Nuxel architecture.

Generate optimized icon sizes where required:

- 16 × 16
- 24 × 24
- 32 × 32
- 48 × 48
- 64 × 64
- 96 × 96
- 128 × 128
- 192 × 192
- 256 × 256
- 512 × 512

Use high-quality, alpha-aware image resampling.

Avoid loading full-resolution master images for app drawer items when appropriately sized variants are available.

## 5. Complete application icon mapping

Map the supplied icons to their corresponding real Nuxel applications.

| Application | Official icon filename |
|---|---|
| Authenticator | nuxel-authenticator-appicon.png |
| Browser | nuxel-browser-appicon.png |
| Calculator | nuxel-calculator-appicon.png |
| Calendar | nuxel-calendar-appicon.png |
| Camera | nuxel-camera-appicon.png |
| Clipper | nuxel-clipper-appicon.png |
| Clock | nuxel-clock-appicon.png |
| Contacts | nuxel-contacts-appicon.png |
| Device Manager | nuxel-device-manager-appicon.png |
| Doom | nuxel-doom-appicon.png |
| Edge FX | nuxel-edge-fx-appicon.png |
| Files | nuxel-files-appicon.png |
| Firewall | nuxel-firewall-appicon.png |
| Gallery | nuxel-gallery-appicon.png |
| Mail | nuxel-mail-appicon.png |
| Maps | nuxel-maps-appicon.png |
| Media Player (NOT Amp) | nuxel-media-player-appicon.png |
| Messages | nuxel-messages-appicon.png |
| Network Manager | nuxel-network-manager-appicon.png |
| Notes | nuxel-notes-appicon.png |
| Nuxtore | nuxel-nuxtore-appicon.png |
| Performance Center | nuxel-performance-center-appicon.png |
| Permissions | nuxel-permissions-appicon.png |
| Phone | nuxel-phone-appicon.png |
| Recorder | nuxel-recorder-appicon.png |
| Safe Cleanup | nuxel-safe-cleanup-appicon.png |
| Serial Console | nuxel-serial-console-appicon.png |
| Settings | nuxel-settings-appicon.png |
| Terminal | nuxel-terminal-appicon.png |
| USB SSH | nuxel-usb-ssh-appicon.png |
| Vault | nuxel-vault-appicon.png |
| VNC Remote GUI | nuxel-vnc-remote-gui-appicon.png |
| Weather | nuxel-weather-appicon.png |
| WiFi SSH | nuxel-wifi-ssh-appicon.png |
| XRDP Remote GUI | nuxel-xrdp-remote-gui-appicon.png |

If an application has not yet been implemented, retain its icon for future integration.

Do not create fake applications or nonfunctional launchers.

Do not assign icons to unrelated applications based solely on similar names.

## 6. Dedicated Nuxel Phone integration

The new official Nuxel Phone application icon is:

`nuxel-phone-appicon.png`

Ensure this icon is correctly integrated into:

- Nuxel Phone application identity.
- App drawer.
- Home screen shortcuts.
- Application search.
- Desktop entry.
- Task switcher.
- Running application indicators.
- Pinned application shortcuts.
- Phone application header or about dialog, where applicable.
- Phone application notifications that display its application identity.
- Nuxtore and system application listings.

Replace obsolete Phone application identity icons wherever appropriate.

Do not replace functional telephone action icons, including:

- Dial button.
- Hang-up button.
- Incoming call controls.
- Mute button.
- Speaker button.
- Dialpad.
- Call history controls.
- SIM indicators.
- Network indicators.

Do not modify any telephony logic, modem communication, SIPC5 implementation, RFS handling, audio routing, call state management, DTMF handling or emergency calling behavior.

Preserve the existing working LTE, SMS and telephony functionality completely.

The Phone application changes must be strictly limited to application icon assets and identity integration.

## 7. System-wide application icon replacement

Ensure the new official icon for each supported application is consistently used wherever its application identity is represented.

This includes, wherever supported:

- Nuxel app drawer.
- Home screen shortcuts.
- Application search results.
- Pinned applications.
- Navigation dock application shortcuts.
- Running application indicators.
- Task switcher and recent applications.
- GTK application windows.
- Application headers and about dialogs.
- Existing application-specific splash screens.
- Application notifications.
- Nuxtore.
- Permission management application lists.
- System settings application lists.
- Relevant file associations.
- Desktop integration.

Do not replace unrelated functional toolbar icons, status indicators, navigation buttons or symbolic action icons with full application artwork.

The application icon must be part of the application's actual identity rather than an app drawer-only override.

Nuxel Amp remains strictly excluded.

## 8. Native GTK integration

For all applicable native GTK applications:

- Update existing application icon configurations.
- Update desktop entries with the correct `Icon=` identifier.
- Install icons into the appropriate XDG icon theme hierarchy.
- Use application IDs and desktop entry mappings correctly.
- Integrate GTK icon resources where required.
- Update existing application logos and about dialogs.
- Ensure window and task switcher identification remains correct.
- Preserve executable paths, application IDs and launch arguments.

Follow the existing GTK version and architecture used by each application.

Do not unnecessarily migrate applications to another toolkit.

Do not modify Nuxel Amp.

## 9. PWA integration

For all applicable Nuxel PWA-style applications:

- Update web application manifests.
- Update application identity icons and favicons.
- Supply appropriately sized PNG variants.
- Update PWA launcher and application metadata.
- Ensure assets are bundled and accessible offline.
- Update existing service worker cache versions where required.
- Invalidate outdated cached icons.

Use ordinary transparent application icons.

Only generate separate maskable variants if required by the existing platform, with appropriate safe-area padding.

Do not break existing PWA functionality, routing or persistent data.

## 10. Flatpak integration

For applicable Flatpak applications:

- Respect existing Flatpak application IDs.
- Preserve sandbox permissions.
- Update relevant packaging manifests and exported icon resources for Nuxel-maintained Flatpaks.
- Ensure desktop entries resolve the correct icon.
- Ensure host-side application icon resolution works.

Do not modify third-party Flatpak packages directly or violate sandbox boundaries.

Use supported host-side icon mappings where appropriate.

Do not modify Nuxel Amp packaging or Flatpak integration.

## 11. App drawer visual consistency

Ensure the new official icon collection is presented consistently throughout the Nuxel app drawer.

Requirements:

- Equal visual icon dimensions.
- Consistent spacing and alignment.
- Transparent corners.
- Original neon cyan frames.
- No unwanted additional backgrounds.
- No double borders.
- No additional circular or rounded masks clipping the artwork.
- Correct application names.
- Correct application launch behavior.
- No duplicate applications.

The icons should look consistent against both dark and light backgrounds and across different Nuxel wallpapers.

Do not redesign the app drawer or change its navigation behavior unless strictly necessary for correct icon rendering.

Nuxel Amp must retain its existing icon and presentation.

## 12. Performance requirements

This mission must not negatively affect Nuxel performance or undo existing performance optimization work.

In particular:

- Do not load all 35 full-resolution PNG masters into memory at app drawer startup.
- Use appropriately sized icon variants.
- Use existing caching mechanisms where suitable.
- Avoid redundant decoding and repeated filesystem reads.
- Do not add polling loops.
- Do not introduce new background daemons.
- Do not add unnecessary dependencies.
- Do not delay the boot sequence.
- Do not unnecessarily increase application launch times.
- Avoid JavaScript or GTK rendering overhead caused by oversized assets.
- Avoid unnecessary GPU or CPU utilization.

Where measurable, compare the following before and after the migration:

- App drawer opening latency.
- App drawer scrolling responsiveness.
- CPU utilization.
- Memory consumption.
- Icon loading latency.
- Application launch times.
- Boot performance.

Perform image resizing during the build or asset preparation stage rather than repeatedly at runtime.

## 13. Legacy icon cleanup

Once the replacements are confirmed working:

- Remove obsolete application-specific icon assets that are no longer referenced.
- Remove hardcoded legacy application icon mappings.
- Remove redundant icon overrides.
- Update references throughout the repository.
- Retain generic fallback icons for applications without official artwork.
- Preserve icons required by unrelated applications and system components.

Do not stack new icon overrides on top of existing broken or obsolete icon implementations.

Perform actual surgical replacements.

Do not remove, rename or modify any Nuxel Amp assets, even if they appear to be legacy assets.

## 14. Build and deployment integration

Ensure the new icons are included automatically in all relevant:

- Nuxel builds.
- Installation scripts.
- Update scripts.
- Application packages.
- Root filesystem images.
- Deployment workflows.

The official icons must survive:

- Reboots.
- Application restarts.
- Application updates.
- Nuxel updates.
- Clean installations.
- Full system rebuilds.

Do not rely on manually copying files to the live phone as the permanent solution.

Refresh only relevant icon and application caches using supported mechanisms.

Ensure the icon collection is installed automatically through the existing Nuxel build and deployment infrastructure.

## 15. Strict Nuxel regression protection

This is an application icon migration mission only.

Do not break, redesign or unnecessarily modify:

- Mobile networking.
- LTE connectivity.
- Wi-Fi.
- Bluetooth.
- SMS.
- Telephony.
- Audio routing.
- Modem initialization.
- Systemd service dependencies.
- Parallel boot optimization.
- Existing performance improvements.
- Lockscreen functionality.
- Pattern unlock.
- PIN fallback.
- Other unlock methods.
- Nuxel topbar.
- Nuxel navdock.
- Touchscreen handling.
- Application permissions.
- Application data.
- TWRP recovery and rollback capabilities.
- Nuxel Amp.

Do not modify the kernel, DTB, DTBO, modem firmware or boot image for this icon migration.

Maintain Nuxel's native Linux architecture with zero Android userspace dependencies.

## 16. Offline testing and verification

Perform all possible offline validation before live deployment.

Verify:

- All 35 supplied icons are valid PNG files.
- All master icons retain RGBA transparency.
- All master icons retain their original resolution.
- All icon filenames follow the required naming convention.
- All active application icon references resolve correctly.
- No desktop entry becomes invalid.
- No application ID changes unexpectedly.
- No application launch command changes.
- No missing assets exist in build output.
- All application icon variants render properly.
- Existing application tests continue passing.
- The Nuxel Phone application resolves its new official icon.
- Nuxel Amp resolves its original, unchanged icon.
- No Nuxel Amp source code, assets or application-specific configuration has been modified.
- No indirect icon override affects Nuxel Amp.

Record hashes of relevant Nuxel Amp assets and configuration files before and after implementation to demonstrate that they remain unchanged.

Add lightweight automated regression tests for application icon mapping and asset availability where appropriate.

## 17. Physical Nuxel device deployment and testing

During authorized physical Nuxel device deployment:

1. Record the current working baseline.
2. Preserve a verified rollback path.
3. Deploy the new application icons and associated integration changes.
4. Open the Nuxel app drawer.
5. Verify every installed application with a matching supplied icon.
6. Launch each corresponding application.
7. Verify its application identity icon wherever displayed.
8. Verify the task switcher and dock.
9. Verify transparency, scaling and alignment.
10. Test app drawer scrolling responsiveness.
11. Open Nuxel Phone and verify its new official application icon.
12. Verify that the existing Phone application functionality remains intact.
13. Open Nuxel Amp and confirm its original icon, branding and functionality remain unchanged.
14. Reboot the phone.
15. Confirm the new icons persist.
16. Confirm lockscreen and unlock functionality.
17. Confirm Wi-Fi, LTE, SMS and telephony remain functional.

Do not declare hardware verification successful unless actually tested.

If the physical phone is unavailable, complete the offline implementation and provide a separate deployment and verification prompt for the local agent with physical device access.

## 18. Git integration

Create a dedicated feature branch from the current main branch:

`cs/nuxel-official-appicons`

Implement the changes in that branch.

Review the complete diff and ensure all changes are relevant to the icon migration.

Specifically inspect the diff for any direct or indirect changes affecting Nuxel Amp.

Run available tests, commit the changes and push the feature branch.

Create a pull request targeting main containing:

- Implementation summary.
- Complete application icon mapping.
- Dedicated Nuxel Phone integration summary.
- Nuxel Amp exclusion verification.
- Changed files.
- Removed legacy assets.
- Screenshots where available.
- Offline test results.
- Live device test results where available.
- Performance observations.
- Rollback instructions.
- Known limitations.

Do not automatically merge the pull request.

## 19. Final mission report

Provide a complete application-by-application verification table containing:

- Application name.
- Actual application ID.
- New official icon filename.
- App drawer integration status.
- Native application integration status.
- Desktop entry integration status.
- Task switcher integration status.
- Live verification status.
- Remaining issues.

Provide separate lists of:

- Successfully integrated application icons.
- Icons reserved for applications not yet implemented.
- Applications for which no new icon was supplied.
- Explicitly excluded applications.
- Removed legacy icon assets.

Include a dedicated Nuxel Phone integration report.

Include a dedicated Nuxel Amp preservation report demonstrating that its existing application icon, branding, source code, configuration and packaging remain unchanged.

## 20. WoNQ sQore board

Produce the following WoNQ sQore board, scored from 0 to 100 and supported by actual evidence:

| Category | Score |
|---|---|
| Icon migration completeness | 0–100 |
| Application identity consistency | 0–100 |
| Transparency correctness | 0–100 |
| App drawer visual consistency | 0–100 |
| Native GTK integration | 0–100 |
| PWA integration | 0–100 |
| Flatpak integration | 0–100 |
| Nuxel Phone icon integration | 0–100 |
| Nuxel Amp preservation | 0–100 |
| Legacy icon cleanup | 0–100 |
| Performance preservation | 0–100 |
| Mobile networking regression safety | 0–100 |
| Overall regression safety | 0–100 |
| Deployment persistence | 0–100 |
| Overall mission readiness | 0–100 |

Distinguish verified results from estimates and untested functionality.

## 21. Final acceptance criteria

The mission is complete when:

- All 35 official icons have been imported.
- Every applicable existing Nuxel application uses its corresponding new official icon.
- Nuxel Phone uses its new official application icon throughout the supported Nuxel environment.
- Nuxel Amp remains completely unchanged.
- Unimplemented applications have their icons reserved for future integration.
- The new icons are not merely app drawer overrides.
- Application icons persist across installations, reboots and updates.
- Transparency and visual quality are preserved.
- No unnecessary runtime overhead has been introduced.
- No known functional regressions have been introduced.
- The feature branch and pull request are ready for review.

Do not sacrifice existing working Nuxel functionality for cosmetic improvements.

Execute this mission carefully, surgically and completely.