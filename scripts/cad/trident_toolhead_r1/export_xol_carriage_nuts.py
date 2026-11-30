"""Convert Xol-Carriage_MGN12H_6mm_basic_belts.step for captive M3 hex nuts + M3x4.6x5.7 inserts.

- 4 structural cowling-to-carriage bores (up_L/R, low_L/R) -> open Ø3.50 mm through-bores + rear captive M3 hex nut pockets (AF=5.85 mm).
- 3 blind accessory bores (probe_L/R, rear_pcb) -> Ø4.00 mm x 6.30 mm deep bores for M3x4.6x5.7 heat-set inserts.
- Built-in breakaway print supports are preserved, positioned flat on Z=0.0 matching the official STL print pose.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path
from typing import Tuple

import FreeCAD as App
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
SRC_STEP = REPO / "reference" / "a4t_xol" / "Xol-Carriage_MGN12H_6mm_basic_belts.step"
OUT_STL = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready" / "Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.stl"
OUT_STEP = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready" / "Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.step"
DESK_STL = Path(r"C:\Users\PK800\Desktop\Xol-Carriage_MGN12H_6mm_basic_belts.stl")


def make_hex_prism(cx: float, cy: float, z0: float, z1: float, af: float = 5.85, rot_deg: float = 30.0) -> Part.Shape:
    """Create a regular hexagonal prism along +Z with across-flats width `af`."""
    r = af / math.sqrt(3.0)
    pts = []
    for k in range(6):
        ang = math.radians(rot_deg + 60.0 * k)
        pts.append(App.Vector(cx + r * math.cos(ang), cy + r * math.sin(ang), z0))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0.0, 0.0, z1 - z0))


def convert_carriage() -> Tuple[Part.Shape, Part.Shape]:
    """Return (converted_main_solid, full_print_compound)."""
    raw = Part.read(str(SRC_STEP))
    solids = sorted(raw.Solids, key=lambda s: s.Volume, reverse=True)
    main = solids[0].copy()
    supports = [s.copy() for s in solids[1:]]

    plug_r = 2.42  # Slightly > 2.35 mm bore radius for clean non-tangent boolean fuse

    # 1. Sleeve & convert the 4 structural cowling mounts -> Ø3.50 mm through + rear M3 hex pockets
    for sx in (-1.0, 1.0):
        # Lower cowling tabs: (-16.25/+16.25, +29.77, Z=1.0..5.4)
        lx, ly = sx * 16.25, 29.77
        main = main.fuse(Part.makeCylinder(plug_r, 4.40, App.Vector(lx, ly, 1.00), App.Vector(0, 0, 1)))
        main = main.cut(Part.makeCylinder(1.75, 6.40, App.Vector(lx, ly, -0.50), App.Vector(0, 0, 1)))
        main = main.cut(make_hex_prism(lx, ly, 2.60, 5.90, af=5.85, rot_deg=30.0))

        # Upper cowling mounts: (-15.50/+15.50, -13.53, Z=3.0..9.4)
        ux, uy = sx * 15.50, -13.53
        main = main.fuse(Part.makeCylinder(plug_r, 6.40, App.Vector(ux, uy, 3.00), App.Vector(0, 0, 1)))
        main = main.cut(Part.makeCylinder(1.75, 10.40, App.Vector(ux, uy, -0.50), App.Vector(0, 0, 1)))
        main = main.cut(make_hex_prism(ux, uy, 6.40, 9.90, af=5.85, rot_deg=30.0))

        # Bottom probe mounts: (-16.24/+16.24, Y=17.7..22.1, Z=13.88) -> Ø4.00 x 6.30 mm deep
        px, pz = sx * 16.24, 13.88
        main = main.fuse(Part.makeCylinder(plug_r, 4.40, App.Vector(px, 17.70, pz), App.Vector(0, 1, 0)))
        main = main.cut(Part.makeCylinder(2.00, 6.80, App.Vector(px, 15.80, pz), App.Vector(0, 1, 0)))

    # 2. Rear top PCB boss: (0.00, -24.35, Z=15.0..20.85, includes 0.4mm chamfer r=2.75) -> Ø4.00 x 6.30 mm deep
    main = main.fuse(Part.makeCylinder(2.80, 5.85, App.Vector(0.0, -24.35, 15.00), App.Vector(0, 0, 1)))
    main = main.cut(Part.makeCylinder(2.00, 6.65, App.Vector(0.0, -24.35, 14.55), App.Vector(0, 0, 1)))

    main = main.removeSplitter()
    if len(main.Solids) != 1 or not main.isValid():
        raise RuntimeError(f"Invalid main carriage solid: solids={len(main.Solids)}, valid={main.isValid()}")

    comp = Part.makeCompound([main] + supports)
    return main, comp


def export_step() -> Tuple[Part.Shape, Part.Shape]:
    """Export print-pose STEP (main solid + breakaway supports) without touching STLs."""
    OUT_STEP.parent.mkdir(parents=True, exist_ok=True)
    main_sh, comp = convert_carriage()
    comp.exportStep(str(OUT_STEP))
    bb = comp.BoundBox
    print(
        f"STEP_OK: {OUT_STEP.name} valid={main_sh.isValid()} solids={len(main_sh.Solids)} "
        f"comp_solids={len(comp.Solids)} X=[{bb.XMin:.2f},{bb.XMax:.2f}] Y=[{bb.YMin:.2f},{bb.YMax:.2f}] Z=[{bb.ZMin:.2f},{bb.ZMax:.2f}]"
    )
    return main_sh, comp


def main() -> None:
    OUT_STL.parent.mkdir(parents=True, exist_ok=True)
    main_sh, comp = export_step()
    MeshPart.meshFromShape(
        Shape=comp,
        LinearDeflection=0.05,
        AngularDeflection=0.15,
        Relative=False,
    ).write(str(OUT_STL))
    shutil.copy2(OUT_STL, DESK_STL)

    # Report verification checks on the converted main solid
    old_235 = []
    new_200 = []
    new_175 = []
    for f in main_sh.Faces:
        s = f.Surface
        if not hasattr(s, "Radius"):
            continue
        bb = f.BoundBox
        ax = s.Axis
        span = abs(ax.x) * bb.XLength + abs(ax.y) * bb.YLength + abs(ax.z) * bb.ZLength
        if span < 1.5:
            continue
        if abs(s.Radius - 2.35) < 0.03:
            old_235.append((round(s.Center.x, 2), round(s.Center.y, 2), round(s.Center.z, 2), round(span, 2)))
        elif abs(s.Radius - 2.00) < 0.03:
            new_200.append((round(s.Center.x, 2), round(s.Center.y, 2), round(s.Center.z, 2), round(span, 2)))
        elif abs(s.Radius - 1.75) < 0.03:
            new_175.append((round(s.Center.x, 2), round(s.Center.y, 2), round(s.Center.z, 2), round(span, 2)))

    bb = comp.BoundBox
    print(f"EXPORT_OK: valid={main_sh.isValid()} solids={len(main_sh.Solids)} print_bb=X[{bb.XMin:.2f},{bb.XMax:.2f}] Y[{bb.YMin:.2f},{bb.YMax:.2f}] Z[{bb.ZMin:.2f},{bb.ZMax:.2f}]")
    print(f"  remaining r=2.35 bores: {old_235}")
    print(f"  new r=1.75 through-bores ({len(new_175)}): {new_175}")
    print(f"  new r=2.00 heat-set bores ({len(new_200)}): {new_200}")


if __name__ == "__main__":
    main()
