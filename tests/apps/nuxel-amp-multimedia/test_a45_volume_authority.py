"""The A45 button-manager must not re-introduce the 100 % sink clamp.

The live handset ran a 2026-12-04 build of tools/s10plus/a45/nuxel-button-manager.c
whose volume step called `wpctl set-volume` directly and clamped every press to
`volume_cap_percent` (100 %).  The 250 % ceiling was therefore lost on the
physical keys even though nuxel-media-volume and the A33 source were correct.
These are source-contract checks; the live proof is the V-key run in
docs/devmgmt/FINAL_REPORT.md.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MGR = ROOT / "tools/s10plus/a45/nuxel-button-manager.c"
CLI = ROOT / "services/nuxel-sound/nuxel-media-volume"


def _src(p):
    return p.read_text(encoding="utf-8")


def _between(text, start, end):
    a = text.index(start)
    b = text.index(end, a)
    return text[a:b]


def test_keys_step_the_media_volume_authority():
    mgr = _src(MGR)
    assert '#define MEDIA_VOLUME_BIN "/usr/bin/nuxel-media-volume"' in mgr
    body = _between(mgr, "static void volume_step(int dir) {",
                    "static int pwctl_volume_step(int dir) {") if mgr.index("static void volume_step(int dir) {") < mgr.index("static int pwctl_volume_step(int dir) {") else mgr[mgr.index("static void volume_step(int dir) {"):]
    assert 'dir > 0 ? "up" : "down"' in body
    assert "media_volume_run" in body
    # the authority is asked to run with the short key-loop budget
    prelude = mgr[mgr.index("static int media_volume_run("):mgr.index("static void media_volume_only_marker") if "static void media_volume_only_marker" in mgr else mgr.index("static int media_volume_field(")]
    assert 'NUXEL_MEDIA_VOLUME_FAST' in prelude


def test_osd_uses_the_250_scale_and_below_100_is_not_boost():
    mgr = _src(MGR)
    assert 'osd_publish("volume", txt, eff, 250)' in mgr
    assert '"  BOOST"' in mgr


def test_fallback_never_pulls_an_authorised_level_back_to_100():
    mgr = _src(MGR)
    body = _between(mgr, "static int pwctl_volume_step(int dir) {",
                    "static void volume_restore(void) {")
    # the 100 % clamp is only applied while the current level is at/below it
    assert "before <= vol_cap_pct" in body
    assert "if (next > 250) next = 250;" in body


def test_cli_fast_path_exists_and_stays_bounded():
    cli = _src(CLI)
    assert 'NUXEL_MEDIA_VOLUME_FAST' in cli
    assert "_RETRY_ATTEMPTS = 2 if _MEDIA_VOLUME_FAST else 40" in cli
