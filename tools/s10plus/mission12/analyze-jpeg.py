#!/usr/bin/env python3
"""Read-only quantitative assessment of a decoded Mission 12 JPEG.

Reports dimensions, per-channel means and percentiles, black/clipped
fractions, grey-world colour ratios, a crude sharpness measure (mean absolute
Laplacian on luminance) and the effective aspect ratio.  It does not judge
"pretty"; it only makes the physical evidence measurable so darkness,
colour-cast and stretch defects can be compared before/after.
"""
import json
import sys

def main():
    from PIL import Image
    import numpy as np
    out = []
    for path in sys.argv[1:]:
        im = Image.open(path).convert("RGB")
        a = np.asarray(im).astype(np.float32)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        y = 0.299 * r + 0.587 * g + 0.114 * b
        lap = np.abs(4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:])
        out.append({
            "file": path, "width": im.width, "height": im.height,
            "aspect": round(im.width / im.height, 4),
            "mean_rgb": [round(float(r.mean()), 2), round(float(g.mean()), 2), round(float(b.mean()), 2)],
            "p01": round(float(np.percentile(y, 1)), 1),
            "p50": round(float(np.percentile(y, 50)), 1),
            "p95": round(float(np.percentile(y, 95)), 1),
            "p99": round(float(np.percentile(y, 99)), 1),
            "black_frac": round(float((y <= 16).mean()), 4),
            "clip_frac": round(float((y >= 235).mean()), 4),
            "r_over_g": round(float(r.mean() / max(g.mean(), 1e-6)), 3),
            "b_over_g": round(float(b.mean() / max(g.mean(), 1e-6)), 3),
            "sharpness_mean_abs_laplacian": round(float(lap.mean()), 2),
        })
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
