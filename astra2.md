# ASTRA — FIRST LIGHT SURGICAL INTERVENTION

Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126

Continue Onyx Mission 05. Preserve all uncommitted changes.

Your previous Astra run terminated prematurely during reconciliation. Incomplete reconciliation is NOT a blocker. Complete it and continue execution.

Known state:

- Kernel #13 running and SSH functional.
- Mission 04 passed.
- Physical S5K2L4 chip ID 0x20c4, revision 0xa102 verified.
- Onyx implemented seven CSIS driver revisions.
- v7 compiled and transferred but is not currently loaded.
- Phone recently rebooted.
- CMA reported only 28 KiB free out of 160 MiB.
- No physical RAW frame captured yet.

Read the relevant final sections of the previous Onyx Mission 05 log and inspect the existing v7 source changes. Do not ingest the entire 1.4 MB log into context.

Immediately focus on:

1. Reconcile live camera state using concise, targeted commands.
2. Investigate CMA exhaustion and DMA buffer ownership.
3. Review v7 ISPPRE routing against the exact downstream Samsung implementation.
4. Correct any unsafe or incorrect assumptions.
5. Restore the qualified guarded runtime camera stack.
6. Build and deploy the corrected compatible modules.
7. Perform bounded physical RAW10 capture experiments.
8. Resolve remaining CSI/DMA failures using evidence-backed driver corrections.
9. Obtain genuine physical DQBUF, changing optical content and clean STREAMOFF.
10. Commit and push verified changes, update the camera ledger and hand over to Onyx.

Do not stop after inventory, analysis, compilation or module deployment. Continue executing tools and implementing fixes.

Use concise tool output. Avoid full process listings, enormous logs and repeated inventory.

Only terminate when first light is verified or a specific external dependency prevents further safe progress.

Preserve all existing hardware safety, privacy, rollback and authorization requirements from the original mission. No Android userspace, fake frames, speculative flashing or unsafe register experiments.

Prefer SSH-only module updates.

Do not execute Mission 06. Onyx will handle Missions 06–20.

Required success markers, only when physically proven:

PENGUIN_FIRST_LIGHT_VERIFIED

MISSION_05_PASS

Begin actual implementation now.
