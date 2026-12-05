"""Live builder for `DD_4010_Front_Mount_Low` heat-set insert conversion.

Converts all 4 stock Voron M3x5x4 bores (Ø4.60 x 5.00 mm incl. 0.40 mm chamfer)
to M3x4.6x5.7 brass heat-set pockets (Ø4.00 mm + 0.40 mm 45-deg entry chamfer):
  - 2x Top vertical bores (mate to DD_Bambu_TZ20_Mount): Ø4.00 x 6.30 mm deep
  - 2x Lower horizontal side bores (mate to Left/Right 4010 ducts): Ø4.00 x 6.05 mm deep

Pushes the baked, identity-placement STEP live into FreeCAD 26.3 via agent_live_sync.json.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import FreeCAD as App
import Part
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]
R2_FCSTD = REPO / "outputs" / "AD5M_Chariot_DownDraft_R2" / "AD5M_Chariot_DownDraft_4010_R2.FCStd"
DESKTOP_DIR = Path(r"C:\Users\PK800\Desktop\DownDraft_4010_CAD")
LIVE_DIR = DESKTOP_DIR / "live_parts"
SYNC_JSON = DESKTOP_DIR / "agent_live_sync.json"
SCRATCH_PNG = Path(
    r"C:\Users\PK800\.gemini\antigravity\brain\e969850e-5312-40aa-a401-680c394520c4\scratch\faceplate_m3_46_57_preview.png"
)

NEW_R = 2.00        # Ø4.00 mm pocket for M3x4.6x5.7 inserts
CHAMFER_D = 0.40    # 0.40 mm 45-deg lead-in chamfer (matches Voron stock)
TOP_DEPTH = 6.30    # +0.60 mm melt overrun below 5.7 mm insert (~1.0 mm floor remains)
SIDE_DEPTH = 6.05   # +0.35 mm melt overrun below 5.7 mm insert (100% blind inside ear)


def bake_identity(sh: Part.Shape, tag: str = "tmp") -> Part.Shape:
    tmp = LIVE_DIR / f"_tmp_bake_{tag}.step"
    sh.exportStep(str(tmp))
    baked = Part.read(str(tmp))
    tmp.unlink(missing_ok=True)
    return baked


def detect_stock_heatset_bores(fp: Part.Shape) -> list[dict]:
    """Auto-detect the 4 stock Ø4.60 mm (r=2.30) heat-set bores from the baked faceplate."""
    bores = []
    for f in fp.Faces:
        s = f.Surface
        if not isinstance(s, Part.Cylinder):
            continue
        if abs(s.Radius - 2.30) > 0.02:
            continue
        ax = s.Axis
        ctr = s.Center
        bb = f.BoundBox
        if abs(ax.z) > 0.99:
            # Top vertical bore: entry from top face Z_entry = bb.ZMax + 0.40 downward (-Z)
            z_entry = bb.ZMax + 0.40
            bores.append(
                {
                    "kind": "top",
                    "name": "Top-L" if ctr.x < 0 else "Top-R",
                    "entry": App.Vector(ctr.x, ctr.y, z_entry),
                    "inward": App.Vector(0, 0, -1),
                    "old_depth": z_entry - bb.ZMin,
                    "new_depth": TOP_DEPTH,
                }
            )
        elif abs(ax.x) > 0.99:
            # Lower horizontal side bore: entry from outer ±X face inward
            if ctr.x < 0:
                x_entry = bb.XMin - 0.40
                inward = App.Vector(1, 0, 0)
                old_depth = bb.XMax - x_entry
                name = "Bot-L"
            else:
                x_entry = bb.XMax + 0.40
                inward = App.Vector(-1, 0, 0)
                old_depth = x_entry - bb.XMin
                name = "Bot-R"
            bores.append(
                {
                    "kind": "side",
                    "name": name,
                    "entry": App.Vector(x_entry, ctr.y, ctr.z),
                    "inward": inward,
                    "old_depth": old_depth,
                    "new_depth": SIDE_DEPTH,
                }
            )
    bores.sort(key=lambda b: b["name"])
    return bores


def convert_faceplate_heatsets(fp_baked: Part.Shape) -> tuple[Part.Shape, list[dict]]:
    bores = detect_stock_heatset_bores(fp_baked)
    if len(bores) != 4:
        raise RuntimeError(f"Expected 4 stock Ø4.60 bores, found {len(bores)}: {bores}")

    # 1. Plug all 4 old Ø4.60 bores + 0.40 mm entry chamfers flush at entry faces
    plugs = []
    for b in bores:
        p0 = b["entry"]
        d = b["inward"]
        # Main bore plug (r=2.33 so it cleanly overlaps r=2.30 cylinder wall, flush at p0)
        plugs.append(Part.makeCylinder(2.33, b["old_depth"] + 0.15, p0, d))
        # Chamfer plug (r=2.73 at entry plane p0 tapering to r=2.33 at depth 0.42 mm)
        plugs.append(Part.makeCone(2.73, 2.33, 0.42, p0, d))
    body = fp_baked.fuse(Part.makeCompound(plugs))

    # 2. Cut new Ø4.00 mm pockets + 0.40 mm 45-deg entry chamfers
    cuts = []
    for b in bores:
        p0 = b["entry"]
        d = b["inward"]
        # Extend slightly outward (-0.50 mm) so the entry opening cuts cleanly with no coplanar sliver
        cuts.append(Part.makeCylinder(NEW_R, b["new_depth"] + 0.50, p0 - d * 0.50, d))
        # 45-deg entry chamfer: radius (NEW_R + CHAMFER_D + 0.50) at p0 - 0.50*d -> NEW_R at p0 + CHAMFER_D*d
        cuts.append(
            Part.makeCone(
                NEW_R + CHAMFER_D + 0.50,
                NEW_R,
                CHAMFER_D + 0.50,
                p0 - d * 0.50,
                d,
            )
        )
    result = body.cut(Part.makeCompound(cuts))

    try:
        cleaned = result.removeSplitter()
        if cleaned.isValid() and len(cleaned.Solids) == 1:
            result = cleaned
    except Exception:
        pass

    return bake_identity(result, "faceplate_m3_46_57"), bores


def main() -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)

    doc = App.openDocument(str(R2_FCSTD))
    fp_stock = bake_identity(doc.getObject("DD_4010_Front_Mount_Low").Shape.copy(), "fp_stock")
    rd = doc.getObject("DD_4010_Fan_Mount_Right").Shape.copy()
    cfp = doc.getObject("Chariot_Front_Plate").Shape.copy()
    fan = doc.getObject("Ref_2510_Axial_Fan").Shape.copy()
    bambu_0deg = bake_identity(doc.getObject("Ref_Bambu_X1C_Hotend").Shape.copy(), "bambu")
    App.closeDocument(doc.Name)

    ld_relieved = Part.read(str(LIVE_DIR / "DD_4010_Fan_Mount_Left_LIVE.step"))
    tz_mount = Part.read(str(LIVE_DIR / "DD_Bambu_TZ20_Mount_LIVE.step"))

    print("Converting 4x heat-set bores on DD_4010_Front_Mount_Low to M3x4.6x5.7...", flush=True)
    fp_new, bores = convert_faceplate_heatsets(fp_stock)

    # Validation
    bb_old, bb_new = fp_stock.BoundBox, fp_new.BoundBox
    bb_diff = max(
        abs(bb_old.XMin - bb_new.XMin),
        abs(bb_old.XMax - bb_new.XMax),
        abs(bb_old.YMin - bb_new.YMin),
        abs(bb_old.YMax - bb_new.YMax),
        abs(bb_old.ZMin - bb_new.ZMin),
        abs(bb_old.ZMax - bb_new.ZMax),
    )
    low_z_faces = sum(1 for f in fp_new.Faces if f.BoundBox.ZMin < 305.0)
    r230_left = [f for f in fp_new.Faces if isinstance(f.Surface, Part.Cylinder) and abs(f.Surface.Radius - 2.30) < 0.02]
    r200_bores = [
        f
        for f in fp_new.Faces
        if isinstance(f.Surface, Part.Cylinder)
        and abs(f.Surface.Radius - 2.00) < 0.02
        and (abs(f.Surface.Axis.z) > 0.99 or abs(f.Surface.Axis.x) > 0.99)
    ]

    print(f"  valid={fp_new.isValid()} solids={len(fp_new.Solids)} vol_old={fp_stock.Volume:.2f} vol_new={fp_new.Volume:.2f} mm^3", flush=True)
    print(f"  bbox_max_diff={bb_diff:.6f} mm | low_z_faces={low_z_faces}", flush=True)
    print(f"  remaining Ø4.60 bores={len(r230_left)} | new Ø4.00 X/Z bores={len(r200_bores)}", flush=True)
    for b in bores:
        e = b["entry"]
        print(f"    {b['name']:5s}: entry=({e.x:+.3f}, {e.y:+.3f}, {e.z:+.3f}) old_depth={b['old_depth']:.2f} -> new Ø4.00 x {b['new_depth']:.2f} mm", flush=True)
    for i, f in enumerate(r200_bores, 1):
        s = f.Surface
        bb = f.BoundBox
        span = bb.ZLength if abs(s.Axis.z) > 0.99 else bb.XLength
        print(f"    Verified cyl #{i}: r={s.Radius:.3f} (Ø{2*s.Radius:.2f}) ax=({s.Axis.x:+.1f},{s.Axis.y:+.1f},{s.Axis.z:+.1f}) span={span:.2f} mm (+0.40 chamfer = {span+0.40:.2f} mm)")

    # Verify each new bore has an intact flat blind floor (area ≈ pi*r^2 = 12.566 mm^2)
    print("\n=== BLIND FLOOR CHECK (target pi*2^2 = 12.57 mm^2) ===")
    for b in bores:
        floor_pt = b["entry"] + b["inward"] * b["new_depth"]
        matches = []
        for f in fp_new.Faces:
            if isinstance(f.Surface, Part.Plane):
                c = f.CenterOfMass
                if (c - floor_pt).Length < 0.25:
                    matches.append((f.Area, c))
        if matches:
            area, c = matches[0]
            print(f"  {b['name']:5s}: blind floor area = {area:.2f} mm^2 (100% intact={abs(area - 12.5664) < 0.05})")
        else:
            print(f"  {b['name']:5s}: NO blind floor found (bore broke through!)")

    print("\n=== COLLISION CHECKS (Stock vs New Faceplate) ===", flush=True)
    for label, sh in [
        ("DD_Bambu_TZ20_Mount", tz_mount),
        ("LeftDuct_relieved", ld_relieved),
        ("RightDuct", rd),
        ("Chariot_Front_Plate", cfp),
        ("Ref_2510_Axial_Fan", fan),
        ("Ref_Bambu_0deg", bambu_0deg),
    ]:
        v_old = fp_stock.common(sh).Volume
        v_new = fp_new.common(sh).Volume
        print(f"  vs {label:22s}: stock={v_old:.4f} -> new={v_new:.4f} mm^3", flush=True)

    # Export LIVE STEP & update agent_live_sync.json
    fp_step = LIVE_DIR / "DD_4010_Front_Mount_Low_LIVE.step"
    fp_new.exportStep(str(fp_step))

    manifest = {
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "note": "Live update: DD_4010_Front_Mount_Low 4x heat-set bores converted to M3x4.6x5.7 (Ø4.00 x 6.30 top / 6.05 side)",
        "parts": [
            {
                "match_prefix": "DD_4010_Front_Mount_Low",
                "object_name": "DD_4010_Front_Mount_Low",
                "label": "DD_4010_Front_Mount_Low (M3x4.6x5.7 LIVE)",
                "shape_path": str(fp_step),
                "color": [0.88, 0.24, 0.24],
            }
        ],
    }
    SYNC_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nPushed LIVE update to {SYNC_JSON}", flush=True)

    # Render zoomed cross-section preview PNG for visual inspection
    W, H = 1100, 560
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)
    panels = [
        ("Top 2 Bores: XZ Cut at Y = -52.20 (Ø4.00 x 6.30)", "XZ", -52.203, (-22, 22), (370, 391), (20, 35, 535, 535)),
        ("Lower 2 Bores: XY Cut at Z = 314.87 (Ø4.00 x 6.05)", "XY", 314.871, (-32, 32), (-68, -48), (565, 35, 1080, 535)),
    ]
    for title, plane, cut_val, ulim, vlim, rect in panels:
        x0, y0, x1, y1 = rect
        draw.rectangle([x0, y0, x1, y1], fill=(28, 31, 37), outline=(65, 70, 80))
        draw.text((x0 + 8, y0 - 20), title, fill=(235, 240, 245))
        u0, u1 = ulim
        v0, v1 = vlim
        sc = min((x1 - x0 - 30) / (u1 - u0), (y1 - y0 - 30) / (v1 - v0))
        ox = x0 + 15 + ((x1 - x0 - 30) - (u1 - u0) * sc) / 2
        oy = y1 - 15 - ((y1 - y0 - 30) - (v1 - v0) * sc) / 2
        to_px = lambda u, v: (ox + (u - u0) * sc, oy - (v - v0) * sc)

        axis = App.Vector(0, 1, 0) if plane == "XZ" else App.Vector(0, 0, 1)
        layers = [
            ("LeftDuct", ld_relieved, (150, 105, 235), 2),
            ("RightDuct", rd, (150, 105, 235), 2),
            ("TZ20_Mount", tz_mount, (245, 200, 65), 2),
            ("Stock_FP", fp_stock, (110, 115, 125), 1),
            ("New_FP", fp_new, (255, 85, 85), 2),
        ]
        for _, sh, col, lw in layers:
            for w in sh.slice(axis, cut_val):
                pts = w.discretize(Deflection=0.10)
                if len(pts) >= 2:
                    xy = [to_px(p.x, p.z if plane == "XZ" else p.y) for p in pts]
                    draw.line(xy, fill=col, width=lw)
        draw.text((x0 + 10, y1 - 22), "Gray=old Ø4.60 | Red=new Ø4.00 | Yellow=TZ20 Mount | Purple=4010 Ducts", fill=(195, 200, 210))

    img.save(str(SCRATCH_PNG))
    print(f"Saved scratch preview: {SCRATCH_PNG}", flush=True)


if __name__ == "__main__":
    main()
