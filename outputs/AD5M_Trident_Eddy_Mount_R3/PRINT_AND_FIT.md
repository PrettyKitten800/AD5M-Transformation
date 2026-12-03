# AD5M Trident Toolhead — `Xol_Eddy_Mount` Inverted-T `R3` (Unified Eddy Suite `R3`)

Revised flat-faced inverted-T naked BTT Eddy Duo mount for `AD5M_Trident_Toolhead_R1` (`Xol-Carriage`), unified at **`R3`** alongside [`AD5M_Trident_Eddy_Deflector_R3`](../AD5M_Trident_Eddy_Deflector_R3/) and [`AD5M_Trident_Eddy_Spacer_R3`](../AD5M_Trident_Eddy_Spacer_R3/).

> **Physical status:** CAD solid, watertight STL, and full carriage/rail/block collision checks verified (`2026-12-03`). **Not yet physically printed or fit-tested.**

## Preview
![Xol Eddy Mount R3 4-View](Mount_preview.png)

## Changes from `AD5M_Trident_Toolhead_R1` Mount
- **`+2.00 mm` extended upward M3 slot travel:**
  - Inverted-T stem raised `Z = 336.50 -> 338.50 mm` (`4.50 mm` below `Xol_Carriage` ceiling, `6.73 mm` below steel `MGN12H` X-block at `Z = 345.23 mm`).
  - Twin M3 adjustment slots extended upward to `Z = [330.88, 335.78]` (`-2.00 / +2.90 mm` around nominal `Z = 332.88`, `4.90 mm` total vertical travel).
- **Deepened captive dovetail M3 square-nut channels:**
  - Nut seat deepened `-0.40 mm` (`Y_seat = -1.29 -> -1.69 mm`, `3.05 mm` total channel depth) and extended upward to `Z = 338.60 mm`.
  - Straight `5.60 mm` pocket over `2.05 mm` (`Y = -1.69 .. +0.36`, `+0.25 mm` slide clearance for `1.80 mm` DIN 562 M3 square nuts), topped by **`45°` support-free inward retaining lips** (`Y = +0.36 .. +1.36`, narrowing rear opening to `3.60 mm` to trap `0.95 mm` per side) with `r = 0.28 mm` filleted lip crests.
- **Unchanged datums:** Crossbar M3 bores/counterbores (`X = ±16.24, Y = -2.72`), front mating plane `Y = -7.85`, rear face `Y = +1.36`, `z_shelf = 333.876`, `z_bot = 326.876`, and `0.40 mm` bed-face chamfer preserved identically.

## Files
- **`Xol_Eddy_Mount_InvertedT_PrintPose_R3.stl`** — **Print this file** (support-free flat on `Y = -7.85 -> Z = 0`, `85,636` facets, `2,433.18 mm³`, watertight 1-solid manifold).
- `Xol_Eddy_Mount_InvertedT_PrintPose_R3.step` / `Xol_Eddy_Mount_InvertedT_AssemblyPose_R3.step` — Native STEP files.
- `validation.json` — Automated geometry, STL, and collision report (`0.0000 mm³` vs `Xol_Carriage_MGN12H`, `Ref_MGN12H_X_Block`, and `Ref_MGN12_X_Rail`).

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA** (Voron standard).
- **Orientation:** Already in print pose (`Y = -7.85 -> Z = 0`, `9.21 mm` tall, `260.24 mm²` flat bed contact). Rear `45°` dovetail nut channels face straight UP—**100% support-free**.
- **Layer height:** `0.20 mm`, `4` walls, `40%` gyroid/cubic infill.
- **Hardware:** `2×` DIN 562 M3 square nuts (`5.4 × 5.4 × 1.8 mm`, drop in from top of the dovetail channels) + `2× M3×20` BHCS through Deflector `R3` + Eddy PCB + Spacer `R3`.
