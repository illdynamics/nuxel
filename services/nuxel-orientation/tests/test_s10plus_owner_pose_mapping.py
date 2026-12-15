"""R9 regression: measured S10+ gravity -> named pose -> output transform.

Offline assertions only. The physical screen and touch still need owner acceptance.
"""
import json
from pathlib import Path

import pytest

from nuxel_orientation.apply import transform_for
from nuxel_orientation.policy import Orientator
from nuxel_orientation.sensors import apply_mount_matrix, G_MS2, gravity_magnitude


@pytest.mark.parametrize("raw,pose,transform", [
    ((-34, 3298, 2349), 0, "normal"),
    ((3603, -55, 1979), 90, "270"),
    ((-3203, 286, 2136), 270, "90"),
    ((-37, 3298, 2345), 0, "normal"),
    # Idealized reverse-portrait regression vector, not a measured pose.
    ((0, -4096, 0), 180, "180"),
])
def test_s10plus_owner_pose_to_output(raw, pose, transform):
    root = Path(__file__).resolve().parents[3]
    cfg = json.loads((root / "configs/nuxel/orientation/orientation.json").read_text())
    matrix = cfg["sensor"]["mount_matrix"]["matrix"]
    vector = apply_mount_matrix(raw, matrix)
    mag = gravity_magnitude(vector)
    vector = tuple(v * G_MS2 / mag for v in vector)
    assert Orientator("auto", cfg).classify(vector) == (pose, "good")
    assert transform_for(pose, cfg) == transform
