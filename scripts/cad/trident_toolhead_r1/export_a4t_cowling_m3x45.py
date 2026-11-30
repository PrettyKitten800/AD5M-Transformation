"""Deepen the 2 lower front counterbores on A4T_Cowling_Bambu_Orbiter_Xol.step for M3x45 SHCS.

- Deepens the X=±16.25, Y=+26.50 counterbores (r=2.95 mm / Ø5.90 mm) from Z=3.20 mm to Z=6.60 mm (+3.40 mm).
- Grip length drops from 45.40 mm to 42.00 mm (44.40 mm through the full 2.40 mm M3 hex nut in Xol-Carriage).
- Preserves all 5 built-in breakaway print supports flat on Z=0.0 matching the official STL print pose.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Tuple

import FreeCAD as App
import MeshPart
import Part

REPO = Path(__file__).resolve().parents[3]
SRC_STEP = REPO / "reference" / "a4t_xol" / "A4T_Cowling_Bambu_Orbiter_Xol.step"
OUT_STL = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready" / "A4T_Cowling_Bambu_Orbiter_Xol_M3x45.stl"
OUT_STEP = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready" / "A4T_Cowling_Bambu_Orbiter_Xol_M3x45.step"
DESK_STL = Path(r"C:\Users\PK800\Desktop\A4T Cowling - Bambulab - G2-Orbiter spacing [xol-carriage].stl")


def convert_cowling() -> Tuple[Part.Shape, Part.Shape]:
    """Return (converted_main_solid, full_print_compound)."""
    raw = Part.read(str(SRC_STEP))
    solids = sorted(raw.Solids, key=lambda s: s.Volume, reverse=True)
    main = solids[0].copy()
    supports = [s.copy() for s in solids[1:]]

    for sx in (-1.0, 1.0):
        cb = Part.makeCylinder(2.95, 6.60 - 3.45, App.Vector(sx * 16.25, 26.50, 3.45), App.Vector(0, 0, 1))
        main = main.cut(cb)

    main = main.removeSplitter()
    if len(main.Solids) != 1 or not main.isValid():
        raise RuntimeError(f"Invalid A4T cowling solid: solids={len(main.Solids)}, valid={main.isValid()}")

    comp = Part.makeCompound([main] + supports)
    return main, comp


def export_step() -> Tuple[Part.Shape, Part.Shape]:
    """Export print-pose STEP (main solid + breakaway supports) without touching STLs."""
    OUT_STEP.parent.mkdir(parents=True, exist_ok=True)
    main_sh, comp = convert_cowling()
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

    cbs = []
    for f in main_sh.Faces:
        s = f.Surface
        if hasattr(s, "Radius") and abs(s.Radius - 2.95) < 0.05:
            bb = f.BoundBox
            if abs(abs(s.Center.x) - 16.25) < 0.2 and abs(s.Center.y - 26.50) < 0.2:
                cbs.append((round(s.Center.x, 2), round(s.Center.y, 2), round(bb.ZMin, 2), round(bb.ZMax, 2)))
    print(f"COWLING_OK: valid={main_sh.isValid()} solids={len(main_sh.Solids)} counterbores={sorted(set(cbs))}")


if __name__ == "__main__":
    main()
