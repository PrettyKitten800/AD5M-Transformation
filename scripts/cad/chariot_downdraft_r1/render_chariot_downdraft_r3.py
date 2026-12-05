"""Validate R3 STL watertightness with trimesh and render a 4-view shaded PNG preview."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R3"
STL_DIR = OUT_DIR / "stl"
VAL_PATH = OUT_DIR / "validation.json"
PNG_PATH = OUT_DIR / "DownDraft_4010_R3_4view.png"


def main() -> None:
    val = json.loads(VAL_PATH.read_text(encoding="utf-8"))
    parts = [
        ("DD_Bambu_TZ20_Mount_R3", (232, 184, 56), -40, 28),
        ("DD_4010_Front_Mount_Low_R3", (224, 82, 82), -38, 28),
        ("DD_4010_Fan_Mount_Left_R3", (155, 110, 232), 40, 26),
        ("DD_4010_Fan_Mount_Right_R3", (90, 168, 232), -40, 26),
    ]

    W, H = 1400, 1000
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    draw.text(
        (24, 12),
        "AD5M Chariot + DownDraft 4010 R3 — Print-Pose Watertight STLs (Z = 0.000 mm)",
        fill=(240, 244, 248),
    )

    rects = [(20, 42, 690, 505), (710, 42, 1380, 505), (20, 522, 690, 985), (710, 522, 1380, 985)]
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    for (stem, rgb, az_deg, el_deg), (x0, y0, x1, y1) in zip(parts, rects):
        p = STL_DIR / f"{stem}.stl"
        m = trimesh.load(str(p), force="mesh")
        comps = m.split(only_watertight=False)
        ok_wt = bool(m.is_watertight)
        ok_wd = bool(m.is_winding_consistent)
        bb = m.bounds
        sz = bb[1] - bb[0]
        print(
            f"{p.name:34s}: watertight={ok_wt} winding={ok_wd} bodies={len(comps)} "
            f"vol={m.volume:8.1f} faces={len(m.faces):5d} z=[{bb[0][2]:.4f}, {bb[1][2]:.3f}]"
        )
        val["parts"][stem]["trimesh"] = {
            "is_watertight": ok_wt,
            "is_winding_consistent": ok_wd,
            "body_count": int(len(comps)),
            "volume_mm3": round(float(m.volume), 2),
            "z_bounds_mm": [round(float(bb[0][2]), 4), round(float(bb[1][2]), 3)],
        }

        draw.rectangle([x0, y0, x1, y1], fill=(28, 32, 38), outline=(60, 66, 78))
        az, el = math.radians(az_deg), math.radians(el_deg)
        vd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
        right = np.array([-math.sin(az), math.cos(az), 0.0])
        up = np.cross(vd, right)

        ctr = 0.5 * (bb[0] + bb[1])
        v = m.vertices - ctr
        proj_x = v @ right
        proj_y = v @ up
        proj_z = v @ vd

        px_min, px_max = proj_x.min(), proj_x.max()
        py_min, py_max = proj_y.min(), proj_y.max()
        pw, ph = (x1 - x0 - 60), (y1 - y0 - 80)
        sc = min(pw / max(px_max - px_min, 1e-3), ph / max(py_max - py_min, 1e-3))
        cx = 0.5 * (x0 + x1) - 0.5 * (px_min + px_max) * sc
        cy = 0.5 * (y0 + y1 + 20) + 0.5 * (py_min + py_max) * sc

        faces = m.faces
        norms = m.face_normals
        vis = (norms @ vd) > -0.05
        f_vis = faces[vis]
        n_vis = norms[vis]
        depths = proj_z[f_vis].mean(axis=1)
        order = np.argsort(depths)
        f_vis = f_vis[order]
        n_vis = n_vis[order]
        shades = 0.32 + 0.68 * np.clip(n_vis @ light, 0.0, 1.0)
        base_rgb = np.array(rgb, dtype=float)

        sx = cx + proj_x * sc
        sy = cy - proj_y * sc
        for tri, sh in zip(f_vis, shades):
            pts = [
                (float(sx[tri[0]]), float(sy[tri[0]])),
                (float(sx[tri[1]]), float(sy[tri[1]])),
                (float(sx[tri[2]]), float(sy[tri[2]])),
            ]
            c = tuple(int(min(255, max(0, val_c))) for val_c in base_rgb * sh)
            draw.polygon(pts, fill=c)

        title = f"{stem}   |   WT={ok_wt}  Winding={ok_wd}  Bodies={len(comps)}  ({len(m.faces)} tris)"
        sub = f"Print size: {sz[0]:.1f} x {sz[1]:.1f} x {sz[2]:.1f} mm   |   Z=[{bb[0][2]:.3f}, {bb[1][2]:.2f}] mm   |   Vol={m.volume/1000:.2f} cm^3"
        draw.text((x0 + 12, y0 + 8), title, fill=(235, 240, 246))
        draw.text((x0 + 12, y1 - 22), sub, fill=(175, 185, 200))

    img.save(str(PNG_PATH))
    VAL_PATH.write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(f"Saved {PNG_PATH}")


if __name__ == "__main__":
    main()
