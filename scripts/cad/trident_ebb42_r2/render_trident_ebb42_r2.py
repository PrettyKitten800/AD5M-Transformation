"""Render 4-view PNG previews for AD5M_Trident_EBB42_Mount_R2 (standalone PrintPose + seated Assembly)."""

from __future__ import annotations

import FreeCAD as App  # MUST be imported before pathlib on FreeCAD 26.3
import MeshPart
import Part

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = REPO / "outputs" / "AD5M_Trident_EBB42_Mount_R2"
sys.path.insert(0, str(REPO / "scripts" / "cad"))
from render_mockup import draw  # noqa: E402


def _shape_to_part(sh: Part.Shape, color: list[int], lin_def: float = 0.08, ang_def: float = 0.25) -> dict:
    m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=lin_def, AngularDeflection=ang_def, Relative=False)
    pts, tris = m.Topology
    return {
        "v": [[float(p.x), float(p.y), float(p.z)] for p in pts],
        "f": [[int(t[0]), int(t[1]), int(t[2])] for t in tris],
        "color": color,
    }


def main() -> None:
    pp = Part.read(str(OUT_DIR / "AD5M_Trident_EBB42_Mount_PrintPose_R2.step"))
    part_pp = _shape_to_part(pp, [235, 138, 42], lin_def=0.06, ang_def=0.20)
    draw(
        [part_pp],
        OUT_DIR / "Mount_preview.png",
        [
            ("Front-Iso (PrintPose Z=0)", -38, 28),
            ("Rear-Iso (45deg Bevel + Tongue)", 142, 28),
            ("Front Inset + Standoffs", 0, 12),
            ("Top (Cowling Face + Tongue)", 0, 88),
        ],
    )

    doc = App.openDocument(str(OUT_DIR / "AD5M_Trident_EBB42_Mount_Assembly_R2.FCStd"))
    asm_parts = []
    colors = {
        "AD5M_Trident_EBB42_Mount_R2": ([235, 138, 42], 0.08, 0.22),
        "Ref_BTT_EBB42": ([38, 128, 70], 0.25, 0.45),
        "Ref_Orbiter_v25": ([85, 92, 104], 0.25, 0.45),
    }
    for name, (col, ld, ad) in colors.items():
        obj = doc.getObject(name)
        if obj is not None and hasattr(obj, "Shape"):
            asm_parts.append(_shape_to_part(obj.Shape, col, lin_def=ld, ang_def=ad))
    App.closeDocument(doc.Name)

    draw(
        asm_parts,
        OUT_DIR / "Assembly_preview.png",
        [
            ("Front-Left Iso (12deg Inset)", -35, 22),
            ("Right Side Profile (0.5mm Gap)", 90, 5),
            ("Front View (EBB42 Seated)", 0, 8),
            ("Top-Front Iso", 35, 32),
        ],
    )
    print(f"RENDER_OK: {OUT_DIR / 'Mount_preview.png'} & {OUT_DIR / 'Assembly_preview.png'}")


if __name__ == "__main__":
    main()
