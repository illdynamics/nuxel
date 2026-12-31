"""BOOTAGEDDON — boot profiler output regression tests (offline).

Exercises the pure parsing/rendering functions of
``tools/bootageddon/nuxel-boot-profile.py`` with real captured text samples
and asserts the machine-readable + human-readable contracts.
"""
import importlib.util
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _load():
    path = os.path.join(ROOT, "tools", "bootageddon", "nuxel-boot-profile.py")
    spec = importlib.util.spec_from_file_location("nuxel_boot_profile", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = _load()


def test_parse_analyze_time_kernel_userspace():
    text = ("Startup finished in 4.664s (kernel) + 16.652s (userspace) "
            "= 21.317s\n")
    out = MOD.parse_analyze_time(text)
    assert out["available"] is True
    assert out["phases_s"]["kernel"] == 4.664
    assert out["phases_s"]["userspace"] == 16.652
    assert out["total_s"] == 21.317


def test_parse_analyze_time_milliseconds_and_minutes():
    out = MOD.parse_analyze_time("Startup finished in 800ms (kernel) + 2min "
                                 "(userspace) = 2min 800ms\n")
    assert out["phases_s"]["kernel"] == 0.8
    assert out["phases_s"]["userspace"] == 120.0


def test_parse_analyze_time_unavailable_is_null_not_zero():
    out = MOD.parse_analyze_time("")
    assert out["available"] is False
    assert out["total_s"] is None


def test_parse_blame_rows():
    text = "41.592s nuxel-soundd.service\n 8.932s NetworkManager-wait-online.service\n"
    rows = MOD.parse_blame(text)
    assert rows[0] == {"unit": "nuxel-soundd.service", "seconds": 41.592}
    assert rows[1]["unit"] == "NetworkManager-wait-online.service"


def test_parse_critical_chain_rows():
    text = ("multi-user.target @45.985s\n"
            "└─nuxel-soundd.service @4.388s +41.592s\n")
    rows = MOD.parse_critical_chain(text)
    assert {"unit": "multi-user.target", "at_s": 45.985} in rows
    assert {"unit": "nuxel-soundd.service", "at_s": 4.388} in rows


def test_nfc_storm_counters_from_journal():
    text = "\n".join([
        "[   62.801] nfc nfc0: NUXEL nci rx: 40 00 03 00 10 01  mode=1 frame=1",
        "[   62.803] nfc nfc0: NUXEL nci rx: 40 01 14 00 02 0e  mode=1 frame=1",
        "[   62.958] nfc nfc0: NUXEL nci rx: 40 00 03 00 10 01  mode=1 frame=1",
        "[   62.960] nfc nfc0: NUXEL nci rx: 40 01 14 00 02 0e  mode=1 frame=1",
        "[   63.424] nfc nfc0: NUXEL nci rx: 41 03 01 00 mode=1 frame=1",
        "[   63.425] nfc nfc0: NUXEL nci rx: 6f 3f 01 81 mode=1 frame=1",
        "[   63.426] nfc nfc0: NUXEL nci rx: 6f 3f 01 82 mode=1 frame=1",
        "[   63.427] nfc nfc0: NUXEL nci rx: 6f 3f 01 83 mode=1 frame=1",
        "nfc nfc0: NUXEL: NCI runtime ready (CORE_RESET + CORE_INIT)",
        "nfc nfc0: NUXEL: boot-time NFC bring-up disabled (autostart=0);",
        "s3fwrn5_i2c 7-0027: NUXEL irq: read failed -5 (mode=1)",
        "nfc nfc0: NUXEL: NFC bring-up suppressed after 3 failed attempt(s) (-16)",
    ])
    c = MOD.parse_nuxel_nfc_log(text)
    assert c["available"] is True
    assert c["core_reset_rsp"] == 2      # duplicate pair from the old build
    assert c["core_init_rsp"] == 2
    assert c["rf_discover_rsp"] == 1
    assert c["proprietary_ntf_63f"] == 3
    assert c["nci_runtime_ready"] == 1
    assert c["autostart_disabled"] == 1
    assert c["irq_read_errors"] == 1
    assert c["setup_suppressed"] == 1


def test_nfc_storm_counters_single_pair_after_fix():
    text = "\n".join([
        "nfc nfc0: NUXEL nci rx: 40 00 03 00 10 01  mode=1 frame=1",
        "nfc nfc0: NUXEL nci rx: 40 01 14 00 02 0e  mode=1 frame=1",
        "nfc nfc0: NUXEL: NCI runtime ready (CORE_RESET + CORE_INIT)",
    ])
    c = MOD.parse_nuxel_nfc_log(text)
    assert c["core_reset_rsp"] == 1 and c["core_init_rsp"] == 1


def _fake_profile(kernel, userspace, home, core_reset, failed, configuration="baseline"):
    return {
        "configuration": configuration,
        "identity": {"collected_at_utc": "2026-12-27T00:00:00Z",
                     "kernel": "4.14.253", "model": "SM-G975F",
                     "nuxel_version": "0.9.90", "boot": {"boot_id": "abc"}},
        "timings": {"kernel_s": kernel, "userspace_s": userspace,
                    "systemd_total_s": (None if kernel is None
                                        else round(kernel + userspace, 3)),
                    "home_ready_s": home, "daily_ready_s": None,
                    "kernel_boot_epoch": 1700000000},
        "readiness": {"home": {"ready": True, "path": "/run/nuxel-home.state"},
                      "lockscreen": {"ready": True, "path": "/run/nuxel/boot-locked"},
                      "telephony": {"registered": True, "source": "mmcli"},
                      "network": {"up": True, "source": "nmcli"},
                      "graphical": {"compositor": "nuxel-wl-fb", "launcher": "nuxel-ui"}},
        "systemd": {"analyze_time": {"available": True, "raw": "x"},
                    "blame": [], "critical_chain": [],
                    "unit_failures": [{"unit": "u%d" % i} for i in range(failed)],
                    "restarts": [], "timers": [], "unit_states": {}},
        "nfc": {"available": True, "core_reset_rsp": core_reset,
                "core_init_rsp": core_reset, "proprietary_ntf_63f": 0,
                "irq_read_errors": 0, "setup_suppressed": 0,
                "nci_runtime_ready": 1, "autostart_disabled": 1,
                "setup_failed": 0, "nci_rx_frames": core_reset, "rf_discover_rsp": 1},
        "irqs": {"available": True, "total": 0, "rows": []},
        "cpu_memory": {"cpu": {}, "memory_kb": {}, "load": None},
        "storage": {"mounts": [], "statvfs": {}},
        "errors": [],
    }


def test_render_markdown_contains_all_sections():
    doc = _fake_profile(4.6, 17.2, 17.4, 2, 1)
    md = MOD.render_markdown(doc)
    for needle in ("## Timings", "## NFC storm counters", "## Readiness",
                   "## Systemd", "## IRQ activity", "kernel boot epoch"):
        assert needle in md
    assert "| kernel | 4.600 |" in md
    assert "| userspace | 17.200 |" in md
    assert "Home ready (interactive) | 17.400" in md


def test_compare_across_three_boots_median_and_worst():
    base = [dict(_fake_profile(4.6, 17.3 + i * 0.1, 17.5, 2, 1), configuration="baseline")
            for i in range(3)]
    cand = [dict(_fake_profile(4.6, 15.0 + i * 0.1, 15.2, 1, 0), configuration="candidate")
            for i in range(3)]
    stats = MOD.compare_runs(base + cand)
    assert stats["baseline"]["n"] == 3
    assert stats["baseline"]["userspace_s"]["median"] == 17.4
    assert stats["baseline"]["userspace_s"]["worst"] == 17.5
    assert stats["candidate"]["userspace_s"]["median"] == 15.1
    delta = stats["delta_baseline_to_candidate"]
    assert delta["userspace_s"] == round(15.1 - 17.4, 3)
    assert stats["baseline"]["core_reset_rsp"]["median"] == 2
    assert stats["candidate"]["core_reset_rsp"]["median"] == 1


def test_compare_handles_missing_values_without_inventing_them():
    doc = _fake_profile(None, 16.0, None, 1, 0)
    stats = MOD.compare_runs([doc])
    assert stats["baseline"]["kernel_s"]["median"] is None
    assert stats["baseline"]["home_ready_s"]["median"] is None


def test_cli_writes_json_and_markdown(tmp_path, capsys):
    out = tmp_path / "p.json"
    rep = tmp_path / "p.md"
    rc = MOD.main(["--quick", "--out", str(out), "--report", str(rep),
                   "--group", "candidate"])
    assert rc == 0
    doc = json.loads(out.read_text())
    assert doc["schema"] == "nuxel.boot-profile/1"
    assert "timings" in doc and "nfc" in doc
    assert os.path.isfile(rep)


def test_actual_minute_long_diagnostic():
    parsed = MOD.parse_analyze_time("Startup finished in 4.549s (kernel) + "
                                    "1min 17.350s (userspace) = 1min 21.899s")
    assert parsed["phases_s"] == {"kernel": 4.549, "userspace": 77.35}
    assert parsed["total_s"] == 81.899
    assert MOD.parse_blame("1min 4.5s a.service")[0]["seconds"] == 64.5
    assert MOD.parse_critical_chain("demo.target @1min 14s")[0]["at_s"] == 74


def test_partial_log_and_home_log_do_not_prove_readiness(monkeypatch):
    def run(argv, **kwargs):
        return {"rc": 0, "out": "disconnected" if argv[0] == "nmcli"
                else "[ 5540.0] kernel: late entry"}
    monkeypatch.setattr(MOD, "_run", run)
    monkeypatch.setattr(MOD, "_read", lambda *a: None)
    monkeypatch.setattr(MOD, "_file_age_s", lambda p: {"exists": True, "mtime_epoch": 42})
    doc = MOD.profile()
    assert doc["readiness"]["network"]["up"] is False
    assert doc["readiness"]["home"]["ready"] is None
    assert doc["timings"]["daily_ready_s"] is None
    assert doc["timings"]["home_ready_s"] is None
    assert doc["nfc"]["core_reset_rsp"] is None


def cold_fixture():
    doc = _fake_profile(4, 50, None, None, 0)
    doc["identity"].update(boot_mode="NORMAL", touchscreen_registered=True)
    doc.update(boot_kind="cold", previous_id="previous", battery={"capacity": 69}, timeline={"T0": None, "T13": None})
    obs = {"boot_id": "abc", "off_interval": dict(
        continuous=True, seconds=0, clock="video:a", source="verified shutdown",
        uncertainty_s=.02), "events": {
        "T0": dict(seconds=61, clock="video:a", source="button", uncertainty_s=.02),
        "T13": dict(seconds=82, clock="video:a", source="touch response", uncertainty_s=.03),
    }}
    return doc, obs


def test_observations_bound_to_boot_clock_and_kind():
    import pytest
    doc, obs = cold_fixture()
    obs["boot_id"] = "wrong"
    with pytest.raises(ValueError, match="boot ID"):
        MOD.apply_observations(doc, obs)
    obs["boot_id"] = "abc"
    obs["events"]["T13"]["clock"] = "video:b"
    with pytest.raises(ValueError, match="clock"):
        MOD.apply_observations(doc, obs)
    obs["events"]["T13"]["clock"] = "video:a"
    MOD.apply_observations(doc, obs)
    assert doc["timings"]["power_to_touch_uncertainty_s"] == .05
    with pytest.raises(ValueError, match="duplicate"):
        MOD.compare_runs([doc, doc])
    metrics = MOD.compare_runs([doc])
    assert metrics["baseline-cold"]["power_to_responsive_lockscreen_s"]["worst"] == 21
    assert "21.000" in MOD.render_compare(metrics)


def test_cold_review_requires_normal_autonomous_power_cycle():
    import pytest
    for changes in ({"boot_mode": "CHARGER_LPM"}, {"touchscreen_registered": False},
                    {"boot_mode": None}):
        doc, obs = cold_fixture()
        doc["identity"].update(changes)
        with pytest.raises(ValueError, match="NORMAL"):
            MOD.apply_observations(doc, obs)
    for changes in ({"previous_id": "abc"}, {"boot_kind": "warm"}, {"battery": {"capacity": 96}}):
        doc, obs = cold_fixture()
        doc.update(changes)
        with pytest.raises(ValueError):
            MOD.apply_observations(doc, obs)


def test_cold_off_interval_includes_uncertainty_and_is_rechecked():
    import pytest
    doc, obs = cold_fixture()
    for changes in ({"continuous": False}, {"seconds": 1}, {"clock": "host:b"},
                    {"seconds": float("nan")}):
        with pytest.raises(ValueError):
            MOD.apply_observations(doc, dict(obs, off_interval=dict(obs["off_interval"], **changes)))
    with pytest.raises(ValueError, match="continuous"):
        MOD.compare_runs([doc])
    MOD.apply_observations(doc, obs)
    doc["timings"]["power_to_responsive_lockscreen_s"] = 12
    with pytest.raises(ValueError, match="timing"):
        MOD.compare_runs([doc])
    doc["identity"]["boot_mode"] = "CHARGER_LPM"
    with pytest.raises(ValueError, match="NORMAL"):
        MOD.compare_runs([doc])


def test_dmesg_markers_keep_original_clock_and_do_not_claim_visibility():
    import runpy
    capture = runpy.run_path(os.path.join(ROOT, "tools", "bootageddon", "capture-boot.py"))
    doc = {"timeline": {"T3": None, "T4": None, "T7": None}}
    capture["attach_markers"](doc, """
[    2.280889] nuxel-init: NUXEL_MARKER INITRAMFS_EXECUTED
[    2.382273] nuxel-init: NUXEL_MARKER ROOTFS_MOUNTED
[    2.555555] nuxel-console: /dev/ttyGS0 ready - live channel UP
[    2.555558] nuxel-console: /dev/ttyGS0 ready - live channel UP
[    3.780068] NUXEL_ANIM_MARKER FIRST_FRAME_COMMITTED
[    7.498397] host kernel: nuxel-init: NUXEL_MARKER MP4_FIRST_FRAME_READY
[   55.447127] NUXEL_ANIM_MARKER ANIMATION_STOPPED
""")
    assert doc["timeline"]["T3"]["seconds"] == 2.280889
    assert doc["timeline"]["T4"]["seconds"] == 2.382273
    assert doc["timeline"]["T7"] is None
    assert doc["kernel_markers_s"]["console_ready"] == 2.555555
    assert doc["kernel_markers_s"]["animation_commit"] == 3.780068
    assert doc["kernel_markers_s"]["animation_stopped"] == 55.447127
    assert "animation_observed" not in doc["kernel_markers_s"]
