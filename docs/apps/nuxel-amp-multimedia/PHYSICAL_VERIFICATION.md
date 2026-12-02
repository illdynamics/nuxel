# Physical verification (owner confirmation required)

The mission specifies a fresh 30-second `yes/no/empty` window per test using the
"NUXEL AMP MULTIMEDIA TEST" note.  No physical confirmation was fabricated.

| Test | Status |
|---|---|
| A baseline playback | NOT_RUN |
| B lockscreen visualizations | NOT_RUN (pipeline verified programmatically) |
| C lockscreen play/pause | NOT_RUN (MPRIS transport verified programmatically) |
| D extended-volume consent dialog | NOT_RUN (policy verified programmatically) |
| E extended volume 200% | NOT_RUN |
| F consent persistence (restart/reboot) | NOT_RUN (file persistence verified) |
| G persistent QS media card | NOT_RUN |
| H permanent notification disable | NOT_RUN |
| I cross-surface sync | NOT_RUN |
| J screen-off playback | NOT_RUN |
| K safe headphone removal | NOT_RUN |

Owner PIN: 3838 (as provided) is required to unlock the lockscreen during testing.
