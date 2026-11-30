"""AD5M Voron Trident Toolhead R1 workspace (`AD5M_Trident_Toolhead_R1`).

Centers the official Armchair Heavy Industries Xol-Carriage (MGN12H) + A4T (Bambulab + Orbiter)
assembly on the bare 300mm MGN12 X-rail at X=0.0mm above the AD5M bed (Z_top=310.25mm), with
core toolhead hardware staged along the left edge of the bed for fitment.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path
from typing import Callable, Dict, Tuple

import FreeCAD as App
import Mesh
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
A4T_DIR = REPO / "reference" / "a4t_xol"
XOL_CARRIAGE_STEP = A4T_DIR / "Xol-Carriage_MGN12H_6mm_basic_belts.step"
XOL_EDDIE_STL = A4T_DIR / "Xol_Eddie_Module_UHF.stl"
R8_CACHE = REPO / "outputs" / "BambuMod_Orbiter25_Remix_R8" / "cache"
EBB42_STEP = REPO / "outputs" / "ebb42_mockup" / "EBB42_CAN_V1.1_reference.step"
EDDY_STEP = REPO / "outputs" / "Eddy_Duo_BambuMod_mount_R1" / "EDDY_official.step"
OUT_DIR = REPO / "outputs" / "AD5M_Trident_Toolhead_R1"
PARTS_DIR = OUT_DIR / "parts"

# Master datums matched to finalized +6.50mm raised gantry
Z_YRAIL_BASE = 320.730
Z_XY_BOT     = 333.730
Z_BELT_B     = 353.730
Z_BELT_A     = 363.730
Z_X_MID      = 358.730
Y_YC_NOM     = 0.000
Z_BED_MAX    = 310.250
X_XOL        = 0.0
Y_A4T_FIL    = -30.75
Z_A4T_NOZ        = 309.59
Z_BAMBU_SEAT_TOP = 357.09
R8_NOZ       = (-6.33, 12.08, -13.58)

OBSOLETE_STLS = (
    "Custom_X_Carriage_Base.stl",
    "Custom_Belt_Clamp_L.stl",
    "Custom_Belt_Clamp_R.stl",
    "Ref_MGN12H_X_Block_2.stl",
    "Ref_MGN12H_X_Block_3.stl",
    "VT_X_Carriage_Left.stl",
    "VT_X_Carriage_Right.stl",
    "Ref_Fan_3010_Hotend.stl",
    "Ref_Blower_5010.stl",
)


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def cyl_y(x: float, y0: float, y1: float, z: float, r: float) -> Part.Shape:
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def clean(shape: Part.Shape) -> Part.Shape:
    try:
        s = shape.removeSplitter()
        if s.isValid() and len(s.Solids) == len(shape.Solids):
            return s
    except Exception:
        pass
    return shape


def make_mgn12_x_rail() -> Part.Shape:
    """300mm bare MGN12 X-rail (X=[-150..+150], Y=[-2..+6], Z=[352.73..364.73]) with 12x M3 CB holes."""
    x0, x1 = -150.0, 150.0
    y_front, y_back = Y_YC_NOM - 2.0, Y_YC_NOM + 6.0
    z0, z1 = Z_X_MID - 6.0, Z_X_MID + 6.0
    rail = box(x0, x1, y_front, y_back, z0, z1)
    pitch = 25.0
    n = 12
    x_start = -0.5 * (n - 1) * pitch
    holes = []
    for k in range(n):
        xh = x_start + k * pitch
        holes.append(cyl_y(xh, y_front - 0.5, y_back + 0.5, Z_X_MID, 1.75))
        holes.append(cyl_y(xh, y_front - 0.5, y_front + 4.0, Z_X_MID, 3.00))
    return clean(rail.cut(Part.makeCompound(holes)))


def make_mgn12h_x_block() -> Part.Shape:
    """Front-facing MGN12H X-block (X=[-22.7..+22.7], Y=[-7..+3], Z=[345.23..372.23]) w/ 20x20 M3 holes."""
    y_front, y_back = Y_YC_NOM - 7.0, Y_YC_NOM + 3.0
    blk = box(-22.7, 22.7, y_front, y_back, Z_X_MID - 13.5, Z_X_MID + 13.5)
    u_ch = box(-23.0, 23.0, Y_YC_NOM - 2.2, y_back + 0.5, Z_X_MID - 6.2, Z_X_MID + 6.2)
    m3_holes = [
        cyl_y(hx, y_front - 0.5, y_front + 6.0, hz, 1.50)
        for hx in (-10.0, +10.0)
        for hz in (Z_X_MID - 10.0, Z_X_MID + 10.0)
    ]
    return clean(blk.cut(Part.makeCompound([u_ch] + m3_holes)))


def make_ad5m_bed() -> Part.Shape:
    """235x235x3.0mm AD5M PEI build plate centered at (0, 0) with top surface at Z_BED_MAX=310.25mm."""
    z0, z1 = Z_BED_MAX - 3.0, Z_BED_MAX
    plate = box(-117.5, 117.5, -117.5, 117.5, z0, z1)
    tab_pts = [
        App.Vector(-20.0, -117.5, z0),
        App.Vector(-20.0, -125.5, z0),
        App.Vector(-18.0, -127.5, z0),
        App.Vector(+18.0, -127.5, z0),
        App.Vector(+20.0, -125.5, z0),
        App.Vector(+20.0, -117.5, z0),
        App.Vector(-20.0, -117.5, z0),
    ]
    tab = Part.Face(Part.makePolygon(tab_pts)).extrude(App.Vector(0, 0, z1 - z0))
    bed = clean(plate.fuse(tab))
    frame_groove = box(-110.5, 110.5, -110.5, 110.5, z1 - 0.15, z1 + 0.2).cut(
        box(-109.5, 109.5, -109.5, 109.5, z1 - 0.20, z1 + 0.3)
    )
    cross_x = box(-12.0, 12.0, -0.4, 0.4, z1 - 0.15, z1 + 0.2)
    cross_y = box(-0.4, 0.4, -12.0, 12.0, z1 - 0.15, z1 + 0.2)
    return clean(bed.cut(Part.makeCompound([frame_groove, cross_x, cross_y])))


def _read_brep(path: Path) -> Part.Shape:
    sh = Part.Shape()
    sh.read(str(path))
    return sh


def _place_on_bed(
    sh: Part.Shape,
    cx: float,
    cy: float,
    rx: float = 0.0,
    ry: float = 0.0,
    rz: float = 0.0,
) -> Part.Shape:
    """Center shape at origin, rotate around X/Y/Z, and lay flat on Z_BED_MAX at (cx, cy)."""
    s = sh.copy()
    bb = s.BoundBox
    s.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.Center.z))
    if rx:
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), rx)
    if ry:
        s.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), ry)
    if rz:
        s.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), rz)
    bb2 = s.BoundBox
    s.translate(App.Vector(cx - bb2.Center.x, cy - bb2.Center.y, Z_BED_MAX - bb2.ZMin))
    return s


def load_ebb42_no_standoffs() -> Part.Shape:
    """Load detailed EBB42 STEP without the 4 rear mounting standoffs (ZMin >= -5.0)."""
    sh = Part.read(str(EBB42_STEP))
    kept = [s for s in sh.Solids if s.BoundBox.ZMin >= -5.0]
    return Part.makeCompound(kept)


def place_bambu_hotend() -> Part.Shape:
    """Place 47.50 mm Bambu X1C hotend seated flush against A4T ceiling (Z=[309.59, 357.09])."""
    sh = _read_brep(R8_CACHE / "ref_hotend.brep")
    sh.translate(App.Vector(-R8_NOZ[0], -R8_NOZ[1], -R8_NOZ[2]))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), -90.0)
    mat = App.Matrix()
    mat.scale(1.0, 1.0, 47.50 / sh.BoundBox.ZLength)
    sh = sh.transformGeometry(mat)
    sh.translate(App.Vector(X_XOL, Y_A4T_FIL, Z_BAMBU_SEAT_TOP - sh.BoundBox.ZMax))
    return sh


def place_orbiter_v25() -> Part.Shape:
    """Place Orbiter v2.5 extruder coaxially atop A4T_Orbiter_Adapter (Z_min=383.60)."""
    sh = _read_brep(R8_CACHE / "ref_orbiter.brep")
    sh.translate(App.Vector(-R8_NOZ[0], -R8_NOZ[1], 0.0))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    bb = sh.BoundBox
    sh.translate(App.Vector(X_XOL, Y_A4T_FIL, 383.60 - bb.ZMin))
    return sh


def place_eddy_duo_xol() -> Part.Shape:
    """Place naked BTT Eddy Duo PCB (case stripped, 2x Ø3.20 M3 holes) upright under Xol-Carriage."""
    raw = Part.read(str(EDDY_STEP))
    inner_shells = [s for s in raw.Shells if s.BoundBox.DiagonalLength <= 35.0]
    fr4_pcb = Part.makeBox(14.00, 30.00, 1.60, App.Vector(-81.33, -28.00, 2.86))
    for hx in (-79.58, -69.08):
        fr4_pcb = fr4_pcb.cut(Part.makeCylinder(1.60, 2.30, App.Vector(hx, -8.09, 2.50), App.Vector(0, 0, 1)))
    parts = inner_shells + [fr4_pcb]
    sh = Part.makeCompound(parts)
    bb = sh.BoundBox
    sh.translate(App.Vector(-bb.Center.x, 0.0, 0.0))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb2 = sh.BoundBox
    sh.translate(App.Vector(X_XOL - bb2.Center.x, -8.05 - bb2.YMax, (Z_A4T_NOZ + 2.00) - bb2.ZMin))
    return sh


def place_ebb42_rear() -> Part.Shape:
    """Place BTT EBB42 upright behind Xol-Carriage / MGN12 X-rail (Y_min=8.0, Z_center=380.72)."""
    sh = load_ebb42_no_standoffs()
    bb = sh.BoundBox
    sh.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.Center.z))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb2 = sh.BoundBox
    sh.translate(App.Vector(X_XOL - bb2.Center.x, 8.0 - bb2.YMin, 380.72 - bb2.Center.z))
    return sh


def _transform_a4t_body(sh: Part.Shape) -> Part.Shape:
    """Orient A4T cowling/duct STEPs upright onto Xol_Carriage front face (bottom M3x50 holes @ (0, -16.60, 326.60))."""
    s = max(sh.Solids, key=lambda x: x.Volume).copy() if len(sh.Solids) > 1 else sh.copy()
    s.translate(App.Vector(0.0, -26.50, -46.00))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    s.translate(App.Vector(X_XOL, -16.60, 326.60))
    return s


def load_a4t_cowling_m3x45() -> Part.Shape:
    """Load A4T Cowling with deepened 6.60 mm lower counterbores (for M3x45 SHCS) upright on Xol_Carriage."""
    import sys

    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    from export_a4t_cowling_m3x45 import convert_cowling

    sh, _ = convert_cowling()
    return _transform_a4t_body(sh)


def load_a4t_orbiter_adapter() -> Part.Shape:
    """Seat A4T Orbiter extruder adapter coaxially on A4T cowling filament axis (0, Y_A4T_FIL, 375.60)."""
    sh = Part.read(str(A4T_DIR / "A4T_Orbiter_Adapter_Xol.step"))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    sh.translate(App.Vector(X_XOL, Y_A4T_FIL, 375.60))
    return sh


def load_xol_carriage_step() -> Part.Shape:
    """Load converted Xol-Carriage MGN12H (hex nut pockets + M3x4.6x5.7 bores) upright on Ref_MGN12H_X_Block."""
    import sys

    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    from export_xol_carriage_nuts import convert_carriage

    sh, _ = convert_carriage()
    sh = sh.copy()
    sh.translate(App.Vector(0.0, 2.36, -9.60))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    sh.translate(App.Vector(X_XOL, Y_YC_NOM - 7.0, Z_X_MID))
    return sh


def build_xol_eddy_inverted_t() -> Part.Shape:
    """Build flat-faced inverted-T naked Eddy Duo block (Z=[326.876,336.50]) with rear M3 square-nut counterbores."""
    z_shelf = 333.876
    z_bot = z_shelf - 7.00
    z_stem_top = 336.50
    y_front = -7.85
    y_back = 1.36

    # Pure flat-faced inverted-T block (2 mm lower top & 2 mm lower bottom)
    crossbar = Part.makeBox(41.00, y_back - y_front, z_shelf - z_bot, App.Vector(X_XOL - 20.50, y_front, z_bot))
    stem = Part.makeBox(18.00, y_back - y_front, z_stem_top - z_bot, App.Vector(X_XOL - 9.00, y_front, z_bot))

    body = crossbar.fuse(stem)

    cuts = []
    for sx in (-1.0, 1.0):
        # Crossbar vertical M3 clearance + bottom SHCS counterbores into Xol-Carriage inserts (±16.24, -2.72)
        p_ear = App.Vector(X_XOL + sx * 16.24, -2.72, z_bot - 0.50)
        cuts.append(Part.makeCylinder(1.70, (z_shelf - z_bot) + 1.00, p_ear, App.Vector(0, 0, 1)))
        cuts.append(Part.makeCylinder(3.10, 4.70, p_ear, App.Vector(0, 0, 1)))

        # Rear M3 square-nut counterbore channel into face 3 (Y=1.36): 5.60 mm wide x 2.65 mm deep (Y=[-1.29, 1.36])
        xc = X_XOL + sx * 5.25
        cuts.append(Part.makeBox(5.60, 1.80 - (-1.29), 336.60 - 328.08, App.Vector(xc - 2.80, -1.29, 328.08)))

        # Narrow linear M3 bolt slot (-2.00/+0.90 mm around Z=332.88) through full Y depth
        slot_r = 1.70
        z_lo, z_hi = 330.88, 333.78
        y0_cut, d_cut = -8.50, 1.80 - (-8.50)
        cuts.append(Part.makeBox(2.0 * slot_r, d_cut, z_hi - z_lo, App.Vector(xc - slot_r, y0_cut, z_lo)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_lo), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_hi), App.Vector(0, 1, 0)))

    for cut in cuts:
        body = body.cut(cut)

    body = body.removeSplitter()

    # Step A: Fillet outer along-Y edges (r=0.50); nut-channel corners fillet cleanly in Step C
    y_outer = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.ZLength) < 0.02
        and e.BoundBox.YLength > 0.50 and abs(e.BoundBox.Center.x) >= 8.95
    ]
    if y_outer:
        body = body.makeFillet(0.50, y_outer)

    # Step B: Chamfer every edge on the bed-contact face (1: Y=-7.85) BEFORE filleting the rest
    bed_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.YMin - (-7.85)) < 0.01 and abs(f.BoundBox.YMax - (-7.85)) < 0.01
    ]
    bed_edges = [e for f in bed_faces for e in f.Edges]
    body = body.makeChamfer(0.40, bed_edges)

    # Step C: Fillet all remaining non-bed edges together (skipping chamfer seams & cylinder UV seams)
    non_bed = [
        e for e in body.Edges
        if e.BoundBox.YMin > -7.40
        and not (e.BoundBox.XLength < 0.01 and e.BoundBox.YLength < 0.01 and abs(e.BoundBox.Center.x) > 12.0)
    ]
    body = body.makeFillet(0.30, non_bed)

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid Eddy mount solid after fillet/chamfer: solids={len(body.Solids)}, valid={body.isValid()}")

    return body


def build_xol_eddy_spacer() -> Part.Shape:
    """Build beefed-up 4.00 mm Eddy PCB spacer with 0.30 mm clearances around USB-C and SMDs."""
    body = Part.makeBox(15.60, 4.00, 339.00 - 329.48, App.Vector(X_XOL - 7.80, -11.85, 329.48))
    # Upper USB-C cutout (>=0.30 mm clear of shell 340..342: X=[-4.89,4.67], Z=[335.43,342.48])
    body = body.cut(Part.makeBox(10.40, 4.70, 339.50 - 335.13, App.Vector(X_XOL - 5.20, -12.20, 335.13)))
    # Symmetric 45 deg triangular gussets at arm bases (±5.20, 335.13)
    leg = 1.40
    for sx in (-1.0, 1.0):
        x_in = X_XOL + sx * 5.25
        x_toe = X_XOL + sx * (5.20 - leg)
        pts = [
            App.Vector(x_in, -11.85, 335.08),
            App.Vector(x_toe, -11.85, 335.08),
            App.Vector(x_in, -11.85, 335.13 + leg),
            App.Vector(x_in, -11.85, 335.08),
        ]
        gusset = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0.0, 4.00, 0.0))
        body = body.fuse(gusset)
    # Closed-bottom center relief pocket (5.30 mm wide, >=0.30 mm clear of shell 147 & wires)
    body = body.cut(Part.makeBox(5.30, 1.75, 335.20 - 331.05, App.Vector(X_XOL - 2.65, -12.00, 331.05)))
    for sx in (-1.0, 1.0):
        body = body.cut(Part.makeCylinder(1.65, 4.70, App.Vector(X_XOL + sx * 5.25, -12.20, 332.88), App.Vector(0, 1, 0)))

    # Third center bottom prong (1 -> 2, Z=[322.75, 329.48]) with symmetric 45 deg root gussets
    body = body.fuse(Part.makeBox(3.60, 4.00, 329.53 - 322.75, App.Vector(X_XOL - 1.80, -11.85, 322.75)))
    for sx in (-1.0, 1.0):
        x_in = X_XOL + sx * 1.75
        x_toe = X_XOL + sx * (1.80 + leg)
        pts_bot = [
            App.Vector(x_in, -11.85, 329.53),
            App.Vector(x_toe, -11.85, 329.53),
            App.Vector(x_in, -11.85, 329.48 - leg),
            App.Vector(x_in, -11.85, 329.53),
        ]
        body = body.fuse(Part.Face(Part.makePolygon(pts_bot)).extrude(App.Vector(0.0, 4.00, 0.0)))

    body = body.removeSplitter()

    # Step A: Fillet every vertical (along-Y) edge first so corner transitions are smooth chains
    y_edges = [e for e in body.Edges if e.BoundBox.YMin < -7.90 and e.BoundBox.YMax > -11.80]
    body = body.makeFillet(0.40, y_edges)

    # Step B: Chamfer every edge on the bed-contact face (Y=-7.85) BEFORE filleting the PCB side
    bed_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.YMin - (-7.85)) < 0.01 and abs(f.BoundBox.YMax - (-7.85)) < 0.01
    ]
    bed_edges = [e for f in bed_faces for e in f.Edges]
    body = body.makeChamfer(0.35, bed_edges)

    # Step C: Fillet all remaining non-bed edges (PCB face Y=-11.85 & pocket floor Y=-10.25)
    non_bed = [e for e in body.Edges if e.BoundBox.YMax < -7.90]
    body = body.makeFillet(0.30, non_bed)

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid spacer solid after fillet/chamfer: solids={len(body.Solids)}, valid={body.isValid()}")

    return body


def export_stl(
    shape: Part.Shape,
    out_path: Path,
    linear_deflection: float = 0.05,
    angular_deflection: float = 0.15,
    allow_open_ref: bool = False,
) -> Dict[str, object]:
    MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=linear_deflection,
        AngularDeflection=angular_deflection,
        Relative=False,
    ).write(str(out_path))
    bb = shape.BoundBox
    valid = (len(shape.Faces) > 0) if allow_open_ref else bool(shape.isValid())
    return {
        "name": out_path.stem,
        "stl": str(out_path.relative_to(REPO)),
        "solids": len(shape.Solids),
        "valid": valid,
        "bbox": {
            "x": [round(bb.XMin, 2), round(bb.XMax, 2)],
            "y": [round(bb.YMin, 2), round(bb.YMax, 2)],
            "z": [round(bb.ZMin, 2), round(bb.ZMax, 2)],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AD5M Trident Toolhead R1 (Xol-Carriage + A4T) STLs.")
    parser.add_argument(
        "--only",
        default="",
        help="Comma-separated part stems to rebuild (default: build all).",
    )
    args = parser.parse_args()
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OBSOLETE_STLS:
        p = PARTS_DIR / stale
        if p.exists():
            p.unlink()

    specs: Dict[str, Tuple[Callable[[], Part.Shape], float, float, bool]] = {
        "Ref_MGN12_X_Rail":     (make_mgn12_x_rail, 0.05, 0.15, False),
        "Ref_MGN12H_X_Block":   (make_mgn12h_x_block, 0.05, 0.15, False),
        "Ref_AD5M_Bed":         (make_ad5m_bed, 0.05, 0.15, False),
        "Xol_Carriage_MGN12H":  (load_xol_carriage_step, 0.20, 0.35, True),
        "A4T_Cowling":          (load_a4t_cowling_m3x45, 0.20, 0.35, True),
        "A4T_HE_Duct":          (lambda: _transform_a4t_body(Part.read(str(A4T_DIR / "A4T_HE_Duct_Bambu.step"))), 0.15, 0.30, True),
        "A4T_Orbiter_Adapter":  (load_a4t_orbiter_adapter, 0.15, 0.30, True),
        "Ref_Bambu_X1C_Hotend": (place_bambu_hotend, 0.05, 0.15, True),
        "Ref_Orbiter_v25":      (place_orbiter_v25, 0.05, 0.15, True),
        "Ref_BTT_EBB42":        (lambda: _place_on_bed(load_ebb42_no_standoffs(), cx=-90.0, cy=-13.0), 0.35, 0.50, True),
        "Ref_BTT_Eddy_Duo":     (place_eddy_duo_xol, 0.25, 0.40, True),
        "Xol_Eddie_Module":     (build_xol_eddy_inverted_t, 0.05, 0.15, False),
        "Xol_Eddy_Spacer":      (build_xol_eddy_spacer, 0.05, 0.15, False),
    }

    val_path = OUT_DIR / "validation.json"
    existing: Dict[str, Dict[str, object]] = {}
    if only and val_path.is_file():
        try:
            old = json.loads(val_path.read_text(encoding="utf-8"))
            existing = {p["name"]: p for p in old.get("parts", []) if "name" in p}
        except Exception:
            existing = {}

    reports = []
    for name, (builder, lin_def, ang_def, allow_open) in specs.items():
        if only and name not in only and name in existing and (PARTS_DIR / f"{name}.stl").is_file():
            reports.append(existing[name])
            continue
        reports.append(
            export_stl(
                builder(),
                PARTS_DIR / f"{name}.stl",
                linear_deflection=lin_def,
                angular_deflection=ang_def,
                allow_open_ref=allow_open,
            )
        )

    for rep in reports:
        if not rep.get("valid"):
            raise RuntimeError(f"Invalid shape generated: {rep}")

    elapsed = round(time.perf_counter() - t0, 3)
    summary = {
        "datums_mm": {
            "Z_YRAIL_BASE": Z_YRAIL_BASE,
            "Z_XY_BOT": Z_XY_BOT,
            "Z_BELT_B": Z_BELT_B,
            "Z_BELT_A": Z_BELT_A,
            "Z_X_MID": Z_X_MID,
            "Y_YC_NOM": Y_YC_NOM,
            "Z_BED_MAX": Z_BED_MAX,
        },
        "parts": reports,
        "elapsed_s": elapsed,
    }
    val_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"TOOLHEAD_SPACE_OK: parts={len(reports)} rebuilt={sorted(only) if only else 'ALL'} elapsed={elapsed:.2f}s", flush=True)


if __name__ == "__main__":
    main()
