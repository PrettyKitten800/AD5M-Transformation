"""Render 4-view shaded PNG previews of `DD_Bambu_TZ20_EBB42_Side_Mount_R9` and its seated assembly.

Runs under native FreeCAD Python (`FreeCAD 1.1/bin/python.exe`) using `Mesh`, `MeshPart`, `numpy`, and `PIL`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import FreeCAD as App
import Mesh
import MeshPart
import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R9"
STL_PATH = OUT_DIR / "DD_Bambu_TZ20_EBB42_Side_Mount_R9.stl"
FCSTD_PATH = OUT_DIR / "AD5M_Chariot_DownDraft_R9_Assembly.FCStd"
VAL_PATH = OUT_DIR / "validation.json"
PART_PNG = OUT_DIR / "Mount_R9_4view.png"
ASM_PNG = OUT_DIR / "Assembly_R9_4view.png"


def mesh_to_arrays(fc_mesh) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    pts, tris = fc_mesh.Topology
    verts = np.array([[p.x, p.y, p.z] for p in pts], dtype=float)
    faces = np.array(tris, dtype=np.int64)
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    norms = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(norms, axis=1, keepdims=True)
    norms = norms / np.maximum(lens, 1e-12)
    return verts, faces, norms


def shape_to_arrays(shape, lin_defl: float = 0.14) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin_defl, AngularDeflection=0.45, Relative=False)
    return mesh_to_arrays(m)


def render_meshes_panel(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    meshes_and_colors: list[tuple[tuple[np.ndarray, np.ndarray, np.ndarray], tuple[int, int, int]]],
    az_deg: float,
    el_deg: float,
    title: str,
    subtitle: str = "",
) -> None:
    x0, y0, x1, y1 = rect
    draw.rectangle([x0, y0, x1, y1], fill=(28, 32, 38), outline=(60, 66, 78))

    az, el = math.radians(az_deg), math.radians(el_deg)
    vd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    right = np.array([-math.sin(az), math.cos(az), 0.0])
    up = np.cross(vd, right)
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    all_verts = np.vstack([v for (v, _, _), _ in meshes_and_colors])
    ctr = 0.5 * (all_verts.min(axis=0) + all_verts.max(axis=0))

    v_all = all_verts - ctr
    px_all = v_all @ right
    py_all = v_all @ up
    px_min, px_max = px_all.min(), px_all.max()
    py_min, py_max = py_all.min(), py_all.max()
    pw, ph = (x1 - x0 - 60), (y1 - y0 - 80)
    sc = min(pw / max(px_max - px_min, 1e-3), ph / max(py_max - py_min, 1e-3))
    cx = 0.5 * (x0 + x1) - 0.5 * (px_min + px_max) * sc
    cy = 0.5 * (y0 + y1 + 16) + 0.5 * (py_min + py_max) * sc

    tri_polys = []
    tri_depths = []
    tri_colors = []

    for (verts, faces, norms), rgb in meshes_and_colors:
        v = verts - ctr
        px = cx + (v @ right) * sc
        py = cy - (v @ up) * sc
        pz = v @ vd
        vis = (norms @ vd) > -0.05
        f_vis = faces[vis]
        n_vis = norms[vis]
        if len(f_vis) == 0:
            continue
        depths = pz[f_vis].mean(axis=1)
        shades = 0.30 + 0.70 * np.clip(n_vis @ light, 0.0, 1.0)
        base_rgb = np.array(rgb, dtype=float)
        for tri, d, sh in zip(f_vis, depths, shades):
            tri_polys.append(
                [
                    (float(px[tri[0]]), float(py[tri[0]])),
                    (float(px[tri[1]]), float(py[tri[1]])),
                    (float(px[tri[2]]), float(py[tri[2]])),
                ]
            )
            tri_depths.append(float(d))
            tri_colors.append(tuple(int(min(255, max(0, c))) for c in base_rgb * sh))

    order = np.argsort(tri_depths)
    for idx in order:
        draw.polygon(tri_polys[idx], fill=tri_colors[idx])

    draw.text((x0 + 12, y0 + 8), title, fill=(235, 240, 246))
    if subtitle:
        draw.text((x0 + 12, y1 - 22), subtitle, fill=(175, 185, 200))


def main() -> None:
    stl_mesh = Mesh.Mesh(str(STL_PATH))
    part_arr = mesh_to_arrays(stl_mesh)
    bb = stl_mesh.BoundBox

    # 1. Isolated 4-view PNG of R9 PrintPose STL
    W, H = 1400, 1000
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    draw.text(
        (24, 12),
        f"DD_Bambu_TZ20_EBB42_Side_Mount_R9 (Upright Print Pose Z=0) | Solid={stl_mesh.isSolid()} Facets={stl_mesh.CountFacets} | "
        f"{bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f} mm | {stl_mesh.Volume/1000:.2f} cm^3",
        fill=(240, 244, 248),
    )
    rects = [(20, 42, 690, 505), (710, 42, 1380, 505), (20, 522, 690, 985), (710, 522, 1380, 985)]
    views = [
        (-35, 22, "Front-Right Iso (+X 4x Standoffs + TZ20 Trunk)", "4x Ø5.66 standoffs w/ 45-deg keels + stepped M3x4.6x5.7 pockets"),
        (145, 24, "Rear-Left Iso (Inward Box-Truss Ribs + Zip-Tie Slots)", "8 mm bottom beam + rear L-flange + 63-deg diagonal rib + top flange"),
        (20, 48, "Top-Right Iso (PTFE Funnel + Plugged Ear + Truss)", "2 mm x 30-deg PTFE funnel, Orbiter bores & top flange"),
        (0, 0, "Direct Right (+X) Elevation", "31x31 mm EBB42 standoff pattern + upright +Z teardrop hotend pocket"),
    ]
    for (az, el, title, sub), rect in zip(views, rects):
        render_meshes_panel(draw, rect, [(part_arr, (232, 184, 56))], az, el, title, sub)
    img.save(str(PART_PNG))
    print(f"Saved {PART_PNG}", flush=True)

    # 2. Seated Assembly 4-view PNG from FCStd
    doc = App.openDocument(str(FCSTD_PATH))
    asm_specs = [
        ("DD_Bambu_TZ20_EBB42_Side_Mount_R9", (235, 188, 56), 0.12),
        ("Ref_BTT_EBB42_RightSide", (72, 212, 108), 0.30),
        ("Ref_Orbiter_v25", (165, 172, 182), 0.30),
        ("DD_4010_Fan_Mount_Right_R3", (88, 165, 232), 0.25),
        ("DD_4010_Fan_Mount_Left_R3", (152, 112, 228), 0.25),
        ("DD_4010_Front_Mount_Low_R3", (222, 86, 86), 0.25),
        ("Chariot_Main_Carriage", (64, 198, 178), 0.25),
        ("Ref_Bambu_0deg", (245, 132, 48), 0.25),
    ]
    asm_meshes = []
    for name, rgb, defl in asm_specs:
        obj = doc.getObject(name)
        if obj is not None:
            asm_meshes.append((shape_to_arrays(obj.Shape, defl), rgb))
    App.closeDocument(doc.Name)

    img2 = Image.new("RGB", (W, H), (22, 24, 28))
    draw2 = ImageDraw.Draw(img2)
    draw2.text(
        (24, 12),
        "AD5M Chariot + DownDraft 4010 R9 Assembly — Gold=R9 | Green=EBB42 | Gray=Orbiter | Blue/Purple=Ducts | Red=Faceplate | Teal=Chariot",
        fill=(240, 244, 248),
    )
    asm_views = [
        (-38, 22, "Front-Right Iso (Thumbscrew Clearance + EBB42 Face)", "EBB42 clears Orbiter thumbscrew by +3.09 mm; CAN/USB top-rear, HE0 bottom"),
        (45, 22, "Rear-Right Iso (Rear L-Flange + Chariot Clearance)", "EBB42 sits +2.24 mm above Chariot; zip-tie slots on rear flange"),
        (135, 26, "Rear-Left Iso (Inward Box-Truss vs LDO Motor Gap)", "+1.14 mm air gap between 8 mm truss ribs and LDO-36STH20 motor"),
        (0, 89, "Top-Down Plan View (X Width & Rear Y Alignment)", "PCB Y=[-29.5, +10.5], X_back=+25.35, X_max_conn=+36.69 (vs RightDuct +30.48)"),
    ]
    for (az, el, title, sub), rect in zip(asm_views, rects):
        render_meshes_panel(draw2, rect, asm_meshes, az, el, title, sub)
    img2.save(str(ASM_PNG))
    print(f"Saved {ASM_PNG}", flush=True)


if __name__ == "__main__":
    main()
