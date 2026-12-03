# Physical verification (scoped NOTES test: "NUXEL AMP MULTIMEDIA TEST")

Device: beyond2lte (S10+) at 10.11.12.99, analogue headphones, PIN 3838.
Track: `Ill Dynamics - Explode [WIP 1.04].mp3`.

| Test | Status | Evidence |
|---|---|---|
| A Baseline playback | PASS | `ampctl status` → `Playing`, position advances, duration 131.7 s, no error, after bridge-env launch |
| B Lockscreen visuals visible/reactive | **PENDING (owner)** | frame `available=True` but analysis tap silent on device |
| C Lockscreen pause/resume | PENDING (owner, locked) | transport verbs verified over MPRIS |
| D Extended-volume consent | PARTIAL PASS | locked + volume-up at 100% → holds 100%, OSD "Extended volume needs unlock", no consent file |
| E Extended volume function | BLOCKED | depends on owner approval flow on unlocked handset |
| F Persistent consent | NOT_RUN | after E |
| G Persistent QS media card | PENDING (owner) | code + mocks verified |
| H Permanent disable | PENDING (owner) | state.json preference wired |
| I Cross-surface sync | PARTIAL PASS | `ampctl vol-set 100` moved the player to 100% from shared state |
| J Screen-off playback | NOT_RUN | needs owner 60 s check |
| K Safe headphone removal | NOT_RUN | `HEADPHONE=0` at test time |

Owner confirmation windows: see FINAL_REPORT (no fabricated "yes" entries).
