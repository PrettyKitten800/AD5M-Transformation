# AD5M Trident Toolhead — Eddy Duo Air-Deflector Cover `R3` (Unified Eddy Suite `R3`)

Drop-in thermal air-deflector shield with a **pre-modeled 1-piece breakaway roof-frame support cage** for the naked BTT Eddy Duo on `AD5M_Trident_Toolhead_R1` (`A4T` + `Xol-Carriage` + Bambu/TZ 2.0 hotend), unified at **`R3`** alongside [`AD5M_Trident_Eddy_Spacer_R3`](../AD5M_Trident_Eddy_Spacer_R3/) and [`AD5M_Trident_Eddy_Mount_R3`](../AD5M_Trident_Eddy_Mount_R3/).

> **Physical status:** CAD solid, watertight STL, and full clearance checks verified (`2026-12-03`). **Not yet physically printed or fit-tested.** Hotend clearance is checked against the nominal Bambu X1C STEP (`reference/Bambu_X1_hotend_CAD/`); no TZ 2.0 clone STEP exists in the repo, so verify physical heatsink/sock clearance on first dry-fit.

## Preview
![Deflector R3 + Breakaway Support 4-View](Deflector_preview.png)
![Unified R3 Suite Assembly Sections](Assembly_preview.png)

## Key Design Features (`R3`)
- **Chevron V-wedge airflow splitter:** `23.0 × 7.79 × 30.80 mm` (`Z = [313.20, 344.00]`, shortened `-5.0 mm` at top from `R2`), diverting front-to-back A4T heatsink exhaust left/right out the open cowling sides (`>= 1.65 mm` clear of A4T lower part-cooling ducts).
- **Coil-PCB bottom seal + split lower rear feet:** Chevron extends flush onto the top of the 90° horizontal Eddy coil PCB (`Z = 313.20` vs `ZMax = 313.18 mm`) with twin lower rear support feet (`|X| = [2.60, 9.35], Z = [313.20, 316.40]`, `3.14 mm` below the `Xol_Carriage` lower cross-rib) preserving the continuous `5.20 mm` center PCB switch corridor (`X = [-2.60, +2.60]`).
- **Slim M3 posts + shallow circular spot-faces:** `Ø5.30 mm` posts (`Ø3.30 mm` bores) with shallow `Ø5.90 mm` circular spot-faces (`Y = -19.05`, `0.51 mm` deep at outer rim, `1.10 mm` at center).
- **Side air-curtain cheeks:** `|X| = [7.65, 9.10], Z = [325.3, 336.8]` clearing `Xol_Carriage_MGN12H` across the full extended `R3` mount slot travel (`dz = -2.0 .. +2.9 mm`, `0.0000 mm³` overlap).
- **Pre-modeled 1-piece breakaway support cage (single STL):** `0.45 mm` single-perimeter roof-frame walls (`45°` anti-warp chamfered bases, center spine + outer eaves + 45°-mitered gable truss + mid cross-tie + twin upper rafters; all 90° printer-XY corners chamfered/gusseted), sitting `0.26–0.31 mm` (`1.3–1.55` layers @ `0.20 mm`) beneath the flat-on-back chevron roof with `0.0000 mm³` overlap.

## Files
- **`Eddy_Duo_Air_Deflector_PrintPose_R3.stl`** — **Print this file** (single watertight STL containing both the deflector and pre-modeled breakaway support cage flat on `Z = 0`, `12,278` facets, `2,271.90 mm³`).
- `Eddy_Duo_Air_Deflector_PrintPose_R3.step` — Combined print-pose STEP.
- `Eddy_Duo_Air_Deflector_NoSupport_PrintPose_R3.stl` / `.step` — Bare deflector archive without the breakaway support cage.
- `Eddy_Duo_Air_Deflector_AssemblyPose_R3.step` & `Eddy_Duo_Breakaway_Support_AssemblyPose_R3.step` — Assembly-pose STEPs.
- `Eddy_Duo_Suite_Assembly_R3.FCStd` — Lean FreeCAD inspection assembly (Deflector `R3`, Breakaway Support `R3`, Spacer `R3`, Mount `R3`, and `Ref_BTT_Eddy_Duo`).
- `validation.json` — Automated geometry, STL, and collision report.

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA mandatory** (sits ~2.0 mm behind hotend heatsink).
- **Orientation:** Already in flat-on-back print pose (`Y = -13.46 -> Z = 0`, `7.79 mm` tall, `195.44 mm²` total bed contact: `56.23 mm²` deflector pads + `139.21 mm²` support base).
- **Slicer supports:** **OFF** (pre-modeled breakaway cage is built into `Eddy_Duo_Air_Deflector_PrintPose_R3.stl`).
- **Layer height:** **`0.20 mm`** (matches the `0.26–0.31 mm` breakaway Z-gap so OrcaSlicer puts 1 clean air-gap layer between the cage roof and the chevron underside).
- **Wall generator:** **Arachne** (or classic with **Detect thin walls** ON) so the `0.45 mm` support blades print as crisp single-perimeter walls.
- **Walls / Infill:** `3–4` walls, `100%` or `40%` gyroid infill, no brim needed (all bed edges carry anti-warp chamfers).
- **Post-print:** Twist/snap the 1-piece breakaway cage cleanly off the underside of the chevron roof with flush cutters or needle-nose pliers.

## Fasteners & Fit Notes
- **Bolts:** **`2× M3×20` BHCS** recommended (`2.19 mm` nominal heatsink clearance; engages 100% of DIN 562 M3 square nut in [`AD5M_Trident_Eddy_Mount_R3`](../AD5M_Trident_Eddy_Mount_R3/) without protruding past `Y = +1.36`). `2× M3×20` SHCS also fits (`0.84 mm` nominal heatsink gap).
- **Validation summary (`validation.json`):** `0.0000 mm³` overlap against `Ref_Bambu_X1C_Hotend` (`2.049 mm` min), `A4T_Cowling` (`1.650 mm`), `Xol_Carriage_MGN12H` (`0.598 mm` nominal; `0.306 mm` at `dz = -2.0 mm`; `0.239 mm` at `dz = +2.9 mm`), `Xol_Eddy_Mount_R3`, `Xol_Eddy_Spacer_R3`, and all `820` `Ref_BTT_Eddy_Duo` shells.
