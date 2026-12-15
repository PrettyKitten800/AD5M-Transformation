"""Render 4-view previews for AD5M_Trident_Eddy_Mount_R5 (Bracket PrintPose + Full Assembly Cutaways)."""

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

import build_trident_eddy_mount_R5 as b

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


def render_mount_4view(out_path: pathlib.Path) -> None:
    stl_path = OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_PrintPose_R5.stl"
    tris = _stl_to_tris(stl_path)
    pw, ph = 540, 460
    views = [
        (-35,  62, "Mount R5 — Front-Left Iso (Front 45° Captive Dovetails + 5 mm Slots)"),
        (145,  62, "Mount R5 — Rear-Right Iso (Flat Face #2 Mate + Full-Height Barrier Stem)"),
        (0,    10, "Mount R5 — Top-Down (Drop-In Dovetail Channels, Rounded Outer Corners)"),
        (0,  -170, "Mount R5 — Bottom Z=0 Bed Face (45° SHCS Counterbores + 0.35 mm Chamfer)"),
    ]
    sheet = Image.new("RGB", (pw * 2, ph * 2), (20, 24, 30))
    for i, (az, el, title) in enumerate(views):
        tile = render_shaded_view([(tris, (245, 158, 11))], pw, ph, az, el, title)
        sheet.paste(tile, ((i % 2) * pw, (i // 2) * ph))
    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def render_assembly_preview(out_path: pathlib.Path) -> None:
    doc = App.openDocument(str(OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_R5_Assembly.FCStd"))
    mount = doc.getObject("Xol_Eddy_Mount_ForwardsCased_R5").Shape.copy()
    carriage = doc.getObject("Xol_Carriage_R4").Shape.copy()
    eddy = doc.getObject("BTT_Eddy_Duo_Cased_Forwards").Shape.copy()
    plug = doc.getObject("Ref_Eddy_CAN_Plug_Forwards").Shape.copy()
    bolts = doc.getObject("Ref_M3x20_BHCS_Pair").Shape.copy()
    hotend = doc.getObject("Ref_Bambu_TZ20_Hotend").Shape.copy()
    cowling = doc.getObject("A4T_Cowling_M3x45").Shape.copy()
    he_duct = doc.getObject("A4T_HE_Duct_Bambu").Shape.copy()
    blk = doc.getObject("Ref_MGN12H_X_Block").Shape.copy()
    rail = doc.getObject("Ref_MGN12_X_Rail").Shape.copy()
    App.closeDocument(doc.Name)

    pw, ph = 640, 520
    sheet = Image.new("RGB", (pw * 2, ph * 2), (24, 26, 32))

    # Panel 1: Side YZ Section (X=0 centerline + X=5.25 bolt plane + X=11 carriage wing)
    p1 = Image.new("RGB", (pw, ph), (24, 26, 32))
    d1 = ImageDraw.Draw(p1)
    y0, y1 = -44.0, 24.0
    z0, z1 = 307.0, 368.0
    sc1 = min((pw - 44) / (y1 - y0), (ph - 52) / (z1 - z0))

    def to_p1(y, z):
        return (int(28 + (y - y0) * sc1), int(ph - 22 - (z - z0) * sc1))

    for gy in range(-40, 26, 5):
        d1.line([to_p1(gy, z0), to_p1(gy, z1)], fill=(38, 42, 52), width=1)
        if gy % 10 == 0:
            d1.text((to_p1(gy, z0)[0] + 2, ph - 16), f"Y{gy}", fill=(120, 130, 150))
    for gz in range(310, 370, 5):
        d1.line([to_p1(y0, gz), to_p1(y1, gz)], fill=(38, 42, 52), width=1)
        if gz % 10 == 0:
            d1.text((4, to_p1(y0, gz)[1] - 11), f"Z{gz}", fill=(120, 130, 150))

    def draw_yz(shape, xv, col, w=2):
        for wire in shape.slice(App.Vector(1, 0, 0), xv):
            pts = [to_p1(v.y, v.z) for v in wire.discretize(Distance=0.35)]
            if len(pts) >= 2:
                d1.line(pts, fill=col, width=w)

    draw_yz(he_duct, 0.0, (250, 204, 21), 2)
    draw_yz(hotend, 0.0, (239, 68, 68), 2)
    draw_yz(carriage, 11.5, (100, 149, 237), 1)
    draw_yz(blk, 0.0, (148, 163, 184), 2)
    draw_yz(rail, 0.0, (203, 213, 225), 2)
    draw_yz(plug, 0.0, (74, 222, 128), 2)
    draw_yz(eddy, 0.0, (236, 72, 153), 2)
    draw_yz(mount, 5.25, (245, 158, 11), 3)
    draw_yz(bolts, 5.25, (56, 189, 248), 2)
    d1.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
    d1.text((10, 8), "R5 Side YZ (Red=Hotend, Orange=Mount, Pink=Eddy, Cyan=M3x20, Green=CAN, Gray=Blk/Rail)", fill=(235, 240, 250))
    sheet.paste(p1, (0, 0))

    # Panels 2 & 3: Top XY Sections (Z=334.98 bolt plane + Z=330.00 wing/counterbore plane)
    def make_xy_panel(z_slice: float, title: str) -> Image.Image:
        img = Image.new("RGB", (pw, ph), (24, 26, 32))
        dr = ImageDraw.Draw(img)
        x0, x1 = -28.0, 28.0
        yy0, yy1 = -40.0, 24.0
        sc = min((pw - 36) / (x1 - x0), (ph - 46) / (yy1 - yy0))

        def tp(x, y):
            return (int(18 + (x - x0) * sc), int(ph - 20 - (y - yy0) * sc))

        for gx in range(-25, 30, 5):
            dr.line([tp(gx, yy0), tp(gx, yy1)], fill=(38, 42, 52), width=1)
        for gy in range(-40, 26, 5):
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
        draw_xy(eddy, (236, 72, 153), 2)
        draw_xy(mount, (245, 158, 11), 3)
        draw_xy(bolts, (56, 189, 248), 2)

        dr.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
        dr.text((10, 8), title, fill=(235, 240, 250))
        return img

    sheet.paste(
        make_xy_panel(334.98, "R5 XY @ Z=334.98 (Bolt Plane: Rear M3x20 -> Front Dovetails, 22.3 mm Hotend Gap)"),
        (pw, 0),
    )
    sheet.paste(
        make_xy_panel(330.00, "R5 XY @ Z=330.00 (Wing & #1/#3 SHCS Plane, Flush Face #2 Mate at Y=+2.39)"),
        (0, ph),
    )

    # Panel 4: Shaded 3D Rear-Side Isometric Assembly Cutaway
    rail_clip = rail.common(Part.makeBox(84.0, 20.0, 30.0, App.Vector(-42.0, -5.0, 345.0)))
    asm_meshes = [
        (_shape_to_tris(mount, 0.08),     (245, 158, 11)),
        (_shape_to_tris(eddy, 0.14),      (236, 72, 153)),
        (_shape_to_tris(plug, 0.12),      (74, 222, 128)),
        (_shape_to_tris(bolts, 0.10),     (56, 189, 248)),
        (_shape_to_tris(blk, 0.12),       (148, 163, 184)),
        (_shape_to_tris(rail_clip, 0.12), (203, 213, 225)),
        (_shape_to_tris(hotend, 0.18),    (239, 68, 68)),
        (_shape_to_tris(carriage, 0.20),  (72, 118, 180)),
    ]
    p4 = render_shaded_view(
        asm_meshes, pw, ph, azim_deg=132, elev_deg=64,
        title="R5 Rear-Right 3D Iso (Orange=Mount, Pink=Eddy, Green=CAN, Cyan=M3x20, Red=Hotend)",
    )
    sheet.paste(p4, (pw, ph))

    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def main() -> None:
    render_mount_4view(OUT_DIR / "Mount_preview.png")
    render_assembly_preview(OUT_DIR / "Assembly_preview.png")
    print("RENDER_R5_EDDY_MOUNT_ALL_OK", flush=True)


if __name__ == "__main__":
    main()
