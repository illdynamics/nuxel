#!/usr/bin/env python3
"""Mission 12 five-eye photo evidence collector.

For each physical sensor: acquire the runtime switch lease, capture a genuine
RAW10 frame (via the persistent native rawdump), convert it with the native ISP with the matching sensor profile
(raw2jpeg: native demosaic + scale + orientation + front mirror), keep the RAW and
the JPEG, and record the sensor identity, node, resolution, exposure/gain
controls, frame sequence, timestamp and SHA-256 hashes.

Artifacts go to /root/cam-m12-final/optical/ (outside git).
"""
import hashlib, json, os, subprocess, sys, time

SENSORS = {
    "rear_main":  {"sensor": "S5K2L4", "dev": "/dev/video0", "w": 2016, "h": 1512, "fps": 30,
                   "orientation": "clockwise", "mirror": False, "sub": "s5k2l4", "label": "rear-main-s5k2l4"},
    "rear_wide":  {"sensor": "S5K3P9", "dev": "/dev/video1", "w": 2304, "h": 1728, "fps": 60,
                   "orientation": "clockwise", "mirror": False, "sub": "s5k3p9", "label": "rear-ultrawide-s5k3p9"},
    "rear_tele":  {"sensor": "S5K3M3", "dev": "/dev/video2", "w": 2016, "h": 1512, "fps": 30,
                   "orientation": "clockwise", "mirror": False, "sub": "s5k3m3", "label": "rear-telephoto-s5k3m3"},
    "front_main": {"sensor": "S5K3J1", "dev": "/dev/video2", "w": 1824, "h": 1368, "fps": 30,
                   "orientation": "counterclockwise", "mirror": True, "sub": "s5k3j1", "label": "front-main-s5k3j1"},
    "front_aux":  {"sensor": "S5K4HA", "dev": "/dev/video3", "w": 3104, "h": 2326, "fps": 24,
                   "orientation": "counterclockwise", "mirror": True, "sub": "s5k4ha", "label": "front-wide-s5k4ha"},
}
RUNTIME = "/usr/lib/nuxel/nuxel-camera-runtime"
RAW2JPEG = "/root/cam-m12-final/raw2jpeg.py"
RAWX = "/usr/local/libexec/nuxel-camera-rawdump"
CAPTURE_AE = "/root/cam-m12-final/capture-ae.py"
OUT = os.environ.get("NUXEL_M12_OUT", "/root/cam-m12-final/optical")
CALIBRATION_DIR = "/etc/nuxel/camera/calibration"

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def subdev_node(sub):
    for node in sorted(os.listdir("/sys/class/video4linux")):
        if not node.startswith("v4l-subdev"): continue
        try: n = open("/sys/class/video4linux/%s/name" % node).read().strip()
        except OSError: continue
        if n.startswith(sub + " "): return "/dev/" + node
    return None

def ctl(subdev, mid):
    # read a standard V4L2 control via v4l2 ioctl helper (python)
    import fcntl, struct
    try:
        fd = os.open(subdev, os.O_RDWR | os.O_NONBLOCK)
        try:
            b = bytearray(struct.pack("<Ii", mid, 0))
            fcntl.ioctl(fd, 0xC008561B, b)
            return struct.unpack_from("<i", b, 4)[0]
        finally: os.close(fd)
    except Exception:
        return None

V4L2_CID_EXPOSURE = 0x00980911
V4L2_CID_ANALOGUE_GAIN = 0x009e0903

def main():
    role = sys.argv[1] if len(sys.argv) > 1 else None
    n_photos = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    roles = [role] if role else list(SENSORS)
    manifest = os.path.join(OUT, "FIVE_EYES_MANIFEST.json")
    meta_all = json.load(open(manifest)) if os.path.exists(manifest) else {}
    os.makedirs(OUT, exist_ok=True)
    for r in roles:
        s = SENSORS[r]
        calibration = os.path.join(CALIBRATION_DIR, s["sub"] + "-" + {
            "rear_main": "rear-main", "rear_wide": "rear-ultrawide",
            "rear_tele": "rear-telephoto", "front_main": "front-main",
            "front_aux": "front-aux"}[r] + ".json")
        encode_env = dict(os.environ, NUXEL_M12_CALIBRATION=calibration,
                          NUXEL_M12_ROLE=r)
        raw = os.path.join(OUT, s["label"] + ".raw")
        jpg = os.path.join(OUT, s["label"] + ".jpg")
        # capture a settled, auto-exposure-converged RAW under the switch lease
        cmd = [RUNTIME, "--switch", r, "--command", CAPTURE_AE, s["sub"], s["dev"],
               raw, "4", str(s["w"]), str(s["h"])]
        rc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True)
        if rc.returncode != 0 or not os.path.exists(raw + "_0.raw"):
            print(json.dumps({"role": r, "error": rc.stderr[-400:]})); continue
        ae = {}
        for line in rc.stdout.splitlines():
            if line.startswith("{"):
                try: ae = json.loads(line)
                except ValueError: pass
        os.replace(raw + "_0.raw", raw)
        sub = subdev_node(s["sub"])
        exp = ae.get("final", {}).get("exposure", ctl(sub, V4L2_CID_EXPOSURE) if sub else None)
        gain = ae.get("final", {}).get("gain", ctl(sub, V4L2_CID_ANALOGUE_GAIN) if sub else None)
        # raw2jpeg
        subprocess.run(["python3", RAW2JPEG, raw, str(s["w"]), str(s["h"]), jpg,
                        s["orientation"], "true" if s["mirror"] else "false"],
                       env=encode_env, capture_output=True, text=True, timeout=60, check=True)
        # repeated photos: capture n_photos raw -> jpeg into optical for genuine set
        photos = []
        for i in range(n_photos):
            jp = os.path.join(OUT, "%s-%02d.jpg" % (s["label"], i + 1))
            rwr = os.path.join(OUT, "%s-%02d.raw" % (s["label"], i + 1))
            cmd = [RUNTIME, "--switch", r, "--command", CAPTURE_AE, s["sub"], s["dev"],
                   rwr, "1", str(s["w"]), str(s["h"])]
            photo_capture = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=True)
            os.replace(rwr + "_0.raw", rwr)
            subprocess.run(["python3", RAW2JPEG, rwr, str(s["w"]), str(s["h"]), jp,
                            s["orientation"], "true" if s["mirror"] else "false"],
                           env=encode_env, capture_output=True, text=True, timeout=60, check=True)
            photos.append({"path": jp, "sha256": sha(jp), "bytes": os.path.getsize(jp),
                           "raw": rwr, "raw_sha256": sha(rwr),
                           "raw_bytes": os.path.getsize(rwr),
                           "capture_log": photo_capture.stdout})
        meta = {"role": r, "sensor": s["sensor"], "device": s["dev"], "subdev": sub,
                "raw_width": s["w"], "raw_height": s["h"], "fps": s["fps"],
                "exposure": exp, "gain": gain, "ae": ae,
                "calibration": calibration, "calibration_sha256": sha(calibration),
                "orientation": s["orientation"], "mirror": s["mirror"],
                "capture_log": rc.stdout, "raw": raw, "raw_sha256": sha(raw), "raw_bytes": os.path.getsize(raw),
                "jpeg": jpg, "jpeg_sha256": sha(jpg), "jpeg_bytes": os.path.getsize(jpg),
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "photos": photos}
        meta_all[r] = meta
        print(json.dumps({"role": r, "jpeg": jpg, "jpeg_sha256": meta["jpeg_sha256"],
                          "photos": len(photos)}, sort_keys=True), flush=True)
    json.dump(meta_all, open(os.path.join(OUT, "FIVE_EYES_MANIFEST.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
