"""Verify an R9 GitHub Actions artifact and stage it locally, without installing.

Run from repository root with gh authenticated. Review the build commit first.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

REPO = "illdynamics/nuxel"
RPM = "firefox-157.0.1-1.fc43.nuxel.r8.1.aarch64.rpm"
BUNDLE = "cosmic-m23b-r9.flatpak"
# Digests from the verified dist-git and source recipe, independent of the zip.
EXPECTED = {
    "firefox": {
        "firefox.spec": "708e18f599d9f5986e6e6f650ea0721fce87fbd4e1030b96f7f48d48420c8bbd",
        "sources": "b8de6bed27a291b2bd7c8aa1028d375680f6fee409cfcd0657e308ee38c3332c",
        "firefox-stop-candidate.patch": "e0c469402c452cd4a774c973ede33f626e165d6be3de9d2d8a1318dbba5fd4ab",
        "toolchain": "2dd48e81523f69349d6f4c3a18df43eabf5a52ebb75fabba7150f703b9e1b83d",
    },
    "cosmic": {
        "cosmic-hotplug.patch": "0aa0688f42d6fa23432e25cedfccc6f58ad7746aa7265c71fa1b6e8993e7f4d1",
        "io.github.cosmic_utils.camera.yml": "5ff53bb855a330d7b95ebf5947466a75ab93632ddc3b6bad3113f644bbdbe302",
    },
}
LISTED = {
    "firefox": {RPM, "firefox.spec", "sources", "firefox-stop-candidate.patch"},
    "cosmic": {BUNDLE, "cosmic-hotplug.patch", "io.github.cosmic_utils.camera.yml", "binary", "dependencies"},
}


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def api(suffix):
    return ["gh", "api", f"repos/{REPO}/actions/{suffix}"]


def get(suffix):
    return json.loads(subprocess.check_output(api(suffix)))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_files(root, kind):
    for name, value in EXPECTED[kind].items():
        require(digest(root / name) == value, f"Unexpected build input {name}")
    seen = set()
    for line in (root / "SHA256SUMS").read_text().splitlines():
        value, _, name = line.partition("  ")
        name = name.removeprefix("./")
        require(name in LISTED[kind] and name not in seen, "Unexpected checksum entry")
        require(digest(root / name) == value, f"Checksum mismatch for {name}")
        seen.add(name)
    require(seen == LISTED[kind], "Incomplete checksum list")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=list(EXPECTED))
    parser.add_argument("run", type=int)
    parser.add_argument("commit", help="Reviewed local commit or unambiguous prefix")
    parser.add_argument("destination", type=Path, help="New directory for the verified files")
    args = parser.parse_args()
    sha = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options",
                                   args.commit + "^{commit}"], text=True).strip()
    run = get(f"runs/{args.run}")
    require(run["head_sha"] == sha and run["head_repository"]["full_name"] == REPO
            and run["head_branch"] == "cs/pwn-cam-m23"
            and run["path"] == f".github/workflows/m23b-{args.kind}.yml",
            "Wrong source or workflow")
    require(run["conclusion"] == "success", f'No successful run ({run["status"]}, {run["conclusion"]})')
    matches = [a for a in get(f"runs/{args.run}/artifacts")["artifacts"]
               if a["name"] == f"{args.kind}-aarch64-{sha}" and not a["expired"]]
    require(len(matches) == 1, "Missing or ambiguous artifact")
    artifact = matches[0]
    require(artifact["workflow_run"]["head_sha"] == sha, "Wrong artifact commit")
    destination = args.destination
    require(not destination.exists(), "Use a fresh destination")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        archive = Path(tmp) / "build.zip"
        with archive.open("wb") as out:
            subprocess.run(api(f'artifacts/{artifact["id"]}/zip'), stdout=out, check=True)
        require(artifact["digest"] == "sha256:" + digest(archive), "Actions digest mismatch")
        root = Path(tmp) / "staged"
        root.mkdir()
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                name = entry.filename
                require(name == Path(name).name and name not in ("", ".", ".."), "Unsafe path")
                with z.open(entry) as src, (root / name).open("xb") as out:
                    shutil.copyfileobj(src, out)
        verify_files(root, args.kind)
        (root / "actions.json").write_text(json.dumps(artifact, indent=2) + "\n")
        root.rename(destination)
    print(sha, artifact["digest"], destination)
    print((destination / "SHA256SUMS").read_text(), end="")


if __name__ == "__main__":
    main()
