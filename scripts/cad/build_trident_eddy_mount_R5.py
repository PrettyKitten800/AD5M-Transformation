"""Build AD5M Trident Xol_Eddy_Mount_ForwardsCased_R5 (set-back forwards cased BTT Eddy Duo mount).

Append-only revision (`outputs/AD5M_Trident_Eddy_Mount_R5/`) for `AD5M_Trident_Xol_Carriage_R4`:
- Moves the full cased BTT Eddy Duo substantially further back from the Bambu TZ 2.0 hotend
  by flipping the Eddy FORWARDS behind `Ref_MGN12H_X_Block` (coil snout pointing forward `-Y`
  at `Y = -0.60 mm`, flat front `Face #2` at `Y = +2.399 mm`, flat rear face at `Y = +17.70 mm`,
  `x_offset = 0.00 mm`, `y_offset ≈ +39.55 mm` vs `R4`'s `+21.45 mm`).
- Thermal relief: increases hotend heatsink clearance from `4.70 mm` (`R4`) to `22.30 mm`
  (`4.7×` further back, `25.95 mm` from the heater block) while placing `Xol_Carriage_R4`
  and the full-height `R5` stem (`Z_STEM_TOP = 344.00`, `1.23 mm` below `MGN12H_X_Block`)
  directly across the carriage center slot as a built-in ABS/ASA exhaust barrier.
- Zero carriage reprint & zero extra rear overhang beyond the Eddy itself:
  * Outer wings (`|X| = 9.30..20.50`, `Y = -7.85..+2.39`, `Z = 326.87..333.87`) bolt straight
    up into `Xol_Carriage_R4`'s native bottom `#1` & `#3` `M3×4.6×5.7` probe inserts
    (`X = ±16.24, Y = -2.72`) with `45°` self-supporting SHCS counterbores (`2.01 mm` rear wall).
  * Center stem (`|X| <= 9.30`, `Y = -3.31..+2.39`, `5.70 mm` thick, `Z = 326.87..344.00`)
    mates flush against cased Eddy front `Face #2` (`Y = +2.399`) with twin `5.00 mm` vertical
    M3 slots (`X = ±5.25, Z = 332.50..337.50`, centered on `noz + 2.50 mm`) and front-facing
    `45°` captive DIN 562 M3 square-nut dovetail channels (`5.65 -> 3.55 mm`, `2.55 mm` rear
    clamping wall).
  * Bolts (`2× M3×20` BHCS, reusing `R4` hardware; `M3×22`/`M3×25` also clear) enter from
    the wide-open rear (`+Y`) for unobstructed height adjustment without removing the A4T cowling.
  * CAN plug exits straight up behind `MGN12_X_Rail` (`6.40 mm` clear behind rail across the
    entire `5.00 mm` slot travel; both CoreXY belts sit forward of the rail at `Y = -7.00`).
  * Print pose: upright flat on `Z_BOT = 326.87 -> Z_print = 0.000` (100% support-free!).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import FreeCAD as App
import Mesh
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[2]
TRIDENT_CAD_DIR = REPO / "scripts" / "cad" / "trident_toolhead_r1"
if str(TRIDENT_CAD_DIR) not in sys.path:
    sys.path.insert(0, str(TRIDENT_CAD_DIR))

import build_trident_toolhead_r1 as bt
import build_xol_backwards_eddy_r2 as b2

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Mount_R5"
R4_FCSTD = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R4" / "Xol_Carriage_R4_RearCased_Eddy.FCStd"

# World datums matching AD5M_Trident_Xol_Carriage_R4
Z_NOZ = bt.Z_A4T_NOZ                  # 309.590 mm
Z_EDDY_BOT_NOM = Z_NOZ + 2.500        # 312.090 mm
Z_EDDY_HOLE_NOM = 334.982             # Exact cased Eddy M3 hole Z at nominal height
X_BOLT_HALF = 5.250                   # Exact cased Eddy M3 hole half-pitch

# Forwards Eddy setback shift relative to Rot180Z of R4 backwards pose
SY_SHIFT = -0.500                     # Face #2 at +2.399 mm, coil tip at -0.601 mm, rear flat at +17.700 mm
Y_EDDY_FACE2 = 2.899 + SY_SHIFT       # +2.399 mm
Y_EDDY_REAR_FLAT = 18.200 + SY_SHIFT  # +17.700 mm

# Bracket datums (world frame)
Z_SHELF = 333.870                     # Flush mate under Xol_Carriage_R4 #1/#3 shelf (ZMin=333.877)
Z_BOT = 326.870                       # 7.00 mm wing thickness (8.50 mm above coil snout at nominal)
Z_STEM_TOP = 344.000                  # Full-height slot heat-barrier (1.23 mm clear below MGN12H_X_Block Z=345.23)
Y_WING_FRONT = -7.850                 # Matches R4 & original Inverted-T (1.55 mm clear of lower cowling boss)
Y_BACK = 2.390                        # Single flat rear plane, dead-flush 0.009 mm mate to Eddy Face #2 (+2.399)
Y_STEM_FRONT = -3.310                 # 5.70 mm stem thickness (matching R4's 5.69 mm)
X_WING_OUTER = 20.500                 # 41.00 mm total wing span (matching R4)
X_STEM_HALF = 9.300                   # 18.60 mm stem width (0.18 mm/side slip clearance inside Xol ±9.48 bay)

# Carriage #1/#3 native M3 heat-set coordinates
CARRIAGE_HOLE_X = 16.240
CARRIAGE_HOLE_Y = -2.720

# Vertical M3 adjustment slot limits (5.00 mm travel centered on nominal 334.982)
SLOT_Z_LO = 332.500
SLOT_Z_HI = 337.500
SLOT_R = 1.700                        # Ø3.40 mm M3 clearance


def _clean(sh: Part.Shape) -> Part.Shape:
    try:
        s = sh.removeSplitter()
        if s.isValid() and len(s.Solids) == 1:
            return s
    except Exception:
        pass
    return sh


def build_eddy_mount_r5() -> tuple[Part.Shape, Part.Shape]:
    """Build support-free forwards-cased Eddy Duo inverted-T mount R5 (world pose, print pose)."""
    # Outer wings: |X| = [9.30, 20.50], Y = [-7.85, +2.39], Z = [326.87, 333.87]
    wing_w = X_WING_OUTER - X_STEM_HALF
    wing_l = Part.makeBox(
        wing_w,
        Y_BACK - Y_WING_FRONT,
        Z_SHELF - Z_BOT,
        App.Vector(-X_WING_OUTER, Y_WING_FRONT, Z_BOT),
    )
    wing_r = Part.makeBox(
        wing_w,
        Y_BACK - Y_WING_FRONT,
        Z_SHELF - Z_BOT,
        App.Vector(X_STEM_HALF, Y_WING_FRONT, Z_BOT),
    )
    # Center stem: |X| <= 9.30 (0.10 mm overlap into wings for clean boolean union),
    # Y = [-3.31, +2.39] (5.70 mm thick), Z = [326.87, 344.00]
    stem = Part.makeBox(
        2.0 * (X_STEM_HALF + 0.10),
        Y_BACK - Y_STEM_FRONT,
        Z_STEM_TOP - Z_BOT,
        App.Vector(-(X_STEM_HALF + 0.10), Y_STEM_FRONT, Z_BOT),
    )
    body = _clean(wing_l.fuse(wing_r).fuse(stem))

    # Round outer vertical corners (|X| = 20.50) BEFORE cutting holes/dovetails so hole rims stay sharp
    outer_z_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.YLength) < 0.02
        and e.BoundBox.ZLength > 4.0
        and abs(abs(e.BoundBox.Center.x) - X_WING_OUTER) < 0.10
    ]
    if outer_z_edges:
        body = _clean(body.makeFillet(1.20, outer_z_edges))

    # Round the two inner front wing corners (|X| = 9.30, Y = -7.85)
    inner_front_z = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.YLength) < 0.02
        and e.BoundBox.ZLength > 4.0
        and abs(abs(e.BoundBox.Center.x) - X_STEM_HALF) < 0.10
        and abs(e.BoundBox.Center.y - Y_WING_FRONT) < 0.10
    ]
    if inner_front_z:
        body = _clean(body.makeFillet(0.80, inner_front_z))

    cuts = []
    for sx in (-1.0, 1.0):
        # 1. Native #1 & #3 carriage bores: vertical M3 clearance + bottom SHCS counterbore
        #    with 45-deg self-supporting cone transition (r=3.10 -> r=1.70, 100% support-free upright!)
        p_ear = App.Vector(sx * CARRIAGE_HOLE_X, CARRIAGE_HOLE_Y, Z_BOT - 0.50)
        cuts.append(Part.makeCylinder(1.70, (Z_SHELF - Z_BOT) + 1.00, p_ear, App.Vector(0, 0, 1)))
        cb_depth = 3.50  # Holds M3 SHCS head (3.0 mm) flush inside Z_BOT with 3.50 mm remaining flange
        cuts.append(Part.makeCylinder(3.10, cb_depth + 0.50, p_ear, App.Vector(0, 0, 1)))
        cuts.append(
            Part.makeCone(
                3.10,
                1.70,
                1.40,
                App.Vector(sx * CARRIAGE_HOLE_X, CARRIAGE_HOLE_Y, Z_BOT + cb_depth - 0.01),
                App.Vector(0, 0, 1),
            )
        )

        # 2. Front-facing captive 45-deg dovetail DIN 562 M3 square-nut channels:
        #    Rear clamping wall (against Eddy Face #2 at +2.39): Y = [-0.16, +2.39] (2.55 mm solid wall!)
        #    Straight 5.65 mm pocket: Y = [-2.26, -0.16] (2.10 mm deep for 1.80 mm DIN 562 M3 square nut)
        #    Front 45-deg inward retaining lips: Y = [-3.31, -2.26] (1.05 mm depth -> narrows 5.65 -> 3.55 mm)
        xc = sx * X_BOLT_HALF
        z_nut_bot = 329.80
        z_nut_top = Z_STEM_TOP + 0.50  # Open at top for effortless square-nut drop-in
        y_seat = Y_BACK - 2.55         # -0.16 mm
        y_lip0 = y_seat - 2.10         # -2.26 mm
        hw_nut = 2.825                 # 5.65 mm wide pocket
        hw_open = 1.775                # 3.55 mm front opening (traps 1.05 mm/side, clears M3 screw tip)
        nut_poly = [
            App.Vector(xc - hw_nut,  y_seat,             z_nut_bot),
            App.Vector(xc + hw_nut,  y_seat,             z_nut_bot),
            App.Vector(xc + hw_nut,  y_lip0,             z_nut_bot),
            App.Vector(xc + hw_open, Y_STEM_FRONT,       z_nut_bot),
            App.Vector(xc + hw_open, Y_STEM_FRONT - 0.5, z_nut_bot),
            App.Vector(xc - hw_open, Y_STEM_FRONT - 0.5, z_nut_bot),
            App.Vector(xc - hw_open, Y_STEM_FRONT,       z_nut_bot),
            App.Vector(xc - hw_nut,  y_lip0,             z_nut_bot),
            App.Vector(xc - hw_nut,  y_seat,             z_nut_bot),
        ]
        cuts.append(Part.Face(Part.makePolygon(nut_poly)).extrude(App.Vector(0, 0, z_nut_top - z_nut_bot)))

        # 3. Twin 5.00 mm vertical M3 adjustment slots at X = ±5.25, Z = [332.50, 337.50]
        y0_cut = Y_STEM_FRONT - 0.60
        d_cut = (Y_BACK + 0.60) - y0_cut
        cuts.append(Part.makeBox(2.0 * SLOT_R, d_cut, SLOT_Z_HI - SLOT_Z_LO, App.Vector(xc - SLOT_R, y0_cut, SLOT_Z_LO)))
        cuts.append(Part.makeCylinder(SLOT_R, d_cut, App.Vector(xc, y0_cut, SLOT_Z_LO), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(SLOT_R, d_cut, App.Vector(xc, y0_cut, SLOT_Z_HI), App.Vector(0, 1, 0)))

    for c in cuts:
        body = body.cut(c)
    body = _clean(body)

    # Gentle 0.35 mm bottom outer perimeter chamfer (Z_BOT -> print bed contact, anti-elephant-foot)
    bot_outer = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_BOT) < 0.02 and abs(e.BoundBox.ZMax - Z_BOT) < 0.02
        and not isinstance(e.Curve, Part.Circle)
    ]
    if bot_outer:
        try:
            cand = _clean(body.makeChamfer(0.35, bot_outer))
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    # Subtle 0.35 mm fillet on top rear outer edge of stem (leaving dovetail openings sharp!)
    top_rear_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_STEM_TOP) < 0.02 and abs(e.BoundBox.ZMax - Z_STEM_TOP) < 0.02
        and abs(e.BoundBox.YMin - Y_BACK) < 0.05 and abs(e.BoundBox.YMax - Y_BACK) < 0.05
        and e.Length > 3.0
    ]
    if top_rear_edges:
        try:
            cand = _clean(body.makeFillet(0.35, top_rear_edges))
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid R5 Eddy mount solid: solids={len(body.Solids)}, valid={body.isValid()}")

    # Print pose: upright flat on Z_BOT -> Z_print = 0.0, XMin = 0.0, YMin = 0.0 (100% support-free!)
    pr = body.copy()
    bb = pr.BoundBox
    pr.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return body, pr


def load_r5_assembly_refs() -> dict[str, Part.Shape]:
    """Load exact Xol_Carriage_R4, flipped forwards cased Eddy Duo, CAN plug, hotend, cowling, and rail refs."""
    doc = App.openDocument(str(R4_FCSTD))
    xol = doc.getObject("Xol_Carriage_R4").Shape.copy()
    eddy_b = doc.getObject("BTT_Eddy_Duo_Cased_Backwards").Shape.copy()
    hotend = doc.getObject("Ref_Bambu_TZ20_Hotend").Shape.copy()
    cowling = doc.getObject("A4T_Cowling_M3x45").Shape.copy()
    he_duct = doc.getObject("A4T_HE_Duct_Bambu").Shape.copy()
    blk = doc.getObject("Ref_MGN12H_X_Block").Shape.copy()
    rail = doc.getObject("Ref_MGN12_X_Rail").Shape.copy()
    App.closeDocument(doc.Name)

    # Flip cased Eddy Duo 180 deg around Z (forwards pose) + shift by SY_SHIFT (-0.50 mm)
    eddy_f_nom = eddy_b.copy()
    eddy_f_nom.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    eddy_f_nom.translate(App.Vector(0.0, SY_SHIFT, 0.0))

    # Realistic 4-pin JST-GH CAN plug + boot envelope on top of forwards cased Eddy (10 x 4.5 x 10 mm)
    # In backwards eddy_b, plug sat at Y=[-17.40, -12.90]; rot180Z -> [+12.90, +17.40] + SY_SHIFT -> [+12.40, +16.90]
    plug_nom = Part.makeBox(
        10.00,
        4.50,
        10.00,
        App.Vector(-5.00, 12.90 + SY_SHIFT, eddy_f_nom.BoundBox.ZMax + 0.05),
    )

    # Representative M3x20 BHCS pair seated against rear flat face Y_EDDY_REAR_FLAT (+17.70)
    bolts = []
    for sx in (-1.0, 1.0):
        xc = sx * X_BOLT_HALF
        # Head: Ø5.70 mm × 1.65 mm protruding rearward (+Y)
        bolts.append(Part.makeCylinder(2.85, 1.65, App.Vector(xc, Y_EDDY_REAR_FLAT, Z_EDDY_HOLE_NOM), App.Vector(0, 1, 0)))
        # Shaft: Ø3.00 mm × 20.00 mm forward (-Y) through Eddy and into square nut
        bolts.append(Part.makeCylinder(1.50, 20.00, App.Vector(xc, Y_EDDY_REAR_FLAT, Z_EDDY_HOLE_NOM), App.Vector(0, -1, 0)))
    bolts_nom = Part.makeCompound(bolts)

    return {
        "Xol_Carriage_R4": xol,
        "BTT_Eddy_Duo_Cased_Forwards": eddy_f_nom,
        "Ref_Eddy_CAN_Plug_Forwards": plug_nom,
        "Ref_M3x20_BHCS_Pair": bolts_nom,
        "Ref_Bambu_TZ20_Hotend": hotend,
        "A4T_Cowling_M3x45": cowling,
        "A4T_HE_Duct_Bambu": he_duct,
        "Ref_MGN12H_X_Block": blk,
        "Ref_MGN12_X_Rail": rail,
    }


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    mnt_w, mnt_print = build_eddy_mount_r5()
    refs = load_r5_assembly_refs()

    # Export native STEP files
    step_print = OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_PrintPose_R5.step"
    step_asm = OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_AssemblyPose_R5.step"
    mnt_print.exportStep(str(step_print))
    mnt_w.exportStep(str(step_asm))

    # Export watertight fine-deflection print-pose STL (on Z = 0.0)
    stl_print = OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_PrintPose_R5.stl"
    mesh_obj = MeshPart.meshFromShape(
        Shape=mnt_print,
        LinearDeflection=0.03,
        AngularDeflection=0.12,
        Relative=False,
    )
    mesh_obj.write(str(stl_print))
    stl_check = Mesh.Mesh(str(stl_print))

    # Print bed contact area at Z = 0
    bed_area = sum(
        f.Area for f in mnt_print.Faces
        if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02
    )

    # Export organized FreeCAD inspection assembly
    doc = App.newDocument("Xol_Eddy_Mount_ForwardsCased_R5_Assembly")
    g_part = doc.addObject("App::DocumentObjectGroup", "01_Printed_Mount_R5")
    g_refs = doc.addObject("App::DocumentObjectGroup", "02_Toolhead_And_Hardware_Refs")

    def _add(grp, nm, lbl, sh):
        o = doc.addObject("Part::Feature", nm)
        o.Label = lbl
        o.Shape = sh
        grp.addObject(o)

    _add(g_part, "Xol_Eddy_Mount_ForwardsCased_R5", "Xol_Eddy_Mount_ForwardsCased_R5 (Print This)", mnt_w)
    _add(g_refs, "Xol_Carriage_R4", "Xol_Carriage_R4 (Existing Carriage)", refs["Xol_Carriage_R4"])
    _add(g_refs, "BTT_Eddy_Duo_Cased_Forwards", "BTT_Eddy_Duo_Cased_Forwards (noz+2.5mm, Y=[-0.60,+17.70])", refs["BTT_Eddy_Duo_Cased_Forwards"])
    _add(g_refs, "Ref_Eddy_CAN_Plug_Forwards", "Ref_Eddy_CAN_Plug_Forwards (10x4.5x10mm)", refs["Ref_Eddy_CAN_Plug_Forwards"])
    _add(g_refs, "Ref_M3x20_BHCS_Pair", "Ref_M3x20_BHCS_Pair (Rear Entry)", refs["Ref_M3x20_BHCS_Pair"])
    _add(g_refs, "Ref_Bambu_TZ20_Hotend", "Ref_Bambu_TZ20_Hotend", refs["Ref_Bambu_TZ20_Hotend"])
    _add(g_refs, "A4T_Cowling_M3x45", "A4T_Cowling_M3x45", refs["A4T_Cowling_M3x45"])
    _add(g_refs, "A4T_HE_Duct_Bambu", "A4T_HE_Duct_Bambu", refs["A4T_HE_Duct_Bambu"])
    _add(g_refs, "Ref_MGN12H_X_Block", "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"])
    _add(g_refs, "Ref_MGN12_X_Rail", "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"])
    doc.recompute()
    doc.saveAs(str(OUT_DIR / "Xol_Eddy_Mount_ForwardsCased_R5_Assembly.FCStd"))
    App.closeDocument(doc.Name)

    # Full nominal collision & clearance checks
    print("=== Nominal Collision & Clearance Matrix ===", flush=True)
    nominal_pairs = [
        ("Mount_R5", mnt_w, "Xol_Carriage_R4", refs["Xol_Carriage_R4"]),
        ("Mount_R5", mnt_w, "BTT_Eddy_Duo_Cased_Forwards", refs["BTT_Eddy_Duo_Cased_Forwards"]),
        ("Mount_R5", mnt_w, "Ref_Eddy_CAN_Plug_Forwards", refs["Ref_Eddy_CAN_Plug_Forwards"]),
        ("Mount_R5", mnt_w, "Ref_Bambu_TZ20_Hotend", refs["Ref_Bambu_TZ20_Hotend"]),
        ("Mount_R5", mnt_w, "A4T_Cowling_M3x45", refs["A4T_Cowling_M3x45"]),
        ("Mount_R5", mnt_w, "A4T_HE_Duct_Bambu", refs["A4T_HE_Duct_Bambu"]),
        ("Mount_R5", mnt_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Mount_R5", mnt_w, "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("Eddy_Forwards_Nom", refs["BTT_Eddy_Duo_Cased_Forwards"], "Xol_Carriage_R4", refs["Xol_Carriage_R4"]),
        ("Eddy_Forwards_Nom", refs["BTT_Eddy_Duo_Cased_Forwards"], "Ref_Bambu_TZ20_Hotend", refs["Ref_Bambu_TZ20_Hotend"]),
        ("Eddy_Forwards_Nom", refs["BTT_Eddy_Duo_Cased_Forwards"], "A4T_Cowling_M3x45", refs["A4T_Cowling_M3x45"]),
        ("Eddy_Forwards_Nom", refs["BTT_Eddy_Duo_Cased_Forwards"], "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Eddy_Forwards_Nom", refs["BTT_Eddy_Duo_Cased_Forwards"], "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("CAN_Plug_Nom", refs["Ref_Eddy_CAN_Plug_Forwards"], "Xol_Carriage_R4", refs["Xol_Carriage_R4"]),
        ("CAN_Plug_Nom", refs["Ref_Eddy_CAN_Plug_Forwards"], "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("CAN_Plug_Nom", refs["Ref_Eddy_CAN_Plug_Forwards"], "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
    ]
    nominal_collisions = {}
    for na, sa, nb, sb in nominal_pairs:
        vol = round(float(sa.common(sb).Volume), 4)
        dist = round(float(sa.distToShape(sb)[0]), 3)
        nominal_collisions[f"{na}__vs__{nb}"] = {"overlap_mm3": vol, "min_dist_mm": dist}
        print(f"  {na:20s} vs {nb:28s}: overlap={vol:7.4f} mm3  min_dist={dist:6.3f} mm", flush=True)

    # Full 5.00 mm vertical slot travel sweep (dz = -2.48 .. +2.52 mm around nominal Z_EDDY_HOLE_NOM = 334.982)
    print("\n=== Full 5.00 mm Vertical Slot Travel Checks ===", flush=True)
    slot_travel = {}
    for dz in (-2.482, -1.000, +1.000, +2.518):
        e_dz = refs["BTT_Eddy_Duo_Cased_Forwards"].copy()
        e_dz.translate(App.Vector(0.0, 0.0, dz))
        p_dz = refs["Ref_Eddy_CAN_Plug_Forwards"].copy()
        p_dz.translate(App.Vector(0.0, 0.0, dz))
        key = f"dz_{dz:+.2f}mm"
        ov_mnt = round(float(e_dz.common(mnt_w).Volume), 4)
        ov_xol = round(float(e_dz.common(refs["Xol_Carriage_R4"]).Volume), 4)
        ov_blk = round(float(e_dz.common(refs["Ref_MGN12H_X_Block"]).Volume), 4)
        d_blk = round(float(e_dz.distToShape(refs["Ref_MGN12H_X_Block"])[0]), 3)
        ov_rail = round(float(e_dz.common(refs["Ref_MGN12_X_Rail"]).Volume), 4)
        d_rail = round(float(e_dz.distToShape(refs["Ref_MGN12_X_Rail"])[0]), 3)
        ov_plug_rail = round(float(p_dz.common(refs["Ref_MGN12_X_Rail"]).Volume), 4)
        d_plug_rail = round(float(p_dz.distToShape(refs["Ref_MGN12_X_Rail"])[0]), 3)
        slot_travel[key] = {
            "eddy_z_bot_mm": round(e_dz.BoundBox.ZMin, 2),
            "eddy_above_nozzle_mm": round(e_dz.BoundBox.ZMin - Z_NOZ, 2),
            "Mount_R5_overlap_mm3": ov_mnt,
            "Xol_Carriage_R4_overlap_mm3": ov_xol,
            "MGN12H_Block_overlap_mm3": ov_blk,
            "MGN12H_Block_min_dist_mm": d_blk,
            "MGN12_Rail_overlap_mm3": ov_rail,
            "MGN12_Rail_min_dist_mm": d_rail,
            "CAN_Plug_Rail_overlap_mm3": ov_plug_rail,
            "CAN_Plug_Rail_min_dist_mm": d_plug_rail,
        }
        print(
            f"  {key:10s} (noz+{e_dz.BoundBox.ZMin - Z_NOZ:4.2f}mm): "
            f"mnt_ov={ov_mnt:.4f} xol_ov={ov_xol:.4f} blk={ov_blk:.4f}({d_blk:.2f}mm) "
            f"rail={ov_rail:.4f}({d_rail:.2f}mm) plug_rail={ov_plug_rail:.4f}({d_plug_rail:.2f}mm)",
            flush=True,
        )

    # Trimesh watertight check if available
    tm_info = {}
    try:
        import trimesh
        tm = trimesh.load(str(stl_print), force="mesh")
        tm_info = {
            "trimesh_watertight": bool(tm.is_watertight),
            "trimesh_winding_consistent": bool(tm.is_winding_consistent),
            "trimesh_bodies": len(tm.split(only_watertight=False)),
            "trimesh_volume_mm3": round(float(tm.volume), 3),
        }
    except Exception as exc:
        tm_info = {"trimesh_error": str(exc)}

    eddy_bb = refs["BTT_Eddy_Duo_Cased_Forwards"].BoundBox
    hot_bb = refs["Ref_Bambu_TZ20_Hotend"].BoundBox
    coil_y_center = (Y_EDDY_REAR_FLAT - 8.900)  # +8.800 mm (8.90 mm forward of rear flat face)
    y_offset_noz = round(coil_y_center - bt.Y_A4T_FIL, 2)  # +39.55 mm
    vol_cad = float(mnt_w.Volume)
    vol_stl = float(stl_check.Volume)
    vol_delta_pct = abs(vol_stl - vol_cad) / vol_cad * 100.0

    # Verify zero collisions across every check
    all_zero = all(v["overlap_mm3"] == 0.0 for v in nominal_collisions.values()) and all(
        v["Mount_R5_overlap_mm3"] == 0.0
        and v["Xol_Carriage_R4_overlap_mm3"] == 0.0
        and v["MGN12H_Block_overlap_mm3"] == 0.0
        and v["MGN12_Rail_overlap_mm3"] == 0.0
        and v["CAN_Plug_Rail_overlap_mm3"] == 0.0
        for v in slot_travel.values()
    )

    report = {
        "part": "Xol_Eddy_Mount_ForwardsCased_R5",
        "revision": "AD5M_Trident_Eddy_Mount_R5",
        "target_assembly": "AD5M_Trident_Xol_Carriage_R4 (zero carriage reprint) + Flipped Forwards Cased BTT Eddy Duo",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "print_orientation": "Upright flat on Z_BOT=326.870 -> Z_print=0.000 (100% support-free)",
        "cad_valid": bool(mnt_w.isValid()),
        "solids": len(mnt_w.Solids),
        "cad_volume_mm3": round(vol_cad, 3),
        "stl_print_pose": stl_print.name,
        "stl_is_solid": bool(stl_check.isSolid()),
        "stl_has_non_manifolds": bool(stl_check.hasNonManifolds()),
        "stl_facets": int(stl_check.CountFacets),
        "stl_volume_mm3": round(vol_stl, 3),
        "stl_volume_delta_pct": round(vol_delta_pct, 4),
        "print_bed_contact_area_mm2": round(float(bed_area), 2),
        **tm_info,
        "assembly_bbox_mm": {
            "x": [round(mnt_w.BoundBox.XMin, 3), round(mnt_w.BoundBox.XMax, 3)],
            "y": [round(mnt_w.BoundBox.YMin, 3), round(mnt_w.BoundBox.YMax, 3)],
            "z": [round(mnt_w.BoundBox.ZMin, 3), round(mnt_w.BoundBox.ZMax, 3)],
        },
        "print_pose_bbox_mm": {
            "x": [round(mnt_print.BoundBox.XMin, 3), round(mnt_print.BoundBox.XMax, 3)],
            "y": [round(mnt_print.BoundBox.YMin, 3), round(mnt_print.BoundBox.YMax, 3)],
            "z": [round(mnt_print.BoundBox.ZMin, 3), round(mnt_print.BoundBox.ZMax, 3)],
        },
        "eddy_placement_mm": {
            "orientation": "Forwards (coil pointing -Y under carriage, flat face rearward at +Y)",
            "eddy_x_offset_mm": 0.0,
            "eddy_y_offset_approx_mm": y_offset_noz,
            "eddy_y_span_mm": [round(eddy_bb.YMin, 3), round(eddy_bb.YMax, 3)],
            "eddy_z_span_nom_mm": [round(eddy_bb.ZMin, 3), round(eddy_bb.ZMax, 3)],
            "eddy_face2_mate_y_mm": round(Y_EDDY_FACE2, 3),
            "bhcs_head_rear_y_mm": round(Y_EDDY_REAR_FLAT + 1.65, 3),
            "protrusion_past_xol_rear_mm": round((Y_EDDY_REAR_FLAT + 1.65) - 5.40, 2),
            "heatsink_gap_mm": round(eddy_bb.YMin - hot_bb.YMax, 2),
            "heater_block_gap_mm": round(eddy_bb.YMin - (-26.55), 2),
            "r4_heatsink_gap_mm": 4.70,
            "heatsink_setback_gain_mm": round((eddy_bb.YMin - hot_bb.YMax) - 4.70, 2),
        },
        "fasteners_mm": {
            "carriage_mount": "2x M3x8 or M3x10 SHCS up through #1/#3 counterbores (X=±16.24, Y=-2.72) into Xol_Carriage_R4 M3x4.6x5.7 inserts",
            "eddy_mount": "2x M3x20 BHCS (reuses R4 screws; M3x22/M3x25 also clear) entering from rear (+Y) into 2x captive DIN 562 M3 square nuts in front 45-deg dovetails",
            "wing_rear_wall_behind_cb_mm": round(Y_BACK - (CARRIAGE_HOLE_Y + 3.10), 2),
            "stem_clamping_wall_mm": 2.55,
            "full_nut_engagement_depth_mm": round(Y_EDDY_REAR_FLAT - (Y_BACK - 2.55 - 1.80), 2),
            "slot_travel_mm": round(SLOT_Z_HI - SLOT_Z_LO, 2),
        },
        "all_collisions_zero": all_zero,
        "nominal_collisions": nominal_collisions,
        "slot_travel_checks": slot_travel,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    assert report["cad_valid"] and report["solids"] == 1, "Invalid CAD solid!"
    assert report["stl_is_solid"] and not report["stl_has_non_manifolds"], "STL not watertight!"
    assert all_zero, "Collision detected — see validation.json!"
    print(
        f"\nBUILD_R5_EDDY_MOUNT_OK in {report['elapsed_s']}s | "
        f"vol={vol_cad:.2f} mm3 | facets={stl_check.CountFacets} | "
        f"heatsink_gap={report['eddy_placement_mm']['heatsink_gap_mm']:.2f} mm | "
        f"y_offset={y_offset_noz:+.2f} mm | all_zero={all_zero}",
        flush=True,
    )


if __name__ == "__main__":
    main()
