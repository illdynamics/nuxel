RESUME OPERATION BUTTERSMOOTH EVERYWHERE IMMEDIATELY.

Continue on branch `cs/perf18w-buttersmooth-final-qualification`, starting from commit `b25f541d`, using existing PR #108 and target version v0.9.42-beta.

Your previous execution made valuable progress, but the mission is NOT complete.

A multi-hour native WebKitGTK build is not a blocker. You are authorized to spend the necessary build time and computing resources. Do not stop merely because compilation takes several hours.

Your immediate priority is:

1. Preserve the existing Level 4 Home implementation with 8,237 DMA-BUF commits, zero SHM commits, zero instrumented CPU readbacks and zero import failures.
2. Preserve the deployed bwrap socket descriptor fix and verify sandbox isolation remains intact.
3. Port the existing `webkitgtk-2.54.1-kbase-dmabuf.patch` to the exact WebKitGTK 6.0 runtime used by Stremio's GNOME Platform 50.
4. Implement the necessary runtime-compatible Kbase surfaceless EGL and DMA-BUF integration.
5. Build WebKitGTK 6.0 natively using the available ARM64 build environment.
6. Resolve all compilation and runtime compatibility failures.
7. Package and deploy the corrected WebKitGTK runtime without introducing incompatible host libraries or weakening application sandboxing.
8. Launch Stremio on the actual physical phone.
9. Eliminate the EGL_BAD_PARAMETER error and remaining black-screen defect.
10. Verify the actual WebKit WebView renders using the Mali-G76 GPU.
11. Qualify libmpv hardware rendering and DMA-BUF video presentation.
12. Play a legally accessible episode of Parks and Recreation at 1080p on the physical phone. Request owner authentication only if genuinely required.
13. Complete all remaining native GTK3, GTK4, PWA and Flatpak acceleration tasks from the original mission.
14. Complete the remaining buffer lifecycle and strict zero-copy instrumentation improvements.
15. Perform the actual one-hour endurance test and measure sustained frame pacing.
16. Complete every autonomous task before requesting unavoidable physical owner interactions.
17. Build and deploy every affected component to the live device.
18. Update all documentation, manifests, checksums and regression tests.
19. Commit and push all changes to the existing feature branch.
20. Finalize PR #108 and release v0.9.42-beta only after the required acceptance gates pass.

Do not produce another research-only report.

Do not stop after identifying the solution.

Do not classify lengthy compilation as an unavoidable blocker.

Do not merely configure hardware acceleration. Prove actual GPU rendering and DMA-BUF presentation.

Continue the original mission until every achievable engineering task is implemented, built, deployed and tested.

IMPLEMENT → BUILD → DEPLOY → TEST → FIX → REPEAT.

Get Ron Swanson rendering on that Mali-G76.

EXECUTE.
