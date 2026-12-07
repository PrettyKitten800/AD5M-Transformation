# AD5M Trident `Xol_Carriage_R2` + Backwards Cased Eddy Duo Mount (`AD5M_Trident_Xol_Carriage_R2`)

Append-only `Xol-Carriage` revision allowing a **full cased BTT Eddy Duo** to mount **backwards** (flat mounting face forward, coil pointing rearward — matching the Chariot orientation) while reusing the already-printed **Standard-Flow Bambu A4T cowling**, `A4T_HE_Duct_Bambu`, and `A4T_Orbiter_Adapter_Xol` from [`AD5M_Trident_Toolhead_R1`](../AD5M_Trident_Toolhead_R1/).

> **Physical status:** CAD B-Rep solids, watertight manifold STLs (`Z_min = 0.0`), and full multi-part collision checks (`0.0000 mm³` nominal) verified (`2026-12-07`). **Not yet physically printed or fit-tested.**

## Previews

![Full Seated Assembly 4-View](Assembly_Backwards_Eddy_R2_4view.png)

![Xol Carriage R2 4-View](Xol_Carriage_R2_4view.png)

![Backwards Eddy Mount R2 4-View](Xol_Backwards_Eddy_Mount_R2_4view.png)

## Key Design Highlights
- **No UHF cowling reprint needed:** Relieves the `Xol_Carriage` center probe bay (`|X| ≤ 9.35 mm` with a `45°` upper chamfered roof matching the Eddy case taper) and places the backwards cased Eddy Duo at `Y = [-18.20, +0.10]` (`x_offset = 0.0 mm`, `y_offset ≈ +21.45 mm` behind the A4T Bambu nozzle).
- **Zero rear Y-travel loss:** Cased Eddy rear coil tip stops at `Y = +0.10 mm` (flush inside `Xol_Carriage`'s `Y = +5.40 mm` rear face and `MGN12_Rail`'s `Y = +6.00 mm` rear face).
- **Rear-accessible Z adjustment (without removing `A4T_Cowling`):** Two `5.0 mm` vertical M3 slots (`X = ±5.25 mm`, centered on `nozzle + 2.5 mm`) with top-loading front recessed nut channels (`5.80 × 2.10 mm`) let `2× M3×20` bolts tighten from the rear (`+Y`) straight through the BTT Eddy Duo shell.
- **Full `Xol_Carriage` stiffness preserved:** Centered `11.50 mm` CAN cable channel is recessed only `4.00 mm` (`Y = -16.60..-12.60`) with a `45°` support-free exit ramp, preserving a continuous solid structural web ahead of `MGN12H_Block` (`Y = -7.00`) and `1.30 mm` walls to the lower `MGN12H` counterbores.
- **Preserved `R1` carriage mods:** Keeps all 4 rear captive M3 hex-nut pockets (`AF = 5.85 mm`) + `Ø3.50 mm` through-bores for `A4T_Cowling`, the rear top `M3×4.6×5.7` insert bore, and the outer breakaway print support.

## Verified CAD Clearances (`validation.json`)
- `Xol_Carriage_R2` vs. `Eddy_Mount_R2`: `0.0000 mm³` (flush mate on `Y = -16.60`)
- `Xol_Carriage_R2` vs. `Ref_BTT_Eddy_Duo_Cased` (`noz + 1.5 mm` and `noz + 2.5 mm`): `0.0000 mm³` (`0.33 mm` clearance; unobstructed adjustment up to `noz + 3.1 mm`)
- `Xol_Carriage_R2` vs. `Ref_Eddy_CAN_Plug` (`10 × 4.5 × 10 mm`): `0.0000 mm³` (`0.30 mm` clearance)
- `Eddy_Mount_R2` vs. `A4T_Cowling`: `0.0000 mm³` (`2.30 mm` clearance)
- `Eddy_Mount_R2` vs. `Ref_Bambu_X1C_Hotend`: `0.0000 mm³` (`0.90 mm` clearance)
- `Ref_BTT_Eddy_Duo_Cased` (`noz + 2.5 mm`) vs. `Ref_MGN12H_X_Block`: `0.0000 mm³` (`0.33 mm` clearance)
- `Ref_BTT_Eddy_Duo_Cased` (`noz + 2.5 mm`) vs. `A4T_Cowling` / `Hotend`: `0.0000 mm³` (`4.10 mm` / `4.70 mm` clearance)

## Files to Print (100% Support-Free, Already in Print Pose on `Z = 0`)

| File | Facets | Volume | Bounds (`mm`) | Watertight | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Xol_Carriage_BackwardsEddy_PrintPose_R2.stl`** | `39,184` | `22.48 cm³` | `50.06 × 65.48 × 22.00` | Yes | **Print this** (includes outer breakaway support; flat on `Z = 0`). |
| `Xol_Carriage_BackwardsEddy_NoSupports_PrintPose_R2.stl` | `34,516` | `20.88 cm³` | `45.26 × 65.08 × 22.00` | Yes | Main solid only (for custom slicer supports if preferred). |
| **`Xol_Backwards_Eddy_Mount_PrintPose_R2.stl`** | `13,596` | `1.23 cm³` | `38.40 × 12.00 × 5.40` | Yes | **Print this** (flat front face on `Z = 0`, 1-solid, ~5 min print). |

Native STEP files (`PrintPose` and `AssemblyPose`) are also included alongside [`validation.json`](validation.json).

## Print Settings & Hardware
- **Material:** **ABS or ASA** (`0.20 mm` layers, `4` walls, `40%` gyroid/cubic infill, no slicer supports).
- **Hardware:**
  - `2× M3×4.6×5.7` heat-set inserts pressed into the front face of `Xol_Carriage_R2` at `(X = ±15.0, Z = 336.5)`
  - `2× M3×8` SHCS or BHCS (recessed into `Ø6.1 × 3.1 mm` front counterbores on `Eddy_Mount_R2`)
  - `2×` DIN 562 M3 square nuts (`5.4 × 5.4 × 1.8 mm`, sit flush inside front channels; standard M3 hex nuts also fit with `0.3 mm` protrusion / `0.60 mm` remaining clearance to hotend)
  - `2× M3×20` SHCS/BHCS inserted from the rear (`+Y`) through the cased BTT Eddy Duo into the nut channels
  - Existing `4×` M3 hex nuts + `M3×45` / `M3` cowling bolts and `4× M3` `MGN12H` block bolts from `R1`
- **Klipper `[probe_eddy_ng]` starting offsets (verify on printer):** `x_offset: 0.0`, `y_offset: 21.5` (and re-run `PROBE_EDDY_NG_CALIBRATE` / `MEASURE_GANTRY_TRAVEL` after mounting).

## Attribution & Builder Scripts
- Built from upstream Armchair Heavy Industries `Xol-Carriage_MGN12H_6mm_basic_belts.step` ([`reference/a4t_xol/`](../../reference/a4t_xol/)).
- Builder: [`scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r2.py`](../../scripts/cad/trident_toolhead_r1/build_xol_backwards_eddy_r2.py)
- Renderer: [`scripts/cad/trident_toolhead_r1/render_xol_backwards_eddy_r2.py`](../../scripts/cad/trident_toolhead_r1/render_xol_backwards_eddy_r2.py)
