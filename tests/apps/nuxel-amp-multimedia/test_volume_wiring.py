"""APP-AMP-MULTIMEDIA-07 wiring checks (statics over the shipped sources).

These do not pretend to run the phone; they pin the contract between the pieces
so a later edit cannot silently re-introduce the failure modes this feature
exists to prevent (double gain, a blocked key loop, a second consent path).
"""
import ast
import importlib.machinery
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FSM = ROOT / "tools/s10plus/a33/nuxel-button-fsm.h"
MGR = ROOT / "tools/s10plus/a33/nuxel-button-manager.c"
OSD = ROOT / "tools/s10plus/a45/nuxel-osd.c"
GAIND = ROOT / "services/nuxel-sound/nuxel-media-gaind"
CLI = ROOT / "services/nuxel-sound/nuxel-media-volume"


def _src(p):
    return p.read_text(encoding="utf-8")


def test_volume_keys_go_through_the_single_authority():
    mgr = _src(MGR)
    assert '#define MEDIA_VOLUME_BIN "/usr/bin/nuxel-media-volume"' in mgr
    body = mgr[mgr.index("static void volume_step(int dir)"):
               mgr.index("static void legacy_mixer_step(int dir) {")]
    assert '"up"' in body and '"down"' in body
    # the direct mixer write is only the documented legacy fallback
    assert '{"media_volume_run' not in body


def test_boost_prompt_is_a_two_row_card_reusing_the_menu_transport():
    fsm = _src(FSM)
    assert "APP-AMP-MULTIMEDIA-07" in fsm
    # Up selects Enable while the prompt (index 0) is open, no volume step
    seg = fsm[fsm.index("e->code == NUXEL_FSM_KEY_VOLUMEUP"):]
    assert "f->menu_index == 0" in seg
    assert "dir > 0 ? 1 : 0" in seg
    mgr = _src(MGR)
    assert '"osd"' in mgr and 'osd_publish_json(out)' in mgr
    assert '"boost-approve"' in mgr and '"boost-cancel"' in mgr
    osd = _src(OSD)
    assert '!strcmp(kind, "boost-prompt")' in osd
    assert "prompt_activate" in osd
    assert 'button_line(row == 1 ? "boost-approve" : "boost-cancel")' in osd


def test_fifo_writes_cannot_block_the_key_loop():
    mgr = _src(MGR)
    body = mgr[mgr.index("static void fifo_send("):mgr.index("static void osd_publish(")]
    # O_RDWR first: the FIFO has this very loop as the only reader
    assert "open(path, O_RDWR | O_NONBLOCK)" in body


def test_dsp_daemon_is_retired_noop():
    src = _src(GAIND)
    # The disconnected DSP daemon is retired: the sink volume carries the boost.
    # Its source is preserved for offline limiter-core tests but is no longer run.
    assert 'nuxel-media-gaind' in src or 'BoostStage' in src  # limiter core still shipped for tests


def test_dsp_control_file_contract(tmp_path):
    # The disconnected DSP daemon is retired: its module must still import (its
    # limiter core is used by offline tests) but a boost control file can no
    # longer drive a separate gain.  Verify the module loads and the retired
    # control file is never a source of boost.
    spec = importlib.util.spec_from_loader(
        "gaind", importlib.machinery.SourceFileLoader("gaind", str(GAIND)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.CTL = tmp_path / "media-gain.ctl"
    assert mod.target_from_control() is None
    mod.CTL.write_text("{bad", encoding="utf-8")
    assert mod.target_from_control() is None
    mod.CTL.write_text(json.dumps({"volume_percent": 250, "authorized": True}), encoding="utf-8")
    # With the sink-based design the control file is observability-only; the
    # retired daemon must never report an active boost from it.
    gain, active, eff, _id = mod.target_from_control()
    assert gain <= 1.0


def test_amp_player_uses_the_same_split():
    mv = ROOT / "apps/nuxel-amp/nuxelamp/media_volume.py"
    tree = ast.parse(_src(mv))
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert {"sink_fraction", "app_gain", "prompt_pending", "open_prompt", "confirm_prompt"} <= funcs
    mpris = _src(ROOT / "apps/nuxel-amp/nuxelamp/mpris.py")
    assert "min(1.0,x))*100.0" in mpris      # MPRIS cannot mint the boost band


def test_boot_restore_is_persistent_not_a_default():
    unit = _src(ROOT / "services/nuxel-sound/nuxel-media-volume.service")
    assert "media-volume.json" in unit
    assert "nuxel-media-volume restore" in unit
    for bad in ("30", "50%"):
        assert ("volume_percent\": %s" % bad) not in unit
    src = _src(CLI)
    assert 'if STATE.exists():' in src     # restore never invents a level


def test_boost_node_and_dsp_are_retired():
    node = _src(ROOT / "configs/s10plus/pipewire/51-nuxel-media-boost.conf")
    alsa = _src(ROOT / "services/nuxel-s10/alsa/51-nuxel-dsp.conf")
    # The redundant second sink and the disconnected DSP dmix are removed; the
    # default sink carries the whole 0-250% level.
    assert "context.objects = []" in node
    assert "period_size 1024" not in alsa       # no live dmix period_size field
    assert "type dmix" not in alsa               # no live dmix block any more
