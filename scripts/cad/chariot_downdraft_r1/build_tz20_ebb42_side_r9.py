"""Portable parametric builder for `DD_Bambu_TZ20_EBB42_Side_Mount_R9`.

Monolithic single-piece replacement for `DD_Bambu_TZ20_Mount_R8` + external EBB42 bracket on
the AD5M Chariot + Voron DownDraft 4010 toolhead (`Orbiter v2.5 + LDO-36STH20`, `TZ 2.0` hotend
at 0 deg heater-rear, `BTT EBB42 V1.2.1` on CAN).

Purpose (Input Shaper rigidity):
  Because the onboard `ADXL345` accelerometer lives on the `BTT EBB42 V1.2.1`, eliminating all
  intermediate bracket joints and clamping all 4 EBB42 mounting corners directly onto a ribbed
  monolithic box-truss fused into `DD_Bambu_TZ20_Mount` removes PCB/bracket whip modes from
  resonance sweeps.

Key geometry (`R9`):
  - Preserves 100% of `DD_Bambu_TZ20_Mount_R8`: keyed TZ 2.0 neck pocket, 2.00 mm x 30 deg top
    PTFE funnel, 4x M3x4.6x5.7 duct heatsets, twin front/rear captive DIN 562 M3 square-nut slots,
    +X stadium SHCS counterbore, R=1.50 mm filleted trunk corners, and clean rear wall.
  - Upright print orientation (`Z = 348.55 -> Z_stl = 0.000`): horizontal M3 hotend bores and
    stadium counterbore teardrops flipped to +Z for clean upright printing.
  - Right rear PCB ear plugged solid around the unused side square-nut pockets (leaving the
    upper-right Chariot M3 carriage bolt bore at X=+16.20, Z=378.72 100% open).
  - Monolithic right-side (+X) EBB42 V1.2.1 tower (`X=[17.70, 21.70]`, `Y=[-29.00, +9.80]`,
    `Z=[387.67, 428.50]`) seating the EBB42 facing +X (CAN/24V + USB-C at top-rear, HE0/Fans at
    bottom) at `X_PCB_BACK = +25.30 mm`, `Y_CENTER = -9.50 mm`, `Z_PCB_BOT = 389.00 mm`:
      * +3.09 mm clean clearance behind the Orbiter v2.5 tension thumbscrew (`YMax = -32.59 mm`)
      * +1.01 mm clearance to Orbiter right housing (`XMax = 16.69 mm`) and +1.14 mm to LDO motor
      * +2.24 mm vertical clearance above `Chariot_Main_Carriage` (`ZMax = 385.43 mm` for X>=13)
      * 4x proud Ø5.66 mm circular standoffs (3.60 mm tall, +0.44 mm clear of deepest 3.16 mm rear
        solder pin) with 45 deg support-free print keels and stepped anti-bulge `M3x4.6x5.7`
        heatset pockets (`Ø4.15 -> Ø4.00 mm`, 6.20 mm deep, 0.35 mm lead-in chamfer).
      * Triangulated inward `-X` box-truss ribs (`X=[13.70, 17.70]` in `Y >= -12.20`, clearing
        LDO motor `XMax = 12.56 mm` by 1.14 mm): 8.0 mm-deep bottom cantilever beam, 8.0 mm-deep
        rear vertical L-flange, 45 deg-chamfered top L-flange, and 63 deg diagonal stiffening rib.
      * Integrated CAN umbilical zip-tie slots on the rear L-flange (`Z=415, 421`) to isolate
        umbilical cable tug from the EBB42 board during Input Shaper sweeps.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
R3_STEP = REPO / "outputs" / "AD5M_Chariot_DownDraft_R3" / "step"
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R9"

# --- Master TZ20 Mount R8 datums ---
X_FIL = 0.00
Y_FIL = -35.00
Z_NOZZLE = 307.74
Z_MOUNT_TOP = 387.667
Z_BAMBU_TOP = 355.24
Z_BAMBU_NECK_BOT = 348.55
Z_BAMBU_M3 = Z_NOZZLE + 44.23  # 351.97 mm
M3_Y_OFFSETS = (-3.425, +3.425)

X_WALL = 11.800
Y_FRONT = -47.903

DUCT_HS_XY = (
    (-21.50, -27.90),
    (+21.54, -27.90),
    (-18.52, -43.71),
    (+18.46, -43.71),
)

# --- Right-side (+X) monolithic EBB42 V1.2.1 tower datums ---
X_PLATE_IN = 17.700       # Inner face of main 4.0 mm wall (+1.01 mm clear of Orbiter 16.69 mm)
X_PLATE_OUT = 21.700      # Outer face of main 4.0 mm wall (rear-pin bay back plane)
X_RIB_IN = 13.700         # Inner face of rear box-truss ribs (+1.14 mm clear of LDO motor 12.56 mm)
STANDOFF_H = 3.600        # Clears 3.16 mm deepest EBB42 rear solder pin by +0.44 mm
PCB_SEAT_CLEAR = 0.050    # Nominal seating clearance -> 0.0000 mm^3 overlap
X_PCB_BACK = X_PLATE_OUT + STANDOFF_H + PCB_SEAT_CLEAR  # 25.350 mm

Y_EBB_CENTER = -9.500     # PCB Y=[-29.50, +10.50] (+3.09 mm behind Orbiter thumbscrew -32.59)
Z_EBB_BOT = 389.000       # PCB Z=[389.00, 429.00] (below Orbiter inlet 434.48 mm)
EBB_PITCH = 31.000        # 4x holes at Y_CENTER ± 15.50, Z_BOT + 4.50 / + 35.50
EBB_HOLE_LO = 4.500
EBB_HOLE_HI = 35.500

Y_PLATE_MIN = -29.000     # 4.0 mm solid margin ahead of front standoffs (Y=-25.00)
Y_PLATE_MAX = +9.800      # 3.8 mm solid margin behind rear standoffs (Y=+6.00)
Z_PLATE_TOP = 428.500     # 4.0 mm solid margin above top standoffs (Z=424.50)
Y_RIB_FRONT = -12.200     # Strictly behind Orbiter motor flange (Y=-13.64), clears motor X=12.56

STANDOFF_R = 2.830        # Ø5.66 mm OD (0.0000 mm^3 EBB42 rear component overlap)

# Stepped anti-bulge M3x4.6x5.7 heatset pockets
HS_NOSE_R = 2.075         # Ø4.15 mm front 2.50 mm anti-bulge zone
HS_NOSE_LEN = 2.500
HS_GRIP_R = 2.000         # Ø4.00 mm rear 3.70 mm knurl grip zone
HS_DEPTH = 6.200
HS_CHAMFER = 0.350


def bake_identity(sh: Part.Shape, tag: str = "tmp") -> Part.Shape:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT_DIR / f"_tmp_bake_{tag}.step"
    sh.exportStep(str(tmp))
    baked = Part.read(str(tmp))
    tmp.unlink(missing_ok=True)
    return baked


def make_teardrop_x_bore_upright(x0: float, x1: float, yc: float, zc: float, r: float) -> Part.Shape:
    """Horizontal X-axis bore with +Z 45-deg teardrop roof for upright printing."""
    k = r / math.sqrt(2.0)
    cyl = Part.makeCylinder(r, x1 - x0, App.Vector(x0, yc, zc), App.Vector(1, 0, 0))
    apex_z = zc + r * math.sqrt(2.0)
    trunc_z = zc + 1.22 * r
    half_top = apex_z - trunc_z
    poly = Part.makePolygon(
        [
            App.Vector(x0, yc - k, zc + k),
            App.Vector(x0, yc - half_top, trunc_z),
            App.Vector(x0, yc + half_top, trunc_z),
            App.Vector(x0, yc + k, zc + k),
            App.Vector(x0, yc - k, zc + k),
        ]
    )
    roof = Part.Face(poly).extrude(App.Vector(x1 - x0, 0, 0))
    return cyl.fuse(roof)


def make_stadium_x_pocket_upright(x0: float, x1: float, y_a: float, y_b: float, zc: float, r: float) -> Part.Shape:
    c_a = make_teardrop_x_bore_upright(x0, x1, y_a, zc, r)
    c_b = make_teardrop_x_bore_upright(x0, x1, y_b, zc, r)
    z_bot = zc - r
    z_top = zc + 1.22 * r
    bridge = Part.makeBox(x1 - x0, y_b - y_a, z_top - z_bot, App.Vector(x0, y_a, z_bot))
    return c_a.fuse(c_b).fuse(bridge)


def position_ebb42_right_side(ebb_raw: Part.Shape) -> tuple[Part.Shape, list[tuple[float, float]]]:
    """Place Ref_BTT_EBB42 on the +X side facing +X (CAN/USB top-rear, HE0 bottom)."""
    pcb = [s for s in ebb_raw.Solids if s.BoundBox.XLength > 35.0 and s.BoundBox.ZLength > 35.0][0]
    pbb = pcb.BoundBox
    ebb = ebb_raw.copy()
    ebb.translate(App.Vector(-pbb.Center.x, -pbb.YMax, -pbb.ZMin))
    ebb.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90.0)
    ebb.translate(App.Vector(X_PCB_BACK, Y_EBB_CENTER, Z_EBB_BOT))
    holes_yz = [
        (Y_EBB_CENTER - EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_LO),
        (Y_EBB_CENTER + EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_LO),
        (Y_EBB_CENTER - EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_HI),
        (Y_EBB_CENTER + EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_HI),
    ]
    return ebb, holes_yz


def build_r9_monolithic(blank_baked: Part.Shape) -> tuple[Part.Shape, list[tuple[float, float]]]:
    """Build monolithic DD_Bambu_TZ20_EBB42_Side_Mount_R9."""
    # =========================================================================
    # PART A: Exact DD_Bambu_TZ20_Mount_R8 base (with upright +Z teardrops)
    # =========================================================================
    body = blank_baked.cut(Part.makeBox(80.0, 80.0, 5.0, App.Vector(-40.0, -70.0, Z_MOUNT_TOP)))

    # Plug the 4x Voron duct-mount bores for M3x4.6x5.7 re-boring
    plugs = [
        Part.makeCylinder(2.50, 5.95, App.Vector(hx, hy, 381.70), App.Vector(0, 0, 1))
        for hx, hy in DUCT_HS_XY
    ]
    body = body.fuse(Part.makeCompound(plugs))

    # Seamless coplanar trunk with R=1.50 mm filleted corners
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
    rear_bay_trim = Part.makeBox(17.60, 4.00, 14.00, App.Vector(-8.80, -21.20, 374.50))
    body = body.cut(rear_bay_trim)
    body = body.fuse(Part.makeCompound([rear_fill] + ear_fillet_fills))

    # Rear & front relief cuts below Z=374.50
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

    bot_edges = [
        e
        for e in trunk.Edges
        if abs(e.BoundBox.ZMin - Z_BAMBU_NECK_BOT) < 0.05 and abs(e.BoundBox.ZMax - Z_BAMBU_NECK_BOT) < 0.05
    ]
    trunk = trunk.makeChamfer(0.40, bot_edges)

    front_chamfer_trims = []
    for sx in (-1.0, +1.0):
        cx = sx * (X_WALL - CORNER_FILLET_R)
        cy = Y_FRONT + CORNER_FILLET_R
        x0 = cx if sx > 0 else -(X_WALL + 0.50)
        dx = (X_WALL + 0.50) - cx if sx > 0 else cx - (-(X_WALL + 0.50))
        corner_box = Part.makeBox(dx, cy - (Y_FRONT - 0.50), 381.67 - 374.50, App.Vector(x0, Y_FRONT - 0.50, 374.50))
        corner_cyl = Part.makeCylinder(CORNER_FILLET_R, 10.0, App.Vector(cx, cy, 373.50), App.Vector(0, 0, 1))
        front_chamfer_trims.append(corner_box.cut(corner_cyl))
    body = body.cut(Part.makeCompound(front_chamfer_trims))

    body = body.fuse(trunk)

    # =========================================================================
    # PART B: Monolithic Right-Side (+X) Rigid EBB42 V1.2.1 Box-Truss Tower
    # =========================================================================
    tower_parts = []

    # B1. Plug unused right-rear PCB square-nut pockets solid (strictly X >= 18.80 so upper-right
    #     Chariot M3 carriage bolt bore at X=+16.20, Z=378.72 + its Ø6.2 head corridor stay 100% open!)
    #     Outer right ear face is at X=23.27, Y=[-20.0, -12.6], Z=[374.5, 387.67].
    ear_plug = Part.makeBox(
        23.25 - 19.30,
        (-12.62) - (-20.20),
        Z_MOUNT_TOP - 374.60,
        App.Vector(19.30, -20.20, 374.60),
    )
    tower_parts.append(ear_plug)

    # B2. Main 4.00 mm vertical YZ backplate (X=[17.70, 21.70], Y=[-29.00, +9.80], Z=[387.67, 428.50])
    #     Extend 1.50 mm downward into TZ20_Mount right wing/ear for Y=[-29.00, -12.60] for clean fusion;
    #     keep Y > -12.60 strictly at Z >= Z_MOUNT_TOP (387.667), +2.24 mm above Chariot_Main_Carriage (385.43).
    plate_yz = Part.makePolygon(
        [
            App.Vector(X_PLATE_IN, Y_PLATE_MIN, Z_MOUNT_TOP - 1.50),
            App.Vector(X_PLATE_IN, -12.62, Z_MOUNT_TOP - 1.50),
            App.Vector(X_PLATE_IN, -12.62, Z_MOUNT_TOP),
            App.Vector(X_PLATE_IN, Y_PLATE_MAX, Z_MOUNT_TOP),
            App.Vector(X_PLATE_IN, Y_PLATE_MAX, Z_PLATE_TOP),
            App.Vector(X_PLATE_IN, Y_PLATE_MIN, Z_PLATE_TOP),
            App.Vector(X_PLATE_IN, Y_PLATE_MIN, Z_MOUNT_TOP - 1.50),
        ]
    )
    main_plate = Part.Face(plate_yz).extrude(App.Vector(X_PLATE_OUT - X_PLATE_IN, 0.0, 0.0))

    # Round top-front and top-rear corners of main plate (R=2.00 mm)
    top_corner_edges = []
    for e in main_plate.Edges:
        bb = e.BoundBox
        if bb.XLength > 3.5 and abs(bb.ZMax - Z_PLATE_TOP) < 0.05 and abs(bb.ZMin - Z_PLATE_TOP) < 0.05:
            if abs(bb.YMin - Y_PLATE_MIN) < 0.05 or abs(bb.YMax - Y_PLATE_MAX) < 0.05:
                top_corner_edges.append(e)
    if top_corner_edges:
        main_plate = main_plate.makeFillet(2.00, top_corner_edges)
    tower_parts.append(main_plate)

    # B3. Root lateral gusset on +X side below EBB42 bottom edge (Z=[386.2, 388.7], Y=[-29.0, -12.6])
    #     Blends the 4.0 mm wall smoothly into the X=25.0 right wing of TZ20_Mount below PCB Z=389.0!
    root_gusset_xz = Part.makePolygon(
        [
            App.Vector(X_PLATE_OUT - 0.50, Y_PLATE_MIN, Z_MOUNT_TOP - 1.50),
            App.Vector(23.25, Y_PLATE_MIN, Z_MOUNT_TOP - 1.50),
            App.Vector(23.25, Y_PLATE_MIN, Z_MOUNT_TOP),
            App.Vector(X_PLATE_OUT, Y_PLATE_MIN, Z_MOUNT_TOP + 1.20),
            App.Vector(X_PLATE_OUT - 0.50, Y_PLATE_MIN, Z_MOUNT_TOP + 1.20),
            App.Vector(X_PLATE_OUT - 0.50, Y_PLATE_MIN, Z_MOUNT_TOP - 1.50),
        ]
    )
    tower_parts.append(Part.Face(root_gusset_xz).extrude(App.Vector(0.0, (-12.62) - Y_PLATE_MIN, 0.0)))

    # B4. Triangulated Inward (-X) Box-Truss Ribs (X=[13.70, 18.20], Y >= Y_RIB_FRONT = -12.20)
    #     Clears Orbiter motor flange (Y <= -13.64) by 1.44 mm and motor cylinder (X <= 12.56) by 1.14 mm!
    rib_x_len = (X_PLATE_IN + 0.50) - X_RIB_IN  # 4.50 mm (0.50 mm overlap into main plate)

    # B4a. Bottom cantilever box-beam (Y=[-12.20, +9.80], Z=[387.67, 392.40])
    #      Tapered cleanly into the top of the right rear ear at Y=-12.62 via a 45-deg front fillet
    #      (only for X=[13.70, 17.70] from Y=-13.80 to -12.20 at Z=387.67..389.30 — stays >0.15 mm behind motor flange!)
    bot_beam_yz = Part.makePolygon(
        [
            App.Vector(X_RIB_IN, -13.00, Z_MOUNT_TOP - 1.20),
            App.Vector(X_RIB_IN, -12.62, Z_MOUNT_TOP - 1.20),
            App.Vector(X_RIB_IN, -12.62, Z_MOUNT_TOP),
            App.Vector(X_RIB_IN, Y_PLATE_MAX, Z_MOUNT_TOP),
            App.Vector(X_RIB_IN, Y_PLATE_MAX, 392.40),
            App.Vector(X_RIB_IN, Y_RIB_FRONT, 392.40),
            App.Vector(X_RIB_IN, -13.00, Z_MOUNT_TOP + 0.60),
            App.Vector(X_RIB_IN, -13.00, Z_MOUNT_TOP - 1.20),
        ]
    )
    tower_parts.append(Part.Face(bot_beam_yz).extrude(App.Vector(rib_x_len, 0.0, 0.0)))

    # B4b. Rear vertical L-flange (Y=[+5.40, +9.80], Z=[387.67, 428.50], X=[13.70, 18.20])
    #      Turns the rear edge into an 8.00 mm deep structural L-beam directly behind the rear standoffs!
    rear_flange_yz = Part.makePolygon(
        [
            App.Vector(X_RIB_IN, 5.40, Z_MOUNT_TOP),
            App.Vector(X_RIB_IN, Y_PLATE_MAX, Z_MOUNT_TOP),
            App.Vector(X_RIB_IN, Y_PLATE_MAX, Z_PLATE_TOP - 2.00),
            App.Vector(X_RIB_IN, Y_PLATE_MAX - 2.00, Z_PLATE_TOP),
            App.Vector(X_RIB_IN, 5.40, Z_PLATE_TOP),
            App.Vector(X_RIB_IN, 5.40, Z_MOUNT_TOP),
        ]
    )
    tower_parts.append(Part.Face(rear_flange_yz).extrude(App.Vector(rib_x_len, 0.0, 0.0)))

    # B4c. Diagonal 63-deg stiffening truss rib from bottom ear root (Y=-12.20, Z=390.0)
    #      up-and-back to rear-top standoff (Y=+6.00, Z=424.5) — 100% support-free upright!
    #      Width = 4.00 mm normal to diagonal, thickness X=[13.70, 18.20].
    dy_d = 6.00 - Y_RIB_FRONT   # 18.20 mm
    dz_d = 424.50 - 390.00      # 34.50 mm
    L_d = math.hypot(dy_d, dz_d)
    ny_d = -dz_d / L_d * 2.10
    nz_d = +dy_d / L_d * 2.10
    diag_poly = Part.makePolygon(
        [
            App.Vector(X_RIB_IN, Y_RIB_FRONT - ny_d, 390.00 - nz_d),
            App.Vector(X_RIB_IN, Y_RIB_FRONT + ny_d, 390.00 + nz_d),
            App.Vector(X_RIB_IN, 6.00 + ny_d, 424.50 + nz_d),
            App.Vector(X_RIB_IN, 6.00 - ny_d, 424.50 - nz_d),
            App.Vector(X_RIB_IN, Y_RIB_FRONT - ny_d, 390.00 - nz_d),
        ]
    )
    diag_rib = Part.Face(diag_poly).extrude(App.Vector(rib_x_len, 0.0, 0.0))
    # Clip diagonal rib cleanly inside the plate bounds Y=[Y_RIB_FRONT, Y_PLATE_MAX], Z=[Z_MOUNT_TOP, Z_PLATE_TOP]
    rib_clip = Part.makeBox(
        rib_x_len + 1.0,
        Y_PLATE_MAX - Y_RIB_FRONT,
        Z_PLATE_TOP - Z_MOUNT_TOP,
        App.Vector(X_RIB_IN - 0.5, Y_RIB_FRONT, Z_MOUNT_TOP),
    )
    tower_parts.append(diag_rib.common(rib_clip))

    # B4d. Top horizontal L-flange (Y=[Y_RIB_FRONT, Y_PLATE_MAX], Z=[424.50, 428.50])
    #      with a 45-deg support-free underside chamfer from X=17.70 (Z=420.50) to X=13.70 (Z=424.50)!
    top_flange_xz = Part.makePolygon(
        [
            App.Vector(X_PLATE_IN + 0.50, Y_RIB_FRONT, 420.50),
            App.Vector(X_PLATE_IN + 0.50, Y_RIB_FRONT, Z_PLATE_TOP),
            App.Vector(X_RIB_IN, Y_RIB_FRONT, Z_PLATE_TOP),
            App.Vector(X_RIB_IN, Y_RIB_FRONT, 424.50),
            App.Vector(X_PLATE_IN, Y_RIB_FRONT, 420.50),
            App.Vector(X_PLATE_IN + 0.50, Y_RIB_FRONT, 420.50),
        ]
    )
    top_flange = Part.Face(top_flange_xz).extrude(App.Vector(0.0, (Y_PLATE_MAX - 2.00) - Y_RIB_FRONT, 0.0))
    tower_parts.append(top_flange)

    # B4e. Front-vertical mini-gusset on -X face at Y=[-29.0, -25.0], Z=[387.67, 428.50]?
    #      Orbiter is at X=16.69 there, so keep X >= 17.70 cleanly; instead add a smooth 1.2 mm
    #      45-deg bottom fillet along the inner base Y=[-29.0, -13.0] where Orbiter housing clears
    #      at Z=[387.67, 388.8] -> wait, Orbiter sits right on Z=387.67, so keep X=17.70 crisp!

    # B5. 4x Proud Ø5.66 mm Circular Standoffs + 45 deg Support-Free Print Keels (facing +X)
    holes_yz = [
        (Y_EBB_CENTER - EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_LO),
        (Y_EBB_CENTER + EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_LO),
        (Y_EBB_CENTER - EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_HI),
        (Y_EBB_CENTER + EBB_PITCH / 2.0, Z_EBB_BOT + EBB_HOLE_HI),
    ]
    x_seat = X_PCB_BACK - PCB_SEAT_CLEAR  # 25.300 mm
    for sy, sz in holes_yz:
        # Standoff cylinder from X_PLATE_OUT - 1.50 to x_seat
        st_cyl = Part.makeCylinder(
            STANDOFF_R,
            (x_seat) - (X_PLATE_OUT - 1.50),
            App.Vector(X_PLATE_OUT - 1.50, sy, sz),
            App.Vector(1, 0, 0),
        )
        tower_parts.append(st_cyl)

        # 45-deg support-free print keel underneath each standoff (for upright printing!)
        # Keep keel stepped back 0.30 mm from x_seat and width 0.82 * STANDOFF_R so it stays
        # 100% clear of all EBB42 rear pins while supporting the horizontal cylinder cleanly.
        kw = STANDOFF_R * 0.82
        x_k_front = x_seat - 0.30
        x_k_back = X_PLATE_OUT - 1.00
        dx_k = x_k_front - X_PLATE_OUT  # 3.30 mm overhang
        z_k_top = sz - 0.20
        z_k_bot = max(Z_MOUNT_TOP, sz - STANDOFF_R - dx_k)
        keel_xz = Part.makePolygon(
            [
                App.Vector(x_k_back, sy - kw, z_k_top),
                App.Vector(x_k_front, sy - kw, z_k_top),
                App.Vector(x_k_front, sy - kw, sz - STANDOFF_R + 0.15),
                App.Vector(X_PLATE_OUT, sy - kw, z_k_bot),
                App.Vector(x_k_back, sy - kw, z_k_bot),
                App.Vector(x_k_back, sy - kw, z_k_top),
            ]
        )
        tower_parts.append(Part.Face(keel_xz).extrude(App.Vector(0.0, 2.0 * kw, 0.0)))

    body = body.fuse(Part.makeCompound(tower_parts))
    try:
        cleaned_body = body.removeSplitter()
        if cleaned_body.isValid() and len(cleaned_body.Solids) == 1:
            body = cleaned_body
    except Exception:
        pass

    # =========================================================================
    # PART C: All Precision Cuts (R8 bores + 4x EBB42 stepped heatset pockets + zip-tie slots)
    # =========================================================================
    cuts = []

    # C1. Re-bore 4x duct-mount heatsets to Ø4.00 x 6.00 mm (M3x4.6x5.7) + 0.4 mm bottom entry chamfer
    #     Stop right at Z=387.45 (0.22 mm below top deck) on the +X rear bore so it stays cleanly blind
    #     underneath the monolithic EBB42 tower root!
    for hx, hy in DUCT_HS_XY:
        z_top_bore = 387.45 if (hx > 15.0 and hy > -35.0) else 387.90
        cuts.append(Part.makeCylinder(2.00, z_top_bore - 381.40, App.Vector(hx, hy, 381.40), App.Vector(0, 0, 1)))
        cuts.append(Part.makeCone(2.40, 2.00, 0.45, App.Vector(hx, hy, 381.62), App.Vector(0, 0, 1)))

    # C2. Coaxial PTFE pass-through bore (Ø4.40 mm) + 2.00 mm x 30 deg shallow top funnel chamfer
    cuts.append(Part.makeCylinder(2.20, 35.0, App.Vector(X_FIL, Y_FIL, Z_BAMBU_TOP - 1.0), App.Vector(0, 0, 1)))
    ptfe_r_in = 2.25
    ptfe_chamf_w = 2.00
    ptfe_chamf_deg = 30.0
    ptfe_chamf_h = ptfe_chamf_w * math.tan(math.radians(ptfe_chamf_deg))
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

    # C3. Bambu/TZ 2.0 keyed top neck pocket (+0.40 mm bottom lead-in bevel)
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

    # C4. Twin horizontal M3 hotend mounting bores (UPRIGHT +Z teardrops!) + side-entry DIN 562 square-nut slots
    sq_nut_t = 2.30
    sq_nut_x0 = -9.20
    sq_nut_z0 = Z_BAMBU_M3 - 2.80
    sq_nut_z1 = Z_BAMBU_M3 + 2.90
    sq_nut_h = sq_nut_z1 - sq_nut_z0
    for dy in M3_Y_OFFSETS:
        ym = Y_FIL + dy
        cuts.append(make_teardrop_x_bore_upright(-12.2, +12.2, ym, Z_BAMBU_M3, 1.65))

    y_front_stop = (Y_FIL + M3_Y_OFFSETS[0]) + 2.85
    cuts.append(
        Part.makeBox(
            sq_nut_t,
            y_front_stop - (Y_FRONT_LOW - 1.0),
            sq_nut_h,
            App.Vector(sq_nut_x0, Y_FRONT_LOW - 1.0, sq_nut_z0),
        )
    )
    y_rear_stop = (Y_FIL + M3_Y_OFFSETS[1]) - 2.85
    cuts.append(
        Part.makeBox(
            sq_nut_t,
            (-25.0) - y_rear_stop,
            sq_nut_h,
            App.Vector(sq_nut_x0, y_rear_stop, sq_nut_z0),
        )
    )
    cuts.append(make_stadium_x_pocket_upright(+6.60, +12.2, Y_FIL + M3_Y_OFFSETS[0], Y_FIL + M3_Y_OFFSETS[1], Z_BAMBU_M3, 2.95))

    # C5. 4x Stepped Anti-Bulge M3x4.6x5.7 Heatset Pockets in the 4 EBB42 Standoffs (facing +X, drilled -X)
    n_in = App.Vector(-1.0, 0.0, 0.0)
    for sy, sz in holes_yz:
        p_seat = App.Vector(x_seat, sy, sz)
        # Front Ø4.15 mm anti-bulge nose (2.50 mm deep)
        cuts.append(Part.makeCylinder(HS_NOSE_R, HS_NOSE_LEN + 0.50, p_seat - n_in * 0.50, n_in))
        # Rear Ø4.00 mm knurl grip zone (full 6.20 mm depth -> leaves 1.40 mm closed wall at X=17.70!)
        cuts.append(Part.makeCylinder(HS_GRIP_R, HS_DEPTH + 0.50, p_seat - n_in * 0.50, n_in))
        # 0.35 mm 45-deg front lead-in chamfer
        cuts.append(
            Part.makeCone(
                HS_NOSE_R + HS_CHAMFER + 0.50,
                HS_NOSE_R,
                HS_CHAMFER + 0.50,
                p_seat - n_in * 0.50,
                n_in,
            )
        )

    # C6. Integrated CAN umbilical zip-tie strain-relief slots through rear L-flange (X=[13.7..17.7], Y=5.4..9.8)
    #     Placed at Z=408.0 and Z=415.0 (well clear of both rear standoffs at Z=393.5 & Z=424.5!)
    #     Passes cleanly through the rear flange along Y so a 2.5 mm zip tie loops right around the umbilical.
    for z_zip in (407.5, 415.5):
        cuts.append(
            Part.makeBox(
                2.20,
                6.00,
                4.20,
                App.Vector(X_RIB_IN + 1.00, 4.80, z_zip - 2.10),
            )
        )

    result = body.cut(Part.makeCompound(cuts))
    try:
        cleaned = result.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            result = cleaned
    except Exception:
        pass
    return bake_identity(result, "r9_monolithic"), holes_yz


def bbox_filtered_overlap(a: Part.Shape, b: Part.Shape) -> float:
    """Fast exact collision volume against single or multi-solid shapes.

    Clips `a` to the overlapping bounding box of `b` first so boolean checks against
    high-solid-count PCB/extruder references only touch the local interface region.
    """
    ab = a.BoundBox
    bb = b.BoundBox
    if (
        bb.XMax <= ab.XMin
        or bb.XMin >= ab.XMax
        or bb.YMax <= ab.YMin
        or bb.YMin >= ab.YMax
        or bb.ZMax <= ab.ZMin
        or bb.ZMin >= ab.ZMax
    ):
        return 0.0
    if len(b.Solids) > 20:
        x0, x1 = max(ab.XMin, bb.XMin) - 0.1, min(ab.XMax, bb.XMax) + 0.1
        y0, y1 = max(ab.YMin, bb.YMin) - 0.1, min(ab.YMax, bb.YMax) + 0.1
        z0, z1 = max(ab.ZMin, bb.ZMin) - 0.1, min(ab.ZMax, bb.ZMax) + 0.1
        clip = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))
        a_local = a.common(clip)
        if a_local.Volume < 1e-6:
            return 0.0
        a_solids = a_local.Solids
    else:
        a_solids = [a]

    tot = 0.0
    for sa in a_solids:
        sab = sa.BoundBox
        for sb in b.Solids:
            sbb = sb.BoundBox
            if (
                sbb.XMax <= sab.XMin
                or sbb.XMin >= sab.XMax
                or sbb.YMax <= sab.YMin
                or sbb.YMin >= sab.YMax
                or sbb.ZMax <= sab.ZMin
                or sbb.ZMin >= sab.ZMax
            ):
                continue
            tot += sa.common(sb).Volume
    return tot


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    doc = App.openDocument(str(R2_FCSTD))
    blank_baked = bake_identity(doc.getObject("DD_Blank_Hotend_Mount").Shape.copy(), "blank")
    cfp = doc.getObject("Chariot_Front_Plate").Shape.copy()
    cmc = doc.getObject("Chariot_Main_Carriage").Shape.copy()
    crc = doc.getObject("Chariot_Rail_Clamp_04i").Shape.copy()
    orb = doc.getObject("Ref_Orbiter_v25").Shape.copy()
    fan2510 = doc.getObject("Ref_2510_Axial_Fan").Shape.copy()
    fan4010_r = doc.getObject("Ref_Right_4010_Blower").Shape.copy()
    bambu_0deg = bake_identity(doc.getObject("Ref_Bambu_X1C_Hotend").Shape.copy(), "bambu")
    eddy = doc.getObject("Ref_BTT_Eddy_Duo_Cased").Shape.copy()
    ebb_raw = doc.getObject("Ref_BTT_EBB42").Shape.copy()
    App.closeDocument(doc.Name)

    ld_r3 = Part.read(str(R3_STEP / "DD_4010_Fan_Mount_Left_R3.step"))
    rd_r3 = Part.read(str(R3_STEP / "DD_4010_Fan_Mount_Right_R3.step"))
    fp_r3 = Part.read(str(R3_STEP / "DD_4010_Front_Mount_Low_R3.step"))

    print("Building monolithic DD_Bambu_TZ20_EBB42_Side_Mount_R9...", flush=True)
    mount, holes_yz = build_r9_monolithic(blank_baked)
    ebb_seated, _ = position_ebb42_right_side(ebb_raw)

    mbb = mount.BoundBox
    ebb_bb = ebb_seated.BoundBox
    print(
        f"  Mount: valid={mount.isValid()} solids={len(mount.Solids)} vol={mount.Volume:.2f} mm^3 "
        f"size={mbb.XLength:.2f}x{mbb.YLength:.2f}x{mbb.ZLength:.2f} mm",
        flush=True,
    )
    print(
        f"  EBB42 seated: X[{ebb_bb.XMin:.2f},{ebb_bb.XMax:.2f}] Y[{ebb_bb.YMin:.2f},{ebb_bb.YMax:.2f}] "
        f"Z[{ebb_bb.ZMin:.2f},{ebb_bb.ZMax:.2f}]",
        flush=True,
    )
    print(
        f"  4x EBB42 standoffs (X_seat={X_PCB_BACK - PCB_SEAT_CLEAR:.2f}): "
        + ", ".join(f"(Y={y:.1f}, Z={z:.1f})" for y, z in holes_yz),
        flush=True,
    )

    print("\n=== COLLISION CHECKS ===", flush=True)
    collisions = {}
    for label, sh in [
        ("Ref_BTT_EBB42", ebb_seated),
        ("Ref_Orbiter_v25", orb),
        ("DD_4010_Fan_Mount_Left_R3", ld_r3),
        ("DD_4010_Fan_Mount_Right_R3", rd_r3),
        ("DD_4010_Front_Mount_Low_R3", fp_r3),
        ("Chariot_Main_Carriage", cmc),
        ("Chariot_Front_Plate", cfp),
        ("Chariot_Rail_Clamp_04i", crc),
        ("Ref_2510_Axial_Fan", fan2510),
        ("Ref_Right_4010_Blower", fan4010_r),
        ("Ref_BTT_Eddy_Duo_Cased", eddy),
        ("Ref_Bambu_0deg", bambu_0deg),
    ]:
        vol = round(float(bbox_filtered_overlap(mount, sh)), 4)
        collisions[f"R9_vs_{label}"] = vol
        print(f"  R9 vs {label:28s}: {vol:.4f} mm^3", flush=True)

    for label, sh in [
        ("Ref_Orbiter_v25", orb),
        ("Chariot_Main_Carriage", cmc),
        ("Chariot_Rail_Clamp_04i", crc),
        ("DD_4010_Fan_Mount_Right_R3", rd_r3),
    ]:
        # Fast multi-to-multi check using EBB42 bbox vs target solids
        tot = 0.0
        for s_t in sh.Solids:
            tot += bbox_filtered_overlap(s_t, ebb_seated)
        vol = round(float(tot), 4)
        collisions[f"EBB42_vs_{label}"] = vol
        print(f"  EBB42 vs {label:25s}: {vol:.4f} mm^3", flush=True)

    # Export AssemblyPose STEP
    asm_step = OUT_DIR / "DD_Bambu_TZ20_EBB42_Side_Mount_R9.step"
    mount.exportStep(str(asm_step))

    # PrintPose: upright on flat bottom trunk face (Z_BAMBU_NECK_BOT = 348.55 -> Z = 0.000), centered XY
    mount_print = mount.copy()
    vs = mount_print.Vertexes
    mount_print.translate(
        App.Vector(
            -0.5 * (min(v.X for v in vs) + max(v.X for v in vs)),
            -0.5 * (min(v.Y for v in vs) + max(v.Y for v in vs)),
            -min(v.Z for v in vs),
        )
    )
    print_step = OUT_DIR / "DD_Bambu_TZ20_EBB42_Side_Mount_PrintPose_R9.step"
    mount_print.exportStep(str(print_step))

    # Export watertight STL in PrintPose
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

    stl_out = OUT_DIR / "DD_Bambu_TZ20_EBB42_Side_Mount_R9.stl"
    mesh.write(str(stl_out))
    print(
        f"\nSTL exported: {stl_out.name} facets={mesh.CountFacets} solid={mesh.isSolid()} "
        f"Z=[{mesh.BoundBox.ZMin:.4f}, {mesh.BoundBox.ZMax:.3f}]",
        flush=True,
    )

    # Save inspection assembly FCStd (R9 + seated EBB42 + Orbiter + RightDuct + Chariot)
    asm_doc = App.newDocument("AD5M_Chariot_DownDraft_R9_Inspection")
    for obj_name, sh in [
        ("DD_Bambu_TZ20_EBB42_Side_Mount_R9", mount),
        ("Ref_BTT_EBB42_RightSide", ebb_seated),
        ("Ref_Orbiter_v25", orb),
        ("DD_4010_Fan_Mount_Right_R3", rd_r3),
        ("DD_4010_Fan_Mount_Left_R3", ld_r3),
        ("DD_4010_Front_Mount_Low_R3", fp_r3),
        ("Chariot_Main_Carriage", cmc),
        ("Ref_Bambu_0deg", bambu_0deg),
    ]:
        o = asm_doc.addObject("Part::Feature", obj_name)
        o.Shape = sh
    asm_doc.recompute()
    fcstd_out = OUT_DIR / "AD5M_Chariot_DownDraft_R9_Assembly.FCStd"
    asm_doc.saveAs(str(fcstd_out))
    App.closeDocument(asm_doc.Name)

    val_data = {
        "revision": "AD5M_Chariot_DownDraft_R9",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "description": "Monolithic DD_Bambu_TZ20_Mount_R8 + rigid right-side (+X) 4-standoff EBB42 V1.2.1 box-truss tower",
        "brep_valid": bool(mount.isValid()),
        "brep_solids": len(mount.Solids),
        "brep_volume_mm3": round(float(mount.Volume), 2),
        "print_pose": "Upright on trunk bottom face (Z_asm=348.55 -> Z=0.000); use tree/snug supports under top flange (Z=33.1) and rear EBB42 beam (Z=39.1)",
        "stl_file": stl_out.name,
        "stl_facets": int(mesh.CountFacets),
        "stl_is_solid_freecad": bool(mesh.isSolid()),
        "stl_size_mm": [
            round(mesh.BoundBox.XLength, 2),
            round(mesh.BoundBox.YLength, 2),
            round(mesh.BoundBox.ZLength, 2),
        ],
        "ebb42_pose": {
            "side": "+X (right side looking from front)",
            "facing": "+X outward (CAN/USB top-rear, HE0/Fans bottom)",
            "x_pcb_back_mm": X_PCB_BACK,
            "x_max_connector_mm": round(float(ebb_bb.XMax), 2),
            "y_bounds_mm": [round(float(ebb_bb.YMin), 2), round(float(ebb_bb.YMax), 2)],
            "z_bounds_mm": [round(float(ebb_bb.ZMin), 2), round(float(ebb_bb.ZMax), 2)],
            "thumbscrew_gap_y_mm": round(float(ebb_bb.YMin - (-32.59)), 2),
            "rear_pin_gap_x_mm": round(float(ebb_bb.XMin - X_PLATE_OUT), 2),
            "standoffs_yz_mm": [[round(y, 2), round(z, 2)] for y, z in holes_yz],
        },
        "collisions_mm3": collisions,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val_data, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'validation.json'} and {fcstd_out.name}", flush=True)


if __name__ == "__main__":
    main()
