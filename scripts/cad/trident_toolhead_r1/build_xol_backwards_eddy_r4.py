"""Build AD5M Trident Xol-Carriage R4 (All M3x4.6x5.7) + Reshaped Rear Inverted-T Cased Eddy Mount R4.

Append-only revision (`outputs/AD5M_Trident_Xol_Carriage_R4/`):
- Drops the R2/R3 front crossbar mount completely (reclaiming full 4.70 mm gap to the
  Bambu TZ 2.0 cold heatsink; 3.05 mm with front M3x20 BHCS screw heads).
- Reshapes the original `Xol_Eddy_Mount_InvertedT` bracket to mount a full cased BTT
  Eddy Duo backwards (flat face forward at Y=-18.20, rear Face #2 at Y=-2.90, coil tip
  Y=+0.10, x_offset=0.0, y_offset=+21.45 mm) using Xol-Carriage's two native bottom
  probe heat-set bores (#1 & #3 at X=±16.24, Y=-2.72, Z=333.876):
  * Outer wings (|X|=9.35..20.50, Z=326.876..333.876): Y=[-7.85, +2.80] with bottom
    SHCS counterbores (45-deg self-supporting ceiling) into holes #1 & #3.
  * Center stem (|X|<=9.35, Z=326.876..340.50): front face stepped back to Y=-2.90
    (flush mate against cased Eddy rear Face #2), Y=[-2.90, +2.80] (5.70 mm thick),
    twin 5.00 mm vertical M3 slots (X=±5.25, Z=332.50..337.50, centered on noz+2.5 mm),
    and rear 45-deg captive DIN 562 M3 square-nut dovetail channels (Y=-0.25..+2.80).
  * Print pose: upright flat on Z_bot=326.876 -> Z_print=0.0 (100% support-free!).
- Cleans up `Xol_Carriage_BackwardsEddy_R4`: removes the now-unused R2/R3 front ear
  holes at (X=±15.0, Z=336.5) while keeping all 7 native bores uniformly Ø4.00 mm
  (M3x4.6x5.7 heat-set inserts, +1.40 mm rear Ø9.00 boss on lower cowling tabs),
  relieved Eddy bay, shallow 4.00 mm CAN cable channel, and flat Z=0 print pose.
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
import build_xol_backwards_eddy_r2 as b2
import build_xol_backwards_eddy_r3 as b3

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R4"

# Rear Inverted-T R4 datums (world frame)
Z_SHELF = 333.870
Z_BOT = 326.870              # 7.00 mm wing thickness (6.78 mm above Eddy coil foot at Z=320.09)
Z_STEM_TOP = 340.50          # 4.73 mm below MGN12H_Block (Z=345.23), flush w/ top of Face #2 (340.66)
Y_WING_FRONT = -7.85         # Matches original Inverted-T wing front (1.55 mm clear of lower cowling boss Y=-9.40)
Y_STEM_FRONT = -2.89         # Dead-flush mate against cased Eddy Duo rear Face #2 (Y=-2.899)!
Y_BACK = +2.80               # 2.60 mm inside Xol_Carriage rear (+5.40) -> zero rear Y-travel loss!
X_WING_OUTER = 20.50
X_STEM_HALF = 9.35           # Matches carriage bay width & clears Eddy body (±9.05) cleanly


def build_xol_carriage_r4() -> tuple[Part.Shape, Part.Shape, Part.Shape]:
    """Return (main_world, main_print, full_print_compound_with_supports) — zero extra front holes."""
    main_print, supports_print = b3.convert_carriage_all_heatset()
    xol_w = b2.xol_print_to_world(main_print)

    cuts_w = []

    # 1. Center probe bay relief for backwards cased Eddy Duo (|X|<=9.35 mm + 45-deg roof)
    cuts_w.append(Part.makeBox(18.70, 12.50, 344.20 - 318.50, App.Vector(-9.35, -17.50, 318.50)))
    trap_pts = [
        App.Vector(-9.35, -17.50, 344.10),
        App.Vector(+9.35, -17.50, 344.10),
        App.Vector(+9.35, -17.50, 344.20),
        App.Vector(+5.75, -17.50, 347.80),
        App.Vector(-5.75, -17.50, 347.80),
        App.Vector(-9.35, -17.50, 344.20),
        App.Vector(-9.35, -17.50, 344.10),
    ]
    cuts_w.append(Part.Face(Part.makePolygon(trap_pts)).extrude(App.Vector(0.0, 10.45, 0.0)))

    # 2. Centered shallow vertical CAN cable relief channel (4.00 mm recessed, continuous MGN12H web preserved)
    cuts_w.append(Part.makeBox(11.50, 4.90, 356.50 - 345.00, App.Vector(-5.75, -17.50, 345.00)))
    ramp_pts = [
        App.Vector(-5.75, -17.50, 356.40),
        App.Vector(-5.75, -12.60, 356.40),
        App.Vector(-5.75, -17.50, 361.30),
        App.Vector(-5.75, -17.50, 356.40),
    ]
    cuts_w.append(Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(11.50, 0.0, 0.0)))

    for c in cuts_w:
        xol_w = xol_w.cut(c)
    xol_w = xol_w.removeSplitter()

    if len(xol_w.Solids) != 1 or not xol_w.isValid():
        raise RuntimeError(f"Invalid Xol_Carriage_R4 solid: solids={len(xol_w.Solids)}, valid={xol_w.isValid()}")

    main_r4_print = b2.world_to_xol_print(xol_w)

    # Keep only outer breakaway supports clear of relieved center bay
    kept_supports = []
    for sp in supports_print:
        sp_w = b2.xol_print_to_world(sp)
        ov = sp_w.common(Part.makeBox(19.0, 14.0, 30.0, App.Vector(-9.5, -17.5, 318.0)))
        if ov.Volume < 0.05:
            kept_supports.append(sp)

    comp_r4_print = Part.makeCompound([main_r4_print] + kept_supports)
    return xol_w, main_r4_print, comp_r4_print


def build_rear_inverted_t_r4() -> tuple[Part.Shape, Part.Shape]:
    """Build reshaped rear Inverted-T bracket mating holes #1/#3 and Eddy Face #2 (Y=-2.90)."""
    # Left & right mounting wings: X=[-20.50, -9.35] & [+9.35, +20.50], Y=[-7.85, +2.80], Z=[326.876, 333.876]
    wing_l = Part.makeBox(
        X_WING_OUTER - X_STEM_HALF,
        Y_BACK - Y_WING_FRONT,
        Z_SHELF - Z_BOT,
        App.Vector(-X_WING_OUTER, Y_WING_FRONT, Z_BOT),
    )
    wing_r = Part.makeBox(
        X_WING_OUTER - X_STEM_HALF,
        Y_BACK - Y_WING_FRONT,
        Z_SHELF - Z_BOT,
        App.Vector(X_STEM_HALF, Y_WING_FRONT, Z_BOT),
    )
    # Center stem flush against Eddy Face #2 (Y=-2.90): X=[-9.45, +9.45] (0.10 mm overlap into wings for clean union),
    # Y=[-2.90, +2.80] (5.70 mm thick), Z=[326.876, 340.50]
    stem = Part.makeBox(
        2.0 * (X_STEM_HALF + 0.10),
        Y_BACK - Y_STEM_FRONT,
        Z_STEM_TOP - Z_BOT,
        App.Vector(-(X_STEM_HALF + 0.10), Y_STEM_FRONT, Z_BOT),
    )
    body = wing_l.fuse(wing_r).fuse(stem).removeSplitter()

    # Round outer vertical corners (along Z) BEFORE cutting holes/dovetails so hole rims stay sharp
    outer_z_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.YLength) < 0.02
        and e.BoundBox.ZLength > 4.0
        and abs(abs(e.BoundBox.Center.x) - X_WING_OUTER) < 0.1
    ]
    if outer_z_edges:
        body = body.makeFillet(1.20, outer_z_edges)

    # Round the two inner front wing corners at (X=±9.35, Y=-7.85) so they blend cleanly around the Eddy case
    inner_front_z = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.YLength) < 0.02
        and e.BoundBox.ZLength > 4.0
        and abs(abs(e.BoundBox.Center.x) - X_STEM_HALF) < 0.1
        and abs(e.BoundBox.Center.y - Y_WING_FRONT) < 0.1
    ]
    if inner_front_z:
        body = body.makeFillet(0.80, inner_front_z)

    cuts = []
    for sx in (-1.0, 1.0):
        # 1. Holes #1 & #3: vertical M3 clearance + bottom SHCS counterbore (with 45-deg self-supporting cone
        #    transition from r=3.10 to r=1.70 so printing upright on Z_bot is 100% support-free!)
        p_ear = App.Vector(sx * 16.24, -2.72, Z_BOT - 0.50)
        cuts.append(Part.makeCylinder(1.70, (Z_SHELF - Z_BOT) + 1.00, p_ear, App.Vector(0, 0, 1)))
        cb_depth = 3.50  # Holds M3 SHCS head (3.0 mm) flush inside Z_bot with 3.50 mm remaining flange!
        cuts.append(Part.makeCylinder(3.10, cb_depth + 0.50, p_ear, App.Vector(0, 0, 1)))
        cuts.append(
            Part.makeCone(
                3.10,
                1.70,
                1.40,
                App.Vector(sx * 16.24, -2.72, Z_BOT + cb_depth - 0.01),
                App.Vector(0, 0, 1),
            )
        )

        # 2. Rear captive 45-deg dovetail DIN 562 M3 square-nut channels (identical principle to Old_InvertedT_R3):
        #    Front clamping wall: Y = -2.90 .. -0.35 (2.55 mm solid clamping wall!)
        #    Straight 5.65 mm pocket: Y = -0.35 .. +1.75 (2.10 mm deep for 1.80 mm DIN 562 M3 square nut)
        #    45-deg inward retaining lips: Y = +1.75 .. +2.80 (1.05 mm depth -> narrows opening 5.65 -> 3.55 mm)
        xc = sx * 5.25
        z_nut_bot = 329.80
        z_nut_top = Z_STEM_TOP + 0.50  # Open at top for effortless square-nut drop-in!
        y_seat = -0.35
        y_lip0 = +1.75
        hw_nut = 2.825  # 5.65 mm wide
        hw_open = 1.775 # 3.55 mm rear slot opening (traps 1.05 mm per side, passes 2.5 mm hex key!)
        nut_poly = [
            App.Vector(xc - hw_nut,  y_seat, z_nut_bot),
            App.Vector(xc + hw_nut,  y_seat, z_nut_bot),
            App.Vector(xc + hw_nut,  y_lip0, z_nut_bot),
            App.Vector(xc + hw_open, Y_BACK, z_nut_bot),
            App.Vector(xc + hw_open, Y_BACK + 0.50, z_nut_bot),
            App.Vector(xc - hw_open, Y_BACK + 0.50, z_nut_bot),
            App.Vector(xc - hw_open, Y_BACK, z_nut_bot),
            App.Vector(xc - hw_nut,  y_lip0, z_nut_bot),
            App.Vector(xc - hw_nut,  y_seat, z_nut_bot),
        ]
        cuts.append(Part.Face(Part.makePolygon(nut_poly)).extrude(App.Vector(0, 0, z_nut_top - z_nut_bot)))

        # 3. Twin 5.00 mm vertical M3 adjustment slots at X=±5.25, Z=[332.50, 337.50]
        #    Centered squarely on nominal cased Eddy hole Z = 334.98 mm (noz + 2.50 mm)!
        slot_r = 1.70
        z_lo, z_hi = 332.50, 337.50
        y0_cut, d_cut = Y_STEM_FRONT - 0.60, (Y_BACK + 0.60) - (Y_STEM_FRONT - 0.60)
        cuts.append(Part.makeBox(2.0 * slot_r, d_cut, z_hi - z_lo, App.Vector(xc - slot_r, y0_cut, z_lo)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_lo), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_hi), App.Vector(0, 1, 0)))

    for c in cuts:
        body = body.cut(c)
    body = body.removeSplitter()

    # Gentle 0.40 mm chamfer on outer bottom perimeter (Z_bot -> bed contact face, anti-elephant-foot)
    bot_outer = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_BOT) < 0.02 and abs(e.BoundBox.ZMax - Z_BOT) < 0.02
        and not isinstance(e.Curve, Part.Circle)
    ]
    if bot_outer:
        try:
            cand = body.makeChamfer(0.35, bot_outer)
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    # Subtle 0.35 mm fillet on top outer stem & wing edges (keeping hole rims sharp!)
    top_outer = [
        e for e in body.Edges
        if (abs(e.BoundBox.ZMin - Z_STEM_TOP) < 0.02 and abs(e.BoundBox.ZMax - Z_STEM_TOP) < 0.02)
        and e.Length > 3.0
    ]
    if top_outer:
        try:
            cand = body.makeFillet(0.35, top_outer)
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid Rear Inverted-T R4 solid: solids={len(body.Solids)}, valid={body.isValid()}")

    # Print pose: upright flat on Z_bot -> Z_print = 0.0 (100% support-free!)
    pr = body.copy()
    bb = pr.BoundBox
    pr.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    return body, pr


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    xol_w, xol_print_main, xol_print_comp = build_xol_carriage_r4()
    mnt_w, mnt_print = build_rear_inverted_t_r4()
    refs = b2.load_assembly_refs()

    # Export STEPs
    xol_print_comp.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_PrintPose_R4.step"))
    xol_w.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_AssemblyPose_R4.step"))
    mnt_print.exportStep(str(OUT_DIR / "Xol_Eddy_Mount_RearCased_PrintPose_R4.step"))
    mnt_w.exportStep(str(OUT_DIR / "Xol_Eddy_Mount_RearCased_AssemblyPose_R4.step"))

    # Export print-pose STLs
    for shape, name in [
        (xol_print_comp, "Xol_Carriage_BackwardsEddy_PrintPose_R4.stl"),
        (xol_print_main, "Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R4.stl"),
        (mnt_print, "Xol_Eddy_Mount_RearCased_PrintPose_R4.stl"),
    ]:
        MeshPart.meshFromShape(
            Shape=shape,
            LinearDeflection=0.04,
            AngularDeflection=0.14,
            Relative=False,
        ).write(str(OUT_DIR / name))

    # Export clean organized FreeCAD project & 3-body STEP mockup
    doc = App.newDocument("Xol_Carriage_R4_RearCased_Eddy")
    g_parts = doc.addObject("App::DocumentObjectGroup", "01_Printed_Parts_R4")
    g_refs = doc.addObject("App::DocumentObjectGroup", "02_Toolhead_And_Hardware_Refs")

    def _add(grp, nm, lbl, sh):
        o = doc.addObject("Part::Feature", nm)
        o.Label = lbl
        o.Shape = sh
        grp.addObject(o)

    _add(g_parts, "Xol_Carriage_R4", "Xol_Carriage_R4 (All M3x4.6x5.7)", xol_w)
    _add(g_parts, "Xol_Eddy_Mount_RearCased_R4", "Xol_Eddy_Mount_RearCased_R4 (Holes 1+3 -> Face 2)", mnt_w)
    _add(g_refs, "BTT_Eddy_Duo_Cased_Backwards", "BTT_Eddy_Duo_Cased_Backwards (noz+2.5mm)", refs["Ref_BTT_Eddy_Duo_Cased_Nom"])
    _add(g_refs, "Ref_Bambu_TZ20_Hotend", "Ref_Bambu_TZ20_Hotend", refs["Ref_Bambu_X1C_Hotend"])
    _add(g_refs, "A4T_Cowling_M3x45", "A4T_Cowling_M3x45", refs["A4T_Cowling"])
    _add(g_refs, "A4T_HE_Duct_Bambu", "A4T_HE_Duct_Bambu", refs["A4T_HE_Duct"])
    _add(g_refs, "Ref_MGN12H_X_Block", "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"])
    _add(g_refs, "Ref_MGN12_X_Rail", "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"])
    doc.recompute()
    doc.saveAs(str(OUT_DIR / "Xol_Carriage_R4_RearCased_Eddy.FCStd"))
    App.closeDocument(doc.Name)

    Part.makeCompound([xol_w, mnt_w, refs["Ref_BTT_Eddy_Duo_Cased_Nom"]]).exportStep(
        str(OUT_DIR / "Xol_Carriage_R4_Eddy_Mockup.step")
    )

    # Export temporary assembly meshes for renderer
    asm_dir = OUT_DIR / "_asm_tmp"
    asm_dir.mkdir(exist_ok=True)
    for fn, (sh, ld, ad) in {
        "xol.stl": (xol_w, 0.10, 0.25),
        "mnt.stl": (mnt_w, 0.06, 0.18),
        "eddy.stl": (refs["Ref_BTT_Eddy_Duo_Cased_Nom"], 0.10, 0.25),
        "hot.stl": (refs["Ref_Bambu_X1C_Hotend"], 0.15, 0.30),
        "blk.stl": (refs["Ref_MGN12H_X_Block"], 0.10, 0.25),
        "plug.stl": (refs["Ref_Eddy_CAN_Plug"], 0.10, 0.25),
        "a4t.stl": (refs["A4T_Cowling"], 0.25, 0.40),
    }.items():
        MeshPart.meshFromShape(Shape=sh, LinearDeflection=ld, AngularDeflection=ad, Relative=False).write(str(asm_dir / fn))

    # Full collision matrix
    collisions = {}
    check_pairs = [
        ("Xol_Carriage_R4", xol_w, "Rear_Eddy_Mount_R4", mnt_w),
        ("Xol_Carriage_R4", xol_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Xol_Carriage_R4", xol_w, "Ref_BTT_Eddy_Duo_Cased_Lo15", refs["Ref_BTT_Eddy_Duo_Cased_Lo15"]),
        ("Xol_Carriage_R4", xol_w, "Ref_Eddy_CAN_Plug", refs["Ref_Eddy_CAN_Plug"]),
        ("Xol_Carriage_R4", xol_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Xol_Carriage_R4", xol_w, "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_BTT_Eddy_Duo_Cased_Lo15", refs["Ref_BTT_Eddy_Duo_Cased_Lo15"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_BTT_Eddy_Duo_Cased_Hi35", refs["Ref_BTT_Eddy_Duo_Cased_Hi35"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "A4T_Cowling", refs["A4T_Cowling"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_Bambu_X1C_Hotend", refs["Ref_Bambu_X1C_Hotend"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Rear_Eddy_Mount_R4", mnt_w, "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "A4T_Cowling", refs["A4T_Cowling"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "Ref_Bambu_X1C_Hotend", refs["Ref_Bambu_X1C_Hotend"]),
        ("Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"], "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
    ]
    for na, sa, nb, sb in check_pairs:
        ov = sa.common(sb)
        vol = round(float(ov.Volume), 4)
        dist = round(float(sa.distToShape(sb)[0]), 3)
        collisions[f"{na}__vs__{nb}"] = {"overlap_mm3": vol, "min_dist_mm": dist}
        print(f"  {na:28s} vs {nb:28s}: overlap={vol:7.4f} mm3  min_dist={dist:6.3f} mm")

    eb_nom = refs["Ref_BTT_Eddy_Duo_Cased_Nom"].BoundBox
    coil_y_center = -8.90 + (b2.Y_EDDY_FACE - (-17.80))
    y_offset_noz = round(coil_y_center - bt.Y_A4T_FIL, 2)

    report = {
        "revision": "AD5M_Trident_Xol_Carriage_R4",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "datums_mm": {
            "Z_SHELF": Z_SHELF,
            "Z_BOT": Z_BOT,
            "Z_STEM_TOP": Z_STEM_TOP,
            "Y_WING_FRONT": Y_WING_FRONT,
            "Y_STEM_FRONT_FACE2": Y_STEM_FRONT,
            "Y_BACK": Y_BACK,
            "eddy_x_offset": 0.0,
            "eddy_y_offset_approx": y_offset_noz,
            "eddy_rear_ymax": round(eb_nom.YMax, 2),
        },
        "parts": {
            "Xol_Carriage_BackwardsEddy_R4": {
                "valid": bool(xol_w.isValid()),
                "main_solids": len(xol_w.Solids),
                "print_comp_solids": len(xol_print_comp.Solids),
                "volume_mm3": round(float(xol_w.Volume), 2),
            },
            "Xol_Eddy_Mount_RearCased_R4": {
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
    print(f"\nBUILD_R4_OK in {report['elapsed_s']}s | mount_vol={mnt_w.Volume:.1f} mm3 | eddy_y_offset={y_offset_noz:+.2f} mm")


if __name__ == "__main__":
    main()
