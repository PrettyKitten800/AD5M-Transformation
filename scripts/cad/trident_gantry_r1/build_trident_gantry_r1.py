"""Parametric FreeCAD + Blender MANIFOLD builder for AD5M Voron Trident + BFI-VT Gantry (`AD5M_VoronTrident_Gantry_R1`).

Adapts the official Voron Trident CAD (ba_drive_units, xy_left/right_upper/lower) and official Voron BFI-VT
BREP (BFI.step) directly into the uncut AD5M_Frame.STEP + AD5M_Enclosure.STEP with the user's 3x 300mm MGN12H rails
(top-mounted horizontal bare 300mm MGN12 X-rail on flat Z=385mm XY_Joint_Upper pads, clearing both CoreXY belt planes):

  1. Native BREP Subframe Adapters (zero steel drilling, 60/40 split Y-subframe fits <= 182.3mm bed):
       - VT_Y_Subframe_Front_R/L & VT_Y_Subframe_Rear_R/L (horizontal MGN12H Y-rail shelf on X=+-160, Z=331; captive M5 hex pockets)
       - VT_Rear_Drive_Saddle_R/L (AD5M rear top-deck 6x factory M4/M5 holes -> official a/b_stepper 4x side-entry M5 slots)
       - VT_Front_BFI_Saddle_R/L (AD5M front corner 4x M4 holes -> solid double-shear 2020 straddle block for BFI-VT)
  2. Official Voron BFI-VT BREP Parts (extracted directly from BFI.step):
       - VT_BFI_Housing_R/L (R @ Z_BELT_A=374, L @ Z_BELT_B=364), VT_BFI_Carrier_R/L, VT_BFI_Front_Cover_R/L
  3. Official Voron Trident Rear A/B Drive Parts (from reference Voron-Trident/STLs/Gantry/ba_drive_units/):
       - VT_A_Stepper_Lower/Upper, VT_B_Stepper_Lower/Upper, VT_Cover_Bearing_R/L
  4. Surgically Remixed Official Voron Trident XY Joints (via Blender 5.2 MANIFOLD Booleans, pure-rotation official Y orientation):
       - VT_XY_Joint_R_Lower/Upper & VT_XY_Joint_L_Lower/Upper:
           * MGN9H (15x16) Y-pad widened to |X|=173.8mm for MGN12H (20x20) 4x M3 mounting centered on X=+-160.0
           * 2020 X-extrusion socket plugged cleanly on Upper (|X|=[96.5..131.5] + inboard rail tongue to |X|=81.0)
             with vertical M3x4.6x5.7 heat-set pockets for the uncut 300mm MGN12 X-rail on top (Z=385.0)

Exports all 24 parts in outputs/AD5M_VoronTrident_Gantry_R1/ (parts/ + parts_print_pose/ Z=0 STLs), hardware/belt refs,
full assembly STEP, 9-pose kinematic motion simulation + CoreXY belt-length invariance + BFI stroke validation.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

import FreeCAD as App
import Import
import Mesh
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
FRAME_STEP = REPO / "reference" / "AD5M_gantry_research" / "official_frame_model" / "AD5M_Frame.STEP"
ENC_STEP   = REPO / "reference" / "AD5M_gantry_research" / "official_frame_model" / "AD5M_Enclosure.STEP"
BFI_STEP   = REPO / "reference" / "Voron_BFI" / "source" / "VoronBFI-main" / "CAD" / "BFI.step"
VT_GANTRY  = REPO / "reference" / "Voron_Trident" / "Voron-Trident" / "STLs" / "Gantry"
STOCK_MESH_DIR = REPO / "outputs" / "Stock_Voron_Trident_Ref" / "meshes"
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")

OUT_DIR        = REPO / "outputs" / "AD5M_VoronTrident_Gantry_R1"
PARTS_DIR      = OUT_DIR / "parts"
PRINT_POSE_DIR = OUT_DIR / "parts_print_pose"

# ==============================================================================
# MASTER DATUM TABLE (Native AD5M_Frame.STEP & trident_assembly.step matched, mm)
# ==============================================================================
Z_STEEL_BOT   = 405.63
Z_STEEL_TOP   = 406.83
Z_DECK_MOUNT  = 405.40             # 0.23mm clear below top flange underside
DZ_RAISE      = 6.500              # Raise entire gantry +6.50mm for 6.5mm Left Y-rail spacer (clears Z-leadscrew heads)
DZ_STOCK      = -16.770 + DZ_RAISE # -10.270: Vertical shift from Stock Voron Trident 250 (Z_BELT_A=374 -> 363.73)

X_YRAIL       = 165.000            # Horizontal MGN12H Y-rail center directly on AD5M secondary rail (+5mm outboard to seat 100% on steel)
DX_XY_OUT     = 23.500             # Outboard shift so trimmed XY_Joint body sits directly on MGN12H Y-carriage
X_IDLER       = 141.000 + DX_XY_OUT  # 164.50mm (collinear across Drives Idler1, BFI-VT, & Moving XY Pin1)
X_XY_PIN2     = 127.760 + DX_XY_OUT  # 151.26mm (Moving XY Pin2 inboard offset)
X_MOTOR       = 111.000 + DX_XY_OUT  # 134.50mm (shifted A/B stepper pulley center)
X_IDLER2      = 107.000 + DX_XY_OUT  # 130.50mm (shifted Rear Idler2 center)
Y_REAR_OUTER  = 174.000            # Rear outer face of official a/b_stepper
Y_MOTOR       = 150.000            # 24.00mm forward of Y_REAR_OUTER
Y_FRONT_OUTER = -172.000           # Front outer face of official BFI-VT Trident_Housing (front cover Y=-176, clears frame)
Y_FRONT_IDLER = -142.500           # Front Trident idler pulley center Y (+2.4mm clear of XY-joint @ Y_YC=-100; +5.6mm clear of front frame @ Y=-180.82)

Y_YRAIL_MIN   = -151.500           # 300mm Y-rail [-151.5 .. +148.5] (12x M3 @ 25mm: -139.0 .. +136.0)
Y_YRAIL_MAX   = 148.500
Z_YRAIL_BASE  = 314.230 + DZ_RAISE # 320.730: 6.50mm spacer on Left secondary steel rail (314.23), 16.50mm spacer on Right (304.23)
Z_XY_BOT      = 327.230 + DZ_RAISE # 333.730: Top of MGN12H Y-block (13.0mm stack) -> XY_Joint sits Z=[333.73..374.73]

Z_DRIVE_BOT   = 336.230 + DZ_RAISE # 342.730: Bottom of a/b_stepper_lower ([342.73..374.73], cover [374.73..382.73], 48mm motor [294.73..342.73])
Z_BELT_B      = 347.230 + DZ_RAISE # 353.730: LOWER belt B mid-plane [350.73..356.73]
Z_BELT_A      = 357.230 + DZ_RAISE # 363.730: UPPER belt A mid-plane [360.73..366.73]

Z_X2020_MIN   = 342.230 + DZ_RAISE # 348.730: Virtual 20x20 X-socket vertical span [348.73..368.73], top Z_XY_TOP=374.73
Z_X2020_MAX   = 362.230 + DZ_RAISE # 368.730
Z_XRAIL_BASE  = 368.230 + DZ_RAISE # 374.730: Virtual X-rail top plane [374.73..382.73] on XY_Joint_Upper

Y_YC_NOM      = 0.000              # Nominal gantry Y-carriage center (travel [-100.0 .. +88.0] = 188mm)
DY_YBLK       = 3.500              # MGN12H Y-carriage +3.5mm rearward offset under XY_Joints (clears Idler Pin 2 & rear NEMA17 motor @ Y=+102)
X_C_NOM       = 0.000

HS_M3_D       = 4.00               # M3 x 4.6mm OD x 5.7mm heat-set pocket
SHCS_M3_CLR   = 3.40
SHCS_M4_CLR   = 4.40
SHCS_M5_CLR   = 5.40


# ==============================================================================
# FREECAD GEOMETRY HELPERS
# ==============================================================================
def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def cyl_z(x: float, y: float, r: float, z0: float, z1: float) -> Part.Shape:
    return Part.makeCylinder(r, z1 - z0, App.Vector(x, y, z0), App.Vector(0, 0, 1))


def cyl_x(x0: float, x1: float, y: float, z: float, r: float) -> Part.Shape:
    return Part.makeCylinder(r, x1 - x0, App.Vector(x0, y, z), App.Vector(1, 0, 0))


def cyl_y(x: float, y0: float, y1: float, z: float, r: float) -> Part.Shape:
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def chamfered_box_z(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    ch_fl: float = 0.0,
    ch_fr: float = 0.0,
    ch_rr: float = 0.0,
    ch_rl: float = 0.0,
) -> Part.Shape:
    pts: List[App.Vector] = []
    pts.append(App.Vector(x0 + ch_fl, y0, z0) if ch_fl > 0.0 else App.Vector(x0, y0, z0))
    if ch_fr > 0.0:
        pts.extend([App.Vector(x1 - ch_fr, y0, z0), App.Vector(x1, y0 + ch_fr, z0)])
    else:
        pts.append(App.Vector(x1, y0, z0))
    if ch_rr > 0.0:
        pts.extend([App.Vector(x1, y1 - ch_rr, z0), App.Vector(x1 - ch_rr, y1, z0)])
    else:
        pts.append(App.Vector(x1, y1, z0))
    if ch_rl > 0.0:
        pts.extend([App.Vector(x0 + ch_rl, y1, z0), App.Vector(x0, y1 - ch_rl, z0)])
    else:
        pts.append(App.Vector(x0, y1, z0))
    if ch_fl > 0.0:
        pts.append(App.Vector(x0, y0 + ch_fl, z0))
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, 0, z1 - z0))


def hex_prism_z(cx: float, cy: float, af: float, z0: float, z1: float, rot_deg: float = 0.0) -> Part.Shape:
    r = af / math.sqrt(3.0)
    pts = [
        App.Vector(
            cx + r * math.cos(math.radians(60 * k + 30 + rot_deg)),
            cy + r * math.sin(math.radians(60 * k + 30 + rot_deg)),
            z0,
        )
        for k in range(6)
    ]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, 0, z1 - z0))


def hex_prism_x(x0: float, x1: float, cy: float, cz: float, af: float, rot_deg: float = 0.0) -> Part.Shape:
    r = af / math.sqrt(3.0)
    pts = [
        App.Vector(
            x0,
            cy + r * math.cos(math.radians(60 * k + rot_deg)),
            cz + r * math.sin(math.radians(60 * k + rot_deg)),
        )
        for k in range(6)
    ]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(x1 - x0, 0, 0))


def hex_prism_y(cx: float, y0: float, y1: float, cz: float, af: float, rot_deg: float = 0.0) -> Part.Shape:
    r = af / math.sqrt(3.0)
    pts = [
        App.Vector(
            cx + r * math.cos(math.radians(60 * k + 30 + rot_deg)),
            y0,
            cz + r * math.sin(math.radians(60 * k + 30 + rot_deg)),
        )
        for k in range(6)
    ]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, y1 - y0, 0))


def make_closed_xy_wire(segs: List[Tuple]) -> Part.Wire:
    """Build a closed planar XY wire from ('L', p0, p1), ('A', center, r, a0_deg, a1_deg),
    and ('E', center, rx, ry, a0_deg, a1_deg) segments with exact vertex snapping.
    """
    pts_list = []
    for s in segs:
        if s[0] == "L":
            pts_list.append(("L", s[1], s[2]))
        elif s[0] == "E":
            _, (cx, cy), rx, ry, a0, a1 = s
            n_sub = 16
            pts_e = [
                (
                    cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n_sub)),
                    cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n_sub)),
                )
                for k in range(n_sub + 1)
            ]
            for k in range(n_sub):
                pts_list.append(("L", pts_e[k], pts_e[k + 1]))
        else:
            _, (cx, cy), r, a0, a1 = s
            p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
            am = math.radians(0.5 * (a0 + a1))
            pm = (cx + r * math.cos(am), cy + r * math.sin(am))
            p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
            pts_list.append(("A", p0, pm, p1))
    edges = []
    n = len(pts_list)
    for i, item in enumerate(pts_list):
        nxt = pts_list[(i + 1) % n]
        p0 = item[1]
        p1 = nxt[1]
        if item[0] == "L":
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-6:
                edges.append(Part.makeLine(App.Vector(p0[0], p0[1], 0.0), App.Vector(p1[0], p1[1], 0.0)))
        else:
            pm = item[2]
            edges.append(Part.Arc(
                App.Vector(p0[0], p0[1], 0.0),
                App.Vector(pm[0], pm[1], 0.0),
                App.Vector(p1[0], p1[1], 0.0),
            ).toShape())
    return Part.Wire(edges)


def fillet_strip_cutter(
    p0: App.Vector,
    p1: App.Vector,
    n1: App.Vector,
    n2: App.Vector,
    r: float,
    pad: float = 0.40,
) -> Part.Shape:
    """Boolean cutter removing a straight convex edge p0->p1 with inward face normals n1, n2
    to leave a true circular R=r fillet along the edge.
    """
    u1 = App.Vector(n1); u1.normalize()
    u2 = App.Vector(n2); u2.normalize()
    c = p0 + u1 * r + u2 * r
    v0 = p0 + u1 * r
    vm = c - (u1 + u2) * (r / math.sqrt(2.0))
    v1 = p0 + u2 * r
    v2 = v1 - u1 * pad
    v3 = p0 - u1 * pad - u2 * pad
    v4 = v0 - u2 * pad
    w = Part.Wire([
        Part.Arc(v0, vm, v1).toShape(),
        Part.makeLine(v1, v2),
        Part.makeLine(v2, v3),
        Part.makeLine(v3, v4),
        Part.makeLine(v4, v0),
    ])
    return Part.Face(w).extrude(p1 - p0)


def chamfered_solid_from_wire(
    wire: Part.Wire,
    z0: float,
    z1: float,
    ch: float,
    chamfer_top: bool = True,
    step_mm: float = 0.30,
) -> Part.Shape:
    """Build a valid OCCT solid from a closed planar XY wire with a ch x 45deg chamfer at top
    (z1, chamfer_top=True) or bottom (z0, chamfer_top=False) via mitered CCW offset lofting.
    """
    pts2d: List[Tuple[float, float]] = []
    for e in wire.Edges:
        if isinstance(e.Curve, Part.Line):
            pts = [e.Vertexes[0].Point, e.Vertexes[1].Point]
            if e.Orientation == "Reversed":
                pts = list(reversed(pts))
            cand = [(pts[0].x, pts[0].y)]
        else:
            n = max(4, int(math.ceil(e.Length / step_mm)))
            raw = e.discretize(Number=n + 1)
            if e.Orientation == "Reversed":
                raw = list(reversed(raw))
            cand = [(p.x, p.y) for p in raw[:-1]]
        for px, py in cand:
            if not pts2d or math.hypot(px - pts2d[-1][0], py - pts2d[-1][1]) > 1e-4:
                pts2d.append((px, py))
    while len(pts2d) > 2 and math.hypot(pts2d[-1][0] - pts2d[0][0], pts2d[-1][1] - pts2d[0][1]) < 1e-4:
        pts2d.pop()

    area2 = sum(
        pts2d[i][0] * pts2d[(i + 1) % len(pts2d)][1] - pts2d[(i + 1) % len(pts2d)][0] * pts2d[i][1]
        for i in range(len(pts2d))
    )
    if area2 < 0:
        pts2d.reverse()

    n_pts = len(pts2d)
    in_pts = []
    for i in range(n_pts):
        px, py = pts2d[(i - 1) % n_pts]
        cx, cy = pts2d[i]
        nx, ny = pts2d[(i + 1) % n_pts]
        v0x, v0y = cx - px, cy - py
        v1x, v1y = nx - cx, ny - cy
        l0, l1 = math.hypot(v0x, v0y), math.hypot(v1x, v1y)
        t0x, t0y = v0x / l0, v0y / l0
        t1x, t1y = v1x / l1, v1y / l1
        n0x, n0y = -t0y, t0x
        n1x, n1y = -t1y, t1x
        bx, by = n0x + n1x, n0y + n1y
        bl = math.hypot(bx, by)
        if bl < 1e-6:
            ux, uy, d = n0x, n0y, ch
        else:
            ux, uy = bx / bl, by / bl
            d = ch / max(0.25, ux * n0x + uy * n0y)
        in_pts.append((cx + ux * d, cy + uy * d))

    def mk_poly(xy_list: List[Tuple[float, float]], z: float) -> Part.Wire:
        vecs = [App.Vector(x, y, z) for x, y in xy_list] + [App.Vector(xy_list[0][0], xy_list[0][1], z)]
        return Part.makePolygon(vecs)

    if chamfer_top:
        z_split = z1 - ch
        if z_split <= z0 + 1e-4:
            return Part.makeLoft([mk_poly(pts2d, z0), mk_poly(in_pts, z1)], True, True)
        body = Part.Face(mk_poly(pts2d, z0)).extrude(App.Vector(0, 0, z_split - z0))
        cap = Part.makeLoft([mk_poly(pts2d, z_split), mk_poly(in_pts, z1)], True, True)
        return clean(body.fuse(cap))
    z_split = z0 + ch
    if z1 <= z_split + 1e-4:
        return Part.makeLoft([mk_poly(in_pts, z0), mk_poly(pts2d, z1)], True, True)
    cap = Part.makeLoft([mk_poly(in_pts, z0), mk_poly(pts2d, z_split)], True, True)
    body = Part.Face(mk_poly(pts2d, z_split)).extrude(App.Vector(0, 0, z1 - z_split))
    return clean(cap.fuse(body))


def clean(shape: Part.Shape) -> Part.Shape:
    try:
        s = shape.removeSplitter()
        if s.isValid() and len(s.Solids) == len(shape.Solids):
            return s
    except Exception:
        pass
    return shape


def _convex_90_edges(shape: Part.Shape, skip_fn=None):
    out = []
    for e in shape.Edges:
        if e.Length < 1.8:
            continue
        if isinstance(e.Curve, Part.Circle) and e.Curve.Radius < 4.5:
            continue
        if not isinstance(e.Curve, (Part.Line, Part.Circle)):
            continue
        faces = shape.ancestorsOfType(e, Part.Face)
        if len(faces) != 2:
            continue
        f1, f2 = faces
        u_mid = 0.5 * (e.FirstParameter + e.LastParameter)
        p = e.valueAt(u_mid)
        if skip_fn and skip_fn(p, e):
            continue
        try:
            uv1 = f1.Surface.parameter(p); n1 = f1.normalAt(*uv1)
            if f1.Orientation == "Reversed": n1 = -n1
            uv2 = f2.Surface.parameter(p); n2 = f2.normalAt(*uv2)
            if f2.Orientation == "Reversed": n2 = -n2
        except Exception:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, n1.dot(n2)))))
        if not (65.0 < ang < 115.0):
            continue
        bis = n1 + n2
        if bis.Length < 1e-6:
            continue
        bis.normalize()
        if not shape.isInside(p - bis * 0.25, 1e-4, True):
            continue
        out.append((e, p, e.tangentAt(u_mid)))
    return out


def _apply_edge_op(
    cur: Part.Shape, pts: List[App.Vector], d_vals: Tuple[float, ...], op: str, single_fallback: bool = True
) -> Tuple[Part.Shape, bool]:
    if not pts:
        return cur, False

    def match_edges(sh: Part.Shape, p_list: List[App.Vector]) -> List[Part.Edge]:
        res = []
        used_idx = set()
        for pt in p_list:
            best_i = -1; bd = 0.22
            for idx, e in enumerate(sh.Edges):
                if idx in used_idx:
                    continue
                um = 0.5 * (e.FirstParameter + e.LastParameter)
                dist = (e.valueAt(um) - pt).Length
                if dist < bd:
                    bd = dist; best_i = idx
            if best_i >= 0:
                used_idx.add(best_i)
                res.append(sh.Edges[best_i])
        return res

    def try_edges(sh: Part.Shape, es: List[Part.Edge], d: float) -> Tuple[Part.Shape, bool]:
        if not es:
            return sh, False
        try:
            tr = sh.makeFillet(d, es) if op == "fillet" else sh.makeChamfer(d, es)
            bb0, bb1 = sh.BoundBox, tr.BoundBox
            no_bulge = (
                bb1.XMin >= bb0.XMin - 1e-3 and bb1.XMax <= bb0.XMax + 1e-3 and
                bb1.YMin >= bb0.YMin - 1e-3 and bb1.YMax <= bb0.YMax + 1e-3 and
                bb1.ZMin >= bb0.ZMin - 1e-3 and bb1.ZMax <= bb0.ZMax + 1e-3
            )
            if no_bulge and tr.isValid() and len(tr.Solids) == 1 and 0.80 * sh.Volume < tr.Volume < sh.Volume:
                return tr, True
        except Exception:
            pass
        return sh, False

    for d in d_vals:
        es = match_edges(cur, pts)
        nxt, ok = try_edges(cur, es, d)
        if ok:
            return nxt, True

    es_all = match_edges(cur, pts)
    vmap: Dict[Tuple[float, float, float], List[int]] = {}
    for i, e in enumerate(es_all):
        for v in e.Vertexes:
            vmap.setdefault((round(v.X, 2), round(v.Y, 2), round(v.Z, 2)), []).append(i)
    used = set(); groups = []
    for i in range(len(es_all)):
        if i in used: continue
        grp = []; q = [i]; used.add(i)
        while q:
            u = q.pop(); grp.append(u)
            for v in es_all[u].Vertexes:
                for nb in vmap[(round(v.X, 2), round(v.Y, 2), round(v.Z, 2))]:
                    if nb not in used:
                        used.add(nb); q.append(nb)
        groups.append([pts[j] for j in grp])

    changed = False
    for grp_pts in sorted(groups, key=len, reverse=True):
        ok_grp = False
        for d in d_vals:
            es = match_edges(cur, grp_pts)
            nxt, ok = try_edges(cur, es, d)
            if ok:
                cur = nxt; ok_grp = True; changed = True; break
        if not ok_grp and single_fallback and len(grp_pts) > 1:
            for pt in grp_pts:
                for d in d_vals:
                    es = match_edges(cur, [pt])
                    nxt, ok = try_edges(cur, es, d)
                    if ok:
                        cur = nxt; changed = True; break
    return cur, changed


def bevel_solid_exterior(
    shape: Part.Shape,
    d_main: float = 0.65,
    d_bed: float = 0.60,
    r_vert: float = 1.40,
    bed_normal: App.Vector | None = None,
    skip_fn=None,
    outer_loops_only: bool = False,
) -> Part.Shape:
    cur = clean(shape)
    cands = _convex_90_edges(cur, skip_fn)
    if r_vert > 0.0 and bed_normal is not None:
        v_pts = [p for e, p, t in cands if isinstance(e.Curve, Part.Line) and abs(t.dot(bed_normal)) > 0.95]
        cur, chg = _apply_edge_op(cur, v_pts, (r_vert, max(0.8, r_vert * 0.65)), "fillet", single_fallback=True)
        if chg:
            cands = _convex_90_edges(cur, skip_fn)

    planar = []
    for f in cur.Faces:
        if f.Surface.__class__.__name__ != "Plane":
            continue
        fn = f.normalAt(f.ParameterRange[0], f.ParameterRange[2])
        if f.Orientation == "Reversed":
            fn = -fn
        prio = 0 if (bed_normal is not None and abs(fn.dot(bed_normal)) > 0.95) else 1
        planar.append((prio, -f.Area, f.Area, f.CenterOfMass))
    planar.sort(key=lambda x: (x[0], x[1]))

    for prio, _, area, fc in planar:
        live_f = None
        for cf in cur.Faces:
            if cf.Surface.__class__.__name__ == "Plane" and (cf.CenterOfMass - fc).Length < 0.05:
                live_f = cf; break
        if live_f is None:
            continue
        ow_set = set()
        for oe in live_f.OuterWire.Edges:
            pm = oe.valueAt(0.5 * (oe.FirstParameter + oe.LastParameter))
            ow_set.add((round(pm.x, 2), round(pm.y, 2), round(pm.z, 2)))
        loop_pts = [p for _, p, _ in cands if (round(p.x, 2), round(p.y, 2), round(p.z, 2)) in ow_set]
        d0 = d_bed if prio == 0 else d_main
        if loop_pts:
            cur, chg = _apply_edge_op(
                cur, loop_pts, (d0, max(0.40, d0 * 0.72), 0.28), "chamfer", single_fallback=(prio == 0 or area >= 80.0)
            )
            if chg:
                cands = _convex_90_edges(cur, skip_fn)

    if not outer_loops_only:
        rem_pts = [p for e, p, _ in cands if e.Length >= 3.0]
        if rem_pts:
            cur, _ = _apply_edge_op(cur, rem_pts, (d_main * 0.85, 0.45, 0.28), "chamfer", single_fallback=True)
    return clean(cur)


def rot_shape(sh: Part.Shape, axis: Tuple[float, float, float], angle_deg: float, mirror_x: bool = False) -> Part.Shape:
    out = sh.copy()
    if abs(angle_deg) > 1e-6:
        out.rotate(App.Vector(0, 0, 0), App.Vector(*axis), angle_deg)
    if mirror_x:
        out = out.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
    return out


# ==============================================================================
# 1. NATIVE BREP AD5M MOUNTING ADAPTERS (NO Y-SUBFRAMES; RAILS ON SECONDARY FRAME RAILS)
# ==============================================================================
def build_yrail_spacers_split() -> Dict[str, Part.Shape]:
    """Six 3-piece (4-4-4) MGN12 Y-rail leveling spacers with 1.00mm expansion gaps:
      - Right: 16.50mm (Z=304.23 -> Z_YRAIL_BASE=320.73), Left: 6.50mm (Z=314.23 -> Z_YRAIL_BASE=320.73)
      - Drilled steel through-holes at k={2, 4, 7, 9}; underside M3 hex-nut pockets at k={0, 1, 3, 5, 6, 8, 10, 11}
      - Front blocks include Ø8.40x3.20mm underside pockets clearing the 2 protruding front Z-leadscrew screw heads.
    """
    z1 = Z_YRAIL_BASE
    drilled_k = {2, 4, 7, 9}
    blocks = [
        ("Front", -151.50, -52.00, range(0, 4)),
        ("Mid",   -51.00,  +48.00, range(4, 8)),
        ("Rear",  +49.00, +148.50, range(8, 12)),
    ]
    sides = [
        ("Right", +1.0, 304.230, [(170.68, -133.55), (170.66, -108.55)]),
        ("Left",  -1.0, 314.230, [(-170.71, -133.65), (-170.69, -108.66)]),
    ]
    out: Dict[str, Part.Shape] = {}
    for side_lbl, sx, z0, leadscrew_heads in sides:
        x0, x1 = (159.000, 175.000) if sx > 0 else (-175.000, -159.000)
        rx_rail = sx * X_YRAIL
        for blk_lbl, y0, y1, k_rng in blocks:
            sp = chamfered_box_z(x0, x1, y0, y1, z0, z1, ch_fl=1.5, ch_fr=1.5, ch_rr=1.5, ch_rl=1.5)
            sp = bevel_solid_exterior(
                sp, d_main=0.45, d_bed=0.0, r_vert=1.20, bed_normal=App.Vector(0, 0, 1),
                skip_fn=lambda p, e: (abs(p.z - z0) < 0.15 or abs(p.z - z1) < 0.15),
            )
            _e_top = [e for e in sp.Edges if all(abs(v.Point.z - z1) < 0.05 for v in e.Vertexes)]
            if _e_top:
                sp = clean(sp.makeChamfer(0.50, _e_top))
                assert sp.isValid() and len(sp.Solids) == 1, f"{side_lbl}_{blk_lbl} top chamfer invalid"
            _e_bot = [e for e in sp.Edges if all(abs(v.Point.z - z0) < 0.05 for v in e.Vertexes)]
            if _e_bot:
                sp = clean(sp.makeFillet(0.50, _e_bot))
                assert sp.isValid() and len(sp.Solids) == 1, f"{side_lbl}_{blk_lbl} bottom fillet invalid"
            for k in k_rng:
                yr = Y_YRAIL_MIN + 12.5 + k * 25.0
                sp = sp.cut(cyl_z(rx_rail, yr, SHCS_M3_CLR / 2.0, z0 - 0.5, z1 + 0.5))
                if k not in drilled_k:
                    rot = (-15.0 * sx) if k in (0, 1) else 0.0
                    sp = sp.cut(hex_prism_z(rx_rail, yr, 5.85, z0 - 0.5, z0 + 3.50, rot_deg=rot))
            if blk_lbl == "Front":
                for hx, hy in leadscrew_heads:
                    sp = sp.cut(cyl_z(hx, hy, 4.20, z0 - 0.5, z0 + 3.20))
            out[f"VT_{side_lbl}_YRail_Spacer_{blk_lbl}"] = clean(sp)
    return out


def build_rear_drive_riser_tool(side: int) -> Part.Shape:
    """Integrated sculpted AD5M top-deck mounting extension fused directly onto a/b_stepper_upper.
    Extends motor housing walls flush out to |X|=100.0mm & Y=129.0mm (#1 horn-free front blend),
    keeps |X|=173.50mm outboard wall flush with a concentric R=9mm Idler 1 arc & R=17mm AD5M frame
    corner clearance arc, adds a filleted 45deg gusseted outer mounting tab, Z=405.40 perimeter
    chamfer, 45deg cover-bearing step bevel, and properly oriented chamfered M4/M5 captive nut slots.
    """
    z_lo        = Z_DRIVE_BOT + 16.01   # +0.01mm clear above Lower
    z_flange_lo = Z_DRIVE_BOT + 26.00   # bottom of stock upper flange
    z_base      = Z_DRIVE_BOT + 31.55   # overlaps 0.45mm into stock Upper top
    z_deck_top  = Z_DRIVE_BOT + 32.00   # top of stock a/b_stepper_upper
    z_cov_clr   = Z_DRIVE_BOT + 41.27   # 1.26mm clear above VT_Cover_Bearing_R top
    z_top       = Z_DECK_MOUNT          # 405.40: top-deck print-bed contact plane

    def xz_wedge_r(y0: float, y1: float, pts_xz: List[Tuple[float, float]]) -> Part.Shape:
        vs = [App.Vector(px, y0, pz) for px, pz in pts_xz] + [App.Vector(pts_xz[0][0], y0, pts_xz[0][1])]
        return Part.Face(Part.makePolygon(vs)).extrude(App.Vector(0, y1 - y0, 0))

    def yz_wedge_r(x0: float, x1: float, pts_yz: List[Tuple[float, float]]) -> Part.Shape:
        vs = [App.Vector(x0, py, pz) for py, pz in pts_yz] + [App.Vector(x0, pts_yz[0][0], pts_yz[0][1])]
        return Part.Face(Part.makePolygon(vs)).extrude(App.Vector(x1 - x0, 0, 0))

    # 1. Closed CCW XY wires for U-riser (Z=z_base..397.60) and merged top cap + out_lip (Z=397.40..z_top)
    _cx_cor, _cy_cor, _r_cor = 159.99, 158.54, 17.00
    _a_cor0 = math.degrees(math.acos((173.50 - _cx_cor) / _r_cor))   # intersects X=173.50
    _a_cor1 = math.degrees(math.asin((174.00 - _cy_cor) / _r_cor))   # intersects Y=174.00
    _p_cor0 = (_cx_cor + _r_cor * math.cos(math.radians(_a_cor0)), _cy_cor + _r_cor * math.sin(math.radians(_a_cor0)))
    _p_cor1 = (_cx_cor + _r_cor * math.cos(math.radians(_a_cor1)), _cy_cor + _r_cor * math.sin(math.radians(_a_cor1)))

    _u_inner = [
        ("A", (102.50, 131.50), 2.50, 180.0, 270.0),   # front-inboard R2.5 corner -> (102.5, 129.0)
        ("L", (102.50, 129.00), (113.00, 129.00)),
        ("A", (113.00, 131.00), 2.00, 270.0, 360.0),   # front-inner corner -> (115.0, 131.0)
        ("L", (115.00, 131.00), (115.00, 167.00)),
        ("A", (118.00, 167.00), 3.00, 180.0,  90.0),   # rear-left concave corner -> (118.0, 170.0)
        ("L", (118.00, 170.00), (154.00, 170.00)),
        ("A", (154.00, 167.00), 3.00,  90.0,   0.0),   # rear-right concave corner -> (157.0, 167.0)
        ("L", (157.00, 167.00), (157.00, 129.80)),
        ("A", (159.50, 129.80), 2.50, 180.0, 270.0),   # front-inner-right corner -> (159.5, 127.3)
        ("L", (159.50, 127.30), (X_IDLER, 127.30)),
    ]
    _u_tail = [
        ("L", (173.50, 135.50), _p_cor0),
        ("A", (_cx_cor, _cy_cor), _r_cor, _a_cor0, _a_cor1),  # smooth R17 AD5M frame corner clearance
        ("L", _p_cor1, (102.50, 174.00)),
        ("A", (102.50, 171.50), 2.50, 90.0, 180.0),           # rear-inboard R2.5 corner -> (100.0, 171.5)
        ("L", (100.00, 171.50), (100.00, 131.50)),
    ]
    _w_u_riser = make_closed_xy_wire(
        _u_inner + [("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0)] + _u_tail
    )
    riser_u = chamfered_solid_from_wire(_w_u_riser, z_base, z_top, 0.55, chamfer_top=True)

    # 2. Lower inboard wall extension (#1 horn-free blend from Z=352.24 up to z_base+0.5, #22-#23 Y=171.50)
    _w_inb_pier = make_closed_xy_wire([
        ("A", (102.50, 131.50), 2.50, 180.0, 270.0),
        ("L", (102.50, 129.00), (112.20, 129.00)),
        ("L", (112.20, 129.00), (112.20, 171.50)),
        ("L", (112.20, 171.50), (101.50, 171.50)),
        ("A", (101.50, 170.00), 1.50, 90.0, 180.0),   # rear-inboard belt-tunnel R1.5 fillet
        ("L", (100.00, 170.00), (100.00, 131.50)),
    ])
    inb_wall     = Part.Face(_w_inb_pier).extrude(App.Vector(0, 0, z_base + 0.5 - z_lo)).translate(App.Vector(0, 0, z_lo))
    inb_flange   = box(108.00, 113.00, 129.00, 134.50, z_flange_lo, z_deck_top)
    inb_midfill  = box(108.00, 115.20, 131.00, 134.50, z_lo, z_flange_lo + 0.40)

    _dx_s, _dy_s = 7.20, 1.70
    _a_s, _b_s = _dx_s * 0.5, _dy_s * 0.5
    _r_s = (_a_s * _a_s + _b_s * _b_s) / (2.0 * _b_s)
    _th_s = math.degrees(2.0 * math.atan2(_b_s, _a_s))
    _x_s0, _x_s1 = 151.80, 159.00
    # #1-#5: Uniform R=1.40mm top-front fillet across motor deck (Z=z_flange_lo..z_deck_top) + flush outboard skirt under riser leg
    _w_deck_fil = make_closed_xy_wire([
        ("L", (110.00, 129.00), (_x_s0, 129.00)),
        ("A", (_x_s0, 129.00 - _r_s), _r_s, 90.0, 90.0 - _th_s),
        ("A", (_x_s1, 127.30 + _r_s), _r_s, 270.0 - _th_s, 270.0),
        ("L", (_x_s1, 127.30), (162.00, 127.30)),
        ("L", (162.00, 127.30), (162.00, 131.20)),
        ("L", (162.00, 131.20), (115.00, 131.20)),
        ("L", (115.00, 131.20), (115.00, 132.50)),
        ("L", (115.00, 132.50), (110.00, 132.50)),
        ("L", (110.00, 132.50), (110.00, 129.00)),
    ])
    _s_deck_fil = Part.Face(_w_deck_fil).extrude(App.Vector(0, 0, z_deck_top - z_flange_lo)).translate(App.Vector(0, 0, z_flange_lo))
    _e_deck_fil = [
        e for e in _s_deck_fil.Edges
        if abs(e.CenterOfMass.z - z_deck_top) < 0.05 and e.CenterOfMass.y < 129.05 and 110.5 < e.CenterOfMass.x < 161.5
    ]
    front_deck_fillet = clean(_s_deck_fil.makeFillet(1.40, _e_deck_fil))
    _w_out_skirt = make_closed_xy_wire([
        ("L", (157.00, 135.50), (157.00, 129.80)),
        ("A", (159.50, 129.80), 2.50, 180.0, 270.0),
        ("L", (159.50, 127.30), (X_IDLER, 127.30)),
        ("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0),
        ("L", (173.50, 135.50), (157.00, 135.50)),
    ])
    out_front_skirt = Part.Face(_w_out_skirt).extrude(App.Vector(0, 0, z_deck_top - z_flange_lo)).translate(App.Vector(0, 0, z_flange_lo))

    # #1-#6: Extend recessed front mid-pillars flush to Y=129.00 + C1 S-curve (left X=111.5..127.5, right X=141.5..156.0)
    _a_156 = 270.0 - math.degrees(math.asin((_x_s1 - 156.00) / _r_s))
    _y_156 = (127.30 + _r_s) - math.sqrt(_r_s * _r_s - (_x_s1 - 156.00) ** 2)
    front_left_mid_up = box(111.50, 127.50, 129.00, 131.25, z_lo, z_flange_lo + 0.50)
    _w_right_mid_up = make_closed_xy_wire([
        ("L", (141.50, 129.00), (_x_s0, 129.00)),
        ("A", (_x_s0, 129.00 - _r_s), _r_s, 90.0, 90.0 - _th_s),
        ("A", (_x_s1, 127.30 + _r_s), _r_s, 270.0 - _th_s, _a_156),
        ("L", (156.00, _y_156), (156.00, 131.25)),
        ("L", (156.00, 131.25), (141.50, 131.25)),
        ("L", (141.50, 131.25), (141.50, 129.00)),
    ])
    front_right_mid_up = Part.Face(_w_right_mid_up).extrude(App.Vector(0, 0, (z_flange_lo + 0.50) - z_lo)).translate(App.Vector(0, 0, z_lo))
    # #22-#23: Bridge curved belt-tunnel corner to X=115.50 @ Y=171.50 (0.87mm clear of Belt A/B at Y>=172.37)
    inb_rear_22_up = box(112.00, 115.50, 156.00, 171.50, z_lo, z_flange_lo + 0.50)
    # #10-#21: Fill rectangular inboard void flush to Z=352.24 mating plane, preserving R=11.10mm circular motor bore
    inb_void_fill_up = clean(
        box(111.50, 127.50, 138.00, 157.50, z_lo, z_flange_lo + 0.50)
        .cut(cyl_z(X_MOTOR, Y_MOTOR, 11.10, z_lo - 1.0, z_flange_lo + 1.5))
    )
    # #7/#9: Close unused M5 2020 alignment hole at (117.65, 158.73) flush with mating plane
    _m5_align_plug_up = cyl_z(117.65, 158.73, 3.45, z_lo, z_flange_lo + 0.50)

    riser = clean(
        riser_u.fuse(inb_wall).fuse(inb_flange).fuse(inb_midfill)
        .fuse(front_deck_fillet).fuse(out_front_skirt)
        .fuse(front_left_mid_up).fuse(front_right_mid_up)
        .fuse(inb_rear_22_up).fuse(inb_void_fill_up).fuse(_m5_align_plug_up)
    )

    # 4. Four unified M4x20 top-deck mounting bores + inner-well captive M4 hex nut slots (Z=388.20..392.00)
    # Bolts drop through AD5M top steel flange (Z=406.83..405.63) -> tip Z=386.83 (blind bore Z>=384.00)
    z_nut0, z_nut1 = 388.20, 392.00
    z_bore0 = 384.00
    af_m4, hf_m4 = 7.25, 3.625
    m4_mounts = (
        (161.25, 163.64, 157.00, -1),  # Rear-Outboard (factory M4, well entry at X=157)
        (161.25, 146.00, 157.00, -1),  # Front-Outboard (#1 moved to #2, well entry at #3 X=157)
        (108.15, 162.50, 115.00, +1),  # Rear-Inboard (#4/#5, well entry at X=115)
        (108.15, 142.64, 115.00, +1),  # Front-Inboard (#6 closed -> well entry at #7 X=115)
    )
    for bx, by, x_wall, open_dir in m4_mounts:
        riser = riser.cut(cyl_z(bx, by, SHCS_M4_CLR / 2.0, z_bore0, z_top + 1.0))
        riser = riser.cut(Part.makeCone(
            SHCS_M4_CLR / 2.0, SHCS_M4_CLR / 2.0 + 0.70, 0.70, App.Vector(bx, by, z_top - 0.50)
        ))
        riser = riser.cut(hex_prism_z(bx, by, af_m4, z_nut0, z_nut1, rot_deg=30.0))
        x_slot_0 = min(bx, x_wall + 0.50 * open_dir)
        x_slot_1 = max(bx, x_wall + 0.50 * open_dir)
        riser = riser.cut(box(x_slot_0, x_slot_1, by - hf_m4, by + hf_m4, z_nut0, z_nut1))
        riser = riser.cut(yz_wedge_r(x_slot_0, x_slot_1, [
            (by - hf_m4, z_nut0 + 0.05), (by + hf_m4, z_nut0 + 0.05),
            (by + hf_m4 - 0.50, z_nut0 - 0.50), (by - hf_m4 + 0.50, z_nut0 - 0.50),
        ]))
        x_in  = x_wall - 0.60 * open_dir
        x_out = x_wall + 0.20 * open_dir
        _w_in = Part.Face(Part.makePolygon([
            App.Vector(x_in, by - hf_m4, z_nut0), App.Vector(x_in, by + hf_m4, z_nut0),
            App.Vector(x_in, by + hf_m4, z_nut1), App.Vector(x_in, by - hf_m4, z_nut1),
            App.Vector(x_in, by - hf_m4, z_nut0),
        ])).OuterWire
        _w_out = Part.Face(Part.makePolygon([
            App.Vector(x_out, by - (hf_m4 + 0.80), z_nut0 - 0.80), App.Vector(x_out, by + (hf_m4 + 0.80), z_nut0 - 0.80),
            App.Vector(x_out, by + (hf_m4 + 0.80), z_nut1 + 0.80), App.Vector(x_out, by - (hf_m4 + 0.80), z_nut1 + 0.80),
            App.Vector(x_out, by - (hf_m4 + 0.80), z_nut0 - 0.80),
        ])).OuterWire
        riser = riser.cut(Part.makeLoft([_w_out, _w_in], True))

    # 5. Seamless rear-outboard corner fill (#3/#4) + rear wall seam fill (#5-#8) across Y=174.00
    _w_cor_fill = make_closed_xy_wire([
        ("L", (145.00, 172.00), (154.50, 172.00)),
        ("L", (154.50, 172.00), (154.50, 159.00)),
        ("L", (154.50, 159.00), (159.50, 154.50)),
        ("L", (159.50, 154.50), (171.50, 154.50)),
        ("L", (171.50, 154.50), (171.50, 151.00)),
        ("L", (171.50, 151.00), (173.50, 151.00)),
        ("L", (173.50, 151.00), _p_cor0),
        ("A", (_cx_cor, _cy_cor), _r_cor, _a_cor0, _a_cor1),
        ("L", _p_cor1, (145.00, 174.00)),
        ("L", (145.00, 174.00), (145.00, 172.00)),
    ])
    cor_fill_up = Part.Face(_w_cor_fill).extrude(App.Vector(0, 0, z_deck_top - z_lo)).translate(App.Vector(0, 0, z_lo))
    _w_rear_seam = make_closed_xy_wire([
        ("L", (100.00, 171.50), (102.50, 171.50)),
        ("L", (102.50, 171.50), (102.50, 172.00)),
        ("L", (102.50, 172.00), (155.00, 172.00)),
        ("L", (155.00, 172.00), (155.00, 174.00)),
        ("L", (155.00, 174.00), (102.50, 174.00)),
        ("A", (102.50, 171.50), 2.50, 90.0, 180.0),
    ])
    rear_seam_fill_up = Part.Face(_w_rear_seam).extrude(App.Vector(0, 0, z_deck_top - z_flange_lo)).translate(App.Vector(0, 0, z_flange_lo))

    # 6. #1-#2 Plug Upper Idler 1 (5.20mm) & Idler 2 (3.10mm) solidly for post-union R=2.55mm dowel bore cut
    _id1_plug_up = cyl_z(X_IDLER,  135.50, 5.20, z_flange_lo, z_deck_top)
    _id2_plug_up = cyl_z(X_IDLER2, 166.50, 3.10, z_flange_lo, z_deck_top)
    # Local reinforcement around #1 (119.00, 165.50) against Idler 2 pocket (0.50mm clearance to R=7.30 F695 flange)
    _m3_b1_sleeve = clean(
        cyl_z(119.00, 165.50, 3.85, Z_DRIVE_BOT + 19.77, Z_DRIVE_BOT + 26.97)
        .cut(cyl_z(X_IDLER2, 166.50, 7.80, Z_DRIVE_BOT + 18.77, Z_DRIVE_BOT + 27.77))
        .cut(cyl_z(119.00, 165.50, 2.20, Z_DRIVE_BOT + 18.77, Z_DRIVE_BOT + 27.77))
    )
    # #2/#3: Close unused split-face alignment pocket/bore at (|X|=166.44, Y=150.94) flush with split plane
    if side > 0:
        _out_align_plug_up = cyl_z(166.44, 150.94, 3.40, Z_DRIVE_BOT + 16.008, Z_DRIVE_BOT + 20.77)
    else:
        _out_align_plug_up = cyl_z(166.44, 150.94, 2.50, Z_DRIVE_BOT + 16.013, Z_DRIVE_BOT + 26.77)
    riser = clean(riser.fuse(cor_fill_up).fuse(rear_seam_fill_up).fuse(_id1_plug_up).fuse(_id2_plug_up).fuse(_m3_b1_sleeve).fuse(_out_align_plug_up))

    if side < 0:
        riser = riser.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
    return clean(riser)


# ==============================================================================
# 2. BLENDER 5.2 MANIFOLD TOOL FOR SURGICAL TRIDENT XY_JOINT & DRIVE TRANSFORMS
# ==============================================================================
def run_blender_remixes(tmp_dir: Path, raw_params: dict) -> dict:
    """Use Blender 5.2 MANIFOLD Booleans to position official Trident A/B drives and
    surgically adapt official Trident XY_Joint STLs (MGN9->MGN12H Y-pad + Option A bare 300mm MGN12 X-rail).
    Outputs assembled STLs + Z=0 print-pose STLs directly into OUT_DIR.
    """
    script = tmp_dir / "blender_remix.py"
    cfg_path = tmp_dir / "remix_cfg.json"
    cfg_path.write_text(json.dumps(raw_params, indent=2), encoding="utf-8")

    script.write_text(r'''
import json, math
from pathlib import Path
import bmesh, bpy
from mathutils import Matrix, Vector

cfg = json.loads(Path(r"''' + str(cfg_path) + r'''").read_text(encoding="utf-8"))
vt = Path(cfg["vt_dir"])
parts_dir = Path(cfg["parts_dir"])
pp_dir = Path(cfg["pp_dir"])

def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def load_stl(path):
    bpy.ops.wm.stl_import(filepath=str(path))
    return bpy.context.active_object

def apply_xf(obj, rot_x=0.0, rot_y=0.0, rot_z=0.0, mirror_x=False, mirror_y=False, translate=(0,0,0)):
    # Exact same sequential order as FreeCAD helper
    bpy.context.view_layer.objects.active = obj
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    if abs(rot_x) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(rot_x), 3, 'X'))
    if abs(rot_y) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(rot_y), 3, 'Y'))
    if abs(rot_z) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(rot_z), 3, 'Z'))
    if mirror_x:
        bmesh.ops.scale(bm, vec=(-1.0, 1.0, 1.0), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if mirror_y:
        bmesh.ops.scale(bm, vec=(1.0, -1.0, 1.0), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(translate))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()

def bool_op(target, tool_path, op):
    tool = load_stl(tool_path)
    mod = target.modifiers.new("Bool", "BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)

def ensure_manifold(obj):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()

def mesh_stats(obj, name, rel_src):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    vol = abs(bm.calc_volume())
    wt = all(e.is_manifold for e in bm.edges)
    bm.free()
    return {
        "name": name,
        "source": rel_src,
        "solids": 1,
        "valid": bool(wt),
        "volume_mm3": round(vol, 2),
        "bbox": {"x": [round(min(xs), 2), round(max(xs), 2)],
                 "y": [round(min(ys), 2), round(max(ys), 2)],
                 "z": [round(min(zs), 2), round(max(zs), 2)]},
        "step": None,
        "stl": f"outputs/AD5M_VoronTrident_Gantry_R1/parts/{name}.stl",
        "print_pose_stl": f"outputs/AD5M_VoronTrident_Gantry_R1/parts_print_pose/{name}_PrintPose.stl",
    }

def export_pair(obj, name, pp_rot_euler_deg):
    ensure_manifold(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    out_asm = parts_dir / f"{name}.stl"
    bpy.ops.wm.stl_export(filepath=str(out_asm), export_selected_objects=True)

    # Export Z=0 centered PrintPose
    pp = obj.copy()
    pp.data = obj.data.copy()
    bpy.context.collection.objects.link(pp)
    bpy.ops.object.select_all(action='DESELECT')
    pp.select_set(True)
    bpy.context.view_layer.objects.active = pp
    bm = bmesh.new()
    bm.from_mesh(pp.data)
    rx, ry, rz = pp_rot_euler_deg
    if abs(rx) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(rx), 3, 'X'))
    if abs(ry) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(ry), 3, 'Y'))
    if abs(rz) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0,0,0), matrix=Matrix.Rotation(math.radians(rz), 3, 'Z'))
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    cx = 0.5*(min(xs)+max(xs)); cy = 0.5*(min(ys)+max(ys)); z0 = min(zs)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((-cx, -cy, -z0)))
    bm.normal_update()
    bm.to_mesh(pp.data)
    bm.free()
    out_pp = pp_dir / f"{name}_PrintPose.stl"
    bpy.ops.wm.stl_export(filepath=str(out_pp), export_selected_objects=True)
    bpy.data.objects.remove(pp, do_unlink=True)

stats_out = []
# 1. Straight / trimmed official A/B Stepper Drives, Covers & X-Carriage parts
for item in cfg["straight_parts"]:
    clean_scene()
    src_path = Path(item["abs_path"]) if "abs_path" in item else (vt / item["rel"])
    o = load_stl(src_path)
    apply_xf(o, rot_x=item.get("rx",0), rot_y=item.get("ry",0), rot_z=item.get("rz",0), mirror_x=item.get("mx",False), translate=item["t"])
    for op, tool_p in item.get("ops", []):
        bool_op(o, tool_p, op)
    export_pair(o, item["name"], item["pp_rot"])
    stats_out.append(mesh_stats(o, item["name"], item.get("src_label", "Official Trident STL")))

# 2. Surgically Remixed Official Trident XY Joints (MGN12H Y-pad + Option A Bare MGN12 X-Rail clamp)
for item in cfg["xy_parts"]:
    clean_scene()
    o = load_stl(vt / item["rel"])
    apply_xf(o, rot_x=item.get("rx",0), rot_y=item.get("ry",0), rot_z=item.get("rz",0),
             mirror_x=item.get("mx",False), mirror_y=item.get("my",False), translate=item["t"])
    for op, tool_p in item["ops"]:
        bool_op(o, tool_p, op)
    export_pair(o, item["name"], item["pp_rot"])
    stats_out.append(mesh_stats(o, item["name"], "Remixed Trident STL (Blender MANIFOLD)"))

Path(cfg["stats_path"]).write_text(json.dumps(stats_out, indent=2), encoding="utf-8")
print("BLENDER_REMIX_DONE")
''', encoding="utf-8")

    proc = subprocess.run([str(BLENDER_EXE), "--background", "--python", str(script)], capture_output=True, text=True)
    if proc.returncode != 0 or "BLENDER_REMIX_DONE" not in proc.stdout:
        raise RuntimeError(f"Blender remix failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(Path(raw_params["stats_path"]).read_text(encoding="utf-8"))


# ==============================================================================
# HARDWARE REFERENCES & MAIN BUILD
# ==============================================================================
def make_nema17_ref(cx: float, cy: float, z_top: float, body_h: float = 48.0) -> Part.Shape:
    hw, ch = 21.15, 4.5
    z0 = z_top - body_h
    pts = [
        App.Vector(cx - hw + ch, cy - hw, z0),
        App.Vector(cx + hw - ch, cy - hw, z0),
        App.Vector(cx + hw, cy - hw + ch, z0),
        App.Vector(cx + hw, cy + hw - ch, z0),
        App.Vector(cx + hw - ch, cy + hw, z0),
        App.Vector(cx - hw + ch, cy + hw, z0),
        App.Vector(cx - hw, cy + hw - ch, z0),
        App.Vector(cx - hw, cy - hw + ch, z0),
    ]
    body = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, 0, body_h))
    boss = cyl_z(cx, cy, 11.0, z_top, z_top + 2.0)
    shaft = cyl_z(cx, cy, 2.5, z_top + 2.0, z_top + 24.0)
    return clean(body.fuse(boss).fuse(shaft))


def make_mgn12h_block_horiz(cx: float, cy: float, z_base: float, along_x: bool = False) -> Part.Shape:
    """Horizontal MGN12H carriage block (27.0 x 45.4 x 10.0mm above 3mm rail gap -> top at z_base+13)
    with true U-channel cut out over the 12x8mm rail profile.
    """
    if along_x:
        blk = box(cx - 22.7, cx + 22.7, cy - 13.5, cy + 13.5, z_base + 3.0, z_base + 13.0)
        return clean(blk.cut(box(cx - 23.0, cx + 23.0, cy - 6.2, cy + 6.2, z_base, z_base + 8.2)))
    blk = box(cx - 13.5, cx + 13.5, cy - 22.7, cy + 22.7, z_base + 3.0, z_base + 13.0)
    return clean(blk.cut(box(cx - 6.2, cx + 6.2, cy - 23.0, cy + 23.0, z_base, z_base + 8.2)))


def make_2020_x(x0: float, x1: float, yc: float, zc: float) -> Part.Shape:
    """Create a 20x20 T-slot profile along X from x0..x1 centered at (yc, zc)."""
    length = x1 - x0
    base = box(-10.0, 10.0, -10.0, 10.0, 0.0, length)
    cuts = [cyl_z(0.0, 0.0, 2.5, -0.5, length + 0.5)]
    for sx in (-1.0, 1.0):
        cuts.append(box(sx * 7.8 if sx > 0 else -10.2, 10.2 if sx > 0 else -7.8, -3.1, 3.1, -0.5, length + 0.5))
        cuts.append(box(sx * 4.5 if sx > 0 else -8.2, 8.2 if sx > 0 else -4.5, -5.6, 5.6, -0.5, length + 0.5))
    for sy in (-1.0, 1.0):
        cuts.append(box(-3.1, 3.1, sy * 7.8 if sy > 0 else -10.2, 10.2 if sy > 0 else -7.8, -0.5, length + 0.5))
        cuts.append(box(-5.6, 5.6, sy * 4.5 if sy > 0 else -8.2, 8.2 if sy > 0 else -4.5, -0.5, length + 0.5))
    sh = clean(base.cut(Part.makeCompound(cuts)))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90.0)
    sh.translate(App.Vector(x0, yc, zc))
    return sh


def make_mgn12_rail_x(x0: float, x1: float, y_back: float, zc: float, w: float = 12.0, h: float = 8.0, pitch: float = 25.0) -> Part.Shape:
    """Front-facing MGN12 X-rail mounted onto the front face of 2020 X-beam at y_back."""
    sh = box(x0, x1, y_back - h, y_back, zc - w * 0.5, zc + w * 0.5)
    n = int((x1 - x0) // pitch)
    rem = (x1 - x0) - (n - 1) * pitch
    holes = []
    for i in range(n):
        xh = x0 + rem * 0.5 + i * pitch
        holes.append(cyl_y(xh, y_back - h - 0.5, y_back + 0.5, zc, 1.75))
        holes.append(cyl_y(xh, y_back - h - 0.5, y_back - h + 4.0, zc, 3.00))
    return clean(sh.cut(Part.makeCompound(holes)))


def make_mgn12h_block_front(cx: float, y_back: float, zc: float) -> Part.Shape:
    """Front-facing MGN12H carriage block (45.4 x 10.0 x 27.0mm over 3mm rail gap) at y=[y_back-13, y_back-3]."""
    blk = box(cx - 22.7, cx + 22.7, y_back - 13.0, y_back - 3.0, zc - 13.5, zc + 13.5)
    return clean(blk.cut(box(cx - 23.0, cx + 23.0, y_back - 8.2, y_back + 0.5, zc - 6.2, zc + 6.2)))


def make_toolhead_envelope(stl_path: Path) -> Part.Shape:
    """Build a watertight Z/Y-banded BREP collision envelope from shifted Stock_Toolhead.stl."""
    m = Mesh.Mesh(str(stl_path))
    pts = [p.Vector for p in m.Points]
    bands = [(z0 + DZ_RAISE, z1 + DZ_RAISE) for z0, z1 in ((300.0, 315.0), (315.0, 338.0), (338.0, 345.0), (345.0, 371.8), (371.8, 405.4), (405.4, 415.0), (415.0, 435.0))]
    solids = []
    for idx, (z0, z1) in enumerate(bands):
        sub_all = [p for p in pts if z0 <= p.z <= z1]
        if not sub_all:
            continue
        za = min(p.z for p in sub_all) if idx == 0 else z0 - 0.1
        zb = max(p.z for p in sub_all) if idx == len(bands) - 1 else z1 + 0.1
        for sub in ([p for p in sub_all if p.y <= 0.0], [p for p in sub_all if p.y > 0.0]):
            if not sub:
                continue
            solids.append(box(min(p.x for p in sub), max(p.x for p in sub), min(p.y for p in sub), max(p.y for p in sub), za, zb))
    env = solids[0]
    for s in solids[1:]:
        env = env.fuse(s)
    return clean(env)


def extend_bfi_housing(sh: Part.Shape, z_belt: float) -> Tuple[Part.Shape, Part.Shape]:
    """Integrate the AD5M front top-deck mount (Z=405.40, 4x factory M4 holes + captive DIN 934 hex nut slots)
    directly onto mirrored Trident_Housing v2 (Right side, X=[135.5..172.5], Y=[-172..-127]).
    Returns (extended_housing, extension_only_solid).
    """
    z_h_top = sh.BoundBox.ZMax
    # Inboard wing on Trident_Housing v2 stops at Z=z_belt+10.08 (367.31); overlap cav_fill + inb_pil solidly!
    # Keep out_front/out_rear bottom at z_h_top - 1.20 (377.61 R / 367.61 L) to clear VT_BFI_Carrier (376.73 / 366.73).
    cav_fill  = box(135.55, 155.45, -161.40, -127.60, z_belt - 14.20, z_belt + 10.00)
    inb_pil   = box(135.50, 156.50, -171.50, -127.00, z_belt + 4.00, Z_DECK_MOUNT)
    out_front = box(155.50, 174.50, -171.50, -160.00, z_h_top - 1.20, Z_DECK_MOUNT)
    out_rear  = box(155.50, 174.50, -138.00, -127.00, z_h_top - 1.20, Z_DECK_MOUNT)
    top_plate = box(135.50, 174.50, -171.50, -127.00, 399.50, Z_DECK_MOUNT)
    ext_only  = clean(cav_fill.fuse(inb_pil).fuse(out_front).fuse(out_rear).fuse(top_plate))
    out = sh.fuse(ext_only)

    # Vertical idler-pin access slot in top bridge plate
    out = out.cut(box(161.0, 168.0, -154.0, -142.0, 399.0, Z_DECK_MOUNT + 1.0))

    # 4x factory AD5M front top-deck M4 bores + side-entry captive DIN 934 M4 hex nut slots (AF=7.25mm)
    for ym in (-166.41, -134.91):
        out = out.cut(cyl_z(147.50, ym, SHCS_M4_CLR / 2.0, 391.0, Z_DECK_MOUNT + 1.0))
        out = out.cut(hex_prism_z(147.50, ym, 7.25, 394.0, 397.8))
        out = out.cut(box(135.0, 147.50, ym - 3.625, ym + 3.625, 394.0, 397.8))

    out = out.cut(cyl_z(169.50, -166.41, SHCS_M4_CLR / 2.0, 391.0, Z_DECK_MOUNT + 1.0))
    out = out.cut(hex_prism_z(169.50, -166.41, 7.25, 394.0, 397.8, rot_deg=30.0))
    out = out.cut(box(169.50 - 3.625, 169.50 + 3.625, -166.41, -159.5, 394.0, 397.8))

    out = out.cut(cyl_z(169.50, -134.91, SHCS_M4_CLR / 2.0, 391.0, Z_DECK_MOUNT + 1.0))
    out = out.cut(hex_prism_z(169.50, -134.91, 7.25, 394.0, 397.8, rot_deg=30.0))
    out = out.cut(box(169.50 - 3.625, 169.50 + 3.625, -138.5, -134.91, 394.0, 397.8))
    return clean(out), ext_only


def load_bfi_brep_parts() -> Tuple[Dict[str, Part.Shape], Dict[str, Part.Shape]]:
    """Extract official Voron BFI-VT native BREP parts from BFI.step, mirror the 2020 mount
    inboard (X=[135.5..155.5]), align idler carrier outboard to X_IDLER=164.50mm, and
    extend VT_BFI_Housing_R/L directly up to AD5M top steel deck Z_DECK_MOUNT=405.40mm.
    """
    doc = App.newDocument("BFI_Load")
    Import.insert(str(BFI_STEP), doc.Name)
    raw_h = [o for o in doc.Objects if o.Label == "Trident_Housing v2"][0].Shape
    raw_c = [o for o in doc.Objects if o.Label == "V2_Trident_Front_Carrier v4"][0].Shape
    raw_f = [o for o in doc.Objects if o.Label == "V2_Trident_Front_Cover v1"][0].Shape

    # After mirroring raw BFI about X=0, idler sits at X=-175.12; shift dx_mir -> X_IDLER (164.50mm)
    dx_mir = X_IDLER - (-175.12)
    dy = Y_FRONT_OUTER - (-7.15)
    dz_r = Z_BELT_A - 93.33
    dz_l = Z_BELT_B - 93.33

    def xf(sh: Part.Shape, dz: float, mir_x: bool, ext_belt: float | None = None):
        out = sh.copy().mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        out.translate(App.Vector(dx_mir, dy, dz))
        ext_only = None
        if ext_belt is not None:
            out, ext_only = extend_bfi_housing(out, ext_belt)
        if mir_x:
            out = out.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
            if ext_only is not None:
                ext_only = clean(ext_only.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0)))
        if ext_belt is not None:
            return clean(out), ext_only
        return clean(out)

    h_r, ext_r = xf(raw_h, dz_r, False, Z_BELT_A)
    h_l, ext_l = xf(raw_h, dz_l, True, Z_BELT_B)
    parts = {
        "VT_BFI_Housing_R":     h_r,
        "VT_BFI_Carrier_R":     xf(raw_c, dz_r, False),
        "VT_BFI_Front_Cover_R": xf(raw_f, dz_r, False),
        "VT_BFI_Housing_L":     h_l,
        "VT_BFI_Carrier_L":     xf(raw_c, dz_l, True),
        "VT_BFI_Front_Cover_L": xf(raw_f, dz_l, True),
    }
    App.closeDocument(doc.Name)
    return parts, {"R": ext_r, "L": ext_l}


def export_brep_part(name: str, sh: Part.Shape, pp_rot: Tuple[Tuple[float, float, float], float]) -> Dict:
    step_p = PARTS_DIR / f"{name}.step"
    stl_p  = PARTS_DIR / f"{name}.stl"
    pp_p   = PRINT_POSE_DIR / f"{name}_PrintPose.stl"
    sh.exportStep(str(step_p))
    MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.04, AngularDeflection=0.14, Relative=False).write(str(stl_p))

    ax, ang = pp_rot
    pp = sh.copy()
    if abs(ang) > 1e-6:
        bb0 = pp.BoundBox
        c0 = App.Vector(0.5*(bb0.XMin+bb0.XMax), 0.5*(bb0.YMin+bb0.YMax), 0.5*(bb0.ZMin+bb0.ZMax))
        pp.rotate(c0, App.Vector(*ax), ang)
    bb = pp.BoundBox
    pp.translate(App.Vector(-0.5*(bb.XMin+bb.XMax), -0.5*(bb.YMin+bb.YMax), -bb.ZMin))
    MeshPart.meshFromShape(Shape=pp, LinearDeflection=0.04, AngularDeflection=0.14, Relative=False).write(str(pp_p))

    return {
        "name": name,
        "source": "Native BREP",
        "solids": len(sh.Solids),
        "valid": bool(sh.isValid()),
        "volume_mm3": round(sh.Volume, 2),
        "bbox": {"x": [round(sh.BoundBox.XMin, 2), round(sh.BoundBox.XMax, 2)],
                 "y": [round(sh.BoundBox.YMin, 2), round(sh.BoundBox.YMax, 2)],
                 "z": [round(sh.BoundBox.ZMin, 2), round(sh.BoundBox.ZMax, 2)]},
        "step": str(step_p.relative_to(REPO)),
        "stl": str(stl_p.relative_to(REPO)),
        "print_pose_stl": str(pp_p.relative_to(REPO)),
    }


def yz_wedge(x0: float, x1: float, pts_yz: List[Tuple[float, float]]) -> Part.Shape:
    vs = [App.Vector(x0, py, pz) for py, pz in pts_yz] + [App.Vector(x0, pts_yz[0][0], pts_yz[0][1])]
    return Part.Face(Part.makePolygon(vs)).extrude(App.Vector(x1 - x0, 0, 0))


def xy_wedge(z0: float, z1: float, pts_xy: List[Tuple[float, float]]) -> Part.Shape:
    vs = [App.Vector(px, py, z0) for px, py in pts_xy] + [App.Vector(pts_xy[0][0], pts_xy[0][1], z0)]
    return Part.Face(Part.makePolygon(vs)).extrude(App.Vector(0, 0, z1 - z0))


def xz_wedge(y0: float, y1: float, pts_xz: List[Tuple[float, float]]) -> Part.Shape:
    vs = [App.Vector(px, y0, pz) for px, pz in pts_xz] + [App.Vector(pts_xz[0][0], y0, pts_xz[0][1])]
    return Part.Face(Part.makePolygon(vs)).extrude(App.Vector(0, y1 - y0, 0))


def _export_side_tools(
    tmp_dir: Path,
    side_tag: str,
    sx: float,
    items: List[Tuple[str, Part.Shape, bool]],
    tools: Dict[str, Path],
    dz_shift: float = 0.0,
) -> None:
    """Mirror tool shapes across X when sx < 0 (when requested), optionally shift +Z, and export STLs."""
    for tag, shp, needs_mirror in items:
        if sx < 0 and needs_mirror:
            shp = shp.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        if abs(dz_shift) > 1e-6:
            shp = shp.copy()
            shp.translate(App.Vector(0, 0, dz_shift))
        p = tmp_dir / f"tool_{side_tag}_{tag}.stl"
        MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.03, AngularDeflection=0.10, Relative=False).write(str(p))
        tools[f"{side_tag}_{tag}"] = p


def make_xy_joint_tools(tmp_dir: Path, y_yc: float) -> Dict[str, Path]:
    """Build exact BREP additive/subtractive tools for XY_Joint_Upper and XY_Joint_Lower."""
    global Z_XY_BOT, Z_X2020_MIN, Z_X2020_MAX
    _saved_xy_z = (Z_XY_BOT, Z_X2020_MIN, Z_X2020_MAX)
    Z_XY_BOT, Z_X2020_MIN, Z_X2020_MAX = 327.230, 342.230, 362.230
    tools: Dict[str, Path] = {}
    zc_x = 0.5 * (Z_X2020_MIN + Z_X2020_MAX)

    for side_tag, sx in [("R", +1.0), ("L", -1.0)]:
        # 1. Cleanly slice off outboard Y-carriage foot/tab (#5/#6) at |X| > 149.85 + DX_XY_OUT
        tab_cut = box(
            149.85 + DX_XY_OUT, 210.0, y_yc - 30.0, y_yc + 35.0, Z_XY_BOT - 2.0, Z_XY_BOT + 28.0
        )

        # 2. Uniform full-height MGN12 X-rail brace (#10->#11 @ Z=368.23) + rear wall/hole cleanup (#1-#14)
        xrail_back_main = box(104.0, 154.68, y_yc + 6.02, y_yc + 16.00, 346.20, 368.23)
        _v_fl = [e for e in xrail_back_main.Edges if abs(e.CenterOfMass.x - 104.0) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 6.02)) < 0.05]
        if _v_fl:
            xrail_back_main = clean(xrail_back_main.makeFillet(2.00, _v_fl))
        _e_xbt = [e for e in xrail_back_main.Edges if abs(e.CenterOfMass.z - 368.23) < 0.05 and (
            abs(e.CenterOfMass.x - 104.0) < 0.05 or
            abs(e.CenterOfMass.y - (y_yc + 6.02)) < 0.05 or
            (e.CenterOfMass.x < 106.1 and e.CenterOfMass.y < y_yc + 8.1)
        )]
        if _e_xbt:
            xrail_back_main = clean(xrail_back_main.makeChamfer(0.80, _e_xbt))
        _e_xbb = [e for e in xrail_back_main.Edges if (
            (abs(e.CenterOfMass.z - 346.20) < 0.05 and (
                abs(e.CenterOfMass.x - 104.0) < 0.05 or
                abs(e.CenterOfMass.y - (y_yc + 6.02)) < 0.05 or
                abs(e.CenterOfMass.x - 154.68) < 0.05 or
                (e.CenterOfMass.x < 106.1 and e.CenterOfMass.y < y_yc + 8.1)
            )) or
            (abs(e.CenterOfMass.x - 154.68) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 6.02)) < 0.05)
        )]
        if _e_xbb:
            xrail_back_main = clean(xrail_back_main.makeFillet(0.80, _e_xbb))
        if side_tag == "L":
            # #1 & #4: seal Y=5.80..6.02 internal gap past X-rail slot (X=150.30..159.00) and above slot (Z=358.46..368.23)
            xy_up_rearfill = clean(
                box(123.50, 169.20, y_yc + 10.50, y_yc + 16.00, 352.23, 368.23)
                .fuse(box(150.30, 159.00, y_yc + 5.00, y_yc + 16.00, 352.23, 368.23))
                .fuse(box(140.10, 159.00, y_yc + 5.00, y_yc + 10.60, 358.46, 368.23))
                .cut(cyl_z(164.502, y_yc - 0.500, 8.50, 352.00, 369.00))
            )
        else:
            # #7-#10 & #8: seal Y=5.80..6.02 gap above X-rail slot and X=150.30..162.00 rear cavity (flush Z=352.23)
            xy_up_rearfill = clean(
                box(123.50, 169.20, y_yc + 10.50, y_yc + 16.00, 352.23, 368.23)
                .fuse(box(150.30, 162.00, y_yc + 5.00, y_yc + 16.00, 352.23, 366.50))
                .fuse(box(140.10, 162.00, y_yc + 5.00, y_yc + 10.60, 358.46, 366.50))
            )
        def _arc_pt(cx: float, cy: float, r: float, a0d: float, a1d: float, zz: float, p0: App.Vector, p1: App.Vector) -> Part.Edge:
            rm = math.radians(0.5 * (a0d + a1d))
            pm = App.Vector(cx + r * math.cos(rm), cy + r * math.sin(rm), zz)
            return Part.Arc(p0, pm, p1).toShape()
        # #6->#7 & #10: flush curved front block matching Lower's exact R=4.00mm arc + R=0.60mm bottom fillet
        _cx10 = 142.85 if side_tag == "L" else 142.81
        _cy10, _r10 = y_yc - 1.00, 4.00
        _x10 = 140.10
        _y10 = _cy10 - math.sqrt(_r10 * _r10 - (_x10 - _cx10) ** 2)
        _a0, _a1 = math.atan2(_y10 - _cy10, _x10 - _cx10), -math.pi / 2.0
        _am = 0.5 * (_a0 + _a1)
        _dx_rs, _dy_rs = 3.50, 1.998
        _r_rs = (_dx_rs * _dx_rs + _dy_rs * _dy_rs) / (4.0 * _dy_rs)
        _c1rx, _c1ry = 151.262 - _dx_rs, y_yc - 5.00 + _r_rs
        _c2rx, _c2ry = 151.262, y_yc - 3.002 - _r_rs
        _ux_rs, _uy_rs = (_c2rx - _c1rx) / (2.0 * _r_rs), (_c2ry - _c1ry) / (2.0 * _r_rs)
        _ang_rs = math.degrees(math.atan2(_uy_rs, _ux_rs))
        if side_tag == "L":
            _x10_u = 139.80
            _y10_u = _cy10 - math.sqrt(_r10 * _r10 - (_x10_u - _cx10) ** 2)
            _a0_u = math.atan2(_y10_u - _cy10, _x10_u - _cx10)
            _am_u = 0.5 * (_a0_u + _a1)
            _q0 = App.Vector(_x10_u, y_yc - 1.50, 352.24)
            _q1 = App.Vector(_x10_u, _y10_u, 352.24)
            _qm = App.Vector(_cx10 + _r10 * math.cos(_am_u), _cy10 + _r10 * math.sin(_am_u), 352.24)
            _q2 = App.Vector(_cx10, y_yc - 5.00, 352.24)
            _q3 = App.Vector(148.50, y_yc - 5.00, 352.24)
            _q4 = App.Vector(148.50, y_yc - 1.50, 352.24)
            _wf = Part.Wire([
                Part.makeLine(_q0, _q1),
                Part.Arc(_q1, _qm, _q2).toShape(),
                Part.makeLine(_q2, _q3),
                Part.makeLine(_q3, _q4),
                Part.makeLine(_q4, _q0),
            ])
        else:
            # #1->#2 & #3 on R_Upper: extend face #1 continuously into #2 along G1 tangent S-curve
            _q0 = App.Vector(_x10, y_yc - 1.50, 352.24)
            _q1 = App.Vector(_x10, _y10, 352.24)
            _qm = App.Vector(_cx10 + _r10 * math.cos(_am), _cy10 + _r10 * math.sin(_am), 352.24)
            _q2 = App.Vector(_cx10, y_yc - 5.00, 352.24)
            _q3 = App.Vector(_c1rx, y_yc - 5.00, 352.24)
            _qm_s = App.Vector(0.5 * (_c1rx + _c2rx), 0.5 * (_c1ry + _c2ry), 352.24)
            _q4 = App.Vector(151.262, y_yc - 3.002, 352.24)
            _q5 = App.Vector(151.262, y_yc - 1.50, 352.24)
            _wf = Part.Wire([
                Part.makeLine(_q0, _q1),
                Part.Arc(_q1, _qm, _q2).toShape(),
                Part.makeLine(_q2, _q3),
                _arc_pt(_c1rx, _c1ry, _r_rs, -90.0, _ang_rs, 352.24, _q3, _qm_s),
                _arc_pt(_c2rx, _c2ry, _r_rs, _ang_rs + 180.0, 90.0, 352.24, _qm_s, _q4),
                Part.makeLine(_q4, _q5),
                Part.makeLine(_q5, _q0),
            ])
        up_front_67 = Part.Face(_wf).extrude(App.Vector(0, 0, 365.00 - 352.24))
        if side_tag == "L":
            _v_uf_fo = [e for e in up_front_67.Edges if abs(e.CenterOfMass.x - 148.50) < 0.05 and abs(e.CenterOfMass.y - (y_yc - 5.00)) < 0.05]
            if _v_uf_fo:
                up_front_67 = clean(up_front_67.makeFillet(1.00, _v_uf_fo))
        # #2 + full pass: R=1.20mm concave inside corner (Z=358.46..366.80, clearing X-rail slot Z<=358.46)
        _ic_cx, _ic_cy, _ic_r = 138.90, y_yc + 4.82, 1.20
        _ic0 = App.Vector(140.20, y_yc + 6.12, 358.46)
        _ic1 = App.Vector(_ic_cx, y_yc + 6.12, 358.46)
        _ic2 = App.Vector(_ic_cx, y_yc + 6.02, 358.46)
        _icm = App.Vector(_ic_cx + _ic_r * math.cos(math.radians(45.0)), _ic_cy + _ic_r * math.sin(math.radians(45.0)), 358.46)
        _ic3 = App.Vector(140.10, _ic_cy, 358.46)
        _ic4 = App.Vector(140.20, _ic_cy, 358.46)
        _wic = Part.Wire([
            Part.makeLine(_ic0, _ic1),
            Part.makeLine(_ic1, _ic2),
            Part.Arc(_ic2, _icm, _ic3).toShape(),
            Part.makeLine(_ic3, _ic4),
            Part.makeLine(_ic4, _ic0),
        ])
        up_ic_cove = Part.Face(_wic).extrude(App.Vector(0, 0, 366.80 - 358.46))

        # #2 & uniform print-face chamfer: 0.80mm x 45deg top cap (Z=366.40..368.23) eliminating 1.40mm stock chamfer
        _cx_p2, _cy_p2, _r_p2 = 151.262, y_yc - 13.740, 9.10
        _cx_nk, _cy_nk, _r_nk = 159.050, y_yc - 23.000, 3.00
        _ang_p2nk = math.degrees(math.atan2(_cy_nk - _cy_p2, _cx_nk - _cx_p2))
        _ang_cv0 = math.degrees(math.acos((140.10 - 134.162) / 8.00))
        _y_cv_top = (y_yc - 9.313) + 8.00 * math.sin(math.radians(_ang_cv0))
        _w_up_top = make_closed_xy_wire([
            ("L", (136.00, y_yc + 18.50), (136.00, y_yc + 6.02)),
            ("L", (136.00, y_yc + 6.02), (138.90, y_yc + 6.02)),
            ("A", (138.90, y_yc + 4.82), 1.20, 90.0, 0.0),
            ("L", (140.10, y_yc + 4.82), (140.10, _y_cv_top)),
            ("A", (134.162, y_yc - 9.313), 8.00, _ang_cv0, 0.0),
            ("L", (142.162, y_yc - 9.313), (142.162, _cy_p2)),
            ("A", (_cx_p2, _cy_p2), _r_p2, 180.0, 360.0 + _ang_p2nk),
            ("A", (_cx_nk, _cy_nk), _r_nk, 180.0 + _ang_p2nk, 90.0),
            ("L", (159.050, y_yc - 20.000), (168.300, y_yc - 20.000)),
            ("E", (168.300, y_yc - 15.800), 4.600, 4.200, -90.0, 0.0),
            ("L", (172.900, y_yc - 15.800), (172.900, y_yc + 17.300)),
            ("A", (171.700, y_yc + 17.300), 1.20, 0.0, 90.0),
            ("L", (171.700, y_yc + 18.500), (136.00, y_yc + 18.50)),
        ])
        up_top_cap = chamfered_solid_from_wire(_w_up_top, 366.40, 368.23, 0.80, chamfer_top=True)
        xrail_back = clean(xrail_back_main.fuse(xy_up_rearfill).fuse(up_front_67).fuse(up_ic_cove).fuse(up_top_cap))

        def fuse_all(shapes: List[Part.Shape]) -> Part.Shape:
            out = shapes[0]
            for s in shapes[1:]:
                out = out.fuse(s)
            return clean(out)

        xrail_loclr_base = box(103.5, 154.72, y_yc + 5.80, y_yc + 16.20, 346.19, 352.50)
        # #12-#14, #15-#16 & #23: trim Lower front tower flush to |X|=170.00 + 1.00mm top-outboard (#23) + 1.20mm rear-outboard (#15-#16) chamfers
        lo_front_trim    = box(170.00, 180.00, y_yc - 21.00, y_yc - 5.00, 341.00, 353.00)
        lo_ch23          = xz_wedge(y_yc - 21.00, y_yc - 5.00, [(169.00, 352.50), (170.50, 352.50), (170.50, 351.23), (170.00, 351.23), (169.00, 352.23)])
        lo_ch1516        = xy_wedge(341.00, 353.00, [(168.80, y_yc - 8.05), (170.00, y_yc - 9.25), (170.50, y_yc - 9.25), (170.50, y_yc - 7.40), (168.80, y_yc - 7.40)])
        if side_tag == "L":
            # #3/#4 + #9-#11: trim cheek & stock rear foot past |X|=140.10 across full Y span + 45deg plane X+Z=468.13
            _loclr_45 = xz_wedge(y_yc + 5.00, y_yc + 19.00, [
                (139.50, Z_XY_BOT - 1.0),
                (141.90, Z_XY_BOT - 1.0),
                (139.50, Z_XY_BOT + 1.40),
            ])
            xrail_loclr = clean(xrail_loclr_base.fuse(lo_front_trim).fuse(
                box(135.00, 140.10, y_yc - 6.00, y_yc + 19.00, Z_XY_BOT - 1.0, 353.00)
            ).fuse(_loclr_45))
        else:
            _r_front_trim = box(170.00, 180.00, y_yc - 21.00, y_yc + 10.00, 342.23, 353.00)
            _r_deck_18    = box(167.00, 175.00, y_yc - 10.00, y_yc - 4.00, 342.23, 353.00).common(
                cyl_z(164.502, y_yc - 0.500, 9.34, 342.23, 353.00)
            )
            xrail_loclr = clean(xrail_loclr_base.fuse(_r_front_trim).fuse(_r_deck_18))
        if side_tag == "L":
            lo_ext_89   = box(140.10, 155.50, y_yc - 2.20, y_yc + 16.00, 342.00, 346.18)
            lo_fill_inb = box(140.90, 155.00, y_yc + 10.50, y_yc + 16.00, 327.23, 346.18)
            _q0l = App.Vector(_x10, y_yc - 2.20, Z_XY_BOT)
            _q1l = App.Vector(_x10, _y10, Z_XY_BOT)
            _qml = App.Vector(_cx10 + _r10 * math.cos(_am), _cy10 + _r10 * math.sin(_am), Z_XY_BOT)
            _q2l = App.Vector(_cx10, y_yc - 5.00, Z_XY_BOT)
            _q3l = App.Vector(157.80, y_yc - 5.00, Z_XY_BOT)
            _q4l = App.Vector(157.80, y_yc + 5.80, Z_XY_BOT)
            _q5l = App.Vector(150.30, y_yc + 5.80, Z_XY_BOT)
            _q6l = App.Vector(150.30, y_yc - 2.20, Z_XY_BOT)
            _wfl = Part.Wire([
                Part.makeLine(_q0l, _q1l),
                Part.Arc(_q1l, _qml, _q2l).toShape(),
                Part.makeLine(_q2l, _q3l),
                Part.makeLine(_q3l, _q4l),
                Part.makeLine(_q4l, _q5l),
                Part.makeLine(_q5l, _q6l),
                Part.makeLine(_q6l, _q0l),
            ])
            lo_front_23 = Part.Face(_wfl).extrude(App.Vector(0, 0, 352.23 - Z_XY_BOT))
            # #1: fill unnecessary outboard pocket flush at Z=352.23
            lo_fill_out = box(154.72, 170.00, y_yc + 5.50, y_yc + 16.00, 327.23, 352.23)
            xy_lowfill  = clean(lo_ext_89.fuse(lo_fill_inb).fuse(lo_fill_out).fuse(lo_front_23))
        else:
            lo_ext_89   = box(138.50, 154.72, y_yc - 2.20, y_yc + 16.00, 342.00, 346.18)
            lo_fill_inb = box(138.50, 155.00, y_yc + 10.50, y_yc + 16.00, 327.23, 346.18)
            xy_lowfill  = clean(lo_ext_89.fuse(lo_fill_inb))

        xy_rearcut  = box(95.0, 210.0, y_yc + 16.00, y_yc + 40.0, Z_XY_BOT - 2.0, Z_XY_BOT + 45.0)
        xrail_m3cut = Part.makeCompound([
            clean(
                cyl_y(xh, y_yc + 5.50, y_yc + 19.00, zc_x, SHCS_M3_CLR / 2.0)
                .fuse(hex_prism_y(xh, y_yc + 15.00, y_yc + 19.00, zc_x, 5.85, rot_deg=0.0))
            )
            for xh in (137.50, 112.50)
        ])
        xrail_slot = box(
            136.0, 150.30, y_yc - 2.20, y_yc + 6.02, 346.00, 358.46
        )

        # 2b. Plug old #1/#2 clamping holes (|X|=148.20, Y=0.80) & add 4x clamping bolts #10,#11,#3,#7 + M3 hex nut pockets
        # 25.00mm x Ø5.00mm dowel pin socket specs (25.40mm blind cavity, Ø5.10mm / R=2.55mm circular bores)
        _belt_b_pin = (342.23, 352.23, 334.73, 360.13)  # (bay_lo, bay_hi, pin_z0, pin_z1)
        _belt_a_pin = (352.23, 362.23, 341.33, 366.73)
        _pin_specs = (
            ((164.502, y_yc - 0.500) + _belt_b_pin, (151.262, y_yc - 13.740) + _belt_a_pin)
            if side_tag == "R"
            else ((164.502, y_yc - 0.500) + _belt_a_pin, (151.262, y_yc - 13.740) + _belt_b_pin)
        )
        up_plug_1 = Part.makeCompound(
            [cyl_z(148.25, y_yc + 0.75, 3.60, 358.46, 368.23)]
            + [cyl_z(px, py, 3.10, bay_hi, 368.23) for px, py, _bay_lo, bay_hi, _z0, _z1 in _pin_specs]
        )
        lo_plug_2 = Part.makeCompound(
            [
                cyl_z(148.16, y_yc + 0.82,  3.00, 327.23, 346.00),
                cyl_z(148.16, y_yc - 6.28,  2.90, Z_XY_BOT, 335.50),   # #8: remove unused bottom pocket
                cyl_z(166.75, y_yc - 14.00, 3.30, Z_XY_BOT, 335.00),   # #9: remove unused bottom pocket
            ]
            + [
                clean(cyl_z(px, py, 4.00, Z_XY_BOT, 334.73).fuse(cyl_z(px, py, 3.10, 334.00, bay_lo)))
                for px, py, bay_lo, _bay_hi, _z0, _z1 in _pin_specs
            ]
        )

        up_bolt_solids = []
        _hole2_spec = (164.50, y_yc + 13.00, 363.23) if side_tag == "L" else (164.50, y_yc + 13.00, 359.73)
        _hole3_spec = (166.00, y_yc - 14.50, 360.23) if side_tag == "L" else (164.50, y_yc - 13.50, 359.73)
        for bx, by, cb_zmin in (
            (131.00, y_yc + 12.50, 363.23),  # Hole #7: M3x25mm bolt into triangle gusset (5.00mm CB below 368.23)
            (145.50, y_yc + 12.50, 363.73),  # Hole #1 (#10): M3x35mm bolt shifted +2.5mm rear (4.50mm CB below 368.23)
            _hole2_spec,                     # Hole #2 (#13): M3x25mm bolt (lowered 3.5mm on R)
            _hole3_spec,                     # Hole #3 (#22): M3x25mm bolt (centered/lowered)
        ):
            bore  = cyl_z(bx, by, SHCS_M3_CLR / 2.0, 345.50, 369.00)
            cb    = cyl_z(bx, by, 3.00, cb_zmin, 369.00)
            cb_ch = Part.makeCone(3.00, 4.17, 1.17, App.Vector(bx, by, 367.83))
            up_bolt_solids.append(clean(bore.fuse(cb).fuse(cb_ch)))
        ch8_cone = Part.makeCone(11.57, 10.74, 0.83, App.Vector(151.26, y_yc - 13.74, 352.00)).common(
            box(155.00, 163.50, y_yc - 13.00, y_yc - 5.00, 351.80, 353.50)
        )
        # Re-cut Pin 1 & Pin 2 as circular R=2.55mm blind sockets for 25mm dowel pins + 0.30mm bay lead-in chamfers
        for px, py, _bay_lo, bay_hi, _pin_z0, pin_z1 in _pin_specs:
            pbore = cyl_z(px, py, 2.55, bay_hi - 0.30, pin_z1)
            pch   = Part.makeCone(2.85, 2.55, 0.30, App.Vector(px, py, bay_hi))
            up_bolt_solids.append(clean(pbore.fuse(pch)))
        _up_top_keep = up_top_cap
        for _f in up_top_cap.Faces:
            if abs(_f.CenterOfMass.z - 368.23) < 0.02:
                _up_top_keep = clean(_up_top_keep.fuse(_f.extrude(App.Vector(0, 0, 1.0))))
        _ut_lo  = clean(box(103.50, 140.10, y_yc - 6.20, y_yc + 6.02, 352.00, 362.23).cut(up_ic_cove))
        _ut_mid = clean(box(103.50, 140.10, y_yc - 4.00, y_yc + 6.02, 362.23, 366.40).cut(up_ic_cove))
        _ut_top = clean(
            box(103.50, 140.10, y_yc - 4.00, y_yc + 6.02, 366.40, 369.00)
            .fuse(box(137.00, 141.50, y_yc - 4.00, y_yc + 7.20, 366.40, 369.00))
            .cut(_up_top_keep)
        )
        if side_tag == "L":
            up_clean_chamfers = fuse_all([_ut_lo, _ut_mid, _ut_top])
            # #4->#5->#6->#7: continuous uniform R=0.60mm fillet cutter along Upper Pin 1 cavity & front cheek (Z=352.23)
            _rf, _z0 = 0.60, 352.23
            _cp1x, _cp1y, _cp1r = 164.502, y_yc - 0.500, 8.500
            _cc6x, _cc6y, _cc6r = 154.300, y_yc - 3.000, 2.000
            _ang16 = math.degrees(math.atan2(_cc6y - _cp1y, _cc6x - _cp1x))
            _ang10 = math.degrees(math.atan2(_y10 - _cy10, _x10 - _cx10))
            _pa = App.Vector(170.00, y_yc + 18.90, _z0)
            _pb = App.Vector(170.00, y_yc + 9.00, _z0)
            _pc = App.Vector(169.00, y_yc + 8.00, _z0)
            _pd = App.Vector(_cp1x, _cp1y + _cp1r, _z0)
            _pt = App.Vector(_cp1x + _cp1r * math.cos(math.radians(_ang16)), _cp1y + _cp1r * math.sin(math.radians(_ang16)), _z0)
            _pe = App.Vector(_cc6x, y_yc - 5.00, _z0)
            _pf = App.Vector(_cx10, y_yc - 5.00, _z0)
            _pg = App.Vector(_x10, _y10, _z0)
            _ph = App.Vector(_x10, y_yc - 2.20, _z0)
            _pw47 = Part.Wire([
                Part.makeLine(_pa, _pb),
                _arc_pt(169.00, y_yc + 9.00, 1.00, 0.0, -90.0, _z0, _pb, _pc),
                Part.makeLine(_pc, _pd),
                _arc_pt(_cp1x, _cp1y, _cp1r, 90.0, _ang16 + 360.0, _z0, _pd, _pt),
                _arc_pt(_cc6x, _cc6y, _cc6r, _ang16 + 180.0, -90.0, _z0, _pt, _pe),
                Part.makeLine(_pe, _pf),
                _arc_pt(_cx10, _cy10, _r10, -90.0, math.degrees(_a0), _z0, _pf, _pg),
                Part.makeLine(_pg, _ph),
            ])
            _csx, _csz = 170.00 - _rf, _z0 + _rf
            _pr47 = Part.Wire([
                Part.Arc(
                    App.Vector(_csx, y_yc + 18.90, _z0),
                    App.Vector(_csx + _rf * math.cos(math.radians(-45.0)), y_yc + 18.90, _csz + _rf * math.sin(math.radians(-45.0))),
                    App.Vector(170.00, y_yc + 18.90, _csz),
                ).toShape(),
                Part.makeLine(App.Vector(170.00, y_yc + 18.90, _csz), App.Vector(170.40, y_yc + 18.90, _csz)),
                Part.makeLine(App.Vector(170.40, y_yc + 18.90, _csz), App.Vector(170.40, y_yc + 18.90, _z0 - 0.40)),
                Part.makeLine(App.Vector(170.40, y_yc + 18.90, _z0 - 0.40), App.Vector(_csx, y_yc + 18.90, _z0 - 0.40)),
                Part.makeLine(App.Vector(_csx, y_yc + 18.90, _z0 - 0.40), App.Vector(_csx, y_yc + 18.90, _z0)),
            ])
            _up_f47 = _pw47.makePipeShell([_pr47], True, False)
            # #9-#12 + #1: R=0.60mm fillets on Upper X-rail slot edges + native OCCT ceiling/cove blend stopping flush at Y=6.02
            _z12 = 358.46
            _u1_cx, _u1_cy, _u1_r = 138.90, y_yc + 4.82, 1.20
            _s_u1_ic = Part.Face(Part.Wire([
                Part.makeLine(App.Vector(140.20, y_yc + 6.02, _z12), App.Vector(_u1_cx, y_yc + 6.02, _z12)),
                Part.Arc(
                    App.Vector(_u1_cx, y_yc + 6.02, _z12),
                    App.Vector(_u1_cx + _u1_r * math.cos(math.radians(45.0)), _u1_cy + _u1_r * math.sin(math.radians(45.0)), _z12),
                    App.Vector(140.10, _u1_cy, _z12),
                ).toShape(),
                Part.makeLine(App.Vector(140.10, _u1_cy, _z12), App.Vector(140.20, _u1_cy, _z12)),
                Part.makeLine(App.Vector(140.20, _u1_cy, _z12), App.Vector(140.20, y_yc + 6.02, _z12)),
            ])).extrude(App.Vector(0, 0, 362.00 - _z12))
            _s_u1_ceil = box(140.10, 146.00, y_yc - 2.20, y_yc + 6.02, _z12, 362.00)
            _s_u1_rear = box(136.00, 146.00, y_yc + 6.02, y_yc + 8.50, 355.00, 362.00)
            _s_u1 = clean(_s_u1_ceil.fuse(_s_u1_ic).fuse(_s_u1_rear))
            _sel_u1 = [e for e in _s_u1.Edges if abs(e.CenterOfMass.z - _z12) < 0.05 and e.CenterOfMass.x <= 140.15 and e.CenterOfMass.y < y_yc + 6.01]
            _s_u1_fil = clean(_s_u1.makeFillet(_rf, _sel_u1))
            _s_u1_pad = box(138.00, 140.80, y_yc - 2.20, y_yc + 6.02, _z12 - 0.35, _z12 + 0.70)
            _cut_u1 = clean(_s_u1_pad.cut(_s_u1_fil))
            _up_f9_12 = [
                fillet_strip_cutter(App.Vector(150.30, y_yc - 2.20, 352.23), App.Vector(150.30, y_yc + 6.02, 352.23), App.Vector(1, 0, 0), App.Vector(0, 0, 1), _rf),
                fillet_strip_cutter(App.Vector(139.70, y_yc - 2.20, 352.23), App.Vector(150.30, y_yc - 2.20, 352.23), App.Vector(0, -1, 0), App.Vector(0, 0, 1), _rf),
                fillet_strip_cutter(App.Vector(140.10, y_yc - 2.20, 351.83), App.Vector(140.10, y_yc - 2.20, 358.46), App.Vector(1, 0, 0), App.Vector(0, -1, 0), _rf),
                _cut_u1,
            ]
            # #2-#3: closed uniform R=0.55mm native OCCT bottom-edge fillet around entire Upper front-outboard island (Z=352.23, zero coplanar wafer)
            _r_fo = 0.55
            _cnsx, _cnsy, _rns = 172.300, y_yc - 6.830, 0.600
            _cp2x, _cp2y, _rp2c = 151.262, y_yc - 13.740, 10.738
            _ang_pn = math.degrees(math.atan2(_cnsy - _cp1y, _cnsx - _cp1x))
            _d_cn = math.hypot(_cnsx - _cp1x, _cnsy - _cp1y)
            def _make_up_fo_wire(zz: float, pad: float = 0.0) -> Part.Wire:
                rns = _rns + pad
                rp1_ex = _d_cn - rns
                rp2 = _rp2c - pad
                rfi = 1.00 + pad
                y_bot = y_yc - 20.00 - pad
                x_out = 172.900 + pad
                x_inb = 162.000 - pad
                ex, ey = 168.300, y_yc - 15.800
                erx, ery = 4.600 + pad, 4.200 + pad
                y_lip = _cp1y - rp1_ex
                p_fi0 = App.Vector(163.000, y_bot, zz)
                p_el0 = App.Vector(ex, y_bot, zz)
                p_el1 = App.Vector(x_out, ey, zz)
                p_ns0 = App.Vector(x_out, _cnsy, zz)
                p_t3 = App.Vector(_cp1x + rp1_ex * math.cos(math.radians(_ang_pn)), _cp1y + rp1_ex * math.sin(math.radians(_ang_pn)), zz)
                p_p1e = App.Vector(_cp1x, y_lip, zz)
                dy2 = y_lip - _cp2y
                dx2 = math.sqrt(rp2 * rp2 - dy2 * dy2)
                p_p2a = App.Vector(_cp2x + dx2, y_lip, zz)
                ang2a = math.degrees(math.atan2(dy2, dx2))
                p_p2b = App.Vector(x_inb, _cp2y, zz)
                p_fi1 = App.Vector(x_inb, y_yc - 19.000, zz)
                return Part.Wire([
                    Part.makeLine(p_fi0, p_el0),
                    Part.Ellipse(App.Vector(ex, ey, zz), erx, ery).toShape(-math.pi / 2.0, 0.0),
                    Part.makeLine(p_el1, p_ns0),
                    _arc_pt(_cnsx, _cnsy, rns, 0.0, _ang_pn + 180.0, zz, p_ns0, p_t3),
                    _arc_pt(_cp1x, _cp1y, rp1_ex, _ang_pn, -90.0, zz, p_t3, p_p1e),
                    Part.makeLine(p_p1e, p_p2a),
                    _arc_pt(_cp2x, _cp2y, rp2, ang2a, 0.0, zz, p_p2a, p_p2b),
                    Part.makeLine(p_p2b, p_fi1),
                    _arc_pt(163.000, y_yc - 19.000, rfi, 180.0, 270.0, zz, p_fi1, p_fi0),
                ])
            _s_up_fo = Part.Face(_make_up_fo_wire(_z0, 0.0)).extrude(App.Vector(0, 0, 2.50))
            _e_up_fo_bot = [e for e in _s_up_fo.Edges if abs(e.CenterOfMass.z - _z0) < 0.05]
            _s_up_fo_fil = clean(_s_up_fo.makeFillet(_r_fo, _e_up_fo_bot))
            _fo_up_pad = 0.35
            _s_up_fo_ring = clean(
                Part.Face(_make_up_fo_wire(_z0 - _fo_up_pad, _fo_up_pad)).extrude(App.Vector(0, 0, (_z0 + _r_fo + 0.05) - (_z0 - _fo_up_pad)))
                .cut(Part.Face(_make_up_fo_wire(_z0 - _fo_up_pad - 0.10, -_r_fo)).extrude(App.Vector(0, 0, 2.00)))
            )
            _up_fo = clean(_s_up_fo_ring.cut(_s_up_fo_fil))
            _l_p2_clr_up = clean(
                cyl_z(151.262, y_yc - 13.740, 10.50, 352.00, 353.03)
                .common(box(139.0, 163.0, y_yc - 13.740, y_yc - 1.00, 352.00, 353.03))
                .cut(cyl_z(151.262, y_yc - 13.740, 4.10, 351.90, 353.13))
            )
            up_clean_chamfers = fuse_all([up_clean_chamfers, _up_f47, _up_fo, _l_p2_clr_up] + _up_f9_12)
        else:
            # #1-#3 + #4-#6 on R_Upper: unified zero-wafer R=0.80mm OCCT bottom fillet along entire Z=352.23 perimeter
            _r_z0, _r_rf, _r_pad = 352.23, 0.80, 0.35
            _cp2x_r, _cp2y_r, _rp2c_r = 151.262, y_yc - 13.740, 10.738
            def _make_r_up_perim_wire(zz: float, pad: float = 0.0) -> Part.Wire:
                x_in = _x10 - pad
                r10 = _r10 + pad
                dx10 = x_in - _cx10
                dy10 = -math.sqrt(r10 * r10 - dx10 * dx10)
                y10 = _cy10 + dy10
                a10 = math.degrees(math.atan2(dy10, dx10))
                ra, rb = _r_rs + pad, _r_rs - pad
                rp2 = _rp2c_r - pad
                rfi = 1.00 + pad
                rfo = 1.20 + pad
                y_f = y_yc - 5.00 - pad
                x_inb = 162.000 - pad
                y_bot = y_yc - 20.00 - pad
                x_out = 170.00 + pad
                p0 = App.Vector(x_in, y_yc - 2.20, zz)
                p1 = App.Vector(x_in, y10, zz)
                p2 = App.Vector(_cx10, y_f, zz)
                p3 = App.Vector(_c1rx, y_f, zz)
                pm_s = App.Vector(_c1rx + ra * _ux_rs, _c1ry + ra * _uy_rs, zz)
                p4 = App.Vector(_c2rx, _cp2y_r + rp2, zz)
                p5 = App.Vector(x_inb, _cp2y_r, zz)
                p6 = App.Vector(x_inb, y_yc - 19.00, zz)
                p7 = App.Vector(163.00, y_bot, zz)
                p8 = App.Vector(168.80, y_bot, zz)
                p9 = App.Vector(x_out, y_yc - 18.80, zz)
                p10 = App.Vector(x_out, y_yc + 18.00, zz)
                p11 = App.Vector(154.00, y_yc + 18.00, zz)
                p12 = App.Vector(154.00, y_yc - 1.50, zz)
                p13 = App.Vector(150.30, y_yc - 1.50, zz)
                p14 = App.Vector(150.30, y_yc - 2.20, zz)
                return Part.Wire([
                    Part.makeLine(p0, p1),
                    _arc_pt(_cx10, _cy10, r10, a10, -90.0, zz, p1, p2),
                    Part.makeLine(p2, p3),
                    _arc_pt(_c1rx, _c1ry, ra, -90.0, _ang_rs, zz, p3, pm_s),
                    _arc_pt(_c2rx, _c2ry, rb, _ang_rs + 180.0, 90.0, zz, pm_s, p4),
                    _arc_pt(_cp2x_r, _cp2y_r, rp2, 90.0, 0.0, zz, p4, p5),
                    Part.makeLine(p5, p6),
                    _arc_pt(163.00, y_yc - 19.00, rfi, 180.0, 270.0, zz, p6, p7),
                    Part.makeLine(p7, p8),
                    _arc_pt(168.80, y_yc - 18.80, rfo, -90.0, 0.0, zz, p8, p9),
                    Part.makeLine(p9, p10),
                    Part.makeLine(p10, p11),
                    Part.makeLine(p11, p12),
                    Part.makeLine(p12, p13),
                    Part.makeLine(p13, p14),
                    Part.makeLine(p14, p0),
                ])
            _s_r = Part.Face(_make_r_up_perim_wire(_r_z0, 0.0)).extrude(App.Vector(0, 0, 3.0))
            _sel_r = [
                e for e in _s_r.Edges if abs(e.CenterOfMass.z - _r_z0) < 0.05 and not (
                    abs(e.CenterOfMass.y - (y_yc + 18.00)) < 0.05 or
                    abs(e.CenterOfMass.x - 154.00) < 0.05 or
                    abs(e.CenterOfMass.y - (y_yc - 1.50)) < 0.05 or
                    abs(e.CenterOfMass.x - 150.30) < 0.05 or
                    (abs(e.CenterOfMass.y - (y_yc - 2.20)) < 0.05 and e.CenterOfMass.x > 140.20)
                )
            ]
            _s_r_fil = clean(_s_r.makeFillet(_r_rf, _sel_r))
            _s_r_ring = clean(
                Part.Face(_make_r_up_perim_wire(_r_z0 - _r_pad, _r_pad)).extrude(App.Vector(0, 0, (_r_z0 + _r_rf + 0.05) - (_r_z0 - _r_pad)))
                .cut(Part.Face(_make_r_up_perim_wire(_r_z0 - _r_pad - 0.10, -_r_rf)).extrude(App.Vector(0, 0, 2.00)))
                .common(box(139.00, 170.60, y_yc - 20.60, y_yc + 17.30, _r_z0 - _r_pad, _r_z0 + _r_rf + 0.05))
                .cut(box(150.00, 155.30, y_yc - 2.20, y_yc + 18.00, _r_z0 - 1.0, _r_z0 + 2.0))
            )
            _cut_r46 = clean(_s_r_ring.cut(_s_r_fil))
            _r_p2_bay = cyl_z(151.262, y_yc - 13.740, 10.50, 352.00, 362.23)
            _r_p2_top = cyl_z(151.262, y_yc - 13.740, 10.50, 362.23, 363.03).common(
                box(139.0, 163.0, y_yc - 13.740, y_yc - 1.00, 362.23, 363.03)
            )
            _r_p2_clr_up = clean(
                _r_p2_bay.fuse(_r_p2_top).cut(cyl_z(151.262, y_yc - 13.740, 4.10, 351.90, 363.13))
            )
            up_clean_chamfers = fuse_all([_ut_lo, _ut_mid, _ut_top, _cut_r46, _r_p2_clr_up])
        xy_up_bolts = Part.makeCompound(up_bolt_solids + [up_clean_chamfers])

        # #1-#2 & #15,#16,#17,#22 & #8-#10: seamless Upper rear extension with true OCCT R=1.00mm outboard lip arcs + continuous R=0.80mm fillet
        up_rear_inb = box(104.00, 154.68, y_yc + 13.50, y_yc + 18.50, 346.20, 368.23)
        _v_up_inb = [e for e in up_rear_inb.Edges if abs(e.CenterOfMass.x - 104.00) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05]
        if _v_up_inb:
            up_rear_inb = clean(up_rear_inb.makeFillet(2.00, _v_up_inb))
        if side_tag == "L":
            # #2->#3 & #7-#10: flush bottom Z=352.23 (#7-#8) + flat Z=362.23 ceiling lip starting Y=8.00 (#9-#10)
            up_rtower = clean(
                box(154.00, 165.00, y_yc + 9.00, y_yc + 18.50, 352.23, 363.23)
                .fuse(box(162.00, 170.00, y_yc + 8.00, y_yc + 18.50, 352.23, 363.23))
            )
            _v_up_fo = [e for e in up_rtower.Edges if abs(e.CenterOfMass.x - 170.00) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 8.00)) < 0.05]
            if _v_up_fo:
                up_rtower = clean(up_rtower.makeFillet(1.00, _v_up_fo))
            up_rtower = clean(up_rtower.cut(cyl_z(164.502, y_yc - 0.500, 8.50, 352.00, 363.50)))
            _lp0 = App.Vector(154.00, y_yc + 8.00, 362.23)
            _lp1 = App.Vector(171.90, y_yc + 8.00, 362.23)
            _lp1m = App.Vector(171.90 + math.cos(math.radians(-45.0)), y_yc + 8.00, 363.23 + math.sin(math.radians(-45.0)))
            _lp2 = App.Vector(172.90, y_yc + 8.00, 363.23)
            _lp3 = App.Vector(172.90, y_yc + 8.00, 368.23)
            _lp4 = App.Vector(154.00, y_yc + 8.00, 368.23)
            _w_lip = Part.Wire([
                Part.makeLine(_lp0, _lp1),
                Part.Arc(_lp1, _lp1m, _lp2).toShape(),
                Part.makeLine(_lp2, _lp3),
                Part.makeLine(_lp3, _lp4),
                Part.makeLine(_lp4, _lp0),
            ])
            up_rlip = Part.Face(_w_lip).extrude(App.Vector(0, 18.50 - 8.00, 0))
            xy_up_rearext = clean(up_rear_inb.fuse(up_rtower).fuse(up_rlip))
            _e_ro_up = [e for e in xy_up_rearext.Edges if abs(e.CenterOfMass.x - 172.90) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05]
            if _e_ro_up:
                xy_up_rearext = clean(xy_up_rearext.makeFillet(1.20, _e_ro_up))
            _e_up_top = [e for e in xy_up_rearext.Edges if abs(e.CenterOfMass.z - 368.23) < 0.05 and ((e.CenterOfMass.y > y_yc + 16.40 and e.CenterOfMass.x < 173.0) or abs(e.CenterOfMass.x - 104.00) < 0.05)]
            if _e_up_top:
                xy_up_rearext = clean(xy_up_rearext.makeChamfer(0.80, _e_up_top))
            _e_up_rear = [e for e in xy_up_rearext.Edges if (
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z < 367.20 and e.CenterOfMass.x > 106.00) or
                (abs(e.CenterOfMass.z - 346.20) < 0.05 and (
                    abs(e.CenterOfMass.x - 104.00) < 0.05 or
                    abs(e.CenterOfMass.x - 154.68) < 0.05 or
                    (e.CenterOfMass.x < 106.10 and e.CenterOfMass.y > y_yc + 16.40)
                ))
            )]
            if _e_up_rear:
                xy_up_rearext = clean(xy_up_rearext.makeFillet(0.80, _e_up_rear))
        else:
            _y_r0 = y_yc + 11.00
            _p0 = App.Vector(154.00, _y_r0, 352.23)
            _p1 = App.Vector(170.00, _y_r0, 352.23)
            _p2 = App.Vector(170.00, _y_r0, 361.23)
            _p2m = App.Vector(171.00 - math.cos(math.radians(45.0)), _y_r0, 361.23 + math.sin(math.radians(45.0)))
            _p3 = App.Vector(171.00, _y_r0, 362.23)
            _p4 = App.Vector(171.90, _y_r0, 362.23)
            _p4m = App.Vector(171.90 + math.cos(math.radians(-45.0)), _y_r0, 363.23 + math.sin(math.radians(-45.0)))
            _p5 = App.Vector(172.90, _y_r0, 363.23)
            _p6 = App.Vector(172.90, _y_r0, 368.23)
            _p7 = App.Vector(154.00, _y_r0, 368.23)
            _w_up = Part.Wire([
                Part.makeLine(_p0, _p1),
                Part.makeLine(_p1, _p2),
                Part.Arc(_p2, _p2m, _p3).toShape(),
                Part.makeLine(_p3, _p4),
                Part.Arc(_p4, _p4m, _p5).toShape(),
                Part.makeLine(_p5, _p6),
                Part.makeLine(_p6, _p7),
                Part.makeLine(_p7, _p0),
            ])
            up_rear_out = Part.Face(_w_up).extrude(App.Vector(0, 18.50 - 11.00, 0))
            xy_up_rearext = clean(up_rear_inb.fuse(up_rear_out))
            _e_ro_up = [e for e in xy_up_rearext.Edges if abs(e.CenterOfMass.x - 172.90) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05]
            if _e_ro_up:
                xy_up_rearext = clean(xy_up_rearext.makeFillet(1.20, _e_ro_up))
            _e_up_top = [e for e in xy_up_rearext.Edges if abs(e.CenterOfMass.z - 368.23) < 0.05 and (
                (e.CenterOfMass.y > y_yc + 16.40 and e.CenterOfMass.x < 173.0) or
                abs(e.CenterOfMass.x - 104.00) < 0.05 or
                (e.CenterOfMass.x > 172.00 and e.CenterOfMass.y > y_yc + 10.90)
            )]
            if _e_up_top:
                xy_up_rearext = clean(xy_up_rearext.makeChamfer(0.80, _e_up_top))
            _e_up_rear = [e for e in xy_up_rearext.Edges if (
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z < 367.20 and e.CenterOfMass.x > 106.00) or
                (abs(e.CenterOfMass.z - 352.23) < 0.05 and (
                    abs(e.CenterOfMass.x - 170.00) < 0.05 or
                    (e.CenterOfMass.x > 168.50 and e.CenterOfMass.y > y_yc + 17.00)
                )) or
                (abs(e.CenterOfMass.z - 346.20) < 0.05 and (
                    abs(e.CenterOfMass.x - 104.00) < 0.05 or
                    abs(e.CenterOfMass.x - 154.68) < 0.05 or
                    (e.CenterOfMass.x < 106.10 and e.CenterOfMass.y > y_yc + 16.40)
                ))
            )]
            if _e_up_rear:
                xy_up_rearext = clean(xy_up_rearext.makeFillet(0.80, _e_up_rear))

        # #3 (Hole #1 / #10): thru-hole all the way through Lower + 5mm bottom countersunk M3 hex nut pocket (AF=5.85mm)
        b3 = clean(
            cyl_z(145.50, y_yc + 12.50, SHCS_M3_CLR / 2.0, 326.50, 346.50)
            .fuse(hex_prism_z(145.50, y_yc + 12.50, 5.85, 326.50, 332.23))
        )
        # #4 (Hole #2 / #11-#13) & #5 (Hole #3 / #22): M3 clearance bores + raised side-entry captive M3 hex nut slots for M3x25mm bolts
        if side_tag == "L":
            b4 = clean(
                cyl_z(164.50, y_yc + 13.00, SHCS_M3_CLR / 2.0, 335.50, 352.50)
                .fuse(hex_prism_z(164.50, y_yc + 13.00, 5.85, 339.20, 342.00, rot_deg=30.0))
                .fuse(box(164.50 - 2.925, 164.50 + 2.925, y_yc + 13.00, y_yc + 19.00, 339.20, 342.00))
            )
            b5 = clean(
                cyl_z(166.00, y_yc - 14.50, SHCS_M3_CLR / 2.0, 334.00, 352.50)
                .fuse(hex_prism_z(166.00, y_yc - 14.50, 5.85, 336.50, 339.30, rot_deg=30.0))
                .fuse(box(166.00 - 2.925, 166.00 + 2.925, y_yc - 23.50, y_yc - 14.50, 336.50, 339.30))
            )
        else:
            b4 = clean(
                cyl_z(164.50, y_yc + 13.00, SHCS_M3_CLR / 2.0, 332.00, 352.50)
                .fuse(hex_prism_z(164.50, y_yc + 13.00, 5.85, 335.70, 338.50, rot_deg=30.0))
                .fuse(box(164.50 - 2.925, 164.50 + 2.925, y_yc + 13.00, y_yc + 19.00, 335.70, 338.50))
            )
            b5 = clean(
                cyl_z(164.50, y_yc - 13.50, SHCS_M3_CLR / 2.0, 332.00, 352.50)
                .fuse(hex_prism_z(164.50, y_yc - 13.50, 5.85, 335.70, 338.50, rot_deg=30.0))
                .fuse(box(164.50 - 2.925, 164.50 + 2.925, y_yc - 23.50, y_yc - 13.50, 335.70, 338.50))
            )
        # 2c. Option A: Flush outboard deck @ |X|=178.50 (0.80mm top / uniform 0.40mm bottom chamfer #7 matching stock Lower)
        #     + flush rear walls + fused 45.7deg support gusset (#5/#6) + 4x M3x12mm SHCS + gusset M3x25mm (#7)
        if side_tag == "L":
            lo_out_ext = box(166.00, 178.50, y_yc - 20.00, y_yc + 18.50, Z_XY_BOT, 342.23)
            _v_out = [e for e in lo_out_ext.Edges if abs(e.CenterOfMass.x - 178.50) < 0.05 and abs(e.Length - (342.23 - Z_XY_BOT)) < 0.1]
            if _v_out:
                lo_out_ext = clean(lo_out_ext.makeFillet(2.50, _v_out))
            lo_wall_1  = box(140.90, 155.00, y_yc + 14.50, y_yc + 18.50, Z_XY_BOT, 346.18)
            lo_wall_2  = box(154.72, 170.00, y_yc + 14.50, y_yc + 18.50, Z_XY_BOT, 352.23)
            gus_pts = [
                App.Vector(140.90, y_yc + 6.02, Z_XY_BOT),
                App.Vector(123.95, y_yc + 6.02, 344.18),
                App.Vector(123.95, y_yc + 6.02, 346.18),
                App.Vector(140.90, y_yc + 6.02, 346.18),
                App.Vector(140.90, y_yc + 6.02, Z_XY_BOT),
            ]
            lo_gusset = Part.Face(Part.makePolygon(gus_pts)).extrude(App.Vector(0, 18.50 - 6.02, 0))
            # R=1.00mm concave vertical inside corner fillet fused into lo_all and trimmed coplanar with 45deg plane X+Z=468.13 (#9-#11)
            _lic_cx, _lic_cy, _lic_r = 139.10, y_yc + 5.02, 1.00
            _lic_cove = Part.Face(Part.Wire([
                Part.makeLine(App.Vector(140.90, y_yc + 6.02, Z_XY_BOT), App.Vector(_lic_cx, y_yc + 6.02, Z_XY_BOT)),
                Part.Arc(
                    App.Vector(_lic_cx, y_yc + 6.02, Z_XY_BOT),
                    App.Vector(_lic_cx + _lic_r * math.cos(math.radians(45.0)), _lic_cy + _lic_r * math.sin(math.radians(45.0)), Z_XY_BOT),
                    App.Vector(140.10, _lic_cy, Z_XY_BOT),
                ).toShape(),
                Part.makeLine(App.Vector(140.10, _lic_cy, Z_XY_BOT), App.Vector(142.00, _lic_cy, Z_XY_BOT)),
                Part.makeLine(App.Vector(142.00, _lic_cy, Z_XY_BOT), App.Vector(142.00, y_yc + 6.02, Z_XY_BOT)),
                Part.makeLine(App.Vector(142.00, y_yc + 6.02, Z_XY_BOT), App.Vector(140.90, y_yc + 6.02, Z_XY_BOT)),
            ])).extrude(App.Vector(0, 0, 346.18 - Z_XY_BOT))
            _cut45 = xz_wedge(y_yc + 4.50, y_yc + 6.50, [
                (138.00, Z_XY_BOT - 1.0),
                (141.90, Z_XY_BOT - 1.0),
                (138.00, Z_XY_BOT + 2.90),
            ])
            _lic_cove = clean(_lic_cove.cut(_cut45))
            # #4+#5: unified R=1.00mm concave cove along |X|=170.00, Z=342.23, Y=-20.00..+18.50
            _c0 = App.Vector(169.50, y_yc - 20.00, 342.00)
            _c1 = App.Vector(171.00, y_yc - 20.00, 342.00)
            _c2 = App.Vector(171.00, y_yc - 20.00, 342.23)
            _cm = App.Vector(171.00 - math.cos(math.radians(45.0)), y_yc - 20.00, 343.23 - math.sin(math.radians(45.0)))
            _c3 = App.Vector(170.00, y_yc - 20.00, 343.23)
            _c4 = App.Vector(169.50, y_yc - 20.00, 343.23)
            _wc = Part.Wire([Part.makeLine(_c0, _c1), Part.makeLine(_c1, _c2), Part.Arc(_c2, _cm, _c3).toShape(), Part.makeLine(_c3, _c4), Part.makeLine(_c4, _c0)])
            lo_cove = Part.Face(_wc).extrude(App.Vector(0, 38.50, 0))
            lo_all = clean(lo_out_ext.fuse(lo_wall_1).fuse(lo_gusset).fuse(lo_wall_2).fuse(lo_cove).fuse(_lic_cove))
            _e_bot = [e for e in lo_all.Edges if abs(e.CenterOfMass.z - Z_XY_BOT) < 0.05 and (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 or e.CenterOfMass.x >= 166.10)]
            if _e_bot:
                lo_all = clean(lo_all.makeChamfer(0.80, _e_bot))
            _e_ro = [e for e in lo_all.Edges if abs(e.CenterOfMass.x - 170.00) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z > 343.50]
            if _e_ro:
                lo_all = clean(lo_all.makeFillet(1.00, _e_ro))
            _e_f = [e for e in lo_all.Edges if (
                (abs(e.CenterOfMass.z - 342.23) < 0.05 and e.CenterOfMass.x > 171.05) or
                (abs(e.CenterOfMass.z - 352.23) < 0.05 and abs(e.CenterOfMass.x - 170.00) < 0.05) or
                (abs(e.CenterOfMass.z - 352.23) < 0.05 and e.CenterOfMass.x > 168.90 and e.CenterOfMass.y > y_yc + 17.40) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z > 345.90 and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) < 0.1) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and abs(e.CenterOfMass.x - 154.72) < 0.05) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and abs(e.CenterOfMass.x - 123.95) < 0.05) or
                (abs(e.CenterOfMass.x - 123.95) < 0.05 and abs(e.CenterOfMass.z - 346.18) < 0.05) or
                (abs(e.CenterOfMass.x - 123.95) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 6.02)) < 0.05 and 344.10 < e.CenterOfMass.z < 346.25) or
                (abs(e.Vertexes[0].Point.x - e.Vertexes[-1].Point.x) > 5.0 and abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 5.0)
            )]
            if _e_f:
                lo_all = clean(lo_all.makeFillet(0.80, _e_f))
            xy_lo_foot = lo_all
        else:
            lo_out_ext = box(168.00, 178.50, y_yc - 20.00, y_yc + 18.50, Z_XY_BOT, 342.23)
            _v_out = [e for e in lo_out_ext.Edges if abs(e.CenterOfMass.x - 178.50) < 0.05 and abs(e.Length - (342.23 - Z_XY_BOT)) < 0.1]
            if _v_out:
                lo_out_ext = clean(lo_out_ext.makeFillet(2.50, _v_out))
            lo_wall_1  = box(138.50, 155.00, y_yc + 14.50, y_yc + 18.50, Z_XY_BOT, 346.18)
            lo_wall_2  = box(154.72, 169.00, y_yc + 8.00, y_yc + 18.50, Z_XY_BOT, 352.23)
            _v_w2_fo = [e for e in lo_wall_2.Edges if abs(e.CenterOfMass.x - 169.00) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 8.00)) < 0.05]
            if _v_w2_fo:
                lo_wall_2 = clean(lo_wall_2.makeFillet(1.80, _v_w2_fo))
            gus_pts = [
                App.Vector(140.00, y_yc + 6.02, Z_XY_BOT),
                App.Vector(138.50, y_yc + 6.02, Z_XY_BOT),
                App.Vector(120.00, y_yc + 6.02, 344.18),
                App.Vector(120.00, y_yc + 6.02, 346.18),
                App.Vector(140.00, y_yc + 6.02, 346.18),
                App.Vector(140.00, y_yc + 6.02, Z_XY_BOT),
            ]
            lo_gusset = Part.Face(Part.makePolygon(gus_pts)).extrude(App.Vector(0, 18.50 - 6.02, 0))
            lo_all = clean(lo_out_ext.fuse(lo_wall_1).fuse(lo_gusset).fuse(lo_wall_2))
            _e_bot = [e for e in lo_all.Edges if abs(e.CenterOfMass.z - Z_XY_BOT) < 0.05 and (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 or e.CenterOfMass.x >= 168.10)]
            if _e_bot:
                lo_all = clean(lo_all.makeChamfer(0.40, _e_bot))
            _e_ro = [e for e in lo_all.Edges if abs(e.CenterOfMass.x - 169.00) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z > 343.50]
            if _e_ro:
                lo_all = clean(lo_all.makeFillet(1.00, _e_ro))
            _e_f = [e for e in lo_all.Edges if (
                (abs(e.CenterOfMass.z - 342.23) < 0.05 and e.CenterOfMass.x > 169.50) or
                (abs(e.CenterOfMass.z - 352.23) < 0.05 and (
                    abs(e.CenterOfMass.x - 169.00) < 0.05 or
                    (e.CenterOfMass.x > 167.00 and e.CenterOfMass.y > y_yc + 17.30) or
                    (e.CenterOfMass.x > 167.00 and e.CenterOfMass.y < y_yc + 9.90)
                )) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and e.CenterOfMass.z > 345.90 and abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) < 0.1) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and abs(e.CenterOfMass.x - 154.72) < 0.05) or
                (abs(e.CenterOfMass.y - (y_yc + 18.50)) < 0.05 and abs(e.CenterOfMass.x - 120.00) < 0.05) or
                (abs(e.CenterOfMass.x - 120.00) < 0.05 and abs(e.CenterOfMass.z - 346.18) < 0.05) or
                (120.5 < e.CenterOfMass.x < 138.0 and Z_XY_BOT + 0.5 < e.CenterOfMass.z < 344.5)
            )]
            if _e_f:
                lo_all = clean(lo_all.makeFillet(0.80, _e_f))
            xy_lo_foot = lo_all

        # #7: M3x25mm bolt into triangular gusset + rear side-entry captive M3 hex nut slot
        _b7_z0, _b7_z1 = (340.80, 343.60) if side_tag == "L" else (340.00, 342.80)
        b7 = clean(
            cyl_z(131.00, y_yc + 12.50, SHCS_M3_CLR / 2.0, 337.20, 346.80)
            .fuse(hex_prism_z(131.00, y_yc + 12.50, 5.85, _b7_z0, _b7_z1, rot_deg=30.0))
            .fuse(box(131.00 - 2.925, 131.00 + 2.925, y_yc + 12.50, y_yc + 19.00, _b7_z0, _b7_z1))
        )
        mgn_bolt_solids = []
        for mx in (X_YRAIL - 10.0, X_YRAIL + 10.0):
            for my in (y_yc + DY_YBLK - 10.0, y_yc + DY_YBLK + 10.0):
                mbore = cyl_z(mx, my, SHCS_M3_CLR / 2.0, Z_XY_BOT - 1.0, Z_XY_BOT + 9.50)
                mcb   = cyl_z(mx, my, 2.95, Z_XY_BOT + 8.50, 353.00)
                mgn_bolt_solids.append(clean(mbore.fuse(mcb)))
        if side_tag == "L":
            # #6+#7 + #3-#4: unified R=0.80mm OCCT complement fillet along |X|=170.00 (Y=-20..+17.60), wrapping front-outboard R=1.20 corner onto Y=-20.00 (X=158.50..170.00)
            _fo_cx, _fo_cy, _fo_r = 168.80, y_yc - 18.80, 1.20
            _fo_z0, _fo_z1, _fo_rf, _fo_pad = 350.00, 352.23, 0.80, 0.35
            def _make_lo_fo_wire(pz: float, p: float = 0.0) -> Part.Wire:
                rp = _fo_r + p
                xp = 170.00 + p
                yp = y_yc - 20.00 - p
                p0 = App.Vector(158.50, yp, pz)
                p1 = App.Vector(_fo_cx, yp, pz)
                pm = App.Vector(_fo_cx + rp * math.cos(math.radians(-45.0)), _fo_cy + rp * math.sin(math.radians(-45.0)), pz)
                p2 = App.Vector(xp, _fo_cy, pz)
                p3 = App.Vector(xp, y_yc + 17.60, pz)
                p4 = App.Vector(167.00, y_yc + 17.60, pz)
                p5 = App.Vector(167.00, y_yc - 17.00, pz)
                p6 = App.Vector(158.50, y_yc - 17.00, pz)
                return Part.Wire([
                    Part.makeLine(p0, p1),
                    Part.Arc(p1, pm, p2).toShape(),
                    Part.makeLine(p2, p3),
                    Part.makeLine(p3, p4),
                    Part.makeLine(p4, p5),
                    Part.makeLine(p5, p6),
                    Part.makeLine(p6, p0),
                ])
            _s_fo = Part.Face(_make_lo_fo_wire(_fo_z0, 0.0)).extrude(App.Vector(0, 0, _fo_z1 - _fo_z0))
            _sel_fo = [
                e for e in _s_fo.Edges if abs(e.CenterOfMass.z - _fo_z1) < 0.05 and (
                    abs(e.CenterOfMass.x - 170.00) < 0.05 or
                    abs(e.CenterOfMass.y - (y_yc - 20.00)) < 0.05 or
                    (e.CenterOfMass.x > 168.0 and e.CenterOfMass.y < y_yc - 18.0)
                )
            ]
            _s_fo_fil = clean(_s_fo.makeFillet(_fo_rf, _sel_fo))
            _r_fo_in = _fo_r - _fo_rf
            _w_fo_in = Part.Wire([
                Part.makeLine(App.Vector(158.00, y_yc + 18.00, 351.00), App.Vector(169.20, y_yc + 18.00, 351.00)),
                Part.makeLine(App.Vector(169.20, y_yc + 18.00, 351.00), App.Vector(169.20, _fo_cy, 351.00)),
                Part.Arc(
                    App.Vector(169.20, _fo_cy, 351.00),
                    App.Vector(_fo_cx + _r_fo_in * math.cos(math.radians(-45.0)), _fo_cy + _r_fo_in * math.sin(math.radians(-45.0)), 351.00),
                    App.Vector(_fo_cx, y_yc - 19.20, 351.00),
                ).toShape(),
                Part.makeLine(App.Vector(_fo_cx, y_yc - 19.20, 351.00), App.Vector(158.00, y_yc - 19.20, 351.00)),
                Part.makeLine(App.Vector(158.00, y_yc - 19.20, 351.00), App.Vector(158.00, y_yc + 18.00, 351.00)),
            ])
            _fo_in_keep = Part.Face(_w_fo_in).extrude(App.Vector(0, 0, 2.0))
            _s_fo_pad = clean(Part.Face(_make_lo_fo_wire(351.40, _fo_pad)).extrude(App.Vector(0, 0, (_fo_z1 + _fo_pad) - 351.40)).cut(_fo_in_keep))
            lo_f67 = clean(_s_fo_pad.cut(_s_fo_fil))
            # Match Upper's 0.80mm x 45deg print-face chamfer along Lower bottom perimeter (Z=327.23..328.03)
            _cx_lp2, _cy_lp2, _r_lp2 = 151.262, y_yc - 13.740, 9.10
            _cx_lpf, _cy_lpf, _r_lpf = 146.688, y_yc - 16.000, 4.00
            _ang_lpf = math.degrees(math.atan2(_cy_lpf - _cy_lp2, _cx_lpf - _cx_lp2))
            _ang_lcv = math.degrees(math.acos((140.10 - 134.269) / 7.89))
            _y_lcv_top = (y_yc - 9.282) + 7.89 * math.sin(math.radians(_ang_lcv))
            _w_lo_bot = make_closed_xy_wire([
                ("L", (140.10, y_yc + 18.50), (140.10, _y_lcv_top)),
                ("A", (134.269, y_yc - 9.282), 7.89, _ang_lcv, 0.0),
                ("L", (142.159, y_yc - 9.282), (142.162, _cy_lp2)),
                ("A", (_cx_lp2, _cy_lp2), _r_lp2, 180.0, 360.0 + _ang_lpf),
                ("A", (_cx_lpf, _cy_lpf), _r_lpf, 360.0 + _ang_lpf, 270.0),
                ("L", (146.688, y_yc - 20.000), (176.000, y_yc - 20.000)),
                ("A", (176.000, y_yc - 17.500), 2.50, -90.0, 0.0),
                ("L", (178.500, y_yc - 17.500), (178.500, y_yc + 16.000)),
                ("A", (176.000, y_yc + 16.000), 2.50, 0.0, 90.0),
                ("L", (176.000, y_yc + 18.500), (140.10, y_yc + 18.50)),
            ])
            _keep_lo = chamfered_solid_from_wire(_w_lo_bot, Z_XY_BOT - 0.10, Z_XY_BOT + 1.40, 0.90, chamfer_top=False)
            # Restrict lo_bot_ch08 to Y<=5.02 (covers full front/outboard bottom perimeter including stock X=166..172.9 without touching Y=18.50 rear cusp)
            _slab_lo = box(138.00, 179.50, y_yc - 21.00, y_yc + 5.02, Z_XY_BOT - 0.50, Z_XY_BOT + 1.00)
            lo_bot_ch08 = clean(_slab_lo.cut(_keep_lo))
            # Matching R=0.60mm native OCCT blended complement fillet cutter for X-rail slot (#6-#8) + lo_ic_cove + front cheek top (no #1-#5 channel, no X=156.30 seam)
            _lrf = 0.60
            _z_sbase, _z_sfloor, _z_stop = 342.00, 346.18, 352.23
            def _make_lo_slot_wire(pz: float, pad_air: float = 0.0) -> Part.Wire:
                x_in = _x10 - pad_air
                r10 = _r10 + pad_air
                dx = x_in - _cx10
                dy = -math.sqrt(r10 * r10 - dx * dx)
                y10 = _cy10 + dy
                a0 = math.atan2(dy, dx)
                am = 0.5 * (a0 - math.pi / 2.0)
                q0 = App.Vector(x_in, y_yc - 2.20, pz)
                q1 = App.Vector(x_in, y10, pz)
                qm = App.Vector(_cx10 + r10 * math.cos(am), _cy10 + r10 * math.sin(am), pz)
                q2 = App.Vector(_cx10, y_yc - 5.00 - pad_air, pz)
                q3 = App.Vector(154.50, y_yc - 5.00 - pad_air, pz)
                q4 = App.Vector(154.50, y_yc + 5.80, pz)
                q5 = App.Vector(150.30, y_yc + 5.80, pz)
                q6 = App.Vector(150.30, y_yc - 2.20, pz)
                return Part.Wire([
                    Part.makeLine(q0, q1),
                    Part.Arc(q1, qm, q2).toShape(),
                    Part.makeLine(q2, q3),
                    Part.makeLine(q3, q4),
                    Part.makeLine(q4, q5),
                    Part.makeLine(q5, q6),
                    Part.makeLine(q6, q0),
                ])
            _s_wall = Part.Face(_make_lo_slot_wire(_z_sbase, 0.0)).extrude(App.Vector(0, 0, _z_stop - _z_sbase))
            _s_floor = box(_x10, 154.50, y_yc - 2.20, y_yc + 6.02, _z_sbase, _z_sfloor)
            _lic_cx_s, _lic_cy_s, _lic_r_s = 139.10, y_yc + 5.02, 1.00
            _s_cove = Part.Face(Part.Wire([
                Part.makeLine(App.Vector(140.20, y_yc + 6.02, _z_sbase), App.Vector(_lic_cx_s, y_yc + 6.02, _z_sbase)),
                Part.Arc(
                    App.Vector(_lic_cx_s, y_yc + 6.02, _z_sbase),
                    App.Vector(_lic_cx_s + _lic_r_s * math.cos(math.radians(45.0)), _lic_cy_s + _lic_r_s * math.sin(math.radians(45.0)), _z_sbase),
                    App.Vector(140.10, _lic_cy_s, _z_sbase),
                ).toShape(),
                Part.makeLine(App.Vector(140.10, _lic_cy_s, _z_sbase), App.Vector(140.20, _lic_cy_s, _z_sbase)),
                Part.makeLine(App.Vector(140.20, _lic_cy_s, _z_sbase), App.Vector(140.20, y_yc + 6.02, _z_sbase)),
            ])).extrude(App.Vector(0, 0, _z_sfloor - _z_sbase))
            _s_slot = clean(_s_wall.fuse(_s_floor).fuse(_s_cove))
            _sel_slot = [
                e for e in _s_slot.Edges if (
                    (abs(e.CenterOfMass.z - _z_stop) < 0.05 and abs(e.CenterOfMass.y - (y_yc + 5.80)) > 0.05 and abs(e.CenterOfMass.x - 154.50) > 0.05) or
                    (abs(e.CenterOfMass.x - _x10) < 0.05 and abs(e.CenterOfMass.y - (y_yc - 2.20)) < 0.05 and e.CenterOfMass.z > _z_sfloor + 0.1) or
                    (abs(e.CenterOfMass.z - _z_sfloor) < 0.05 and e.CenterOfMass.x <= _x10 + 0.05 and abs(e.CenterOfMass.y - (y_yc + 6.02)) > 0.05)
                )
            ]
            _s_fil = clean(_s_slot.makeFillet(_lrf, _sel_slot))
            _spad = 0.35
            _lic_r_sp = _lic_r_s - _spad
            _s_covep = Part.Face(Part.Wire([
                Part.makeLine(App.Vector(140.20, y_yc + 6.02, _z_sbase + 1.0), App.Vector(_lic_cx_s, y_yc + 6.02, _z_sbase + 1.0)),
                Part.makeLine(App.Vector(_lic_cx_s, y_yc + 6.02, _z_sbase + 1.0), App.Vector(_lic_cx_s, _lic_cy_s + _lic_r_sp, _z_sbase + 1.0)),
                Part.Arc(
                    App.Vector(_lic_cx_s, _lic_cy_s + _lic_r_sp, _z_sbase + 1.0),
                    App.Vector(_lic_cx_s + _lic_r_sp * math.cos(math.radians(45.0)), _lic_cy_s + _lic_r_sp * math.sin(math.radians(45.0)), _z_sbase + 1.0),
                    App.Vector(_lic_cx_s + _lic_r_sp, _lic_cy_s, _z_sbase + 1.0),
                ).toShape(),
                Part.makeLine(App.Vector(_lic_cx_s + _lic_r_sp, _lic_cy_s, _z_sbase + 1.0), App.Vector(140.20, _lic_cy_s, _z_sbase + 1.0)),
                Part.makeLine(App.Vector(140.20, _lic_cy_s, _z_sbase + 1.0), App.Vector(140.20, y_yc + 6.02, _z_sbase + 1.0)),
            ])).extrude(App.Vector(0, 0, (_z_sfloor + _spad) - (_z_sbase + 1.0)))
            _s_pad = clean(
                Part.Face(_make_lo_slot_wire(_z_sbase + 1.0, _spad)).extrude(App.Vector(0, 0, (_z_stop + _spad) - (_z_sbase + 1.0)))
                .fuse(box(_x10 - _spad, 154.50, y_yc - 2.20, y_yc + 5.80, _z_sbase + 1.0, _z_stop + _spad))
                .fuse(box(_x10 - _spad, 154.50, y_yc + 5.80, y_yc + 6.02, _z_sbase + 1.0, _z_sfloor + _spad))
                .fuse(_s_covep)
                .common(box(139.10, 154.50, y_yc - 6.00, y_yc + 6.02, _z_sbase + 1.0, _z_stop + _spad))
            )
            slot_fillet_cutter = clean(_s_pad.cut(_s_fil))
            _l_p2_bay = cyl_z(151.262, y_yc - 13.740, 10.50, 342.23, 352.60)
            _l_p2_bot = cyl_z(151.262, y_yc - 13.740, 10.50, 341.43, 342.23).common(
                box(139.0, 163.0, y_yc - 13.740, y_yc - 1.00, 341.43, 342.23)
            )
            _l_p2_clr_lo = clean(
                _l_p2_bay.fuse(_l_p2_bot).cut(cyl_z(151.262, y_yc - 13.740, 4.10, 341.33, 352.70))
            )
            slot_and_mgn0 = fuse_all([slot_fillet_cutter, mgn_bolt_solids[0], lo_f67, _l_p2_clr_lo])
            lo_edge_fillets = [slot_and_mgn0]
            lo_pin_solids = [
                clean(
                    cyl_z(px, py, 2.55, pin_z0, bay_lo + 0.30).fuse(
                        Part.makeCone(2.55, 2.85, 0.30, App.Vector(px, py, bay_lo - 0.30))
                    )
                )
                for px, py, bay_lo, _bay_hi, pin_z0, _pin_z1 in _pin_specs
            ]
            xy_lo_bolts = Part.makeCompound([b3, b4, b5, b7, lo_bot_ch08] + lo_edge_fillets + mgn_bolt_solids[1:] + lo_pin_solids)
        else:
            # #15-#17: unified OCCT R=1.20mm vertical (#16) + R=0.80mm top perimeter fillet cutter on front tower
            _cx_p1, _cy_p1, _r_p1f = 164.502, y_yc - 0.500, 9.34
            _y_p1x = _cy_p1 - math.sqrt(_r_p1f * _r_p1f - (170.00 - _cx_p1) ** 2)
            _a_p1x = math.degrees(math.atan2(_y_p1x - _cy_p1, 170.00 - _cx_p1))
            _ft_z0, _ft_z1 = 342.23, 352.23
            _fp0 = App.Vector(158.50, y_yc - 20.00, _ft_z0)
            _fp1 = App.Vector(168.80, y_yc - 20.00, _ft_z0)
            _fp2 = App.Vector(170.00, y_yc - 18.80, _ft_z0)
            _fp3 = App.Vector(170.00, _y_p1x, _ft_z0)
            _fp4 = App.Vector(_cx_p1, _cy_p1 - _r_p1f, _ft_z0)
            _fp5 = App.Vector(158.50, _cy_p1 - _r_p1f, _ft_z0)
            _w_ft = Part.Wire([
                Part.makeLine(_fp0, _fp1),
                _arc_pt(168.80, y_yc - 18.80, 1.20, -90.0, 0.0, _ft_z0, _fp1, _fp2),
                Part.makeLine(_fp2, _fp3),
                _arc_pt(_cx_p1, _cy_p1, _r_p1f, _a_p1x, -90.0, _ft_z0, _fp3, _fp4),
                Part.makeLine(_fp4, _fp5),
                Part.makeLine(_fp5, _fp0),
            ])
            _s_ft = Part.Face(_w_ft).extrude(App.Vector(0, 0, _ft_z1 - _ft_z0))
            _v_ft16 = [e for e in _s_ft.Edges if abs(e.CenterOfMass.x - 170.00) < 0.05 and abs(e.CenterOfMass.y - _y_p1x) < 0.05]
            if _v_ft16:
                _s_ft = clean(_s_ft.makeFillet(1.20, _v_ft16))
            _e_ft_top = [e for e in _s_ft.Edges if abs(e.CenterOfMass.z - _ft_z1) < 0.05 and (
                abs(e.CenterOfMass.y - (y_yc - 20.00)) < 0.05 or
                abs(e.CenterOfMass.x - 170.00) < 0.05 or
                (e.CenterOfMass.x > 168.00 and e.CenterOfMass.y < y_yc - 18.00) or
                (e.CenterOfMass.x > 168.00 and e.CenterOfMass.y > _y_p1x - 1.50)
            )]
            if _e_ft_top:
                _s_ft = clean(_s_ft.makeFillet(0.80, _e_ft_top))
            for _f in _s_ft.Faces:
                if abs(_f.CenterOfMass.z - _ft_z1) < 0.02:
                    _s_ft = clean(_s_ft.fuse(_f.extrude(App.Vector(0, 0, 1.0))))
            _ft_outer = box(161.50, 171.00, y_yc - 20.60, y_yc - 7.00, _ft_z0 + 0.02, _ft_z1 + 0.50)
            lo_f1517 = clean(_ft_outer.cut(_s_ft))
            _r_p2_clr_lo = clean(
                cyl_z(151.262, y_yc - 13.740, 10.50, 351.43, 352.60)
                .common(box(139.0, 163.0, y_yc - 13.740, y_yc - 1.00, 351.43, 352.60))
                .cut(cyl_z(151.262, y_yc - 13.740, 4.10, 351.33, 352.70))
            )
            lo_f1517_and_p2 = fuse_all([lo_f1517, _r_p2_clr_lo, mgn_bolt_solids[0]])
            lo_pin_solids = [
                clean(
                    cyl_z(px, py, 2.55, pin_z0, bay_lo + 0.30).fuse(
                        Part.makeCone(2.55, 2.85, 0.30, App.Vector(px, py, bay_lo - 0.30))
                    )
                )
                for px, py, bay_lo, _bay_hi, pin_z0, _pin_z1 in _pin_specs
            ]
            xy_lo_bolts = Part.makeCompound([b3, b4, b5, b7, lo_f1517_and_p2] + mgn_bolt_solids[1:] + lo_pin_solids)

        _export_side_tools(
            tmp_dir,
            side_tag,
            sx,
            [
                ("tabcut", tab_cut, True),
                ("xrailback", xrail_back, True),
                ("xrailloclr", xrail_loclr, True),
                ("xylowfill", xy_lowfill, True),
                ("xyrearcut", xy_rearcut, True),
                ("xrailm3cut", xrail_m3cut, True),
                ("xrailslot", xrail_slot, True),
                ("xyupplug", up_plug_1, True),
                ("xylowplug", lo_plug_2, True),
                ("xyuprearext", xy_up_rearext, True),
                ("xyupbolts", xy_up_bolts, True),
                ("xylowfoot", xy_lo_foot, True),
                ("xylowbolts", xy_lo_bolts, True),
            ],
            tools,
            dz_shift=DZ_RAISE,
        )
    Z_XY_BOT, Z_X2020_MIN, Z_X2020_MAX = _saved_xy_z
    return tools


def make_drive_tools(tmp_dir: Path) -> Dict[str, Path]:
    """Build BREP tools for rear A/B stepper mounts and integrated top-deck risers."""
    tools: Dict[str, Path] = {}
    for side_tag, sx in [("R", +1.0), ("L", -1.0)]:
        # 3. Trim unused outboard ear flush at |X|=173.50 + matching (9.00, 8.20) Idler 1 arc + 0.40mm bottom chamfers
        _drv_out_wall = box(173.50, 210.0, 115.0, 180.0, Z_DRIVE_BOT - 2.0, Z_DRIVE_BOT + 36.0)
        _w_id1_keep = make_closed_xy_wire([
            ("L", (164.50, 135.50), (164.50, 127.30)),
            ("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0),
            ("L", (173.50, 135.50), (164.50, 135.50)),
        ])
        _drv_idler_arc = box(164.50, 176.0, 118.0, 135.50, Z_DRIVE_BOT - 2.0, Z_DRIVE_BOT + 36.0).cut(
            Part.Face(_w_id1_keep).extrude(App.Vector(0, 0, 40.0)).translate(App.Vector(0, 0, Z_DRIVE_BOT - 3.0))
        )
        _drv_front_ear = box(155.00, 176.0, 118.0, 127.30, Z_DRIVE_BOT - 2.0, Z_DRIVE_BOT + 36.0)
        # 0.40mm x 45deg bottom perimeter chamfers matching Voron stock Lower bottom chamfer depth
        _drv_ch_out = xz_wedge(135.50, 154.50, [
            (172.60, Z_DRIVE_BOT - 0.50), (174.20, Z_DRIVE_BOT - 0.50),
            (174.20, Z_DRIVE_BOT + 0.40), (173.50, Z_DRIVE_BOT + 0.40),
        ])
        _w_id1_ch = make_closed_xy_wire([
            ("L", (163.00, 137.00), (163.00, 127.30)),
            ("L", (163.00, 127.30), (164.50, 127.30)),
            ("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0),
            ("L", (173.50, 135.50), (173.50, 137.00)),
            ("L", (173.50, 137.00), (163.00, 137.00)),
        ])
        _drv_ch_arc = (
            box(164.50, 175.00, 125.00, 135.50, Z_DRIVE_BOT - 0.50, Z_DRIVE_BOT + 0.40)
            .cut(chamfered_solid_from_wire(_w_id1_ch, Z_DRIVE_BOT - 0.50, Z_DRIVE_BOT + 0.40, 0.90, chamfer_top=False))
        )
        drv_cut = clean(_drv_out_wall.fuse(_drv_idler_arc).fuse(_drv_front_ear).fuse(_drv_ch_out).fuse(_drv_ch_arc))

        # 4. Extend Lower inboard walls (#2 horn-free Y=129.00 blend + R=2.5mm front / R=1.5mm belt-tunnel fillets, #22-#23 Y=171.50)
        _w_inb_lo = make_closed_xy_wire([
            ("A", (102.50, 131.50), 2.50, 180.0, 270.0),
            ("L", (102.50, 129.00), (112.20, 129.00)),
            ("L", (112.20, 129.00), (112.20, 156.00)),
            ("L", (112.20, 156.00), (115.50, 156.00)),
            ("L", (115.50, 156.00), (115.50, 171.50)),
            ("L", (115.50, 171.50), (101.50, 171.50)),
            ("A", (101.50, 170.00), 1.50, 90.0, 180.0),
            ("L", (100.00, 170.00), (100.00, 131.50)),
        ])
        _w_rear_bot_lo = make_closed_xy_wire([
            ("L", (100.00, 171.50), (102.50, 171.50)),
            ("L", (102.50, 171.50), (102.50, 172.00)),
            ("L", (102.50, 172.00), (155.00, 172.00)),
            ("L", (155.00, 172.00), (155.00, 174.00)),
            ("L", (155.00, 174.00), (102.50, 174.00)),
            ("A", (102.50, 171.50), 2.50, 90.0, 180.0),
        ])
        # #6-#8: uniform 0.40mm bottom chamfer along smooth C1 S-curve + Idler 1 ellipse (full Z=336.23..342.23 flange)
        _dx_ls, _dy_ls = 7.20, 1.70
        _a_ls, _b_ls = _dx_ls * 0.5, _dy_ls * 0.5
        _r_ls = (_a_ls * _a_ls + _b_ls * _b_ls) / (2.0 * _b_ls)
        _th_ls = math.degrees(2.0 * math.atan2(_b_ls, _a_ls))
        _x_ls0, _x_ls1 = 151.80, 159.00
        _w_front_id1_lo = make_closed_xy_wire([
            ("L", (150.00, 129.00), (_x_ls0, 129.00)),
            ("A", (_x_ls0, 129.00 - _r_ls), _r_ls, 90.0, 90.0 - _th_ls),
            ("A", (_x_ls1, 127.30 + _r_ls), _r_ls, 270.0 - _th_ls, 270.0),
            ("L", (_x_ls1, 127.30), (X_IDLER, 127.30)),
            ("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0),
            ("L", (173.50, 135.50), (170.00, 135.50)),
            ("L", (170.00, 135.50), (170.00, 131.00)),
            ("L", (170.00, 131.00), (150.00, 131.00)),
            ("L", (150.00, 131.00), (150.00, 129.00)),
        ])
        _w_front_id1_lo_exp = make_closed_xy_wire([
            ("L", (149.00, 129.00), (_x_ls0, 129.00)),
            ("A", (_x_ls0, 129.00 - _r_ls), _r_ls, 90.0, 90.0 - _th_ls),
            ("A", (_x_ls1, 127.30 + _r_ls), _r_ls, 270.0 - _th_ls, 270.0),
            ("L", (_x_ls1, 127.30), (X_IDLER, 127.30)),
            ("E", (X_IDLER, 135.50), 9.00, 8.20, -90.0, 0.0),
            ("L", (173.50, 135.50), (173.50, 137.00)),
            ("L", (173.50, 137.00), (149.00, 137.00)),
            ("L", (149.00, 137.00), (149.00, 129.00)),
        ])
        _front_id1_fill_lo = clean(
            chamfered_solid_from_wire(_w_front_id1_lo_exp, Z_DRIVE_BOT, Z_DRIVE_BOT + 6.00, 0.40, chamfer_top=False)
            .common(Part.Face(_w_front_id1_lo).extrude(App.Vector(0, 0, 6.00)).translate(App.Vector(0, 0, Z_DRIVE_BOT)))
        )
        # Fill unused rear-outboard corner (#9/#10, #16) extending skin to X=145 & Y=151 with 0.40mm bottom chamfer
        _cx_dcor, _cy_dcor, _r_dcor = 159.99, 158.54, 17.00
        _a_dc0 = math.degrees(math.acos((173.50 - _cx_dcor) / _r_dcor))
        _a_dc1 = math.degrees(math.asin((174.00 - _cy_dcor) / _r_dcor))
        _p_dc0 = (_cx_dcor + _r_dcor * math.cos(math.radians(_a_dc0)), _cy_dcor + _r_dcor * math.sin(math.radians(_a_dc0)))
        _p_dc1 = (_cx_dcor + _r_dcor * math.cos(math.radians(_a_dc1)), _cy_dcor + _r_dcor * math.sin(math.radians(_a_dc1)))
        _w_cor_fill_lo = make_closed_xy_wire([
            ("L", (145.00, 172.00), (154.50, 172.00)),
            ("L", (154.50, 172.00), (154.50, 159.00)),
            ("L", (154.50, 159.00), (159.50, 154.50)),
            ("L", (159.50, 154.50), (171.50, 154.50)),
            ("L", (171.50, 154.50), (171.50, 151.00)),
            ("L", (171.50, 151.00), (173.50, 151.00)),
            ("L", (173.50, 151.00), _p_dc0),
            ("A", (_cx_dcor, _cy_dcor), _r_dcor, _a_dc0, _a_dc1),
            ("L", _p_dc1, (145.00, 174.00)),
            ("L", (145.00, 174.00), (145.00, 172.00)),
        ])
        _w_cor_fill_lo_exp = make_closed_xy_wire([
            ("L", (144.00, 171.00), (153.50, 171.00)),
            ("L", (153.50, 171.00), (153.50, 158.00)),
            ("L", (153.50, 158.00), (158.50, 153.50)),
            ("L", (158.50, 153.50), (170.50, 153.50)),
            ("L", (170.50, 153.50), (170.50, 150.00)),
            ("L", (170.50, 150.00), (173.50, 150.00)),
            ("L", (173.50, 150.00), _p_dc0),
            ("A", (_cx_dcor, _cy_dcor), _r_dcor, _a_dc0, _a_dc1),
            ("L", _p_dc1, (144.00, 174.00)),
            ("L", (144.00, 174.00), (144.00, 171.00)),
        ])
        _cor_fill_lo = clean(
            chamfered_solid_from_wire(_w_cor_fill_lo_exp, Z_DRIVE_BOT, Z_DRIVE_BOT + 15.98, 0.40, chamfer_top=False)
            .common(Part.Face(_w_cor_fill_lo).extrude(App.Vector(0, 0, 15.98)).translate(App.Vector(0, 0, Z_DRIVE_BOT)))
        )
        # #1/#2 solid bottom plugs for Idler 1 & Idler 2 (30mm steel dowel pins; R=4.30 cap swallows R=3.862 bottom chamfer)
        _id1_plug_lo = clean(
            cyl_z(X_IDLER,  135.50, 4.30, Z_DRIVE_BOT - 0.10, Z_DRIVE_BOT + 1.60)
            .fuse(cyl_z(X_IDLER,  135.50, 3.80, Z_DRIVE_BOT, Z_DRIVE_BOT + 6.00))
        )
        _id2_plug_lo = clean(
            cyl_z(X_IDLER2, 166.50, 4.30, Z_DRIVE_BOT - 0.10, Z_DRIVE_BOT + 1.60)
            .fuse(cyl_z(X_IDLER2, 166.50, 3.80, Z_DRIVE_BOT, Z_DRIVE_BOT + 6.00))
        )
        _a_ls156 = 270.0 - math.degrees(math.asin((_x_ls1 - 156.00) / _r_ls))
        _y_ls156 = (127.30 + _r_ls) - math.sqrt(_r_ls * _r_ls - (_x_ls1 - 156.00) ** 2)
        _front_left_mid_lo = box(111.50, 127.50, 129.00, 131.25, Z_DRIVE_BOT + 5.50, Z_DRIVE_BOT + 15.98)
        _w_right_mid_lo = make_closed_xy_wire([
            ("L", (141.50, 129.00), (_x_ls0, 129.00)),
            ("A", (_x_ls0, 129.00 - _r_ls), _r_ls, 90.0, 90.0 - _th_ls),
            ("A", (_x_ls1, 127.30 + _r_ls), _r_ls, 270.0 - _th_ls, _a_ls156),
            ("L", (156.00, _y_ls156), (156.00, 131.25)),
            ("L", (156.00, 131.25), (141.50, 131.25)),
            ("L", (141.50, 131.25), (141.50, 129.00)),
        ])
        _front_right_mid_lo = Part.Face(_w_right_mid_lo).extrude(App.Vector(0, 0, (Z_DRIVE_BOT + 15.98) - (Z_DRIVE_BOT + 5.50))).translate(App.Vector(0, 0, Z_DRIVE_BOT + 5.50))
        _inb_void_fill_lo = clean(
            box(111.50, 127.50, 138.00, 157.50, Z_DRIVE_BOT + 5.50, Z_DRIVE_BOT + 15.98)
            .cut(cyl_z(X_MOTOR, Y_MOTOR, 11.10, Z_DRIVE_BOT + 4.50, Z_DRIVE_BOT + 17.00))
        )
        _m5_align_plug_lo = cyl_z(117.65, 158.73, 3.45, Z_DRIVE_BOT + 5.50, Z_DRIVE_BOT + 15.98)
        _inb_main_lo = clean(
            Part.Face(_w_inb_lo).extrude(App.Vector(0, 0, 15.98)).translate(App.Vector(0, 0, Z_DRIVE_BOT))
            .fuse(box(108.00, 115.80, 129.00, 134.50, Z_DRIVE_BOT, Z_DRIVE_BOT + 6.00))
            .fuse(box(108.00, 115.80, 131.00, 134.50, Z_DRIVE_BOT + 6.00, Z_DRIVE_BOT + 15.98))
            .fuse(box(114.50, 118.50, 129.00, 131.50, Z_DRIVE_BOT, Z_DRIVE_BOT + 2.00))  # #14 front chamfer fill
            .fuse(Part.Face(_w_rear_bot_lo).extrude(App.Vector(0, 0, 6.00)).translate(App.Vector(0, 0, Z_DRIVE_BOT)))
            .fuse(_cor_fill_lo)
            .fuse(_front_id1_fill_lo)
            .fuse(_front_left_mid_lo)
            .fuse(_front_right_mid_lo)
            .fuse(_inb_void_fill_lo)
            .fuse(_m5_align_plug_lo)
        )
        # #1 (+ symmetric A_Lower mating bore): Close unused split-face alignment pocket/bore at (|X|=166.44, Y=150.94)
        if side_tag == "L":
            _out_align_plug_lo = cyl_z(166.44, 150.94, 3.40, Z_DRIVE_BOT + 11.27, Z_DRIVE_BOT + 15.999)
        else:
            _out_align_plug_lo = cyl_z(166.44, 150.94, 2.50, Z_DRIVE_BOT + 5.27, Z_DRIVE_BOT + 15.995)
        drv_inb_ext_lo = Part.makeCompound([_inb_main_lo, _id1_plug_lo, _id2_plug_lo, _out_align_plug_lo])

        # 5. Trim unused inboard 2020 wing past |X|=100.0 + R=2.5mm rear-inboard fillet + 0.40mm flush bottom chamfers
        _drv_inb_trim = box(40.0, 100.0, 115.0, 180.0, Z_DRIVE_BOT - 2.0, Z_DECK_MOUNT + 2.0)
        _drv_inb_r25 = box(99.5, 102.5, 171.5, 175.0, Z_DRIVE_BOT - 2.0, Z_DRIVE_BOT + 36.0).cut(
            cyl_z(102.5, 171.5, 2.50, Z_DRIVE_BOT - 3.0, Z_DRIVE_BOT + 37.0)
        )
        _drv_ch_x100 = xz_wedge(131.50, 171.50, [
            (99.40, Z_DRIVE_BOT - 0.50), (100.90, Z_DRIVE_BOT - 0.50), (100.00, Z_DRIVE_BOT + 0.40), (99.40, Z_DRIVE_BOT + 0.40),
        ])
        _drv_ch_y129 = yz_wedge(102.50, 118.50, [
            (128.40, Z_DRIVE_BOT - 0.50), (129.90, Z_DRIVE_BOT - 0.50), (129.00, Z_DRIVE_BOT + 0.40), (128.40, Z_DRIVE_BOT + 0.40),
        ])
        _drv_ch_y174 = yz_wedge(102.50, 155.00, [
            (173.10, Z_DRIVE_BOT - 0.50), (174.60, Z_DRIVE_BOT - 0.50), (174.60, Z_DRIVE_BOT + 0.40), (174.00, Z_DRIVE_BOT + 0.40),
        ])
        _drv_ch_fl_corner = box(99.4, 102.5, 128.4, 131.5, Z_DRIVE_BOT - 0.50, Z_DRIVE_BOT + 0.40).cut(
            cyl_z(102.5, 131.5, 1.60, Z_DRIVE_BOT - 0.60, Z_DRIVE_BOT).fuse(
                Part.makeCone(1.60, 2.50, 0.90, App.Vector(102.5, 131.5, Z_DRIVE_BOT - 0.50))
            )
        )
        _drv_ch_rl_corner = box(99.4, 102.5, 171.5, 174.6, Z_DRIVE_BOT - 0.50, Z_DRIVE_BOT + 0.40).cut(
            cyl_z(102.5, 171.5, 1.60, Z_DRIVE_BOT - 0.60, Z_DRIVE_BOT).fuse(
                Part.makeCone(1.60, 2.50, 0.90, App.Vector(102.5, 171.5, Z_DRIVE_BOT - 0.50))
            )
        )
        _drv_pin_cuts = [
            clean(
                cyl_z(px, py, 2.55, Z_DRIVE_BOT + 1.60, Z_DRIVE_BOT + 6.30)
                .fuse(Part.makeCone(2.55, 2.85, 0.30, App.Vector(px, py, Z_DRIVE_BOT + 5.70)))
            )
            for px, py in ((X_IDLER, 135.50), (X_IDLER2, 166.50))
        ]
        _m3_motor_cbs = [
            clean(
                cyl_z(bx, by, 3.02, Z_DRIVE_BOT + 21.00, Z_DRIVE_BOT + 32.37)
                .fuse(Part.makeCone(3.02, 3.32, 0.30, App.Vector(bx, by, Z_DRIVE_BOT + 31.70)))
                .fuse(cyl_z(bx, by, 3.32, Z_DRIVE_BOT + 32.00, Z_DRIVE_BOT + 32.37))
            )
            for bx, by in ((119.00, 165.50), (150.00, 165.50), (150.00, 134.50), (119.00, 134.50))
        ]
        drv_up_pin = Part.makeCompound([
            clean(
                cyl_z(X_IDLER, 135.50, 2.55, Z_DRIVE_BOT + 26.00 - 0.30, Z_DRIVE_BOT + 32.00)
                .fuse(Part.makeCone(2.85, 2.55, 0.30, App.Vector(X_IDLER, 135.50, Z_DRIVE_BOT + 26.00)))
            ),
            clean(
                cyl_z(X_IDLER2, 166.50, 2.55, Z_DRIVE_BOT + 26.00 - 0.30, Z_DRIVE_BOT + 32.30)
                .fuse(Part.makeCone(2.85, 2.55, 0.30, App.Vector(X_IDLER2, 166.50, Z_DRIVE_BOT + 26.00)))
            ),
        ] + _m3_motor_cbs)
        _drv_bot_skim = box(98.0, 175.0, 125.0, 176.0, Z_DRIVE_BOT - 1.0, Z_DRIVE_BOT + 0.01)
        drv_inb_cut = Part.makeCompound(
            [
                clean(
                    _drv_inb_trim.fuse(_drv_inb_r25).fuse(_drv_ch_x100).fuse(_drv_ch_y129)
                    .fuse(_drv_ch_y174).fuse(_drv_ch_fl_corner).fuse(_drv_ch_rl_corner)
                    .fuse(_drv_bot_skim)
                )
            ]
            + _drv_pin_cuts
        )
        # 6. Integrated rear top-deck riser (#5/#6) unioned onto VT_A/B_Stepper_Upper
        drv_riser = build_rear_drive_riser_tool(int(sx))
        _export_side_tools(
            tmp_dir,
            side_tag,
            sx,
            [
                ("drvcut", drv_cut, True),
                ("drvinbextlo", drv_inb_ext_lo, True),
                ("drvinbcut", drv_inb_cut, True),
                ("drvriser", drv_riser, False),
                ("drvuppin", drv_up_pin, True),
            ],
            tools,
        )
    return tools


def make_front_idler_tools(tmp_dir: Path) -> Dict[str, Path]:
    """Build BREP tools for outboard AD5M-frame mounting and inboard trim on Front Idler housings."""
    tools: Dict[str, Path] = {}
    dz = DZ_RAISE
    for side_tag, sx in [("R", +1.0), ("L", -1.0)]:
        # 7. Front Trident Idler Housing: remove inboard 2020 flanges + T-slot nubs (#1/#2) flush to arches
        _fi_arch_top = cyl_y(X_IDLER, -170.00, -122.00, 364.48 + dz, 16.00)
        _fi_arch_bot = cyl_y(X_IDLER, -170.00, -122.00, 339.98 + dz, 16.00)
        _fi_top_nub_cut = box(154.00, 160.00, -160.00, -148.00, 375.00 + dz, 383.00 + dz).cut(_fi_arch_top)
        _fi_bot_nub_cut = box(154.00, 160.00, -160.00, -148.00, 322.00 + dz, 330.00 + dz).cut(_fi_arch_bot)
        fi_flange_cut = clean(
            box(125.00, 155.50, -175.00, -120.00, 320.00 + dz, 385.00 + dz)
            .fuse(_fi_top_nub_cut)
            .fuse(_fi_bot_nub_cut)
        )
        _fi_win_z0, _fi_win_z1 = (347.23 + dz, 362.23 + dz) if side_tag == "R" else (342.23 + dz, 357.23 + dz)
        _fi_fill_bot = clean(
            box(155.50, 157.80, -167.25, -125.00, 323.50 + dz, _fi_win_z0).common(_fi_arch_bot)
        )
        _fi_fill_top = clean(
            box(155.50, 157.80, -167.25, -125.00, _fi_win_z1, 381.00 + dz).common(_fi_arch_top)
        )
        for _part_name, _sh in (("bot", _fi_fill_bot), ("top", _fi_fill_top)):
            _e_arch = [
                e for e in _sh.Edges
                if abs(e.CenterOfMass.x - 155.50) < 0.05
                and ((_part_name == "bot" and e.CenterOfMass.z < 330.0 + dz) or (_part_name == "top" and e.CenterOfMass.z > 374.0 + dz))
            ]
            if _e_arch:
                _sh = clean(_sh.makeFillet(1.00, _e_arch))
            _e_front_inb = [
                e for e in _sh.Edges
                if abs(e.CenterOfMass.x - 155.50) < 0.05 and abs(e.CenterOfMass.y + 167.25) < 0.05
            ]
            if _e_front_inb:
                _sh = clean(_sh.makeFillet(0.80, _e_front_inb))
            if _part_name == "bot":
                _fi_fill_bot = _sh
            else:
                _fi_fill_top = _sh
        _fi_front_tab_clr = box(156.48, 159.00, -168.00, -166.55, 328.20 + dz, 376.25 + dz)
        _fi_fill_bot = clean(_fi_fill_bot.cut(_fi_front_tab_clr))
        _fi_fill_top = clean(_fi_fill_top.cut(_fi_front_tab_clr))
        # Extend outboard faces to inside of AD5M frame, blend seamless top roof, and fillet non-bed edges
        _fi_out_win_z0, _fi_out_win_z1 = (347.23 + dz, 367.23 + dz) if side_tag == "R" else (337.23 + dz, 357.23 + dz)
        _fi_out_poly = [
            (171.60, -167.25),
            (179.04, -167.25),
            (179.37, -166.00),
            (179.58, -165.00),
            (179.74, -164.00),
            (179.85, -163.00),
            (179.93, -161.50),
            (179.94, -125.00),
            (169.40, -125.00),
            (171.60, -128.50),
            (171.60, -167.25),
        ]
        _fi_top_roof = clean(
            box(165.00, 172.00, -167.25, -125.00, 376.80 + dz, 380.45 + dz)
            .cut(cyl_y(X_IDLER, -170.00, -122.00, 364.48 + dz, 15.30))
        )
        _fi_bot_arch_blend = clean(
            box(169.60, 174.50, -167.25, -125.00, 323.50 + dz, 327.50 + dz).common(_fi_arch_bot)
        )
        _fi_out_ext = clean(
            xy_wedge(327.33 + dz, 380.45 + dz, _fi_out_poly).fuse(_fi_top_roof).fuse(_fi_bot_arch_blend)
        )
        _fi_out_cuts = [
            box(169.00, 172.70, -168.00, -124.00, _fi_out_win_z0 - 0.10, _fi_out_win_z1 + 0.10),
            box(169.00, 172.65, -168.00, -166.55, 328.20 + dz, 376.25 + dz),
            box(174.85, 181.00, -147.15, -145.35, 320.00, 392.00),
            box(174.85, 181.00, -156.50, -145.35, 370.70, 392.00),
            box(178.74, 181.00, -145.50, -124.00, 370.70, 392.00),
        ]
        for _fi_c in _fi_out_cuts:
            _fi_out_ext = clean(_fi_out_ext.cut(_fi_c))

        def _on_z(e: Part.Edge, z0: float) -> bool:
            return all(abs(v.Point.z - z0) < 0.05 for v in e.Vertexes)

        def _on_y(e: Part.Edge, y0: float) -> bool:
            return all(abs(v.Point.y - y0) < 0.05 for v in e.Vertexes)

        def _is_vert(e: Part.Edge) -> bool:
            ps = [v.Point for v in e.Vertexes]
            return len(ps) == 2 and abs(ps[0].x - ps[1].x) < 0.05 and abs(ps[0].y - ps[1].y) < 0.05 and abs(ps[0].z - ps[1].z) > 1.0

        _fi_edges_r08 = [
            e for e in _fi_out_ext.Edges
            if (
                (_on_z(e, 380.45 + dz) and e.CenterOfMass.y < -125.50 and (
                    e.CenterOfMass.x >= 178.60
                    or (e.CenterOfMass.y < -161.00 and e.CenterOfMass.x >= 178.90)
                    or (_on_y(e, -167.25) and e.CenterOfMass.x >= 166.00)
                    or (e.CenterOfMass.x >= 174.80 and -156.55 <= e.CenterOfMass.y <= -145.30)
                ))
                or (_on_z(e, 327.33 + dz) and e.CenterOfMass.y < -125.50 and (
                    e.CenterOfMass.x >= 178.90
                    or (_on_y(e, -167.25) and e.CenterOfMass.x >= 172.80)
                ))
                or (_is_vert(e) and (
                    (_on_y(e, -167.25) and e.CenterOfMass.x >= 178.90)
                    or (
                        (
                            (abs(e.CenterOfMass.x - 179.94) < 0.05 and abs(e.CenterOfMass.y + 156.50) < 0.05)
                            or (abs(e.CenterOfMass.x - 178.74) < 0.05 and abs(e.CenterOfMass.y + 145.35) < 0.05)
                        )
                        and e.CenterOfMass.z > 370.80
                    )
                ))
            )
        ]
        if _fi_edges_r08:
            _fi_out_ext = clean(_fi_out_ext.makeFillet(0.80, _fi_edges_r08))
            assert _fi_out_ext.isValid() and len(_fi_out_ext.Solids) == 1, "Pass 1 fillet invalid"

        _fi_edges_r05 = [
            e for e in _fi_out_ext.Edges
            if _on_z(e, 370.70) and abs(e.CenterOfMass.x - 179.94) < 0.05
            and (e.CenterOfMass.y > -145.30 or -156.50 < e.CenterOfMass.y < -147.15)
        ]
        if _fi_edges_r05:
            _fi_out_ext = clean(_fi_out_ext.makeFillet(0.50, _fi_edges_r05))
            assert _fi_out_ext.isValid() and len(_fi_out_ext.Solids) == 1, "Pass 2 fillet invalid"

        fi_side_fill = Part.makeCompound([_fi_fill_bot, _fi_fill_top, _fi_out_ext])
        _fi_rear_ch_top_arch = box(154.50, 165.50, -126.25, -124.75, 372.00 + dz, 382.00 + dz).cut(
            Part.makeCone(16.50, 15.00, 1.50, App.Vector(X_IDLER, -126.25, 364.48 + dz), App.Vector(0, 1, 0))
        )
        _fi_rear_ch_bot = clean(
            yz_wedge(154.50, 180.50, [(-126.25, 326.83 + dz), (-124.75, 326.83 + dz), (-124.75, 328.33 + dz)])
            .fuse(box(154.50, 180.50, -126.25, -124.75, 323.00 + dz, 326.83 + dz))
            .cut(Part.makeCone(16.50, 15.00, 1.50, App.Vector(X_IDLER, -126.25, 339.98 + dz), App.Vector(0, 1, 0)))
        )
        _fi_rear_ch_step = clean(
            yz_wedge(177.50, 180.50, [(-126.25, 371.20), (-124.75, 371.20), (-124.75, 369.70)])
            .common(xy_wedge(369.50, 371.50, [(177.74, -124.75), (180.50, -124.75), (180.50, -126.25), (179.24, -126.25)]))
        )
        if side_tag == "R":
            _fi_rear_ch_slot = yz_wedge(155.00, 159.50, [(-125.65, 362.23 + dz), (-124.75, 362.23 + dz), (-124.75, 363.13 + dz)])
        else:
            _fi_rear_ch_slot = yz_wedge(155.00, 159.50, [(-125.65, 342.23 + dz), (-124.75, 342.23 + dz), (-124.75, 341.33 + dz)])
        _fi_rear_skim = clean(
            box(154.00, 181.00, -125.25, -124.00, 320.00, 392.00)
            .fuse(xy_wedge(320.00, 392.00, [(155.00, -126.25), (156.50, -124.75), (155.00, -124.75)]))
            .fuse(xy_wedge(326.00, 371.50, [(178.94, -124.75), (180.44, -124.75), (180.44, -126.25)]))
            .fuse(xy_wedge(370.70, 392.00, [(177.74, -124.75), (179.24, -124.75), (179.24, -126.25)]))
            .fuse(_fi_rear_ch_step)
            .fuse(yz_wedge(164.50, 180.50, [(-126.25, 380.95 + dz), (-124.75, 380.95 + dz), (-124.75, 379.45 + dz)]))
            .fuse(_fi_rear_ch_top_arch)
            .fuse(_fi_rear_ch_bot)
            .fuse(_fi_rear_ch_slot)
        )

        def _fi_bolt_cut(x_bore0: float, x_cb_in: float, bz: float) -> Part.Shape:
            return clean(
                cyl_x(x_bore0, 180.50, -159.00, bz, SHCS_M4_CLR / 2.0)
                .fuse(Part.makeCone(
                    SHCS_M4_CLR / 2.0, SHCS_M4_CLR / 2.0 + 0.45, 0.45,
                    App.Vector(179.59, -159.00, bz), App.Vector(1, 0, 0),
                ))
                .fuse(hex_prism_x(x_bore0, x_cb_in, -159.00, bz, 7.25, rot_deg=0.0))
            )

        def _hex_wire_x(x_pos: float, af: float, bz: float) -> Part.Wire:
            r = af / math.sqrt(3.0)
            pts = [
                App.Vector(x_pos, -159.00 + r * math.cos(math.radians(60 * k)), bz + r * math.sin(math.radians(60 * k)))
                for k in range(6)
            ]
            return Part.Face(Part.makePolygon(pts + [pts[0]])).OuterWire

        _fi_z_win_bolt, _fi_z_solid_bolt = (369.10, 337.36) if side_tag == "R" else (348.36, 380.10)
        _fi_bolt_win = _fi_bolt_cut(172.00, 176.20, _fi_z_win_bolt)
        _fi_bolt_solid = clean(
            _fi_bolt_cut(154.50, 165.50, _fi_z_solid_bolt)
            .fuse(Part.makeLoft([
                _hex_wire_x(155.35, 7.65, _fi_z_solid_bolt),
                _hex_wire_x(155.75, 7.25, _fi_z_solid_bolt),
            ], True))
        )
        _fi_top_y, _fi_top_z = -136.00, 376.00
        _fi_top_x0, _fi_top_x1 = 170.90, 174.50
        _w_fi_top_out = Part.Face(Part.makePolygon([
            App.Vector(_fi_top_x0 - 0.40, _fi_top_y - 4.025, 380.65 + dz),
            App.Vector(_fi_top_x1 + 0.40, _fi_top_y - 4.025, 380.65 + dz),
            App.Vector(_fi_top_x1 + 0.40, _fi_top_y + 4.025, 380.65 + dz),
            App.Vector(_fi_top_x0 - 0.40, _fi_top_y + 4.025, 380.65 + dz),
            App.Vector(_fi_top_x0 - 0.40, _fi_top_y - 4.025, 380.65 + dz),
        ])).OuterWire
        _w_fi_top_in = Part.Face(Part.makePolygon([
            App.Vector(_fi_top_x0, _fi_top_y - 3.625, 380.05 + dz),
            App.Vector(_fi_top_x1, _fi_top_y - 3.625, 380.05 + dz),
            App.Vector(_fi_top_x1, _fi_top_y + 3.625, 380.05 + dz),
            App.Vector(_fi_top_x0, _fi_top_y + 3.625, 380.05 + dz),
            App.Vector(_fi_top_x0, _fi_top_y - 3.625, 380.05 + dz),
        ])).OuterWire
        _fi_bolt_top = clean(
            cyl_x(170.50, 180.50, _fi_top_y, _fi_top_z, SHCS_M4_CLR / 2.0)
            .fuse(Part.makeCone(
                SHCS_M4_CLR / 2.0, SHCS_M4_CLR / 2.0 + 0.45, 0.45,
                App.Vector(178.39, _fi_top_y, _fi_top_z), App.Vector(1, 0, 0),
            ))
            .fuse(hex_prism_x(_fi_top_x0, _fi_top_x1, _fi_top_y, _fi_top_z, 7.25, rot_deg=30.0))
            .fuse(box(_fi_top_x0, _fi_top_x1, _fi_top_y - 3.625, _fi_top_y + 3.625, _fi_top_z, 380.45 + dz + 1.05))
            .fuse(Part.makeLoft([_w_fi_top_out, _w_fi_top_in], True))
        )
        fi_rear_trim = Part.makeCompound([_fi_rear_skim, _fi_bolt_win, _fi_bolt_solid, _fi_bolt_top])

        # Replace all 10 stock M3 heat-set bores (L+R Front & Carrier_B) with M3 hex nut pockets (AF=5.85, 2.80mm deep)
        _fi_z_mid = Z_BELT_A if side_tag == "R" else Z_BELT_B
        _fi_front_zs = (_fi_z_mid - 18.650, _fi_z_mid + 18.650)
        _fi_carb_zs = (_fi_z_mid - 11.800, _fi_z_mid + 11.800)

        fi_front_plug = Part.makeCompound([
            cyl_y(X_IDLER, -172.60, -167.25, z, 2.55) for z in _fi_front_zs
        ])
        _front_cuts = []
        for z in _fi_front_zs:
            _front_cuts.append(
                clean(
                    hex_prism_y(X_IDLER, -176.00, -172.45, z, 5.85, rot_deg=30.0)
                    .fuse(cyl_y(X_IDLER, -173.00, -166.50, z, 1.75))
                )
            )
        fi_front_cut = Part.makeCompound(_front_cuts)

        fi_carb_plug = Part.makeCompound(
            [cyl_y(X_IDLER, -161.65, -155.30, z, 2.55) for z in _fi_carb_zs]
            + [cyl_y(X_IDLER, -160.10, -154.65, _fi_z_mid, 2.55)]
        )
        _carb_cuts = []
        for z in _fi_carb_zs:
            _carb_cuts.append(
                clean(
                    hex_prism_y(X_IDLER, -162.50, -158.85, z, 5.85, rot_deg=30.0)
                    .fuse(cyl_y(X_IDLER, -159.40, -148.00, z, 1.75))
                )
            )
        _carb_cuts.append(
            clean(
                hex_prism_y(X_IDLER, -157.45, -153.80, _fi_z_mid, 5.85, rot_deg=30.0)
                .fuse(cyl_y(X_IDLER, -162.50, -157.00, _fi_z_mid, 1.75))
            )
        )
        fi_carb_cut = Part.makeCompound(_carb_cuts)

        _export_side_tools(
            tmp_dir,
            side_tag,
            sx,
            [
                ("fiflangecut", fi_flange_cut, True),
                ("fisidefill", fi_side_fill, True),
                ("fireartrim", fi_rear_trim, True),
                ("fifrontplug", fi_front_plug, True),
                ("fifrontcut", fi_front_cut, True),
                ("ficarbplug", fi_carb_plug, True),
                ("ficarbcut", fi_carb_cut, True),
            ],
            tools,
        )
    return tools


def _pulley_tangent_2d(c1: Tuple[float, float], r1: float, s1: int, c2: Tuple[float, float], r2: float, s2: int) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """Return tangent points on circles (c1,r1) and (c2,r2) with winding signs s1, s2 (+1=CCW, -1=CW)."""
    x1, y1 = c1; x2, y2 = c2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    ux, uy = dx / d, dy / d
    vx, vy = -uy, ux  # 90 deg CCW normal
    if s1 == s2:
        # External tangent
        cos_a = (s1 * (r1 - r2)) / d
        sin_a = s1 * math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        nx = cos_a * ux - sin_a * vx
        ny = cos_a * uy - sin_a * vy
        return (x1 + r1 * nx, y1 + r1 * ny), (x2 + r2 * nx, y2 + r2 * ny)
    # Internal cross tangent
    cos_a = (r1 + r2) / d
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    # Rotate (ux,uy) by s1 * acos((r1+r2)/d)
    nx1 = cos_a * ux - s1 * sin_a * vx
    ny1 = cos_a * uy - s1 * sin_a * vy
    return (x1 + r1 * nx1, y1 + r1 * ny1), (x2 - r2 * nx1, y2 - r2 * ny1)


def belt_loop_waypoints(x_c: float, y_yc: float, side: int) -> Tuple[List[Tuple[Tuple[float, float], float, int]], float]:
    """Exact closed-loop CoreXY belt path matching trident_assembly.step (side=+1 Belt A, -1 Belt B).
    Returns (list of (center_xy, pitch_r, dir_sign) plus total loop length_mm).
    """
    sx = float(side)
    y_xbelt = y_yc - 7.00
    r = 6.50
    # Belt nodes in travel order around the loop (right side=+1 mirrors X cleanly for side=-1)
    # Pulley order: BFI(+sx*141,-147.5) -> XY_Same_Pin2(+sx*127.76, y_yc-13.74) -> Carriage(x_c) -> XY_Opp_Pin1(-sx*141, y_yc-0.50)
    # -> Opp_Idler1(-sx*141, 135.5) -> Opp_Idler2(-sx*107, 166.5) -> Same_Idler2(+sx*107, 166.5) -> Same_Motor(+sx*111, 150) -> Same_Idler1(+sx*141, 135.5)
    # Verify signs match CCW/CW wrap around outer Belt A (+X):
    # Coming UP from BFI(+141,-147.5) on X=+134.5 -> Pin2(+127.76, y_yc-13.74, r=6.74): wraps X=+134.5 to Y=y_yc-7.0 (+Y top) -> goes -X to Carriage!
    nodes = [
        ((sx * X_IDLER, Y_FRONT_IDLER), 6.50, -int(sx)),  # Front Trident idler (collinear 164.50mm)
        ((sx * X_XY_PIN2, y_yc - 13.74), 6.74,  int(sx)), # Same XY Pin 2 (151.26mm)
        ((-sx * X_IDLER, y_yc - 0.50),  6.50, -int(sx)),  # Opposite XY Pin 1 (164.50mm)
        ((-sx * X_IDLER, 135.50),       6.50, -int(sx)),  # Opposite Rear Idler 1 (164.50mm)
        ((-sx * X_IDLER2, 166.50),      6.50, -int(sx)),  # Opposite Rear Idler 2 (130.50mm)
        ((sx * X_IDLER2,  166.50),      6.50, -int(sx)),  # Same Rear Idler 2 (130.50mm)
        ((sx * X_MOTOR,  Y_MOTOR),      6.50,  int(sx)),  # Same Motor 20T Pulley (134.50mm)
        ((sx * X_IDLER,  135.50),       6.50, -int(sx)),  # Same Rear Idler 1 (164.50mm)
    ]
    n = len(nodes)
    tot_len = 0.0
    raw_poly: List[Tuple[float, float]] = []
    for i in range(n):
        c1, r1, s1 = nodes[i]
        c2, r2, s2 = nodes[(i + 1) % n]
        c0, r0, s0 = nodes[(i - 1) % n]
        _, p_in  = _pulley_tangent_2d(c0, r0, s0, c1, r1, s1)
        p_out, p_nxt = _pulley_tangent_2d(c1, r1, s1, c2, r2, s2)
        a1 = math.atan2(p_in[1] - c1[1], p_in[0] - c1[0])
        a2 = math.atan2(p_out[1] - c1[1], p_out[0] - c1[0])
        da = (a2 - a1) % (2 * math.pi)
        if s1 < 0:
            da = -((a1 - a2) % (2 * math.pi))
        tot_len += abs(da) * r1
        steps = max(2, int(abs(da) / math.radians(15.0)) + 1)
        for k in range(steps + 1):
            ang = a1 + da * (k / steps)
            pt = (c1[0] + r1 * math.cos(ang), c1[1] + r1 * math.sin(ang))
            if not raw_poly or math.hypot(pt[0] - raw_poly[-1][0], pt[1] - raw_poly[-1][1]) > 0.05:
                raw_poly.append(pt)
        tot_len += math.hypot(p_nxt[0] - p_out[0], p_nxt[1] - p_out[1])
    if len(raw_poly) > 2 and math.hypot(raw_poly[0][0] - raw_poly[-1][0], raw_poly[0][1] - raw_poly[-1][1]) <= 0.05:
        raw_poly.pop()
    return raw_poly, round(tot_len, 4)


def make_belt_shape(poly: List[Tuple[float, float]], z_mid: float, thick: float = 1.26, height: float = 6.0) -> Part.Shape:
    """Create thin closed-loop belt solid (half-thickness offset inside/outside pitch centerline)."""
    n = len(poly)
    outer, inner = [], []
    ht = thick * 0.5
    for i in range(n):
        px, py = poly[i]
        ax, ay = poly[(i - 1) % n]
        bx, by = poly[(i + 1) % n]
        u1x, u1y = px - ax, py - ay; l1 = math.hypot(u1x, u1y)
        u2x, u2y = bx - px, by - py; l2 = math.hypot(u2x, u2y)
        u1x, u1y = u1x / l1, u1y / l1
        u2x, u2y = u2x / l2, u2y / l2
        tx, ty = u1x + u2x, u1y + u2y
        tl = math.hypot(tx, ty)
        if tl < 1e-8:
            nx, ny = u1y, -u1x
        else:
            tx, ty = tx / tl, ty / tl
            nx, ny = ty, -tx
        outer.append(App.Vector(px + ht * nx, py + ht * ny, z_mid - height * 0.5))
        inner.append(App.Vector(px - ht * nx, py - ht * ny, z_mid - height * 0.5))
    w_out = Part.Wire(Part.makePolygon(outer + [outer[0]]))
    w_in  = Part.Wire(Part.makePolygon(inner + [inner[0]]))
    f_out = Part.Face(w_out)
    f_in  = Part.Face(w_in)
    band = f_in.cut(f_out) if f_in.Area > f_out.Area else f_out.cut(f_in)
    return clean(band.extrude(App.Vector(0, 0, height)))


def make_pulley_and_idler_refs(y_yc: float) -> Tuple[Part.Shape, Part.Shape, Part.Shape]:
    """Return (static_bearing_rings, moving_bearing_rings, all_pins_and_pulleys_display) for exact visual & clearance validation."""
    static_rings: List[Part.Shape] = []
    moving_rings: List[Part.Shape] = []
    all_disp: List[Part.Shape] = []

    def add_motor_pulley(cx: float, cy: float, z_belt: float):
        fl_b = cyl_z(cx, cy, 8.0, z_belt - 4.5, z_belt - 3.3)
        toothed = cyl_z(cx, cy, 6.2, z_belt - 3.3, z_belt + 3.3)
        fl_t = cyl_z(cx, cy, 8.0, z_belt + 3.3, z_belt + 4.5)
        stk = clean(fl_b.fuse(toothed).fuse(fl_t))
        static_rings.append(stk)
        all_disp.append(stk)

    def add_idler(cx: float, cy: float, z_belt: float, moving: bool, pin_z0: float, pin_z1: float):
        # F695/20T idler stack: bearing OD=13.0mm (R=6.5), top/bot flange OD=14.6mm (R=7.3), 8.2mm stack height
        ring = clean(
            cyl_z(cx, cy, 7.3, z_belt - 4.1, z_belt - 3.2)
            .fuse(cyl_z(cx, cy, 6.4, z_belt - 3.2, z_belt + 3.2))
            .fuse(cyl_z(cx, cy, 7.3, z_belt + 3.2, z_belt + 4.1))
            .cut(cyl_z(cx, cy, 2.55, z_belt - 4.5, z_belt + 4.5))
        )
        pin = cyl_z(cx, cy, 2.45, pin_z0, pin_z1)
        if moving:
            moving_rings.append(ring)
        else:
            static_rings.append(ring)
        all_disp.extend([ring, pin])

    # 1. Motors: A (+X_MOTOR, 150 @ Z_BELT_A=374), B (-X_MOTOR, 150 @ Z_BELT_B=364)
    add_motor_pulley(+X_MOTOR, Y_MOTOR, Z_BELT_A)
    add_motor_pulley(-X_MOTOR, Y_MOTOR, Z_BELT_B)

    # 2. Rear A/B Drive Idler 1 (+-X_IDLER, 135.5) & Idler 2 (+-X_IDLER2, 166.5) dual Z stacks (30mm steel dowel pins: 338.03..368.03)
    for sx in (+1.0, -1.0):
        for zb in (Z_BELT_B, Z_BELT_A):
            add_idler(sx * X_IDLER,  135.50, zb, False, Z_DRIVE_BOT + 1.80, Z_DRIVE_BOT + 31.80)
            add_idler(sx * X_IDLER2, 166.50, zb, False, Z_DRIVE_BOT + 1.80, Z_DRIVE_BOT + 31.80)

    # 3. Front Trident Idlers: R (+X_IDLER, Y_FRONT_IDLER @ Z_BELT_A=357.23), L (-X_IDLER, Y_FRONT_IDLER @ Z_BELT_B=347.23)
    add_idler(+X_IDLER, Y_FRONT_IDLER, Z_BELT_A, False, Z_BELT_A - 12.0, Z_BELT_A + 12.0)
    add_idler(-X_IDLER, Y_FRONT_IDLER, Z_BELT_B, False, Z_BELT_B - 12.0, Z_BELT_B + 12.0)

    # 4. Moving XY_Joint Idlers (aligned with X_IDLER=164.50, X_XY_PIN2=151.26; 25mm dowel pins)
    add_idler(+X_IDLER,   y_yc - 0.50,  Z_BELT_B, True, 334.93 + DZ_RAISE, 359.93 + DZ_RAISE)
    add_idler(+X_XY_PIN2, y_yc - 13.74, Z_BELT_A, True, 341.53 + DZ_RAISE, 366.53 + DZ_RAISE)
    add_idler(-X_IDLER,   y_yc - 0.50,  Z_BELT_A, True, 341.53 + DZ_RAISE, 366.53 + DZ_RAISE)
    add_idler(-X_XY_PIN2, y_yc - 13.74, Z_BELT_B, True, 334.93 + DZ_RAISE, 359.93 + DZ_RAISE)

    return Part.makeCompound(static_rings), Part.makeCompound(moving_rings), Part.makeCompound(all_disp)


ALL_GROUPS = ("spacers", "drives", "front_idlers", "xy", "carriage")


def _parse_build_args() -> Tuple[set, bool, bool]:
    """Parse --part <comma-list>, --fast, and --no-check CLI flags cleanly inside FreeCAD's python."""
    parser = argparse.ArgumentParser(description="Build AD5M Voron Trident Gantry R1 CAD parts.")
    parser.add_argument(
        "--part",
        default="all",
        help="Comma-separated part groups to build: all, spacers, drives, front_idlers, xy, carriage (default: all).",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Skip AD5M STEP loading and 82-check validation (enabled automatically when --part is a subset).",
    )
    parser.add_argument(
        "--no-check",
        action="store_true",
        help="Skip the fast BVH/MANIFOLD clearance check during --fast / --part builds.",
    )
    args, _ = parser.parse_known_args()
    raw = [tok.strip().lower() for tok in args.part.split(",") if tok.strip()]
    if not raw or "all" in raw:
        groups = set(ALL_GROUPS)
    else:
        bad = [tok for tok in raw if tok not in ALL_GROUPS]
        if bad:
            raise ValueError(f"Unknown --part group(s): {bad}. Valid: all, {', '.join(ALL_GROUPS)}")
        groups = set(raw)
    fast = bool(args.fast) or (groups != set(ALL_GROUPS))
    return groups, fast, not bool(args.no_check)


def main() -> None:
    global Z_XY_BOT, Z_DRIVE_BOT, Z_BELT_B, Z_BELT_A, Z_X2020_MIN, Z_X2020_MAX, Z_XRAIL_BASE, Z_YRAIL_BASE
    t0 = time.perf_counter()
    groups, fast, do_fast_check = _parse_build_args()
    Z_YRAIL_BASE = 314.230 + DZ_RAISE
    Z_XY_BOT     = 327.230 + DZ_RAISE
    Z_DRIVE_BOT  = 336.230 + DZ_RAISE
    Z_BELT_B     = 347.230 + DZ_RAISE
    Z_BELT_A     = 357.230 + DZ_RAISE
    Z_X2020_MIN  = 342.230 + DZ_RAISE
    Z_X2020_MAX  = 362.230 + DZ_RAISE
    Z_XRAIL_BASE = 368.230 + DZ_RAISE

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    PRINT_POSE_DIR.mkdir(parents=True, exist_ok=True)
    if not fast:
        for d in (PARTS_DIR, PRINT_POSE_DIR):
            for old in list(d.glob("*.stl")) + list(d.glob("*.step")):
                old.unlink()
        print("Loading AD5M_Frame.STEP and AD5M_Enclosure.STEP...")
        frame = Part.read(str(FRAME_STEP))
        enc   = Part.read(str(ENC_STEP))
    else:
        frame = None
        enc   = None

    part_reports = []
    rebuilt_names: List[str] = []
    brep_parts: Dict[str, Tuple[Part.Shape, Tuple[Tuple[float, float, float], float]]] = {}
    if "spacers" in groups:
        # 1. Build & Export Native BREP Parts (Right 16.5mm + Left 6.5mm Y-Rail Spacers, 3x 4-hole blocks each)
        print("Building native BREP Right (16.5mm) + Left (6.5mm) Y-rail spacers (3x 4-hole)...")
        sp_all = build_yrail_spacers_split()
        brep_parts = {name: (sh, ((1, 0, 0), 180.0)) for name, sh in sp_all.items()}
        for name, (sh, pp_rot) in brep_parts.items():
            rep = export_brep_part(name, sh, pp_rot)
            part_reports.append(rep)
            rebuilt_names.append(name)
            print(f"  {name:26s}: solids={rep['solids']} valid={rep['valid']} vol={rep['volume_mm3']:8.1f}mm3")
            if rep["solids"] != 1 or not rep["valid"]:
                raise RuntimeError(f"Invalid BREP {name}: {rep}")

    # 2. Generate Cutter/Plug Tools & Run Blender MANIFOLD Remixes on Official Trident STLs
    print(f"Running Blender 5.2 MANIFOLD Booleans (groups={sorted(groups)}, fast={fast})...")
    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        tools: Dict[str, Path] = {}
        if "xy" in groups:
            tools.update(make_xy_joint_tools(tmp_dir, Y_YC_NOM))
        if "drives" in groups:
            tools.update(make_drive_tools(tmp_dir))
        if "front_idlers" in groups:
            tools.update(make_front_idler_tools(tmp_dir))

        dx_fi_r = X_IDLER - (-176.000)      # +340.500 (mx=True puts tabs inboard X=[135.5..156.5], Belt A upper)
        dx_fi_l = -X_IDLER - (+176.000)     # -340.500 (mx=True puts tabs inboard X=[-156.5..-135.5], Belt B lower)
        dy_fi   = Y_FRONT_IDLER - (-170.250)
        straight_parts = []
        if "drives" in groups:
            straight_parts.extend([
                {"name": "VT_A_Stepper_Lower",  "rel": "ba_drive_units/a_stepper_lower.stl",       "rx": 0,   "rz": 180, "mx": False, "t": [237.0 + DX_XY_OUT, 257.0, Z_DRIVE_BOT],             "pp_rot": [0, 0, 0],   "ops": [("DIFFERENCE", str(tools["R_drvcut"])), ("UNION", str(tools["R_drvinbextlo"])), ("DIFFERENCE", str(tools["R_drvinbcut"]))]},
                {"name": "VT_A_Stepper_Upper",  "rel": "ba_drive_units/a_stepper_upper.stl",       "rx": 180, "rz": 180, "mx": False, "t": [198.426 + DX_XY_OUT, 79.92, Z_DRIVE_BOT + 16.0 - 13.303], "pp_rot": [180, 0, 0], "ops": [("DIFFERENCE", str(tools["R_drvcut"])), ("DIFFERENCE", str(tools["R_drvinbcut"])), ("UNION", str(tools["R_drvriser"])), ("DIFFERENCE", str(tools["R_drvuppin"]))]},
                {"name": "VT_B_Stepper_Lower",  "rel": "ba_drive_units/b_stepper_lower.stl",       "rx": 0,   "rz": 0,   "mx": False, "t": [-198.426 - DX_XY_OUT, 79.92, Z_DRIVE_BOT + 29.310],  "pp_rot": [0, 0, 0],   "ops": [("DIFFERENCE", str(tools["L_drvcut"])), ("UNION", str(tools["L_drvinbextlo"])), ("DIFFERENCE", str(tools["L_drvinbcut"]))]},
                {"name": "VT_B_Stepper_Upper",  "rel": "ba_drive_units/b_stepper_upper.stl",       "rx": 180, "rz": 0,   "mx": False, "t": [-238.5 - DX_XY_OUT, 262.0, Z_DRIVE_BOT + 32.008],     "pp_rot": [180, 0, 0], "ops": [("DIFFERENCE", str(tools["L_drvcut"])), ("DIFFERENCE", str(tools["L_drvinbcut"])), ("UNION", str(tools["L_drvriser"])), ("DIFFERENCE", str(tools["L_drvuppin"]))]},
                {"name": "VT_Cover_Bearing_R",  "rel": "ba_drive_units/[a]_cover_bearing_x2.stl",  "rx": 0,   "rz": 0,   "mx": False, "t": [X_MOTOR - 126.5, 150.0 - 116.5, Z_DRIVE_BOT + 32.006], "pp_rot": [0, 0, 0]},
                {"name": "VT_Cover_Bearing_L",  "rel": "ba_drive_units/[a]_cover_bearing_x2.stl",  "rx": 0,   "rz": 0,   "mx": False, "t": [-X_MOTOR - 126.5, 150.0 - 116.5, Z_DRIVE_BOT + 32.012], "pp_rot": [0, 0, 0]},
            ])
        if "front_idlers" in groups:
            straight_parts.extend([
                {"name": "VT_Front_Idler_R_Housing",   "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_A_Housing.stl"),   "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_r, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("DIFFERENCE", str(tools["R_fiflangecut"])), ("UNION", str(tools["R_fisidefill"])), ("DIFFERENCE", str(tools["R_fireartrim"]))]},
                {"name": "VT_Front_Idler_R_Front",     "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_A_Front.stl"),     "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_r, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("UNION", str(tools["R_fifrontplug"])), ("DIFFERENCE", str(tools["R_fifrontcut"]))]},
                {"name": "VT_Front_Idler_R_Carrier_A", "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_A_Carrier_A.stl"), "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_r, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0]},
                {"name": "VT_Front_Idler_R_Carrier_B", "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_A_Carrier_B.stl"), "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_r, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("UNION", str(tools["R_ficarbplug"])), ("DIFFERENCE", str(tools["R_ficarbcut"]))]},
                {"name": "VT_Front_Idler_L_Housing",   "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_B_Housing.stl"),   "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_l, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("DIFFERENCE", str(tools["L_fiflangecut"])), ("UNION", str(tools["L_fisidefill"])), ("DIFFERENCE", str(tools["L_fireartrim"]))]},
                {"name": "VT_Front_Idler_L_Front",     "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_B_Front.stl"),     "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_l, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("UNION", str(tools["L_fifrontplug"])), ("DIFFERENCE", str(tools["L_fifrontcut"]))]},
                {"name": "VT_Front_Idler_L_Carrier_A", "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_B_Carrier_A.stl"), "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_l, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0]},
                {"name": "VT_Front_Idler_L_Carrier_B", "abs_path": str(STOCK_MESH_DIR / "Stock_Front_Idler_B_Carrier_B.stl"), "rx": 0, "ry": 0, "rz": 0, "mx": True, "t": [dx_fi_l, dy_fi, DZ_STOCK], "pp_rot": [90, 0, 0], "ops": [("UNION", str(tools["L_ficarbplug"])), ("DIFFERENCE", str(tools["L_ficarbcut"]))]},
            ])
        if "carriage" in groups:
            straight_parts.extend([
                {"name": "VT_X_Carriage_Left",          "rel": "X_Axis/X_Carriage/x_carriage_frame_left.stl",  "rx": 270, "ry": 0,   "rz": 270, "t": [-21.6002, 117.5800, 455.6013 + DZ_RAISE], "pp_rot": [0, 90, 0]},
                {"name": "VT_X_Carriage_Right",         "rel": "X_Axis/X_Carriage/x_carriage_frame_right.stl", "rx": 270, "ry": 180, "rz": 90,  "t": [21.5999, 117.5800, 235.6013 + DZ_RAISE],  "pp_rot": [0, -90, 0]},
                {"name": "VT_X_Carriage_Probe_Bracket", "abs_path": str(STOCK_MESH_DIR / "Stock_X_Carriage_Probe_Bracket.stl"), "rx": 0, "ry": 0, "rz": 0, "t": [0.0, 0.0, DZ_STOCK], "pp_rot": [0, 0, 0]},
            ])

        xy_parts = []
        if "xy" in groups:
            xy_parts = [
                {
                    "name": "VT_XY_Joint_R_Lower", "rel": "X_Axis/XY_Joints/xy_right_lower.stl",
                    "rx": 0, "rz": 180, "mx": False, "my": False, "t": [293.0 + DX_XY_OUT, Y_YC_NOM + 151.58, Z_XY_BOT],
                    "pp_rot": [0, 0, 0],
                    "ops": [("DIFFERENCE", str(tools["R_tabcut"])), ("UNION", str(tools["R_xylowplug"])), ("DIFFERENCE", str(tools["R_xrailslot"])), ("DIFFERENCE", str(tools["R_xrailloclr"])), ("UNION", str(tools["R_xylowfill"])), ("DIFFERENCE", str(tools["R_xyrearcut"])), ("UNION", str(tools["R_xylowfoot"])), ("DIFFERENCE", str(tools["R_xylowbolts"]))],
                },
                {
                    "name": "VT_XY_Joint_R_Upper", "rel": "X_Axis/XY_Joints/xy_right_upper.stl",
                    "rx": 180, "rz": 180, "mx": False, "my": False, "t": [171.0 + DX_XY_OUT, Y_YC_NOM - 20.0, Z_XY_BOT],
                    "pp_rot": [180, 0, 0],
                    "ops": [("UNION", str(tools["R_xrailback"])), ("UNION", str(tools["R_xyupplug"])), ("DIFFERENCE", str(tools["R_xrailslot"])), ("DIFFERENCE", str(tools["R_xyrearcut"])), ("UNION", str(tools["R_xyuprearext"])), ("DIFFERENCE", str(tools["R_xrailm3cut"])), ("DIFFERENCE", str(tools["R_xyupbolts"]))],
                },
                {
                    "name": "VT_XY_Joint_L_Lower", "rel": "X_Axis/XY_Joints/xy_left_lower.stl",
                    "rx": 0, "rz": 0, "mx": False, "my": False, "t": [-171.0 - DX_XY_OUT, Y_YC_NOM - 20.0, Z_XY_BOT],
                    "pp_rot": [0, 0, 0],
                    "ops": [("DIFFERENCE", str(tools["L_tabcut"])), ("UNION", str(tools["L_xylowplug"])), ("DIFFERENCE", str(tools["L_xrailslot"])), ("DIFFERENCE", str(tools["L_xrailloclr"])), ("UNION", str(tools["L_xylowfill"])), ("DIFFERENCE", str(tools["L_xyrearcut"])), ("UNION", str(tools["L_xylowfoot"])), ("DIFFERENCE", str(tools["L_xylowbolts"]))],
                },
                {
                    "name": "VT_XY_Joint_L_Upper", "rel": "X_Axis/XY_Joints/xy_left_upper.stl",
                    "rx": 180, "rz": 0, "mx": False, "my": False, "t": [-272.90 - DX_XY_OUT, Y_YC_NOM + 151.58, Z_XY_BOT + 41.0],
                    "pp_rot": [180, 0, 0],
                    "ops": [("UNION", str(tools["L_xrailback"])), ("UNION", str(tools["L_xyupplug"])), ("DIFFERENCE", str(tools["L_xrailslot"])), ("DIFFERENCE", str(tools["L_xyrearcut"])), ("UNION", str(tools["L_xyuprearext"])), ("DIFFERENCE", str(tools["L_xrailm3cut"])), ("DIFFERENCE", str(tools["L_xyupbolts"]))],
                },
            ]

        stl_stats = []
        if straight_parts or xy_parts:
            stl_stats = run_blender_remixes(tmp_dir, {
                "vt_dir": str(VT_GANTRY),
                "parts_dir": str(PARTS_DIR),
                "pp_dir": str(PRINT_POSE_DIR),
                "stats_path": str(tmp_dir / "blender_stats.json"),
                "straight_parts": straight_parts,
                "xy_parts": xy_parts,
            })
            rebuilt_names.extend(it["name"] for it in straight_parts + xy_parts)

        # Sanitize multi-component slivers & verify rebuilt (or all 24/24) PrintPose STLs
        san_py = tmp_dir / "sanitize_stls.py"
        san_py.write_text(r'''
import sys, trimesh
from collections import deque
from pathlib import Path

def get_comps(m):
    n = len(m.faces)
    adj = [[] for _ in range(n)]
    for a, b in m.face_adjacency:
        adj[a].append(b); adj[b].append(a)
    seen = [False]*n; comps = []
    for i in range(n):
        if not seen[i]:
            q = deque([i]); seen[i] = True; c = []
            while q:
                u = q.popleft(); c.append(u)
                for v in adj[u]:
                    if not seen[v]: seen[v] = True; q.append(v)
            comps.append(c)
    return comps

pdir = Path(sys.argv[1]); ppdir = Path(sys.argv[2]); only = sorted(set(sys.argv[3:]))
if only:
    stl_targets = [pdir / f"{n}.stl" for n in only] + [ppdir / f"{n}_PrintPose.stl" for n in only]
    pp_files = [ppdir / f"{n}_PrintPose.stl" for n in only]
else:
    stl_targets = sorted(pdir.glob("VT_*.stl")) + sorted(ppdir.glob("VT_*.stl"))
    pp_files = sorted(ppdir.glob("*_PrintPose.stl"))

for f in stl_targets:
    m = trimesh.load(f)
    cs = get_comps(m)
    if len(cs) > 1:
        cs.sort(key=len, reverse=True)
        sub = m.submesh([cs[0]], append=True)
        sub.export(f)

bad = []
for f in pp_files:
    m = trimesh.load(f)
    cs = get_comps(m)
    b = m.bounds; dx, dy = b[1][0]-b[0][0], b[1][1]-b[0][1]; z0 = b[0][2]
    if not (m.is_watertight and m.is_winding_consistent and len(cs) == 1 and abs(z0) < 0.02 and max(dx, dy) <= 195.0):
        bad.append((f.name, m.is_watertight, m.is_winding_consistent, len(cs), float(z0), float(max(dx, dy))))
if bad:
    raise RuntimeError(f"STL validation failed: {bad}")
print(f"SANITIZE_OK: {len(pp_files)}/{len(pp_files)} PrintPose STLs watertight, 1-body, Z=0, bed-fit OK")
''', encoding="utf-8")
        san_cmd = [r"C:\Python314\python.exe", str(san_py), str(PARTS_DIR), str(PRINT_POSE_DIR)] + (rebuilt_names if fast else [])
        sproc = subprocess.run(san_cmd, capture_output=True, text=True)
        if sproc.returncode != 0 or "SANITIZE_OK" not in sproc.stdout:
            raise RuntimeError(f"STL sanitize failed:\nSTDOUT:\n{sproc.stdout}\nSTDERR:\n{sproc.stderr}")
        print(sproc.stdout.strip(), flush=True)
        # Mark all Blender stats valid after sanitize pass
        for st in stl_stats:
            st["valid"] = True
        part_reports.extend(stl_stats)
        if fast:
            if do_fast_check and rebuilt_names:
                fast_cfg = {
                    "parts_dir": str(PARTS_DIR),
                    "rebuilt_names": rebuilt_names,
                    "groups": sorted(groups),
                }
                (tmp_dir / "fast_check_cfg.json").write_text(json.dumps(fast_cfg), encoding="utf-8")
                fast_chk_py = tmp_dir / "fast_check.py"
                fast_chk_py.write_text(r'''
import json
from collections import deque
from pathlib import Path
import bmesh, bpy
from mathutils.bvhtree import BVHTree

cfg = json.loads(Path(r"''' + str(tmp_dir / "fast_check_cfg.json") + r'''").read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
pdir = Path(cfg["parts_dir"])

def load_entry(name, drop_open_shells=False):
    p = pdir / f"{name}.stl"
    if not p.exists():
        return None
    bpy.ops.wm.stl_import(filepath=str(p))
    o = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    n = len(bm.faces)
    adj = [[] for _ in range(n)]
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces[0].index, e.link_faces[1].index
            adj[a].append(b); adj[b].append(a)
    seen = [False] * n
    islands = 0
    bad_faces = []
    for i in range(n):
        if not seen[i]:
            islands += 1
            comp = []
            q = deque([i]); seen[i] = True
            while q:
                u = q.popleft()
                comp.append(bm.faces[u])
                for v in adj[u]:
                    if not seen[v]: seen[v] = True; q.append(v)
            if drop_open_shells and any(not e.is_manifold for f in comp for e in f.edges):
                bad_faces.extend(comp)
    if drop_open_shells and bad_faces:
        bmesh.ops.delete(bm, geom=bad_faces, context='FACES')
        bm.normal_update()
        bm.to_mesh(o.data)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return {"obj": o, "bvh": bvh, "nm": nm, "islands": islands}

def ov_vol(a, b):
    pairs = a["bvh"].overlap(b["bvh"])
    if not pairs:
        return 0, 0.0
    tmp = a["obj"].copy()
    tmp.data = a["obj"].data.copy()
    bpy.context.collection.objects.link(tmp)
    mod = tmp.modifiers.new("Bool", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "MANIFOLD"
    mod.object = b["obj"]
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(tmp.data)
    vol = abs(bm.calc_volume()) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.objects.remove(tmp, do_unlink=True)
    return len(pairs), round(vol, 4)

entries = {}
bad_mesh = []
for n in cfg["rebuilt_names"]:
    ent = load_entry(n)
    if ent is None:
        raise RuntimeError(f"Missing rebuilt STL: {n}.stl")
    entries[n] = ent
    if ent["nm"] != 0 or ent["islands"] != 1:
        bad_mesh.append((n, ent["nm"], ent["islands"]))
if bad_mesh:
    raise RuntimeError(f"Fast check mesh topology failure (name, nm, islands): {bad_mesh}")

ref_names = [r for r in ("Ref_AD5M_Frame", "Ref_Belt_A", "Ref_Belt_B") if (pdir / f"{r}.stl").exists()]
for r in ref_names:
    entries[r] = load_entry(r, drop_open_shells=(r == "Ref_AD5M_Frame"))

frame_bvh_pairs = 0
max_ov = 0.0
bad_hits = []
seams = []

for n in cfg["rebuilt_names"]:
    for r in ref_names:
        pairs, vol = ov_vol(entries[n], entries[r])
        if r == "Ref_AD5M_Frame":
            frame_bvh_pairs += pairs
        max_ov = max(max_ov, vol)
        if vol > 0.005:
            bad_hits.append((n, r, pairs, vol))

if "front_idlers" in cfg["groups"]:
    for s in ("R", "L"):
        h = f"VT_Front_Idler_{s}_Housing"
        for m, thr in ((f"VT_Front_Idler_{s}_Carrier_A", 0.005), (f"VT_Front_Idler_{s}_Carrier_B", 0.005), (f"VT_Front_Idler_{s}_Front", 0.02)):
            if h in entries and m in entries:
                pairs, vol = ov_vol(entries[h], entries[m])
                max_ov = max(max_ov, vol)
                if vol > thr:
                    bad_hits.append((h, m, pairs, vol))
                elif vol > 0.0:
                    seams.append(f"{h}_vs_{m}={vol:.4f}mm3")

if bad_hits:
    raise RuntimeError(f"Fast check interference failure: {bad_hits}")
seam_str = f" seams={seams}" if seams else ""
print(f"FAST_CHECK_OK: parts={len(cfg['rebuilt_names'])} nm=0 islands=1 frame_bvh_pairs={frame_bvh_pairs} max_ov={max_ov:.4f}mm3{seam_str}")
''', encoding="utf-8")
                fproc = subprocess.run([str(BLENDER_EXE), "--background", "--python", str(fast_chk_py)], capture_output=True, text=True)
                if fproc.returncode != 0 or "FAST_CHECK_OK" not in fproc.stdout:
                    raise RuntimeError(f"Fast check failed:\nSTDOUT:\n{fproc.stdout}\nSTDERR:\n{fproc.stderr}")
                for line in fproc.stdout.splitlines():
                    if "FAST_CHECK_OK:" in line:
                        print(line.strip(), flush=True)
            print(f"FAST_BUILD_OK: groups={sorted(groups)} parts={len(rebuilt_names)} elapsed={time.perf_counter() - t0:.2f}s", flush=True)
            return

        # 3. Export Hardware, 3x 300mm MGN12H Rails/Blocks (No 2020 X-Beam), StealthBurner Toolhead & Belts
        zc_x = 0.5 * (Z_X2020_MIN + Z_X2020_MAX)
        y_rail_r = box(X_YRAIL - 6.0, X_YRAIL + 6.0, Y_YRAIL_MIN, Y_YRAIL_MAX, Z_YRAIL_BASE, Z_YRAIL_BASE + 8.0)
        y_rail_l = box(-X_YRAIL - 6.0, -X_YRAIL + 6.0, Y_YRAIL_MIN, Y_YRAIL_MAX, Z_YRAIL_BASE, Z_YRAIL_BASE + 8.0)
        y_blk_r  = make_mgn12h_block_horiz(+X_YRAIL, Y_YC_NOM + DY_YBLK, Z_YRAIL_BASE, along_x=False)
        y_blk_l  = make_mgn12h_block_horiz(-X_YRAIL, Y_YC_NOM + DY_YBLK, Z_YRAIL_BASE, along_x=False)
        x_rail   = make_mgn12_rail_x(-150.00, +150.00, Y_YC_NOM + 6.0, zc_x)
        x_blk    = make_mgn12h_block_front(X_C_NOM, Y_YC_NOM + 6.0, zc_x)
        mot_r    = make_nema17_ref(+X_MOTOR, Y_MOTOR, Z_DRIVE_BOT)
        mot_l    = make_nema17_ref(-X_MOTOR, Y_MOTOR, Z_DRIVE_BOT)

        static_rings, moving_rings, pulleys_disp = make_pulley_and_idler_refs(Y_YC_NOM)
        poly_a, len_a_nom = belt_loop_waypoints(X_C_NOM, Y_YC_NOM, +1)
        poly_b, len_b_nom = belt_loop_waypoints(X_C_NOM, Y_YC_NOM, -1)
        belt_a = make_belt_shape(poly_a, Z_BELT_A)
        belt_b = make_belt_shape(poly_b, Z_BELT_B)

        th_stl = PARTS_DIR / "Ref_Toolhead_StealthBurner.stl"
        th_mesh = Mesh.Mesh(str(STOCK_MESH_DIR / "Stock_Toolhead.stl"))
        th_mesh.translate(0.0, 0.0, DZ_STOCK)
        th_mesh.write(str(th_stl))
        z_nozzle_mm = round(th_mesh.BoundBox.ZMin, 2)
        toolhead_env = make_toolhead_envelope(th_stl)

        ref_groups = {
            "Ref_Rails_Blocks":     Part.makeCompound([y_rail_r, y_rail_l, y_blk_r, y_blk_l, x_rail, x_blk]),
            "Ref_Motors_48mm":      Part.makeCompound([mot_r, mot_l]),
            "Ref_Pulleys_Bearings": pulleys_disp,
            "Ref_Belt_A":           belt_a,
            "Ref_Belt_B":           belt_b,
            "Ref_AD5M_Frame":       frame,
        }
        for rname, rshp in ref_groups.items():
            MeshPart.meshFromShape(Shape=rshp, LinearDeflection=0.12, AngularDeflection=0.22, Relative=False).write(
                str(PARTS_DIR / f"{rname}.stl")
            )
        hw_refs = Part.makeCompound([ref_groups["Ref_Rails_Blocks"], ref_groups["Ref_Motors_48mm"], pulleys_disp, belt_a, belt_b])
        hw_refs.exportStep(str(OUT_DIR / "Gantry_Hardware_Refs.step"))
        asm = Part.makeCompound([sh for sh, _ in brep_parts.values()] + [hw_refs])
        asm.exportStep(str(OUT_DIR / "AD5M_VoronTrident_Gantry_R1_BREP_Subassembly.step"))

        # 4A. Fast FreeCAD Native BREP Checks (~5s, per-solid BoundBox gated)
        print("Running Kernel A: FreeCAD BREP clearance, split & BFI stroke checks...", flush=True)
        interferences: Dict[str, float] = {}
        def ov_brep(a: Part.Shape, b: Part.Shape) -> float:
            if not a.BoundBox.intersect(b.BoundBox):
                return 0.0
            return round(a.common(b).Volume, 4)

        def ov_list(a: Part.Shape, solids: List[Part.Shape]) -> float:
            tot = 0.0
            abb = a.BoundBox
            for s in solids:
                if abb.intersect(s.BoundBox):
                    v = a.common(s).Volume
                    if v > 1e-5:
                        tot += v
            return round(tot, 4)

        rails_static_list = [y_rail_r, y_rail_l, mot_r, mot_l]
        brep_shapes = {k: v[0] for k, v in brep_parts.items()}
        for name, shp in brep_shapes.items():
            interferences[f"{name}_vs_frame"] = ov_list(shp, frame.Solids)
            interferences[f"{name}_vs_enc"]   = ov_list(shp, enc.Solids)
            interferences[f"{name}_vs_rails_motors"] = ov_list(shp, rails_static_list)

        interferences["Right_Spacer_Front_vs_Mid"]  = ov_brep(brep_shapes["VT_Right_YRail_Spacer_Front"], brep_shapes["VT_Right_YRail_Spacer_Mid"])
        interferences["Right_Spacer_Mid_vs_Rear"]   = ov_brep(brep_shapes["VT_Right_YRail_Spacer_Mid"], brep_shapes["VT_Right_YRail_Spacer_Rear"])
        interferences["Right_Spacer_Front_vs_Rear"] = ov_brep(brep_shapes["VT_Right_YRail_Spacer_Front"], brep_shapes["VT_Right_YRail_Spacer_Rear"])
        interferences["Left_Spacer_Front_vs_Mid"]   = ov_brep(brep_shapes["VT_Left_YRail_Spacer_Front"], brep_shapes["VT_Left_YRail_Spacer_Mid"])
        interferences["Left_Spacer_Mid_vs_Rear"]    = ov_brep(brep_shapes["VT_Left_YRail_Spacer_Mid"], brep_shapes["VT_Left_YRail_Spacer_Rear"])
        interferences["Left_Spacer_Front_vs_Rear"]  = ov_brep(brep_shapes["VT_Left_YRail_Spacer_Front"], brep_shapes["VT_Left_YRail_Spacer_Rear"])
        interferences["Motor_R_vs_Y_Rail_R"]        = ov_brep(mot_r, y_rail_r)
        interferences["Motor_L_vs_Y_Rail_L"]        = ov_brep(mot_l, y_rail_l)
        interferences["MGN12_X_Rail_vs_frame"]      = ov_list(x_rail, frame.Solids)
        interferences["MGN12_X_Rail_vs_enc"]        = ov_list(x_rail, enc.Solids)
        interferences["X_Rail_vs_X_Block"]          = ov_brep(x_rail, x_blk)

        # 4B. Fast Blender MANIFOLD Single-Solid Collision, Belt/Pulley Clearance & 9-Pose Full-Toolhead Simulation
        print("Running Kernel B: Blender MANIFOLD collision, belt/pulley & 9-pose (3x3) full-toolhead simulation...", flush=True)
        frame_names: List[str] = []
        for idx, fs in enumerate(frame.Solids):
            if fs.BoundBox.ZMax > 290.0:
                fn = f"frame_s_{idx}"
                MeshPart.meshFromShape(Shape=fs, LinearDeflection=0.15, AngularDeflection=0.25, Relative=False).write(str(tmp_dir / f"{fn}.stl"))
                frame_names.append(fn)
        enc_names: List[str] = []
        for idx, es in enumerate(enc.Solids):
            # Exclude removable stock AD5M PTFE/drag-chain link solids (enc_s_54..73, Z=413..436mm) removed for umbilical routing
            if es.BoundBox.ZMax > 290.0 and idx not in range(54, 74):
                en = f"enc_s_{idx}"
                MeshPart.meshFromShape(Shape=es, LinearDeflection=0.15, AngularDeflection=0.25, Relative=False).write(str(tmp_dir / f"{en}.stl"))
                enc_names.append(en)
        single_refs = [
            ("y_rail_r", y_rail_r), ("y_rail_l", y_rail_l), ("mot_r", mot_r), ("mot_l", mot_l),
            ("y_blk_r", y_blk_r), ("y_blk_l", y_blk_l),
            ("x_rail", x_rail), ("x_blk", x_blk), ("toolhead_env", toolhead_env),
            ("belt_a", belt_a), ("belt_b", belt_b),
            ("static_rings", static_rings), ("moving_rings", moving_rings),
        ]
        for rname, rsh in single_refs:
            MeshPart.meshFromShape(Shape=rsh, LinearDeflection=0.12, AngularDeflection=0.20, Relative=False).write(str(tmp_dir / f"{rname}.stl"))

        x_min_t, x_max_t = -94.0, +94.0
        y_min_t, y_max_t = -72.0, +101.0
        poses_9 = []
        belt_len_stats = {"nominal": {"belt_a_mm": len_a_nom, "belt_b_mm": len_b_nom}, "max_delta_a_mm": 0.0, "max_delta_b_mm": 0.0, "poses": {}}
        for yn_lbl, yv in [("Front", y_min_t), ("MidY", 15.0), ("Rear", y_max_t)]:
            for xn_lbl, xv in [("Left", x_min_t), ("MidX", 0.0), ("Right", x_max_t)]:
                pname = f"{yn_lbl}{xn_lbl}"
                poses_9.append([pname, xv, yv])
                _, la = belt_loop_waypoints(xv, yv, +1)
                _, lb = belt_loop_waypoints(xv, yv, -1)
                da = round(abs(la - len_a_nom), 4); db = round(abs(lb - len_b_nom), 4)
                belt_len_stats["max_delta_a_mm"] = max(belt_len_stats["max_delta_a_mm"], da)
                belt_len_stats["max_delta_b_mm"] = max(belt_len_stats["max_delta_b_mm"], db)
                belt_len_stats["poses"][pname] = {"x": xv, "y": yv, "len_a_mm": la, "len_b_mm": lb, "delta_a": da, "delta_b": db}

        check_cfg = {
            "parts_dir": str(PARTS_DIR),
            "tmp_dir": str(tmp_dir),
            "out_json": str(tmp_dir / "blender_ov.json"),
            "brep_names": list(brep_parts.keys()),
            "drive_names": ["VT_A_Stepper_Lower", "VT_A_Stepper_Upper", "VT_B_Stepper_Lower", "VT_B_Stepper_Upper",
                            "VT_Cover_Bearing_R", "VT_Cover_Bearing_L"],
            "front_idler_names": [
                "VT_Front_Idler_R_Housing", "VT_Front_Idler_R_Front", "VT_Front_Idler_R_Carrier_A", "VT_Front_Idler_R_Carrier_B",
                "VT_Front_Idler_L_Housing", "VT_Front_Idler_L_Front", "VT_Front_Idler_L_Carrier_A", "VT_Front_Idler_L_Carrier_B",
            ],
            "xy_names": ["VT_XY_Joint_R_Lower", "VT_XY_Joint_R_Upper", "VT_XY_Joint_L_Lower", "VT_XY_Joint_L_Upper"],
            "xc_names": ["VT_X_Carriage_Left", "VT_X_Carriage_Right", "VT_X_Carriage_Probe_Bracket"],
            "frame_names": frame_names,
            "enc_names": enc_names,
            "rails_static_names": ["y_rail_r", "y_rail_l", "mot_r", "mot_l"],
            "y_yc_nom": Y_YC_NOM,
            "x_c_nom": X_C_NOM,
            "poses": poses_9,
        }
        (tmp_dir / "check_cfg.json").write_text(json.dumps(check_cfg, indent=2), encoding="utf-8")
        chk_py = tmp_dir / "blender_check.py"
        chk_py.write_text(r'''
import json
from pathlib import Path
import bmesh, bpy
from mathutils import Vector

cfg = json.loads(Path(r"''' + str(tmp_dir / "check_cfg.json") + r'''").read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)

def load_obj(path):
    bpy.ops.wm.stl_import(filepath=str(path))
    o = bpy.context.active_object
    xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]; zs = [v.co.z for v in o.data.vertices]
    o["_bb"] = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    return o

def bb_hit(bb1, d1, bb2):
    return (bb1[0]+d1[0] < bb2[1]-1e-4 and bb1[1]+d1[0] > bb2[0]+1e-4 and
            bb1[2]+d1[1] < bb2[3]-1e-4 and bb1[3]+d1[1] > bb2[2]+1e-4 and
            bb1[4]+d1[2] < bb2[5]-1e-4 and bb1[5]+d1[2] > bb2[4]+1e-4)

def ov_obj(a, b, d_a=(0.0, 0.0, 0.0)):
    if not bb_hit(a["_bb"], d_a, b["_bb"]):
        return 0.0
    tmp = a.copy()
    tmp.data = a.data.copy()
    bpy.context.collection.objects.link(tmp)
    if abs(d_a[0]) > 1e-6 or abs(d_a[1]) > 1e-6 or abs(d_a[2]) > 1e-6:
        bm = bmesh.new()
        bm.from_mesh(tmp.data)
        bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(d_a))
        bm.to_mesh(tmp.data)
        bm.free()
    mod = tmp.modifiers.new("Bool", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "MANIFOLD"
    mod.object = b
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(tmp.data)
    vol = abs(bm.calc_volume()) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.objects.remove(tmp, do_unlink=True)
    return round(vol, 4)

def ov_keys(a, keys, d_a=(0.0, 0.0, 0.0)):
    return round(sum(ov_obj(a, objs[k], d_a) for k in keys), 4)

pdir = Path(cfg["parts_dir"]); tdir = Path(cfg["tmp_dir"])
objs = {}
for n in cfg["brep_names"] + cfg["drive_names"] + cfg["front_idler_names"] + cfg["xy_names"] + cfg["xc_names"]:
    objs[n] = load_obj(pdir / f"{n}.stl")
for n in cfg["frame_names"] + cfg["enc_names"] + cfg["rails_static_names"] + [
    "y_blk_r", "y_blk_l", "x_rail", "x_blk", "toolhead_env",
    "belt_a", "belt_b", "static_rings", "moving_rings"
]:
    objs[n] = load_obj(tdir / f"{n}.stl")

res = {}
for n in cfg["drive_names"] + cfg["front_idler_names"]:
    res[f"{n}_vs_frame"] = ov_keys(objs[n], cfg["frame_names"])
    res[f"{n}_vs_enc"]   = ov_keys(objs[n], cfg["enc_names"])
    res[f"{n}_vs_rails_motors"] = ov_keys(objs[n], cfg["rails_static_names"])

res["A_Drive_Lower_vs_Upper"]   = ov_obj(objs["VT_A_Stepper_Lower"], objs["VT_A_Stepper_Upper"])
res["B_Drive_Lower_vs_Upper"]   = ov_obj(objs["VT_B_Stepper_Lower"], objs["VT_B_Stepper_Upper"])
res["A_Drive_Upper_vs_Cover_R"] = ov_obj(objs["VT_A_Stepper_Upper"], objs["VT_Cover_Bearing_R"])
res["B_Drive_Upper_vs_Cover_L"] = ov_obj(objs["VT_B_Stepper_Upper"], objs["VT_Cover_Bearing_L"])
res["XY_R_Lower_vs_Upper"]      = ov_obj(objs["VT_XY_Joint_R_Lower"], objs["VT_XY_Joint_R_Upper"])
res["XY_L_Lower_vs_Upper"]      = ov_obj(objs["VT_XY_Joint_L_Lower"], objs["VT_XY_Joint_L_Upper"])

res["XY_Joints_vs_y_blocks"]    = round(sum(ov_obj(objs[xn], objs[yb]) for xn in cfg["xy_names"] for yb in ("y_blk_r", "y_blk_l")), 4)
res["XY_Joints_vs_x_rail"]      = round(sum(ov_obj(objs[xn], objs["x_rail"]) for xn in cfg["xy_names"]), 4)
res["X_Carriage_vs_x_rail_blk"] = round(sum(ov_obj(objs[xn], objs[xr]) for xn in cfg["xc_names"] for xr in ("x_rail", "x_blk")), 4)
res["X_Carriage_vs_xy_joints"]  = round(sum(ov_obj(objs[xn], objs[xy]) for xn in cfg["xc_names"] for xy in cfg["xy_names"]), 4)

# Belts & Pulley/Idler bearing rings vs printed parts (excluding X_Carriage belt teeth), rails, frame
all_printed_no_xc = cfg["brep_names"] + cfg["drive_names"] + cfg["front_idler_names"] + cfg["xy_names"]
res["Belt_A_vs_all_parts_frame"] = round(
    ov_keys(objs["belt_a"], all_printed_no_xc + cfg["rails_static_names"] + cfg["frame_names"] + ["y_blk_r", "y_blk_l", "x_rail"]), 4
)
res["Belt_B_vs_all_parts_frame"] = round(
    ov_keys(objs["belt_b"], all_printed_no_xc + cfg["rails_static_names"] + cfg["frame_names"] + ["y_blk_r", "y_blk_l", "x_rail"]), 4
)
res["Static_Rings_vs_printed"] = ov_keys(objs["static_rings"], cfg["brep_names"] + cfg["drive_names"] + cfg["front_idler_names"])
res["Moving_Rings_vs_xy_joints"] = ov_keys(objs["moving_rings"], cfg["xy_names"])

# Dense 9-Pose (3x3) Kinematic Motion Simulation with 300mm Bare MGN12 X-rail, X-carriage & StealthBurner Toolhead
static_keys = cfg["brep_names"] + cfg["drive_names"] + cfg["front_idler_names"] + cfg["frame_names"] + cfg["enc_names"] + cfg["rails_static_names"] + ["static_rings"]
mov_gantry = cfg["xy_names"] + ["y_blk_r", "y_blk_l", "moving_rings", "x_rail"]
mov_head   = cfg["xc_names"] + ["x_blk", "toolhead_env"]
for pose_name, xc_test, yyc_test in cfg["poses"]:
    dx = xc_test - cfg["x_c_nom"]
    dy = yyc_test - cfg["y_yc_nom"]
    pose_ov = 0.0
    for mn in mov_gantry:
        for sk in static_keys:
            v = ov_obj(objs[mn], objs[sk], (0.0, dy, 0.0))
            if v > 0.0:
                print(f"    sim_{pose_name} {mn} vs {sk}: {v:.4f} mm3")
                pose_ov = round(pose_ov + v, 4)
    for mn in mov_head:
        for sk in static_keys:
            v = ov_obj(objs[mn], objs[sk], (dx, dy, 0.0))
            if v > 0.0:
                print(f"    sim_{pose_name} {mn} vs {sk}: {v:.4f} mm3")
                pose_ov = round(pose_ov + v, 4)
        for xy in cfg["xy_names"]:
            v = ov_obj(objs[mn], objs[xy], (dx, 0.0, 0.0))
            if v > 0.0:
                print(f"    sim_{pose_name} {mn} vs {xy}: {v:.4f} mm3")
                pose_ov = round(pose_ov + v, 4)
    res[f"sim_{pose_name}_vs_static"] = pose_ov

Path(cfg["out_json"]).write_text(json.dumps(res, indent=2), encoding="utf-8")
print("BLENDER_CHECK_DONE")
''', encoding="utf-8")
        cproc = subprocess.run([str(BLENDER_EXE), "--background", "--python", str(chk_py)], capture_output=True, text=True)
        if cproc.returncode != 0 or "BLENDER_CHECK_DONE" not in cproc.stdout:
            raise RuntimeError(f"Blender check failed:\nSTDOUT:\n{cproc.stdout}\nSTDERR:\n{cproc.stderr}")
        if cproc.stdout.strip():
            for line in cproc.stdout.splitlines():
                if "sim_" in line:
                    print(line, flush=True)
        interferences.update(json.loads((tmp_dir / "blender_ov.json").read_text(encoding="utf-8")))

    max_ov = max(interferences.values()) if interferences else 0.0
    for k, v in interferences.items():
        if v > 0.0:
            print(f"  NON-ZERO INTERFERENCE: {k} = {v:.4f} mm3", flush=True)
    print(f"Max interference across {len(interferences)} checks: {max_ov:.4f} mm3", flush=True)
    print(f"Belt A length={belt_len_stats['nominal']['belt_a_mm']}mm (max_delta={belt_len_stats['max_delta_a_mm']}mm), "
          f"Belt B length={belt_len_stats['nominal']['belt_b_mm']}mm (max_delta={belt_len_stats['max_delta_b_mm']}mm)", flush=True)

    max_stock_bed_z = 310.25
    val = {
        "parts": part_reports,
        "travel_envelope_mm": {
            "x_range": [x_min_t, x_max_t],
            "y_range": [y_min_t, y_max_t],
            "x_span": round(x_max_t - x_min_t, 2),
            "y_span": round(y_max_t - y_min_t, 2),
        },
        "toolhead_z_test": {
            "toolhead_nozzle_z_mm": z_nozzle_mm,
            "max_stock_bed_z_mm": max_stock_bed_z,
            "nozzle_below_max_bed_mm": round(max_stock_bed_z - z_nozzle_mm, 2),
            "nozzle_reach_xy_mm": {
                "x": [x_min_t, x_max_t],
                "y": [round(y_min_t - 35.90, 2), round(y_max_t - 35.90, 2)],
            },
            "bare_carriage_travel_mm": {"x": 220.0, "y": 202.0},
            "note": "Excludes removable stock AD5M drag-chain links (enc_s_54..73, Z=413-436mm); all rigid AD5M frame, enclosure walls, and top acrylic lid (Z_inner=484.4mm) verified clear",
        },
        "belt_kinematics": belt_len_stats,
        "interferences_mm3": interferences,
        "max_interference_mm3": max_ov,
        "all_clear": max_ov == 0.0,
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print("Saved", OUT_DIR / "validation.json", flush=True)


if __name__ == "__main__":
    main()
