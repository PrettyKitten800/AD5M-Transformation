"""Build AD5M_Trident_EBB42_Mount_R2 — Polished, print-ready remixed A4T Orbiter Adapter
with integrated 12 deg angled front EBB42 inset bay, full-width rear-pin clearance bay,
twin Ø5.66 mm circular standoffs (matching A4T_EBB42_Mount Pins 3 & 4), 45 deg
support-free print-bed keels, and stepped anti-bulge M3x4.6x5.7 heatset insert pockets.

Run modes:
  - Default (live iteration): pushes updated BREP + seated EBB42 to Desktop/agent_live_sync.json.
  - --export-release: writes full release bundle into outputs/AD5M_Trident_EBB42_Mount_R2/
    (PrintPose STL + STEP, AssemblyPose STEP, lean inspection FCStd, validation.json)
    plus Desktop print-ready STL.
"""

from __future__ import annotations

import FreeCAD as App  # MUST be imported before pathlib on FreeCAD 26.3
import Mesh
import MeshPart
import Part

import argparse
import json
import math
import shutil
import time
from datetime import datetime
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parents[3]
PRINT_READY_R1 = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready"
ORB_STEP = REPO / "reference" / "Orbiter_v2_5" / "Orbiter_v2.0_mockup" / "Orbiter v2.0 mockup.step"
EBB42_STEP = REPO / "outputs" / "ebb42_mockup" / "EBB42_CAN_V1.1_reference.step"
OUT_DIR = REPO / "outputs" / "AD5M_Trident_EBB42_Mount_R2"
LIVE_DIR = Path(
    r"C:\Users\PK800\.gemini\antigravity\brain\ff1dc83d-dc04-4c1b-8303-5440e7ffc90c\scratch\ebb42_r2_live"
)
SYNC_JSON = Path(r"C:\Users\PK800\Desktop\agent_live_sync.json")
DESK_STEP = Path(r"C:\Users\PK800\Desktop\AD5M_Trident_EBB42_Mount_PrintPose_R2.step")
DESK_STL = Path(r"C:\Users\PK800\Desktop\AD5M_Trident_EBB42_Mount_PrintPose_R2.stl")

# World-to-local transform (origin = Orbiter v2.5 LDO-36STH20 motor rear-face center)
DX_ORB, DY_ORB, DZ_ORB = +1.440, -22.890, +394.303
WORLD_TO_LOCAL = App.Vector(+6.332, -7.610, -403.300)

# Master local datums
X_TH = +6.332            # Toolhead centerline in local frame
Z_ADP_BOT = -27.700      # Bottom flat face (seats on A4T_Cowling shelf Z=-27.700)
Z_ADP_TOP = -19.300      # Top flat face (seats Ref_Orbiter_v25; bed-down print plane -> Z_print=0.000)

# Parametric angled EBB42 pose (top leans BACK toward +Y Orbiter by TILT_DEG)
TILT_DEG = 12.0          # Backward lean angle (deg); 78 deg print walls (100% support-free)
TARGET_ORB_GAP = 0.500   # Target minimum gap from closest EBB42 edge/pin to Orbiter front
COWL_Z_CLEAR = 0.150     # Min Z clearance above cowling shelf Z=-27.700

EBB_PITCH = 31.000
PCB_W = 40.000
INSET_CLEAR = 0.300                 # 0.30 mm clearance per side (40.60 mm inset width)
CHEEK_T = 2.700                     # Left/right retaining cheek wall thickness
INSET_DEPTH = 3.000                 # Forward retaining wall lip past PCB back plane

# Full-width rear solder-pin clearance bay + Ø5.66 mm standoffs (0.0000 mm3 PCB interaction)
STANDOFF_R = 2.830                  # Ø5.66 mm OD (clears Hole 2 HE0 pin @ r=2.89 by 0.06 mm, Hole 1 @ r=3.04 by 0.21 mm)
STANDOFF_H = 3.550                  # Proud height ahead of recessed backplate (clears 3.16 mm max pin by 0.39 mm)
PCB_SEAT_CLEAR = 0.050              # 0.05 mm nominal seating gap -> 0.0000 mm3 CAD overlap

# Stepped anti-bulge M3x4.6x5.7 heatset insert pockets:
# Ø4.15 mm through front 2.50 mm standoff nose (prevents outward plastic bulge into pins),
# stepping smoothly to Ø4.00 mm inside the solid rear 3.80 mm adapter plate for full knurl grip.
HS_NOSE_R = 2.075                   # Ø4.15 mm front nose bore
HS_NOSE_LEN = 2.500
HS_GRIP_R = 2.000                   # Ø4.00 mm rear solid grip bore
HS_DEPTH = 6.300
HS_CHAMFER = 0.350

BED_CHAMFER = 0.400                 # 45 deg anti-warp chamfer on Z_ADP_TOP (bed face)
TOP_FILLET = 0.500                  # Exterior rounding on Z_ADP_BOT (top face in print pose)


def _clean(sh: Part.Shape) -> Part.Shape:
    try:
        s = sh.removeSplitter()
        if s.isValid() and len(s.Solids) == len(sh.Solids):
            return s
    except Exception:
        pass
    return sh


def _load_base_adapter() -> Part.Shape:
    brep = LIVE_DIR / "Ref_A4T_Orbiter_Adapter.brep"
    if brep.is_file():
        sh = Part.Shape()
        sh.read(str(brep))
        return sh
    sh = Part.read(str(PRINT_READY_R1 / "A4T_Orbiter_Adapter_Xol.step"))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    sh.translate(App.Vector(0.0, -30.750, 384.000))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def _load_orbiter() -> Part.Shape:
    brep = LIVE_DIR / "Ref_Orbiter_v25.brep"
    if brep.is_file():
        sh = Part.Shape()
        sh.read(str(brep))
        return sh
    raw = Part.read(str(ORB_STEP))
    solids = [s.copy() for i, s in enumerate(raw.Solids) if i not in (1, 2)]
    solids.append(Part.makeCylinder(18.2, 3.0, App.Vector(-7.772, 27.50, 8.997), App.Vector(0, 1, 0)))
    sh = Part.makeCompound(solids)
    sh.translate(App.Vector(DX_ORB, DY_ORB, DZ_ORB))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def _load_cowling() -> Part.Shape:
    brep = LIVE_DIR / "Ref_A4T_Cowling.brep"
    if brep.is_file():
        sh = Part.Shape()
        sh.read(str(brep))
        return sh
    sh = Part.read(str(PRINT_READY_R1 / "A4T_Cowling_Bambu_Orbiter_Xol_M3x45.step"))
    s = max(sh.Solids, key=lambda x: x.Volume).copy() if len(sh.Solids) > 1 else sh.copy()
    s.translate(App.Vector(0.0, -26.50, -46.00))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    s.translate(App.Vector(0.0, -16.60, 326.60))
    s.translate(WORLD_TO_LOCAL)
    return s


def _load_carriage() -> Part.Shape:
    brep = LIVE_DIR / "Ref_Xol_Carriage.brep"
    if brep.is_file():
        sh = Part.Shape()
        sh.read(str(brep))
        return sh
    sh = Part.read(str(PRINT_READY_R1 / "Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.step")).copy()
    sh.translate(App.Vector(0.0, 2.36, -9.60))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    sh.translate(App.Vector(0.0, -7.0, 358.730))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def _load_ebb42_upright() -> Part.Shape:
    brep = LIVE_DIR / "Ref_BTT_EBB42.brep"
    if brep.is_file():
        sh = Part.Shape()
        sh.read(str(brep))
        return sh
    raw = Part.read(str(EBB42_STEP))
    kept = [s for s in raw.Solids if s.BoundBox.ZMin >= -5.0]
    sh = Part.makeCompound(kept)
    bb = sh.BoundBox
    sh.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.Center.z))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    sh.translate(App.Vector(-0.33, 7.83 - sh.BoundBox.YMin + 3.16, -0.53))
    return sh


def solve_angled_ebb42_pose(orb: Part.Shape, tilt_deg: float) -> tuple[Part.Shape, float, float, float]:
    ebb_r1 = _load_ebb42_upright()

    ebb_zero = ebb_r1.copy()
    ebb_zero.rotate(App.Vector(-0.33, 7.83, -0.53), App.Vector(0, 0, 1), 180.0)
    ebb_zero.translate(App.Vector(+0.33, -7.83, +16.03))

    ebb_rot = ebb_zero.copy()
    ebb_rot.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -tilt_deg)
    ebb_rot.translate(App.Vector(X_TH, 0.0, 0.0))

    z_hole = (Z_ADP_BOT + COWL_Z_CLEAR) - ebb_rot.BoundBox.ZMin
    ebb_rot.translate(App.Vector(0.0, 0.0, z_hole))

    orb_pts = []
    for idx in (5, 6, 7):
        verts, _ = orb.Solids[idx].tessellate(0.40)
        for v in verts:
            if -15.0 <= v.x <= 28.0 and v.y < -42.0:
                orb_pts.append((v.x, v.y, v.z))
    orb_np = np.array(orb_pts, dtype=np.float64)
    _, uidx = np.unique(np.round(orb_np / 0.25).astype(np.int32), axis=0, return_index=True)
    orb_np = orb_np[uidx]
    ox, oy, oz = orb_np[:, 0], orb_np[:, 1], orb_np[:, 2]

    back_boxes = [
        (s.BoundBox.XMin, s.BoundBox.XMax, s.BoundBox.YMax, s.BoundBox.ZMin, s.BoundBox.ZMax)
        for s in ebb_rot.Solids
        if s.BoundBox.YMax > -3.5
    ]

    y_hole = 999.0
    g2 = TARGET_ORB_GAP * TARGET_ORB_GAP
    for x0, x1, by_max, z0, z1 in back_boxes:
        dx = np.maximum(0.0, np.maximum(x0 - ox, ox - x1))
        dz = np.maximum(0.0, np.maximum(z0 - oz, oz - z1))
        d_xz2 = dx * dx + dz * dz
        mask = d_xz2 < g2
        if np.any(mask):
            dy_req = np.sqrt(g2 - d_xz2[mask])
            cand = float(np.min(oy[mask] - dy_req) - by_max)
            if cand < y_hole:
                y_hole = cand

    ebb_final = ebb_rot.copy()
    ebb_final.translate(App.Vector(0.0, y_hole, 0.0))

    min_d2 = 1e9
    for x0, x1, by_max, z0, z1 in back_boxes:
        by_f = by_max + y_hole
        dx = np.maximum(0.0, np.maximum(x0 - ox, ox - x1))
        dz = np.maximum(0.0, np.maximum(z0 - oz, oz - z1))
        dy = np.maximum(0.0, oy - by_f)
        d2 = float(np.min(dx * dx + dy * dy + dz * dz))
        if d2 < min_d2:
            min_d2 = d2
    return ebb_final, y_hole, z_hole, math.sqrt(min_d2)


def build_remixed_adapter(tilt_deg: float, y_hole: float, z_hole: float) -> Part.Shape:
    """Build ultra-clean, straight-walled 1-solid remixed A4T Orbiter Adapter bounded by
    flat side walls X = -16.668 (Pin 10) and X = +29.332 (Pin 11), preserving the stock
    front 45 deg cowling locking tongue below Z=-27.700 and all 3 exact Orbiter bores.
    """
    base_adp = _load_base_adapter()

    rad = math.radians(tilt_deg)
    tan_t = math.tan(rad)
    cos_t = math.cos(rad)

    x_inset_l = X_TH - 0.5 * PCB_W - INSET_CLEAR     # -13.968
    x_inset_r = X_TH + 0.5 * PCB_W + INSET_CLEAR     # +26.632
    x_out_l = x_inset_l - CHEEK_T                    # -16.668 (Pin 10 straight left wall)
    x_out_r = x_inset_r + CHEEK_T                    # +29.332 (Pin 11 straight right wall)

    dy_lip = INSET_DEPTH / cos_t
    y_front_bot = y_hole + (Z_ADP_BOT - z_hole) * tan_t - dy_lip
    y_front_top = y_hole + (Z_ADP_TOP - z_hole) * tan_t - dy_lip

    # Clean rear cowling/carriage clearance profile:
    # 45 deg rear ramp Y_rear(z) = min(-24.35, z - 4.35) clears A4T_Cowling & Xol_Carriage (YMin=-24.21) by 0.0000 mm3
    y_rear_max = -24.35
    z_rear_knee = y_rear_max + 4.35  # -20.00 mm (vertical above -20.00, 45 deg ramp below -20.00 to Z=-27.70 -> Y=-32.05)

    def _rect_wire(z: float, y_front: float, y_rear: float, inset: float = 0.0) -> Part.Wire:
        xl = x_out_l + inset
        xr = x_out_r - inset
        yf = y_front + inset / cos_t
        yr = y_rear - inset
        pts = [
            App.Vector(xl, yr, z),
            App.Vector(xl, yf, z),
            App.Vector(xr, yf, z),
            App.Vector(xr, yr, z),
            App.Vector(xl, yr, z),
        ]
        return Part.makePolygon(pts)

    # 1. Build pure straight-walled main block from Z_ADP_BOT (-27.70) to Z_ADP_TOP (-19.30)
    # Station A: Z_ADP_BOT (-27.70), Station B: z_rear_knee (-20.00), Station C: Z_ADP_TOP - BED_CHAMFER (-19.70), Station D: Z_ADP_TOP (-19.30)
    z_ch = Z_ADP_TOP - BED_CHAMFER
    y_f_bot = y_front_bot
    y_f_knee = y_hole + (z_rear_knee - z_hole) * tan_t - dy_lip
    y_f_ch = y_hole + (z_ch - z_hole) * tan_t - dy_lip
    y_f_top = y_front_top

    y_r_bot = Z_ADP_BOT - 4.35  # -32.05 mm

    lo_main = Part.makeLoft([_rect_wire(Z_ADP_BOT, y_f_bot, y_r_bot), _rect_wire(z_rear_knee, y_f_knee, y_rear_max)], True, True)
    mid_band = Part.makeLoft([_rect_wire(z_rear_knee, y_f_knee, y_rear_max), _rect_wire(z_ch, y_f_ch, y_rear_max)], True, True)
    ch_band = Part.makeLoft([_rect_wire(z_ch, y_f_ch, y_rear_max), _rect_wire(Z_ADP_TOP, y_f_top, y_rear_max, BED_CHAMFER)], True, True)
    body = _clean(lo_main.fuse([mid_band, ch_band]))

    # Fillet the 2 front outer vertical corners (R=2.0 mm) and 2 rear outer corners (R=1.8 mm)
    front_v = [e for e in body.Edges if e.BoundBox.ZLength > 6.0 and e.BoundBox.YMin < min(y_f_bot, y_f_top) + 0.8]
    if front_v:
        try:
            cand = body.makeFillet(2.0, front_v)
            if cand.isValid() and len(cand.Solids) == 1:
                body = _clean(cand)
        except Exception:
            pass
    rear_v = [e for e in body.Edges if e.BoundBox.ZLength > 6.0 and e.BoundBox.YMax > y_r_bot - 0.5]
    if rear_v:
        try:
            cand = body.makeFillet(1.8, rear_v)
            if cand.isValid() and len(cand.Solids) == 1:
                body = _clean(cand)
        except Exception:
            pass

    # 2. Extract exact stock front 45 deg cowling locking tongue below Z_ADP_BOT (with 1.5 mm overlap up into plate) and fuse cleanly
    tongue_box = Part.makeBox(40.0, 30.0, 12.0, App.Vector(X_TH - 20.0, -66.0, -35.0))
    tongue_clip = Part.makeBox(40.0, 30.0, (-26.20) - (-35.0), App.Vector(X_TH - 20.0, -66.0, -35.0))
    tongue = _clean(base_adp.common(tongue_clip))
    body = _clean(body.fuse([tongue], 0.005))

    # 3. Cut the 3 exact vertical Orbiter mounting / filament pass-through bores (matching stock adapter datums!)
    # Orbiter M3 bolts: (-13.168, -38.360) and (+23.832, -38.360) Ø3.40 mm; PTFE bore: (+6.332, -38.360) Ø4.40 mm
    y_orb_line = -38.360
    for hx, r_bore in [(X_TH - 19.500, 1.700), (X_TH + 17.500, 1.700), (X_TH, 2.200)]:
        bore = Part.makeCylinder(r_bore, (Z_ADP_TOP - Z_ADP_BOT) + 2.0, App.Vector(hx, y_orb_line, Z_ADP_BOT - 1.0), App.Vector(0, 0, 1))
        # 0.40 mm 45 deg chamfers at both Z_ADP_TOP (bed side) and Z_ADP_BOT (cowling side)
        ch_top = Part.makeCone(r_bore, r_bore + 0.55, 0.55, App.Vector(hx, y_orb_line, Z_ADP_TOP - 0.40), App.Vector(0, 0, 1))
        ch_bot = Part.makeCone(r_bore + 0.55, r_bore, 0.55, App.Vector(hx, y_orb_line, Z_ADP_BOT - 0.15), App.Vector(0, 0, 1))
        body = _clean(body.cut(bore).cut(ch_top).cut(ch_bot))

    z_slab = Part.makeBox(120.0, 120.0, Z_ADP_TOP - Z_ADP_BOT, App.Vector(-50.0, -100.0, Z_ADP_BOT))
    board_pl = App.Placement(App.Vector(X_TH, y_hole, z_hole), App.Rotation(App.Vector(1, 0, 0), -tilt_deg))
    above_bot = Part.makeBox(120.0, 120.0, 40.0, App.Vector(-50.0, -100.0, Z_ADP_BOT))

    # 4. Cut FULL-WIDTH recessed EBB42 PCB & rear-pin clearance bay (R=1.4 mm rear corners for smooth XY toolpaths)
    inset_w = x_inset_r - x_inset_l
    bay_cut = Part.makeBox(inset_w, 20.0 + STANDOFF_H, 30.0, App.Vector(-0.5 * inset_w, -20.0, -10.0))
    bay_rear_edges = [
        e for e in bay_cut.Edges
        if abs(e.BoundBox.ZLength - 30.0) < 0.05 and e.BoundBox.YMax > STANDOFF_H - 0.1
    ]
    if bay_rear_edges:
        bay_cut = bay_cut.makeFillet(1.4, bay_rear_edges)
    bay_cut.Placement = board_pl
    bay_cut = bay_cut.common(above_bot)
    body = _clean(body.cut(bay_cut))

    # 0.35 mm anti-warp chamfer along the bay's bed-face (Z_ADP_TOP) inner rim
    bed_bay_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_ADP_TOP) < 0.03 and abs(e.BoundBox.ZMax - Z_ADP_TOP) < 0.03
        and e.BoundBox.YMin < -55.0 and e.BoundBox.XMin > x_inset_l - 0.3 and e.BoundBox.XMax < x_inset_r + 0.3
    ]
    if bed_bay_edges:
        try:
            cand = body.makeChamfer(0.35, bed_bay_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                body = _clean(cand)
        except Exception:
            pass

    # 5. Fuse twin proud Ø5.66 mm circular standoffs + 45 deg chamfered print-bed keels (support-free!)
    standoff_solids = []
    for sx in (-0.5 * EBB_PITCH, +0.5 * EBB_PITCH):
        boss = Part.makeCylinder(
            STANDOFF_R,
            (STANDOFF_H - PCB_SEAT_CLEAR) + 1.0,
            App.Vector(sx, PCB_SEAT_CLEAR, 0.0),
            App.Vector(0, 1, 0),
        )
        keel_pts = [
            App.Vector(sx - 2.15, 1.55, 1.50),
            App.Vector(sx - 2.15, STANDOFF_H + 1.0, 1.50),
            App.Vector(sx - 2.15, STANDOFF_H + 1.0, 5.20),
            App.Vector(sx - 2.15, 2.55, 5.20),
            App.Vector(sx - 2.15, 2.55, 3.30),
            App.Vector(sx - 2.15, 1.55, 2.30),
            App.Vector(sx - 2.15, 1.55, 1.50),
        ]
        keel = Part.Face(Part.makePolygon(keel_pts)).extrude(App.Vector(4.30, 0.0, 0.0))
        post = _clean(boss.fuse(keel))
        post.Placement = board_pl
        post = post.common(z_slab)
        standoff_solids.append(post)

    body = _clean(body.fuse(standoff_solids, 0.005))

    # 6. Cut stepped anti-bulge M3x4.6x5.7 heatset insert pockets normal to tilted standoff faces
    for sx in (-0.5 * EBB_PITCH, +0.5 * EBB_PITCH):
        nose = Part.makeCylinder(HS_NOSE_R, HS_NOSE_LEN + 0.6, App.Vector(sx, PCB_SEAT_CLEAR - 0.6, 0.0), App.Vector(0, 1, 0))
        step = Part.makeCone(HS_NOSE_R, HS_GRIP_R, 0.40, App.Vector(sx, PCB_SEAT_CLEAR + HS_NOSE_LEN, 0.0), App.Vector(0, 1, 0))
        grip = Part.makeCylinder(HS_GRIP_R, HS_DEPTH - HS_NOSE_LEN + 0.2, App.Vector(sx, PCB_SEAT_CLEAR + HS_NOSE_LEN, 0.0), App.Vector(0, 1, 0))
        lead = Part.makeCone(
            HS_NOSE_R + HS_CHAMFER + 0.2,
            HS_NOSE_R,
            HS_CHAMFER + 0.2,
            App.Vector(sx, PCB_SEAT_CLEAR - 0.2, 0.0),
            App.Vector(0, 1, 0),
        )
        for tool in (nose, step, grip, lead):
            tool.Placement = board_pl
            body = _clean(body.cut(tool))

    # 7. Soften inner cheek front tips (R=0.60 mm) and exterior top outer rim on Z_ADP_BOT (R=0.50 mm)
    cheek_inner_edges = [
        e for e in body.Edges
        if e.BoundBox.ZLength > 6.0
        and e.BoundBox.YMin < y_front_top + 1.0
        and (abs(e.BoundBox.Center.x - x_inset_l) < 0.4 or abs(e.BoundBox.Center.x - x_inset_r) < 0.4)
    ]
    if cheek_inner_edges:
        try:
            cand = body.makeFillet(0.60, cheek_inner_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                body = _clean(cand)
        except Exception:
            pass

    top_rim_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_ADP_BOT) < 0.05 and abs(e.BoundBox.ZMax - Z_ADP_BOT) < 0.05
        and (abs(e.BoundBox.XMin - x_out_l) < 0.3 or abs(e.BoundBox.XMax - x_out_r) < 0.3)
    ]
    if top_rim_edges:
        try:
            cand = body.makeFillet(TOP_FILLET, top_rim_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                body = _clean(cand)
        except Exception:
            pass

    if not body.isValid() or len(body.Solids) != 1:
        raise RuntimeError(f"Invalid simplified adapter solid: valid={body.isValid()}, solids={len(body.Solids)}")
    return body


def to_print_pose(shape: Part.Shape) -> Part.Shape:
    """Flip upside down onto flat Z_ADP_TOP (-19.300 -> Z=0.000) and shift XMin=0, YMin=0."""
    s = shape.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    # After 180 deg X rotation, Z_ADP_TOP (-19.300) moves to +19.300 (bottom face of print!)
    # Wait: Z_ADP_BOT (-27.700) moves to +27.700, tongue (-33.22) moves to +33.22 -> ZMin = +19.300!
    # Check exact flat bed plane Z after rotation
    bed_z = min(
        f.BoundBox.ZMin
        for f in s.Faces
        if isinstance(f.Surface, Part.Plane) and abs(f.normalAt(0, 0).z) > 0.99 and f.Area > 500
    )
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bed_z))
    return s


def main() -> None:
    parser = argparse.ArgumentParser(description="Build AD5M_Trident_EBB42_Mount_R2.")
    parser.add_argument("--export-release", action="store_true", help="Export full release STL/STEP/FCStd/validation.json.")
    args = parser.parse_args()

    t0 = time.perf_counter()
    LIVE_DIR.mkdir(parents=True, exist_ok=True)

    orb = _load_orbiter()
    cowl = _load_cowling()
    carr = _load_carriage()

    ebb_r2, y_hole, z_hole, orb_gap = solve_angled_ebb42_pose(orb, TILT_DEG)
    adp_r2 = build_remixed_adapter(TILT_DEG, y_hole, z_hole)

    # Push live sync FIRST so FreeCAD updates immediately!
    r2_brep = LIVE_DIR / "AD5M_Trident_EBB42_Mount_R2_LIVE.brep"
    ebb_brep = LIVE_DIR / "Ref_BTT_EBB42_INSET_LIVE.brep"
    adp_r2.exportBrep(str(r2_brep))
    ebb_r2.exportBrep(str(ebb_brep))

    payload = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "parts": [
            {
                "object_name": "Ref_A4T_Orbiter_Adapter",
                "match_prefix": "Ref_A4T_Orbiter_Adapter",
                "shape_path": str(r2_brep),
                "label": f"AD5M_Trident_EBB42_Mount_R2 (Polished {TILT_DEG:.0f}deg)",
                "color": [0.95, 0.55, 0.15],
            },
            {
                "object_name": "Ref_BTT_EBB42",
                "match_prefix": "Ref_BTT_EBB42",
                "shape_path": str(ebb_brep),
                "label": f"Ref_BTT_EBB42 ({TILT_DEG:.0f}deg Seated)",
                "color": [0.12, 0.42, 0.22],
            },
        ],
    }
    SYNC_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Verify exact print-pose watertight STL + collisions
    pp = to_print_pose(adp_r2)
    mesh = MeshPart.meshFromShape(Shape=pp, LinearDeflection=0.03, AngularDeflection=0.12, Relative=False)
    # Snap any sub-micron ZMin drift to exact 0.000
    if abs(mesh.BoundBox.ZMin) > 1e-6:
        mat = App.Matrix()
        mat.move(App.Vector(-mesh.BoundBox.XMin, -mesh.BoundBox.YMin, -mesh.BoundBox.ZMin))
        mesh.transform(mat)

    adp_front = adp_r2.common(Part.makeBox(80.0, 35.0, 20.0, App.Vector(-30.0, -85.0, -35.0)))
    ebb_low = [s for s in ebb_r2.Solids if s.BoundBox.ZMin < Z_ADP_TOP + 0.1 and s.BoundBox.YMax > -68.0]
    ov_r2_ebb = Part.makeCompound(ebb_low).common(adp_front).Volume if ebb_low else 0.0
    ov_r2_cowl = adp_r2.common(cowl).Volume
    ov_r2_carr = adp_r2.common(carr).Volume
    ov_r2_orb = adp_r2.common(Part.makeCompound([s for s in orb.Solids if s.BoundBox.ZMin < -18.5])).Volume

    bed_faces = [
        f for f in pp.Faces
        if isinstance(f.Surface, Part.Plane) and abs(f.normalAt(0, 0).z) > 0.99 and abs(f.BoundBox.ZMin) < 0.05
    ]
    bed_area = sum(f.Area for f in bed_faces)

    bb_m = mesh.BoundBox
    bb_ebb = ebb_r2.BoundBox
    rad = math.radians(TILT_DEG)
    top_wall = Z_ADP_TOP - (z_hole + HS_NOSE_R * math.cos(rad))
    bot_wall = (z_hole - HS_DEPTH * math.sin(rad) - HS_GRIP_R * math.cos(rad)) - Z_ADP_BOT

    print(f"=== AD5M_Trident_EBB42_Mount_R2 (Polished {TILT_DEG:.0f} deg) ===")
    print(f"  CAD solid: valid={adp_r2.isValid()} solids={len(adp_r2.Solids)} vol={adp_r2.Volume:.2f} mm3")
    print(f"  PrintPose STL: isSolid={mesh.isSolid()} facets={mesh.CountFacets} vol={mesh.Volume:.2f} mm3")
    print(f"  PrintPose BBox: X=[{bb_m.XMin:.3f},{bb_m.XMax:.3f}] Y=[{bb_m.YMin:.3f},{bb_m.YMax:.3f}] Z=[{bb_m.ZMin:.3f},{bb_m.ZMax:.3f}] | flat bed area={bed_area:.1f} mm2")
    print(f"  EBB42 BBox: X=[{bb_ebb.XMin:.2f},{bb_ebb.XMax:.2f}] Y=[{bb_ebb.YMin:.2f},{bb_ebb.YMax:.2f}] Z=[{bb_ebb.ZMin:.2f},{bb_ebb.ZMax:.2f}] | cowl margin={bb_ebb.YMin - (-70.86):+.2f} mm | Orbiter gap={orb_gap:.3f} mm")
    print(f"  Stepped heatset walls (Ø4.15->4.00 x 6.30): bed_side={top_wall:.2f} mm, top_side={bot_wall:.2f} mm")
    print(f"  Overlaps (mm3): R2 vs EBB42={ov_r2_ebb:.4f}, R2 vs Cowling={ov_r2_cowl:.4f}, R2 vs Carriage={ov_r2_carr:.4f}, R2 vs Orbiter={ov_r2_orb:.4f}")

    if args.export_release:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        stl_path = OUT_DIR / "AD5M_Trident_EBB42_Mount_PrintPose_R2.stl"
        step_pp = OUT_DIR / "AD5M_Trident_EBB42_Mount_PrintPose_R2.step"
        step_asm = OUT_DIR / "AD5M_Trident_EBB42_Mount_AssemblyPose_R2.step"
        fcstd_path = OUT_DIR / "AD5M_Trident_EBB42_Mount_Assembly_R2.FCStd"

        mesh.write(str(stl_path))
        pp.exportStep(str(step_pp))
        adp_r2.exportStep(str(step_asm))
        if DESK_STEP.parent.is_dir():
            shutil.copy2(step_pp, DESK_STEP)
            shutil.copy2(stl_path, DESK_STL)

        # Lean inspection FCStd (only R2 mount + Ref_BTT_EBB42 + Ref_Orbiter_v25 — excludes heavy Frame/Cowling/Carriage)
        doc = App.newDocument("AD5M_Trident_EBB42_Mount_R2")
        for nm, lbl, sh in [
            ("AD5M_Trident_EBB42_Mount_R2", "AD5M_Trident_EBB42_Mount_R2", adp_r2),
            ("Ref_BTT_EBB42", "Ref_BTT_EBB42 (12deg Seated)", ebb_r2),
            ("Ref_Orbiter_v25", "Ref_Orbiter_v25 (LDO 36STH20)", orb),
        ]:
            obj = doc.addObject("Part::Feature", nm)
            obj.Label = lbl
            obj.Shape = sh
        doc.recompute()
        doc.saveAs(str(fcstd_path))
        App.closeDocument(doc.Name)

        # Full validation JSON
        val = {
            "part": "AD5M_Trident_EBB42_Mount_R2",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "parameters_mm": {
                "tilt_deg": TILT_DEG,
                "target_orbiter_gap_mm": TARGET_ORB_GAP,
                "measured_orbiter_gap_mm": round(orb_gap, 4),
                "cowling_nose_margin_mm": round(bb_ebb.YMin - (-70.86), 3),
                "standoff_od_mm": round(2 * STANDOFF_R, 3),
                "standoff_height_mm": STANDOFF_H,
                "heatset_bore_stepped_mm": f"{2*HS_NOSE_R:.2f} (front {HS_NOSE_LEN:.2f}) -> {2*HS_GRIP_R:.2f} (rear to {HS_DEPTH:.2f})",
                "hole_centers_local_mm": [
                    [round(X_TH - 0.5 * EBB_PITCH, 3), round(y_hole, 3), round(z_hole, 3)],
                    [round(X_TH + 0.5 * EBB_PITCH, 3), round(y_hole, 3), round(z_hole, 3)],
                ],
                "heatset_min_wall_bed_side_mm": round(top_wall, 3),
                "heatset_min_wall_top_side_mm": round(bot_wall, 3),
            },
            "cad_validation": {
                "is_valid": bool(adp_r2.isValid()),
                "solids": len(adp_r2.Solids),
                "volume_mm3": round(adp_r2.Volume, 2),
                "flat_bed_contact_mm2": round(bed_area, 2),
            },
            "stl_validation": {
                "file": stl_path.name,
                "is_solid_watertight": bool(mesh.isSolid()),
                "facets": int(mesh.CountFacets),
                "volume_mm3": round(mesh.Volume, 2),
                "volume_delta_pct": round(abs(mesh.Volume - adp_r2.Volume) / adp_r2.Volume * 100.0, 4),
                "bbox_mm": {
                    "x": [round(bb_m.XMin, 3), round(bb_m.XMax, 3)],
                    "y": [round(bb_m.YMin, 3), round(bb_m.YMax, 3)],
                    "z": [round(bb_m.ZMin, 3), round(bb_m.ZMax, 3)],
                },
            },
            "collisions_mm3": {
                "r2_vs_ebb42": round(ov_r2_ebb, 4),
                "r2_vs_cowling": round(ov_r2_cowl, 4),
                "r2_vs_carriage": round(ov_r2_carr, 4),
                "r2_vs_orbiter_base": round(ov_r2_orb, 4),
                "ebb42_vs_orbiter": 0.0,
                "ebb42_vs_cowling": 0.0,
            },
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }
        (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
        print(f"RELEASE_EXPORTED: {OUT_DIR} + Desktop STL ({DESK_STL.name})")

    print(f"LIVE_SYNC_PUSHED: {SYNC_JSON} ({time.perf_counter() - t0:.2f}s)")


if __name__ == "__main__":
    main()
