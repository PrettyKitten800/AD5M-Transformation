"""Build clean AD5M Chariot + Voron DownDraft 4010 CAD project (`AD5M_Chariot_DownDraft_R1`).

Extracts ONLY the necessary Chariot + DownDraft 4010 parts (no 206-part STEP clutter),
aligns the printed Chariot rear Eddy probe mount (`[a]_probe_mount_generic.stl`) plus
hardware references (Bambu/TZ 2.0 hotend, Orbiter v2.5, naked BTT Eddy Duo PCB, EBB42,
twin 4010 blowers, 2510 axial fan, MGN12H X-rail, AD5M bed) into a clean, color-coded
FreeCAD `.FCStd` project and matching `.step` files.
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
OUT_DIR = REPO / "outputs" / "AD5M_Chariot_DownDraft_R1"
PARTS_DIR = OUT_DIR / "parts"

SRC_FCSTD = Path(r"C:\Users\PK800\Desktop\Chariot_DownDraft_4010_AD5M_Bed.FCStd")
CHARIOT_PROBE_STL = Path(r"C:\Users\PK800\Desktop\voron chariot\m3x4.6x5.7\[a]_probe_mount_generic.stl")
BAMBU_STEP = REPO / "reference" / "Bambu_X1_hotend_CAD" / "Bambu_X1_P1_original_hotend_Jorge.STEP"
ORBITER_STEP = REPO / "reference" / "Orbiter_v2_5" / "Orbiter_v2.0_mockup" / "Orbiter v2.0 mockup.step"
EDDY_BARE_STEP = REPO / "outputs" / "BambuMod_Orbiter25_Remix_R8" / "Ref_Eddy_Duo_BarePCB.step"
EBB42_STEP = REPO / "outputs" / "ebb42_mockup" / "EBB42_CAN_V1.1_reference.step"

# Key DownDraft + Chariot datums from Chariot_DownDraft_4010_AD5M_Bed.FCStd
X_FIL = 0.00
Y_FIL = -35.00
Z_NOZZLE = 307.74
Z_MOUNT_TOP = 387.27
BAMBU_TZ20_HEIGHT = 47.50


def gshape(doc: App.Document, name: str) -> Part.Shape:
    obj = doc.getObject(name)
    if obj is None:
        raise RuntimeError(f"Missing object {name} in {SRC_FCSTD}")
    sh = obj.Shape.copy()
    parent = obj.getParentGeoFeatureGroup()
    if parent is not None:
        sh.Placement = parent.getGlobalPlacement().multiply(obj.Placement)
    return sh


def load_bambu_tz20() -> Part.Shape:
    """Orient Bambu X1C hotend (scaled to 47.50 mm TZ 2.0 nominal height) at (0, -35.0, Z_nozzle=307.74)."""
    sh = Part.read(str(BAMBU_STEP))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb = sh.BoundBox
    mat = App.Matrix()
    mat.scale(1.0, 1.0, BAMBU_TZ20_HEIGHT / bb.ZLength)
    sh = sh.transformGeometry(mat)
    bb2 = sh.BoundBox
    sh.translate(App.Vector(X_FIL, Y_FIL, Z_NOZZLE - bb2.ZMin))
    return sh


def load_orbiter_v25() -> Part.Shape:
    """Place Orbiter v2.5 coaxially atop DD_Blank_Hotend_Mount (Z_flange = 387.27, filament at (0, -35.0))."""
    sh = Part.read(str(ORBITER_STEP))
    sh.translate(App.Vector(X_FIL - (-1.44), Y_FIL - (-7.86), Z_MOUNT_TOP - (-10.30)))
    return sh


def load_chariot_probe_mount_mesh() -> Mesh.Mesh:
    """Place printed Chariot generic rear probe mount onto CarrierBody's lower 45-deg ears."""
    m = Mesh.Mesh(str(CHARIOT_PROBE_STL))
    pb = m.BoundBox
    cx = 0.5 * (pb.XMin + pb.XMax)
    dx = 0.0 - cx
    dy = -7.50 - (pb.YMin + 14.62)
    dz = 321.83 - (pb.ZMin + 10.00)
    mat = App.Matrix()
    mat.move(dx, dy, dz)
    m.transform(mat)
    return m


def load_eddy_duo_chariot() -> Part.Shape:
    """Place naked BTT Eddy Duo PCB bolted to rear face of Chariot probe mount bridge (Y=+3.50, Z_holes=331.83)."""
    sh = Part.read(str(EDDY_BARE_STEP))
    bb = sh.BoundBox
    cx = 0.5 * (bb.XMin + bb.XMax)
    z_holes_raw = bb.ZMin + 21.29
    z_holes_target = 331.83
    sh.translate(App.Vector(0.0 - cx, 3.50 - 4.96, z_holes_target - z_holes_raw))
    return sh


def load_ebb42_ref() -> Part.Shape:
    """Place reference EBB42 V1.2.1 upright behind Orbiter/carriage for visual sizing."""
    raw = Part.read(str(EBB42_STEP))
    kept = [s for s in raw.Solids if s.BoundBox.ZMin >= -5.0]
    sh = Part.makeCompound(kept)
    bb = sh.BoundBox
    sh.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.Center.z))
    sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb2 = sh.BoundBox
    sh.translate(App.Vector(0.0 - bb2.Center.x, 12.0 - bb2.YMin, 402.0 - bb2.Center.z))
    return sh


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
    # Filter sub-solids by bbox before boolean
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
    """Render 3-panel YZ center cut, Side YZ, and Front XZ verification preview."""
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
        "Ref_BTT_Eddy_Duo_BarePCB": (50, 255, 120),
        "Ref_BTT_EBB42": (235, 85, 185),
        "Ref_2510_Axial_Fan": (230, 130, 60),
    }

    panels = [
        ("YZ Center Cut (X=0 & ducts X=14)", "YZ_SLICE", (-80, 45), (300, 445), (20, 40, 470, 700)),
        ("Side Envelope (Y vs Z)", "YZ_BBOX", (-80, 45), (300, 445), (515, 40, 965, 700)),
        ("Front Envelope (X vs Z)", "XZ_BBOX", (-60, 60), (300, 445), (1010, 40, 1460, 700)),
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

        for g in range(int(math.floor(u0 / 10) * 10), int(math.ceil(u1 / 10) * 10) + 1, 10):
            draw.line([to_px(g, v0), to_px(g, v1)], fill=(40, 44, 52), width=1)
        for g in range(int(math.floor(v0 / 10) * 10), int(math.ceil(v1 / 10) * 10) + 1, 10):
            draw.line([to_px(u0, g), to_px(u1, g)], fill=(40, 44, 52), width=1)

        if mode == "YZ_SLICE":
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
            )
            for name in slice_names:
                sh = shapes[name]
                col = colors.get(name, (180, 180, 180))
                offsets = [14.0] if "Fan_Mount" in name else [0.0]
                for off in offsets:
                    for w in sh.slice(App.Vector(1, 0, 0), off):
                        pts = w.discretize(Deflection=0.4)
                        if len(pts) >= 2:
                            draw.line([to_px(p.y, p.z) for p in pts], fill=col, width=2)
            # Draw Eddy, Orbiter, EBB42 bbox outlines on slice panel for fast clear reading
            for name in ("Ref_BTT_Eddy_Duo_BarePCB", "Ref_Orbiter_v25", "Ref_BTT_EBB42"):
                b = shapes[name].BoundBox
                p1, p2 = to_px(b.YMin, b.ZMin), to_px(b.YMax, b.ZMax)
                draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=colors[name], width=2)
            for off in (0.0, 18.0):
                cs = probe_mesh.crossSections([((off, 0, 0), (1, 0, 0))])
                for loop in cs[0]:
                    if len(loop) >= 2:
                        draw.line([to_px(p.y, p.z) for p in loop], fill=(0, 230, 255), width=2)
            pnoz = to_px(Y_FIL, Z_NOZZLE)
            draw.ellipse([pnoz[0] - 4, pnoz[1] - 4, pnoz[0] + 4, pnoz[1] + 4], fill=(255, 60, 60))
            draw.text((pnoz[0] + 6, pnoz[1] - 10), "Nozzle (Y=-35, Z=307.7)", fill=(255, 120, 120))
        else:
            for name, sh in shapes.items():
                if name == "Ref_AD5M_Bed":
                    b = sh.BoundBox
                    if mode == "YZ_BBOX":
                        p1, p2 = to_px(max(u0, b.YMin), b.ZMax), to_px(min(u1, b.YMax), b.ZMax)
                    else:
                        p1, p2 = to_px(max(u0, b.XMin), b.ZMax), to_px(min(u1, b.XMax), b.ZMax)
                    draw.line([p1, p2], fill=colors[name], width=3)
                    continue
                if name == "Ref_MGN12_X_Rail" and mode == "XZ_BBOX":
                    b = sh.BoundBox
                    p1, p2 = to_px(u0, b.ZMin), to_px(u1, b.ZMax)
                    draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=colors[name], width=1)
                    continue
                col = colors.get(name, (160, 160, 160))
                b = sh.BoundBox
                if mode == "YZ_BBOX":
                    p1, p2 = to_px(b.YMin, b.ZMin), to_px(b.YMax, b.ZMax)
                else:
                    p1, p2 = to_px(b.XMin, b.ZMin), to_px(b.XMax, b.ZMax)
                draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=col, width=2)
                if name in (
                    "Ref_Bambu_X1C_Hotend",
                    "Ref_BTT_Eddy_Duo_BarePCB",
                    "Ref_Orbiter_v25",
                    "Ref_BTT_EBB42",
                    "DD_Blank_Hotend_Mount",
                    "DD_4010_Front_Mount_Low",
                ):
                    short = name.replace("Ref_", "").replace("DD_", "")
                    draw.text((p1[0] + 3, p2[1] + 2), short, fill=col)
            pb = probe_mesh.BoundBox
            if mode == "YZ_BBOX":
                p1, p2 = to_px(pb.YMin, pb.ZMin), to_px(pb.YMax, pb.ZMax)
            else:
                p1, p2 = to_px(pb.XMin, pb.ZMin), to_px(pb.XMax, pb.ZMax)
            draw.rectangle([p1[0], p2[1], p2[0], p1[1]], outline=(0, 230, 255), width=2)
            draw.text((p1[0] + 3, p2[1] + 2), "Chariot_Probe_Mount", fill=(0, 230, 255))

    img.save(str(out_png))
    print(f"Saved preview: {out_png}", flush=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PARTS_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading Chariot + DownDraft 4010 base parts...", flush=True)
    src = App.openDocument(str(SRC_FCSTD))

    shapes: dict[str, Part.Shape] = {
        "Ref_MGN12_X_Rail": gshape(src, "Rail"),
        "Ref_MGN12H_X_Block": gshape(src, "Block"),
        "Ref_AD5M_Bed": gshape(src, "Bed"),
        "Chariot_Main_Carriage": gshape(src, "CarrierBody"),
        "Chariot_Front_Plate": gshape(src, "FrontPlate"),
        "Chariot_Rail_Clamp_04i": gshape(src, "RailClamp"),
        "Chariot_Belt_Clip_L": gshape(src, "LeftClip"),
        "Chariot_Belt_Clip_Insert_L": gshape(src, "LeftInsert"),
        "Chariot_Belt_Clip_R": gshape(src, "RightClip"),
        "Chariot_Belt_Clip_Insert_R": gshape(src, "RightInsert"),
        "DD_4010_Fan_Mount_Left": gshape(src, "LeftDuct"),
        "DD_4010_Fan_Mount_Right": gshape(src, "RightDuct"),
        "DD_4010_Front_Mount_Low": gshape(src, "Faceplate"),
        "DD_Blank_Hotend_Mount": gshape(src, "Mount"),
        "Ref_Left_4010_Blower": gshape(src, "LeftFan"),
        "Ref_Right_4010_Blower": gshape(src, "RightFan"),
        "Ref_2510_Axial_Fan": gshape(src, "AxialFan"),
    }
    App.closeDocument(src.Name)

    print("Loading hardware references (Bambu, Orbiter, Eddy, EBB42)...", flush=True)
    shapes["Ref_Bambu_X1C_Hotend"] = load_bambu_tz20()
    shapes["Ref_Orbiter_v25"] = load_orbiter_v25()
    shapes["Ref_BTT_Eddy_Duo_BarePCB"] = load_eddy_duo_chariot()
    shapes["Ref_BTT_EBB42"] = load_ebb42_ref()
    probe_mesh = load_chariot_probe_mount_mesh()

    print("Building clean FreeCAD project...", flush=True)
    doc = App.newDocument("AD5M_Chariot_DownDraft_4010_R1")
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
        "Ref_BTT_Eddy_Duo_BarePCB": grp_hw,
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
    fcstd_path = OUT_DIR / "AD5M_Chariot_DownDraft_4010_R1.FCStd"
    doc.saveAs(str(fcstd_path))
    print(f"Saved FreeCAD project: {fcstd_path} ({fcstd_path.stat().st_size / 1e6:.2f} MB)", flush=True)

    print("Exporting individual DownDraft 4010 STEP parts + clean combined STEP...", flush=True)
    for name in (
        "DD_4010_Fan_Mount_Left",
        "DD_4010_Fan_Mount_Right",
        "DD_4010_Front_Mount_Low",
        "DD_Blank_Hotend_Mount",
    ):
        shapes[name].exportStep(str(PARTS_DIR / f"{name}.step"))

    # Lean combined STEP (excludes multi-thousand-solid PCB SMD bloat so it opens fast in any CAD app)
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
        "Ref_2510_Axial_Fan",
        "Ref_Left_4010_Blower",
        "Ref_Right_4010_Blower",
    )
    asm_step = OUT_DIR / "AD5M_Chariot_DownDraft_4010_R1_Assembly.step"
    Part.makeCompound([shapes[k] for k in lean_keys]).exportStep(str(asm_step))
    print(f"Saved combined STEP: {asm_step} ({asm_step.stat().st_size / 1e6:.2f} MB)", flush=True)

    print("Running clearance checks...", flush=True)
    bambu_bb = shapes["Ref_Bambu_X1C_Hotend"].BoundBox
    eddy_bb = shapes["Ref_BTT_Eddy_Duo_BarePCB"].BoundBox
    orb_bb = shapes["Ref_Orbiter_v25"].BoundBox
    pm_bb = probe_mesh.BoundBox
    fan_bb = shapes["Ref_2510_Axial_Fan"].BoundBox

    val = {
        "datums_mm": {
            "X_FIL": X_FIL,
            "Y_FIL": Y_FIL,
            "Z_NOZZLE": Z_NOZZLE,
            "Z_MOUNT_TOP": Z_MOUNT_TOP,
        },
        "key_measurements_mm": {
            "bambu_bbox": {
                "x": [round(bambu_bb.XMin, 2), round(bambu_bb.XMax, 2)],
                "y": [round(bambu_bb.YMin, 2), round(bambu_bb.YMax, 2)],
                "z": [round(bambu_bb.ZMin, 2), round(bambu_bb.ZMax, 2)],
            },
            "eddy_bare_bbox": {
                "x": [round(eddy_bb.XMin, 2), round(eddy_bb.XMax, 2)],
                "y": [round(eddy_bb.YMin, 2), round(eddy_bb.YMax, 2)],
                "z": [round(eddy_bb.ZMin, 2), round(eddy_bb.ZMax, 2)],
            },
            "probe_mount_bbox": {
                "x": [round(pm_bb.XMin, 2), round(pm_bb.XMax, 2)],
                "y": [round(pm_bb.YMin, 2), round(pm_bb.YMax, 2)],
                "z": [round(pm_bb.ZMin, 2), round(pm_bb.ZMax, 2)],
            },
            "orbiter_bbox": {
                "x": [round(orb_bb.XMin, 2), round(orb_bb.XMax, 2)],
                "y": [round(orb_bb.YMin, 2), round(orb_bb.YMax, 2)],
                "z": [round(orb_bb.ZMin, 2), round(orb_bb.ZMax, 2)],
            },
            "axial_2510_z": [round(fan_bb.ZMin, 2), round(fan_bb.ZMax, 2)],
            "eddy_coil_above_nozzle_mm": round(eddy_bb.ZMin - Z_NOZZLE, 2),
            "eddy_pcb_to_bambu_gap_y_mm": round(3.50 - bambu_bb.YMax, 2),
            "eddy_coil_to_bambu_gap_y_mm": round(eddy_bb.YMin - bambu_bb.YMax, 2),
            "bambu_to_blank_mount_gap_z_mm": round(shapes["DD_Blank_Hotend_Mount"].BoundBox.ZMin - bambu_bb.ZMax, 2),
        },
        "overlaps_mm3": {
            "bambu_vs_left_duct": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["DD_4010_Fan_Mount_Left"]),
            "bambu_vs_right_duct": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["DD_4010_Fan_Mount_Right"]),
            "bambu_vs_faceplate": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["DD_4010_Front_Mount_Low"]),
            "bambu_vs_2510": fast_overlap_vol(shapes["Ref_Bambu_X1C_Hotend"], shapes["Ref_2510_Axial_Fan"]),
            "eddy_vs_carrier": fast_overlap_vol(shapes["Ref_BTT_Eddy_Duo_BarePCB"], shapes["Chariot_Main_Carriage"]),
            "eddy_vs_front_plate": fast_overlap_vol(shapes["Ref_BTT_Eddy_Duo_BarePCB"], shapes["Chariot_Front_Plate"]),
            "orbiter_vs_mount": fast_overlap_vol(shapes["Ref_Orbiter_v25"], shapes["DD_Blank_Hotend_Mount"]),
        },
    }
    (OUT_DIR / "validation.json").write_text(json.dumps(val, indent=2), encoding="utf-8")
    print(json.dumps(val, indent=2), flush=True)

    render_assembly_preview(shapes, probe_mesh, OUT_DIR / "Assembly_preview.png")
    App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
