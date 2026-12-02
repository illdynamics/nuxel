# Amp integration investigation

Installed package nuxel-amp-0.2.7-1.noarch passes rpm -V. Preserve it; repository app source was introduced earlier and must not overwrite this newer installed package without comparing it.

The widget from 8cc47a4b has no auth-panel/display-off guard and returns early while hidden without explicitly hiding stale controls. A pending status response can repaint after a visibility change. Correct integration must hide and disable controls during PIN/pattern entry, stop rendering/subscriptions while hidden, and preserve the visualization preference without creating another player/stream.

Existing bridge uses separate root radio and per-user MPRIS buses. No firewall exception can repair D-Bus authorization. Track playback, transport/progress, visualization, auth hiding, screen-off continuation and Quick Settings/extended-volume preservation remain physically unverified. No media or preferences modified.
