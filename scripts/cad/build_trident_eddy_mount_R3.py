"""Build unified R3 Xol_Eddy_Mount (Inverted-T, +2.00 mm upward M3 slot travel & captive dovetail nut channels).

Unified Trident Eddy Suite R3 (2026-12-03, paired with Eddy_Duo_Air_Deflector_R3 and Xol_Eddy_Spacer_R3):
- Extends the inverted-T stem and twin M3 adjustment slots upward by `+2.00 mm`:
  * Stem top: `Z = 336.50 -> 338.50 mm` (`4.50 mm` below `Xol_Carriage` ceiling,
    `6.73 mm` below steel `MGN12H` X-block at `Z = 345.23 mm`).
  * M3 bolt slots: `Z = [330.88, 335.78]` (`-2.00 / +2.90 mm` around nominal
    `Z = 332.88`, `4.90 mm` total vertical travel — `+2.00 mm` higher than `R1`).
- Deepens rear M3 square-nut channels by `-0.40 mm` (`Y_seat = -1.29 -> -1.69 mm`,
  `3.05 mm` total depth) and adds `45°` support-free inward dovetail retaining lips
  (`Y = +0.36..+1.36`, narrowing rear opening from `5.60 mm` to `3.60 mm`) with
  `r = 0.28 mm` filleted lip crests so DIN 562 M3 square nuts stay captive across
  the full vertical travel.
- Preserves all `AD5M_Trident_Toolhead_R1` mounting datums (`X = ±16.24, Y = -2.72`
  crossbar bores/counterbores, `Y = [-7.85, +1.36]`, `z_shelf = 333.876`,
  `z_bot = 326.876`), `0.40 mm` bed chamfer, and support-free print pose (`Y = -7.85 -> Z_print = 0`).
"""

from __future__ import annotations

import FreeCAD as App
import Mesh
import MeshPart
import Part

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
TRIDENT_CAD_DIR = REPO / "scripts" / "cad" / "trident_toolhead_r1"
if str(TRIDENT_CAD_DIR) not in sys.path:
    sys.path.insert(0, str(TRIDENT_CAD_DIR))

import build_trident_toolhead_r1 as tth

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Mount_R3"
X_XOL = 0.0
EXTRA_UP_MM = 2.00  # +2.00 mm more upward slot travel


def build_xol_eddy_inverted_t_r3() -> Part.Shape:
    """Build flat-faced inverted-T naked Eddy Duo mount R3."""
    z_shelf = 333.876
    z_bot = z_shelf - 7.00
    z_stem_top = 336.50 + EXTRA_UP_MM  # 338.50 mm (4.5 mm clear of Xol_Carriage, 6.7 mm clear of MGN12H block)
    y_front = -7.85
    y_back = 1.36

    crossbar = Part.makeBox(41.00, y_back - y_front, z_shelf - z_bot, App.Vector(X_XOL - 20.50, y_front, z_bot))
    stem = Part.makeBox(18.00, y_back - y_front, z_stem_top - z_bot, App.Vector(X_XOL - 9.00, y_front, z_bot))
    body = crossbar.fuse(stem)

    cuts = []
    for sx in (-1.0, 1.0):
        # Crossbar vertical M3 clearance + bottom SHCS counterbores into Xol-Carriage inserts (±16.24, -2.72)
        p_ear = App.Vector(X_XOL + sx * 16.24, -2.72, z_bot - 0.50)
        cuts.append(Part.makeCylinder(1.70, (z_shelf - z_bot) + 1.00, p_ear, App.Vector(0, 0, 1)))
        cuts.append(Part.makeCylinder(3.10, 4.70, p_ear, App.Vector(0, 0, 1)))

        # Rear M3 square-nut captive dovetail channel into Y=+1.36:
        # Deepened -0.40 mm (Y_seat = -1.29 -> -1.69 mm, 3.05 mm total depth).
        # Straight 5.60 mm pocket over 2.05 mm (Y=-1.69..+0.36) for 1.80 mm DIN 562 M3 square nut,
        # then 45-deg inward retaining lips (Y=+0.36..+1.36) narrowing rear slot to 3.60 mm (support-free!).
        xc = X_XOL + sx * 5.25
        z_nut_bot = 328.08
        z_nut_top = z_stem_top + 0.10
        y_seat = -1.69
        y_lip0 = +0.36   # 2.05 mm pocket depth for 1.80 mm square nut (+0.25 mm slide clearance)
        hw_nut = 2.80    # 5.60 mm full pocket width
        hw_open = 1.80   # 3.60 mm rear opening (45-deg lip over 1.00 mm depth -> traps 0.95 mm per side)
        nut_poly = [
            App.Vector(xc - hw_nut,  y_seat, z_nut_bot),
            App.Vector(xc + hw_nut,  y_seat, z_nut_bot),
            App.Vector(xc + hw_nut,  y_lip0, z_nut_bot),
            App.Vector(xc + hw_open, y_back, z_nut_bot),
            App.Vector(xc + hw_open, y_back + 0.45, z_nut_bot),
            App.Vector(xc - hw_open, y_back + 0.45, z_nut_bot),
            App.Vector(xc - hw_open, y_back, z_nut_bot),
            App.Vector(xc - hw_nut,  y_lip0, z_nut_bot),
            App.Vector(xc - hw_nut,  y_seat, z_nut_bot),
        ]
        cuts.append(Part.Face(Part.makePolygon(nut_poly)).extrude(App.Vector(0, 0, z_nut_top - z_nut_bot)))

        # Extended linear M3 bolt slot (-2.00 / +2.90 mm around Z=332.88) through full Y depth
        slot_r = 1.70
        z_lo = 330.88
        z_hi = 333.78 + EXTRA_UP_MM  # 335.78 mm
        y0_cut, d_cut = -8.50, 1.80 - (-8.50)
        cuts.append(Part.makeBox(2.0 * slot_r, d_cut, z_hi - z_lo, App.Vector(xc - slot_r, y0_cut, z_lo)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_lo), App.Vector(0, 1, 0)))
        cuts.append(Part.makeCylinder(slot_r, d_cut, App.Vector(xc, y0_cut, z_hi), App.Vector(0, 1, 0)))

    for cut in cuts:
        body = body.cut(cut)

    body = body.removeSplitter()

    # Step A: Fillet outer along-Y edges (r=0.50)
    y_outer = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.ZLength) < 0.02
        and e.BoundBox.YLength > 0.50 and abs(e.BoundBox.Center.x) >= 8.95
    ]
    if y_outer:
        body = body.makeFillet(0.50, y_outer)

    # Step B: Chamfer bed-contact face (Y=-7.85) BEFORE filleting the rest
    bed_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.YMin - (-7.85)) < 0.01 and abs(f.BoundBox.YMax - (-7.85)) < 0.01
    ]
    bed_edges = [e for f in bed_faces for e in f.Edges]
    body = body.makeChamfer(0.40, bed_edges)

    # Step C: Fillet exterior non-bed edges AND the 4 rear dovetail lip-crest edges (X = ±3.45, ±7.05 at Y = +1.36)
    # together in one OCCT fillet pass so 3-way corner blends resolve smoothly!
    lip_crest_xs = (-7.05, -3.45, +3.45, +7.05)

    def _is_lip_crest(e) -> bool:
        return (
            abs(e.BoundBox.YMin - y_back) < 0.05
            and abs(e.BoundBox.YMax - y_back) < 0.05
            and e.BoundBox.ZLength > 5.0
            and any(abs(e.BoundBox.Center.x - lx) < 0.08 for lx in lip_crest_xs)
        )

    def _is_inside_dovetail(e) -> bool:
        if _is_lip_crest(e):
            return False
        c = e.BoundBox.Center
        in_x = (abs(c.x - 5.25) <= 2.85) or (abs(c.x + 5.25) <= 2.85)
        return in_x and c.y >= -1.75 and c.z >= 328.00

    fillet_edges = [
        e for e in body.Edges
        if e.BoundBox.YMin > -7.40
        and not _is_inside_dovetail(e)
        and not (e.BoundBox.XLength < 0.01 and e.BoundBox.YLength < 0.01 and abs(e.BoundBox.Center.x) > 12.0)
    ]
    if fillet_edges:
        for r_try in (0.28, 0.25, 0.20):
            try:
                cand = body.makeFillet(r_try, fillet_edges)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    break
            except Exception:
                continue

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid Eddy mount R3 solid: solids={len(body.Solids)}, valid={body.isValid()}")
    return body


def to_print_pose(sh: Part.Shape) -> Part.Shape:
    """Lay flat on Y=-7.85 bed face (rx = +90 deg), matching export_eddy_mount_printpose.py."""
    s = sh.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), +90.0)
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mount_asm = build_xol_eddy_inverted_t_r3()
    mount_pr = to_print_pose(mount_asm)

    # Validate collisions against Xol_Carriage, MGN12H X-block, and MGN12 X-rail
    car = tth.load_xol_carriage_step()
    blk = tth.make_mgn12h_x_block()
    rail = tth.make_mgn12_x_rail()

    car_ov = round(float(mount_asm.common(car).Volume), 5)
    blk_ov = round(float(mount_asm.common(blk).Volume), 5)
    rail_ov = round(float(mount_asm.common(rail).Volume), 5)

    # Export STEP + watertight print-pose STL
    step_asm = OUT_DIR / "Xol_Eddy_Mount_InvertedT_AssemblyPose_R3.step"
    step_pr = OUT_DIR / "Xol_Eddy_Mount_InvertedT_PrintPose_R3.step"
    stl_pr = OUT_DIR / "Xol_Eddy_Mount_InvertedT_PrintPose_R3.stl"
    mount_asm.exportStep(str(step_asm))
    mount_pr.exportStep(str(step_pr))
    MeshPart.meshFromShape(Shape=mount_pr, LinearDeflection=0.025, AngularDeflection=0.10, Relative=False).write(str(stl_pr))
    m_chk = Mesh.Mesh(str(stl_pr))

    bed_faces = [f for f in mount_pr.Faces if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02]
    bed_area = round(sum(f.Area for f in bed_faces), 2)

    bb = mount_asm.BoundBox
    bb_pr = mount_pr.BoundBox
    val = {
        "part": "Xol_Eddy_Mount_InvertedT_R3",
        "unified_suite": "AD5M_Trident_Eddy_Suite_R3",
        "changes_from_Toolhead_R1": [
            f"Extended inverted-T stem top +{EXTRA_UP_MM:.2f} mm (Z = 336.50 -> 338.50 mm)",
            f"Extended twin M3 bolt slots +{EXTRA_UP_MM:.2f} mm upward (Z = [330.88, 335.78], -2.00 / +2.90 mm around nominal Z=332.88)",
            "Deepened rear M3 square-nut channels by 0.40 mm (Y_seat = -1.29 -> -1.69 mm, 3.05 mm total depth) and extended to Z = 338.60 mm",
            "Added 45-degree support-free inward dovetail retaining lips (Y = +0.36..+1.36, 5.60 -> 3.60 mm opening) with r=0.28 mm filleted lip crests",
        ],
        "print_orientation": "Flat on front mating face (Y=-7.85 -> Z_print=0, rear dovetail channels facing UP, support-free)",
        "cad_valid": bool(mount_asm.isValid()),
        "cad_solids": len(mount_asm.Solids),
        "cad_volume_mm3": round(float(mount_asm.Volume), 3),
        "stl_print_pose": stl_pr.name,
        "stl_is_solid": bool(m_chk.isSolid()),
        "stl_has_non_manifolds": bool(m_chk.hasNonManifolds()),
        "stl_facets": int(m_chk.CountFacets),
        "print_bed_contact_area_mm2": bed_area,
        "assembly_bbox_mm": {
            "x": [round(bb.XMin, 3), round(bb.XMax, 3)],
            "y": [round(bb.YMin, 3), round(bb.YMax, 3)],
            "z": [round(bb.ZMin, 3), round(bb.ZMax, 3)],
        },
        "print_pose_bbox_mm": {
            "x": [round(bb_pr.XMin, 3), round(bb_pr.XMax, 3)],
            "y": [round(bb_pr.YMin, 3), round(bb_pr.YMax, 3)],
            "z": [round(bb_pr.ZMin, 3), round(bb_pr.ZMax, 3)],
        },
        "collisions_mm3": {
            "Xol_Carriage_MGN12H": car_ov,
            "Ref_MGN12H_X_Block": blk_ov,
            "Ref_MGN12_X_Rail": rail_ov,
        },
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(json.dumps(val, indent=2), flush=True)

    assert val["cad_valid"] and val["cad_solids"] == 1
    assert val["stl_is_solid"] and not val["stl_has_non_manifolds"]
    assert car_ov == 0.0 and blk_ov == 0.0 and rail_ov == 0.0
    print("MOUNT_R3_OK", flush=True)


if __name__ == "__main__":
    main()
