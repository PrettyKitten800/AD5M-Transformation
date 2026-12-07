# AD5M Trident `Xol_Carriage_R3` (All `M3×4.6×5.7` Heat-Set Inserts) + Backwards Cased Eddy Duo Mount (`AD5M_Trident_Xol_Carriage_R3`)

Append-only `Xol-Carriage` revision superseding [`AD5M_Trident_Xol_Carriage_R2`](../AD5M_Trident_Xol_Carriage_R2/): replaces **all 4 rear captive M3 hex-nut pockets** with uniform **`Ø4.00 mm` bores for `M3×4.6×5.7` heat-set inserts** (`9/9` bores uniform across the carriage) while mounting a **full cased BTT Eddy Duo backwards** under the already-printed **Standard-Flow Bambu A4T cowling**.

> **Physical status:** CAD B-Rep solids, watertight manifold STLs (`Z_min = 0.0`), bore audit (`0` remaining `Ø4.70 mm` Voron bores), and full collision checks (`0.0000 mm³` nominal) verified (`2026-12-07`). **Not yet physically printed or fit-tested.**

## Previews

![R3 Full Seated Assembly 4-View](Assembly_Backwards_Eddy_R3_4view.png)

![Xol Carriage R3 4-View](Xol_Carriage_R3_4view.png)

## Changes from `R2`
- **Zero hex-nut pockets on `Xol_Carriage_R3` — all 9 bores sized `Ø4.00 mm` for `M3×4.6×5.7` heat-set inserts:**
  - **Upper cowling mounts (`X = ±15.50, Y_print = -13.53`):** Rear-entry `Ø4.00 × 6.45 mm` heat-set bore (`Z = 3.00..9.45`) behind the `3.00 mm` front pull-out shoulder (`Ø3.50 mm` clearance) + preserved upstream `Ø6.30 mm` rear soldering-iron access tunnel (`Z = 9.45..20.20`).
  - **Lower cowling tabs (`X = ±16.25, Y_print = +29.77`):** Added a `+1.40 mm` rear `Ø9.00 mm` boss extension (`Z = 5.80..7.20`, extending into open air) giving a full rear-entry `Ø4.00 × 6.20 mm` heat-set bore (`Z = 1.00..7.20`) behind the `1.00 mm` front pull-out shoulder (`Ø3.50 mm` clearance) so `5.7 mm` inserts seat completely flush.
  - **Front Eddy mount bores (`X = ±15.00, Z_world = 336.50`), bottom probe bores (`X = ±16.24`), and rear top PCB boss (`X = 0.0`):** All `Ø4.00 × 6.15–6.30 mm`.
- **Preserved from `R2`:** Relieved center probe bay (`|X| ≤ 9.35 mm` + `45°` roof matching Eddy taper), shallow `4.00 mm` CAN cable channel (preserving continuous `MGN12H` structural web), outer breakaway print support, flat `Z = 0` print pose, and matching `Xol_Backwards_Eddy_Mount_R3` (`x_offset = 0.0 mm`, `y_offset ≈ +21.5 mm`, `YMax = +0.10 mm` → zero rear Y-travel loss).

## Files to Print (100% Support-Free, Already in Print Pose on `Z = 0`)

| File | Facets | Volume | Bounds (`mm`) | Watertight | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Xol_Carriage_BackwardsEddy_PrintPose_R3.stl`** | `40,072` | `22.81 cm³` | `50.06 × 65.48 × 22.00` | Yes | **Print this** (all `M3×4.6×5.7` inserts; includes outer breakaway support). |
| `Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R3.stl` | `35,404` | `21.22 cm³` | `45.26 × 65.08 × 22.00` | Yes | Main solid only (for custom slicer supports if preferred). |
| **`Xol_Backwards_Eddy_Mount_PrintPose_R3.stl`** | `13,596` | `1.23 cm³` | `38.40 × 12.00 × 5.40` | Yes | **Print this** (flat front face on `Z = 0`, 1-solid, ~5 min print). |

Native STEP files (`PrintPose` and `AssemblyPose`) and [`validation.json`](validation.json) are included.

## Print Settings & Hardware
- **Material:** **ABS or ASA** (`0.20 mm` layers, `4` walls, `40%` gyroid/cubic infill, no slicer supports).
- **Hardware:**
  - `6×` (or `9×` if populating bottom/top accessory ports) **`M3×4.6×5.7` heat-set inserts** pressed into `Xol_Carriage_R3` (`4×` rear-entry cowling mounts + `2×` front-face Eddy mount ears)
  - `2× M3×8` SHCS or BHCS (recessed into `Eddy_Mount_R3` front counterbores)
  - `2×` DIN 562 M3 square nuts (`5.4 × 5.4 × 1.8 mm`, or standard M3 hex nuts) in the sliding `Eddy_Mount_R3` vertical adjustment slots + `2× M3×20` SHCS/BHCS inserted from the rear (`+Y`) through the cased Eddy Duo
  - Existing `A4T_Cowling` `M3×45` / `M3` front bolts and `4× M3` `MGN12H` block bolts

## Attribution & Builder Scripts
- Built from upstream Armchair Heavy Industries `Xol-Carriage_MGN12H_6mm_basic_belts.step` ([`reference/a4t_xol/`](../../reference/a4t_xol/)).
- Builder: [`scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r3.py`](../../scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r3.py)
