# Root causes and current status

| Cause | Previous behavior | Correction | Evidence/status |
|---|---|---|---|
| Automatic output policy prioritized speaker before USB | Ready USB sink remained unused | USB priority with manual overrides retained | Deployed; live default changed to USB; automated routing tests pass |
| Samsung USB audio offload enabled | PCM RUNNING but hardware pointer and USB transfer rate zero | Candidate disables CONFIG_SND_EXYNOS_USB_AUDIO | NOT deployed; hardware gate BLOCKED |
| Ringtone hardcoded internal sink | Incoming ringtone bypassed selected output | Use server default | Native watcher built/deployed; audible test NOT_RUN |
| Amp optional call adapter incompatible/unconfigured | No reliable call interruption | Watch actual Radio1 signals and pause MPRIS | Built/deployed; real call test NOT_RUN |
| No restricted lockscreen media/call surface | Apps needed to be opened | Home-only play/pause/answer/end, launcher token required | Deployed; HTTP identity checks pass; physical lock interaction NOT_RUN |
| Telephony uses fixed internal Pulse endpoints | Default media route does not select call mic/output | Isolated patch uses server defaults | Candidate only; not deployed; mid-call codec fallback remains incomplete |

Live telephony is native IMS/VoLTE, not the mission's assumed circuit-switched
transport. No modem firmware, boot sequence, jitter buffer or drift algorithm
has been changed. Installed radio source is newer than tracked repository source;
replacing it with the older checkout would regress existing owner fixes.
