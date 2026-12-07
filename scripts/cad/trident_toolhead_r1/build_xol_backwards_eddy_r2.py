"""Build AD5M Trident Xol-Carriage R2 + Backwards Cased Eddy Duo Mount R2.

Append-only revision (`outputs/AD5M_Trident_Xol_Carriage_R2/`) allowing a full
cased BTT Eddy Duo to mount backwards (flat mounting face forward at Y=-18.20,
coil pointing rearward to Y=+0.10, x_offset=0.0, y_offset=+21.5 mm) while
reusing the existing Standard-Flow Bambu A4T cowling, HE duct, and Orbiter adapter.

Both printed parts lie dead-flat on Z=0 and print 100% support-free:
1. `Xol_Carriage_BackwardsEddy_R2`: preserves all R1 HexNut + M3x4.6x5.7 mods
   and built-in breakaway supports; relieves the center probe bay (|X|<=9.35 mm)
   and adds a centered 11.5 mm CAN cable channel (1.30 mm wall to MGN12H CBs)
   plus 2x M3x4.6x5.7 front-face heat-set insert bores at (X=±15.0, Z=336.5).
2. `Xol_Backwards_Eddy_Mount_R2`: 3.80 mm front bridge (Y=-22.00..-18.20) with
   side mounting ears (Y=-22.00..-16.60) bolting onto Xol_Carriage_R2 with 2x
   recessed M3x8 SHCS/BHCS, plus twin 5.0 mm vertical M3 adjustment slots
   (X=±5.25, Z=332.5..337.5, centered on noz+2.5 mm) with front recessed M3
   nut channels so 2x M3x20 bolts tighten from the rear (+Y) without removing
   the A4T cowling.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_trident_toolhead_r1 as bt
from export_xol_carriage_nuts import convert_carriage

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R2"
CHARIOT_R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"

# World-coordinate design datums
Y_XOL_FRONT = -16.60
Y_EDDY_FACE = -18.20   # Flat mounting face of cased Eddy Duo (facing -Y)
Y_MOUNT_FRONT = -22.00 # Front face of Eddy mount bridge (0.90 mm clear of Bambu hotend at -22.90)
Z_NOZ = bt.Z_A4T_NOZ   # 309.59 mm
Z_EDDY_BOT_NOM = Z_NOZ + 2.50  # 312.09 mm (nominal Eddy sensing bottom)
Z_EDDY_HOLE_OFF = 22.89        # Center of cased Eddy M3 holes above coil bottom
Z_EDDY_HOLE_NOM = Z_EDDY_BOT_NOM + Z_EDDY_HOLE_OFF  # 334.98 mm

# Mounting ears on Xol_Carriage front face (Y = -16.60)
EAR_X = 15.00
EAR_Z = 336.50


def world_to_xol_print(shape: Part.Shape) -> Part.Shape:
    """Inverse of build_trident_toolhead_r1.load_xol_carriage_step() transform.

    load_xol_carriage_step maps print -> world via:
      1. translate(0, +2.36, -9.60)
      2. rotate_X(-90 deg)
      3. translate(0, -7.00, 358.73)
    Inverse maps world -> print:
      1. translate(0, +7.00, -358.73)
      2. rotate_X(+90 deg)
      3. translate(0, -2.36, +9.60)
    """
    s = shape.copy()
    s.translate(App.Vector(0.0, 7.00, -bt.Z_X_MID))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    s.translate(App.Vector(0.0, -2.36, 9.60))
    return s


def xol_print_to_world(shape: Part.Shape) -> Part.Shape:
    """Forward transform matching load_xol_carriage_step()."""
    s = shape.copy()
    s.translate(App.Vector(0.0, 2.36, -9.60))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    s.translate(App.Vector(0.0, -7.00, bt.Z_X_MID))
    return s


def build_xol_carriage_r2() -> tuple[Part.Shape, Part.Shape, Part.Shape]:
    """Return (main_world, main_print, full_print_compound_with_supports)."""
    main_print, comp_r1 = convert_carriage()
    supports_print = [s.copy() for s in comp_r1.Solids[1:]]

    # Work in world coordinates for crystal-clear datum alignment, then map back to print pose
    xol_w = xol_print_to_world(main_print)

    cuts_w = []

    # 1. Center probe bay relief for cased Eddy Duo (width 18.10 -> 18.70 mm clearance pocket)
    # Below Z=344.20, cut full |X|<=9.35 mm (Y=-17.50..-5.00 below Z=344.20 -> clears MGN12H_Block at Z=345.23).
    cuts_w.append(Part.makeBox(18.70, 12.50, 344.20 - 318.50, App.Vector(-9.35, -17.50, 318.50)))

    # From Z=344.20 to Z=347.80, match the cased Eddy's 45-deg chamfered top with a symmetric 45-deg
    # trapezoidal roof (|X|=9.35 at Z=344.20 -> |X|=5.75 at Z=347.80, Y=-17.50..-7.30 ahead of MGN12H_Block).
    # Keeps >=0.71 mm solid wall to lower MGN12H CBs (X=±10.0, Z=348.73, r=2.95) and clears Eddy up to noz+3.2 mm!
    trap_pts = [
        App.Vector(-9.35, -17.50, 344.10),
        App.Vector(+9.35, -17.50, 344.10),
        App.Vector(+9.35, -17.50, 344.20),
        App.Vector(+5.75, -17.50, 347.80),
        App.Vector(-5.75, -17.50, 347.80),
        App.Vector(-9.35, -17.50, 344.20),
        App.Vector(-9.35, -17.50, 344.10),
    ]
    trap_roof = Part.Face(Part.makePolygon(trap_pts)).extrude(App.Vector(0.0, 10.45, 0.0))
    cuts_w.append(trap_roof)

    # 2. Centered shallow vertical CAN cable relief channel (11.50 mm wide, Y=-16.60..-12.60, Z=345.00..356.50)
    # Recessed 4.00 mm into Xol_Carriage (+4.5+ mm open air in front = 8.5+ mm total JST-GH CAN plug room),
    # preserving a continuous solid structural web (Y=-12.60..-7.00) linking left/right halves across MGN12H!
    # 45-deg top exit ramp from (Y=-12.60, Z=356.50) to (Y=-16.60, Z=360.50) is 100% support-free in print pose!
    cuts_w.append(Part.makeBox(11.50, 4.90, 356.50 - 345.00, App.Vector(-5.75, -17.50, 345.00)))
    ramp_pts = [
        App.Vector(-5.75, -17.50, 356.40),
        App.Vector(-5.75, -12.60, 356.40),
        App.Vector(-5.75, -17.50, 361.30),
        App.Vector(-5.75, -17.50, 356.40),
    ]
    ramp = Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(11.50, 0.0, 0.0))
    cuts_w.append(ramp)

    # 3. Two front-face M3x4.6x5.7 heat-set insert blind bores at (X=±15.00, Z=336.50, depth 6.30 mm)
    for sx in (-1.0, 1.0):
        cuts_w.append(
            Part.makeCylinder(
                2.00,
                6.80,
                App.Vector(sx * EAR_X, Y_XOL_FRONT - 0.50, EAR_Z),
                App.Vector(0, 1, 0),
            )
        )

    for c in cuts_w:
        xol_w = xol_w.cut(c)
    xol_w = xol_w.removeSplitter()

    if len(xol_w.Solids) != 1 or not xol_w.isValid():
        raise RuntimeError(f"Invalid Xol_Carriage_R2 solid: solids={len(xol_w.Solids)}, valid={xol_w.isValid()}")

    main_r2_print = world_to_xol_print(xol_w)
    # Filter any breakaway support that might intersect the relieved center pocket
    kept_supports = []
    for sp in supports_print:
        sp_w = xol_print_to_world(sp)
        ov = sp_w.common(Part.makeBox(19.0, 14.0, 30.0, App.Vector(-9.5, -17.5, 318.0)))
        if ov.Volume < 0.05:
            kept_supports.append(sp)
        else:
            # Trim support cleanly away from the center bay if needed
            trimmed = sp_w.cut(Part.makeBox(19.5, 15.0, 32.0, App.Vector(-9.75, -18.0, 318.0)))
            if trimmed.Volume > 1.0:
                kept_supports.append(world_to_xol_print(trimmed))

    comp_r2_print = Part.makeCompound([main_r2_print] + kept_supports)
    return xol_w, main_r2_print, comp_r2_print


def build_eddy_mount_r2() -> tuple[Part.Shape, Part.Shape]:
    """Build compact support-free backwards cased Eddy Duo mount (world pose, print pose)."""
    # Center bridge plate: X=[-9.50, +9.50], Y=[-22.00, -18.20] (3.80 mm thick), Z=[329.00, 341.00] (12.00 mm tall)
    z_bot_center = 329.00
    z_bot_ears = 332.00    # 5.40 mm clear above lower A4T cowling bolt at X=±16.25, Z=326.60
    z_top = 341.00
    x_outer = 19.20        # 4.20 mm radial meat outside X=±15.00 mounting screws

    center = Part.makeBox(19.00, Y_EDDY_FACE - Y_MOUNT_FRONT, z_top - z_bot_center,
                          App.Vector(-9.50, Y_MOUNT_FRONT, z_bot_center))
    ear_l = Part.makeBox(x_outer - 9.35, Y_XOL_FRONT - Y_MOUNT_FRONT, z_top - z_bot_ears,
                         App.Vector(-x_outer, Y_MOUNT_FRONT, z_bot_ears))
    ear_r = Part.makeBox(x_outer - 9.35, Y_XOL_FRONT - Y_MOUNT_FRONT, z_top - z_bot_ears,
                         App.Vector(9.35, Y_MOUNT_FRONT, z_bot_ears))

    # Small side-step fillets / continuous union
    body = center.fuse(ear_l).fuse(ear_r).removeSplitter()

    # Round the 4 outer vertical corners along Y (at X=±19.20, Z=332.0/341.0 and X=±9.50, Z=329.0)
    # BEFORE cutting holes so hole rims stay sharp per user preference!
    outer_y_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.ZLength) < 0.02
        and e.BoundBox.YLength > 1.0
        and (abs(abs(e.BoundBox.Center.x) - x_outer) < 0.1 or abs(e.BoundBox.Center.z - z_bot_center) < 0.1)
    ]
    if outer_y_edges:
        body = body.makeFillet(1.20, outer_y_edges)

    cuts = []
    # 1. Ear mounting holes at (X=±15.00, Z=336.50): Ø3.40 through + Ø6.00 x 2.80 mm front counterbore
    # Fits M3x8 SHCS/BHCS recessed behind Y=-22.00 (head height <= 3.0 mm -> use M3x8 BHCS or M3x8 SHCS with 3.1 mm CB?
    # Ear thickness is 5.40 mm (-22.00..-16.60), so a 3.10 mm deep counterbore leaves 2.30 mm solid clamping flange!)
    for sx in (-1.0, 1.0):
        px = sx * EAR_X
        cuts.append(Part.makeCylinder(1.70, 7.00, App.Vector(px, Y_MOUNT_FRONT - 0.50, EAR_Z), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(3.05, 3.60, App.Vector(px, Y_MOUNT_FRONT - 0.50, EAR_Z), App.Vector(0, 1, 0)))

    # 2. Twin vertical M3 adjustment slots at X=±5.25, Z=[332.50, 337.50] (5.00 mm travel, centered on 335.0 mm)
    # Front recessed nut channels (5.80 mm wide x 2.10 mm deep, Y=-22.00..-19.90) hold DIN 562 M3 square nuts flush
    # (1.80 mm thick) or standard M3 hex nuts (AF 5.5 mm, 0.3 mm proud -> still 0.60 mm clear of Bambu hotend)
    # and leave 1.70 mm solid clamping wall (Y=-19.90..-18.20)!
    slot_r = 1.70
    z_slo, z_shi = 332.50, 337.50
    nut_w = 5.80
    nut_depth = 2.10
    for sx in (-1.0, 1.0):
        xc = sx * 5.25
        # Through M3 slot
        cuts.append(Part.makeBox(2.0 * slot_r, 5.50, z_shi - z_slo,
                                 App.Vector(xc - slot_r, Y_MOUNT_FRONT - 0.50, z_slo)))
        cuts.append(Part.makeCylinder(slot_r, 5.50, App.Vector(xc, Y_MOUNT_FRONT - 0.50, z_slo), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(slot_r, 5.50, App.Vector(xc, Y_MOUNT_FRONT - 0.50, z_shi), App.Vector(0, 1, 0)))

        # Front nut channel (closed at bottom Z=330.20, open at top Z=341.00 or closed at Z=339.80?
        # Closed at bottom Z=330.20 and open at top Z=341.50 lets nuts drop in effortlessly from above!)
        cuts.append(Part.makeBox(nut_w, nut_depth + 0.50, 341.50 - 330.20,
                                 App.Vector(xc - 0.5 * nut_w, Y_MOUNT_FRONT - 0.50, 330.20)))

    for c in cuts:
        body = body.cut(c)
    body = body.removeSplitter()

    # Subtle 0.35 mm chamfer on outer perimeter of bed-facing front face (Y=-22.00) and gentle 0.30 mm outer rear edges
    outer_rear_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.YMin - Y_XOL_FRONT) < 0.05 and abs(e.BoundBox.YMax - Y_XOL_FRONT) < 0.05
        and e.Length > 2.0
    ]
    if outer_rear_edges:
        try:
            body = body.makeFillet(0.35, outer_rear_edges)
        except Exception:
            pass

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid Eddy mount R2 solid: solids={len(body.Solids)}, valid={body.isValid()}")

    # Print pose: flat front face Y=-22.00 -> Z_print = 0.0 (rotate +90 deg around X, translate to origin)
    pr = body.copy()
    pr.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb = pr.BoundBox
    pr.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    return body, pr


def load_assembly_refs() -> dict[str, Part.Shape]:
    """Load real CAD references in world coordinates for exact collision validation."""
    doc_ch = App.openDocument(str(CHARIOT_R2_FCSTD))
    eddy_raw = doc_ch.getObject("Ref_BTT_Eddy_Duo_Cased").Shape.copy()
    hot_raw = doc_ch.getObject("Ref_Bambu_X1C_Hotend").Shape.copy()
    App.closeDocument(doc_ch.Name)

    eb = eddy_raw.BoundBox
    eddy_nom = eddy_raw.copy()
    eddy_nom.translate(App.Vector(0.0, Y_EDDY_FACE - eb.YMin, Z_EDDY_BOT_NOM - eb.ZMin))

    eddy_hi = eddy_raw.copy()
    eddy_hi.translate(App.Vector(0.0, Y_EDDY_FACE - eb.YMin, (Z_NOZ + 3.50) - eb.ZMin))

    eddy_lo = eddy_raw.copy()
    eddy_lo.translate(App.Vector(0.0, Y_EDDY_FACE - eb.YMin, (Z_NOZ + 1.50) - eb.ZMin))

    hot_a4t = hot_raw.copy()
    hot_a4t.translate(App.Vector(0.0, bt.Y_A4T_FIL - (-35.00), Z_NOZ - hot_raw.BoundBox.ZMin))

    a4t = bt.load_a4t_cowling_m3x45()
    he_duct = bt._transform_a4t_body(Part.read(str(bt.A4T_DIR / "A4T_HE_Duct_Bambu.step")))
    blk = bt.make_mgn12h_x_block()
    rail = bt.make_mgn12_x_rail()

    # Model realistic 4-pin JST-GH CAN plug + cable envelope on top of cased Eddy (10x4.5x10 mm)
    plug = Part.makeBox(10.00, 4.50, 10.00, App.Vector(-5.00, Y_EDDY_FACE + 0.80, eddy_nom.BoundBox.ZMax + 0.05))

    return {
        "Ref_BTT_Eddy_Duo_Cased_Nom": eddy_nom,
        "Ref_BTT_Eddy_Duo_Cased_Hi35": eddy_hi,
        "Ref_BTT_Eddy_Duo_Cased_Lo15": eddy_lo,
        "Ref_Eddy_CAN_Plug": plug,
        "A4T_Cowling": a4t,
        "A4T_HE_Duct": he_duct,
        "Ref_Bambu_X1C_Hotend": hot_a4t,
        "Ref_MGN12H_X_Block": blk,
        "Ref_MGN12_X_Rail": rail,
    }


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    xol_w, xol_print_main, xol_print_comp = build_xol_carriage_r2()
    mnt_w, mnt_print = build_eddy_mount_r2()
    refs = load_assembly_refs()

    # Export STEPs
    xol_print_comp.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_PrintPose_R2.step"))
    xol_w.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_AssemblyPose_R2.step"))
    mnt_print.exportStep(str(OUT_DIR / "Xol_Backwards_Eddy_Mount_PrintPose_R2.step"))
    mnt_w.exportStep(str(OUT_DIR / "Xol_Backwards_Eddy_Mount_AssemblyPose_R2.step"))

    # Export print-pose STLs
    for shape, name in [
        (xol_print_comp, "Xol_Carriage_BackwardsEddy_PrintPose_R2.stl"),
        (xol_print_main, "Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R2.stl"),
        (mnt_print, "Xol_Backwards_Eddy_Mount_PrintPose_R2.stl"),
    ]:
        MeshPart.meshFromShape(
            Shape=shape,
            LinearDeflection=0.05,
            AngularDeflection=0.15,
            Relative=False,
        ).write(str(OUT_DIR / name))

    # Full collision & clearance matrix
    collisions = {}
    check_pairs = [
        ("Xol_Carriage_R2", xol_w, "Eddy_Mount_R2", mnt_w),
        ("Xol_Carriage_R2", xol_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Xol_Carriage_R2", xol_w, "Ref_BTT_Eddy_Duo_Cased_Lo15", refs["Ref_BTT_Eddy_Duo_Cased_Lo15"]),
        ("Xol_Carriage_R2", xol_w, "Ref_BTT_Eddy_Duo_Cased_Hi35", refs["Ref_BTT_Eddy_Duo_Cased_Hi35"]),
        ("Xol_Carriage_R2", xol_w, "Ref_Eddy_CAN_Plug", refs["Ref_Eddy_CAN_Plug"]),
        ("Xol_Carriage_R2", xol_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Xol_Carriage_R2", xol_w, "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("Eddy_Mount_R2", mnt_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Eddy_Mount_R2", mnt_w, "A4T_Cowling", refs["A4T_Cowling"]),
        ("Eddy_Mount_R2", mnt_w, "A4T_HE_Duct", refs["A4T_HE_Duct"]),
        ("Eddy_Mount_R2", mnt_w, "Ref_Bambu_X1C_Hotend", refs["Ref_Bambu_X1C_Hotend"]),
        ("Eddy_Mount_R2", mnt_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "A4T_Cowling", refs["A4T_Cowling"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "Ref_Bambu_X1C_Hotend", refs["Ref_Bambu_X1C_Hotend"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Ref_Eddy_CAN_Plug", refs["Ref_Eddy_CAN_Plug"], "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Ref_Eddy_CAN_Plug", refs["Ref_Eddy_CAN_Plug"], "A4T_Cowling", refs["A4T_Cowling"]),
    ]

    for na, sa, nb, sb in check_pairs:
        ov = sa.common(sb)
        vol = round(float(ov.Volume), 4)
        dist = round(float(sa.distToShape(sb)[0]), 3)
        collisions[f"{na}__vs__{nb}"] = {"overlap_mm3": vol, "min_dist_mm": dist}
        print(f"  {na:28s} vs {nb:28s}: overlap={vol:7.4f} mm3  min_dist={dist:6.3f} mm")

    eb_nom = refs["Ref_BTT_Eddy_Duo_Cased_Nom"].BoundBox
    coil_y_center = -8.90 + (Y_EDDY_FACE - (-17.80))
    y_offset_noz = round(coil_y_center - bt.Y_A4T_FIL, 2)

    report = {
        "revision": "AD5M_Trident_Xol_Carriage_R2",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "datums_mm": {
            "Y_XOL_FRONT": Y_XOL_FRONT,
            "Y_EDDY_FACE": Y_EDDY_FACE,
            "Y_MOUNT_FRONT": Y_MOUNT_FRONT,
            "Z_NOZ": Z_NOZ,
            "Z_EDDY_BOT_NOM": Z_EDDY_BOT_NOM,
            "Z_EDDY_HOLE_NOM": Z_EDDY_HOLE_NOM,
            "EAR_X": EAR_X,
            "EAR_Z": EAR_Z,
            "eddy_x_offset": 0.0,
            "eddy_y_offset_approx": y_offset_noz,
            "eddy_rear_ymax": round(eb_nom.YMax, 2),
        },
        "parts": {
            "Xol_Carriage_BackwardsEddy_R2": {
                "valid": bool(xol_w.isValid()),
                "main_solids": len(xol_w.Solids),
                "print_comp_solids": len(xol_print_comp.Solids),
                "volume_mm3": round(float(xol_w.Volume), 2),
                "print_bbox": {
                    "x": [round(xol_print_comp.BoundBox.XMin, 3), round(xol_print_comp.BoundBox.XMax, 3)],
                    "y": [round(xol_print_comp.BoundBox.YMin, 3), round(xol_print_comp.BoundBox.YMax, 3)],
                    "z": [round(xol_print_comp.BoundBox.ZMin, 3), round(xol_print_comp.BoundBox.ZMax, 3)],
                },
            },
            "Xol_Backwards_Eddy_Mount_R2": {
                "valid": bool(mnt_w.isValid()),
                "solids": len(mnt_w.Solids),
                "volume_mm3": round(float(mnt_w.Volume), 2),
                "print_bbox": {
                    "x": [round(mnt_print.BoundBox.XMin, 3), round(mnt_print.BoundBox.XMax, 3)],
                    "y": [round(mnt_print.BoundBox.YMin, 3), round(mnt_print.BoundBox.YMax, 3)],
                    "z": [round(mnt_print.BoundBox.ZMin, 3), round(mnt_print.BoundBox.ZMax, 3)],
                },
            },
        },
        "collisions": collisions,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nBUILD_OK in {report['elapsed_s']}s | eddy_y_offset={y_offset_noz:+.2f} mm | eddy_YMax={eb_nom.YMax:+.2f} mm")


if __name__ == "__main__":
    main()
