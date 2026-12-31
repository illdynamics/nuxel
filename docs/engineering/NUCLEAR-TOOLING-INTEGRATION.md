# NUCLEAR tooling integration proposal

## Reusable inputs
Introduce a device profile object instead of hardcoded S10 paths: `device_id`, `codename`, `hardware`, `root_device`, `root_partuuid`, `serial policy`, `capability list`, and `safety class`. Primary profile: `beyond2lte` / `exynos9820`; secondary: `beyond1ltexx` / `exynos9820` (source-backed only).

## Proposed adapters
1. **Boot discovery**: call `scripts/boot/inspection/` and emit a normalized boot report; keep Samsung vendor stages opaque and label evidence confidence.
2. **Inventory**: use a read-only hardware/service probe with explicit allowlist and bounded output.
3. **Kernel/DT**: make kernel config and DTS inspection profile-driven; compare checksums before any replacement.
4. **Firmware requirements**: turn subsystem diagnostics into capability/package manifests, never into automatic flashing.
5. **Qualification**: expose camera/audio/GNSS/NFC/GPU/power tests as isolated runners with dry-run, timeout, structured JSON, and explicit physical-qualification status.
6. **Recovery/deployment**: preserve preflight, identity check, backup, rollback plan, and human confirmation as separate gates; NUXEL must not call destructive paths by default.

## Non-goals
Do not port unrelated devices, mutate the NUCLEAR repository, execute recovered tooling against handsets, or imply source-backed support is physically qualified. The integration contract is a proposal only; NUCLEAR changes are out of this mission.
