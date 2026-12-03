"""Static acceptance for the shell surfaces (lockscreen / Quick Settings)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HOME = ROOT / 'pwa/nuxel-home'


class LockscreenVisualizationTests(unittest.TestCase):
    def setUp(self):
        self.js = (HOME / 'js/amp-lockscreen.js').read_text()

    def test_card_renders_without_viz_optin(self):
        self.assertIn('applyStatus', self.js)
        self.assertNotIn('if (!card.hidden && playing)', self.js)
        self.assertIn("rpc('status')", self.js)

    def test_audio_reactive_modes(self):
        for mode in ('spectrum', 'peak', 'mirror', 'oscilloscope', 'off'):
            self.assertIn(mode, self.js)
        self.assertIn('frame.levels', self.js)
        self.assertIn('frame.wave', self.js)

    def test_mode_and_toggle_persisted(self):
        self.assertIn('localStorage.setItem(STORE', self.js)
        self.assertIn('pref.enabled', self.js)

    def test_display_off_suspends_and_resumes(self):
        self.assertIn("display-off", self.js)
        self.assertIn('release-display', self.js)
        self.assertIn('visibilitychange', self.js)
        self.assertIn('MutationObserver', self.js)

    def test_transport_requires_real_trusted_input(self):
        self.assertIn('e.isTrusted', self.js)
        self.assertIn("doTransport('previous')", self.js)
        self.assertIn("doTransport('next')", self.js)

    def test_does_not_cover_auth_area(self):
        self.assertIn("meta.after(card)", self.js)  # stays in lockscreen-meta, not over auth
        self.assertIn('auth.hidden', self.js)


class QuickSettingsMediaTests(unittest.TestCase):
    def setUp(self):
        self.js = (HOME / 'js/qs-media.js').read_text()
        self.lock = (HOME / 'js/qs-media-lock.js').read_text()
        self.html = (HOME / 'index.html').read_text()
        self.css = (HOME / 'css/qs-media.css').read_text()

    def test_loaded_in_existing_quick_settings_area(self):
        self.assertIn('id="qs-media"', self.html)
        self.assertIn('js/qs-media.js', self.html)
        self.assertIn('js/qs-media-lock.js', self.html)
        self.assertIn('css/qs-media.css', self.html)

    def test_metadata_progress_and_controls(self):
        for token in ('title', 'artist', 'album', 'progress-fill', 'times', 'previous', 'play-pause', 'next'):
            self.assertIn(token, self.js)
        self.assertIn('art_url', self.js)

    def test_capability_aware_buttons(self):
        self.assertIn('can_go_previous', self.js)
        self.assertIn('can_go_next', self.js)

    def test_swipe_and_clear_all_protected(self):
        self.assertIn("pointerdown', 'pointerup', 'pointermove', 'pointercancel'", self.js)
        self.assertIn('qs-media-refused', self.js)
        self.assertIn('clear-all', self.lock)

    def test_disabled_preference_hides_and_stays_hidden(self):
        self.assertIn('persistent_card_enabled', self.js)
        self.assertIn('!persistentCardEnabled', self.js)

    def test_no_clear_all_override_for_ordinary_notifications(self):
        # only the media card is guarded; no global dismissal changes
        code = re.sub(r'^\s*(//|\*).*$', '', self.lock, flags=re.M)
        self.assertNotIn('.qs-notification-card', code)

    def test_boost_badge(self):
        self.assertIn('BOOST', self.js)
        self.assertIn('ffc440', self.css)

    def test_volume_slider_uses_shared_state(self):
        self.assertIn("rpc('volume-set'", self.js)
        self.assertNotIn('wpctl', self.js)


class OsdTests(unittest.TestCase):
    def test_boost_region_and_consent(self):
        js = (HOME / 'js/osd.js').read_text()
        self.assertIn('boost_threshold', js)
        self.assertIn('volume-consent', js)
        self.assertIn('volume-consent-approve', js)
        self.assertIn('volume-consent-cancel', js)

    def test_native_osd_consent(self):
        c = (ROOT / 'tools/s10plus/a45/nuxel-osd.c').read_text()
        self.assertIn('volume-consent', c)
        self.assertIn('consent_activate', c)
        self.assertIn('volume-consent-approve', c)
        self.assertIn('OSD_CONSENT_FILE', c)
        self.assertIn('boost_threshold', c)


class KeyManagerTests(unittest.TestCase):
    def test_state_machine_present(self):
        c = (ROOT / 'tools/s10plus/a45/nuxel-button-manager.c').read_text()
        self.assertIn('media_volume_step', c)
        self.assertIn('VOLUME_CONSENT_REQUEST', c)
        self.assertIn('media_volume_cmd', c)
        self.assertIn('MEDIA_VOLUME_BIN', c)
        self.assertIn('volume-consent-approve', c)
        self.assertIn('volume-consent-cancel', c)
        self.assertIn('screen_locked_now', c)
        self.assertIn('KEY_VOLUMEUP', c)  # still the same physical event source

    def test_no_direct_200_write_from_keys(self):
        c = (ROOT / 'tools/s10plus/a45/nuxel-button-manager.c').read_text()
        # the key path never requests 200 directly; it steps by +5
        self.assertNotIn('set %d", 200', c)
        self.assertIn('next = pct + 5', c)


class DesktopVisibilityTests(unittest.TestCase):
    def test_amp_icon_asset_present(self):
        self.assertTrue((ROOT / 'assets/nuxel-amp-appicon.png').is_file())
        icon = (ROOT / 'apps/nuxel-amp/org.nuxel.Amp.desktop').read_text()
        self.assertIn('Icon=org.nuxel.Amp', icon)

    def test_apps_js_amp_entry_uses_registry_asset(self):
        js = (HOME / 'js/apps.js').read_text()
        block = js[js.index("'org.nuxel.Amp':"):]
        block = block[:block.index('},')]
        self.assertIn("iconAsset: '/assets/nuxel-amp-appicon.png'", block)


if __name__ == '__main__':
    unittest.main()
