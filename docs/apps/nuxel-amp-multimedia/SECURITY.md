# Security posture

- Lockscreen media controls expose only fixed MPRIS verbs (status/play/pause/
  play-pause/next/previous/frame/answer/hangup).  No app launch, OpenUri from
  the lockscreen, arbitrary D-Bus forwarding, filesystem access, or unlock.
- `lock_controls.py` rejects all non-Home/Settings app_ids and unknown verbs.
- Metadata and artwork are validated (title/artist/album string-limited); no
  arbitrary paths are passed to the shell.
- Volume requests are clamped in the authoritative `nuxel_volume_policy`, not only
  in the UI, so an untrusted app cannot request 200% by bypassing UI consent.
- Extended-volume consent is a persistent owner permission; it is NOT grantable
  from a locked device without the normal authentication flow.
- Ordinary notification dismissal is unchanged; only the dedicated `#qs-media`
  card is non-dismissible.
