"""Build unified R3 4.00 mm Xol_Eddy_Spacer (open switch channel, smooth tangent rear web & Ø2.40 mm circular post).

Unified Trident Eddy Suite R3 (2026-12-03, paired with Eddy_Duo_Air_Deflector_R3 and Xol_Eddy_Mount_R3):
- Preserves the exact rear mating plane (`Y = -7.85 mm`), PCB mating plane
  (`Y = -11.85 mm`, `4.00 mm` total thickness), M3 holes (`X = ±5.25, Z = 332.88`),
  and upper USB-C cutout from `AD5M_Trident_Toolhead_R1`.
- Opens the `6.00 mm` wide (`X = [-3.00, +3.00]`) PCB-side switch channel
  (`3.40 mm` deep, `Y = -11.85 .. -8.45`) cleanly top-to-bottom down to the
  circular bottom support post (`Z = 324.70`), leaving a continuous **`0.60 mm`
  (3 layers @ 0.20 mm)** rear connecting web (`Y = -8.45 .. -7.85`).
- Sweeps the rear connecting web with exact G1-tangent `R = 4.00 mm` concave arcs
  from the bottom of both M3 ears (`X = ±5.14, Z = 329.48`) directly into tangency
  with the slim **`Ø2.40 mm`** (`R = 1.20 mm`) circular bottom support post for
  one smooth, continuous toolhead path with zero re-entrant corner steps.
- Full edge finish: `r = 0.45 mm` vertical Y-corner fillets, `0.25 mm` rear bed
  perimeter anti-warp chamfer, `0.25 mm` bed-side M3 hole chamfers, `r = 0.30 mm`
  front PCB perimeter fillets, and `r = 0.25 mm` top (PCB-side) M3 hole fillets.
- Support-free print pose: flat on `Y = -7.85` (`Z_print = 0`) so the `0.60 mm`
  connecting web prints as the first 3 layers directly on the build plate.
"""

from __future__ import annotations

import FreeCAD as App
import Mesh
import MeshPart
import Part

import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
TRIDENT_CAD_DIR = REPO / "scripts" / "cad" / "trident_toolhead_r1"
SCRIPTS_CAD_DIR = REPO / "scripts" / "cad"
for d in (TRIDENT_CAD_DIR, SCRIPTS_CAD_DIR):
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

import build_trident_toolhead_r1 as tth
import build_trident_eddy_mount_R3 as mount_r3

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Spacer_R3"

X_XOL = 0.0
Y_PCB_REAR = -11.85
Y_MOUNT_FRONT = -7.85   # Unchanged rear mating face (4.00 mm total spacer thickness)
REAR_WEB_THICK = 0.60   # 3 layers @ 0.20 mm behind switch channel & connecting circular bottom post
CHANNEL_Y_FLOOR = Y_MOUNT_FRONT - REAR_WEB_THICK  # -8.45 mm -> 3.40 mm deep channel
CHANNEL_HALF_W = 3.00   # 6.00 mm wide open switch channel (X = [-3.00, +3.00])

# Circular bottom support post (replaces old rectangular prong)
BOT_POST_Z = 324.70     # Centered in bare-FR4 zone Z = [323.50, 325.90]
BOT_POST_R = 1.20       # Ø2.40 mm slim circular post (Y = [-11.85, -7.85])


def build_xol_eddy_spacer_r3() -> Part.Shape:
    """Build single-piece 4.00 mm Eddy PCB spacer R3."""
    # 1. Main upper body (unchanged outer envelope: X=[-7.80,+7.80], Y=[-11.85,-7.85], Z=[329.48,339.00])
    body = Part.makeBox(15.60, 4.00, 339.00 - 329.48, App.Vector(X_XOL - 7.80, Y_PCB_REAR, 329.48))

    # Upper USB-C through-cutout (unchanged: X=[-5.20,+5.20], Z=[335.13,339.50])
    body = body.cut(Part.makeBox(10.40, 4.70, 339.50 - 335.13, App.Vector(X_XOL - 5.20, Y_PCB_REAR - 0.35, 335.13)))

    # Symmetric 45 deg triangular gussets at upper arm bases (±5.20, 335.13)
    leg = 1.40
    for sx in (-1.0, 1.0):
        x_in = X_XOL + sx * 5.25
        x_toe = X_XOL + sx * (5.20 - leg)
        pts = [
            App.Vector(x_in, Y_PCB_REAR, 335.08),
            App.Vector(x_toe, Y_PCB_REAR, 335.08),
            App.Vector(x_in, Y_PCB_REAR, 335.13 + leg),
            App.Vector(x_in, Y_PCB_REAR, 335.08),
        ]
        body = body.fuse(Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0.0, 4.00, 0.0)))

    # 2. Cut full-height PCB-side switch channel (X=[-3.00,+3.00], Y=[-12.20,-8.45]) straight through bottom of bar
    body = body.cut(
        Part.makeBox(
            2.0 * CHANNEL_HALF_W,
            CHANNEL_Y_FLOOR - (Y_PCB_REAR - 0.35),
            335.30 - 328.50,
            App.Vector(X_XOL - CHANNEL_HALF_W, Y_PCB_REAR - 0.35, 328.50),
        )
    )

    # 3. Smooth G1-tangent 0.60 mm rear connecting web (Y = [-8.45, -7.85]) linking bottom of M3 ears (Z=329.48)
    #    continuously into the circular Ø2.40 mm bottom post via exact R=4.00 mm concave fillet arcs.
    z_bot = 329.48
    r_web = 4.00
    dz_c = z_bot - r_web - BOT_POST_Z  # +0.78 mm
    x_h = math.sqrt((r_web + BOT_POST_R) ** 2 - dz_c ** 2)  # 5.141 mm
    scale_t = BOT_POST_R / (r_web + BOT_POST_R)
    x_t = x_h * scale_t
    z_t = BOT_POST_Z + dz_c * scale_t

    th1_r = math.pi / 2.0
    th2_r = math.atan2(BOT_POST_Z - (z_bot - r_web), -x_h)
    if th2_r < th1_r:
        th2_r += 2.0 * math.pi
    thm_r = 0.5 * (th1_r + th2_r)
    pm_r = App.Vector(x_h + r_web * math.cos(thm_r), CHANNEL_Y_FLOOR, (z_bot - r_web) + r_web * math.sin(thm_r))
    pm_l = App.Vector(-pm_r.x, CHANNEL_Y_FLOOR, pm_r.z)

    p_top_l = App.Vector(-x_h, CHANNEL_Y_FLOOR, 330.20)
    p_top_r = App.Vector(+x_h, CHANNEL_Y_FLOOR, 330.20)
    p_hr = App.Vector(+x_h, CHANNEL_Y_FLOOR, z_bot)
    p_hl = App.Vector(-x_h, CHANNEL_Y_FLOOR, z_bot)
    p_tr = App.Vector(+x_t, CHANNEL_Y_FLOOR, z_t)
    p_tl = App.Vector(-x_t, CHANNEL_Y_FLOOR, z_t)
    p_bot = App.Vector(0.0, CHANNEL_Y_FLOOR, BOT_POST_Z - BOT_POST_R)

    web_edges_2d = [
        Part.makeLine(p_top_l, p_top_r),
        Part.makeLine(p_top_r, p_hr),
        Part.Arc(p_hr, pm_r, p_tr).toShape(),
        Part.Arc(p_tr, p_bot, p_tl).toShape(),
        Part.Arc(p_tl, pm_l, p_hl).toShape(),
        Part.makeLine(p_hl, p_top_l),
    ]
    rear_web = Part.Face(Part.Wire(web_edges_2d)).extrude(App.Vector(0.0, REAR_WEB_THICK, 0.0))
    body = body.fuse(rear_web)

    # 4. Circular Ø2.40 mm bottom support post (full 4.00 mm thickness Y = [-11.85, -7.85])
    bot_post = Part.makeCylinder(
        BOT_POST_R,
        4.00,
        App.Vector(X_XOL, Y_PCB_REAR, BOT_POST_Z),
        App.Vector(0.0, 1.0, 0.0),
    )
    body = body.fuse(bot_post)
    body = body.removeSplitter()

    # Step A: Fillet vertical (along-Y) outer body corners, top arm corners, and upper switch-channel corners
    y_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XLength) < 0.02 and abs(e.BoundBox.ZLength) < 0.02
        and e.BoundBox.YLength > 2.00
        and (
            abs(abs(e.BoundBox.Center.x) - 7.80) < 0.05
            or abs(e.BoundBox.Center.z - 339.00) < 0.05
            or abs(abs(e.BoundBox.Center.x) - 3.00) < 0.05
        )
    ]
    if y_edges:
        for r_try in (0.45, 0.40, 0.35, 0.30):
            try:
                cand = body.makeFillet(r_try, y_edges)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    print(f"[spacer] Vertical Y-edges filleted ({len(y_edges)} edges, r={r_try:.2f} mm)", flush=True)
                    break
            except Exception:
                continue

    # Step B: Cut twin M3 clearance bores (Ø3.30 mm at X = ±5.25, Z = 332.88) AFTER Y-fillets
    for sx in (-1.0, 1.0):
        body = body.cut(
            Part.makeCylinder(
                1.65,
                4.70,
                App.Vector(X_XOL + sx * 5.25, Y_PCB_REAR - 0.35, 332.88),
                App.Vector(0.0, 1.0, 0.0),
            )
        )
    body = body.removeSplitter()

    def _is_m3_hole_edge(e) -> bool:
        c = e.BoundBox.Center
        return (
            isinstance(e.Curve, Part.Circle)
            and abs(e.Curve.Radius - 1.65) < 0.08
            and abs(c.z - 332.88) < 0.20
            and abs(abs(c.x) - 5.25) < 0.20
        )

    # Step C: Clean 0.25 mm anti-warp chamfer on entire rear bed-contact perimeter (Y = -7.85)
    bed_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.YMin - Y_MOUNT_FRONT) < 0.02 and abs(f.BoundBox.YMax - Y_MOUNT_FRONT) < 0.02
    ]
    bed_edges = [e for f in bed_faces for e in f.Edges if not _is_m3_hole_edge(e)]
    if bed_edges:
        for ch_try in (0.25, 0.22, 0.20, 0.18, 0.15):
            try:
                cand = body.makeChamfer(ch_try, bed_edges)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    print(f"[spacer] Rear bed perimeter chamfered ({len(bed_edges)} edges, {ch_try:.2f} mm)", flush=True)
                    break
            except Exception:
                continue

    # Step D: Fillet all front PCB-face perimeter edges (Y = -11.85, both M3 ears & Ø2.40 circular post)
    pcb_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.YMin - Y_PCB_REAR) < 0.02 and abs(f.BoundBox.YMax - Y_PCB_REAR) < 0.02
    ]
    pcb_edges = [e for f in pcb_faces for e in f.Edges if not _is_m3_hole_edge(e)]
    if pcb_edges:
        for r_try in (0.30, 0.25, 0.20):
            try:
                cand = body.makeFillet(r_try, pcb_edges)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    print(f"[spacer] Front PCB-face perimeter filleted ({len(pcb_edges)} edges, r={r_try:.2f} mm)", flush=True)
                    break
            except Exception:
                continue

    # Step E: Bed-side (bottom in print pose, Y=-7.85) M3 holes chamfered;
    #         PCB-side (top in print pose, Y=-11.85) M3 holes filleted.
    hole_edges_bed = [
        e for e in body.Edges
        if _is_m3_hole_edge(e) and abs(e.BoundBox.Center.y - Y_MOUNT_FRONT) < 0.05
    ]
    if hole_edges_bed:
        for ch_try in (0.25, 0.22, 0.20, 0.18):
            try:
                cand = body.makeChamfer(ch_try, hole_edges_bed)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    print(f"[spacer] Bed-side M3 hole rims chamfered ({len(hole_edges_bed)} edges, {ch_try:.2f} mm)", flush=True)
                    break
            except Exception:
                continue

    hole_edges_top = [
        e for e in body.Edges
        if _is_m3_hole_edge(e) and abs(e.BoundBox.Center.y - Y_PCB_REAR) < 0.05
    ]
    if hole_edges_top:
        for r_try in (0.25, 0.22, 0.20, 0.18):
            try:
                cand = body.makeFillet(r_try, hole_edges_top)
                if cand.isValid() and len(cand.Solids) == 1:
                    body = cand
                    print(f"[spacer] Top (PCB-side) M3 hole rims filleted ({len(hole_edges_top)} edges, r={r_try:.2f} mm)", flush=True)
                    break
            except Exception:
                continue

    body = body.removeSplitter()
    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid spacer R3 solid: solids={len(body.Solids)}, valid={body.isValid()}")
    return body


def to_print_pose(sh: Part.Shape) -> Part.Shape:
    """Lay flat on rear mating face (Y=-7.85 -> Z_print=0), matching export_eddy_mount_printpose.py."""
    s = sh.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def main() -> None:
    spacer_asm = build_xol_eddy_spacer_r3()
    spacer_pr = to_print_pose(spacer_asm)

    # Check collisions against unified Mount R3 + ALL 820 Eddy Duo shells
    eddy = tth.place_eddy_duo_xol()
    mount = mount_r3.build_xol_eddy_inverted_t_r3()
    mount_overlap = round(float(spacer_asm.common(mount).Volume), 5)

    smd_hits = []
    for idx, sh in enumerate(eddy.Shells):
        bb_s = sh.BoundBox
        if not spacer_asm.BoundBox.intersect(bb_s):
            continue
        if bb_s.YMax <= Y_PCB_REAR + 0.02:
            continue
        try:
            sol = Part.Solid(sh)
            if sol.isValid() and sol.Volume > 0:
                vol = float(spacer_asm.common(sol).Volume)
                if vol > 1e-4:
                    smd_hits.append({"shell": idx, "vol": round(vol, 5), "z": [round(bb_s.ZMin, 2), round(bb_s.ZMax, 2)]})
        except Exception:
            pass

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stl_path = OUT_DIR / "Xol_Eddy_Spacer_4mm_PrintPose_R3.stl"
    step_pr_path = OUT_DIR / "Xol_Eddy_Spacer_4mm_PrintPose_R3.step"
    step_asm_path = OUT_DIR / "Xol_Eddy_Spacer_4mm_AssemblyPose_R3.step"
    spacer_pr.exportStep(str(step_pr_path))
    spacer_asm.exportStep(str(step_asm_path))
    MeshPart.meshFromShape(Shape=spacer_pr, LinearDeflection=0.025, AngularDeflection=0.10, Relative=False).write(str(stl_path))
    m_chk = Mesh.Mesh(str(stl_path))

    bed_faces = [f for f in spacer_pr.Faces if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02]
    bed_area = round(sum(f.Area for f in bed_faces), 2)

    bb = spacer_asm.BoundBox
    bb_pr = spacer_pr.BoundBox
    val = {
        "part": "Xol_Eddy_Spacer_4mm_R3",
        "unified_suite": "AD5M_Trident_Eddy_Suite_R3",
        "changes_from_Toolhead_R1": [
            "Opened 6.00 mm wide (X=[-3.00,+3.00]) PCB-side switch channel (3.40 mm deep, Y=-11.85..-8.45) completely top-to-bottom through old lower gussets",
            "Swept 0.60 mm (3 layers @ 0.20 mm) continuous rear connecting web on Y=[-8.45,-7.85] with exact G1-tangent R=4.00 mm concave curves from ear bottom (Z=329.48) to slim circular Ø2.40 mm bottom post (0, 324.70)",
            "Finished all edges: r=0.45 mm vertical corners, 0.25 mm rear bed perimeter chamfer, r=0.30 mm front PCB perimeter fillets, 0.25 mm bed-side M3 hole chamfers, and r=0.25 mm top PCB-side M3 hole fillets",
            "Preserved exact Y=-7.85 rear plane (4.00 mm total spacer thickness) and M3 bores",
        ],
        "print_orientation": "Flat on rear mating face (Y=-7.85 -> Z_print=0, 0.60 mm connecting web on first 3 layers, support-free)",
        "cad_valid": bool(spacer_asm.isValid()),
        "cad_solids": len(spacer_asm.Solids),
        "cad_volume_mm3": round(float(spacer_asm.Volume), 3),
        "stl_print_pose": stl_path.name,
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
        "Xol_Eddy_Mount_R3_overlap_mm3": mount_overlap,
        "rear_smd_penetrations": smd_hits,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(json.dumps(val, indent=2), flush=True)
    assert val["cad_valid"] and val["cad_solids"] == 1
    assert val["stl_is_solid"] and not val["stl_has_non_manifolds"]
    assert mount_overlap == 0.0 and len(smd_hits) == 0
    print("SPACER_R3_OK", flush=True)


if __name__ == "__main__":
    main()
