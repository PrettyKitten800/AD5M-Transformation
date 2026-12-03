"""Render 4-view previews for the unified R3 Trident Eddy Suite (Deflector+Support, Spacer, Mount, Assembly)."""

from __future__ import annotations

import FreeCAD as App
import Mesh
import MeshPart
import Part

import math
import pathlib
import sys
import numpy as np
from PIL import Image, ImageDraw

REPO = pathlib.Path(__file__).resolve().parents[2]
TRIDENT_CAD_DIR = REPO / "scripts" / "cad" / "trident_toolhead_r1"
SCRIPTS_CAD_DIR = REPO / "scripts" / "cad"
for p in (str(TRIDENT_CAD_DIR), str(SCRIPTS_CAD_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_trident_toolhead_r1 as tth
import build_trident_eddy_deflector_R3 as b
import build_trident_eddy_spacer_R3 as spacer_r3
import build_trident_eddy_mount_R3 as mount_r3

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
    def_asm = b.build_deflector_assembly_pose()
    sup_asm = b.build_breakaway_support_assembly_pose()
    comb = Part.makeCompound([def_asm, sup_asm])
    def_pr = b.to_print_pose(def_asm, ref_bbox_shape=comb)
    sup_pr = b.to_print_pose(sup_asm, ref_bbox_shape=comb)
    tris_def = _shape_to_tris(def_pr, 0.06)
    tris_sup = _shape_to_tris(sup_pr, 0.06)
    meshes = [(tris_def, (56, 189, 248)), (tris_sup, (245, 158, 11))]
    pw, ph = 520, 440
    views = [
        (-35, 60, "R3 Print Pose — Top-Front Iso (Cyan=Deflector, Gold=Breakaway Support)"),
        (145, 58, "R3 Print Pose — Rear Iso (0.45 mm Roof-Frame Support Under Chevron)"),
        (0, 0,    "R3 Print Pose — Top XY View (All 90-deg Turns Chamfered/Gusseted)"),
        (90, 88,  "R3 Print Pose — Side Profile (Flat Z=0 Base, 0.26-0.31 mm Breakaway Gap)"),
    ]
    sheet = Image.new("RGB", (pw * 2, ph * 2), (20, 24, 30))
    for i, (az, el, title) in enumerate(views):
        tile = render_shaded_view(meshes, pw, ph, az, el, title)
        sheet.paste(tile, ((i % 2) * pw, (i // 2) * ph))
    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def render_stl_4view(stl_path: pathlib.Path, out_path: pathlib.Path, color: tuple[int, int, int], prefix: str) -> None:
    tris = _stl_to_tris(stl_path)
    pw, ph = 520, 440
    views = [
        (-35, 58, f"{prefix} — Front-Left Iso (Print Pose)"),
        (145, 58, f"{prefix} — Rear-Right Iso (Print Pose)"),
        (0, 0,    f"{prefix} — Top XY View (Print Bed = Z=0)"),
        (0, -178, f"{prefix} — Bottom Bed-Contact Face (Anti-Warp Chamfers)"),
    ]
    sheet = Image.new("RGB", (pw * 2, ph * 2), (20, 24, 30))
    for i, (az, el, title) in enumerate(views):
        tile = render_shaded_view([(tris, color)], pw, ph, az, el, title)
        sheet.paste(tile, ((i % 2) * pw, (i // 2) * ph))
    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def render_assembly_preview(out_path: pathlib.Path) -> None:
    deflector = b.build_deflector_assembly_pose()
    hotend = b.load_bambu_hotend_direct()
    cowling = tth.load_a4t_cowling_m3x45()
    he_duct = tth._transform_a4t_body(Part.read(str(tth.A4T_DIR / "A4T_HE_Duct_Bambu.step")))
    carriage = tth.load_xol_carriage_step()
    eddy = tth.place_eddy_duo_xol()
    mount = mount_r3.build_xol_eddy_inverted_t_r3()
    spacer = spacer_r3.build_xol_eddy_spacer_r3()

    pw, ph = 620, 500
    sheet = Image.new("RGB", (pw * 2, ph * 2), (24, 26, 32))

    # Panel 1: Side YZ Section (shows coil-PCB bottom seal, R3 spacer & R3 mount!)
    p1 = Image.new("RGB", (pw, ph), (24, 26, 32))
    d1 = ImageDraw.Draw(p1)
    y0, y1 = -48.0, 4.0
    z0, z1 = 308.0, 358.0
    sc1 = min((pw - 40) / (y1 - y0), (ph - 50) / (z1 - z0))

    def to_p1(y, z):
        return (int(24 + (y - y0) * sc1), int(ph - 22 - (z - z0) * sc1))

    for gy in range(-45, 5, 5):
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
    draw_yz(carriage, 0.0, (245, 158, 11), 2)
    draw_yz(mount, 5.25, (20, 184, 166), 2)
    draw_yz(spacer, 5.25, (6, 182, 212), 2)
    for s in eddy.Shells:
        bb = s.BoundBox
        if bb.DiagonalLength > 3.0:
            d1.rectangle([to_p1(bb.YMin, bb.ZMax), to_p1(bb.YMax, bb.ZMin)], outline=(236, 72, 153), width=2 if bb.DiagonalLength > 15 else 1)
    draw_yz(deflector, 5.25, (56, 189, 248), 2)
    draw_yz(deflector, 0.0, (74, 222, 128), 3)
    d1.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
    d1.text((10, 8), "R3 Suite Side Section YZ (Coil Seal Z=313.2, +2mm Mount Slot, 4mm Spacer)", fill=(235, 240, 250))
    sheet.paste(p1, (0, 0))

    # Panels 2 & 3: Top XY Sections (Z=332.88 bolts + Z=314.8 split lower rear feet)
    def make_xy_panel(z_slice: float, title: str) -> Image.Image:
        img = Image.new("RGB", (pw, ph), (24, 26, 32))
        dr = ImageDraw.Draw(img)
        x0, x1 = -28.0, 28.0
        yy0, yy1 = -42.0, 2.0
        sc = min((pw - 36) / (x1 - x0), (ph - 46) / (yy1 - yy0))

        def tp(x, y):
            return (int(18 + (x - x0) * sc), int(ph - 20 - (y - yy0) * sc))

        for gx in range(-25, 30, 5):
            dr.line([tp(gx, yy0), tp(gx, yy1)], fill=(38, 42, 52), width=1)
        for gy in range(-40, 5, 5):
            dr.line([tp(x0, gy), tp(x1, gy)], fill=(38, 42, 52), width=1)

        def draw_xy(shape, col, w=2):
            for wire in shape.slice(App.Vector(0, 0, 1), z_slice):
                pts = [tp(v.x, v.y) for v in wire.discretize(Distance=0.35)]
                if len(pts) >= 2:
                    dr.line(pts, fill=col, width=w)

        draw_xy(cowling, (56, 139, 198), 2)
        draw_xy(he_duct, (250, 204, 21), 2)
        draw_xy(carriage, (245, 158, 11), 2)
        draw_xy(hotend, (239, 68, 68), 2)
        draw_xy(mount, (20, 184, 166), 2)
        draw_xy(spacer, (6, 182, 212), 2)
        for s in eddy.Shells:
            bb = s.BoundBox
            if bb.ZMin <= z_slice <= bb.ZMax:
                dr.rectangle([tp(bb.XMin, bb.YMax), tp(bb.XMax, bb.YMin)], outline=(236, 72, 153), width=2 if bb.DiagonalLength > 10 else 1)
        draw_xy(deflector, (74, 222, 128), 3)

        if abs(z_slice - 332.88) < 1.0:
            for sx in (-1, 1):
                dr.line([tp(sx * 2.5, -24.0), tp(sx * 2.5, -21.0), tp(sx * 20.0, -17.5)], fill=(255, 165, 60), width=3)

        dr.rectangle([0, 0, pw - 1, ph - 1], outline=(70, 78, 92), width=1)
        dr.text((10, 8), title, fill=(235, 240, 250))
        return img

    sheet.paste(make_xy_panel(332.88, "R3 Suite XY @ Z=332.88 (5.2mm Switch Bay, Open Spacer, Captive Dovetail Mount)"), (pw, 0))
    sheet.paste(make_xy_panel(314.80, "R3 Suite XY @ Z=314.80 (Split Lower Feet |X|=2.6..9.35 Flush to PCB)"), (0, ph))

    # Panel 4: Shaded 3D Isometric Cutaway
    asm_meshes = [
        (_shape_to_tris(deflector, 0.10), (74, 222, 128)),
        (_shape_to_tris(eddy, 0.25),      (236, 72, 153)),
        (_shape_to_tris(spacer, 0.10),    (6, 182, 212)),
        (_shape_to_tris(mount, 0.10),     (20, 184, 166)),
        (_shape_to_tris(hotend, 0.20),    (239, 68, 68)),
    ]
    p4 = render_shaded_view(
        asm_meshes, pw, ph, azim_deg=-42, elev_deg=68,
        title="R3 Suite 3D Iso (Green=Deflector, Pink=Eddy, Cyan=Spacer, Teal=Mount, Red=Hotend)",
    )
    sheet.paste(p4, (pw, ph))

    sheet.save(out_path)
    print(f"Saved {out_path}", flush=True)


def main() -> None:
    render_deflector_4view(OUT_DIR / "Deflector_preview.png")
    render_assembly_preview(OUT_DIR / "Assembly_preview.png")
    render_stl_4view(
        spacer_r3.OUT_DIR / "Xol_Eddy_Spacer_4mm_PrintPose_R3.stl",
        spacer_r3.OUT_DIR / "Spacer_preview.png",
        (6, 182, 212),
        "Xol Eddy Spacer 4mm R3",
    )
    render_stl_4view(
        mount_r3.OUT_DIR / "Xol_Eddy_Mount_InvertedT_PrintPose_R3.stl",
        mount_r3.OUT_DIR / "Mount_preview.png",
        (20, 184, 166),
        "Xol Eddy Mount Inverted-T R3",
    )
    print("RENDER_R3_SUITE_ALL_OK", flush=True)


if __name__ == "__main__":
    main()
