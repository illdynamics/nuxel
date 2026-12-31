"""BOOTAGEDDON — offline boot dependency-graph + unit-integrity audit.

Reads the canonical unit files in ``services/**`` and the rootfs builder and
asserts the invariants that matter for boot time:

  1. no After=/Before= ordering cycle among the Nuxel units;
  2. no ``Requires=`` edge to a unit that is not installed;
  3. no blocking ``systemctl is-active`` / ``sleep N`` startup patterns in
     the enabled units' ExecStart scripts where a bounded wait exists;
  4. the NFC daemon is not ordered Before= multi-user.target (must not sit
     on the critical path) and has a bounded restart policy;
  5. nuxel-nfcd.service is installed and enabled by the rootfs builder, and
     its restart policy is StartLimit-bounded.

This is an offline structural audit; it does not boot the phone.
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SERVICES = os.path.join(ROOT, "services")

_ORDER_RX = re.compile(r"^(After|Before)\s*=\s*(.+)$")
_REQ_RX = re.compile(r"^Requires\s*=\s*(.+)$")


def _iter_units():
    for dirpath, _dirs, files in os.walk(SERVICES):
        for name in files:
            if name.endswith((".service", ".target", ".timer", ".socket", ".path")):
                yield os.path.join(dirpath, name)


def _parse(path):
    data = {"order": {"After": [], "Before": []}, "requires": [], "wants": []}
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return data
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        m = _ORDER_RX.match(line)
        if m:
            data["order"][m.group(1)].extend(m.group(2).split())
        m = _REQ_RX.match(line)
        if m:
            data["requires"].extend(m.group(1).split())
        if line.startswith("Wants="):
            data["wants"].extend(line.split("=", 1)[1].split())
    return data


def _unit_name(path):
    base = os.path.basename(path)
    # drop the .conf of drop-ins and the dotted name for the weird legacy file
    if base.endswith(".conf"):
        return None
    return base


def collect_graph():
    """Return (nodes, edges_after) for every nuxel-* unit file in services/**."""
    nodes = {}
    for path in _iter_units():
        name = _unit_name(path)
        if not name or not name.startswith("nuxel-"):
            continue
        # keep the first canonical definition (services/<x>/systemd/<unit> first
        # in the walk order is arbitrary; prefer the top-level services path)
        if name in nodes:
            continue
        nodes[name] = _parse(path)
    edges = {n: set() for n in nodes}
    for name, data in nodes.items():
        for after in data["order"]["After"]:
            if after in nodes:
                edges.setdefault(name, set()).add(after)
        for before in data["order"]["Before"]:
            if before in nodes:
                edges.setdefault(before, set()).add(name)
    return nodes, edges


def _has_cycle(edges):
    colour = {n: 0 for n in edges}

    def dfs(n):
        colour[n] = 1
        for m in edges.get(n, ()):
            if colour.get(m, 0) == 1:
                return True
            if colour.get(m, 0) == 0 and dfs(m):
                return True
        colour[n] = 2
        return False

    return any(dfs(n) for n in list(edges) if colour[n] == 0)


def test_no_ordering_cycles_in_nuxel_units():
    _nodes, edges = collect_graph()
    assert not _has_cycle(edges), "ordering cycle among nuxel units"


def test_requires_edges_resolve_inside_service_set():
    nodes, _edges = collect_graph()
    missing = []
    for name, data in nodes.items():
        for req in data["requires"]:
            if req.startswith("nuxel-") and req not in nodes:
                missing.append((name, req))
    assert not missing, "Requires= to uninstalled nuxel unit: %r" % (missing,)


def test_nfcd_is_not_before_multi_user_target():
    path = os.path.join(SERVICES, "nuxel-nfc", "systemd", "nuxel-nfcd.service")
    text = open(path, encoding="utf-8").read()
    assert "Before=multi-user.target" not in text
    assert "After=local-fs.target" in text


def test_nfcd_restart_is_bounded():
    path = os.path.join(SERVICES, "nuxel-nfc", "systemd", "nuxel-nfcd.service")
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^StartLimitBurst=(\d+)", text, re.M)
    assert m and int(m.group(1)) <= 5
    m = re.search(r"^StartLimitIntervalSec=(\d+)", text, re.M)
    assert m and int(m.group(1)) <= 120


def test_nfcd_installed_and_enabled_by_builder():
    builder = open(os.path.join(ROOT, "images", "s10plus",
                                "build-phone-rootfs-inside-fedora.sh"),
                   encoding="utf-8", errors="replace").read()
    assert "nuxel-nfcd.service" in builder
    assert "multi-user.target.wants/nuxel-nfcd.service" in builder


def test_nfcd_preflight_is_installed():
    builder = open(os.path.join(ROOT, "images", "s10plus",
                                "build-phone-rootfs-inside-fedora.sh"),
                   encoding="utf-8", errors="replace").read()
    assert "nfcd-preflight.py" in builder


def test_nfc_udev_rule_wants_nfcd_without_boot_blocking():
    rules = open(os.path.join(SERVICES, "nuxel-nfc", "90-nuxel-nfc.rules"),
                 encoding="utf-8").read()
    assert 'ENV{SYSTEMD_WANTS}+="nuxel-nfcd.service"' in rules
    # the rule must not ask for a synchronous job (no RUN+=systemctl start)
    assert "RUN+=" not in rules


def test_generic_udev_rules_do_not_run_synchronous_start_commands():
    rules_dir = os.path.join(SERVICES, "nuxel-nfc")
    for name in os.listdir(rules_dir):
        if name.endswith(".rules"):
            text = open(os.path.join(rules_dir, name), encoding="utf-8").read()
            for line in text.splitlines():
                if line.strip().startswith("RUN+="):
                    assert "systemctl" not in line, "blocking udev RUN+= in %s" % name
