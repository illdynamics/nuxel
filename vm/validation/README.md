# VM and rescue validation

Offline checks are run without starting VMs, containers, hardware tests or
deployment scripts:

```bash
python3 vm/validation/validate-fedora-rescue.py
bash -n scripts/fedora/**/*.sh
python3 -m py_compile scripts/fedora/**/*.py
jq empty vm/inventory/*.json vm/provisioning/fedora-host/*.json
```

`validate-fedora-rescue.py` checks schema parsing for the R3, integrated R1 handset and R2 Mac JSON manifests, referenced paths, provenance hashes, forbidden
binary/VM/secret file suffixes and symlink targets in the R3-added trees. It is
not a general replacement for repository-wide tests or CI.
