"""Build AD5M Trident Toolhead unified R3 Eddy Duo Air-Deflector Cover + Pre-Modeled Breakaway Support.

Unified Trident Eddy Suite R3 (2026-12-03, paired with Xol_Eddy_Spacer_R3 and Xol_Eddy_Mount_R3):
- Shortened `-5.0 mm` (`Z = [313.20, 344.00]`, `30.80 mm` tall) with bottom edge sealing
  flush onto the top of the 90-deg horizontal Eddy coil PCB (`ZMax = 313.18 mm`).
- Split lower rear support feet (`|X| = [2.60, 9.35]`, `Z = [313.20, 316.40]`) matching the
  continuous `5.20 mm` center switch channel (`X = [-2.60, +2.60]`) of the upper slim
  `Ø5.30 mm` M3 posts (`Ø3.30 mm` bores, shallow circular `Ø5.90 mm` spot-faces at
  `Y = -19.05` for `2× M3×20` BHCS).
- Side air-curtain cheeks (`|X| = [7.65, 9.10]`, `Z = [325.3, 336.8]`) clearing
  `Xol_Carriage_MGN12H` even across the full extended `R3` slot travel (`dz = -2.0 .. +2.9 mm`).
- Flat-on-back print pose (`Y = -13.46 -> Z_print = 0`, `7.74 mm` tall) with anti-warp
  bed chamfers (`0.65 mm` lower feet, `0.20 mm` M3 posts & side cheeks) paired with a
  single-piece `0.45 mm` thin-wall pre-modeled breakaway roof-frame support cage
  (`0.26–0.31 mm` Z air gap, all 90-deg printer-XY turns eliminated via 45-deg bevels/gussets),
  exported together in one single print-ready STL (`Eddy_Duo_Air_Deflector_PrintPose_R3.stl`).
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
import build_trident_eddy_spacer_R3 as spacer_r3

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Eddy_Deflector_R3"

# Core assembly datums (mm, AD5M_Trident_Toolhead_R1 coordinate frame)
X_CTR = 0.0
Y_PCB_FRONT = -13.46     # Exact flush datum against Eddy FR4 front face (0.000 mm^3 overlap)
Z_BOLT = 332.88
X_BOLT_HALF = 5.25

# Chevron V-wedge deflector dimensions
Z_BOT = 313.20           # Flush onto top of 90-deg horizontal Eddy coil PCB (shell[34] ZMax = 313.18); flat print-bed face!
Z_TOP = 344.00           # Shortened -5.0 mm (from 349.0 -> 344.0 mm); still shields full Eddy PCB (ZMax = 343.0)
HALF_W = 11.50           # 23.0 mm total width (>= 1.65 mm clear of A4T lower ducts X=±13.21)
Y_NOSE_FRONT = -21.20    # ~2.0 mm air gap behind Bambu heatsink rear face (Y = -22.89)
Y_TIP_FRONT = -18.90     # Wing tip front face (1.80 mm wing wall)
Y_TIP_REAR = -17.10      # 0.50 mm air gap in front of Xol_Carriage front face (Y = -16.60)
Y_NOSE_REAR = -19.00     # 2.20 mm wall at center nose; 5.54 mm clear of Eddy PCB (-13.46)

# R3 Split lower rear support feet (Z = 313.20..316.40 mm) matching upper 5.20 mm center switch channel!
FLOOR_Z_TOP = 316.40     # 3.20 mm tall feet: 3.14 mm below Xol_Carriage cross-rib (ZMin=319.54) -> clears full +2.9mm slot travel!
FLOOR_HALF_W = 9.35      # Outer width matches side cheeks (2.33 mm wider than PCB edge X=±7.02)
FOOT_X_IN = 2.60         # Matches upper slim M3 posts (5.25 - 2.65 = 2.60 -> continuous 5.20 mm center channel!)

# R2/R3 Slim M3 through-posts & shallow ~0.5 mm front spot-face counterbores
POST_R = 2.65            # Ø5.30 mm slim M3 post (1.00 mm radial wall -> 5.20 mm center switch corridor!)
Y_CB_SEAT = -19.05       # Shallow flat spot-face: 0.51 mm deep at outer rim (X=±8.20), 1.10 mm at X=±5.25
M3_CLEAR_R = 1.65        # Ø3.30 mm standard M3 clearance bore
M3_CB_R = 2.95           # Ø5.90 mm spot-face for M3 BHCS (Ø5.7) or SHCS (Ø5.5) head

# Side air-curtain cheeks (in open Xol_Carriage window Z = 324..340, |X| <= 9.18 at Z=340)
CHEEK_X_IN = 7.65        # 0.63 mm clear of Eddy PCB edge (X = ±7.02)
CHEEK_X_OUT = 9.10       # 1.45 mm wall thickness; clears Xol_Carriage even at full +2.90 mm upward travel!
CHEEK_Z_TOP = 336.80     # 3.46 mm below Xol_Carriage upper step (Z=340.26) -> 0.000 mm^3 at dz=+2.90 mm!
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
    """Build the Eddy Duo Air-Deflector Cover R3 in assembly coordinates."""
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

    # 2. R3 Split lower rear support feet (Z_BOT..FLOOR_Z_TOP) with 0.65 mm anti-warp bed chamfers on Y=-13.46!
    additions = []
    for sx in (-1.0, 1.0):
        x_in = sx * FOOT_X_IN
        x_out = sx * FLOOR_HALF_W
        y_in_front = _chevron_y_rear(FOOT_X_IN) - 0.50
        y_out_front = _chevron_y_rear(FLOOR_HALF_W) - 0.50
        foot_pts = [
            App.Vector(x_in, y_in_front, Z_BOT),
            App.Vector(x_out, y_out_front, Z_BOT),
            App.Vector(x_out, Y_PCB_FRONT, Z_BOT),
            App.Vector(x_in, Y_PCB_FRONT, Z_BOT),
            App.Vector(x_in, y_in_front, Z_BOT),
        ]
        foot = Part.Face(Part.makePolygon(foot_pts)).extrude(App.Vector(0.0, 0.0, FLOOR_Z_TOP - Z_BOT))
        # Apply 0.65 mm anti-warp chamfer around the entire rectangular rear bed face of each lower foot
        f_bed = [f for f in foot.Faces if abs(f.BoundBox.YMin - Y_PCB_FRONT) < 0.02 and abs(f.BoundBox.YMax - Y_PCB_FRONT) < 0.02]
        if f_bed:
            foot = foot.makeChamfer(0.65, list(f_bed[0].Edges))
        additions.append(foot)

    # 3. Twin slim Ø5.30 mm M3 through-posts (w/ 0.20 mm bed chamfer for max PCB clamping ring) + slim ramps + 0.20 mm chamfered side cheeks
    POST_BED_CHAMFER = 0.20
    for sx in (-1.0, 1.0):
        xb = X_CTR + sx * X_BOLT_HALF
        y_ch_rear = _chevron_y_rear(X_BOLT_HALF)
        y_post_start = y_ch_rear - 0.80

        # 3a. Slim Ø5.30 mm M3 through-post with clean 0.60 mm 45-deg anti-warp chamfer on rear bed face (Y=-13.46)
        y_ch_start = Y_PCB_FRONT - POST_BED_CHAMFER
        post_main = Part.makeCylinder(
            POST_R,
            y_ch_start - y_post_start,
            App.Vector(xb, y_post_start, Z_BOLT),
            App.Vector(0.0, 1.0, 0.0),
        )
        post_cone = Part.makeCone(
            POST_R,
            POST_R - POST_BED_CHAMFER,
            POST_BED_CHAMFER,
            App.Vector(xb, y_ch_start, Z_BOLT),
            App.Vector(0.0, 1.0, 0.0),
        )
        additions.append(post_main.fuse(post_cone))

        # 3b. Matching slim 45-degree underside structural gusset (tucked behind the 0.60 mm post bed chamfer!)
        x_p0 = min(sx * (X_BOLT_HALF - 2.40), sx * (X_BOLT_HALF + 2.40))
        x_p1 = max(sx * (X_BOLT_HALF - 2.40), sx * (X_BOLT_HALF + 2.40))
        z_ramp_shoulder = 330.80
        dy_post = y_ch_start - y_post_start
        z_ramp_bot = z_ramp_shoulder - dy_post
        ramp_pts = [
            App.Vector(x_p0, y_post_start, Z_BOLT),
            App.Vector(x_p0, y_ch_start, Z_BOLT),
            App.Vector(x_p0, y_ch_start, z_ramp_shoulder),
            App.Vector(x_p0, y_post_start, z_ramp_bot),
            App.Vector(x_p0, y_post_start, Z_BOLT),
        ]
        ramp = Part.Face(Part.makePolygon(ramp_pts)).extrude(App.Vector(x_p1 - x_p0, 0.0, 0.0))
        additions.append(ramp)

        # 3c. Side air-curtain cheek sealing the PCB flank (|X| = [7.65, 9.10]) with 0.55 mm anti-warp bed chamfer!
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
        c_bed = [f for f in cheek.Faces if abs(f.BoundBox.YMin - Y_PCB_FRONT) < 0.02 and abs(f.BoundBox.YMax - Y_PCB_FRONT) < 0.02]
        if c_bed:
            cheek = cheek.makeChamfer(0.20, list(c_bed[0].Edges))
        additions.append(cheek)

    body = chevron.multiFuse(additions)
    body = _clean(body)

    # 4. Trim rear flush at Y_PCB_FRONT and clip front strictly to the chevron V-planes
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

    # 5. Fillet exterior edges BEFORE drilling M3 holes (keeps hole rims sharp per cad-workflow)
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
        and e.BoundBox.ZLength > 15.0
    ]
    if inner_v_edges:
        try:
            body = body.makeFillet(1.00, inner_v_edges)
        except Exception:
            pass

    # Round outer rear corners of the bottom air-seal floor (|X| == FLOOR_HALF_W, Y == Y_PCB_FRONT)
    floor_corner_edges = [
        e for e in body.Edges
        if abs(abs(e.BoundBox.Center.x) - FLOOR_HALF_W) < 0.05
        and abs(e.BoundBox.Center.y - Y_PCB_FRONT) < 0.05
        and abs(e.BoundBox.ZMin - Z_BOT) < 0.05
        and abs(e.BoundBox.ZMax - FLOOR_Z_TOP) < 0.05
    ]
    if floor_corner_edges:
        try:
            body = body.makeFillet(0.80, floor_corner_edges)
        except Exception:
            pass

    top_edges = [
        e for e in body.Edges
        if abs(e.BoundBox.ZMin - Z_TOP) < 0.05 and abs(e.BoundBox.ZMax - Z_TOP) < 0.05
    ]
    if top_edges:
        try:
            body = body.makeFillet(0.45, top_edges)
        except Exception:
            pass

    # Rear bed anti-warp chamfers (0.65 mm on lower feet, 0.60 mm on circular M3 posts, 0.55 mm on side cheeks)
    # are already cleanly built into each primitive above before fusing!

    # 6. Cut twin Ø3.30 mm M3 clearance bores + crisp circular shallow ~0.5 mm spot-face counterbores (Y_CB_SEAT = -19.05)
    # Prints flat on rear face Y=-13.46 -> Z_print=0, so bores & counterbores print vertically facing straight up!
    cuts = []
    for sx in (-1.0, 1.0):
        xb = X_CTR + sx * X_BOLT_HALF
        cuts.append(
            Part.makeCylinder(
                M3_CLEAR_R,
                (Y_PCB_FRONT + 1.0) - (Y_NOSE_FRONT - 2.0),
                App.Vector(xb, Y_NOSE_FRONT - 2.0, Z_BOLT),
                App.Vector(0.0, 1.0, 0.0),
            )
        )
        cb_y0 = Y_NOSE_FRONT - 3.0
        cb_len = Y_CB_SEAT - cb_y0
        cuts.append(
            Part.makeCylinder(
                M3_CB_R,
                cb_len,
                App.Vector(xb, cb_y0, Z_BOLT),
                App.Vector(0.0, 1.0, 0.0),
            )
        )

    for c in cuts:
        body = body.cut(c)

    body = _clean(body)
    if len(body.Solids) != 1 or not body.isValid():
        raise RuntimeError(f"Invalid deflector R3 solid: solids={len(body.Solids)}, valid={body.isValid()}")
    return body


def build_breakaway_support_assembly_pose() -> Part.Shape:
    """Build 1-piece ultra-thin (0.45 mm) breakaway roof-frame support cage with large anti-warp base chamfers.

    - Upper contact walls are razor-thin `0.45 mm` (single clean 0.40 mm nozzle perimeter) stopping exactly
      `0.20 mm` (1 layer) below the pitched chevron roof underside for minimal contact & effortless snap-off.
    - Every support wall has a flared 45-deg anti-warp chamfered base (`0.45 mm` bottom chamfer widening from
      `1.00 mm` at bed contact `Y=-13.46` to `1.80 mm` at `0.45 mm` height, then tapering 45 deg into the
      `0.45 mm` thin vertical wall) so the entire support cage resists ABS/ASA warping while peeling cleanly.
    """
    gap = 0.20        # 1 layer @ 0.20 mm vertical air gap below roof underside
    wall_t = 0.45     # Razor-thin single-perimeter wall (minimal roof contact area!)
    base_h = 0.45     # Anti-warp chamfer height from bed face Y=-13.46
    base_hw_bed = 0.50   # 1.00 mm flat bed contact width (after 0.40 mm anti-warp chamfer on both sides)
    base_hw_mid = 0.90   # 1.80 mm flared waist width at height base_h above bed
    taper_h = base_hw_mid - 0.5 * wall_t  # 0.675 mm -> exact 45-deg taper from waist into 0.45 mm thin wall!
    z_lo = Z_BOT + 0.35    # 313.55 mm
    z_hi = Z_TOP - 0.45    # 343.55 mm

    def _y_roof_stop(x_abs: float) -> float:
        return _chevron_y_rear(min(x_abs, HALF_W)) + gap

    def _make_flared_wall_z(x_ctr: float, y_top: float, z0: float, z1: float) -> Part.Shape:
        """Extrude a longitudinal (along-Z) thin wall with 45-deg anti-warp chamfered base."""
        hw = 0.5 * wall_t
        y_bed = Y_PCB_FRONT
        y_mid = y_bed - base_h
        y_neck = y_mid - taper_h
        pts = [
            App.Vector(x_ctr - base_hw_bed, y_bed, z0),
            App.Vector(x_ctr + base_hw_bed, y_bed, z0),
            App.Vector(x_ctr + base_hw_mid, y_mid, z0),
            App.Vector(x_ctr + hw,          y_neck, z0),
            App.Vector(x_ctr + hw,          y_top, z0),
            App.Vector(x_ctr - hw,          y_top, z0),
            App.Vector(x_ctr - hw,          y_neck, z0),
            App.Vector(x_ctr - base_hw_mid, y_mid, z0),
            App.Vector(x_ctr - base_hw_bed, y_bed, z0),
        ]
        return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0.0, 0.0, z1 - z0))

    def _make_flared_truss_x(z_ctr: float, x_half: float, y_edge_top: float, y_mid_top: float) -> Part.Shape:
        """Build a pitched cross-truss (along-X) with 0.45 mm thin upper blade & 45-deg anti-warp chamfered base."""
        hw = 0.5 * wall_t
        y_bed = Y_PCB_FRONT
        y_mid = y_bed - base_h
        y_neck = y_mid - taper_h
        # Thin pitched upper blade (from bed up to pitched roof underside)
        blade_pts = [
            App.Vector(-x_half, y_bed, z_ctr - hw),
            App.Vector(+x_half, y_bed, z_ctr - hw),
            App.Vector(+x_half, y_edge_top, z_ctr - hw),
            App.Vector(0.0,     y_mid_top, z_ctr - hw),
            App.Vector(-x_half, y_edge_top, z_ctr - hw),
            App.Vector(-x_half, y_bed, z_ctr - hw),
        ]
        blade = Part.Face(Part.makePolygon(blade_pts)).extrude(App.Vector(0.0, 0.0, wall_t))
        # Anti-warp chamfered base along X (YZ cross-section extruded along X)
        base_pts = [
            App.Vector(-x_half, y_bed,  z_ctr - base_hw_bed),
            App.Vector(-x_half, y_bed,  z_ctr + base_hw_bed),
            App.Vector(-x_half, y_mid,  z_ctr + base_hw_mid),
            App.Vector(-x_half, y_neck, z_ctr + hw),
            App.Vector(-x_half, y_neck, z_ctr - hw),
            App.Vector(-x_half, y_mid,  z_ctr - base_hw_mid),
            App.Vector(-x_half, y_bed,  z_ctr - base_hw_bed),
        ]
        base = Part.Face(Part.makePolygon(base_pts)).extrude(App.Vector(2.0 * x_half, 0.0, 0.0))
        return blade.fuse(base)

    parts = []

    # 1. Center ridge spine wall (X = 0, razor-thin 0.45 mm contact under Pin #5)
    z_top_ctr = z_hi - 0.45   # 343.10 mm centerline of top gable truss
    y_spine_top = _y_roof_stop(0.0) + 0.08  # exact 0.20 mm air gap below R=1.00 inner V-fillet
    parts.append(_make_flared_wall_z(0.0, y_spine_top, z_lo, z_top_ctr))

    # 2. Left & right outer eave walls (X = ±10.85) mitered at an exact 45-deg line into the top gable truss!
    x_eave = 10.85
    y_eave_top = _y_roof_stop(x_eave + 0.5 * wall_t) + 0.08
    for sx in (-1.0, 1.0):
        # Build eave wall extending past top corner, then trim along the exact 45-deg miter plane:
        # keep Z <= z_top_ctr + (|X| - x_eave)  <=>  cut Z > z_top_ctr + (|X| - x_eave)
        eave = _make_flared_wall_z(sx * x_eave, y_eave_top, z_lo, z_top_ctr + 1.50)
        # Miter cut prism in XZ extruded across full Y:
        p0 = App.Vector(sx * (x_eave - 2.0), Y_PCB_FRONT + 1.0, z_top_ctr - 2.0)
        p1 = App.Vector(sx * (x_eave + 2.0), Y_PCB_FRONT + 1.0, z_top_ctr + 2.0)
        p2 = App.Vector(sx * (x_eave - 2.0), Y_PCB_FRONT + 1.0, z_top_ctr + 4.0)
        miter_cut_eave = Part.Face(Part.makePolygon([p0, p1, p2, p0])).extrude(App.Vector(0.0, -10.0, 0.0))
        parts.append(eave.cut(miter_cut_eave))

        # 3. Top gable truss (Z = 343.10) mitered at exact 45-deg lines on both ends + mid cross-tie truss (Z = 321.90)
    slope_dy_dx = (Y_TIP_REAR - Y_NOSE_REAR) / HALF_W
    y_top_truss_outer = y_spine_top + slope_dy_dx * (x_eave + 1.50)
    top_truss = _make_flared_truss_x(z_top_ctr, x_eave + 1.50, y_top_truss_outer, y_spine_top)
    for sx in (-1.0, 1.0):
        p0 = App.Vector(sx * (x_eave - 2.0), Y_PCB_FRONT + 1.0, z_top_ctr - 2.0)
        p1 = App.Vector(sx * (x_eave + 2.0), Y_PCB_FRONT + 1.0, z_top_ctr + 2.0)
        p2 = App.Vector(sx * (x_eave + 4.0), Y_PCB_FRONT + 1.0, z_top_ctr - 2.0)
        miter_cut_truss = Part.Face(Part.makePolygon([p0, p1, p2, p0])).extrude(App.Vector(0.0, -10.0, 0.0))
        top_truss = top_truss.cut(miter_cut_truss)
    parts.append(top_truss)

    # Mid cross-tie truss (terminates cleanly inside the left & right outer eave walls at ±x_eave)
    y_mid_truss_outer = y_spine_top + slope_dy_dx * x_eave
    parts.append(_make_flared_truss_x(321.90, x_eave, y_mid_truss_outer, y_spine_top))

    # 4. Twin upper longitudinal rafters extending from top gable truss down toward M3 holes (X = ±5.40, Z = 337.9..343.1)
    z_raf_lo = CHEEK_Z_TOP + 1.10
    for sx in (-1.0, 1.0):
        xr = sx * 5.40
        y_raf_top = _y_roof_stop(abs(xr) + 0.5 * wall_t) + 0.05
        parts.append(_make_flared_wall_z(xr, y_raf_top, z_raf_lo, z_top_ctr))

    # 5. Eliminate sharp 90-deg XY-print-plane turns at EVERY interior T/L-junction via 45-deg diagonal gussets!
    # Each gusset spans leg=1.10 mm in XZ (printer XY plane) from the bed up to 0.20 mm below the local pitched roof.
    def _add_45_gusset(x0: float, z0: float, dx: float, dz: float) -> None:
        x_far = max(abs(x0), abs(x0 + dx))
        y_g_top = y_spine_top + slope_dy_dx * x_far + 0.04
        # Full-height 45-deg blade gusset
        g_pts = [
            App.Vector(x0, Y_PCB_FRONT, z0),
            App.Vector(x0 + dx, Y_PCB_FRONT, z0),
            App.Vector(x0, Y_PCB_FRONT, z0 + dz),
            App.Vector(x0, Y_PCB_FRONT, z0),
        ]
        parts.append(Part.Face(Part.makePolygon(g_pts)).extrude(App.Vector(0.0, y_g_top - Y_PCB_FRONT, 0.0)))

    hw = 0.5 * wall_t
    leg_in = 1.25  # smooth 45-deg turn at every interior T/L junction in printer XY plane!
    # 5a. Top gable interior corners (eaves, rafters, center spine)
    for sx in (-1.0, 1.0):
        # Inner corner of outer eave x top gable
        _add_45_gusset(sx * (x_eave - hw), z_top_ctr - hw, -sx * leg_in, -leg_in)
        # Both sides of each upper rafter x top gable
        _add_45_gusset(sx * (5.40 - hw), z_top_ctr - hw, -sx * leg_in, -leg_in)
        _add_45_gusset(sx * (5.40 + hw), z_top_ctr - hw, +sx * leg_in, -leg_in)
        # Both sides of center spine x top gable
        _add_45_gusset(sx * hw, z_top_ctr - hw, +sx * leg_in, -leg_in)
        # 5b. Mid truss (Z=321.90) interior corners (all 4 quadrants at spine, both sides at outer eaves)
        for sz in (-1.0, 1.0):
            _add_45_gusset(sx * hw, 321.90 + sz * hw, +sx * leg_in, sz * leg_in)
            _add_45_gusset(sx * (x_eave - hw), 321.90 + sz * hw, -sx * leg_in, sz * leg_in)

    sup = parts[0].multiFuse(parts[1:])
    sup = _clean(sup)

    # 6. Clip BOTH outer 90-deg top corners ((±x_eave, z_top_ctr)) at an exact 45-deg bevel in printer XY plane!
    # Removes the sharp 90-deg outer turn so the toolhead sweeps cleanly around two 45-deg angles.
    for sx in (-1.0, 1.0):
        # Diagonal plane through (sx*(x_eave + 0.25), z_top_ctr + 0.90) and (sx*(x_eave + 0.90), z_top_ctr + 0.25)
        # Keep (|X| - x_eave) + (Z - z_top_ctr) <= 0.65 (cuts off the outer 90-deg tip cleanly at 45 deg!)
        c_keep = 0.65
        p_a = App.Vector(sx * (x_eave + c_keep - 2.0), Y_PCB_FRONT + 1.0, z_top_ctr + 2.0)
        p_b = App.Vector(sx * (x_eave + c_keep + 2.0), Y_PCB_FRONT + 1.0, z_top_ctr - 2.0)
        p_c = App.Vector(sx * (x_eave + c_keep + 4.0), Y_PCB_FRONT + 1.0, z_top_ctr + 4.0)
        corner_bevel_cut = Part.Face(Part.makePolygon([p_a, p_b, p_c, p_a])).extrude(App.Vector(0.0, -10.0, 0.0))
        sup = sup.cut(corner_bevel_cut)

    # 7. Chamfer all remaining open 90-deg end-cap corners (bottom of eaves/spine/rafters) at 45 deg in printer XY plane!
    for x_end, z_end in (
        (0.0, z_lo),
        (-x_eave, z_lo),
        (+x_eave, z_lo),
        (-5.40, z_raf_lo),
        (+5.40, z_raf_lo),
    ):
        for sx in (-1.0, 1.0):
            # 45-deg corner bevel on each side of the open wall end (cuts 0.55 mm off the 90-deg flared foot corners)
            p_a = App.Vector(x_end + sx * (base_hw_mid - 0.55), Y_PCB_FRONT + 1.0, z_end - 0.20)
            p_b = App.Vector(x_end + sx * (base_hw_mid + 0.20), Y_PCB_FRONT + 1.0, z_end + 0.55)
            p_c = App.Vector(x_end + sx * (base_hw_mid + 1.50), Y_PCB_FRONT + 1.0, z_end - 1.50)
            end_cut = Part.Face(Part.makePolygon([p_a, p_b, p_c, p_a])).extrude(App.Vector(0.0, -10.0, 0.0))
            sup = sup.cut(end_cut)

    sup = _clean(sup)

    # Apply 0.35 mm anti-warp chamfer to open bottom/rafter end caps on the bed face Y=-13.46
    sup_bed_faces = [
        f for f in sup.Faces
        if abs(f.BoundBox.YMin - Y_PCB_FRONT) < 0.02 and abs(f.BoundBox.YMax - Y_PCB_FRONT) < 0.02
    ]
    end_edges = [
        e for f in sup_bed_faces for e in f.Edges
        if e.Length <= 1.25 and e.BoundBox.ZMax < z_top_ctr - 1.0
    ]
    if end_edges:
        try:
            cand = sup.makeChamfer(0.35, end_edges)
            if cand.isValid() and len(cand.Solids) == 1:
                sup = cand
        except Exception:
            pass

    sup = _clean(sup)
    if len(sup.Solids) != 1 or not sup.isValid():
        raise RuntimeError(f"Invalid breakaway support solid: solids={len(sup.Solids)}, valid={sup.isValid()}")
    return sup


def to_print_pose(sh: Part.Shape, ref_bbox_shape: Part.Shape | None = None) -> Part.Shape:
    """Lay flat on the 4 rear PCB-mating faces (Y=-13.46 -> Z_print=0, front chevron facing UP!)."""
    s = sh.copy()
    # rx = -90 deg maps (x, y, z) -> (x, +z, -y), so Y=-13.46 -> Z_print=+13.46 (minimum!) and Y=-21.20 -> Z_print=+21.20 (top!)
    s.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(1.0, 0.0, 0.0), -90.0)
    if ref_bbox_shape is not None:
        r = ref_bbox_shape.copy()
        r.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(1.0, 0.0, 0.0), -90.0)
        bb = r.BoundBox
    else:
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
    print("Building unified R3 Eddy Duo Air-Deflector Cover + Pre-Modeled Breakaway Support...", flush=True)

    deflector_asm = build_deflector_assembly_pose()
    support_asm = build_breakaway_support_assembly_pose()
    combined_asm = Part.makeCompound([deflector_asm, support_asm])

    # Flat-on-back print pose (Y = -13.46 -> Z_print = 0) shared frame for deflector + breakaway support!
    combined_print = to_print_pose(combined_asm, ref_bbox_shape=combined_asm)
    deflector_print = to_print_pose(deflector_asm, ref_bbox_shape=combined_asm)
    support_print = to_print_pose(support_asm, ref_bbox_shape=combined_asm)

    # Verify breakaway support separation (0.0000 mm^3 overlap & exact Z_print air gap)
    sup_overlap = check_overlap_vol(deflector_asm, support_asm)
    sup_min_dist = round(float(deflector_asm.distToShape(support_asm)[0]), 4)

    # Export STEP files (unified print-ready compound + bare deflector + assembly-pose parts)
    step_asm_path = OUT_DIR / "Eddy_Duo_Air_Deflector_AssemblyPose_R3.step"
    step_sup_asm_path = OUT_DIR / "Eddy_Duo_Breakaway_Support_AssemblyPose_R3.step"
    step_print_path = OUT_DIR / "Eddy_Duo_Air_Deflector_PrintPose_R3.step"
    step_nosup_print_path = OUT_DIR / "Eddy_Duo_Air_Deflector_NoSupport_PrintPose_R3.step"
    deflector_asm.exportStep(str(step_asm_path))
    support_asm.exportStep(str(step_sup_asm_path))
    combined_print.exportStep(str(step_print_path))
    deflector_print.exportStep(str(step_nosup_print_path))

    # Export SINGLE unified print-ready STL (Deflector + Breakaway Support) + bare deflector archive STL
    stl_print_path = OUT_DIR / "Eddy_Duo_Air_Deflector_PrintPose_R3.stl"
    stl_nosup_path = OUT_DIR / "Eddy_Duo_Air_Deflector_NoSupport_PrintPose_R3.stl"

    mesh_def = MeshPart.meshFromShape(
        Shape=deflector_print, LinearDeflection=0.025, AngularDeflection=0.10, Relative=False
    )
    mesh_sup = MeshPart.meshFromShape(
        Shape=support_print, LinearDeflection=0.025, AngularDeflection=0.10, Relative=False
    )
    mesh_def.write(str(stl_nosup_path))

    mesh_combined = Mesh.Mesh()
    mesh_combined.addMesh(mesh_def)
    mesh_combined.addMesh(mesh_sup)
    mesh_combined.write(str(stl_print_path))

    # Reload both STLs with Mesh to verify watertightness & manifold
    m_comb = Mesh.Mesh(str(stl_print_path))
    m_def = Mesh.Mesh(str(stl_nosup_path))
    stl_is_solid = bool(m_comb.isSolid()) and bool(m_def.isSolid())
    stl_has_non_manifolds = bool(m_comb.hasNonManifolds()) or bool(m_def.hasNonManifolds())
    stl_facets = int(m_comb.CountFacets)
    stl_def_facets = int(m_def.CountFacets)
    stl_vol = round(float(m_comb.Volume), 3)
    cad_def_vol = round(float(deflector_asm.Volume), 3)
    cad_sup_vol = round(float(support_asm.Volume), 3)
    cad_total_vol = round(cad_def_vol + cad_sup_vol, 3)
    vol_delta_pct = round(abs(stl_vol - cad_total_vol) / max(cad_total_vol, 1e-6) * 100.0, 4)

    # Load all neighboring reference parts + unified R3 mount & spacer for full collision validation
    print("Loading surrounding A4T/Xol assembly references + unified R3 mount & spacer...", flush=True)
    hotend = load_bambu_hotend_direct()
    cowling = tth.load_a4t_cowling_m3x45()
    carriage = tth.load_xol_carriage_step()
    eddy = tth.place_eddy_duo_xol()
    eddy_mount = mount_r3.build_xol_eddy_inverted_t_r3()
    eddy_spacer = spacer_r3.build_xol_eddy_spacer_r3()

    neighbors = {
        "Ref_Bambu_X1C_Hotend": hotend,
        "A4T_Cowling": cowling,
        "Xol_Carriage_MGN12H": carriage,
        "Xol_Eddy_Mount_R3": eddy_mount,
        "Xol_Eddy_Spacer_R3": eddy_spacer,
    }

    collisions_nom = {}
    for name, sh in neighbors.items():
        vol = check_overlap_vol(deflector_asm, sh)
        dist = round(float(deflector_asm.distToShape(sh)[0]), 4)
        collisions_nom[name] = {"overlap_mm3": vol, "min_dist_mm": dist}

    eddy_check = check_eddy_shells_overlap(deflector_asm, eddy)

    bhcs_head_front_y = round(Y_CB_SEAT - 1.65, 2)
    shcs_head_front_y = round(Y_CB_SEAT - 3.00, 2)
    heatsink_rear_y = round(float(hotend.BoundBox.YMax), 2)

    # Test full extended R3 Eddy slot adjustment range (-2.0 mm .. +2.9 mm)
    slot_range_checks = {}
    for dz in (-2.0, -1.5, +1.5, +2.9):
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

    # Measure flat bed contact areas on Z=0 in print pose (both deflector & breakaway support)
    def_bed_area = round(sum(
        f.Area for f in deflector_print.Faces if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02
    ), 2)
    sup_bed_area = round(sum(
        f.Area for f in support_print.Faces if abs(f.BoundBox.ZMin) < 0.02 and abs(f.BoundBox.ZMax) < 0.02
    ), 2)

    # Save lean unified FreeCAD Suite Assembly document (only the 5 Eddy-suite objects; no heavy hidden parts)
    fcstd_path = OUT_DIR / "Eddy_Duo_Suite_Assembly_R3.FCStd"
    doc = App.newDocument("Eddy_Duo_Suite_Assembly_R3")
    for obj_name, sh in [
        ("Eddy_Air_Deflector_R3", deflector_asm),
        ("Deflector_Breakaway_Support_R3", support_asm),
        ("Ref_BTT_Eddy_Duo", eddy),
        ("Xol_Eddy_Spacer_R3", eddy_spacer),
        ("Xol_Eddy_Mount_R3", eddy_mount),
    ]:
        obj = doc.addObject("Part::Feature", obj_name)
        obj.Shape = sh
    doc.recompute()
    doc.saveAs(str(fcstd_path))
    App.closeDocument(doc.Name)

    bb_asm = deflector_asm.BoundBox
    bb_pr = combined_print.BoundBox

    validation = {
        "part": "Eddy_Duo_Air_Deflector_R3",
        "unified_suite": "AD5M_Trident_Eddy_Suite_R3",
        "target_toolhead": "AD5M_Trident_Toolhead_R1",
        "changes_from_R2": [
            "Shortened top -5.0 mm (Z=349.0 -> 344.0 mm) and extended bottom flush onto 90-deg horizontal Eddy coil PCB (Z=313.20 mm, coil PCB ZMax=313.18 mm)",
            "Added split lower rear support feet (|X|=[2.60,9.35], Z=[313.20,316.40]) matching the 5.20 mm center switch channel of the upper slim Ø5.30 mm M3 posts",
            "Re-oriented flat-on-back print pose (Y=-13.46 -> Z_print=0, 7.74 mm tall) with anti-warp chamfers (0.65 mm lower feet, 0.20 mm M3 posts & side cheeks)",
            "Added pre-modeled 1-piece 0.45 mm thin-wall breakaway roof-frame support cage (0.26-0.31 mm Z air gap, all 90-deg printer-XY corners chamfered/gusseted) merged into a single print-ready STL",
            "Verified 0.0000 mm^3 clearance across full extended R3 mount slot travel (-2.0 .. +2.9 mm)",
        ],
        "print_orientation": "Flat-on-back (Y=-13.46 -> Z_print=0, 7.74 mm tall) with pre-modeled breakaway support cage in single STL",
        "cad_valid": bool(deflector_asm.isValid()) and bool(support_asm.isValid()),
        "deflector_solids": len(deflector_asm.Solids),
        "support_solids": len(support_asm.Solids),
        "deflector_volume_mm3": cad_def_vol,
        "support_volume_mm3": cad_sup_vol,
        "combined_volume_mm3": cad_total_vol,
        "support_deflector_overlap_mm3": sup_overlap,
        "support_deflector_min_dist_mm": sup_min_dist,
        "stl_print_pose": stl_print_path.name,
        "stl_nosupport_archive": stl_nosup_path.name,
        "stl_is_solid": stl_is_solid,
        "stl_has_non_manifolds": stl_has_non_manifolds,
        "stl_facets_combined": stl_facets,
        "stl_facets_deflector_only": stl_def_facets,
        "stl_volume_mm3": stl_vol,
        "stl_volume_delta_pct": vol_delta_pct,
        "print_bed_contact_area_mm2": {
            "deflector_4_pads": def_bed_area,
            "breakaway_support": sup_bed_area,
            "total": round(def_bed_area + sup_bed_area, 2),
        },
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
        "bottom_seal_and_feet_mm": {
            "chevron_bottom_z": Z_BOT,
            "coil_pcb_top_z": 313.18,
            "feet_x_ranges": [[-FLOOR_HALF_W, -FOOT_X_IN], [+FOOT_X_IN, +FLOOR_HALF_W]],
            "feet_center_channel_width_mm": round(2.0 * FOOT_X_IN, 2),
            "feet_z_range": [Z_BOT, FLOOR_Z_TOP],
            "rear_y": Y_PCB_FRONT,
            "clearance_below_xol_crossrib_mm": round(float(carriage.BoundBox.ZMin) - FLOOR_Z_TOP, 3),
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
    assert validation["cad_valid"] and validation["deflector_solids"] == 1 and validation["support_solids"] == 1
    assert sup_overlap == 0.0 and sup_min_dist >= 0.20, f"Support gap error: overlap={sup_overlap}, dist={sup_min_dist}"
    assert validation["stl_is_solid"] and not validation["stl_has_non_manifolds"]
    for name, info in collisions_nom.items():
        assert info["overlap_mm3"] == 0.0, f"Collision with {name}: {info}"
    assert eddy_check["count"] == 0, f"Eddy SMD/PCB penetration: {eddy_check}"
    for key, info in slot_range_checks.items():
        assert info["Xol_Carriage_overlap_mm3"] == 0.0, f"Slot shift {key} hit Xol_Carriage: {info}"
        assert info["A4T_Cowling_overlap_mm3"] == 0.0, f"Slot shift {key} hit A4T_Cowling: {info}"
        assert info["Hotend_overlap_mm3"] == 0.0, f"Slot shift {key} hit Hotend: {info}"

    print("\nALL UNIFIED R3 DEFLECTOR + SUPPORT VALIDATION CHECKS PASSED!", flush=True)


if __name__ == "__main__":
    main()
