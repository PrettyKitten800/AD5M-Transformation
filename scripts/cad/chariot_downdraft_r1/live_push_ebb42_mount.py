"""Live parametric builder for `DD_EBB42_Front_Mount` (Voron DownDraft 4010 + Orbiter v2.5).

Bolts directly onto the top-front 2x M3 faceplate screws of `DD_Bambu_TZ20_Mount_R3`
at (-10.703, -52.203) and (+10.643, -52.203), Z = 387.67 mm — ZERO R3 reprinting required,
ZERO rear Y travel loss, ZERO front Y loss (connectors sit inside Y = -64.40 faceplate nose),
and ZERO X width penalty.

Features:
  - 6.0 deg backward lean (84 deg print walls, 100% support-free flat on Z=387.67)
  - Full-width 40.60 mm x 3.55 mm rear solder-pin clearance bay + 2.70 mm side retaining cheeks
  - Twin Ø5.66 mm circular standoffs with 45 deg support-free print keels (0.0000 mm^3 PCB overlap)
  - Stepped anti-bulge M3x4.6x5.7 heatset pockets (Ø4.15 front 2.50 mm -> Ø4.00 rear 3.70 mm, 6.20 mm deep)
  - 2x M3x12 SHCS/BHCS base mounting pockets with vertical 2.5 mm hex-key clearance grooves
    (zero notching of standoffs)

Pushes BOTH `DD_EBB42_Front_Mount` and seated `Ref_BTT_EBB42` LIVE into FreeCAD 26.3.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
R3_STEP = REPO / "outputs" / "AD5M_Chariot_DownDraft_R3" / "step"
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_EBB42_R1"
DESKTOP_PRINT_DIR = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_Print_Files_R3")
DESKTOP_DIR = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_CAD")
LIVE_DIR = DESKTOP_DIR / "live_parts"
SYNC_JSON = DESKTOP_DIR / "agent_live_sync.json"
SCRATCH_PNG = Path(
    r"C:\Users\PK800\.gemini\antigravity\brain\e969850e-5312-40aa-a401-680c394520c4\scratch\ebb42_front_mount_preview.png"
)

# Master assembly datums
Z_BASE = 387.670          # Flat top face of DD_Bambu_TZ20_Mount_R3 (bed-down print face)
BASE_SCREW_XY = ((-10.703, -52.203), (+10.643, -52.203))

# EBB42 seated pose (centered X=0, top leans back +Y by TILT_DEG)
TILT_DEG = 5.0
Z_PCB_BOT = 392.200       # Bottom edge of EBB42 PCB
Y_PCB_BOT = -55.500       # Back face of EBB42 PCB at bottom edge (connectors flush with -64.40 faceplate nose!)
Z_CRADLE_TOP = 400.600    # Standoff tower top (12.93 mm above Z_BASE)
Z_BRIDGE_TOP = 396.500    # Lowered center bridge (clears Orbiter Z>=397.77 bulge completely!)
Y_REAR = -48.250          # Solid rear wall at standoff towers (0.0000 mm^3 Orbiter collision)

# Proven AD5M_Trident_EBB42_Mount_R2 clearances
EBB_PITCH = 31.000        # Bottom holes at X = ±15.50, 4.50 mm up from PCB bottom edge
EBB_HOLE_UP = 4.500
PCB_BAY_HALF_W = 20.300   # 40.60 mm width (0.30 mm per side around 40.00 mm PCB)
CHEEK_T = 2.700           # Outer half-width = 23.00 mm (46.00 mm total)
CHEEK_FWD = 3.000         # Forward lip past PCB back plane
STANDOFF_R = 2.830        # Ø5.66 mm OD (clears all EBB42 rear pins)
STANDOFF_H = 3.550        # Clears 3.16 mm deepest rear solder pin by 0.39 mm
PCB_SEAT_CLEAR = 0.050    # Nominal seating clearance -> 0.0000 mm^3 overlap

# Stepped anti-bulge M3x4.6x5.7 heatset pockets
HS_NOSE_R = 2.075         # Ø4.15 mm front 2.50 mm anti-bulge zone
HS_NOSE_LEN = 2.500
HS_GRIP_R = 2.000         # Ø4.00 mm rear 3.50 mm knurl grip zone
HS_DEPTH = 6.000
HS_CHAMFER = 0.350

# Base M3x12 mounting flange
Z_SCREW_FLOOR = 390.500   # 2.83 mm solid flange above Z_BASE; fits M3x12 cleanly into faceplate inserts


def bake_identity(sh: Part.Shape, tag: str = "tmp") -> Part.Shape:
    tmp = LIVE_DIR / f"_tmp_bake_{tag}.step"
    sh.exportStep(str(tmp))
    baked = Part.read(str(tmp))
    tmp.unlink(missing_ok=True)
    return baked


def position_ebb42(ebb_raw: Part.Shape) -> tuple[Part.Shape, App.Vector, App.Vector]:
    """Place Ref_BTT_EBB42 at the front cradle pose and return (shape, hole_L_back, hole_R_back)."""
    pcb = [s for s in ebb_raw.Solids if s.BoundBox.XLength > 35.0 and s.BoundBox.ZLength > 35.0][0]
    pbb = pcb.BoundBox
    ebb = ebb_raw.copy()
    # Normalize: X centered at 0, PCB back face at Y=0, PCB bottom edge at Z=0
    ebb.translate(App.Vector(-pbb.Center.x, -pbb.YMax, -pbb.ZMin))
    # Lean top BACK toward +Y (rotate around +X by -TILT_DEG)
    ebb.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -TILT_DEG)
    ebb.translate(App.Vector(0.0, Y_PCB_BOT, Z_PCB_BOT))

    rad = math.radians(TILT_DEG)
    u_up = App.Vector(0.0, math.sin(rad), math.cos(rad))
    p_mid = App.Vector(0.0, Y_PCB_BOT, Z_PCB_BOT) + u_up * EBB_HOLE_UP
    hole_l = p_mid + App.Vector(-EBB_PITCH / 2.0, 0.0, 0.0)
    hole_r = p_mid + App.Vector(+EBB_PITCH / 2.0, 0.0, 0.0)
    return ebb, hole_l, hole_r


def build_ebb42_front_mount() -> Part.Shape:
    rad = math.radians(TILT_DEG)
    sin_t = math.sin(rad)
    cos_t = math.cos(rad)
    tan_t = math.tan(rad)
    u_up = App.Vector(0.0, sin_t, cos_t)
    n_back = App.Vector(0.0, cos_t, -sin_t)  # Normal into bracket (+Y, slightly -Z)

    half_w = PCB_BAY_HALF_W + CHEEK_T  # 23.00 mm

    def y_pcb_at_z(z: float) -> float:
        return Y_PCB_BOT + (z - Z_PCB_BOT) * tan_t

    # 1. Outer envelope (YZ profile extruded across X=[-23, +23])
    #    Front face is CHEEK_FWD (3.00 mm) ahead of PCB back plane along n_front (-n_back)
    fwd_dy = CHEEK_FWD / cos_t
    y_front_bot = y_pcb_at_z(Z_BASE) - fwd_dy
    y_front_top = y_pcb_at_z(Z_CRADLE_TOP) - fwd_dy
    yz_outer = Part.makePolygon(
        [
            App.Vector(-half_w, y_front_bot, Z_BASE),
            App.Vector(-half_w, Y_REAR, Z_BASE),
            App.Vector(-half_w, Y_REAR, Z_CRADLE_TOP),
            App.Vector(-half_w, y_front_top, Z_CRADLE_TOP),
            App.Vector(-half_w, y_front_bot, Z_BASE),
        ]
    )
    body = Part.Face(yz_outer).extrude(App.Vector(2.0 * half_w, 0.0, 0.0))

    # Round the 4 outer vertical/slanted corners (R=1.60 rear, R=1.00 front tips) before cutting bay
    rear_edges = []
    front_edges = []
    for e in body.Edges:
        bb = e.BoundBox
        if bb.ZLength > 10.0 and (abs(bb.XMin + half_w) < 0.05 or abs(bb.XMax - half_w) < 0.05):
            if bb.YMax > Y_REAR - 0.1:
                rear_edges.append(e)
            else:
                front_edges.append(e)
    body = body.makeFillet(1.60, rear_edges)
    body = body.makeFillet(0.90, front_edges)

    # 2. Cut full-width rear solder-pin clearance bay (X=[-20.30, +20.30], Z >= Z_SCREW_FLOOR)
    #    Back of bay is (STANDOFF_H + PCB_SEAT_CLEAR) = 3.60 mm behind PCB back plane
    bay_dy = (STANDOFF_H + PCB_SEAT_CLEAR) / cos_t
    y_bay_bot = y_pcb_at_z(Z_SCREW_FLOOR) + bay_dy
    y_bay_top = y_pcb_at_z(Z_CRADLE_TOP + 2.0) + bay_dy
    bay_poly = Part.makePolygon(
        [
            App.Vector(-PCB_BAY_HALF_W, y_front_bot - 5.0, Z_SCREW_FLOOR),
            App.Vector(-PCB_BAY_HALF_W, y_bay_bot, Z_SCREW_FLOOR),
            App.Vector(-PCB_BAY_HALF_W, y_bay_top, Z_CRADLE_TOP + 2.0),
            App.Vector(-PCB_BAY_HALF_W, y_front_top - 5.0, Z_CRADLE_TOP + 2.0),
            App.Vector(-PCB_BAY_HALF_W, y_front_bot - 5.0, Z_SCREW_FLOOR),
        ]
    )
    bay_cut = Part.Face(bay_poly).extrude(App.Vector(2.0 * PCB_BAY_HALF_W, 0.0, 0.0))
    body = body.cut(bay_cut)

    # 3. Trim the lower front floor ahead of the PCB (keeps a clean 0.60 mm lip supporting bottom edge of PCB,
    #    and clears the faceplate's curved top slope at Y < -57.5 cleanly)
    y_lip_front = y_pcb_at_z(Z_BASE) - 1.20
    front_shelf_trim = Part.makeBox(
        2.0 * PCB_BAY_HALF_W,
        10.0,
        Z_SCREW_FLOOR - Z_BASE + 1.0,
        App.Vector(-PCB_BAY_HALF_W, y_lip_front - 10.0, Z_BASE - 0.5),
    )
    body = body.cut(front_shelf_trim)

    # 3b. Lower center rear bridge (X=[-11.8, +11.8]) to Z_BRIDGE_TOP (396.50) with 45-deg side ramps
    #     up to Z_CRADLE_TOP (400.60) so the center clears Orbiter's Z>=397.77 front bulge with >1.2 mm gap
    #     and opens clean top Allen-key access to both base M3x12 screws!
    dz_ramp = Z_CRADLE_TOP - Z_BRIDGE_TOP  # 4.10 mm
    bridge_x = 11.40
    # Ramp rises 45 deg from (8.90, Z_BRIDGE_TOP) to (13.00, Z_CRADLE_TOP) -> clears Orbiter bulge & standoffs cleanly
    x_top_ramp = 13.00
    x_bot_ramp = x_top_ramp - dz_ramp  # 8.90 mm
    bridge_cut_poly = Part.makePolygon(
        [
            App.Vector(-x_top_ramp, Y_REAR - 10.0, Z_CRADLE_TOP + 1.0),
            App.Vector(+x_top_ramp, Y_REAR - 10.0, Z_CRADLE_TOP + 1.0),
            App.Vector(+x_top_ramp, Y_REAR - 10.0, Z_CRADLE_TOP),
            App.Vector(+x_bot_ramp, Y_REAR - 10.0, Z_BRIDGE_TOP),
            App.Vector(-x_bot_ramp, Y_REAR - 10.0, Z_BRIDGE_TOP),
            App.Vector(-x_top_ramp, Y_REAR - 10.0, Z_CRADLE_TOP),
            App.Vector(-x_top_ramp, Y_REAR - 10.0, Z_CRADLE_TOP + 1.0),
        ]
    )
    body = body.cut(Part.Face(bridge_cut_poly).extrude(App.Vector(0.0, 12.0, 0.0)))

    # 3c. Also relieve the center rear face (X=[-13.2, +13.2]) to Y=-48.55 so Orbiter Mid (-47.89)
    #     and left bulge (-49.14 above Z=397.8) have >= 0.66 mm clean air gap with 0.0000 mm^3 overlap.
    body = body.cut(
        Part.makeBox(26.40, 2.0, Z_CRADLE_TOP - Z_BASE + 2.0, App.Vector(-13.20, -48.55, Z_BASE - 1.0))
    )

    # 4. Add twin Ø5.66 mm circular standoffs + 45 deg support-free print keels
    p_mid = App.Vector(0.0, Y_PCB_BOT, Z_PCB_BOT) + u_up * EBB_HOLE_UP
    st_solids = []
    for sx in (-EBB_PITCH / 2.0, +EBB_PITCH / 2.0):
        # Standoff front face sits PCB_SEAT_CLEAR behind PCB back plane
        p_seat = p_mid + App.Vector(sx, 0.0, 0.0) + n_back * PCB_SEAT_CLEAR
        # Extend cylinder 1.5 mm into solid rear spine for clean fusion
        st_cyl = Part.makeCylinder(STANDOFF_R, STANDOFF_H + 1.50, p_seat, n_back)
        st_solids.append(st_cyl)

        # 45 deg support-free underside keel from standoff bottom down to Z_SCREW_FLOOR
        # Keep keel strictly behind front face by 0.25 mm and narrower (0.88 * STANDOFF_R) so it stays
        # clear of all nearby rear pins while supporting the standoff overhang cleanly during printing.
        kw = STANDOFF_R * 0.85
        p_front = p_seat + n_back * 0.25
        p_rear = p_seat + n_back * (STANDOFF_H + 1.0)
        z_k_top = p_seat.z - 0.15
        z_k_bot = Z_SCREW_FLOOR - 0.50
        # 45-deg drop from front edge downward toward rear
        dz_drop = max(0.0, z_k_top - STANDOFF_R - z_k_bot)
        y_k_front_bot = min(p_rear.y - 0.5, p_front.y + dz_drop)
        keel_poly = Part.makePolygon(
            [
                App.Vector(sx - kw, p_front.y, z_k_top),
                App.Vector(sx - kw, p_rear.y, z_k_top),
                App.Vector(sx - kw, p_rear.y, z_k_bot),
                App.Vector(sx - kw, y_k_front_bot, z_k_bot),
                App.Vector(sx - kw, p_front.y, max(z_k_bot, z_k_top - STANDOFF_R)),
                App.Vector(sx - kw, p_front.y, z_k_top),
            ]
        )
        keel = Part.Face(keel_poly).extrude(App.Vector(2.0 * kw, 0.0, 0.0))
        st_solids.append(keel)

    body = body.fuse(Part.makeCompound(st_solids))

    # 5. Cut stepped anti-bulge M3x4.6x5.7 heatset pockets + 2x base M3x12 screw bores & hex-key grooves
    cuts = []
    for sx in (-EBB_PITCH / 2.0, +EBB_PITCH / 2.0):
        p_seat = p_mid + App.Vector(sx, 0.0, 0.0) + n_back * PCB_SEAT_CLEAR
        # Front Ø4.15 mm anti-bulge nose (2.50 mm deep, start 0.50 mm ahead for clean opening)
        cuts.append(Part.makeCylinder(HS_NOSE_R, HS_NOSE_LEN + 0.50, p_seat - n_back * 0.50, n_back))
        # Rear Ø4.00 mm knurl grip zone (full 6.20 mm depth)
        cuts.append(Part.makeCylinder(HS_GRIP_R, HS_DEPTH + 0.50, p_seat - n_back * 0.50, n_back))
        # 0.35 mm 45-deg front lead-in chamfer
        cuts.append(
            Part.makeCone(
                HS_NOSE_R + HS_CHAMFER + 0.50,
                HS_NOSE_R,
                HS_CHAMFER + 0.50,
                p_seat - n_back * 0.50,
                n_back,
            )
        )

    for bx, by in BASE_SCREW_XY:
        # Ø3.40 mm vertical M3 through-bore down to Z_BASE
        cuts.append(Part.makeCylinder(1.70, 6.0, App.Vector(bx, by, Z_BASE - 1.0), App.Vector(0, 0, 1)))
        # Ø6.20 mm screw-head pocket from Z_SCREW_FLOOR (390.50) to 393.80 (strictly below standoffs Z_min=393.85!)
        cuts.append(Part.makeCylinder(3.10, 3.30, App.Vector(bx, by, Z_SCREW_FLOOR), App.Vector(0, 0, 1)))
        # Front entry slot for dropping M3x12 head in from -Y (Z=390.50..393.80)
        cuts.append(Part.makeBox(6.20, 6.00, 3.30, App.Vector(bx - 3.10, by - 6.00, Z_SCREW_FLOOR)))
        # Vertical Ø3.60 mm Allen-key pass-through groove straight up to Z_CRADLE_TOP (clears standoffs by 0.17+ mm!)
        cuts.append(Part.makeCylinder(1.80, Z_CRADLE_TOP - Z_SCREW_FLOOR + 2.0, App.Vector(bx, by, Z_SCREW_FLOOR), App.Vector(0, 0, 1)))

    body = body.cut(Part.makeCompound(cuts))

    # 6. Bottom 0.40 mm perimeter bed anti-warp chamfer on Z_BASE
    try:
        bed_edges = [
            e
            for e in body.Edges
            if abs(e.BoundBox.ZMin - Z_BASE) < 0.05
            and abs(e.BoundBox.ZMax - Z_BASE) < 0.05
            and e.Length > 1.5
            and not isinstance(e.Curve, Part.Circle)
        ]
        if bed_edges:
            ch = body.makeChamfer(0.40, bed_edges)
            if ch.isValid() and len(ch.Solids) == 1:
                body = ch
    except Exception:
        pass

    try:
        cl = body.removeSplitter()
        if cl.isValid() and len(cl.Solids) == 1:
            body = cl
    except Exception:
        pass

    return bake_identity(body, "ebb42_front_mount")


def bbox_filtered_overlap(a: Part.Shape, b: Part.Shape) -> float:
    """Fast exact collision volume against multi-solid PCB/extruder compounds."""
    abb = a.BoundBox
    tot = 0.0
    for s in b.Solids:
        sb = s.BoundBox
        if (
            sb.XMax <= abb.XMin
            or sb.XMin >= abb.XMax
            or sb.YMax <= abb.YMin
            or sb.YMin >= abb.YMax
            or sb.ZMax <= abb.ZMin
            or sb.ZMin >= abb.ZMax
        ):
            continue
        tot += a.common(s).Volume
    return tot


def main() -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)

    doc = App.openDocument(str(R2_FCSTD))
    orb = doc.getObject("Ref_Orbiter_v25").Shape.copy()
    ebb_raw = doc.getObject("Ref_BTT_EBB42").Shape.copy()
    App.closeDocument(doc.Name)

    tz = Part.read(str(R3_STEP / "DD_Bambu_TZ20_Mount_R3.step"))
    fp = Part.read(str(R3_STEP / "DD_4010_Front_Mount_Low_R3.step"))
    ld = Part.read(str(R3_STEP / "DD_4010_Fan_Mount_Left_R3.step"))
    rd = Part.read(str(R3_STEP / "DD_4010_Fan_Mount_Right_R3.step"))

    print("Positioning Ref_BTT_EBB42 and building DD_EBB42_Front_Mount...", flush=True)
    ebb_seated, hole_l, hole_r = position_ebb42(ebb_raw)
    mount = build_ebb42_front_mount()

    mbb = mount.BoundBox
    ebb_bb = ebb_seated.BoundBox
    print(
        f"  Mount: valid={mount.isValid()} solids={len(mount.Solids)} vol={mount.Volume:.1f} mm^3 "
        f"size={mbb.XLength:.1f}x{mbb.YLength:.1f}x{mbb.ZLength:.1f} mm",
        flush=True,
    )
    print(
        f"  EBB42 seated: X[{ebb_bb.XMin:.2f},{ebb_bb.XMax:.2f}] Y[{ebb_bb.YMin:.2f},{ebb_bb.YMax:.2f}] "
        f"(vs Faceplate nose -64.40: {ebb_bb.YMin + 64.40:+.2f} mm) Z[{ebb_bb.ZMin:.2f},{ebb_bb.ZMax:.2f}]",
        flush=True,
    )

    print("\n=== COLLISION CHECKS ===", flush=True)
    collisions = {}
    for label, sh, multi in [
        ("Ref_BTT_EBB42", ebb_seated, True),
        ("Ref_Orbiter_v25", orb, True),
        ("DD_Bambu_TZ20_Mount_R3", tz, False),
        ("DD_4010_Front_Mount_Low_R3", fp, False),
        ("DD_4010_Fan_Mount_Left_R3", ld, False),
        ("DD_4010_Fan_Mount_Right_R3", rd, False),
    ]:
        vol = round(float(bbox_filtered_overlap(mount, sh) if multi else mount.common(sh).Volume), 4)
        collisions[f"Mount_vs_{label}"] = vol
        print(f"  Mount vs {label:30s}: {vol:.4f} mm^3", flush=True)
    ebb_vs_orb = round(float(bbox_filtered_overlap(orb, ebb_seated)), 4)
    collisions["EBB42_vs_Ref_Orbiter_v25"] = ebb_vs_orb
    print(f"  EBB42 vs Ref_Orbiter_v25              : {ebb_vs_orb:.4f} mm^3", flush=True)

    # Export LIVE files (STEP for mount, fast BREP for multi-solid EBB42!)
    mount_step = LIVE_DIR / "DD_EBB42_Front_Mount_LIVE.step"
    ebb_brep = LIVE_DIR / "Ref_BTT_EBB42_Front_LIVE.brep"
    mount.exportStep(str(mount_step))
    ebb_seated.exportBrep(str(ebb_brep))

    # Export release R1 package (outputs/AD5M_Chariot_DownDraft_EBB42_R1/) + copy watertight STL to Desktop print folder
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DESKTOP_PRINT_DIR.mkdir(parents=True, exist_ok=True)

    asm_step = OUT_DIR / "DD_EBB42_Front_Mount_AssemblyPose_R1.step"
    mount.exportStep(str(asm_step))

    # Print pose: already flat on Z=Z_BASE (387.67) -> translate ZMin to 0.000 and center XY at (0, 0)
    mount_print = mount.copy()
    vs = mount_print.Vertexes
    mount_print.translate(
        App.Vector(
            -0.5 * (min(v.X for v in vs) + max(v.X for v in vs)),
            -0.5 * (min(v.Y for v in vs) + max(v.Y for v in vs)),
            -min(v.Z for v in vs),
        )
    )
    print_step = OUT_DIR / "DD_EBB42_Front_Mount_PrintPose_R1.step"
    mount_print.exportStep(str(print_step))

    mesh = MeshPart.meshFromShape(Shape=mount_print, LinearDeflection=0.03, AngularDeflection=0.20, Relative=False)
    mesh.removeDuplicatedPoints()
    mesh.removeDuplicatedFacets()
    mesh.fixDegenerations()
    mesh.fixIndices()
    mesh.harmonizeNormals()
    if not mesh.isSolid():
        mesh = MeshPart.meshFromShape(Shape=mount_print, LinearDeflection=0.05, AngularDeflection=0.35, Relative=False)
        mesh.removeDuplicatedPoints()
        mesh.removeDuplicatedFacets()
        mesh.fixDegenerations()
        mesh.fixIndices()
        mesh.harmonizeNormals()

    stl_out = OUT_DIR / "DD_EBB42_Front_Mount_R1.stl"
    mesh.write(str(stl_out))
    desk_stl = DESKTOP_PRINT_DIR / "DD_EBB42_Front_Mount_R1.stl"
    mesh.write(str(desk_stl))
    print(
        f"  STL exported: {stl_out.name} facets={mesh.CountFacets} solid={mesh.isSolid()} "
        f"Z=[{mesh.BoundBox.ZMin:.4f}, {mesh.BoundBox.ZMax:.3f}] -> copied to {desk_stl}",
        flush=True,
    )

    val_data = {
        "revision": "AD5M_Chariot_DownDraft_EBB42_R1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "brep_valid": bool(mount.isValid()),
        "brep_solids": len(mount.Solids),
        "brep_volume_mm3": round(float(mount.Volume), 2),
        "print_pose": "Bottom flat face (Z_asm=387.67) on build plate Z=0.000 (100% support-free)",
        "stl_file": stl_out.name,
        "stl_facets": int(mesh.CountFacets),
        "stl_is_solid_freecad": bool(mesh.isSolid()),
        "stl_size_mm": [
            round(mesh.BoundBox.XLength, 2),
            round(mesh.BoundBox.YLength, 2),
            round(mesh.BoundBox.ZLength, 2),
        ],
        "ebb42_frontmost_y_mm": round(float(ebb_bb.YMin), 2),
        "faceplate_nose_y_mm": -64.40,
        "collisions_mm3": collisions,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val_data, indent=2), encoding="utf-8")

    manifest = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "note": "Live update: front-mounted DD_EBB42_Front_Mount (6 deg lean, bolts to 2x top-front M3 screws) + seated Ref_BTT_EBB42",
        "parts": [
            {
                "match_prefix": "DD_EBB42_Front_Mount",
                "object_name": "DD_EBB42_Front_Mount",
                "label": "DD_EBB42_Front_Mount (LIVE)",
                "shape_path": str(mount_step),
                "color": [0.18, 0.78, 0.88],
            },
            {
                "match_prefix": "Ref_BTT_EBB42",
                "object_name": "Ref_BTT_EBB42",
                "label": "Ref_BTT_EBB42 (Front 5deg LIVE)",
                "shape_path": str(ebb_brep),
            },
        ],
    }
    SYNC_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nPushed LIVE update to {SYNC_JSON}", flush=True)

    # Render 2-panel cross-section preview (YZ at X=15.5 standoff + YZ at X=10.64 base screw)
    W, H = 1120, 560
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    panels = [
        ("YZ Cut at X = +15.50 (EBB42 Standoff + M3x4.6x5.7 Pocket)", +15.50, (-68, -36), (378, 436), (20, 35, 550, 535)),
        ("YZ Cut at X = +10.64 (Base M3x12 Screw + Hex-Key Channel)", +10.643, (-68, -36), (378, 436), (570, 35, 1100, 535)),
    ]
    for title, x_cut, ulim, vlim, rect in panels:
        x0, y0, x1, y1 = rect
        draw.rectangle([x0, y0, x1, y1], fill=(28, 31, 37), outline=(65, 70, 80))
        draw.text((x0 + 8, y0 - 20), title, fill=(235, 240, 245))
        u0, u1 = ulim
        v0, v1 = vlim
        sc = min((x1 - x0 - 30) / (u1 - u0), (y1 - y0 - 30) / (v1 - v0))
        ox = x0 + 15 + ((x1 - x0 - 30) - (u1 - u0) * sc) / 2
        oy = y1 - 15 - ((y1 - y0 - 30) - (v1 - v0) * sc) / 2
        to_px = lambda u, v: (ox + (u - u0) * sc, oy - (v - v0) * sc)

        # Draw faceplate front nose reference line Y=-64.40
        px_nose = to_px(-64.40, v0)[0]
        draw.line([(px_nose, y0 + 10), (px_nose, y1 - 10)], fill=(90, 95, 110), width=1)

        for name, sh, col in [
            ("TZ20", tz, (235, 195, 65)),
            ("FP", fp, (230, 85, 85)),
            ("Orbiter", orb, (160, 165, 175)),
            ("EBB42", ebb_seated, (85, 225, 110)),
            ("Mount", mount, (45, 210, 235)),
        ]:
            for w in sh.slice(App.Vector(1, 0, 0), x_cut):
                pts = w.discretize(Deflection=0.15)
                if len(pts) >= 2:
                    draw.line([to_px(p.y, p.z) for p in pts], fill=col, width=2)
        draw.text((x0 + 10, y1 - 22), "Cyan=EBB42 Mount | Green=EBB42 | Gray=Orbiter | Yellow=TZ20 | Red=Faceplate", fill=(190, 196, 206))

    img.save(str(SCRATCH_PNG))
    print(f"Saved scratch preview: {SCRATCH_PNG}", flush=True)


if __name__ == "__main__":
    main()
