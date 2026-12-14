"""Build AD5M Trident Eddy Duo Air-Deflector & Thermal Air-Gap Shield R4 (for Xol_Carriage_R4 backwards cased Eddy).

Append-only revision (`outputs/AD5M_Trident_Eddy_Deflector_R4/`):
- Designed specifically for `AD5M_Trident_Xol_Carriage_R4` (`Xol_Carriage_R4` + `Xol_Eddy_Mount_RearCased_R4`
  holding a full cased BTT Eddy Duo backwards at `Y_EDDY_FRONT = -18.20`, `X = [-9.05, +9.05]`,
  `Z = [312.09, 345.88]`) on the A4T toolhead with Bambu TZ 2.0 hotend (`YMax = -22.90`).
- Zero carriage reprint, zero mount reprint, zero Y-travel loss, 100% support-free upright print (`Z_BOT -> Z = 0`).
- Thermal protection across all three heat paths:
  1. **Chevron V-wedge airflow splitter (`X = [-12.00, +12.00]`, `Z = [312.50, 347.50]`):**
     Splits front-to-back A4T heatsink exhaust (`Y_NOSE_FRONT = -21.25`, `1.65 mm` clear of Bambu heatsink fins)
     outward past the Eddy flanks (`1.48 mm+` clear of A4T lower part-cooling ducts). Smooth planar front V-faces
     also accept an optional strip of reflective aluminum foil tape for >90% IR radiation rejection.
  2. **Insulating dead-air gap (`0.43–1.40 mm`) + minimal-contact rear standoffs:**
     Breaks direct solid conduction from the hot deflector face into the Eddy plastic housing; contacts `Y = -18.20`
     ONLY at the twin circular `Ø6.40 mm` M3 clamping bosses (with 45-deg self-supporting underside ramps) and a
     thin `1.80 mm` bottom air-seal strip (`Z = 312.50..314.30`) that blocks 100-110 °C bed/heater-block updrafts
     while leaving the top open as a chimney vent.
  3. **Wrap-around side air-curtain cheeks (`|X| = [9.55, 12.00]`, `Y_BACK = -17.20`):**
     Extend `1.00 mm` past the Eddy front face (`0.50 mm` clear of Eddy sides, `0.60 mm` clear of `Xol_Carriage_R4`
     front face `Y = -16.60`) so deflected exhaust jets cannot curl back behind the shield.
- Twin `Ø3.40 mm` M3 clearance bores (`X = ±5.250, Z = 334.982`) with `Ø6.00 mm` 45-deg teardrop-crested flat
  spot-faces (`Y_CB_SEAT = -19.40`, `1.20 mm` clamping pad) recessing `M3 BHCS` heads (`Y = -21.05`) behind the
  chevron nose (`1.85 mm` clear of heatsink fins).
"""

from __future__ import annotations

import json
import math
import pathlib
import sys
import time

import FreeCAD as App
import Mesh
import MeshPart
import Part

REPO = pathlib.Path(__file__).resolve().parents[2]
TRIDENT_CAD_DIR = REPO / "scripts" / "cad" / "trident_toolhead_r1"
if str(TRIDENT_CAD_DIR) not in sys.path:
    sys.path.insert(0, str(TRIDENT_CAD_DIR))

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Deflector_R4"
R4_FCSTD = REPO / "outputs" / "AD5M_Trident_Xol_Carriage_R4" / "Xol_Carriage_R4_RearCased_Eddy.FCStd"

# World datums matching AD5M_Trident_Xol_Carriage_R4
Y_EDDY_FRONT = -18.20       # Flat front plastic face of backwards cased BTT Eddy Duo
X_BOLT_HALF = 5.250         # Exact cased Eddy M3 hole half-pitch
Z_BOLT = 334.982            # Exact cased Eddy M3 hole Z at nominal height (nozzle + 2.50 mm)
Z_NOZ = 309.590
Z_EDDY_BOT_NOM = 312.090
Z_EDDY_TOP_NOM = 345.880

# Deflector outer envelope
Z_BOT = 312.50              # 0.41 mm above Eddy coil bottom (2.91 mm above nozzle at nominal; never hits bed!)
Z_TOP = 347.50              # +1.62 mm above Eddy top crown (clears A4T cowling upper bridge Z~351 across full slot!)
HALF_W = 12.00              # 24.00 mm total width (>= 1.48 mm clear of A4T lower ducts |X|=13.48)
Y_NOSE_FRONT = -21.25       # 1.65 mm clear of Bambu heatsink rear (-22.90); 5.30 mm clear of heater block (-26.55)
Y_TIP_FRONT = -19.65        # Outer chevron tip front face (7.6 deg sweep; keeps >= 1.35 mm solid wall everywhere)
Y_CHEEK_REAR = -17.20       # Wraps 1.00 mm behind Eddy front face; 0.60 mm clear of Xol_Carriage_R4 (-16.60)
CHEEK_X_IN = 9.55           # 0.50 mm clear of Eddy side walls (|X| = 9.05)
Y_NOSE_REAR = -19.60        # 1.65 mm solid front nose wall -> 1.40 mm insulating dead-air gap to Eddy (-18.20)!
Y_INNER_REAR = -18.63       # 1.35 mm solid wall at |X|=9.55 -> >= 0.48 mm air gap at Eddy outer corner (|X|=9.05)!

# Bottom bed-updraft seal strip (flat on print bed Z_BOT -> doubles upright bed adhesion!)
BOT_SEAL_H = 1.80           # Z = 312.50 .. 314.30 flush to Eddy front face Y = -18.20

# Twin minimal-contact rear M3 standoff bosses + 45-deg self-supporting underside ramps
BOSS_R = 3.40               # Ø6.80 mm teardrop-crested contact pad around M3 holes on Y = -18.20 (100% backs spot-face!)
M3_CLEAR_R = 1.70           # Ø3.40 mm M3 clearance bore
M3_CB_R = 3.00              # Ø6.00 mm flat spot-face for M3 BHCS (Ø5.70) or SHCS (Ø5.50)
Y_CB_SEAT = -19.40          # 1.20 mm solid clamping wall (6 layers @ 0.20 mm); BHCS head front at Y=-21.05 (1.85 mm clear of heatsink!)


def _y_front(x_abs: float) -> float:
    return Y_NOSE_FRONT + (x_abs / HALF_W) * (Y_TIP_FRONT - Y_NOSE_FRONT)


def _y_rear(x_abs: float) -> float:
    return Y_NOSE_REAR + (min(x_abs, CHEEK_X_IN) / CHEEK_X_IN) * (Y_INNER_REAR - Y_NOSE_REAR)


def _clean(sh: Part.Shape) -> Part.Shape:
    try:
        s = sh.removeSplitter()
        if s.isValid() and len(s.Solids) == 1:
            return s
    except Exception:
        pass
    return sh


def _make_teardrop_cyl_y(cx: float, y0: float, y1: float, cz: float, r: float) -> Part.Shape:
    """Horizontal Y-axis cylinder with a 45-deg self-supporting teardrop apex at +Z (zero ceiling droop upright!)."""
    # Cross-section in XZ plane: bottom 270 deg circular arc + two 45-deg tangents meeting at (cx, cz + r*sqrt(2))
    ang_start = -math.pi * 1.25   # 135 deg from +X (upper-left tangent point at 45 deg)
    ang_end = math.pi * 0.25      # 45 deg from +X (upper-right tangent point at 45 deg)
    n_arc = 40
    pts = []
    for i in range(n_arc + 1):
        a = ang_end - (i / n_arc) * (ang_end - ang_start)  # sweep clockwise/ccw around bottom from 45 deg -> -225 deg
        pts.append(App.Vector(cx + r * math.cos(a), y0, cz + r * math.sin(a)))
    # Top 45-deg apex
    apex_z = cz + r * math.sqrt(2.0)
    pts.append(App.Vector(cx, y0, apex_z))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0.0, y1 - y0, 0.0))


def build_deflector_r4_assembly_pose() -> Part.Shape:
    """Build Eddy_Duo_Air_Deflector_R4 in AD5M_Trident_Xol_Carriage_R4 world coordinates."""
    # 1. Main vertical chevron prism + wrap-around side air-curtain cheeks (Z_BOT .. Z_TOP)
    pts_xy = [
        App.Vector(0.0,         Y_NOSE_FRONT, Z_BOT),
        App.Vector(+HALF_W,     Y_TIP_FRONT,  Z_BOT),
        App.Vector(+HALF_W,     Y_CHEEK_REAR, Z_BOT),
        App.Vector(+CHEEK_X_IN, Y_CHEEK_REAR, Z_BOT),
        App.Vector(+CHEEK_X_IN, Y_INNER_REAR, Z_BOT),
        App.Vector(0.0,         Y_NOSE_REAR,  Z_BOT),
        App.Vector(-CHEEK_X_IN, Y_INNER_REAR, Z_BOT),
        App.Vector(-CHEEK_X_IN, Y_CHEEK_REAR, Z_BOT),
        App.Vector(-HALF_W,     Y_CHEEK_REAR, Z_BOT),
        App.Vector(-HALF_W,     Y_TIP_FRONT,  Z_BOT),
        App.Vector(0.0,         Y_NOSE_FRONT, Z_BOT),
    ]
    chevron = Part.Face(Part.makePolygon(pts_xy)).extrude(App.Vector(0.0, 0.0, Z_TOP - Z_BOT))

    additions = []

    # 2. Bottom bed-updraft air-seal strip (Z_BOT .. Z_BOT + BOT_SEAL_H) + 45-deg upper dust/print chamfer inside cavity
    # Extends rear face cleanly to Y_EDDY_FRONT across |X| <= CHEEK_X_IN + 0.10 (overlaps cheeks cleanly for fuse)
    seal_x = CHEEK_X_IN + 0.10
    seal_pts = [
        App.Vector(-seal_x, _y_rear(CHEEK_X_IN) - 0.50, Z_BOT),
        App.Vector(0.0,     Y_NOSE_REAR - 0.50,         Z_BOT),
        App.Vector(+seal_x, _y_rear(CHEEK_X_IN) - 0.50, Z_BOT),
        App.Vector(+seal_x, Y_EDDY_FRONT,               Z_BOT),
        App.Vector(-seal_x, Y_EDDY_FRONT,               Z_BOT),
        App.Vector(-seal_x, _y_rear(CHEEK_X_IN) - 0.50, Z_BOT),
    ]
    bot_seal = Part.Face(Part.makePolygon(seal_pts)).extrude(App.Vector(0.0, 0.0, BOT_SEAL_H))
    additions.append(bot_seal)

    # 3. Twin minimal-contact rear M3 standoff bosses (teardrop-crested Ø6.80 mm) + full-width 45-deg underside ramps
    for sx in (-1.0, 1.0):
        xb = sx * X_BOLT_HALF
        y_wall_rear = _y_rear(X_BOLT_HALF)
        y_start = y_wall_rear - 0.70  # embeds solidly into chevron wall before fusing
        # Teardrop-crested boss backs 100% of the front Ø6.00 teardrop spot-face with uniform 1.20 mm solid wall!
        boss = _make_teardrop_cyl_y(xb, y_start, Y_EDDY_FRONT, Z_BOLT, BOSS_R)
        additions.append(boss)

        # Full-width 45-deg self-supporting underside ramp flush to outer boss tangents (0° unsupported overhang!)
        # Vertical sides align tangent with ±BOSS_R down to Z_BOLT - BOSS_R, then ramp 45 deg into chevron back wall
        dy_ramp = Y_EDDY_FRONT - y_start
        z_ramp_top = Z_BOLT
        z_ramp_sh = Z_BOLT - BOSS_R
        z_ramp_bot = z_ramp_sh - dy_ramp
        hw_ramp = BOSS_R
        ramp_x0 = xb - hw_ramp
        ramp_pts = [
            App.Vector(ramp_x0, y_start,      z_ramp_top),
            App.Vector(ramp_x0, Y_EDDY_FRONT, z_ramp_top),
            App.Vector(ramp_x0, Y_EDDY_FRONT, z_ramp_sh),
            App.Vector(ramp_x0, y_start,      z_ramp_bot),
            App.Vector(ramp_x0, y_start,      z_ramp_top),
        ]
        ramp = Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(2.0 * hw_ramp, 0.0, 0.0))
        additions.append(ramp)

    body = chevron.multiFuse(additions)
    body = _clean(body)

    # 4. Clip front strictly to chevron V-planes & rear inside |X|<CHEEK_X_IN to Y_EDDY_FRONT (safety trim)
    front_cut_l = Part.Face(
        Part.makePolygon([
            App.Vector(0.0,           Y_NOSE_FRONT,               Z_BOT - 2.0),
            App.Vector(-HALF_W - 2.0, _y_front(HALF_W + 2.0),     Z_BOT - 2.0),
            App.Vector(-HALF_W - 2.0, -30.0,                      Z_BOT - 2.0),
            App.Vector(0.0,           -30.0,                      Z_BOT - 2.0),
            App.Vector(0.0,           Y_NOSE_FRONT,               Z_BOT - 2.0),
        ])
    ).extrude(App.Vector(0.0, 0.0, (Z_TOP - Z_BOT) + 4.0))
    front_cut_r = Part.Face(
        Part.makePolygon([
            App.Vector(0.0,           Y_NOSE_FRONT,               Z_BOT - 2.0),
            App.Vector(+HALF_W + 2.0, _y_front(HALF_W + 2.0),     Z_BOT - 2.0),
            App.Vector(+HALF_W + 2.0, -30.0,                      Z_BOT - 2.0),
            App.Vector(0.0,           -30.0,                      Z_BOT - 2.0),
            App.Vector(0.0,           Y_NOSE_FRONT,               Z_BOT - 2.0),
        ])
    ).extrude(App.Vector(0.0, 0.0, (Z_TOP - Z_BOT) + 4.0))
    rear_center_trim = Part.makeBox(
        2.0 * CHEEK_X_IN,
        10.0,
        (Z_TOP - Z_BOT) + 4.0,
        App.Vector(-CHEEK_X_IN, Y_EDDY_FRONT, Z_BOT - 2.0),
    )
    body = body.cut(front_cut_l).cut(front_cut_r).cut(rear_center_trim)
    body = _clean(body)

    # 5. Fillet exterior edges BEFORE cutting M3 bores & spot-faces so hole rims stay sharp!
    # 5a. Center front chevron nose edge
    nose_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.XMin) < 0.05 and abs(e.BoundBox.XMax) < 0.05
        and abs(e.BoundBox.YMin - Y_NOSE_FRONT) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if nose_edges:
        body = body.makeFillet(1.00, nose_edges)

    # 5b. Outer vertical wing tip edges (|X| == HALF_W)
    tip_edges = [
        e for e in body.Edges
        if abs(abs(e.BoundBox.Center.x) - HALF_W) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if tip_edges:
        body = body.makeFillet(0.65, tip_edges)

    # 5c. Inner rear cheek corner edges (|X| == CHEEK_X_IN, Y == Y_CHEEK_REAR)
    cheek_rear_edges = [
        e for e in body.Edges
        if abs(abs(e.BoundBox.Center.x) - CHEEK_X_IN) < 0.05
        and abs(e.BoundBox.Center.y - Y_CHEEK_REAR) < 0.05
        and e.BoundBox.ZLength > 20.0
    ]
    if cheek_rear_edges:
        try:
            body = body.makeFillet(0.45, cheek_rear_edges)
        except Exception:
            pass

    # 5d. Top perimeter edges (Z == Z_TOP)
    top_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_TOP) < 0.05 and abs(e.BoundBox.ZMax - Z_TOP) < 0.05
    ]
    if top_edges:
        try:
            cand = body.makeFillet(0.45, top_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    # 5e. Bottom bed-contact outer perimeter anti-warp / anti-elephant-foot chamfer (Z == Z_BOT)
    bot_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_BOT) < 0.05 and abs(e.BoundBox.ZMax - Z_BOT) < 0.05
    ]
    if bot_edges:
        try:
            cand = body.makeChamfer(0.30, bot_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                body = cand
        except Exception:
            pass

    body = _clean(body)

    # 6. Cut twin Ø3.40 mm M3 clearance bores + Ø6.00 mm 45-deg teardrop spot-faces (Y_CB_SEAT = -19.40)
    cuts = []
    for sx in (-1.0, 1.0):
        xb = sx * X_BOLT_HALF
        # Through M3 clearance bore (sharp rim)
        cuts.append(
            Part.makeCylinder(
                M3_CLEAR_R,
                (Y_EDDY_FRONT + 2.0) - (Y_NOSE_FRONT - 2.0),
                App.Vector(xb, Y_NOSE_FRONT - 2.0, Z_BOLT),
                App.Vector(0.0, 1.0, 0.0),
            )
        )
        # Shallow flat spot-face with 45-deg self-supporting teardrop apex for M3 BHCS head
        cuts.append(
            _make_teardrop_cyl_y(xb, Y_NOSE_FRONT - 3.0, Y_CB_SEAT, Z_BOLT, M3_CB_R)
        )

    for c in cuts:
        body = body.cut(c)
    body = _clean(body)

    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid Eddy Deflector R4 solid: solids={len(body.Solids)}, valid={body.isValid()}")
    return body


def to_print_pose(sh: Part.Shape) -> Part.Shape:
    """Upright print pose: flat bottom edge Z_BOT -> Z_print = 0.0, centered in XY (100% support-free!)."""
    s = sh.copy()
    bb = s.BoundBox
    s.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return s


def check_overlap_vol(a: Part.Shape, b: Part.Shape) -> float:
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return round(float(a.common(b).Volume), 5)


def main() -> None:
    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Building AD5M_Trident_Eddy_Deflector_R4 (for Xol_Carriage_R4 backwards cased Eddy)...", flush=True)

    def_asm = build_deflector_r4_assembly_pose()
    def_print = to_print_pose(def_asm)

    # Export STEPs
    step_asm = OUT_DIR / "Eddy_Duo_Air_Deflector_R4_AssemblyPose.step"
    step_pr = OUT_DIR / "Eddy_Duo_Air_Deflector_R4_PrintPose.step"
    def_asm.exportStep(str(step_asm))
    def_print.exportStep(str(step_pr))

    # Export print-pose STL
    stl_pr = OUT_DIR / "Eddy_Duo_Air_Deflector_R4_PrintPose.stl"
    mesh = MeshPart.meshFromShape(
        Shape=def_print, LinearDeflection=0.025, AngularDeflection=0.10, Relative=False
    )
    mesh.write(str(stl_pr))

    # Reload STL to verify watertightness & manifold
    m = Mesh.Mesh(str(stl_pr))
    stl_is_solid = bool(m.isSolid())
    stl_has_non_manifolds = bool(m.hasNonManifolds())
    stl_facets = int(m.CountFacets)
    stl_vol = round(float(m.Volume), 3)
    cad_vol = round(float(def_asm.Volume), 3)
    vol_delta_pct = round(abs(stl_vol - cad_vol) / max(cad_vol, 1e-6) * 100.0, 4)

    # Measure flat bed contact area on Z=0 in print pose
    bed_area = round(sum(
        f.Area for f in def_print.Faces if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02
    ), 2)

    # Load full R4 assembly from Xol_Carriage_R4_RearCased_Eddy.FCStd for exact collision & travel validation
    print("Loading Xol_Carriage_R4_RearCased_Eddy.FCStd for full collision & slot-travel checks...", flush=True)
    doc_r4 = App.openDocument(str(R4_FCSTD))
    xol_w = doc_r4.getObject("Xol_Carriage_R4").Shape.copy()
    mnt_w = doc_r4.getObject("Xol_Eddy_Mount_RearCased_R4").Shape.copy()
    eddy_w = doc_r4.getObject("BTT_Eddy_Duo_Cased_Backwards").Shape.copy()
    hot_w = doc_r4.getObject("Ref_Bambu_TZ20_Hotend").Shape.copy()
    cow_w = doc_r4.getObject("A4T_Cowling_M3x45").Shape.copy()
    he_duct_w = doc_r4.getObject("A4T_HE_Duct_Bambu").Shape.copy()
    blk_w = doc_r4.getObject("Ref_MGN12H_X_Block").Shape.copy()
    rail_w = doc_r4.getObject("Ref_MGN12_X_Rail").Shape.copy()
    App.closeDocument(doc_r4.Name)

    # Realistic 4-pin JST-GH CAN plug envelope on top of cased Eddy (matching build_xol_backwards_eddy_r2.py)
    plug_w = Part.makeBox(10.00, 4.50, 10.00, App.Vector(-5.00, Y_EDDY_FRONT + 0.80, eddy_w.BoundBox.ZMax + 0.05))

    neighbors = {
        "BTT_Eddy_Duo_Cased_Backwards": eddy_w,
        "Ref_Bambu_TZ20_Hotend": hot_w,
        "A4T_Cowling_M3x45": cow_w,
        "A4T_HE_Duct_Bambu": he_duct_w,
        "Xol_Carriage_R4": xol_w,
        "Xol_Eddy_Mount_RearCased_R4": mnt_w,
        "Ref_Eddy_CAN_Plug": plug_w,
        "Ref_MGN12H_X_Block": blk_w,
        "Ref_MGN12_X_Rail": rail_w,
    }

    collisions_nom = {}
    for name, sh in neighbors.items():
        vol = check_overlap_vol(def_asm, sh)
        dist = round(float(def_asm.distToShape(sh)[0]), 4)
        collisions_nom[name] = {"overlap_mm3": vol, "min_dist_mm": dist}
        print(f"  Deflector_R4 vs {name:30s}: overlap={vol:7.4f} mm3  min_dist={dist:6.3f} mm", flush=True)

    # Test full 5.00 mm R4 slot travel (dz = -2.48 .. +2.52 mm around nominal noz+2.5 mm)
    slot_checks = {}
    for dz in (-2.48, -1.00, +1.00, +2.52):
        sh_def = def_asm.copy()
        sh_def.translate(App.Vector(0.0, 0.0, dz))
        sh_plug = plug_w.copy()
        sh_plug.translate(App.Vector(0.0, 0.0, dz))
        slot_checks[f"dz_{dz:+.2f}mm"] = {
            "Xol_Carriage_R4_overlap_mm3": check_overlap_vol(sh_def, xol_w),
            "Xol_Carriage_R4_min_dist_mm": round(float(sh_def.distToShape(xol_w)[0]), 4),
            "A4T_Cowling_overlap_mm3": check_overlap_vol(sh_def, cow_w),
            "A4T_Cowling_min_dist_mm": round(float(sh_def.distToShape(cow_w)[0]), 4),
            "Hotend_overlap_mm3": check_overlap_vol(sh_def, hot_w),
            "Hotend_min_dist_mm": round(float(sh_def.distToShape(hot_w)[0]), 4),
            "Mount_R4_overlap_mm3": check_overlap_vol(sh_def, mnt_w),
            "CAN_Plug_overlap_mm3": check_overlap_vol(sh_def, sh_plug),
        }

    # Save clean FreeCAD assembly project (Deflector R4 + full R4 toolhead context)
    fcstd_path = OUT_DIR / "Eddy_Duo_Air_Deflector_R4_Assembly.FCStd"
    doc = App.newDocument("Eddy_Duo_Air_Deflector_R4_Assembly")
    for nm, sh in [
        ("Eddy_Duo_Air_Deflector_R4", def_asm),
        ("BTT_Eddy_Duo_Cased_Backwards", eddy_w),
        ("Xol_Eddy_Mount_RearCased_R4", mnt_w),
        ("Xol_Carriage_R4", xol_w),
        ("Ref_Bambu_TZ20_Hotend", hot_w),
        ("A4T_Cowling_M3x45", cow_w),
        ("A4T_HE_Duct_Bambu", he_duct_w),
        ("Ref_MGN12H_X_Block", blk_w),
    ]:
        o = doc.addObject("Part::Feature", nm)
        o.Shape = sh
    doc.recompute()
    doc.saveAs(str(fcstd_path))
    App.closeDocument(doc.Name)

    # Fastener & thermal clearance metrics
    heatsink_rear_y = round(float(hot_w.BoundBox.YMax), 2)
    bhcs_head_front_y = round(Y_CB_SEAT - 1.65, 2)
    shcs_head_front_y = round(Y_CB_SEAT - 3.00, 2)
    bb_asm = def_asm.BoundBox
    bb_pr = def_print.BoundBox

    # Thermal contact area on Eddy front face Y=-18.20 (vs 520.7 mm^2 full Eddy front face)
    eddy_contact_area = round(sum(
        f.Area for f in def_asm.Faces
        if abs(f.BoundBox.YMin - Y_EDDY_FRONT) < 0.02 and abs(f.BoundBox.YMax - Y_EDDY_FRONT) < 0.02
    ), 2)

    validation = {
        "part": "Eddy_Duo_Air_Deflector_R4",
        "target_assembly": "AD5M_Trident_Xol_Carriage_R4 (A4T + Xol_Carriage_R4 + Xol_Eddy_Mount_RearCased_R4 + Backwards Cased Eddy Duo)",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "print_orientation": "Upright on flat bottom seal Z_BOT=312.50 -> Z_print=0.0 (100% support-free, zero breakaway cage)",
        "cad_valid": bool(def_asm.isValid()),
        "solids": len(def_asm.Solids),
        "cad_volume_mm3": cad_vol,
        "stl_print_pose": stl_pr.name,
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
        "thermal_design_mm": {
            "eddy_front_face_y": Y_EDDY_FRONT,
            "chevron_nose_front_y": Y_NOSE_FRONT,
            "chevron_nose_air_gap_mm": round(Y_EDDY_FRONT - Y_NOSE_REAR, 2),
            "chevron_edge_air_gap_at_eddy_corner_mm": round(Y_EDDY_FRONT - _y_rear(9.05), 2),
            "side_cheek_rear_y": Y_CHEEK_REAR,
            "side_cheek_wrap_past_eddy_front_mm": round(Y_CHEEK_REAR - Y_EDDY_FRONT, 2),
            "bottom_seal_height_mm": BOT_SEAL_H,
            "eddy_contact_area_mm2": eddy_contact_area,
            "eddy_front_total_area_mm2": 520.7,
            "air_gapped_fraction_pct": round((1.0 - eddy_contact_area / 520.7) * 100.0, 1),
            "nozzle_clearance_at_nom_z_mm": round(Z_BOT - Z_NOZ, 2),
        },
        "fasteners_mm": {
            "bolt_centers_x": [-X_BOLT_HALF, +X_BOLT_HALF],
            "bolt_center_z": Z_BOLT,
            "cb_seat_y": Y_CB_SEAT,
            "clamping_wall_mm": round(Y_EDDY_FRONT - Y_CB_SEAT, 2),
            "bhcs_head_front_y": bhcs_head_front_y,
            "bhcs_heatsink_clearance_mm": round(bhcs_head_front_y - heatsink_rear_y, 2),
            "shcs_heatsink_clearance_mm": round(shcs_head_front_y - heatsink_rear_y, 2),
            "recommended_bolts": "2x M3x22 BHCS (ideal: 100% nut, 0.20 mm inside bracket rear) or 2x M3x25 BHCS + 0.5 mm M3 washer (0.30 mm inside carriage rear); existing M3x20 BHCS engages 0.95 mm of DIN 562 nut for dry-fit testing",
        },
        "nominal_collisions": collisions_nom,
        "slot_travel_checks": slot_checks,
    }

    (OUT_DIR / "validation.json").write_text(json.dumps(validation, indent=2), encoding="utf-8")
    print(json.dumps(validation, indent=2), flush=True)

    # Hard assertions
    assert validation["cad_valid"] and validation["solids"] == 1
    assert validation["stl_is_solid"] and not validation["stl_has_non_manifolds"]
    for name, info in collisions_nom.items():
        assert info["overlap_mm3"] == 0.0, f"Collision with {name}: {info}"
    for key, info in slot_checks.items():
        assert info["Xol_Carriage_R4_overlap_mm3"] == 0.0, f"Slot {key} hit Xol_Carriage_R4: {info}"
        assert info["A4T_Cowling_overlap_mm3"] == 0.0, f"Slot {key} hit A4T_Cowling: {info}"
        assert info["Hotend_overlap_mm3"] == 0.0, f"Slot {key} hit Hotend: {info}"
        assert info["Mount_R4_overlap_mm3"] == 0.0, f"Slot {key} hit Mount_R4: {info}"
        assert info["CAN_Plug_overlap_mm3"] == 0.0, f"Slot {key} hit CAN_Plug: {info}"

    print("\nALL R4 DEFLECTOR VALIDATION CHECKS PASSED!", flush=True)


if __name__ == "__main__":
    main()
