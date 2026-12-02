# Pre-reboot gate — NOT SATISFIED

| Check | Status | Evidence |
|---|---|---|
| Fresh SSH over ZeroTier | PASS | Repeated independent connections after firewall changes |
| ZeroTier TCP and UDP | PASS | Actual host echo tests on ports 45678/45679 bound only to authorized overlay |
| nft atomic reload | PASS | Real-device rejected transaction, duplicate-free reload, unrelated table and CLAT preservation |
| LTE/Wi-Fi Internet | PASS | Interface-bound HTTPS returns 200 |
| Amp version | PASS | RPM 0.2.7-1.noarch |
| Phone launcher path | PASS | Correct nativeAppId and running native dialer |
| Configured pattern in loaded Home | PASS | Live mode=pattern; no physical acceptance implied |
| Authentication/media DOM tests | PASS | Delayed status, ten simulated fallback cycles, visibility/race checks |
| Mobile registration propagation | PASS | Live mobile=registered after PS readback repair |
| Real mobile signal bars | BLOCKED | No valid signal from modem |
| Hotspot | FAIL | Existing NO_UPLINK failed service; strict nft NAT unsupported |
| Per-app isolation | BLOCKED | Distinct identity enforcement not demonstrated; deny semantics unresolved |
| Tethered clients | NOT_RUN | No physical client participation |
| Owner auth/Edge FX/media/audio | BLOCKED | auth-a1 empty; no headphones reported |
| New critical service failure | PASS | Only the two pre-existing failed units remain |
| Final reboot | NOT_RUN | User-required gate has unresolved failures/physical checks |

Host suites: 32 firewall tests, 12 jack tests, 10 lock-controls tests; four new Python tests; new network/lockscreen DOM tests and existing v086 lockscreen test PASS. First unittest jack invocation discovered zero tests; corrected pytest invocation ran 12. First firewall unittest invocation lacked PYTHONPATH; corrected invocation passed 32. Tests do not certify physical audio, call, client or display behavior.
