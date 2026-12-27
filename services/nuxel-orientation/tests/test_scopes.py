"""Application-scoped orientation lifecycle (pure OrientationScopes model).

Covers the mission-required scenarios: previous-state capture, restoration of
the exact previous policy, crash/termination cleanup, stale ownership,
repeated transitions, background/foreground handling and persistence.
"""
import pytest

from nuxel_orientation import scopes
from nuxel_orientation.scopes import (
    OrientationScopes, ScopeError, allowed_pose_for_orientation,
)


def capture(mode, effective, auto=None, locked=None):
    if auto is None:
        auto = mode.startswith("auto")
    if locked is None:
        locked = not auto
    return {"mode": mode, "effective_orientation": effective, "auto": auto,
            "locked": locked}


def test_fixed_pose_required():
    with pytest.raises(ScopeError):
        scopes.validate_pose("auto")
    with pytest.raises(ScopeError):
        scopes.validate_pose("auto-landscape")
    assert scopes.validate_pose("landscape") == "landscape"


def test_app_id_validation():
    for bad in (None, "", ".", "..", "a/b", "x\0y"):
        with pytest.raises(ScopeError):
            scopes.validate_app_id(bad)
    assert scopes.validate_app_id("com.stremio.Stremio") == "com.stremio.Stremio"


def test_allowed_pose_for_orientation_matches_policy():
    assert allowed_pose_for_orientation(0) == "portrait"
    assert allowed_pose_for_orientation(90) == "landscape"
    assert allowed_pose_for_orientation(180) == "reverse-portrait"
    assert allowed_pose_for_orientation(270) == "reverse-landscape"


def test_begin_captures_and_applies():
    s = OrientationScopes()
    a = s.begin("org.app.A", "landscape", capture("portrait", 0))
    assert a == {"kind": "apply", "pose": "landscape", "app_id": "org.app.A",
                 "reason": "begin"}
    assert s.snapshot()["mode"] == "portrait"
    assert s.snapshot()["effective_orientation"] == 0
    assert s.current() == ("org.app.A", "landscape")


def test_release_restores_exact_previous_state():
    for mode, effective in (("portrait", 0), ("landscape", 90),
                            ("reverse-portrait", 180), ("reverse-landscape", 270)):
        s = OrientationScopes()
        s.begin("com.stremio.Stremio", "landscape", capture(mode, effective))
        r = s.release("com.stremio.Stremio")
        assert r["kind"] == "restore"
        assert r["pose"] == effective
        assert r["mode"] == mode
        assert s.snapshot() is None and s.frames() == []


def test_auto_rotation_restored_after_scope():
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("auto", 90))
    r = s.release("com.stremio.Stremio")
    assert r["kind"] == "restore" and r["mode"] == "auto" and r["auto"] is True


def test_double_begin_is_idempotent_noop():
    s = OrientationScopes()
    first = s.begin("A", "landscape", capture("portrait", 0))
    second = s.begin("A", "landscape", capture("portrait", 0))
    assert first["kind"] == "apply"
    assert second is None
    assert len(s.frames()) == 1


def test_begin_while_active_does_not_overwrite_snapshot():
    s = OrientationScopes()
    s.begin("A", "landscape", capture("portrait", 0))
    s.release("A")
    # NEW snapshot on the next scope.  While stacked, a second app must NOT
    # replace the pre-scope snapshot.
    s.begin("B", "landscape", capture("portrait", 0))
    s.begin("C", "reverse-landscape", {})  # capture ignored: stack non-empty
    assert s.snapshot()["mode"] == "portrait"
    assert s.release("C")["kind"] == "apply"  # falls back to B's pose
    r = s.release("B")
    assert r["kind"] == "restore" and r["mode"] == "portrait"


def test_stacked_apps_switch_correctly():
    s = OrientationScopes()
    s.begin("A", "landscape", capture("portrait", 0))
    s.begin("B", "reverse-landscape", {})
    assert s.current() == ("B", "reverse-landscape")
    s.release("B")
    assert s.current() == ("A", "landscape")
    s.release("A")
    assert s.frames() == []


def test_release_unknown_is_noop():
    s = OrientationScopes()
    assert s.release("never.started") is None


def test_crash_cleanup_in_reconcile():
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("portrait", 0))
    # App vanished from every toplevel: frame must be dropped.
    actions = s.reconcile([], identify=None, present_app_ids=[])
    kinds = [a["kind"] for a in actions]
    assert "drop" in kinds
    assert s.frames() == []
    # And the next reconcile restores the snapshot exactly once.
    actions = s.reconcile([], present_app_ids=[])
    assert any(a["kind"] == "restore" and a["mode"] == "portrait" for a in actions)


def test_backgrounded_but_present_kept_then_restored_on_return():
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("portrait", 0))
    # Backgrounded (Home focused / Stremio still mapped as a toplevel).
    actions = s.reconcile(["nuxel-pwa-host"],
                          present_app_ids=["nuxel-pwa-host", "com.stremio.Stremio"])
    assert s.frames() != []  # kept, not dropped
    assert not any(a["kind"] == "apply" for a in actions)
    # Returns to foreground: re-asserted.
    actions = s.reconcile(["Stremio"],
                          present_app_ids=["nuxel-pwa-host", "com.stremio.Stremio"],
                          foreground_present=True)
    assert any(a["kind"] == "apply" and a["pose"] == "landscape" for a in actions)


def test_stale_background_frame_is_dropped():
    now = [1000.0]
    s = OrientationScopes(clock=lambda: now[0], stale_after=30.0)
    s.begin("com.stremio.Stremio", "landscape", capture("portrait", 0))
    s.reconcile(["nuxel-pwa-host"],
                present_app_ids=["nuxel-pwa-host", "com.stremio.Stremio"])
    now[0] += 31.0
    actions = s.reconcile(["nuxel-pwa-host"],
                          present_app_ids=["nuxel-pwa-host", "com.stremio.Stremio"])
    assert any(a["kind"] == "drop" and a.get("reason") == "stale" for a in actions)
    assert s.frames() == []


def test_fuzzy_identity_binding():
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("portrait", 0))
    actions = s.reconcile(["Stremio"], identify=lambda c: "com.stremio.Stremio")
    assert any(a["kind"] == "apply" for a in actions)


def test_release_all_then_restore_once():
    s = OrientationScopes()
    s.begin("A", "landscape", capture("landscape", 90))
    action = s.release_all()
    assert action["kind"] == "restore" and action["mode"] == "landscape"
    assert s.release_all() is None


def test_persistence_roundtrip():
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("reverse-portrait", 180))
    doc = s.to_document()
    r = OrientationScopes.from_document(doc)
    assert r.snapshot() == s.snapshot()
    assert r.current() == ("com.stremio.Stremio", "landscape")
    action = r.release("com.stremio.Stremio")
    assert action["mode"] == "reverse-portrait" and action["pose"] == 180


def test_corrupt_persistence_drops_bad_frames():
    doc = {"snapshot": {"mode": "portrait", "effective_orientation": 0},
           "stack": [{"app_id": "", "pose": "auto"},
                     {"app_id": "ok.App", "pose": "landscape"},
                     {"app_id": "x/y", "pose": "landscape"}]}
    r = OrientationScopes.from_document(doc)
    assert r.frames() == [{"app_id": "ok.App", "pose": "landscape",
                           "surface_id": None,
                           "started_epoch": None, "backgrounded_epoch": None}]


def test_reconcile_without_listing_keeps_active_only():
    # present_app_ids=None means "cannot tell": only ACTIVE counts.
    s = OrientationScopes()
    s.begin("A", "landscape", capture("portrait", 0))
    actions = s.reconcile([], present_app_ids=None)
    assert any(a["kind"] == "drop" for a in actions)


def test_retarget_snapshot_keeps_global_policy_distinct_from_app_override():
    """QS while a forced app is foreground: the app keeps its override, the
    global policy change is recorded and applies when the scope is released."""
    s = OrientationScopes()
    s.begin("com.stremio.Stremio", "landscape", capture("auto", 0))
    assert s.current() == ("com.stremio.Stremio", "landscape")
    assert s.retarget_snapshot("reverse-portrait", 180) is True
    assert s.current() == ("com.stremio.Stremio", "landscape")
    snap = s.snapshot()
    assert snap["mode"] == "reverse-portrait"
    assert snap["effective_orientation"] == 180
    action = s.release("com.stremio.Stremio")
    assert action["kind"] == "restore"
    assert action["mode"] == "reverse-portrait"
    assert action["pose"] == 180


def test_retarget_snapshot_is_noop_without_active_scope():
    s = OrientationScopes()
    assert s.retarget_snapshot("auto", 0) is False
    assert s.snapshot() is None
