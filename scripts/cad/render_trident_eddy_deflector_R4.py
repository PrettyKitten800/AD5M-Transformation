"""Render 4-view previews for AD5M_Trident_Eddy_Deflector_R4 (Part + Full R4 Assembly Cutaways)."""

from __future__ import annotations

import math
import pathlib
import sys

import FreeCAD as App
import Mesh
import MeshPart
import numpy as np
import Part
from PIL import Image, ImageDraw

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS_CAD_DIR = REPO / "scripts" / "cad"
if str(SCRIPTS_CAD_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_CAD_DIR))

import build_trident_eddy_deflector_R4 as b

OUT_DIR = b.OUT_DIR


def _rot_matrix(azim_deg: float, elev_deg: float) -> np.ndarray:
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    rz = np.array([
        [math.cos(az), -math.sin(az), 0.0],
        [math.sin(az),  math.cos(az), 0.0],
        [0.0,           0.0,          1.0],
    ])
    rx = np.array([
        [1.0, 0.0,            0.0],
        [0.0, math.cos(-el), -math.sin(-el)],
        [0.0, math.sin(-el),  math.cos(-el)],
    ])
    return rx @ rz


def _shape_to_tris(shape: Part.Shape, lin_def: float = 0.12) -> np.ndarray:
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin_def, AngularDeflection=0.25, Relative=False)
    pts, facets = m.Topology
    if not facets:
        return np.zeros((0, 3, 3), dtype=np.float64)
    v = np.array([[p.x, p.y, p.z] for p in pts], dtype=np.float64)
    f = np.array(facets, dtype=np.int64)
    return v[f]


def _stl_to_tris(stl_path: pathlib.Path) -> np.ndarray:
    m = Mesh.Mesh(str(stl_path))
    pts, facets = m.Topology
    v = np.array([[p.x, p.y, p.z] for p in pts], dtype=np.float64)
    f = np.array(facets, dtype=np.int64)
    return v[f]


def render_shaded_view(
    meshes: list[tuple[np.ndarray, tuple[int, int, int]]],
    width: int,
    height: int,
    azim_deg: float,
    elev_deg: float,
    title: str,
    bg=(26, 30, 38),
) -> Image.Image:
    all_pts = np.concatenate([t.reshape(-1, 3) for t, _ in meshes if len(t) > 0], axis=0)
    center = 0.5 * (all_pts.min(axis=0) + all_pts.max(axis=0))

    R = _rot_matrix(azim_deg, elev_deg)
    light = np.array([0.42, -0.55, 0.72])
    light /= np.linalg.norm(light)

    x_min, x_max, y_min, y_max = 1e9, -1e9, 1e9, -1e9
    items = []
    for tris, base_col in meshes:
        if len(tris) == 0:
            continue
        p = (tris - center) @ R.T
        x_min = min(x_min, float(p[:, :, 0].min()))
        x_max = max(x_max, float(p[:, :, 0].max()))
        y_min = min(y_min, float(p[:, :, 1].min()))
        y_max = max(y_max, float(p[:, :, 1].max()))
        e1 = p[:, 1] - p[:, 0]
        e2 = p[:, 2] - p[:, 0]
        n = np.cross(e1, e2)
        nlen = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.divide(n, np.maximum(nlen, 1e-12))
        ndotl = np.abs(n @ light)
        depth = p[:, :, 2].mean(axis=1)
        items.append((p, ndotl, depth, np.array(base_col, dtype=np.float64)))

    span_x = max(x_max - x_min, 1e-3)
    span_y = max(y_max - y_min, 1e-3)
    margin = 36
    scale = min((width - 2 * margin) / span_x, (height - 2 * margin - 20) / span_y)
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)

    all_p = np.concatenate([it[0] for it in items], axis=0)
    all_nd = np.concatenate([it[1] for it in items], axis=0)
    all_d = np.concatenate([it[2] for it in items], axis=0)
    all_c = np.concatenate([np.broadcast_to(it[3], (len(it[0]), 3)) for it in items], axis=0)

    order = np.argsort(all_d)
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)

    px = (all_p[:, :, 0] - cx) * scale + width * 0.5
    py = height * 0.5 + 10 - (all_p[:, :, 1] - cy) * scale

    for idx in order:
        shade = 0.28 + 0.72 * float(all_nd[idx])
        col = tuple(int(min(255, max(0, c * shade))) for c in all_c[idx])
        poly = [
            (float(px[idx, 0]), float(py[idx, 0])),
            (float(px[idx, 1]), float(py[idx, 1])),
            (float(px[idx, 2]), float(py[idx, 2])),
        ]
        draw.polygon(poly, fill=col)

    draw.rectangle([0, 0, width - 1, height - 1], outline=(70, 78, 92), width=1)
    draw.text((10, 8), title, fill=(235, 240, 250))
    return img


def render_deflector_4view(out_path: pathlib.Path) -> None:
    stl_path = OUT_DIR / "Eddy_Duo_Air_Deflector_R4_PrintPose.stl"
    tris = _stl_to_tris(stl_path)
    pw, ph = 540, 460
    views = [
        (-35, 65, "Deflector R4 — Front-Left Iso (Chevron V-Wedge + Teardrop BHCS Spot-Faces)"),
        (145, 65, "Deflector R4 — Rear-Right Iso (Dead-Air Cavity, M3 Bosses + 45° Ramps, Bottom Seal)"),
        (0,   12, "Deflector R4 — Top-Down Profile (Side Cheeks, 1.40 mm Air Gap, Upright Z=0)"),
        (0, -172, "Deflector R4 — Bottom Bed-Contact Face (Flat Z=0 Base + 0.30 mm Anti-Warp Chamfer)"),
    ]
    sheet = Image.new("RGB", (pw * 2, ph * 2), (20, 24, 30))
    for i, (az, el, title) in enumerate(views):
        tile = render_shaded_view([(tris, (56, 189, 248))], pw, ph, az, el, title)
        sheet.paste(tile, ((i % 2) * pw, (i // 2) * ph))
    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def render_assembly_preview(out_path: pathlib.Path) -> None:
    doc = App.openDocument(str(OUT_DIR / "Eddy_Duo_Air_Deflector_R4_Assembly.FCStd"))
    deflector = doc.getObject("Eddy_Duo_Air_Deflector_R4").Shape.copy()
    eddy = doc.getObject("BTT_Eddy_Duo_Cased_Backwards").Shape.copy()
    mount = doc.getObject("Xol_Eddy_Mount_RearCased_R4").Shape.copy()
    carriage = doc.getObject("Xol_Carriage_R4").Shape.copy()
    hotend = doc.getObject("Ref_Bambu_TZ20_Hotend").Shape.copy()
    cowling = doc.getObject("A4T_Cowling_M3x45").Shape.copy()
    he_duct = doc.getObject("A4T_HE_Duct_Bambu").Shape.copy()
    App.closeDocument(doc.Name)

    pw, ph = 640, 520
    sheet = Image.new("RGB", (pw * 2, ph * 2), (24, 26, 32))

    # Panel 1: Side YZ Section (X=0 centerline + X=5.25 bolt plane)
    p1 = Image.new("RGB", (pw, ph), (24, 26, 32))
    d1 = ImageDraw.Draw(p1)
    y0, y1 = -48.0, 6.0
    z0, z1 = 308.0, 358.0
    sc1 = min((pw - 44) / (y1 - y0), (ph - 52) / (z1 - z0))

    def to_p1(y, z):
        return (int(26 + (y - y0) * sc1), int(ph - 22 - (z - z0) * sc1))

    for gy in range(-45, 10, 5):
        d1.line([to_p1(gy, z0), to_p1(gy, z1)], fill=(38, 42, 52), width=1)
        d1.text((to_p1(gy, z0)[0] + 2, ph - 16), f"Y{gy}", fill=(120, 130, 150))
    for gz in range(310, 360, 5):
        d1.line([to_p1(y0, gz), to_p1(y1, gz)], fill=(38, 42, 52), width=1)
        d1.text((4, to_p1(y0, gz)[1] - 11), f"Z{gz}", fill=(120, 130, 150))

    def draw_yz(shape, xv, col, w=2):
        for wire in shape.slice(App.Vector(1, 0, 0), xv):
            pts = [to_p1(v.y, v.z) for v in wire.discretize(Distance=0.35)]
            if len(pts) >= 2:
                d1.line(pts, fill=col, width=w)

    draw_yz(he_duct, 0.0, (250, 204, 21), 2)
    draw_yz(hotend, 0.0, (239, 68, 68), 2)
    draw_yz(carriage, 10.5, (100, 149, 237), 1)
    draw_yz(mount, 5.25, (245, 158, 11), 2)
    draw_yz(eddy, 0.0, (236, 72, 153), 2)
    draw_yz(deflector, 5.25, (56, 189, 248), 2)
    draw_yz(deflector, 0.0, (74, 222, 128), 3)
    d1.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
    d1.text((10, 8), "R4 Side YZ (Green=X0 Air Gap+Seal, Cyan=X5.25 Boss, Pink=Eddy, Red=Hotend)", fill=(235, 240, 250))
    sheet.paste(p1, (0, 0))

    # Panels 2 & 3: Top XY Sections (Z=334.98 bolt height + Z=325.00 dead-air cavity & lower ducts)
    def make_xy_panel(z_slice: float, title: str, show_arrows: bool = False) -> Image.Image:
        img = Image.new("RGB", (pw, ph), (24, 26, 32))
        dr = ImageDraw.Draw(img)
        x0, x1 = -28.0, 28.0
        yy0, yy1 = -42.0, 6.0
        sc = min((pw - 36) / (x1 - x0), (ph - 46) / (yy1 - yy0))

        def tp(x, y):
            return (int(18 + (x - x0) * sc), int(ph - 20 - (y - yy0) * sc))

        for gx in range(-25, 30, 5):
            dr.line([tp(gx, yy0), tp(gx, yy1)], fill=(38, 42, 52), width=1)
        for gy in range(-40, 10, 5):
            dr.line([tp(x0, gy), tp(x1, gy)], fill=(38, 42, 52), width=1)

        def draw_xy(shape, col, w=2):
            for wire in shape.slice(App.Vector(0, 0, 1), z_slice):
                pts = [tp(v.x, v.y) for v in wire.discretize(Distance=0.35)]
                if len(pts) >= 2:
                    dr.line(pts, fill=col, width=w)

        draw_xy(cowling, (56, 139, 198), 2)
        draw_xy(he_duct, (250, 204, 21), 2)
        draw_xy(carriage, (100, 149, 237), 2)
        draw_xy(hotend, (239, 68, 68), 2)
        draw_xy(mount, (245, 158, 11), 2)
        draw_xy(eddy, (236, 72, 153), 2)
        draw_xy(deflector, (74, 222, 128), 3)

        if show_arrows:
            for sx in (-1, 1):
                dr.line([tp(sx * 2.5, -23.5), tp(sx * 2.5, -21.5), tp(sx * 21.0, -18.5)], fill=(255, 165, 60), width=3)

        dr.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
        dr.text((10, 8), title, fill=(235, 240, 250))
        return img

    sheet.paste(
        make_xy_panel(334.98, "R4 XY @ Z=334.98 (Bolt Plane: M3 Bosses, 1.9mm Heatsink Gap, Exhaust Split)", show_arrows=True),
        (pw, 0),
    )
    sheet.paste(
        make_xy_panel(325.00, "R4 XY @ Z=325.00 (1.40mm Dead-Air Cavity, Side Cheeks, A4T Lower Duct Clear)", show_arrows=False),
        (0, ph),
    )

    # Panel 4: Shaded 3D Isometric Cutaway
    asm_meshes = [
        (_shape_to_tris(deflector, 0.08), (74, 222, 128)),
        (_shape_to_tris(eddy, 0.14),      (236, 72, 153)),
        (_shape_to_tris(mount, 0.10),     (245, 158, 11)),
        (_shape_to_tris(hotend, 0.18),    (239, 68, 68)),
        (_shape_to_tris(carriage, 0.20),  (72, 118, 180)),
    ]
    p4 = render_shaded_view(
        asm_meshes, pw, ph, azim_deg=-38, elev_deg=66,
        title="R4 Assembly 3D Iso (Green=Deflector, Pink=Cased Eddy, Orange=Mount, Red=Hotend)",
    )
    sheet.paste(p4, (pw, ph))

    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def main() -> None:
    render_deflector_4view(OUT_DIR / "Deflector_preview.png")
    render_assembly_preview(OUT_DIR / "Assembly_preview.png")
    print("RENDER_R4_DEFLECTOR_ALL_OK", flush=True)


if __name__ == "__main__":
    main()
