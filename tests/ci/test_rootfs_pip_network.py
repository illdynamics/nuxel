"""Regression gate for the S10+ release rootfs pip step.

The v0.9.26/v0.9.27 release workflows went red after the (expensive) Fedora
rootfs build with:

    ERROR: Could not find a version that satisfies the requirement
           onnxruntime==1.32.0 (from versions: none)
    ... Temporary failure in name resolution ...

That was not a bad pin: DNF had just resolved the Fedora repos from the
container, but the pip run inside `chroot "$STAGE"` had a stage resolver that
did not match the live container.  These checks keep the mitigation in place.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh"


def _builder() -> str:
    return BUILDER.read_text()


def _pip_block(text: str) -> str:
    start = text.index("chroot \"$STAGE\" python3 -m venv --system-site-packages /opt/nuxel-penguru-venv")
    end = text.index("build-speech.sh", start)
    return text[start:end]


def test_builder_freezes_a_resolver_into_the_stage_before_pip():
    text = _builder()
    pip = _pip_block(text)
    assert "install -Dm0644 /etc/resolv.conf \"$STAGE/etc/resolv.conf\"" in pip
    # the resolver copy must happen before the failing pip call
    assert pip.index("/etc/resolv.conf") < pip.index("pip install")


def test_pip_has_network_timeouts_and_retries():
    pip = _pip_block(_builder())
    assert "PIP_DEFAULT_TIMEOUT=120" in pip
    assert "PIP_RETRIES=10" in pip


def test_pip_uses_container_index_and_can_fall_back_to_pypi():
    pip = _pip_block(_builder())
    assert 'PIP_INDEX="${NUXEL_PIP_INDEX_URL:-${PIP_INDEX_URL:-}}"' in pip
    assert 'PIP_INDEX="" PIP_INDEX_URL="" install_penguru_python_deps' in pip


def test_pip_still_installs_the_pinned_runtime():
    pip = _pip_block(_builder())
    for pin in ("onnxruntime==1.32.0", "tokenizers==0.22.2", "numpy==2.5.5"):
        assert pin in pip, pin


def test_failure_is_reported_as_a_network_problem_not_a_bad_pin():
    pip = _pip_block(_builder())
    assert "not a bad pin" in pip
    assert "getent hosts pypi.org" in pip
    assert "exit 1" in pip
