#!/usr/bin/python3 -I
"""Run as root after installing the nquake RPM on Nuxel."""
import json
from pathlib import Path
import subprocess
import tempfile

app = "dev.nuxel.NQuake"
launcher = "/usr/libexec/nuxel-nquake/home-launch"
icon = f"{app}.png"
registry = Path("/etc/nuxel/app-registry/app_registry.json")
orientation = Path("/etc/nuxel/orientation/app-defaults.json")


def update(path, data):
    if data == json.loads(path.read_text()):
        return
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(data, out, indent=2)
        out.write("\n")
    staged = Path(out.name)
    staged.chmod(0o644)
    staged.replace(path)


subprocess.run(["rpm", "-q", "nquake"], check=True)
apps = json.loads(registry.read_text())
defaults = json.loads(orientation.read_text())
entry = dict(id=app, name="nQuake", type="native", url=f"{app}://", category="games",
             status="installed", package="nquake", native_binary=launcher,
             install_source=launcher, bridge_version="1", desktop_entry=f"{app}.desktop",
             icon_origin="gtk", iconAsset=f"/assets/app-icons/{icon}", docked=False,
             description="Quake III Arena client", capabilities=["audio:playback"])
apps["apps"] = [a for a in apps["apps"] if a.get("id") != app] + [entry]
defaults["apps"].setdefault(app, "landscape")
subprocess.run(["install", "-Dm755", Path(__file__).with_name("home-launch"), launcher], check=True)
subprocess.run(["install", "-Dm644", f"/usr/share/icons/hicolor/512x512/apps/{icon}",
                f"/usr/share/nuxel/assets/app-icons/{icon}"], check=True)
update(orientation, defaults)
update(registry, apps)
