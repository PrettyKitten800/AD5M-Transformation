"""Export print-ready PrintPose STLs for Xol_Eddie_Module and Xol_Eddy_Spacer."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import FreeCAD as App
import MeshPart

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_trident_toolhead_r1 as b

REPO = b.REPO
OUT_DIR = b.OUT_DIR / "print_ready"
DESK_DIR = Path(r"C:\Users\PK800\Desktop\AD5M_Trident_PrintReady\07_Toolhead_A4T_Xol")


def to_print_pose(sh, rx_deg: float):
    s = sh.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), rx_deg)
    bb = s.BoundBox
    s.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    return s


def export_steps() -> None:
    """Export assembly-pose and PrintPose STEP files to outputs/AD5M_Trident_Toolhead_R1."""
    parts_dir = b.OUT_DIR / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    eddy_mount = b.build_xol_eddy_inverted_t()
    eddy_spacer = b.build_xol_eddy_spacer()

    step_targets = [
        (parts_dir / "Xol_Eddie_Module.step", eddy_mount),
        (parts_dir / "Xol_Eddy_Spacer.step", eddy_spacer),
        (OUT_DIR / "Xol_Eddy_Mount_InvertedT_PrintPose.step", to_print_pose(eddy_mount, +90.0)),
        (OUT_DIR / "Xol_Eddy_Spacer_4mm_PrintPose.step", to_print_pose(eddy_spacer, -90.0)),
    ]
    for dst_step, shape in step_targets:
        shape.exportStep(str(dst_step))
        bb = shape.BoundBox
        print(
            f"STEP_OK: {dst_step.name} valid={shape.isValid()} solids={len(shape.Solids)} "
            f"X=[{bb.XMin:.2f},{bb.XMax:.2f}] Y=[{bb.YMin:.2f},{bb.YMax:.2f}] Z=[{bb.ZMin:.2f},{bb.ZMax:.2f}]"
        )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DESK_DIR.mkdir(parents=True, exist_ok=True)

    export_steps()

    items = [
        ("Xol_Eddy_Mount_InvertedT_PrintPose.stl", to_print_pose(b.build_xol_eddy_inverted_t(), +90.0)),
        ("Xol_Eddy_Spacer_4mm_PrintPose.stl", to_print_pose(b.build_xol_eddy_spacer(), -90.0)),
    ]

    for fname, shape in items:
        dst_repo = OUT_DIR / fname
        dst_desk = DESK_DIR / fname
        MeshPart.meshFromShape(
            Shape=shape,
            LinearDeflection=0.03,
            AngularDeflection=0.10,
            Relative=False,
        ).write(str(dst_repo))
        shutil.copy2(dst_repo, dst_desk)
        bb = shape.BoundBox
        print(
            f"PRINTPOSE_OK: {fname} valid={shape.isValid()} solids={len(shape.Solids)} "
            f"X=[{bb.XMin:.2f},{bb.XMax:.2f}] Y=[{bb.YMin:.2f},{bb.YMax:.2f}] Z=[{bb.ZMin:.2f},{bb.ZMax:.2f}]"
        )


if __name__ == "__main__":
    main()
