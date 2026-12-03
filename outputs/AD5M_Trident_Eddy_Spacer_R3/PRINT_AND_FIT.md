# AD5M Trident Toolhead — `Xol_Eddy_Spacer` `4.00 mm` `R3` (Unified Eddy Suite `R3`)

Revised single-piece `4.00 mm` rear PCB spacer for the naked BTT Eddy Duo on `AD5M_Trident_Toolhead_R1`, unified at **`R3`** alongside [`AD5M_Trident_Eddy_Deflector_R3`](../AD5M_Trident_Eddy_Deflector_R3/) and [`AD5M_Trident_Eddy_Mount_R3`](../AD5M_Trident_Eddy_Mount_R3/).

> **Physical status:** CAD solid, watertight STL, and full SMD/mount clearance checks verified (`2026-12-03`). **Not yet physically printed or fit-tested.**

## Preview
![Xol Eddy Spacer R3 4-View](Spacer_preview.png)

## Changes from `AD5M_Trident_Toolhead_R1` Spacer
- **Full-depth open rear switch channel:** `6.00 mm` wide (`X = [-3.00, +3.00]`) × `3.40 mm` deep (`Y = -11.85 .. -8.45`) opened cleanly top-to-bottom to clear the physical rear CAN/USB slide switch and rear SMD components.
- **Smooth G1-tangent `0.60 mm` rear connecting web:** Retains a continuous `0.60 mm` (3 layers @ `0.20 mm`) web on `Y = [-8.45, -7.85]` swept with exact `R = 4.00 mm` concave tangent arcs from the underside of both M3 ears (`X = ±5.14, Z = 329.48`) straight into tangency with the slim **`Ø2.40 mm`** (`R = 1.20 mm`) circular bottom support post centered at `(0, 324.70)`—one smooth continuous toolhead path with zero re-entrant corner steps.
- **Complete edge finishing:** `r = 0.45 mm` vertical Y-corner fillets, `0.25 mm` full rear bed perimeter anti-warp chamfer, `r = 0.30 mm` front PCB-face perimeter fillets, **`0.25 mm` chamfer on bottom (bed-side) M3 holes**, and **`r = 0.25 mm` fillet on top (PCB-side) M3 holes**.
- **Unchanged datums:** Rear mating plane `Y = -7.85`, front PCB plane `Y = -11.85` (`4.00 mm` thick), `Ø3.30 mm` M3 bores at `(±5.25, 332.88)`, and upper USB-C cutout preserved identically.

## Files
- **`Xol_Eddy_Spacer_4mm_PrintPose_R3.stl`** — **Print this file** (support-free flat on `Y = -7.85 -> Z = 0`, `45,458` facets, `278.38 mm³`, watertight 1-solid manifold).
- `Xol_Eddy_Spacer_4mm_PrintPose_R3.step` / `Xol_Eddy_Spacer_4mm_AssemblyPose_R3.step` — Native STEP files.
- `validation.json` — Automated geometry, STL, and collision report (`0.0000 mm³` vs `Xol_Eddy_Mount_R3`, `0` rear Eddy SMD penetrations).

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA** (Voron standard).
- **Orientation:** Already in print pose (`Y = -7.85 -> Z = 0`, `4.00 mm` tall, `91.70 mm²` flat bed contact). The `0.60 mm` rear connecting web prints directly on the build plate as the first 3 layers—**100% support-free**.
- **Layer height:** `0.20 mm`, `3–4` walls (renders the `Ø2.40 mm` post and M3 ears solid), `100%` infill or `40%` gyroid.
