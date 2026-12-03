"""Build aligned toolhead reference shapes in A4T_EBB42_Mount local coordinates
and push them into the open FreeCAD workspace via Desktop/agent_live_sync.json.

Local frame origin (0, 0, 0) = Orbiter v2.5 LDO-36STH20 motor axis at rear motor face:
  - Motor mating face: Y = 0.00 mm (motor extends into -Y, R1 EBB42 mount into +Y)
  - Motor NEMA14 M3 ear holes: (-18.97, -10.95) and (+18.97, +10.95)
  - World-to-local offset: (-X_mot, -Y_mot_rear, -Z_mot) = (+6.332, -7.610, -403.300)

Fixes from user pins (2026-12-03):
  - Ref_A4T_Orbiter_Adapter rotated 180 deg around Y (not Z) so its front 45 deg
    tongue (Pin 1) seats cleanly into the A4T_Cowling front divot (Pin 2), leaving
    a dead-flat Z_world=384.00 top seat for Ref_Orbiter_v25.
  - A4T_EBB42_Mount & Ref_BTT_EBB42 rotated 180 deg around Y so the umbilical
    cable-guide tab (Pin 3) points UP (+Z) while preserving the 180-deg-symmetric
    NEMA14 M3 motor holes at (-18.97, -10.95) and (+18.97, +10.95).
"""

from __future__ import annotations

import FreeCAD as App  # MUST be imported before pathlib on FreeCAD 26.3
import Part

import json
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PRINT_READY = REPO / "outputs" / "AD5M_Trident_Toolhead_R1" / "print_ready"
ORB_STEP = REPO / "reference" / "Orbiter_v2_5" / "Orbiter_v2.0_mockup" / "Orbiter v2.0 mockup.step"
WS_ORIG = Path(r"C:\Users\PK800\Desktop\A4T_EBB42_Mount_Workspace.FCStd")

LIVE_DIR = Path(
    r"C:\Users\PK800\.gemini\antigravity\brain\ff1dc83d-dc04-4c1b-8303-5440e7ffc90c\scratch\ebb42_r2_live"
)
SYNC_JSON = Path(r"C:\Users\PK800\Desktop\agent_live_sync.json")

# Master Trident Toolhead R1 world datums
Z_X_MID = 358.730
Y_YC_NOM = 0.000
X_XOL = 0.000
Y_A4T_FIL = -30.750

# Exact Orbiter v2.5 (LDO-36STH20) motor rear-face center in toolhead world coordinates
DX_ORB = +1.440
DY_ORB = Y_A4T_FIL - (-7.860)     # -22.890
DZ_ORB = 384.000 - (-10.303)      # +394.303 (seats flush on A4T_Orbiter_Adapter top Z=384.000)

X_MOT_WORLD = -7.772 + DX_ORB     # -6.332
Y_MOT_WORLD = 30.500 + DY_ORB     # +7.610
Z_MOT_WORLD = 8.997 + DZ_ORB      # +403.300

WORLD_TO_LOCAL = App.Vector(-X_MOT_WORLD, -Y_MOT_WORLD, -Z_MOT_WORLD)


def _box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part.Shape:
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def _cyl_y(x: float, y0: float, y1: float, z: float, r: float) -> Part.Shape:
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def _clean(sh: Part.Shape) -> Part.Shape:
    try:
        s = sh.removeSplitter()
        if s.isValid() and len(s.Solids) == len(sh.Solids):
            return s
    except Exception:
        pass
    return sh


def load_r1_mount_and_ebb42_upright() -> tuple[Part.Shape, Part.Shape]:
    """Load R1 mount + aligned EBB42 from original Desktop workspace and flip 180 deg around Y (tab UP)."""
    doc = App.openDocument(str(WS_ORIG))
    mnt = doc.getObject("A4T_EBB42_Mount").Shape.copy()
    ebb = doc.getObject("Ref_BTT_EBB42").Shape.copy()
    App.closeDocument(doc.Name)
    mnt.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    ebb.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    return mnt, ebb


def build_mgn12_x_rail() -> Part.Shape:
    x0, x1 = -150.0, 150.0
    y_front, y_back = Y_YC_NOM - 2.0, Y_YC_NOM + 6.0
    z0, z1 = Z_X_MID - 6.0, Z_X_MID + 6.0
    rail = _box(x0, x1, y_front, y_back, z0, z1)
    pitch, n = 25.0, 12
    x_start = -0.5 * (n - 1) * pitch
    holes = []
    for k in range(n):
        xh = x_start + k * pitch
        holes.append(_cyl_y(xh, y_front - 0.5, y_back + 0.5, Z_X_MID, 1.75))
        holes.append(_cyl_y(xh, y_front - 0.5, y_front + 4.0, Z_X_MID, 3.00))
    sh = _clean(rail.cut(Part.makeCompound(holes)))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def build_mgn12h_x_block() -> Part.Shape:
    y_front, y_back = Y_YC_NOM - 7.0, Y_YC_NOM + 3.0
    blk = _box(-22.7, 22.7, y_front, y_back, Z_X_MID - 13.5, Z_X_MID + 13.5)
    u_ch = _box(-23.0, 23.0, Y_YC_NOM - 2.2, y_back + 0.5, Z_X_MID - 6.2, Z_X_MID + 6.2)
    m3_holes = [
        _cyl_y(hx, y_front - 0.5, y_front + 6.0, hz, 1.50)
        for hx in (-10.0, +10.0)
        for hz in (Z_X_MID - 10.0, Z_X_MID + 10.0)
    ]
    sh = _clean(blk.cut(Part.makeCompound([u_ch] + m3_holes)))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def load_xol_carriage() -> Part.Shape:
    sh = Part.read(str(PRINT_READY / "Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.step"))
    sh = sh.copy()
    sh.translate(App.Vector(0.0, 2.36, -9.60))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    sh.translate(App.Vector(X_XOL, Y_YC_NOM - 7.0, Z_X_MID))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def load_a4t_cowling() -> Part.Shape:
    sh = Part.read(str(PRINT_READY / "A4T_Cowling_Bambu_Orbiter_Xol_M3x45.step"))
    s = max(sh.Solids, key=lambda x: x.Volume).copy() if len(sh.Solids) > 1 else sh.copy()
    s.translate(App.Vector(0.0, -26.50, -46.00))
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
    s.translate(App.Vector(X_XOL, -16.60, 326.60))
    s.translate(WORLD_TO_LOCAL)
    return s


def load_a4t_orbiter_adapter() -> Part.Shape:
    """Flip 180 deg around Y so front 45 deg tongue seats into A4T_Cowling front divot; top flat at Z_world=384.00."""
    sh = Part.read(str(PRINT_READY / "A4T_Orbiter_Adapter_Xol.step"))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    sh.translate(App.Vector(X_XOL, Y_A4T_FIL, 384.000))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def load_orbiter_v25() -> Part.Shape:
    raw = Part.read(str(ORB_STEP))
    solids = [s.copy() for i, s in enumerate(raw.Solids) if i not in (1, 2)]
    mot_tail = Part.makeCylinder(18.2, 3.0, App.Vector(-7.772, 27.50, 8.997), App.Vector(0, 1, 0))
    solids.append(mot_tail)
    sh = Part.makeCompound(solids)
    sh.translate(App.Vector(DX_ORB, DY_ORB, DZ_ORB))
    sh.translate(WORLD_TO_LOCAL)
    return sh


def main() -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)

    mnt, ebb = load_r1_mount_and_ebb42_upright()
    adp = load_a4t_orbiter_adapter()
    orb = load_orbiter_v25()
    cowl = load_a4t_cowling()
    carr = load_xol_carriage()
    blk = build_mgn12h_x_block()
    rail = build_mgn12_x_rail()

    parts_to_push = [
        ("A4T_EBB42_Mount", "A4T_EBB42_Mount (R1 upright)", mnt, [0.92, 0.52, 0.14]),
        ("Ref_BTT_EBB42", "Ref_BTT_EBB42 (R1 upright)", ebb, [0.12, 0.42, 0.22]),
        ("Ref_A4T_Orbiter_Adapter", "Ref_A4T_Orbiter_Adapter", adp, [0.35, 0.38, 0.42]),
        ("Ref_Orbiter_v25", "Ref_Orbiter_v25 (LDO 36STH20)", orb, [0.22, 0.24, 0.28]),
        ("Ref_Xol_Carriage", "Ref_Xol_Carriage_MGN12H", carr, [0.80, 0.25, 0.22]),
        ("Ref_MGN12H_X_Block", "Ref_MGN12H_X_Block", blk, [0.20, 0.52, 0.35]),
        ("Ref_MGN12_X_Rail", "Ref_MGN12_X_Rail", rail, [0.72, 0.74, 0.78]),
        ("Ref_A4T_Cowling", "Ref_A4T_Cowling", cowl, [0.18, 0.45, 0.78]),
    ]

    sync_entries = []
    for obj_name, label, sh, color in parts_to_push:
        bb = sh.BoundBox
        brep_path = LIVE_DIR / f"{obj_name}.brep"
        sh.exportBrep(str(brep_path))
        print(
            f"{obj_name:24s} X=[{bb.XMin:7.2f},{bb.XMax:7.2f}] "
            f"Y=[{bb.YMin:7.2f},{bb.YMax:7.2f}] Z=[{bb.ZMin:7.2f},{bb.ZMax:7.2f}]"
        )
        sync_entries.append(
            {
                "object_name": obj_name,
                "match_prefix": obj_name,
                "shape_path": str(brep_path),
                "label": label,
                "color": color,
            }
        )

    print(f"Check Orbiter vs Adapter overlap: {orb.common(adp).Volume:.4f} mm3")
    print(f"Check Adapter vs Cowling overlap: {adp.common(cowl).Volume:.4f} mm3")
    print(f"Check R1 Mount vs Orbiter overlap: {mnt.common(orb).Volume:.4f} mm3")
    print(f"Check R1 Mount vs Xol Carriage overlap: {mnt.common(carr).Volume:.4f} mm3")

    payload = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "parts": sync_entries,
    }
    SYNC_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"LIVE_SYNC_WRITTEN: {SYNC_JSON} ({len(sync_entries)} parts)")


if __name__ == "__main__":
    main()
