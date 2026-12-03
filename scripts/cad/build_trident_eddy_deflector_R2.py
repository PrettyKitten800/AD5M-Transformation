"""Build AD5M Trident Toolhead drop-in Eddy Duo Air-Deflector Cover R2.

Revision R2 (from user FreeCAD 26.3 pin-annotation feedback on R1):
- Eliminates R1's Ø7.70 mm outer counterbore collars (`Face6` / `Face33`) completely.
- Replaces deep counterbores with shallow ~0.5 mm spot-face counterbores into
  the front chevron wall (`Y_CB_SEAT = -19.05 mm`: 0.51 mm deep at outer rim
  X=±8.20, 1.10 mm deep at bolt center X=±5.25), leaving the rear chevron face
  intact with zero breakthrough.
- Slims the twin rear M3 through-posts down to Ø5.30 mm (`R = 2.65 mm`,
  Ø3.30 mm M3 clearance bore -> 1.00 mm radial ABS/ASA wall) with matching slim
  45-degree underside print ramps (`|X| = [2.85, 7.65]`).
- Nearly doubles the central PCB switch clearance corridor from 2.80 mm (R1) to
  **5.20 mm wide (`X = [-2.60, +2.60]`) × 5.54 mm deep (`Y = -19.00 .. -13.46`)**
  across the entire switch & SMD zone!
- Fasteners: `2× M3×20` BHCS (recommended, 2.19 mm clear of nominal Bambu
  heatsink) or `2× M3×20` SHCS (0.84 mm clear of nominal heatsink).
- Preserves R1's support-free right-side-up print pose (`Z_BOT = 315.0` flat on
  `Z = 0`), chevron exhaust splitter, side air-curtain cheeks, and 0.0000 mm^3
  collisions across all neighbors + ±1.5 mm Z-slot adjustment range.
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
if str(TRIDENT_CAD_DIR) not in sys.path:
    sys.path.insert(0, str(TRIDENT_CAD_DIR))

import build_trident_toolhead_r1 as tth

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Deflector_R2"

# Core assembly datums (mm, AD5M_Trident_Toolhead_R1 coordinate frame)
X_CTR = 0.0
Y_PCB_FRONT = -13.46     # Exact flush datum against Eddy FR4 front face (0.000 mm^3 overlap)
Z_BOLT = 332.88
X_BOLT_HALF = 5.25

# Chevron V-wedge deflector dimensions
Z_BOT = 315.00           # 1.82 mm above Eddy horizontal coil PCB (Z_max = 313.18); flat print-bed face
Z_TOP = 349.00           # Covers Bambu heatsink fins (Z = 331..350)
HALF_W = 11.50           # 23.0 mm total width (>= 1.65 mm clear of A4T lower ducts X=±13.21)
Y_NOSE_FRONT = -21.20    # ~2.0 mm air gap behind Bambu heatsink rear face (Y = -22.89)
Y_TIP_FRONT = -18.90     # Wing tip front face (1.80 mm wing wall)
Y_TIP_REAR = -17.10      # 0.50 mm air gap in front of Xol_Carriage front face (Y = -16.60)
Y_NOSE_REAR = -19.00     # 2.20 mm wall at center nose; 5.54 mm clear of Eddy PCB (-13.46)

# R2 Slim M3 through-posts & shallow ~0.5 mm front spot-face counterbores (NO outer Ø7.70 collar!)
POST_R = 2.65            # Ø5.30 mm slim M3 post (1.00 mm radial wall around Ø3.30 bore -> 5.20 mm center switch corridor!)
Y_CB_SEAT = -19.05       # Shallow flat spot-face: 0.51 mm deep at outer rim (X=±8.20), 1.10 mm deep at X=±5.25
M3_CLEAR_R = 1.65        # Ø3.30 mm standard M3 clearance bore
M3_CB_R = 2.95           # Ø5.90 mm spot-face for M3 BHCS (Ø5.7) or SHCS (Ø5.5) head

# Side air-curtain cheeks (in open Xol_Carriage window Z = 324..340, |X| <= 10.35)
CHEEK_X_IN = 7.65        # 0.63 mm clear of Eddy PCB edge (X = ±7.02)
CHEEK_X_OUT = 9.35       # 1.70 mm wall thickness; 1.00 mm clear of Xol_Carriage legs (|X| >= 10.35)
CHEEK_Z_TOP = 338.00     # 2.26 mm below Xol_Carriage upper side leg (Z = 340.26)
CHEEK_Z_FLAT_BOT = 329.30


def _chevron_y_front(x_abs: float) -> float:
    return Y_NOSE_FRONT + (x_abs / HALF_W) * (Y_TIP_FRONT - Y_NOSE_FRONT)


def _chevron_y_rear(x_abs: float) -> float:
    return Y_NOSE_REAR + (x_abs / HALF_W) * (Y_TIP_REAR - Y_NOSE_REAR)


def _clean(sh: Part.Shape) -> Part.Shape:
    try:
        s = sh.removeSplitter()
        if s.isValid() and len(s.Solids) == 1:
            return s
    except Exception:
        pass
    return sh


def build_deflector_assembly_pose() -> Part.Shape:
    """Build the Eddy Duo Air-Deflector Cover R2 in assembly coordinates."""
    # 1. Main chevron V-wedge prism (Z_BOT .. Z_TOP)
    pts_xy = [
        App.Vector(0.0, Y_NOSE_FRONT, Z_BOT),
        App.Vector(+HALF_W, Y_TIP_FRONT, Z_BOT),
        App.Vector(+HALF_W, Y_TIP_REAR, Z_BOT),
        App.Vector(0.0, Y_NOSE_REAR, Z_BOT),
        App.Vector(-HALF_W, Y_TIP_REAR, Z_BOT),
        App.Vector(-HALF_W, Y_TIP_FRONT, Z_BOT),
        App.Vector(0.0, Y_NOSE_FRONT, Z_BOT),
    ]
    chevron = Part.Face(Part.makePolygon(pts_xy)).extrude(App.Vector(0.0, 0.0, Z_TOP - Z_BOT))

    # 2. Twin slim Ø5.30 mm M3 through-posts + matching slim 45-deg underside ramps + side cheeks
    additions = []
    for sx in (-1.0, 1.0):
        xb = X_CTR + sx * X_BOLT_HALF
        y_ch_rear = _chevron_y_rear(X_BOLT_HALF)  # -18.13 mm
        y_post_start = y_ch_rear - 0.80           # embedded cleanly into chevron wall

        # 2a. Slim Ø5.30 mm M3 through-post straight from chevron wall to PCB front face (-13.46)
        post = Part.makeCylinder(
            POST_R,
            Y_PCB_FRONT - y_post_start,
            App.Vector(xb, y_post_start, Z_BOLT),
            App.Vector(0.0, 1.0, 0.0),
        )
        additions.append(post)

        # 2b. Matching slim 45-degree underside print-support ramp (-Z side, right-side-up printing!)
        # Kept strictly inside |X| = [2.85, 7.65] -> leaves 5.70 mm clear width under the posts
        # and 5.20 mm clear width between the Ø5.30 posts (X = [-2.60, +2.60]) for the PCB switch!
        # Starts at (Y=-13.46, Z=330.80) sloping 45 deg down-and-forward:
        #   at Z=329.53 -> Y=-14.73 (0.54 mm clear of shell[232/632] Y=-14.19)
        #   at Z=328.67 -> Y=-15.59 (0.88 mm clear of shell[523/524] Y=-14.71)
        x_p0 = min(sx * (X_BOLT_HALF - 2.40), sx * (X_BOLT_HALF + 2.40))
        x_p1 = max(sx * (X_BOLT_HALF - 2.40), sx * (X_BOLT_HALF + 2.40))
        z_ramp_shoulder = 330.80
        dy_post = Y_PCB_FRONT - y_post_start
        z_ramp_bot = z_ramp_shoulder - dy_post  # ~325.3 mm (well above Xol_Carriage Z=323.54!)
        ramp_pts = [
            App.Vector(x_p0, y_post_start, Z_BOLT),
            App.Vector(x_p0, Y_PCB_FRONT, Z_BOLT),
            App.Vector(x_p0, Y_PCB_FRONT, z_ramp_shoulder),
            App.Vector(x_p0, y_post_start, z_ramp_bot),
            App.Vector(x_p0, y_post_start, Z_BOLT),
        ]
        ramp = Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(x_p1 - x_p0, 0.0, 0.0))
        additions.append(ramp)

        # 2c. Side air-curtain cheek sealing the PCB flank (|X| = [7.65, 9.35])
        xc0 = min(sx * CHEEK_X_IN, sx * CHEEK_X_OUT)
        xc1 = max(sx * CHEEK_X_IN, sx * CHEEK_X_OUT)
        y_cheek_front = _chevron_y_rear(CHEEK_X_IN) - 0.50
        dy_cheek = Y_PCB_FRONT - y_cheek_front
        z_cheek_tip_bot = CHEEK_Z_FLAT_BOT - dy_cheek
        cheek_pts = [
            App.Vector(xc0, y_cheek_front, CHEEK_Z_TOP),
            App.Vector(xc0, Y_PCB_FRONT, CHEEK_Z_TOP),
            App.Vector(xc0, Y_PCB_FRONT, CHEEK_Z_FLAT_BOT),
            App.Vector(xc0, y_cheek_front, z_cheek_tip_bot),
            App.Vector(xc0, y_cheek_front, CHEEK_Z_TOP),
        ]
        cheek = Part.Face(Part.makePolygon(cheek_pts)).extrude(App.Vector(xc1 - xc0, 0.0, 0.0))
        additions.append(cheek)

    body = chevron.multiFuse(additions)
    body = _clean(body)

    # 3. Trim rear flush at Y_PCB_FRONT and clip front strictly to the chevron V-planes
    rear_trim = Part.makeBox(40.0, 10.0, 60.0, App.Vector(-20.0, Y_PCB_FRONT, Z_BOT - 5.0))
    body = body.cut(rear_trim)

    front_cut_l = Part.Face(
        Part.makePolygon([
            App.Vector(0.0, Y_NOSE_FRONT, Z_BOT - 5.0),
            App.Vector(-HALF_W - 2.0, _chevron_y_front(HALF_W + 2.0), Z_BOT - 5.0),
            App.Vector(-HALF_W - 2.0, -30.0, Z_BOT - 5.0),
            App.Vector(0.0, -30.0, Z_BOT - 5.0),
            App.Vector(0.0, Y_NOSE_FRONT, Z_BOT - 5.0),
        ])
    ).extrude(App.Vector(0.0, 0.0, (Z_TOP - Z_BOT) + 10.0))
    front_cut_r = Part.Face(
        Part.makePolygon([
            App.Vector(0.0, Y_NOSE_FRONT, Z_BOT - 5.0),
            App.Vector(+HALF_W + 2.0, _chevron_y_front(HALF_W + 2.0), Z_BOT - 5.0),
            App.Vector(+HALF_W + 2.0, -30.0, Z_BOT - 5.0),
            App.Vector(0.0, -30.0, Z_BOT - 5.0),
            App.Vector(0.0, Y_NOSE_FRONT, Z_BOT - 5.0),
        ])
    ).extrude(App.Vector(0.0, 0.0, (Z_TOP - Z_BOT) + 10.0))
    body = body.cut(front_cut_l).cut(front_cut_r)
    body = _clean(body)

    # 4. Fillet exterior edges BEFORE drilling M3 holes (keeps hole rims sharp per cad-workflow)
    nose_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XMin) < 0.05 and abs(e.BoundBox.XMax) < 0.05
        and abs(e.BoundBox.YMin - Y_NOSE_FRONT) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if nose_edges:
        body = body.makeFillet(1.20, nose_edges)

    tip_edges = [
        e for e in body.Edges
        if abs(abs(e.BoundBox.Center.x) - HALF_W) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if tip_edges:
        body = body.makeFillet(0.55, tip_edges)

    inner_v_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XMin) < 0.05 and abs(e.BoundBox.XMax) < 0.05
        and abs(e.BoundBox.YMin - Y_NOSE_REAR) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if inner_v_edges:
        body = body.makeFillet(1.00, inner_v_edges)

    top_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_TOP) < 0.05 and abs(e.BoundBox.ZMax - Z_TOP) < 0.05
    ]
    if top_edges:
        try:
            body = body.makeFillet(0.45, top_edges)
        except Exception:
            pass

    bot_faces = [
        f for f in body.Faces
        if abs(f.BoundBox.ZMin - Z_BOT) < 0.02 and abs(f.BoundBox.ZMax - Z_BOT) < 0.02
    ]
    bot_edges = [e for f in bot_faces for e in f.Edges]
    if bot_edges:
        try:
            body = body.makeChamfer(0.15, bot_edges)
        except Exception:
            pass

    # 5. Cut twin Ø3.30 mm M3 clearance bores + shallow ~0.5 mm spot-face counterbores (Y_CB_SEAT = -19.05)
    # Because the counterbore is only 0.51..1.10 mm deep into the front chevron wall, NO rear collar is needed!
    cuts = []
    for sx in (-1.0, 1.0):
        xb = X_CTR + sx * X_BOLT_HALF
        # Through M3 clearance bore (Ø3.30 mm)
        cuts.append(
            Part.makeCylinder(
                M3_CLEAR_R,
                (Y_PCB_FRONT + 1.0) - (Y_NOSE_FRONT - 2.0),
                App.Vector(xb, Y_NOSE_FRONT - 2.0, Z_BOLT),
                App.Vector(0.0, 1.0, 0.0),
            )
        )
        # Shallow flat-seat spot-face counterbore (Ø5.90 mm down to Y_CB_SEAT = -19.05)
        cb_y0 = Y_NOSE_FRONT - 3.0
        cb_len = Y_CB_SEAT - cb_y0
        cb_cyl = Part.makeCylinder(
            M3_CB_R,
            cb_len,
            App.Vector(xb, cb_y0, Z_BOLT),
            App.Vector(0.0, 1.0, 0.0),
        )
        # Subtle 45-deg truncated teardrop top on the shallow spot-face for crisp support-free printing
        r = M3_CB_R
        rt = r / math.sqrt(2.0)
        z_cap = Z_BOLT + 3.20
        dx_cap = max(0.35, r * math.sqrt(2.0) - (z_cap - Z_BOLT))
        td_pts = [
            App.Vector(xb - rt, cb_y0, Z_BOLT + rt),
            App.Vector(xb - dx_cap, cb_y0, z_cap),
            App.Vector(xb + dx_cap, cb_y0, z_cap),
            App.Vector(xb + rt, cb_y0, Z_BOLT + rt),
            App.Vector(xb - rt, cb_y0, Z_BOLT + rt),
        ]
        cb_td = Part.Face(Part.makePolygon(td_pts)).extrude(App.Vector(0.0, cb_len, 0.0))
        cuts.append(cb_cyl.fuse(cb_td))

    for c in cuts:
        body = body.cut(c)

    body = _clean(body)
    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid deflector R2 solid: solids={len(body.Solids)}, valid={body.isValid()}")
    return body


def to_print_pose(sh: Part.Shape) -> Part.Shape:
    """Place right-side-up (Z_BOT flat on print bed Z=0) shifted to XMin=0, YMin=0, ZMin=0."""
    s = sh.copy()
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def load_bambu_hotend_direct() -> Part.Shape:
    """Load Bambu X1/P1 hotend STEP directly in AD5M_Trident_Toolhead_R1 coordinates."""
    raw = Part.read(str(REPO / "reference/Bambu_X1_hotend_CAD/Bambu_X1_P1_original_hotend_Jorge.STEP"))
    sh = Part.makeCompound(raw.Solids)
    sh.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(1.0, 0.0, 0.0), 90.0)
    mat = App.Matrix()
    mat.scale(1.0, 1.0, 47.50 / sh.BoundBox.ZLength)
    sh = sh.transformGeometry(mat)
    bb = sh.BoundBox
    sh.translate(App.Vector(-14.25 - bb.XMin, -38.59 - bb.YMin, 309.59 - bb.ZMin))
    return sh


def check_overlap_vol(a: Part.Shape, b: Part.Shape) -> float:
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    common = a.common(b)
    return round(float(common.Volume), 5)


def check_eddy_shells_overlap(deflector: Part.Shape, eddy: Part.Shape) -> dict:
    """Check deflector against EVERY individual shell in Ref_BTT_Eddy_Duo (PCB + all SMDs)."""
    hits = []
    min_dist = 1e9
    for idx, sh in enumerate(eddy.Shells):
        bb = sh.BoundBox
        if not deflector.BoundBox.intersect(bb):
            continue
        d = deflector.distToShape(sh)[0]
        if d < min_dist:
            min_dist = d
        vol = 0.0
        try:
            sol = Part.Solid(sh)
            if sol.isValid() and sol.Volume > 0:
                vol = float(deflector.common(sol).Volume)
        except Exception:
            pass
        if vol > 1e-4 or (d < 1e-3 and bb.YMin < Y_PCB_FRONT - 0.02):
            hits.append({
                "shell_index": idx,
                "overlap_mm3": round(vol, 5),
                "min_dist_mm": round(d, 4),
                "bbox": {
                    "x": [round(bb.XMin, 2), round(bb.XMax, 2)],
                    "y": [round(bb.YMin, 2), round(bb.YMax, 2)],
                    "z": [round(bb.ZMin, 2), round(bb.ZMax, 2)],
                },
            })
    return {
        "smd_or_pcb_penetrations": hits,
        "count": len(hits),
        "min_dist_mm": round(min_dist, 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Building Eddy Duo Air-Deflector Cover R2 (shallow 0.5mm counterbores + slim Ø5.3mm posts)...", flush=True)

    deflector_asm = build_deflector_assembly_pose()
    deflector_print = to_print_pose(deflector_asm)

    # Export STEP files
    step_asm_path = OUT_DIR / "Eddy_Duo_Air_Deflector_AssemblyPose_R2.step"
    step_print_path = OUT_DIR / "Eddy_Duo_Air_Deflector_PrintPose_R2.step"
    deflector_asm.exportStep(str(step_asm_path))
    deflector_print.exportStep(str(step_print_path))

    # Export fine watertight STL in print pose
    stl_print_path = OUT_DIR / "Eddy_Duo_Air_Deflector_PrintPose_R2.stl"
    mesh = MeshPart.meshFromShape(
        Shape=deflector_print,
        LinearDeflection=0.025,
        AngularDeflection=0.10,
        Relative=False,
    )
    mesh.write(str(stl_print_path))

    # Reload STL with Mesh to verify watertightness & manifold
    m_check = Mesh.Mesh(str(stl_print_path))
    stl_is_solid = bool(m_check.isSolid())
    stl_has_non_manifolds = bool(m_check.hasNonManifolds())
    stl_facets = int(m_check.CountFacets)
    stl_vol = round(float(m_check.Volume), 3)
    cad_vol = round(float(deflector_asm.Volume), 3)
    vol_delta_pct = round(abs(stl_vol - cad_vol) / max(cad_vol, 1e-6) * 100.0, 4)

    # Load all neighboring reference parts for full collision & clearance validation
    print("Loading surrounding A4T/Xol assembly references for collision checks...", flush=True)
    hotend = load_bambu_hotend_direct()
    cowling = tth.load_a4t_cowling_m3x45()
    carriage = tth.load_xol_carriage_step()
    eddy = tth.place_eddy_duo_xol()
    eddy_mount = tth.build_xol_eddy_inverted_t()
    eddy_spacer = tth.build_xol_eddy_spacer()

    neighbors = {
        "Ref_Bambu_X1C_Hotend": hotend,
        "A4T_Cowling": cowling,
        "Xol_Carriage_MGN12H": carriage,
        "Xol_Eddie_Module": eddy_mount,
        "Xol_Eddy_Spacer": eddy_spacer,
    }

    collisions_nom = {}
    for name, sh in neighbors.items():
        vol = check_overlap_vol(deflector_asm, sh)
        dist = round(float(deflector_asm.distToShape(sh)[0]), 4)
        collisions_nom[name] = {"overlap_mm3": vol, "min_dist_mm": dist}

    eddy_check = check_eddy_shells_overlap(deflector_asm, eddy)

    # Verify M3 BHCS (1.65 mm head) and SHCS (3.00 mm head) clear the nominal Bambu heatsink (Y=-22.89)!
    bhcs_head_front_y = round(Y_CB_SEAT - 1.65, 2)
    shcs_head_front_y = round(Y_CB_SEAT - 3.00, 2)
    heatsink_rear_y = round(float(hotend.BoundBox.YMax), 2)

    # Test shifted Z (-1.5 mm and +1.5 mm) to verify full Eddy slot adjustment range
    slot_range_checks = {}
    for dz in (-1.5, +1.5):
        shifted = deflector_asm.copy()
        shifted.translate(App.Vector(0.0, 0.0, dz))
        slot_range_checks[f"dz_{dz:+.1f}mm"] = {
            "Xol_Carriage_overlap_mm3": check_overlap_vol(shifted, carriage),
            "Xol_Carriage_min_dist_mm": round(float(shifted.distToShape(carriage)[0]), 4),
            "A4T_Cowling_overlap_mm3": check_overlap_vol(shifted, cowling),
            "A4T_Cowling_min_dist_mm": round(float(shifted.distToShape(cowling)[0]), 4),
            "Hotend_overlap_mm3": check_overlap_vol(shifted, hotend),
            "Hotend_min_dist_mm": round(float(shifted.distToShape(hotend)[0]), 4),
        }

    # Measure flat bed contact area on Z=0 in print pose
    bed_faces = [
        f for f in deflector_print.Faces
        if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02
    ]
    bed_area = round(sum(f.Area for f in bed_faces), 2)

    # Save FreeCAD Assembly document
    fcstd_path = OUT_DIR / "Eddy_Duo_Air_Deflector_Assembly_R2.FCStd"
    doc = App.newDocument("Eddy_Duo_Air_Deflector_Assembly_R2")
    for obj_name, sh in [
        ("Eddy_Air_Deflector_R2", deflector_asm),
        ("Ref_BTT_Eddy_Duo", eddy),
        ("Xol_Eddie_Module", eddy_mount),
        ("Xol_Eddy_Spacer", eddy_spacer),
        ("Ref_Bambu_X1C_Hotend", hotend),
        ("Xol_Carriage_MGN12H", carriage),
        ("A4T_Cowling", cowling),
    ]:
        obj = doc.addObject("Part::Feature", obj_name)
        obj.Shape = sh
    doc.recompute()
    doc.saveAs(str(fcstd_path))
    App.closeDocument(doc.Name)

    bb_asm = deflector_asm.BoundBox
    bb_pr = deflector_print.BoundBox

    validation = {
        "part": "Eddy_Duo_Air_Deflector_R2",
        "target_toolhead": "AD5M_Trident_Toolhead_R1",
        "changes_from_R1": [
            "Removed Ø7.70 mm outer counterbore collars completely",
            "Raised counterbore seat to Y=-19.05 mm (shallow 0.51 mm depth at outer rim, 1.10 mm at center)",
            "Slimmed twin M3 through-posts to Ø5.30 mm (Ø3.30 mm bore, 1.00 mm radial wall)",
            "Widened center PCB switch clearance corridor from 2.80 mm to 5.20 mm wide x 5.54 mm deep",
        ],
        "print_orientation": "Right-side-up (Z_BOT=315.0 flat on print bed Z=0, support-free)",
        "cad_valid": bool(deflector_asm.isValid()),
        "cad_solids": len(deflector_asm.Solids),
        "cad_volume_mm3": cad_vol,
        "stl_print_pose": stl_print_path.name,
        "stl_is_solid": stl_is_solid,
        "stl_has_non_manifolds": stl_has_non_manifolds,
        "stl_facets": stl_facets,
        "stl_volume_mm3": stl_vol,
        "stl_volume_delta_pct": vol_delta_pct,
        "print_bed_contact_area_mm2": bed_area,
        "assembly_bbox_mm": {
            "x": [round(bb_asm.XMin, 3), round(bb_asm.XMax, 3)],
            "y": [round(bb_asm.YMin, 3), round(bb_asm.YMax, 3)],
            "z": [round(bb_asm.ZMin, 3), round(bb_asm.ZMax, 3)],
        },
        "print_pose_bbox_mm": {
            "x": [round(bb_pr.XMin, 3), round(bb_pr.XMax, 3)],
            "y": [round(bb_pr.YMin, 3), round(bb_pr.YMax, 3)],
            "z": [round(bb_pr.ZMin, 3), round(bb_pr.ZMax, 3)],
        },
        "switch_corridor_mm": {
            "clear_x_range": [-round(X_BOLT_HALF - POST_R, 2), round(X_BOLT_HALF - POST_R, 2)],
            "clear_width_mm": round(2.0 * (X_BOLT_HALF - POST_R), 2),
            "clear_depth_at_center_mm": round(Y_PCB_FRONT - Y_NOSE_REAR, 2),
            "post_od_mm": round(2.0 * POST_R, 2),
        },
        "mounting_datums_mm": {
            "bolt_centers_x": [-X_BOLT_HALF, +X_BOLT_HALF],
            "bolt_center_z": Z_BOLT,
            "pcb_front_y": Y_PCB_FRONT,
            "cb_seat_y": Y_CB_SEAT,
            "cb_depth_outer_rim_mm": round(Y_CB_SEAT - _chevron_y_front(X_BOLT_HALF + M3_CB_R), 2),
            "cb_depth_center_mm": round(Y_CB_SEAT - _chevron_y_front(X_BOLT_HALF), 2),
            "m3_bore_dia_mm": round(2.0 * M3_CLEAR_R, 2),
            "m3_counterbore_dia_mm": round(2.0 * M3_CB_R, 2),
            "bhcs_head_clearance_to_heatsink_mm": round(bhcs_head_front_y - heatsink_rear_y, 2),
            "shcs_head_clearance_to_heatsink_mm": round(shcs_head_front_y - heatsink_rear_y, 2),
            "recommended_bolt": "2x M3x20 BHCS (recommended, 2.19 mm heatsink gap) or 2x M3x20 SHCS (0.84 mm gap)",
        },
        "nominal_collisions": collisions_nom,
        "eddy_duo_shell_check": eddy_check,
        "z_slot_adjustment_checks": slot_range_checks,
    }

    val_path = OUT_DIR / "validation.json"
    val_path.write_text(json.dumps(validation, indent=2), encoding="utf-8")
    print(json.dumps(validation, indent=2), flush=True)

    # Hard assertions
    assert validation["cad_valid"] and validation["cad_solids"] == 1
    assert validation["stl_is_solid"] and not validation["stl_has_non_manifolds"]
    for name, info in collisions_nom.items():
        assert info["overlap_mm3"] == 0.0, f"Collision with {name}: {info}"
    assert eddy_check["count"] == 0, f"Eddy SMD/PCB penetration: {eddy_check}"
    for key, info in slot_range_checks.items():
        assert info["Xol_Carriage_overlap_mm3"] == 0.0, f"Slot shift {key} hit Xol_Carriage: {info}"
        assert info["A4T_Cowling_overlap_mm3"] == 0.0, f"Slot shift {key} hit A4T_Cowling: {info}"
        assert info["Hotend_overlap_mm3"] == 0.0, f"Slot shift {key} hit Hotend: {info}"

    print("\nALL R2 VALIDATION CHECKS PASSED (0.0000 mm^3 collisions, watertight STL, single valid solid)!", flush=True)


if __name__ == "__main__":
    main()
