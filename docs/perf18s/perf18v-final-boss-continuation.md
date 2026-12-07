# PERF18V v0.9.42-beta — client DMA-BUF breakthrough continuation

At 92edbff2, the reported physical Home wire test recorded 180 DMA-BUF commits, zero SHM/unknown and 192/192 DECON completions. This is a genuine client-boundary milestone, not yet independent compositor correlation or endurance certification. The six-patch Phoc source is present; its new native binary is not yet evidenced. Two WebKit/JSC LFS pointers are tracked and their OIDs match the current manifest; object hydration still needs clean-clone verification.

Offline follow-up:
- Fresh S10+ release rootfs now explicitly stages the six manifest-pinned WebKit/JSC files and four SONAME links, rejecting LFS pointers, invalid ELF identity, missing entries, wrong hashes, or destination escapes before installation. Previously the rootfs stage only installed the Mesa/wlroots/Phoc generation, so fresh images could not pass full GPU verification.
- Home uses early GL painting automatically once a qualified DMA-BUF profile is selected; unqualified SHM default retains opt-in and software-safe remains protected. Explicit 0 is recovery opt-out. Recompile actual a45 host and deploy the binary, not just its source. No profile promotion performed here.
- Avoid replacing identical installed files; reload changed system D-Bus policy without dropping live bus connections. Session-bus policy activation remains explicit and must be tested. Fix initial service health state when the timeout is zero.
- Phoc evidence distinguishes generic draws/completions from those sourced from an imported DMA-BUF. Native compile and event ordering validation required; counters are not proof until compared with actual identified client commits and output sequence. CPU readback and release telemetry remain unmeasured, not zero.
- Existing runtime diagnostic Level 3 ceiling and image verifier historical SHM-only gates remain until agent implements a generation-bound qualification contract. Do not merely remove them.
- Stage all newly built assets, sync canonical copies, regenerate GPU manifest only after native build, test fresh rootfs, clean LFS checkout, scoped deployment, D-Bus/GUI recovery, complete app matrix, real Stremio authorized 1080p playback, 100 transitions, 1h endurance, warm and cold boots. Then v0.9.42-beta version lockstep, deploy, PR104 merge and verified release.

All changes in this follow-up are offline source changes. No handset access, native build or physical qualification was performed by the offline editor. See perf18v-final-boss-0.9.42.md for full mission.
