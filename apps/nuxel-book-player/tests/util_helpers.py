from pathlib import Path


def make_tree(root, names):
    root = Path(root)
    for name in names:
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"")
    return root
