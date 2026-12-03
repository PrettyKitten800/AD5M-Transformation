# AD5M Trident Toolhead — Front-Mounted `EBB42` Orbiter Adapter `R2` (`AD5M_Trident_EBB42_Mount_R2`)

Integrated front-mount replacement for `A4T_Orbiter_Adapter_Xol` + rear `A4T_EBB42_Mount` on `AD5M_Trident_Toolhead_R1` (`A4T` cowling + `Xol-Carriage MGN12H` + `Orbiter v2.5` + `LDO-36STH20` + `BTT EBB42 V1.2.1`). Relocates the EBB42 from behind the pancake motor to a **`12°` backward-leaning front inset** integrated directly into the Orbiter adapter plate, **reclaiming the full ~20 mm of rear Y-axis travel** without widening the toolhead in X or protruding past the `A4T_Cowling` nose.

> **Physical status:** CAD solid, watertight print-pose STL/STEP, and full neighbor/PCB collision checks verified (`2026-12-03`). **Not yet physically printed or fit-tested.** Verify physical screw engagement, `HE0` heater wire routing, and frame travel clearance on first dry-fit.

## Preview
![Mount R2 PrintPose 4-View](Mount_preview.png)
![Mount R2 Seated Assembly 4-View](Assembly_preview.png)

## Key Design Features (`R2`)
- **Reclaims ~20 mm rear Y travel, zero X penalty, zero front Y loss:**
  - Eliminates the rear motor-mounted `A4T_EBB42_Mount` completely (rearmost toolhead point is now the `LDO-36STH20` motor rear face at `Y_local = 0.00 mm`).
  - Seats `Ref_BTT_EBB42` at a **`12.0°` backward lean** (`0.500 mm` exact closest clearance to the front of `Ref_Orbiter_v25`) with the frontmost connector at `Y_local = -70.07 mm` (**`+0.79 mm` behind** the `A4T_Cowling` front nose `-70.86 mm`).
- **Simplified straight-walled native BREP (`46.000 × 40.068 × 13.814 mm`):**
  - Replaces the stock adapter's multi-faceted side walls with two single flat vertical side planes (`X = -16.668` and `X = +29.332`), `R = 2.0 mm` front / `R = 1.8 mm` rear vertical corner fillets, a clean **`45°` rear cowling/carriage clearance ramp** (`0.0000 mm³` vs. `Xol_Carriage`), and `0.40 mm` full-perimeter bed anti-warp chamfers (`1,383.8 mm²` flat bed contact).
  - Preserves the exact stock front `45°` cowling locking tongue below `Z_ADP_BOT` and all 3 chamfered vertical Orbiter mounting / PTFE pass-through bores (`Ø3.40 mm` at `X = -13.168 / +23.832`, `Ø4.40 mm` at `X = +6.332`, `Y = -38.360`).
- **Full-width rear-pin clearance bay + twin `Ø5.66 mm` circular standoffs:**
  - Recessed `40.60 mm`-wide bay (`0.30 mm` side clearance around the `40.0 mm` PCB, `3.00 mm` forward retaining cheeks with `R = 0.60 mm` tips, `3.55 mm` deep behind the PCB seat) clears the deepest `3.16 mm` rear solder pins across the full board width.
  - Twin proud **`Ø5.66 mm`** (`R = 2.83 mm`) circular standoffs at the bottom two EBB42 holes (`31.00 mm` pitch) clear all rear PCB components (`0.0000 mm³` overlap across all lower EBB42 solids) and carry `45°` support-free print-bed keels tucked strictly behind the upper rear pin zone.
- **Stepped anti-bulge `M3×4.6×5.7` heatset insert pockets:**
  - Angled normal to the `12°` standoff faces: `Ø4.15 mm` through the front `2.50 mm` standoff nose (prevents outward plastic bulge into nearby solder pins during insertion), stepping down to `Ø4.00 mm` inside the solid rear `3.80 mm` adapter plate (`6.30 mm` total depth, `0.35 mm` lead-in chamfer; `1.82 mm` bed-side / `1.29 mm` top-side minimum wall).

## Files
- **`AD5M_Trident_EBB42_Mount_PrintPose_R2.step`** — **Print this file** (or the matching watertight STL below; native BREP in upside-down flat-on-bed print pose, `1` valid solid, `11,754.27 mm³`).
- **`AD5M_Trident_EBB42_Mount_PrintPose_R2.stl`** — Watertight 1-solid manifold STL (`13,426` facets, `11,756.47 mm³`, `0.019%` delta vs. STEP, `ZMin = 0.000`).
- `AD5M_Trident_EBB42_Mount_AssemblyPose_R2.step` — Assembly-pose native STEP (in `A4T_EBB42_Mount` local frame).
- `AD5M_Trident_EBB42_Mount_Assembly_R2.FCStd` — Lean FreeCAD inspection assembly (`AD5M_Trident_EBB42_Mount_R2`, `Ref_BTT_EBB42`, `Ref_Orbiter_v25`).
- `validation.json` — Automated solid, watertight STL, wall-thickness, and collision report.

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA** (Voron standard).
- **Orientation:** Already in flat-on-bed print pose (`Z_ADP_TOP = -19.300 -> Z = 0.000`, `1,383.8 mm²` flat bed contact, `13.81 mm` tall). The `12°` front inset (`78°` walls), `45°` rear cowling bevel, `45°` locking tongue, and `45°` standoff bed keels print **100% support-free**.
- **Layer height:** `0.20 mm`, `4` walls, `40%` gyroid/cubic infill, slicer supports **OFF**.
- **Hardware:** `2× M3×4.6×5.7` brass heatset inserts (melt cleanly through the `Ø4.15 mm` nose until seated flush in the `Ø4.00 mm` rear grip zone), `2× M3×8` SHCS/BHCS through the bottom two EBB42 holes, plus existing Orbiter v2.5 mounting screws; zip-tie the CAN umbilical to the PTFE Bowden tube above the extruder.

## Attribution & Scripts
- **Derived from:** Armchair Heavy Industries `A4T_Orbiter_Adapter_Xol.step` (archived in [`reference/a4t_xol/`](../../reference/a4t_xol/)) with Orbiter v2.0/v2.5 fit reference by dr. Lorincz Robert ([`reference/Orbiter_v2_5/`](../../reference/Orbiter_v2_5/), CC BY-NC-SA).
- **Portable builder & renderer:** [`build_trident_ebb42_r2.py`](../../scripts/cad/trident_ebb42_r2/build_trident_ebb42_r2.py) / [`render_trident_ebb42_r2.py`](../../scripts/cad/trident_ebb42_r2/render_trident_ebb42_r2.py).
