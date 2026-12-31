# UTM manifest: `nuxel-aarch64-phosh`

## Evidence status
- **Recorded in UTM preferences registry:** UUID `711988C4-B34A-4A0F-BA86-B2C4A182E4BE`, name `nuxel-aarch64-phosh`.
- **Registered path:** `$HOME/Library/Containers/com.utmapp.UTM/Data/Documents/nuxel-aarch64-phosh.utm`.
- **Current bundle:** missing; `utmctl list` returned no rows and no `.utm` bundle was found in the bounded search.
- **UTM version:** 4.7.4.
- **Confidence:** `stale-registry-only`; exact VM recreation is not claimed.

## Known configuration
The registry did not retain CPU, RAM, guest OS, disk layout, NIC, display, serial, shares, or boot firmware. No virtual disk, snapshot, NVRAM, saved state, guest key, guest credential, or UTM preferences file was copied.

## Rebuild prerequisites
1. Install UTM 4.7.4 or a reviewed compatible release.
2. Obtain a legal ARM64 Linux (Phosh-capable) installation image from the distributor; the original image URL and checksum are unknown.
3. Create an ARM64 VM in UTM, attach a new disk, enable a serial console, and configure the guest user and SSH key locally.
4. Run the guest provisioning and Nuxel bootstrap scripts after reviewing them; never reuse old VM credentials.
5. Verify with the existing `vm/vm-verify-*.sh` scripts against the new VM name/IP after a separate explicit go-ahead.
