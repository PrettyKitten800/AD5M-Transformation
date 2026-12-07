# AD5M Trident `Xol_Carriage_R4` (All `M3×4.6×5.7`) + Reshaped Rear Inverted-T Cased Eddy Mount (`AD5M_Trident_Xol_Carriage_R4`)

Append-only `Xol-Carriage` + Eddy mount revision superseding [`AD5M_Trident_Xol_Carriage_R3`](../AD5M_Trident_Xol_Carriage_R3/) and [`AD5M_Trident_Eddy_Mount_R3`](../AD5M_Trident_Eddy_Mount_R3/): drops the front crossbar bracket completely and reshapes the original inverted-T bracket to mount a **full cased BTT Eddy Duo backwards** using `Xol-Carriage`'s native bottom probe holes (`#1` & `#3` at `X = ±16.24, Y = -2.72`) mating flush against Eddy rear Face `#2` (`Y = -2.89`), while reusing the already-printed **Standard-Flow Bambu A4T cowling**.

> **Physical status:** CAD B-Rep solids, watertight manifold STLs (`Z_min = 0.0`), and all `16/16` collision checks (`0.0000 mm³`) verified (`2026-12-07`). **Not yet physically printed or fit-tested.**

## Previews

![R4 6-View Seated Mockup](Xol_Carriage_R4_Eddy_Mockup_6view.png)

![Reshaped Rear Inverted-T Bracket R4 4-View](Xol_Eddy_Mount_RearCased_R4_4view.png)

## Key Design Highlights
- **Zero front bracket — full `4.70 mm` gap to TZ 2.0 heatsink (`3.05 mm` with `M3×20` BHCS heads):** Eliminates the R2/R3 front crossbar and its `0.90 mm` heatsink fin pinch completely.
- **Native `#1` & `#3` carriage mount → Eddy Face `#2`:** Outer wings (`|X| = 9.35..20.50`, `Y = -7.85..+2.80`) bolt straight up into `Xol_Carriage_R4`'s native bottom `M3×4.6×5.7` probe inserts (`X = ±16.24, Y = -2.72`) using `45°` self-supporting SHCS counterbores; center stem (`|X| ≤ 9.35`) steps back to `Y = -2.89..+2.80` (`5.69 mm` thick) mating flush against cased Eddy rear Face `#2`.
- **Rear `45°` captive DIN 562 M3 square-nut dovetails:** Twin `5.0 mm` vertical M3 adjustment slots (`X = ±5.25`, `Z = 332.5..337.5`, centered on `nozzle + 2.5 mm`) with top-loading rear dovetail channels (`5.65 → 3.55 mm` opening, `2.54 mm` front clamp wall).
- **Zero rear Y-travel loss:** Bracket rear sits at `Y = +2.80 mm` (`2.60 mm` inside `Xol_Carriage`'s `+5.40 mm` rear face); Eddy coil tip sits at `Y = +0.10 mm` (`x_offset = 0.0 mm`, `y_offset ≈ +21.45 mm`).
- **Clean `Xol_Carriage_R4` (all `M3×4.6×5.7` heat-sets, zero hex nuts):** Removes the unused R2/R3 front-face `X = ±15.0` bores; all 7 native carriage bores (`4×` rear-entry cowling mounts w/ `+1.40 mm` rear `Ø9.0 mm` boss on lower tabs, `2×` bottom probe `#1/#3`, `1×` rear top PCB) are uniformly `Ø4.00 mm` for `M3×4.6×5.7` heat-set inserts.

## Verified CAD Clearances (`16/16` at `0.0000 mm³`, `validation.json`)
- `Xol_Carriage_R4` vs. `Rear_Eddy_Mount_R4`: `0.0000 mm³` (flush mate)
- `Rear_Eddy_Mount_R4` vs. `Ref_BTT_Eddy_Duo_Cased` (`noz + 1.5 / 2.5 / 3.5 mm`): `0.0000 mm³` (flush Face `#2` mate)
- `Rear_Eddy_Mount_R4` vs. `A4T_Cowling` / `Bambu Hotend` / `MGN12H_Block` / `MGN12_Rail`: `8.75 / 15.05 / 4.73 / 12.23 mm` clear
- `Ref_BTT_Eddy_Duo_Cased` (`noz + 2.5 mm`) vs. `A4T_Cowling` / `Bambu Hotend` / `MGN12H_Block`: `4.10 / 4.70 / 0.33 mm` clear
- `Xol_Carriage_R4` vs. `Ref_Eddy_CAN_Plug` (`10 × 4.5 × 10 mm`): `0.0000 mm³` (`0.30 mm` clear)

## Files to Print (100% Support-Free, Already in Print Pose on `Z = 0`)

| File | Facets | Volume | Bounds (`mm`) | Watertight | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Xol_Carriage_BackwardsEddy_PrintPose_R4.stl`** | `42,108` | `22.97 cm³` | `50.06 × 65.48 × 22.00` | Yes | **Print this** (all `M3×4.6×5.7` inserts; includes outer breakaway support). |
| `Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R4.stl` | `37,440` | `21.38 cm³` | `45.26 × 65.08 × 22.00` | Yes | Main solid only (for custom slicer supports if preferred). |
| **`Xol_Eddy_Mount_RearCased_PrintPose_R4.stl`** | `4,824` | `2.31 cm³` | `41.00 × 10.65 × 13.63` | Yes | **Print this** (stands upright on `Z = 0`, 1-solid, 100% support-free). |

Native STEP files, [`Xol_Carriage_R4_RearCased_Eddy.FCStd`](Xol_Carriage_R4_RearCased_Eddy.FCStd), [`Xol_Carriage_R4_Eddy_Mockup.step`](Xol_Carriage_R4_Eddy_Mockup.step), and [`validation.json`](validation.json) are included.

## Print Settings & Hardware
- **Material:** **ABS or ASA** (`0.20 mm` layers, `4` walls, `40%` gyroid/cubic infill, no slicer supports).
- **Hardware:**
  - `6×` (or `7×` with top rear PCB bore) **`M3×4.6×5.7` heat-set inserts** pressed into `Xol_Carriage_R4` (`4×` rear-entry cowling + `2×` bottom `#1/#3`)
  - `2× M3×8` or `M3×10` SHCS up through `#1` & `#3` into `Xol_Carriage_R4`
  - `2×` DIN 562 M3 square nuts (`5.4 × 5.4 × 1.8 mm`, drop into top of rear dovetails) + `2× M3×20` BHCS through cased Eddy Duo from front (`Y = -18.20`) into the rear square nuts

## Attribution & Builder Script
- Built from upstream Armchair Heavy Industries `Xol-Carriage_MGN12H_6mm_basic_belts.step` ([`reference/a4t_xol/`](../../reference/a4t_xol/)).
- Builder: [`scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r4.py`](../../scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r4.py)
