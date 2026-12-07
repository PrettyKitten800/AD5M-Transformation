"""Build AD5M Trident Xol-Carriage R3 (All M3x4.6x5.7 Heat-Set Inserts) + Backwards Cased Eddy Mount R3.

Append-only revision (`outputs/AD5M_Trident_Xol_Carriage_R3/`) upgrading R2:
- Replaces ALL 4 rear captive M3 hex-nut pockets on Xol-Carriage with rear-entry
  Ø4.00 mm heat-set insert bores sized for M3x4.6x5.7 inserts (9/9 bores uniform):
  * Upper cowling mounts (X=±15.50, Y_print=-13.53): Ø4.00 x 6.40 mm (Z=3.0..9.4)
    behind the 3.00 mm front pull-out shoulder (Ø3.50 clearance) + upstream Ø6.30
    rear insertion tunnel preserved.
  * Lower cowling tabs (X=±16.25, Y_print=+29.77): adds a 1.40 mm rear Ø9.00 boss
    extension (Z=5.80..7.20 into open air) for a full Ø4.00 x 6.20 mm bore
    (Z=1.00..7.20) behind the 1.00 mm front pull-out shoulder (Ø3.50 clearance).
  * Front Eddy mount bores (X=±15.00, Z_world=336.50), bottom probe bores
    (X=±16.24), and rear top PCB boss (X=0.0): all Ø4.00 x 6.30 mm.
- Preserves R2's relieved center probe bay (|X|<=9.35 mm + 45-deg roof), shallow
  4.00 mm CAN cable channel, outer breakaway print support, and flat Z=0 print pose.
- Includes matching `Xol_Backwards_Eddy_Mount_PrintPose_R3` (flat on Z=0, 100%
  support-free, rear M3x20 Z-adjustment slots for cased Eddy Duo).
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

SRC_STEP = REPO / "reference" / "a4t_xol" / "Xol-Carriage_MGN12H_6mm_basic_belts.step"
OUT_DIR = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R3"


def convert_carriage_all_heatset() -> tuple[Part.Shape, list[Part.Shape]]:
    """Convert raw upstream Xol-Carriage STEP so ALL structural & accessory bores take M3x4.6x5.7 inserts."""
    raw = Part.read(str(SRC_STEP))
    solids = sorted(raw.Solids, key=lambda s: s.Volume, reverse=True)
    main = solids[0].copy()
    supports = [s.copy() for s in solids[1:]]

    plug_r = 2.42  # Slightly > 2.35 mm upstream Voron M3x5x4 bore radius for clean boolean fuse

    for sx in (-1.0, 1.0):
        # 1. Lower cowling tabs: (X=±16.25, Y_print=+29.77, upstream Z=0.0..5.80)
        # Extend rear boss +1.40 mm (Z=5.80..7.20, r=4.50 -> Ø9.00) so M3x4.6x5.7 seats flush behind 1.00 mm shoulder
        lx, ly = sx * 16.25, 29.77
        main = main.fuse(Part.makeCylinder(plug_r, 4.90, App.Vector(lx, ly, 0.95), App.Vector(0, 0, 1)))
        main = main.fuse(Part.makeCylinder(4.50, 2.00, App.Vector(lx, ly, 5.20), App.Vector(0, 0, 1)))
        # Ø3.50 front M3 clearance (Z=0.0..1.2) + Ø4.00 rear-entry heat-set bore (Z=1.00..7.20, 6.20 mm deep)
        main = main.cut(Part.makeCylinder(1.75, 2.00, App.Vector(lx, ly, -0.50), App.Vector(0, 0, 1)))
        main = main.cut(Part.makeCylinder(2.00, 6.70, App.Vector(lx, ly, 1.00), App.Vector(0, 0, 1)))

        # 2. Upper cowling mounts: (X=±15.50, Y_print=-13.53, upstream heat-set bore Z=3.00..9.40, depth 6.40 mm)
        # Plug r=2.35 bore, cut Ø3.50 front clearance (Z=0..3.2) + Ø4.00 rear-entry heat-set bore (Z=3.00..9.40)
        # Upstream Ø6.30 (r=3.15) rear soldering-iron access tunnel (Z=9.40..20.20) remains untouched!
        ux, uy = sx * 15.50, -13.53
        main = main.fuse(Part.makeCylinder(plug_r, 6.50, App.Vector(ux, uy, 2.95), App.Vector(0, 0, 1)))
        main = main.cut(Part.makeCylinder(1.75, 3.80, App.Vector(ux, uy, -0.50), App.Vector(0, 0, 1)))
        main = main.cut(Part.makeCylinder(2.00, 6.55, App.Vector(ux, uy, 3.00), App.Vector(0, 0, 1)))

        # 3. Bottom probe mounts: (X=±16.24, Y_print=17.7..22.1, Z_print=13.88) -> Ø4.00 x 6.30 mm
        px, pz = sx * 16.24, 13.88
        main = main.fuse(Part.makeCylinder(plug_r, 4.40, App.Vector(px, 17.70, pz), App.Vector(0, 1, 0)))
        main = main.cut(Part.makeCylinder(2.00, 6.80, App.Vector(px, 15.80, pz), App.Vector(0, 1, 0)))

    # 4. Rear top PCB boss: (X=0.0, Y_print=-24.35, Z_print=15.0..20.85) -> Ø4.00 x 6.30 mm
    main = main.fuse(Part.makeCylinder(2.80, 5.85, App.Vector(0.0, -24.35, 15.00), App.Vector(0, 0, 1)))
    main = main.cut(Part.makeCylinder(2.00, 6.65, App.Vector(0.0, -24.35, 14.55), App.Vector(0, 0, 1)))

    main = main.removeSplitter()
    if len(main.Solids) != 1 or not main.isValid():
        raise RuntimeError(f"Invalid heatset carriage base: solids={len(main.Solids)}, valid={main.isValid()}")

    return main, supports


def build_xol_carriage_r3() -> tuple[Part.Shape, Part.Shape, Part.Shape]:
    """Return (main_world, main_print, full_print_compound_with_supports)."""
    main_print, supports_print = convert_carriage_all_heatset()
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

    # 3. Two front-face M3x4.6x5.7 heat-set insert blind bores at (X=±15.00, Z=336.50, depth 6.30 mm)
    for sx in (-1.0, 1.0):
        cuts_w.append(
            Part.makeCylinder(
                2.00,
                6.80,
                App.Vector(sx * b2.EAR_X, b2.Y_XOL_FRONT - 0.50, b2.EAR_Z),
                App.Vector(0, 1, 0),
            )
        )

    for c in cuts_w:
        xol_w = xol_w.cut(c)
    xol_w = xol_w.removeSplitter()

    if len(xol_w.Solids) != 1 or not xol_w.isValid():
        raise RuntimeError(f"Invalid Xol_Carriage_R3 solid: solids={len(xol_w.Solids)}, valid={xol_w.isValid()}")

    main_r3_print = b2.world_to_xol_print(xol_w)

    # Keep only supports outside the relieved center probe bay
    kept_supports = []
    for sp in supports_print:
        sp_w = b2.xol_print_to_world(sp)
        ov = sp_w.common(Part.makeBox(19.0, 14.0, 30.0, App.Vector(-9.5, -17.5, 318.0)))
        if ov.Volume < 0.05:
            kept_supports.append(sp)

    comp_r3_print = Part.makeCompound([main_r3_print] + kept_supports)
    return xol_w, main_r3_print, comp_r3_print


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    xol_w, xol_print_main, xol_print_comp = build_xol_carriage_r3()
    mnt_w, mnt_print = b2.build_eddy_mount_r2()
    refs = b2.load_assembly_refs()

    # Export STEPs
    xol_print_comp.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_PrintPose_R3.step"))
    xol_w.exportStep(str(OUT_DIR / "Xol_Carriage_BackwardsEddy_AssemblyPose_R3.step"))
    mnt_print.exportStep(str(OUT_DIR / "Xol_Backwards_Eddy_Mount_PrintPose_R3.step"))
    mnt_w.exportStep(str(OUT_DIR / "Xol_Backwards_Eddy_Mount_AssemblyPose_R3.step"))

    # Export print-pose STLs
    for shape, name in [
        (xol_print_comp, "Xol_Carriage_BackwardsEddy_PrintPose_R3.stl"),
        (xol_print_main, "Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R3.stl"),
        (mnt_print, "Xol_Backwards_Eddy_Mount_PrintPose_R3.stl"),
    ]:
        MeshPart.meshFromShape(
            Shape=shape,
            LinearDeflection=0.05,
            AngularDeflection=0.15,
            Relative=False,
        ).write(str(OUT_DIR / name))

    # Export temporary assembly meshes for renderer
    asm_dir = OUT_DIR / "_asm_tmp"
    asm_dir.mkdir(exist_ok=True)
    for fn, (sh, ld, ad) in {
        "Xol_Carriage_R3.stl": (xol_w, 0.15, 0.30),
        "Eddy_Mount_R3.stl": (mnt_w, 0.08, 0.20),
        "Ref_BTT_Eddy_Duo_Cased_Nom.stl": (refs["Ref_BTT_Eddy_Duo_Cased_Nom"], 0.15, 0.30),
        "Ref_Bambu_X1C_Hotend.stl": (refs["Ref_Bambu_X1C_Hotend"], 0.15, 0.30),
        "Ref_MGN12H_X_Block.stl": (refs["Ref_MGN12H_X_Block"], 0.10, 0.25),
        "Ref_Eddy_CAN_Plug.stl": (refs["Ref_Eddy_CAN_Plug"], 0.10, 0.25),
        "A4T_Cowling.stl": (refs["A4T_Cowling"], 0.25, 0.40),
    }.items():
        MeshPart.meshFromShape(Shape=sh, LinearDeflection=ld, AngularDeflection=ad, Relative=False).write(str(asm_dir / fn))

    # Verify all heat-set bores (r=2.00) and zero remaining r=2.35 bores
    r200 = []
    r235 = []
    for f in xol_print_main.Faces:
        s = f.Surface
        if not hasattr(s, "Radius"):
            continue
        bb = f.BoundBox
        ax = s.Axis
        span = abs(ax.x) * bb.XLength + abs(ax.y) * bb.YLength + abs(ax.z) * bb.ZLength
        if span < 1.5:
            continue
        if abs(s.Radius - 2.00) < 0.03:
            r200.append((round(s.Center.x, 2), round(s.Center.y, 2), round(s.Center.z, 2), round(span, 2)))
        elif abs(s.Radius - 2.35) < 0.03:
            r235.append((round(s.Center.x, 2), round(s.Center.y, 2), round(s.Center.z, 2), round(span, 2)))
    print(f"Bore audit: r=2.00 (M3x4.6x5.7) count={len(r200)} | remaining r=2.35 count={len(r235)}")
    for b in r200:
        print("  r=2.00:", b)

    # Full collision matrix
    collisions = {}
    check_pairs = [
        ("Xol_Carriage_R3", xol_w, "Eddy_Mount_R3", mnt_w),
        ("Xol_Carriage_R3", xol_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Xol_Carriage_R3", xol_w, "Ref_BTT_Eddy_Duo_Cased_Lo15", refs["Ref_BTT_Eddy_Duo_Cased_Lo15"]),
        ("Xol_Carriage_R3", xol_w, "Ref_BTT_Eddy_Duo_Cased_Hi35", refs["Ref_BTT_Eddy_Duo_Cased_Hi35"]),
        ("Xol_Carriage_R3", xol_w, "Ref_Eddy_CAN_Plug", refs["Ref_Eddy_CAN_Plug"]),
        ("Xol_Carriage_R3", xol_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
        ("Xol_Carriage_R3", xol_w, "Ref_MGN12_X_Rail", refs["Ref_MGN12_X_Rail"]),
        ("Eddy_Mount_R3", mnt_w, "Ref_BTT_Eddy_Duo_Cased_Nom", refs["Ref_BTT_Eddy_Duo_Cased_Nom"]),
        ("Eddy_Mount_R3", mnt_w, "A4T_Cowling", refs["A4T_Cowling"]),
        ("Eddy_Mount_R3", mnt_w, "A4T_HE_Duct", refs["A4T_HE_Duct"]),
        ("Eddy_Mount_R3", mnt_w, "Ref_Bambu_X1C_Hotend", refs["Ref_Bambu_X1C_Hotend"]),
        ("Eddy_Mount_R3", mnt_w, "Ref_MGN12H_X_Block", refs["Ref_MGN12H_X_Block"]),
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
        "revision": "AD5M_Trident_Xol_Carriage_R3",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "heatset_spec": "M3x4.6x5.7 (bore Ø4.00 mm, 9/9 bores uniform on Xol_Carriage_R3; zero hex-nut pockets)",
        "bore_audit": {"r200_bores": r200, "remaining_r235": r235},
        "datums_mm": {
            "Y_XOL_FRONT": b2.Y_XOL_FRONT,
            "Y_EDDY_FACE": b2.Y_EDDY_FACE,
            "Y_MOUNT_FRONT": b2.Y_MOUNT_FRONT,
            "Z_NOZ": b2.Z_NOZ,
            "Z_EDDY_BOT_NOM": b2.Z_EDDY_BOT_NOM,
            "Z_EDDY_HOLE_NOM": b2.Z_EDDY_HOLE_NOM,
            "EAR_X": b2.EAR_X,
            "EAR_Z": b2.EAR_Z,
            "eddy_x_offset": 0.0,
            "eddy_y_offset_approx": y_offset_noz,
            "eddy_rear_ymax": round(eb_nom.YMax, 2),
        },
        "parts": {
            "Xol_Carriage_BackwardsEddy_R3": {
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
            "Xol_Backwards_Eddy_Mount_R3": {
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
    print(f"\nBUILD_R3_OK in {report['elapsed_s']}s | eddy_y_offset={y_offset_noz:+.2f} mm")


if __name__ == "__main__":
    main()
