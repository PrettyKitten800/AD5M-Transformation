"""Blender 5.2 Exact Boolean script to deepen the 2 lower front counterbores on A4T Cowling for M3x45 SHCS."""

import shutil
from pathlib import Path
import bpy

REPO = Path(r"C:\Users\PK800\.gemini\antigravity\scratch\AD5M-Transformation")
SRC_STL = REPO / "reference" / "a4t_xol" / "A4T_Cowling_Bambu_Orbiter_Xol_official.stl"
OUT_STL = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready" / "A4T_Cowling_Bambu_Orbiter_Xol_M3x45.stl"
DESK_STL = Path(r"C:\Users\PK800\Desktop\A4T Cowling - Bambulab - G2-Orbiter spacing [xol-carriage].stl")


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(SRC_STL))
    cowling = bpy.context.active_object
    bpy.context.view_layer.objects.active = cowling

    cutters = []
    for i, sx in enumerate((-1.0, 1.0)):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=64,
            radius=3.02,
            depth=7.10,
            location=(sx * 16.25, 26.50, 3.05),
        )
        cyl = bpy.context.active_object
        cyl.name = f"CounterboreCutter_{i}"
        cutters.append(cyl)

    for i, cyl in enumerate(cutters):
        bpy.context.view_layer.objects.active = cowling
        mod = cowling.modifiers.new(name=f"Bool_{i}", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        try:
            mod.solver = "MANIFOLD"
        except TypeError:
            mod.solver = "EXACT"
        print(f"SOLVER_USED_{i}: {mod.solver}")
        mod.object = cyl
        bpy.ops.object.modifier_apply(modifier=mod.name)

    for cyl in cutters:
        bpy.data.objects.remove(cyl, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    cowling.select_set(True)
    bpy.context.view_layer.objects.active = cowling

    OUT_STL.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.stl_export(filepath=str(OUT_STL), export_selected_objects=True)
    shutil.copy2(OUT_STL, DESK_STL)
    print(f"BLENDER_EXPORT_OK: {OUT_STL}")


if __name__ == "__main__":
    main()
