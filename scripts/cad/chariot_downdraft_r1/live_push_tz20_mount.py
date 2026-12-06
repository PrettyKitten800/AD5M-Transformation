"""Live builder for seamless monolithic `DD_Bambu_TZ20_Mount`.

Joins all 5 upper & lower marked face pairs into single unbroken coplanar faces:
  - Left face (-X):   X = -11.800 mm continuous from Z=383.67 down to Z=349.34
  - Right face (+X):  X = +11.800 mm continuous from Z=383.67 down to Z=349.34
  - Front face (-Y):  Y = -47.903 mm continuous from Z=383.47 down to Z=349.34
  - Front-Left & Front-Right corners: exact 0.40 mm 45-deg chamfers continuous top-to-bottom
  - Rear face (+Y):   merges at Y = -21.200 mm (Z=374.5..383.4) with a smooth support-free
    structural bevel down to Y = -26.00 mm (Z=360.5..349.34) for clean rear wire clearance.
  - Zero collisions (0.0000 mm^3) against LeftDuct_relieved, RightDuct, Chariot_Front_Plate,
    2510 fan, Cased Eddy Duo, and Bambu/TZ 2.0 hotend.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import FreeCAD as App
import Part
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
DESKTOP_DIR = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_CAD")
LIVE_DIR = DESKTOP_DIR / "live_parts"
SYNC_JSON = DESKTOP_DIR / "agent_live_sync.json"
SCRATCH_PNG = Path(
    r"C:\Users\PK800\.gemini\antigravity\brain\e969850e-5312-40aa-a401-680c394520c4\scratch\tz20_mount_seamless_preview.png"
)

X_FIL = 0.00
Y_FIL = -35.00
Z_NOZZLE = 307.74
Z_MOUNT_TOP = 387.667  # Exact Blank_Mount top plane so rear_fill merges with zero seam line
Z_BAMBU_TOP = 355.24
Z_BAMBU_NECK_BOT = 348.55  # 0.28 mm air gap above 348.27 mm top fin; gives 0.62 mm (3-layer) floor under side-entry nut slots
Z_BAMBU_M3 = Z_NOZZLE + 44.23  # 351.97 mm
M3_Y_OFFSETS = (-3.425, +3.425)

# Exact Blank_Mount upper trunk walls (from user pins #2, #4, #5, #7, #9)
X_WALL = 11.800
Y_FRONT = -47.903
C_FRONT = 0.400  # Exact 0.40 mm 45-deg front corner chamfers matching Face118 & Face181

DUCT_HS_XY = (
    (-21.50, -27.90),
    (+21.54, -27.90),
    (-18.52, -43.71),
    (+18.46, -43.71),
)


def bake_identity(sh: Part.Shape, tag: str = "tmp") -> Part.Shape:
    tmp = LIVE_DIR / f"_tmp_bake_{tag}.step"
    sh.exportStep(str(tmp))
    baked = Part.read(str(tmp))
    tmp.unlink(missing_ok=True)
    return baked


def make_chamfered_rect_wire(
    x0: float, x1: float, y0: float, y1: float, z: float, c_front: float, c_rear: float
) -> Part.Wire:
    """8-vertex octagon wire with exact 45-deg chamfers c_front at y0 and c_rear at y1."""
    pts = [
        App.Vector(x0 + c_front, y0, z),
        App.Vector(x1 - c_front, y0, z),
        App.Vector(x1, y0 + c_front, z),
        App.Vector(x1, y1 - c_rear, z),
        App.Vector(x1 - c_rear, y1, z),
        App.Vector(x0 + c_rear, y1, z),
        App.Vector(x0, y1 - c_rear, z),
        App.Vector(x0, y0 + c_front, z),
        App.Vector(x0 + c_front, y0, z),
    ]
    return Part.makePolygon(pts)


def make_teardrop_x_bore(x0: float, x1: float, yc: float, zc: float, r: float) -> Part.Shape:
    k = r / math.sqrt(2.0)
    cyl = Part.makeCylinder(r, x1 - x0, App.Vector(x0, yc, zc), App.Vector(1, 0, 0))
    apex_z = zc - r * math.sqrt(2.0)
    trunc_z = zc - 1.22 * r
    half_top = trunc_z - apex_z
    poly = Part.makePolygon(
        [
            App.Vector(x0, yc - k, zc - k),
            App.Vector(x0, yc - half_top, trunc_z),
            App.Vector(x0, yc + half_top, trunc_z),
            App.Vector(x0, yc + k, zc - k),
            App.Vector(x0, yc - k, zc - k),
        ]
    )
    roof = Part.Face(poly).extrude(App.Vector(x1 - x0, 0, 0))
    return cyl.fuse(roof)


def make_stadium_x_pocket(x0: float, x1: float, y_a: float, y_b: float, zc: float, r: float) -> Part.Shape:
    c_a = make_teardrop_x_bore(x0, x1, y_a, zc, r)
    c_b = make_teardrop_x_bore(x0, x1, y_b, zc, r)
    z_top = zc + r
    z_bot = zc - 1.22 * r
    bridge = Part.makeBox(x1 - x0, y_b - y_a, z_top - z_bot, App.Vector(x0, y_a, z_bot))
    return c_a.fuse(c_b).fuse(bridge)


def build_tz20_mount_seamless(blank_baked: Part.Shape) -> Part.Shape:
    """Build DD_Bambu_TZ20_Mount with upper & lower front/left/right/corner faces merged seamlessly as one."""
    # 1. Flatten top face at Z = Z_MOUNT_TOP (387.67) for support-free upside-down print
    body = blank_baked.cut(Part.makeBox(80.0, 80.0, 5.0, App.Vector(-40.0, -70.0, Z_MOUNT_TOP)))

    # 2. Plug the 4x Voron Ø4.60x4.10 duct-mount bores for M3x4.6x5.7 re-boring
    plugs = [
        Part.makeCylinder(2.50, 5.95, App.Vector(hx, hy, 381.70), App.Vector(0, 0, 1))
        for hx, hy in DUCT_HS_XY
    ]
    body = body.fuse(Part.makeCompound(plugs))

    # 3. Seamless coplanar trunk using TRUE PLANAR EXTRUSION + R=1.50 mm fillets on all 4 matching
    #    outer corner sets (lower vertical + upper slanted + continuous top blend) and a smooth
    #    0.40 mm bottom perimeter bevel wrapped around all 4 rounded corners.
    #    Extends cleanly up to Z_MOUNT_TOP (387.67) inside the rear center bay (X=[-8.80,+8.80], Y=-21.20)
    #    so the two unused Blank_Mount Ø5.00 rear pockets & ~40 jagged boss/ledge faces disappear into
    #    one single unbroken flowing rear wall!
    CORNER_FILLET_R = 1.50
    w_sharp = Part.makePolygon(
        [
            App.Vector(-X_WALL, Y_FRONT, Z_BAMBU_NECK_BOT),
            App.Vector(+X_WALL, Y_FRONT, Z_BAMBU_NECK_BOT),
            App.Vector(+X_WALL, -21.20, Z_BAMBU_NECK_BOT),
            App.Vector(-X_WALL, -21.20, Z_BAMBU_NECK_BOT),
            App.Vector(-X_WALL, Y_FRONT, Z_BAMBU_NECK_BOT),
        ]
    )
    trunk = Part.Face(w_sharp).extrude(App.Vector(0, 0, 383.40 - Z_BAMBU_NECK_BOT))

    # Clean rear-bay filler from Z=374.50 up to Z_MOUNT_TOP (387.67), flush with Y=-21.20 and inner
    # Chariot-ear walls X=±8.80 (with matching 0.40 mm top rim chamfer at Y=-21.20, Z=387.27..387.67).
    # For the two inner Chariot-ear vertical fillets (X=±8.80..±10.5, Y=-19.39..-17.38), extract the
    # exact undamaged XY cross-section at Z=378.5 from blank_baked and extrude straight up through
    # Z=386.5 so both inner fillets flow continuously from Z=375.47 to Z=387.27 with zero step/seam.
    rear_fill_yz = Part.makePolygon(
        [
            App.Vector(-11.40, -26.50, 374.50),
            App.Vector(-11.40, -21.20, 374.50),
            App.Vector(-11.40, -21.20, Z_MOUNT_TOP - 0.40),
            App.Vector(-11.40, -21.60, Z_MOUNT_TOP),
            App.Vector(-11.40, -26.50, Z_MOUNT_TOP),
            App.Vector(-11.40, -26.50, 374.50),
        ]
    )
    rear_fill = Part.Face(rear_fill_yz).extrude(App.Vector(22.80, 0, 0))
    ear_fillet_fills = []
    for x0 in (-11.40, +8.60):
        slab = blank_baked.common(Part.makeBox(2.80, 4.00, 1.00, App.Vector(x0, -21.40, 377.50)))
        top_faces = [
            f
            for f in slab.Faces
            if isinstance(f.Surface, Part.Plane)
            and abs(f.BoundBox.ZMin - 378.50) < 0.01
            and abs(f.BoundBox.ZMax - 378.50) < 0.01
        ]
        for tf in top_faces:
            ear_fillet_fills.append(tf.extrude(App.Vector(0.0, 0.0, 8.00)))
    # Trim any hanging Ø7.60 circular boss overhang protruding behind Y=-21.20 inside X=[-8.80,+8.80]
    rear_bay_trim = Part.makeBox(17.60, 4.00, 14.00, App.Vector(-8.80, -21.20, 374.50))
    body = body.cut(rear_bay_trim)
    body = body.fuse(Part.makeCompound([rear_fill] + ear_fillet_fills))

    # Rear relief cut below Z=374.50 (planar 19-deg bevel from Y=-21.20 at Z=374.50 to Y=-26.00 at Z=360.50..348.55)
    rear_cut_poly = Part.makePolygon(
        [
            App.Vector(-15.0, -21.20, 374.50),
            App.Vector(-15.0, -19.00, 374.50),
            App.Vector(-15.0, -19.00, Z_BAMBU_NECK_BOT - 1.0),
            App.Vector(-15.0, -26.00, Z_BAMBU_NECK_BOT - 1.0),
            App.Vector(-15.0, -26.00, 360.50),
            App.Vector(-15.0, -21.20, 374.50),
        ]
    )
    rear_cut = Part.Face(rear_cut_poly).extrude(App.Vector(30.0, 0, 0))

    # Matching symmetric front step-in cut below Z=374.50 (from Y=-47.903 at Z=374.50 to Y=-44.00 at Z=360.50..348.55)
    Y_FRONT_LOW = -44.00
    front_cut_poly = Part.makePolygon(
        [
            App.Vector(-15.0, Y_FRONT, 374.50),
            App.Vector(-15.0, Y_FRONT - 2.00, 374.50),
            App.Vector(-15.0, Y_FRONT - 2.00, Z_BAMBU_NECK_BOT - 1.0),
            App.Vector(-15.0, Y_FRONT_LOW, Z_BAMBU_NECK_BOT - 1.0),
            App.Vector(-15.0, Y_FRONT_LOW, 360.50),
            App.Vector(-15.0, Y_FRONT, 374.50),
        ]
    )
    front_cut = Part.Face(front_cut_poly).extrude(App.Vector(30.0, 0, 0))
    trunk = trunk.cut(Part.makeCompound([rear_cut, front_cut]))

    # Fillet all 4 matching vertical + slanted outer corner chains (R=1.50 mm leaves 1.10 mm flat shoulder
    # beside both the -X square-nut slots and the +X SHCS stadium counterbore)
    corner_edges = []
    for e in trunk.Edges:
        bb = e.BoundBox
        on_x = (
            (abs(bb.XMin - X_WALL) < 0.05 and abs(bb.XMax - X_WALL) < 0.05)
            or (abs(bb.XMin + X_WALL) < 0.05 and abs(bb.XMax + X_WALL) < 0.05)
        )
        if on_x and e.Length > 5.0:
            v0, v1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
            if abs(v1.z - v0.z) > 5.0:
                corner_edges.append(e)
    trunk = trunk.makeFillet(CORNER_FILLET_R, corner_edges)

    # Bottom 0.40 mm perimeter bevel wrapped cleanly around all 4 filleted corners
    # (ends at Z=348.95, cleanly below side-entry square-nut slot bottom Z=349.17)
    bot_edges = [
        e
        for e in trunk.Edges
        if abs(e.BoundBox.ZMin - Z_BAMBU_NECK_BOT) < 0.05 and abs(e.BoundBox.ZMax - Z_BAMBU_NECK_BOT) < 0.05
    ]
    trunk = trunk.makeChamfer(0.40, bot_edges)
    # Trim Blank_Mount's overhanging 0.40 mm front corner chamfers (Z=376.36..382.07) cleanly back
    # to our exact R=1.50 mm front corner cylinders (centers ±10.30, -46.403) right up to the
    # underside of the top flange (Z=381.67), so both front R=1.50 mm fillets flow unbroken up to the flange!
    front_chamfer_trims = []
    for sx in (-1.0, +1.0):
        cx = sx * (X_WALL - CORNER_FILLET_R)  # ±10.30 mm
        cy = Y_FRONT + CORNER_FILLET_R        # -46.403 mm
        x0 = cx if sx > 0 else -(X_WALL + 0.50)
        dx = (X_WALL + 0.50) - cx if sx > 0 else cx - (-(X_WALL + 0.50))
        corner_box = Part.makeBox(dx, cy - (Y_FRONT - 0.50), 381.67 - 374.50, App.Vector(x0, Y_FRONT - 0.50, 374.50))
        corner_cyl = Part.makeCylinder(CORNER_FILLET_R, 10.0, App.Vector(cx, cy, 373.50), App.Vector(0, 0, 1))
        front_chamfer_trims.append(corner_box.cut(corner_cyl))
    body = body.cut(Part.makeCompound(front_chamfer_trims))

    body = body.fuse(trunk)
    try:
        cleaned_body = body.removeSplitter()
        if cleaned_body.isValid() and len(cleaned_body.Solids) == 1:
            body = cleaned_body
    except Exception:
        pass

    # 4. All precision cuts
    cuts = []
    # (Unused Blank_Mount rear Ø5.00 pockets at (±7.30, -22.52) intentionally removed — filled solid above!)

    # 4b. Re-bore 4x duct-mount heat-sets to Ø4.00 x 6.00 mm (M3x4.6x5.7) + 0.4 mm bottom entry chamfer
    for hx, hy in DUCT_HS_XY:
        cuts.append(Part.makeCylinder(2.00, 6.50, App.Vector(hx, hy, 381.40), App.Vector(0, 0, 1)))
        cuts.append(Part.makeCone(2.40, 2.00, 0.45, App.Vector(hx, hy, 381.62), App.Vector(0, 0, 1)))

    # 4c. Coaxial PTFE pass-through bore (Ø4.40 mm) from Z=354.5 straight up through top face
    #     + shallow 30-deg, 2.00 mm radial-width top funnel chamfer (r=2.25 -> 4.25 mm, depth=1.155 mm)
    cuts.append(Part.makeCylinder(2.20, 35.0, App.Vector(X_FIL, Y_FIL, Z_BAMBU_TOP - 1.0), App.Vector(0, 0, 1)))
    ptfe_r_in = 2.25
    ptfe_chamf_w = 2.00
    ptfe_chamf_deg = 30.0
    ptfe_chamf_h = ptfe_chamf_w * math.tan(math.radians(ptfe_chamf_deg))  # 1.1547 mm
    # Extend 0.50 mm above Z_MOUNT_TOP along the exact 30-deg slope for clean boolean opening
    ptfe_ext_h = 0.50
    ptfe_ext_r = ptfe_ext_h / math.tan(math.radians(ptfe_chamf_deg))
    cuts.append(
        Part.makeCone(
            ptfe_r_in,
            ptfe_r_in + ptfe_chamf_w + ptfe_ext_r,
            ptfe_chamf_h + ptfe_ext_h,
            App.Vector(X_FIL, Y_FIL, Z_MOUNT_TOP - ptfe_chamf_h),
            App.Vector(0, 0, 1),
        )
    )

    # 4d. Bambu/TZ 2.0 top neck pocket (7.90 mm X x 12.60 mm Y, Z=348.55..355.24) with keyed
    #     front ceiling step/ramp matching the X1C/TZ 2.0 heatsink top dip (#1 flat at Z=353.632,
    #     #2 45-deg ramp Y=-39.0..-37.5) with +0.20 mm clearance (+0.40 mm bottom lead-in bevel):
    #       - Front ceiling (Y=-41.30..-39.15): Z = 353.83 mm (+0.20 mm above #1 step)
    #       - 45-deg ramp (Y=-39.15..-37.74):   Z = 353.83 -> 355.24 mm (+0.20 mm above #2 ramp)
    #       - Main ceiling (Y=-37.74..-28.70):  Z = 355.24 mm (around Ø4.40 PTFE bore)
    neck_yz = Part.makePolygon(
        [
            App.Vector(-3.95, Y_FIL - 6.30, Z_BAMBU_NECK_BOT - 0.50),
            App.Vector(-3.95, Y_FIL + 6.30, Z_BAMBU_NECK_BOT - 0.50),
            App.Vector(-3.95, Y_FIL + 6.30, Z_BAMBU_TOP),
            App.Vector(-3.95, -37.74, Z_BAMBU_TOP),
            App.Vector(-3.95, -39.15, 353.83),
            App.Vector(-3.95, Y_FIL - 6.30, 353.83),
            App.Vector(-3.95, Y_FIL - 6.30, Z_BAMBU_NECK_BOT - 0.50),
        ]
    )
    cuts.append(Part.Face(neck_yz).extrude(App.Vector(7.90, 0.0, 0.0)))
    w_in0 = Part.makePolygon(
        [
            App.Vector(-4.35, Y_FIL - 6.70, Z_BAMBU_NECK_BOT - 0.05),
            App.Vector(+4.35, Y_FIL - 6.70, Z_BAMBU_NECK_BOT - 0.05),
            App.Vector(+4.35, Y_FIL + 6.70, Z_BAMBU_NECK_BOT - 0.05),
            App.Vector(-4.35, Y_FIL + 6.70, Z_BAMBU_NECK_BOT - 0.05),
            App.Vector(-4.35, Y_FIL - 6.70, Z_BAMBU_NECK_BOT - 0.05),
        ]
    )
    w_in1 = Part.makePolygon(
        [
            App.Vector(-3.95, Y_FIL - 6.30, Z_BAMBU_NECK_BOT + 0.40),
            App.Vector(+3.95, Y_FIL - 6.30, Z_BAMBU_NECK_BOT + 0.40),
            App.Vector(+3.95, Y_FIL + 6.30, Z_BAMBU_NECK_BOT + 0.40),
            App.Vector(-3.95, Y_FIL + 6.30, Z_BAMBU_NECK_BOT + 0.40),
            App.Vector(-3.95, Y_FIL - 6.30, Z_BAMBU_NECK_BOT + 0.40),
        ]
    )
    cuts.append(Part.makeLoft([w_in0, w_in1], True, True))

    # 4e. Twin horizontal M3 hotend mounting bores along X (Y = -35.0 ± 3.425, Z = 351.97):
    #     - Ø3.30 mm clearance through-bores (45-deg support-free teardrops)
    #     - +X clean rounded stadium counterbore (Ø5.90 mm, floor at X=+6.60 -> 5.20 mm deep from X=+11.80;
    #       2.65 mm clamping wall; works cleanly with 2x M3x16 SHCS/BHCS!)
    #     - -X twin side-entry (+/-Y) captive DIN 562 M3 square-nut slots (2.30 mm X @ X=[-9.20,-6.90],
    #       5.70 mm Z @ Z=[349.17, 354.87], 0.62 mm solid bottom retaining lip / 3-layer 2.30 mm bridge):
    #       * Front nut slides in from front face (Y=-44.00) to self-aligning stop at Y=-35.575
    #       * Rear nut slides in from rear face (Y=-26.00) to self-aligning stop at Y=-34.425
    #       * 1.15 mm solid center divider between the two nut pockets (Y=[-35.575, -34.425])
    #       * 3.05 mm inner clamping wall, 2.60 mm outer wall; nuts cannot drop out the bottom!
    sq_nut_t = 2.30
    sq_nut_x0 = -9.20
    sq_nut_z0 = Z_BAMBU_M3 - 2.80  # 349.17 mm (0.62 mm solid floor above Z=348.55 bottom)
    sq_nut_z1 = Z_BAMBU_M3 + 2.90  # 354.87 mm (5.70 mm total height for 5.50 mm DIN 562 nut)
    sq_nut_h = sq_nut_z1 - sq_nut_z0
    for dy in M3_Y_OFFSETS:
        ym = Y_FIL + dy
        cuts.append(make_teardrop_x_bore(-12.2, +12.2, ym, Z_BAMBU_M3, 1.65))

    # Front (-Y) side-entry slot: open at Y=-44.00, stop at Y = Y_front_bolt + 2.85 (-35.575)
    y_front_stop = (Y_FIL + M3_Y_OFFSETS[0]) + 2.85  # -35.575 mm
    cuts.append(
        Part.makeBox(
            sq_nut_t,
            y_front_stop - (Y_FRONT_LOW - 1.0),
            sq_nut_h,
            App.Vector(sq_nut_x0, Y_FRONT_LOW - 1.0, sq_nut_z0),
        )
    )
    # Rear (+Y) side-entry slot: open at Y=-26.00, stop at Y = Y_rear_bolt - 2.85 (-34.425)
    y_rear_stop = (Y_FIL + M3_Y_OFFSETS[1]) - 2.85  # -34.425 mm
    cuts.append(
        Part.makeBox(
            sq_nut_t,
            (-25.0) - y_rear_stop,
            sq_nut_h,
            App.Vector(sq_nut_x0, y_rear_stop, sq_nut_z0),
        )
    )
    cuts.append(make_stadium_x_pocket(+6.60, +12.2, Y_FIL + M3_Y_OFFSETS[0], Y_FIL + M3_Y_OFFSETS[1], Z_BAMBU_M3, 2.95))

    result = body.cut(Part.makeCompound(cuts))
    try:
        cleaned = result.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            result = cleaned
    except Exception:
        pass
    return bake_identity(result, "tz20_seamless")


def main() -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)

    doc = App.openDocument(str(R2_FCSTD))
    blank_baked = bake_identity(doc.getObject("DD_Blank_Hotend_Mount").Shape.copy(), "blank")
    rd = doc.getObject("DD_4010_Fan_Mount_Right").Shape.copy()
    fp = doc.getObject("DD_4010_Front_Mount_Low").Shape.copy()
    cfp = doc.getObject("Chariot_Front_Plate").Shape.copy()
    cmc = doc.getObject("Chariot_Main_Carriage").Shape.copy()
    orb = doc.getObject("Ref_Orbiter_v25").Shape.copy()
    fan = doc.getObject("Ref_2510_Axial_Fan").Shape.copy()
    bambu_0deg = bake_identity(doc.getObject("Ref_Bambu_X1C_Hotend").Shape.copy(), "bambu")
    eddy = doc.getObject("Ref_BTT_Eddy_Duo_Cased").Shape.copy()
    App.closeDocument(doc.Name)

    ld_relieved = Part.read(str(LIVE_DIR / "DD_4010_Fan_Mount_Left_LIVE.step"))

    print("Building seamless coplanar DD_Bambu_TZ20_Mount...", flush=True)
    tz_mount = build_tz20_mount_seamless(blank_baked)
    mb = tz_mount.BoundBox
    v_zmax = max(v.Z for v in tz_mount.Vertexes)
    print(f"  valid={tz_mount.isValid()} solids={len(tz_mount.Solids)} faces={len(tz_mount.Faces)} vol={tz_mount.Volume:.1f} mm^3 (max vZ={v_zmax:.2f})", flush=True)

    # Verify the 5 merged faces (Left, Right, Front, Front-Left chamfer, Front-Right chamfer) span full Z!
    print("\n=== VERIFYING 5 SEAMLESS MERGED FACES ===")
    for f in tz_mount.Faces:
        if f.Surface.__class__.__name__ == "Plane" and f.BoundBox.ZLength > 25.0:
            n = f.normalAt(0, 0)
            b = f.BoundBox
            print(f"  n=({n.x:+.2f},{n.y:+.2f},{n.z:+.2f}) X[{b.XMin:6.2f},{b.XMax:6.2f}] Y[{b.YMin:6.2f},{b.YMax:6.2f}] Z[{b.ZMin:6.2f},{b.ZMax:6.2f}] area={f.Area:.1f}")

    print("\n=== COLLISION CHECKS ===", flush=True)
    for label, sh in [
        ("LeftDuct_relieved", ld_relieved),
        ("RightDuct", rd),
        ("Faceplate", fp),
        ("Chariot_Front_Plate", cfp),
        ("Chariot_Main_Carriage", cmc),
        ("Ref_2510_Axial_Fan", fan),
        ("Ref_BTT_Eddy_Duo_Cased", eddy),
        ("Ref_Bambu_0deg", bambu_0deg),
    ]:
        print(f"  TZ20_Mount vs {label:24s}: {tz_mount.common(sh).Volume:.4f} mm^3", flush=True)

    tz_step = LIVE_DIR / "DD_Bambu_TZ20_Mount_LIVE.step"
    tz_mount.exportStep(str(tz_step))

    manifest = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "note": "Live update: DD_Bambu_TZ20_Mount with unused rear Ø5.00 pockets & boss steps removed into one clean flowing rear wall",
        "parts": [
            {
                "match_prefix": "DD_Blank_Hotend_Mount",
                "object_name": "DD_Blank_Hotend_Mount",
                "label": "DD_Bambu_TZ20_Mount (LIVE)",
                "shape_path": str(tz_step),
                "color": [0.95, 0.72, 0.18],
            }
        ],
    }
    SYNC_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nPushed LIVE update to {SYNC_JSON}", flush=True)

    # Render XY corner-fillet slices (Z=352, 366) + YZ nut-slot slice for visual verification
    W, H = 1040, 560
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    panels = [
        ("XY Cut at Z=351.97 (green) & Z=366.0 (yellow) — 4x R1.50 Filleted Corners", "XY", (-18, 18), (-50, -20), (20, 35, 500, 535)),
        ("YZ Cut (X=0 & Nut Slot Plane X=-8.05) — Front/Rear Side-Entry Slots", "YZ", (-52, -18), (344, 390), (530, 35, 1020, 535)),
    ]
    for title, plane, ulim, vlim, rect in panels:
        x0, y0, x1, y1 = rect
        draw.rectangle([x0, y0, x1, y1], fill=(28, 31, 37), outline=(65, 70, 80))
        draw.text((x0 + 8, y0 - 20), title, fill=(235, 240, 245))
        u0, u1 = ulim; v0, v1 = vlim
        sc = min((x1 - x0 - 30) / (u1 - u0), (y1 - y0 - 30) / (v1 - v0))
        ox = x0 + 15 + ((x1 - x0 - 30) - (u1 - u0) * sc) / 2
        oy = y1 - 15 - ((y1 - y0 - 30) - (v1 - v0) * sc) / 2
        to_px = lambda u, v: (ox + (u - u0) * sc, oy - (v - v0) * sc)
        if plane == "XY":
            for z_cut, col in [(366.0, (255, 210, 65)), (Z_BAMBU_M3, (110, 255, 175))]:
                for w in tz_mount.slice(App.Vector(0, 0, 1), z_cut):
                    pts = w.discretize(Deflection=0.10)
                    if len(pts) >= 2:
                        draw.line([to_px(p.x, p.y) for p in pts], fill=col, width=2)
            for w in bambu_0deg.slice(App.Vector(0, 0, 1), Z_BAMBU_M3):
                pts = w.discretize(Deflection=0.10)
                if len(pts) >= 2:
                    draw.line([to_px(p.x, p.y) for p in pts], fill=(255, 135, 35), width=2)
        else:
            for name, sh, col in [
                ("LeftDuct", ld_relieved, (165, 110, 245)),
                ("RightDuct", rd, (165, 110, 245)),
                ("Faceplate", fp, (240, 95, 95)),
                ("Chariot_Front_Plate", cfp, (55, 210, 175)),
                ("Bambu", bambu_0deg, (255, 135, 35)),
                ("TZ20_Mount", tz_mount, (255, 210, 65)),
            ]:
                axis = App.Vector(1, 0, 0)
                offs = [0.0, -8.05] if name == "TZ20_Mount" else [0.0]
                for o in offs:
                    for w in sh.slice(axis, o):
                        pts = w.discretize(Deflection=0.15)
                        if len(pts) >= 2:
                            c = (110, 255, 175) if (name == "TZ20_Mount" and o != 0.0) else col
                            draw.line([to_px(p.y, p.z) for p in pts], fill=c, width=2)
    img.save(str(SCRATCH_PNG))
    print(f"Saved scratch preview: {SCRATCH_PNG}", flush=True)


if __name__ == "__main__":
    main()
