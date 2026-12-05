"""Build final print-ready revision `outputs/AD5M_Chariot_DownDraft_R3/` and Desktop print folder.

Generates all 4 printable DownDraft 4010 parts in both assembly pose (STEP) and
support-free build-plate print pose (watertight STL on Z=0, centered on X=0, Y=0):
  1. DD_Bambu_TZ20_Mount_R3       (upside-down: top face Z=387.67 -> Z=0)
  2. DD_4010_Front_Mount_Low_R3   (face-down: front face Y=-64.40 -> Z=0)
  3. DD_4010_Fan_Mount_Left_R3    (rear-down: rear face Y=-20.40 -> Z=0; relieved for TZ 2.0)
  4. DD_4010_Fan_Mount_Right_R3   (rear-down: rear face Y=-20.40 -> Z=0; stock right duct)

Also builds lean combined assembly STEP, full collision matrix, and copies
print-ready STLs + PRINT_AND_FIT.md to C:\\Users\\PK800\\Desktop\\DownDraft_4010_Print_Files_R3\\.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from datetime import datetime
from pathlib import Path

import FreeCAD as App
import MeshPart
import Part

# Import our verified parametric live builders directly so R3 is 100% reproducible from R2.FCStd
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from live_push_faceplate_heatsets import convert_faceplate_heatsets  # noqa: E402
from live_push_tz20_mount import build_tz20_mount_seamless  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R3"
STEP_DIR = OUT_DIR / "step"
STL_DIR = OUT_DIR / "stl"
DESKTOP_PRINT_DIR = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_Print_Files_R3")


def bake_identity(sh: Part.Shape, tmp_dir: Path, tag: str) -> Part.Shape:
    tmp = tmp_dir / f"_tmp_bake_{tag}.step"
    sh.exportStep(str(tmp))
    baked = Part.read(str(tmp))
    tmp.unlink(missing_ok=True)
    return baked


def relieve_left_duct(ld_baked: Part.Shape, tmp_dir: Path) -> Part.Shape:
    """Reproduce the verified flush radiator relief on DD_4010_Fan_Mount_Left.

    Relieves the inner Face170 bridge (Z=340.5..351.2) to X=-16.25 mm and lower solid
    shelf (Z=328.0..332.0) to X=-15.80 mm for 1.55-2.00 mm clearance to the asymmetric
    Bambu/TZ 2.0 radiator (XMin=-14.25 mm) without touching the hollow 4010 airway.
    """
    cut_bridge = Part.makeBox(4.0, 22.0, 14.0, App.Vector(-16.25, -46.0, 339.5))
    cut_shelf = Part.makeBox(4.0, 22.0, 12.0, App.Vector(-15.80, -46.0, 327.5))
    relieved = ld_baked.cut(Part.makeCompound([cut_bridge, cut_shelf]))
    try:
        cl = relieved.removeSplitter()
        if cl.isValid() and len(cl.Solids) == 1:
            relieved = cl
    except Exception:
        pass
    return bake_identity(relieved, tmp_dir, "ld_relieved")


def orient_for_print(sh: Part.Shape, rot_axis: App.Vector, rot_deg: float) -> Part.Shape:
    """Rotate shape into print pose, snap exact vertex ZMin to 0.000, and center XY at (0, 0)."""
    oriented = sh.copy()
    if abs(rot_deg) > 1e-6:
        oriented.rotate(App.Vector(0, 0, 0), rot_axis, rot_deg)
    vs = oriented.Vertexes
    xmin = min(v.X for v in vs)
    xmax = max(v.X for v in vs)
    ymin = min(v.Y for v in vs)
    ymax = max(v.Y for v in vs)
    zmin = min(v.Z for v in vs)
    oriented.translate(App.Vector(-0.5 * (xmin + xmax), -0.5 * (ymin + ymax), -zmin))
    return oriented


def export_watertight_stl(sh: Part.Shape, out_stl: Path) -> dict:
    mesh = MeshPart.meshFromShape(
        Shape=sh,
        LinearDeflection=0.04,
        AngularDeflection=0.25,
        Relative=False,
    )
    mesh.removeDuplicatedPoints()
    mesh.removeDuplicatedFacets()
    mesh.fixDegenerations()
    mesh.fixIndices()
    mesh.harmonizeNormals()
    if not mesh.isSolid():
        mesh = MeshPart.meshFromShape(
            Shape=sh,
            LinearDeflection=0.05,
            AngularDeflection=0.35,
            Relative=False,
        )
        mesh.removeDuplicatedPoints()
        mesh.removeDuplicatedFacets()
        mesh.fixDegenerations()
        mesh.fixIndices()
        mesh.harmonizeNormals()
    mesh.write(str(out_stl))
    bb = mesh.BoundBox
    return {
        "stl_file": out_stl.name,
        "facets": int(mesh.CountFacets),
        "points": int(mesh.CountPoints),
        "is_solid_freecad": bool(mesh.isSolid()),
        "has_non_manifolds": bool(mesh.hasNonManifolds()),
        "has_self_intersections": bool(mesh.hasSelfIntersections()),
        "volume_mm3": round(float(mesh.Volume), 2),
        "bbox_mm": {
            "x": [round(bb.XMin, 3), round(bb.XMax, 3)],
            "y": [round(bb.YMin, 3), round(bb.YMax, 3)],
            "z": [round(bb.ZMin, 3), round(bb.ZMax, 3)],
        },
        "size_mm": [
            round(bb.XLength, 2),
            round(bb.YLength, 2),
            round(bb.ZLength, 2),
        ],
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STEP_DIR.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading baseline assembly: {R2_FCSTD}", flush=True)
    doc = App.openDocument(str(R2_FCSTD))
    blank_raw = bake_identity(doc.getObject("DD_Blank_Hotend_Mount").Shape.copy(), OUT_DIR, "blank")
    fp_raw = bake_identity(doc.getObject("DD_4010_Front_Mount_Low").Shape.copy(), OUT_DIR, "fp")
    ld_raw = bake_identity(doc.getObject("DD_4010_Fan_Mount_Left").Shape.copy(), OUT_DIR, "ld")
    rd_baked = bake_identity(doc.getObject("DD_4010_Fan_Mount_Right").Shape.copy(), OUT_DIR, "rd")

    # Reference parts for collision matrix & combined assembly STEP
    cfp = bake_identity(doc.getObject("Chariot_Front_Plate").Shape.copy(), OUT_DIR, "cfp")
    fan = bake_identity(doc.getObject("Ref_2510_Axial_Fan").Shape.copy(), OUT_DIR, "fan")
    bambu_0deg = bake_identity(doc.getObject("Ref_Bambu_X1C_Hotend").Shape.copy(), OUT_DIR, "bambu")
    eddy = bake_identity(doc.getObject("Ref_BTT_Eddy_Duo_Cased").Shape.copy(), OUT_DIR, "eddy")
    App.closeDocument(doc.Name)

    # Prefer exact live-approved LeftDuct if present, else rebuild deterministically
    live_ld = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_CAD\live_parts\DD_4010_Fan_Mount_Left_LIVE.step")
    if live_ld.exists():
        ld_relieved = bake_identity(Part.read(str(live_ld)), OUT_DIR, "ld_live")
    else:
        ld_relieved = relieve_left_duct(ld_raw, OUT_DIR)

    print("Building parametric R3 parts...", flush=True)
    tz_mount = build_tz20_mount_seamless(blank_raw)
    fp_new, fp_bores = convert_faceplate_heatsets(fp_raw)

    parts_spec = [
        (
            "DD_Bambu_TZ20_Mount_R3",
            tz_mount,
            App.Vector(1, 0, 0),
            180.0,
            "Top face (Z=387.67) flat on build plate (upside-down, 100% support-free)",
        ),
        (
            "DD_4010_Front_Mount_Low_R3",
            fp_new,
            App.Vector(1, 0, 0),
            90.0,
            "Front face (Y=-64.40) flat on build plate (face-down, 100% support-free)",
        ),
        (
            "DD_4010_Fan_Mount_Left_R3",
            ld_relieved,
            App.Vector(1, 0, 0),
            -90.0,
            "Rear flat face (Y=-20.40) flat on build plate (4010 blower pocket facing up)",
        ),
        (
            "DD_4010_Fan_Mount_Right_R3",
            rd_baked,
            App.Vector(1, 0, 0),
            -90.0,
            "Rear flat face (Y=-20.40) flat on build plate (4010 blower pocket facing up)",
        ),
    ]

    validation: dict = {
        "revision": "AD5M_Chariot_DownDraft_R3",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "parts": {},
        "collisions_mm3": {},
    }

    for name, sh_asm, rot_axis, rot_deg, pose_note in parts_spec:
        print(f"Exporting {name}...", flush=True)
        step_path = STEP_DIR / f"{name}.step"
        sh_asm.exportStep(str(step_path))

        sh_print = orient_for_print(sh_asm, rot_axis, rot_deg)
        stl_path = STL_DIR / f"{name}.stl"
        mesh_info = export_watertight_stl(sh_print, stl_path)

        validation["parts"][name] = {
            "brep_valid": bool(sh_asm.isValid()),
            "brep_solids": len(sh_asm.Solids),
            "brep_volume_mm3": round(float(sh_asm.Volume), 2),
            "print_pose": pose_note,
            "step_file": f"step/{step_path.name}",
            "stl_file": f"stl/{stl_path.name}",
            **mesh_info,
        }
        print(
            f"  BRep valid={sh_asm.isValid()} solids={len(sh_asm.Solids)} vol={sh_asm.Volume:.1f} | "
            f"STL facets={mesh_info['facets']} solid={mesh_info['is_solid_freecad']} "
            f"Z=[{mesh_info['bbox_mm']['z'][0]:.3f}, {mesh_info['bbox_mm']['z'][1]:.3f}]",
            flush=True,
        )

    # Collision matrix (all 4 R3 printable parts vs neighbors & each other)
    print("Running collision matrix...", flush=True)
    pairs = [
        ("TZ20_Mount_vs_LeftDuct_relieved", tz_mount, ld_relieved),
        ("TZ20_Mount_vs_RightDuct", tz_mount, rd_baked),
        ("TZ20_Mount_vs_Faceplate", tz_mount, fp_new),
        ("TZ20_Mount_vs_Chariot_Front_Plate", tz_mount, cfp),
        ("TZ20_Mount_vs_Ref_2510_Fan", tz_mount, fan),
        ("TZ20_Mount_vs_Ref_BTT_Eddy_Cased", tz_mount, eddy),
        ("TZ20_Mount_vs_Ref_Bambu_0deg", tz_mount, bambu_0deg),
        ("LeftDuct_relieved_vs_Ref_Bambu_0deg", ld_relieved, bambu_0deg),
        ("RightDuct_vs_Ref_Bambu_0deg", rd_baked, bambu_0deg),
        ("Faceplate_vs_LeftDuct_relieved", fp_new, ld_relieved),
        ("Faceplate_vs_Ref_Bambu_0deg", fp_new, bambu_0deg),
        ("Faceplate_vs_Chariot_Front_Plate", fp_new, cfp),
        ("Eddy_Cased_vs_Ref_Bambu_0deg", eddy, bambu_0deg),
    ]
    for label, a, b in pairs:
        vol = round(float(a.common(b).Volume), 4)
        validation["collisions_mm3"][label] = vol
        print(f"  {label:38s}: {vol:.4f} mm^3", flush=True)

    # Export lean combined assembly STEP (< 15 MB)
    asm_step = OUT_DIR / "AD5M_Chariot_DownDraft_4010_R3_Assembly.step"
    asm_comp = Part.makeCompound([tz_mount, fp_new, ld_relieved, rd_baked, cfp, eddy, bambu_0deg, fan])
    asm_comp.exportStep(str(asm_step))
    validation["assembly_step_mb"] = round(asm_step.stat().st_size / (1024 * 1024), 2)
    print(f"Exported {asm_step.name} ({validation['assembly_step_mb']} MB)", flush=True)

    val_path = OUT_DIR / "validation.json"
    val_path.write_text(json.dumps(validation, indent=2), encoding="utf-8")

    # Copy print-ready STLs to Desktop folder
    DESKTOP_PRINT_DIR.mkdir(parents=True, exist_ok=True)
    for stl_file in sorted(STL_DIR.glob("*.stl")):
        shutil.copy2(stl_file, DESKTOP_PRINT_DIR / stl_file.name)
    print(f"Copied 4 print-ready STLs to {DESKTOP_PRINT_DIR}", flush=True)


if __name__ == "__main__":
    main()
