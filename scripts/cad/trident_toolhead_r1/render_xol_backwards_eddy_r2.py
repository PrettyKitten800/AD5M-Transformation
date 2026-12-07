"""Render 4-view part and seated assembly PNG previews for AD5M_Trident_Xol_Carriage_R2."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R2"


def _project(verts: np.ndarray, view: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if view == "front":
        u, v, d = verts[:, 0], verts[:, 2], -verts[:, 1]
    elif view == "rear":
        u, v, d = -verts[:, 0], verts[:, 2], verts[:, 1]
    elif view == "right":
        u, v, d = verts[:, 1], verts[:, 2], verts[:, 0]
    elif view == "top":
        u, v, d = verts[:, 0], verts[:, 1], verts[:, 2]
    elif view == "iso":
        # 35 deg azimuth, 25 deg elevation
        az, el = np.radians(38.0), np.radians(24.0)
        ca, sa = np.cos(az), np.sin(az)
        ce, se = np.cos(el), np.sin(el)
        x1 = ca * verts[:, 0] - sa * verts[:, 1]
        y1 = sa * verts[:, 0] + ca * verts[:, 1]
        z1 = verts[:, 2]
        u = x1
        v = ce * z1 - se * y1
        d = se * z1 + ce * y1
    elif view == "iso_rear":
        az, el = np.radians(218.0), np.radians(22.0)
        ca, sa = np.cos(az), np.sin(az)
        ce, se = np.cos(el), np.sin(el)
        x1 = ca * verts[:, 0] - sa * verts[:, 1]
        y1 = sa * verts[:, 0] + ca * verts[:, 1]
        z1 = verts[:, 2]
        u = x1
        v = ce * z1 - se * y1
        d = se * z1 + ce * y1
    else:
        raise ValueError(view)
    return u, v, d


def render_panel(
    items: list[tuple[trimesh.Trimesh, tuple[int, int, int], float]],
    view: str,
    title: str,
    width: int = 720,
    height: int = 580,
) -> Image.Image:
    """Painter's-algorithm shaded orthographic renderer (pure numpy + Pillow, fast & reliable)."""
    img = Image.new("RGB", (width, height), (246, 248, 250))
    draw = ImageDraw.Draw(img, "RGBA")

    # Compute global projected bounds
    all_u, all_v = [], []
    proj_cache = []
    for mesh, rgb, alpha in items:
        u, v, d = _project(mesh.vertices, view)
        all_u.append(u)
        all_v.append(v)
        proj_cache.append((mesh, rgb, alpha, u, v, d))

    umin = min(a.min() for a in all_u)
    umax = max(a.max() for a in all_u)
    vmin = min(a.min() for a in all_v)
    vmax = max(a.max() for a in all_v)

    pad = 44
    span_u = max(umax - umin, 1e-3)
    span_v = max(vmax - vmin, 1e-3)
    scale = min((width - 2 * pad) / span_u, (height - 2 * pad - 28) / span_v)
    cx = 0.5 * (umin + umax)
    cy = 0.5 * (vmin + vmax)
    ox = 0.5 * width
    oy = 0.5 * (height + 24)

    # Collect all triangles across all meshes and sort back-to-front by centroid depth
    light_dir = np.array([0.35, 0.55, 0.76])
    light_dir /= np.linalg.norm(light_dir)

    tris_d = []
    tris_poly = []
    tris_col = []

    for mesh, rgb, alpha, u, v, d in proj_cache:
        faces = mesh.faces
        fu = u[faces]
        fv = v[faces]
        fd = d[faces]

        # Project face normals into view space for shading
        # Compute 2D-view-space face normals directly from projected 3D coords (u, v, d)
        p0 = np.stack([fu[:, 0], fv[:, 0], fd[:, 0]], axis=1)
        p1 = np.stack([fu[:, 1], fv[:, 1], fd[:, 1]], axis=1)
        p2 = np.stack([fu[:, 2], fv[:, 2], fd[:, 2]], axis=1)
        nrm = np.cross(p1 - p0, p2 - p0)
        nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
        valid = nlen[:, 0] > 1e-9  # painter's sort handles occlusion cleanly for all view handednesses
        if not np.any(valid):
            continue

        nrm = nrm[valid] / nlen[valid]
        fu, fv, fd = fu[valid], fv[valid], fd[valid]

        ndotl = np.clip(np.abs(nrm @ light_dir), 0.0, 1.0)
        shade = 0.32 + 0.68 * ndotl
        depths = fd.mean(axis=1)

        px = ox + (fu - cx) * scale
        py = oy - (fv - cy) * scale

        a_byte = int(round(alpha * 255))
        r0, g0, b0 = rgb
        for i in range(len(depths)):
            s = float(shade[i])
            col = (min(255, int(r0 * s)), min(255, int(g0 * s)), min(255, int(b0 * s)), a_byte)
            poly = [(float(px[i, 0]), float(py[i, 0])),
                    (float(px[i, 1]), float(py[i, 1])),
                    (float(px[i, 2]), float(py[i, 2]))]
            tris_d.append(float(depths[i]))
            tris_poly.append(poly)
            tris_col.append(col)

    order = np.argsort(tris_d)
    for idx in order:
        draw.polygon(tris_poly[idx], fill=tris_col[idx])

    # Title banner & border
    draw.rectangle([(0, 0), (width, 30)], fill=(30, 36, 44, 255))
    draw.text((12, 8), title, fill=(245, 248, 252, 255))
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(180, 188, 198, 255), width=1)
    return img


def make_grid(panels: list[Image.Image], out_path: Path) -> None:
    w, h = panels[0].size
    grid = Image.new("RGB", (2 * w, 2 * h), (255, 255, 255))
    grid.paste(panels[0], (0, 0))
    grid.paste(panels[1], (w, 0))
    grid.paste(panels[2], (0, h))
    grid.paste(panels[3], (w, h))
    grid.save(str(out_path))
    print(f"Saved {out_path.name} ({grid.size[0]}x{grid.size[1]})")


def main() -> None:
    # 1. Xol_Carriage_R2 print-pose 4-view
    m_xol = trimesh.load(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_PrintPose_R2.stl"), force="mesh")
    make_grid(
        [
            render_panel([(m_xol, (76, 128, 186), 1.0)], "top", "Xol_Carriage_R2 (Print Pose) - Top (+Z_print)"),
            render_panel([(m_xol, (76, 128, 186), 1.0)], "front", "Xol_Carriage_R2 (Print Pose) - Front"),
            render_panel([(m_xol, (76, 128, 186), 1.0)], "right", "Xol_Carriage_R2 (Print Pose) - Side"),
            render_panel([(m_xol, (76, 128, 186), 1.0)], "iso", "Xol_Carriage_R2 (Print Pose) - Isometric"),
        ],
        OUT_DIR / "Xol_Carriage_R2_4view.png",
    )

    # 2. Xol_Backwards_Eddy_Mount_R2 print-pose 4-view
    m_mnt = trimesh.load(str(OUT_DIR / "Xol_Backwards_Eddy_Mount_PrintPose_R2.stl"), force="mesh")
    make_grid(
        [
            render_panel([(m_mnt, (224, 124, 42), 1.0)], "top", "Eddy_Mount_R2 (Print Pose) - Top (+Z_print, rear face)"),
            render_panel([(m_mnt, (224, 124, 42), 1.0)], "front", "Eddy_Mount_R2 (Print Pose) - Front (Z=0 bed face down)"),
            render_panel([(m_mnt, (224, 124, 42), 1.0)], "iso", "Eddy_Mount_R2 (Print Pose) - Isometric (rear/slots)"),
            render_panel([(m_mnt, (224, 124, 42), 1.0)], "iso_rear", "Eddy_Mount_R2 (Print Pose) - Isometric (opposite)"),
        ],
        OUT_DIR / "Xol_Backwards_Eddy_Mount_R2_4view.png",
    )

    # 3. Seated assembly 4-view (using assembly STLs exported into scratch/asm_meshes)
    asm_dir = OUT_DIR / "_asm_tmp"
    if asm_dir.is_dir():
        def _load(name):
            return trimesh.load(str(asm_dir / name), force="mesh")

        asm_items = [
            (_load("Xol_Carriage_R2.stl"), (76, 128, 186), 1.0),
            (_load("Eddy_Mount_R2.stl"), (232, 120, 32), 1.0),
            (_load("Ref_BTT_Eddy_Duo_Cased_Nom.stl"), (46, 168, 92), 1.0),
            (_load("Ref_Bambu_X1C_Hotend.stl"), (204, 62, 62), 1.0),
            (_load("Ref_MGN12H_X_Block.stl"), (92, 98, 108), 1.0),
            (_load("Ref_Eddy_CAN_Plug.stl"), (235, 198, 40), 1.0),
            (_load("A4T_Cowling.stl"), (175, 182, 190), 0.35),
        ]
        asm_no_cowl = asm_items[:-1]
        make_grid(
            [
                render_panel(asm_no_cowl, "front", "Assembly (No Cowl) - Front (-Y): Orange=Mount, Green=Eddy, Red=Hotend"),
                render_panel(asm_no_cowl, "rear", "Assembly (No Cowl) - Rear (+Y): Rear M3 Screw Access to Eddy"),
                render_panel(asm_no_cowl, "right", "Assembly (No Cowl) - Side (+X): Clearances to Hotend & MGN12H"),
                render_panel(asm_items, "iso", "Full Seated Assembly (w/ Translucent A4T Cowling) - Iso"),
            ],
            OUT_DIR / "Assembly_Backwards_Eddy_R2_4view.png",
        )


if __name__ == "__main__":
    main()
