import subprocess as sp
import tempfile
import pathlib
import zipfile
import re
import os

output = pathlib.Path(
    "packs/CS35L41-NUXEL-AUDIO-REFERENCE.zip"
).resolve()
output.parent.mkdir(parents=True, exist_ok=True)

sources = [
    (
        "samsung-exynos9820",
        "https://github.com/LineageOS/android_kernel_samsung_exynos9820.git",
        "lineage-23.2"
    ),
    (
        "cirrus-official-sdk",
        "https://github.com/CirrusLogic/mcu-drivers.git",
        None
    ),
    (
        "linux-upstream",
        "https://github.com/torvalds/linux.git",
        None
    ),
]

def git(repo, *args):
    return sp.check_output(
        ["git", "-C", str(repo), *args]
    )

def wanted(path, name):
    p = path.lower()

    if name == "cirrus-official-sdk":
        return (
            p.startswith("cs35l41/")
            or p.startswith("common/")
            or p.startswith("bsp/")
            or p.startswith("license")
            or p.startswith("readme")
        )

    if p == "copying":
        return True

    if name == "samsung-exynos9820":
        if p.startswith("sound/soc/samsung/"):
            return True
        if p.startswith("arch/arm64/boot/dts/"):
            return any(x in p for x in (
                "beyond", "9820", "9825", "madera"
            ))
        if "beyond2lte" in p and "config" in p:
            return True

    return (
        p.startswith((
            "sound/", "drivers/", "include/",
            "documentation/"
        ))
        and bool(re.search(
            r"cs35l4[015]|madera|cs47l9[023]|"
            r"cirrus|abox|wm_adsp|cs_dsp",
            p
        ))
    )

with tempfile.TemporaryDirectory() as tmp:
    with zipfile.ZipFile(
        output, "w", zipfile.ZIP_DEFLATED
    ) as z:
        manifest = []

        for name, url, branch in sources:
            repo = pathlib.Path(tmp) / name

            cmd = [
                "git", "clone", "--depth=1",
                "--filter=blob:none", "--no-checkout"
            ]
            if branch:
                cmd += ["--branch", branch]

            sp.run(cmd + [url, str(repo)], check=True)

            sha = git(repo, "rev-parse", "HEAD").decode().strip()
            paths = git(
                repo, "ls-tree", "-r", "--name-only", "HEAD"
            ).decode().splitlines()

            selected = [
                p for p in paths if wanted(p, name)
            ]

            if not selected:
                raise RuntimeError(f"No source files: {name}")

            archive = pathlib.Path(tmp) / f"{name}.zip"

            sp.run([
                "git", "-C", str(repo), "archive",
                "--format=zip", "-o", str(archive),
                "HEAD", *selected
            ], check=True)

            with zipfile.ZipFile(archive) as src:
                for p in src.namelist():
                    if not p.endswith("/"):
                        z.writestr(
                            f"{name}/{p}", src.read(p)
                        )

            manifest.append(
                f"{name}\nURL: {url}\n"
                f"COMMIT: {sha}\n"
                f"SELECTED: {len(selected)}\n"
            )

        z.writestr(
            "SOURCE-PROVENANCE.txt",
            "\n".join(manifest)
        )

with zipfile.ZipFile(output) as z:
    assert z.testzip() is None

print(f"\nSOURCE PACK READY: {output}")
print(f"Size: {output.stat().st_size / 1048576:.2f} MB")
