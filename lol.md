643:        gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(dialer->speaker_button),
1092: * changes; the dial string and the call are never modified by a DTMF tone. */
1230:    dialer->speaker_button = gtk_toggle_button_new_with_label("Spkr");
1231:    gtk_widget_add_css_class(dialer->speaker_button, "nuxel-action");
1232:    gtk_widget_set_tooltip_text(dialer->speaker_button, "Switch call audio between earpiece and speaker");
1233:    g_signal_connect(dialer->speaker_button, "toggled", G_CALLBACK(on_speaker_toggled), dialer);
1234:    gtk_box_append(GTK_BOX(dialer->in_call_box), dialer->speaker_button);

codex
Done. The big **"Tone on speaker"** button is gone from the Phone app, and the regular **Spkr** button is now the single, clean earpiece↔speaker control.

## What I changed

**`shell/nuxel-shell/nuxel-dialer/main.c`** (3 insertions, 65 deletions)
- Removed the `"Tone on speaker"` toggle widget and its `gtk_box_append` to the page (it was the fat button sitting under the in-call controls).
- Removed all the tone-specific plumbing it dragged in: `tone_speaker_button`, `tone_sync`, `tone_route`, `tone_route_pending`, the `AUDIO_OP_TONE` kind, `on_tone_speaker_toggled()`, `dialer_send_tone_route()`, the tone branches in `dialer_audio_done()`, and the tone block in `dialer_refresh_audio_controls()`.
- Dropped a dangling comment left over from the tone feature.

**`telfixes.md`**
- Updated the round log so it no longer claims the toggle was added (now records its removal).

## What's left (intentionally)
The in-call **Spkr** button is untouched and wired exactly as before:
- Tapping it calls `dialer_send_route()` → radiod `SetAudioRoute("speaker"|"earpiece")` on the connected leg.
- Its lit/unlit state mirrors the route radiod reports via `GetVoiceStatus.audio_route`, with rollback to the last confirmed route if the provider rejects a change.
- Ring/ringback/call-waiting tones still play on the call sink, so they follow whatever route Spkr selects — no separate toggle needed.

## Verification
- Structural check: braces/parens balanced (145/145, 996/996), zero leftover `tone_*` / `AUDIO_OP_TONE` references.
- `tests/pwnage110000/test_phone_ui_fixes.py`: 16 passed, 1 failed — the failure is `test_topbar_wifi_is_three_arc_fan_not_quarter_circle`, which I confirmed **also fails on the unmodified tree** (unrelated status-bar Wi-Fi test).
- Full native compile isn't possible in this environment because system `adwaita.h`/GTK4 dev headers aren't installed (`fatal error: 'adwaita.h' file not found`), so the change was validated by structural analysis rather than a build.

Note: I did not rebuild/deploy the binary here — if you have a device build step (e.g. the deploy manifest under `tools/beta/live/`), the dialer needs a rebuild to pick this up.
Done. The big **"Tone on speaker"** button is gone from the Phone app, and the regular **Spkr** button is now the single, clean earpiece↔speaker control.

## What I changed

**`shell/nuxel-shell/nuxel-dialer/main.c`** (3 insertions, 65 deletions)
- Removed the `"Tone on speaker"` toggle widget and its `gtk_box_append` to the page (it was the fat button sitting under the in-call controls).
- Removed all the tone-specific plumbing it dragged in: `tone_speaker_button`, `tone_sync`, `tone_route`, `tone_route_pending`, the `AUDIO_OP_TONE` kind, `on_tone_speaker_toggled()`, `dialer_send_tone_route()`, the tone branches in `dialer_audio_done()`, and the tone block in `dialer_refresh_audio_controls()`.
- Dropped a dangling comment left over from the tone feature.

**`telfixes.md`**
- Updated the round log so it no longer claims the toggle was added (now records its removal).

## What's left (intentionally)
The in-call **Spkr** button is untouched and wired exactly as before:
- Tapping it calls `dialer_send_route()` → radiod `SetAudioRoute("speaker"|"earpiece")` on the connected leg.
- Its lit/unlit state mirrors the route radiod reports via `GetVoiceStatus.audio_route`, with rollback to the last confirmed route if the provider rejects a change.
- Ring/ringback/call-waiting tones still play on the call sink, so they follow whatever route Spkr selects — no separate toggle needed.

## Verification
- Structural check: braces/parens balanced (145/145, 996/996), zero leftover `tone_*` / `AUDIO_OP_TONE` references.
- `tests/pwnage110000/test_phone_ui_fixes.py`: 16 passed, 1 failed — the failure is `test_topbar_wifi_is_three_arc_fan_not_quarter_circle`, which I confirmed **also fails on the unmodified tree** (unrelated status-bar Wi-Fi test).
- Full native compile isn't possible in this environment because system `adwaita.h`/GTK4 dev headers aren't installed (`fatal error: 'adwaita.h' file not found`), so the change was validated by structural analysis rather than a build.

Note: I did not rebuild/deploy the binary here — if you have a device build step (e.g. the deploy manifest under `tools/beta/live/`), the dialer needs a rebuild to pick this up.
tokens used
1,374,967
[codeseeq] stopping owned bridge process (pid=34742)


now please make sure all is built and deployed to the live phone over ssh to root@10.11.12.99 using privkey ~wicked/.ssh/wicked_wqn_id_rsa 
