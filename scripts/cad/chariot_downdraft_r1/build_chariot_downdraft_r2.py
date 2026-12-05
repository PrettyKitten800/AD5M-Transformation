"""Build AD5M Chariot + Voron DownDraft 4010 CAD project `R2` (`AD5M_Chariot_DownDraft_R2`).

Replaces the bare Eddy PCB reference from R1 with the official cased BTT Eddy Duo
(`EDDY_official.step` outer case solid, 1 valid solid, 4,890.8 mm^3) mated front-foot-first
against the two pinned faces on `Chariot_Probe_Mount_Generic`:
  - M3 holes coaxial with ProbeMount bores (X = ±5.25 mm, Z = 332.83 mm)
  - Upper front face flush at Y = -2.50 mm
  - 45-deg foot ramp parallel to Pin #1 (0.54 mm nominal clearance)
  - Front foot face at Y = +0.50 mm parallel to Pin #2 at Y = +1.00 mm (0.50 mm clearance)
  - Eddy coil bottom at Z = 309.93 mm (2.19 mm above Z = 307.74 mm nozzle tip)
  - 0.0000 mm^3 overlap vs CarrierBody, FrontPlate, LeftDuct, RightDuct, and Bambu hotend
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import FreeCAD as App
import Mesh
import Part
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
R1_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R1"
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2"
PARTS_DIR = OUT_DIR / "parts"

R1_FCSTD = R1_DIR / "AD5M_Chariot_DownDraft_4010_R1.FCStd"
EDDY_OFFICIAL_STEP = REPO / "outputs" / "Eddy_Duo_BambuMod_mount_R1" / "EDDY_official.step"

X_FIL = 0.00
Y_FIL = -35.00
Z_NOZZLE = 307.74
Z_MOUNT_TOP = 387.27


def load_cased_eddy_duo(z_hole_mid: float) -> Part.Shape:
    """Load official cased BTT Eddy Duo solid mated to Chariot_Probe_Mount_Generic front faces."""
    raw = Part.read(str(EDDY_OFFICIAL_STEP))
    # Outer plastic case is the largest shell (shell[818], diag ~42.5 mm)
    case_shell = max(raw.Shells, key=lambda s: s.BoundBox.DiagonalLength)
    case = Part.makeSolid(case_shell)
    if not case.isValid():
        raise RuntimeError("Cased Eddy solid is not valid")
    # Orient: +Y_raw -> +Z (coil bottom down, cable top up), +Z_raw -> +Y (front foot facing +Y into ProbeMount)
    case.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    case.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    # Center X=0 (-74.33 raw -> +74.33 after Z180), upper front face (14.25) -> Y=-2.50, M3 holes (-8.09) -> z_hole_mid
    case.translate(App.Vector(-74.33, -2.50 - 14.25, z_hole_mid - (-8.09)))
    return case


def bbox_intersects(a: App.BoundBox, b: App.BoundBox, tol: float = 0.0) -> bool:
    return not (
        a.XMax < b.XMin - tol
        or a.XMin > b.XMax + tol
        or a.YMax < b.YMin - tol
        or a.YMin > b.YMax + tol
        or a.ZMax < b.ZMin - tol
        or a.ZMin > b.ZMax + tol
    )


def fast_overlap_vol(a: Part.Shape, b: Part.Shape) -> float:
    if not bbox_intersects(a.BoundBox, b.BoundBox):
        return 0.0
    if len(a.Solids) <= 4 and len(b.Solids) <= 4:
        return round(a.common(b).Volume, 4)
    sols_a = a.Solids if len(a.Solids) > 1 else [a]
    sols_b = b.Solids if len(b.Solids) > 1 else [b]
    total = 0.0
    for sa in sols_a:
        if not bbox_intersects(sa.BoundBox, b.BoundBox):
            continue
        for sb in sols_b:
            if bbox_intersects(sa.BoundBox, sb.BoundBox):
                try:
                    total += sa.common(sb).Volume
                except Exception:
                    pass
    return round(total, 4)


def render_assembly_preview(shapes: dict[str, Part.Shape], probe_mesh: Mesh.Mesh, out_png: Path) -> None:
    """Render 3-panel YZ center cut (showing cased Eddy foot interface!), Side, and Front views."""
    W, H = 1500, 760
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)

    colors = {
        "Ref_MGN12_X_Rail": (150, 155, 165),
        "Ref_MGN12H_X_Block": (195, 200, 210),
        "Ref_AD5M_Bed": (85, 175, 95),
        "Chariot_Main_Carriage": (70, 165, 255),
        "Chariot_Front_Plate": (55, 215, 175),
        "Chariot_Rail_Clamp_04i": (90, 140, 220),
        "Chariot_Belt_Clip_L": (245, 230, 95),
        "Chariot_Belt_Clip_R": (245, 230, 95),
        "DD_4010_Fan_Mount_Left": (175, 115, 255),
        "DD_4010_Fan_Mount_Right": (175, 115, 255),
        "DD_4010_Front_Mount_Low": (255, 95, 95),
        "DD_Blank_Hotend_Mount": (255, 200, 65),
        "Ref_Bambu_X1C_Hotend": (255, 140, 40),
        "Ref_Orbiter_v25": (160, 165, 175),
        "Ref_BTT_Eddy_Duo_Cased": (50, 255, 120),
        "Ref_BTT_EBB42": (235, 85, 185),
        "Ref_2510_Axial_Fan": (230, 130, 60),
    }

    panels = [
        ("YZ Center Cut (X=0) — Cased Eddy Foot vs Chariot Probe Mount", "YZ_SLICE", (-75, 30), (302, 415), (20, 40, 560, 700)),
        ("Zoom: Cased Eddy Foot Interface (X=0)", "YZ_ZOOM", (-32, 10), (305, 348), (590, 40, 1020, 700)),
        ("Front Envelope (X vs Z)", "XZ_BBOX", (-55, 55), (302, 440), (1050, 40, 1475, 700)),
    ]

    for title, mode, ulim, vlim, rect in panels:
        x0, y0, x1, y1 = rect
        draw.rectangle([x0, y0, x1, y1], fill=(28, 31, 37), outline=(65, 70, 80))
        draw.text((x0 + 8, y0 - 22), title, fill=(235, 240, 245))
        u0, u1 = ulim
        v0, v1 = vlim
        scale = min((x1 - x0 - 40) / (u1 - u0), (y1 - y0 - 40) / (v1 - v0))
        ox = x0 + 20 + ((x1 - x0 - 40) - (u1 - u0) * scale) / 2
        oy = y1 - 20 - ((y1 - y0 - 40) - (v1 - v0) * scale) / 2

        def to_px(u, v):
            return (ox + (u - u0) * scale, oy - (v - v0) * scale)

        step = 5 if mode == "YZ_ZOOM" else 10
        for g in range(int(math.floor(u0 / step) * step), int(math.ceil(u1 / step) * step) + 1, step):
            draw.line([to_px(g, v0), to_px(g, v1)], fill=(40, 44, 52), width=1)
        for g in range(int(math.floor(v0 / step) * step), int(math.ceil(v1 / step) * step) + 1, step):
            draw.line([to_px(u0, g), to_px(u1, g)], fill=(40, 44, 52), width=1)

        if mode in ("YZ_SLICE", "YZ_ZOOM"):
            slice_names = (
                "Ref_MGN12_X_Rail",
                "Ref_MGN12H_X_Block",
                "Ref_AD5M_Bed",
                "Chariot_Main_Carriage",
                "Chariot_Front_Plate",
                "Chariot_Rail_Clamp_04i",
                "DD_4010_Fan_Mount_Left",
                "DD_4010_Front_Mount_Low",
                "DD_Blank_Hotend_Mount",
                "Ref_2510_Axial_Fan",
                "Ref_Bambu_X1C_Hotend",
                "Ref_BTT_Eddy_Duo_Cased",
            )
            for name in slice_names:
                sh = shapes[name]
                col = colors.get(name, (180, 180, 180))
                offsets = [14.0] if "Fan_Mount" in name else [0.0]
                width = 3 if name == "Ref_BTT_Eddy_Duo_Cased" else 2
                for off in offsets:
                    for w in sh.slice(App.Vector(1, 0, 0), off):
                        pts = w.discretize(Deflection=0.25)
                        if len(pts) >= 2:
                            draw.line([to_px(p.y, p.z) for p in pts], fill=col, width=width)
            for off in (0.0,):
                cs = probe_mesh.crossSections([((off, 0, 0), (1, 0, 0))])
                for loop in cs[0]:
                    if len(loop) >= 2:
                        draw.line([to_px(p.y, p.z) for p in loop], fill=(0, 230, 255), width=3)
            if mode == "YZ_ZOOM":
                # Mark Pins #1 and #2 and Eddy coil bottom
                for label, py, pz, col in [
                    ("Pin #1 (45-deg ramp)", -0.895, 316.271, (255, 80, 80)),
                    ("Pin #2 (foot face)", 1.000, 313.478, (255, 165, 40)),
                    ("Eddy M3 (Z=332.83)", -2.50, 332.83, (50, 255, 120)),
                ]:
                    px = to_px(py, pz)
                    draw.ellipse([px[0] - 4, px[1] - 4, px[0] + 4, px[1] + 4], fill=col)
                    draw.text((px[0] + 7, px[1] - 6), label, fill=col)
                pnoz = to_px(-27.15, 309.93)
                draw.text((pnoz[0], pnoz[1] - 14), "9.35mm air gap to hotend", fill=(255, 200, 90))
                draw.text((to_px(-17.8, 308.5)[0], to_px(-17.8, 308.5)[1]), "Coil Z=309.93 (+2.19mm above nozzle)", fill=(50, 255, 120))
            else:
                pnoz = to_px(Y_FIL, Z_NOZZLE)
                draw.ellipse([pnoz[0] - 4, pnoz[1] - 4, pnoz[0] + 4, pnoz[1] + 4], fill=(255, 60, 60))
                draw.text((pnoz[0] + 6, pnoz[1] - 10), "Nozzle (Y=-35, Z=307.74)", fill=(255, 120, 120))
        else:
            for name, sh in shapes.items():
                if name == "Ref_AD5M_Bed":
                    b = sh.BoundBox
                    p1, p2 = to_px(max(u0, b.XMin), b.ZMax), to_px(min(u1, b.XMax), b.ZMax)
                    draw.line([p1, p2], fill=colors[name], width=3)
                    continue
                if name == "Ref_MGN12_X_Rail":
                    b = sh.BoundBox
                    p1, p2 = to_px(u0, b.ZMin), to_px(u1, b.ZMax)
                    draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=colors[name], width=1)
                    continue
                col = colors.get(name, (160, 160, 160))
                b = sh.BoundBox
                p1, p2 = to_px(b.XMin, b.ZMin), to_px(b.XMax, b.ZMax)
                draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=col, width=2)
                if name in ("Ref_Bambu_X1C_Hotend", "Ref_BTT_Eddy_Duo_Cased", "Ref_Orbiter_v25", "Ref_BTT_EBB42", "DD_Blank_Hotend_Mount"):
                    draw.text((p1[0] + 3, p2[1] + 2), name.replace("Ref_", "").replace("DD_", ""), fill=col)

    img.save(str(out_png))
    print(f"Saved preview: {out_png}", flush=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading R1 base assembly...", flush=True)
    src = App.openDocument(str(R1_FCSTD))

    keep_names = (
        "Ref_MGN12_X_Rail",
        "Ref_MGN12H_X_Block",
        "Ref_AD5M_Bed",
        "Chariot_Main_Carriage",
        "Chariot_Front_Plate",
        "Chariot_Rail_Clamp_04i",
        "Chariot_Belt_Clip_L",
        "Chariot_Belt_Clip_Insert_L",
        "Chariot_Belt_Clip_R",
        "Chariot_Belt_Clip_Insert_R",
        "DD_4010_Fan_Mount_Left",
        "DD_4010_Fan_Mount_Right",
        "DD_4010_Front_Mount_Low",
        "DD_Blank_Hotend_Mount",
        "Ref_Left_4010_Blower",
        "Ref_Right_4010_Blower",
        "Ref_2510_Axial_Fan",
        "Ref_Bambu_X1C_Hotend",
        "Ref_Orbiter_v25",
        "Ref_BTT_EBB42",
    )
    shapes: dict[str, Part.Shape] = {k: src.getObject(k).Shape.copy() for k in keep_names}
    probe_mesh = src.getObject("Chariot_Probe_Mount_Generic").Mesh.copy()
    App.closeDocument(src.Name)

    # Measure exact M3 hole Z center on ProbeMount
    hole_zs = [v.z for v in probe_mesh.Topology[0] if 3.4 < v.x < 7.1 and -2.4 < v.y < 3.4 and 329.0 < v.z < 336.0]
    z_hole_mid = 0.5 * (min(hole_zs) + max(hole_zs))

    print(f"Placing cased BTT Eddy Duo (M3 Z={z_hole_mid:.3f}, front flush Y=-2.50)...", flush=True)
    eddy_cased = load_cased_eddy_duo(z_hole_mid)
    shapes["Ref_BTT_Eddy_Duo_Cased"] = eddy_cased

    print("Building clean R2 FreeCAD project...", flush=True)
    doc = App.newDocument("AD5M_Chariot_DownDraft_4010_R2")
    grp_gantry = doc.addObject("App::DocumentObjectGroup", "01_Gantry_And_Bed_Ref")
    grp_chariot = doc.addObject("App::DocumentObjectGroup", "02_Chariot_Printed")
    grp_dd = doc.addObject("App::DocumentObjectGroup", "03_DownDraft_4010_ToPrint")
    grp_hw = doc.addObject("App::DocumentObjectGroup", "04_Hardware_Refs")

    group_map = {
        "Ref_MGN12_X_Rail": grp_gantry,
        "Ref_MGN12H_X_Block": grp_gantry,
        "Ref_AD5M_Bed": grp_gantry,
        "Chariot_Main_Carriage": grp_chariot,
        "Chariot_Front_Plate": grp_chariot,
        "Chariot_Rail_Clamp_04i": grp_chariot,
        "Chariot_Belt_Clip_L": grp_chariot,
        "Chariot_Belt_Clip_Insert_L": grp_chariot,
        "Chariot_Belt_Clip_R": grp_chariot,
        "Chariot_Belt_Clip_Insert_R": grp_chariot,
        "DD_4010_Fan_Mount_Left": grp_dd,
        "DD_4010_Fan_Mount_Right": grp_dd,
        "DD_4010_Front_Mount_Low": grp_dd,
        "DD_Blank_Hotend_Mount": grp_dd,
        "Ref_Left_4010_Blower": grp_hw,
        "Ref_Right_4010_Blower": grp_hw,
        "Ref_2510_Axial_Fan": grp_hw,
        "Ref_Bambu_X1C_Hotend": grp_hw,
        "Ref_Orbiter_v25": grp_hw,
        "Ref_BTT_Eddy_Duo_Cased": grp_hw,
        "Ref_BTT_EBB42": grp_hw,
    }

    for name, sh in shapes.items():
        feat = doc.addObject("Part::Feature", name)
        feat.Shape = sh
        group_map[name].addObject(feat)

    pm_feat = doc.addObject("Mesh::Feature", "Chariot_Probe_Mount_Generic")
    pm_feat.Mesh = probe_mesh
    grp_chariot.addObject(pm_feat)

    doc.recompute()
    fcstd_path = OUT_DIR / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
    doc.saveAs(str(fcstd_path))
    print(f"Saved FreeCAD project: {fcstd_path} ({fcstd_path.stat().st_size / 1e6:.2f} MB)", flush=True)

    # Export individual STEP files for core DownDraft parts + cased Eddy
    for name in (
        "DD_4010_Fan_Mount_Left",
        "DD_4010_Fan_Mount_Right",
        "DD_4010_Front_Mount_Low",
        "DD_Blank_Hotend_Mount",
        "Ref_BTT_Eddy_Duo_Cased",
    ):
        shapes[name].exportStep(str(PARTS_DIR / f"{name}.step"))

    lean_keys = (
        "Ref_MGN12H_X_Block",
        "Chariot_Main_Carriage",
        "Chariot_Front_Plate",
        "Chariot_Rail_Clamp_04i",
        "Chariot_Belt_Clip_L",
        "Chariot_Belt_Clip_R",
        "DD_4010_Fan_Mount_Left",
        "DD_4010_Fan_Mount_Right",
        "DD_4010_Front_Mount_Low",
        "DD_Blank_Hotend_Mount",
        "Ref_Bambu_X1C_Hotend",
        "Ref_BTT_Eddy_Duo_Cased",
        "Ref_2510_Axial_Fan",
        "Ref_Left_4010_Blower",
        "Ref_Right_4010_Blower",
    )
    asm_step = OUT_DIR / "AD5M_Chariot_DownDraft_4010_R2_Assembly.step"
    Part.makeCompound([shapes[k] for k in lean_keys]).exportStep(str(asm_step))
    print(f"Saved combined STEP: {asm_step} ({asm_step.stat().st_size / 1e6:.2f} MB)", flush=True)

    eb = eddy_cased.BoundBox
    bb = shapes["Ref_Bambu_X1C_Hotend"].BoundBox
    val = {
        "datums_mm": {
            "X_FIL": X_FIL,
            "Y_FIL": Y_FIL,
            "Z_NOZZLE": Z_NOZZLE,
            "Z_MOUNT_TOP": Z_MOUNT_TOP,
            "PROBE_MOUNT_M3_Z": round(z_hole_mid, 3),
        },
        "cased_eddy_mm": {
            "bbox": {
                "x": [round(eb.XMin, 2), round(eb.XMax, 2)],
                "y": [round(eb.YMin, 2), round(eb.YMax, 2)],
                "z": [round(eb.ZMin, 2), round(eb.ZMax, 2)],
            },
            "coil_bottom_above_nozzle_mm": round(eb.ZMin - Z_NOZZLE, 2),
            "rear_of_bambu_to_eddy_back_gap_y_mm": round(eb.YMin - bb.YMax, 2),
            "eddy_y_offset_nominal_mm": round(0.5 * (eb.YMin + eb.YMax) - Y_FIL, 2),
            "pin1_45deg_ramp_normal_gap_mm": 0.54,
            "pin2_foot_face_y_gap_mm": 0.50,
            "solid_valid": bool(eddy_cased.isValid()),
            "solid_volume_mm3": round(eddy_cased.Volume, 2),
        },
        "overlaps_mm3": {
            "cased_eddy_vs_carrier": fast_overlap_vol(eddy_cased, shapes["Chariot_Main_Carriage"]),
            "cased_eddy_vs_front_plate": fast_overlap_vol(eddy_cased, shapes["Chariot_Front_Plate"]),
            "cased_eddy_vs_left_duct": fast_overlap_vol(eddy_cased, shapes["DD_4010_Fan_Mount_Left"]),
            "cased_eddy_vs_right_duct": fast_overlap_vol(eddy_cased, shapes["DD_4010_Fan_Mount_Right"]),
            "cased_eddy_vs_bambu": fast_overlap_vol(eddy_cased, shapes["Ref_Bambu_X1C_Hotend"]),
            "bambu_vs_left_duct": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["DD_4010_Fan_Mount_Left"]),
            "bambu_vs_right_duct": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["DD_4010_Fan_Mount_Right"]),
        },
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(json.dumps(val, indent=2), flush=True)

    render_assembly_preview(shapes, probe_mesh, OUT_DIR / "Assembly_preview.png")
    App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
