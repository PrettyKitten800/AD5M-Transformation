# AD5M Trident Toolhead — Eddy Duo Air-Deflector & Thermal Air-Gap Shield `R4` (for `Xol_Carriage_R4` Backwards Cased Eddy)

Bolt-on chevron air deflector and insulating dead-air thermal shield designed specifically for **`AD5M_Trident_Xol_Carriage_R4`** (`A4T` + `Xol_Carriage_R4` + `Xol_Eddy_Mount_RearCased_R4` carrying a full cased BTT Eddy Duo backwards). Bolts directly onto the existing front M3 Eddy screws with **zero carriage reprint**, **zero mount reprint**, **zero rear Y-travel loss**, and **100% support-free upright printing** (no breakaway cage).

> **Physical status:** CAD single-solid B-Rep, watertight manifold STL (`trimesh` & FreeCAD verified, `Z_min = 0.0`), and all `9/9` nominal + `4×5` full-slot-travel collision checks (`0.0000 mm³`) verified (`2026-12-14`). **Not yet physically printed or fit-tested.** Hotend clearance is checked against the nominal Bambu X1/P1 hotend STEP (`reference/Bambu_X1_hotend_CAD/`); no TZ 2.0 clone STEP exists in the repo, so verify physical heatsink, silicone sock, and wire clearance on first dry-fit.

## Previews

![Deflector R4 4-View Print Pose](Deflector_preview.png)

![Deflector R4 Full Assembly Sections & 3D Iso](Assembly_preview.png)

## How It Stops Eddy Overheating (All 3 Heat Paths)
1. **Convective heatsink exhaust splitter (`X = [-12.00, +12.00]`, `Z = [312.50, 347.50]`):**
   - Chevron V-wedge nose (`Y = -21.25 mm`, `1.90 mm` clear of Bambu heatsink fins at `Y = -22.90`, `5.30 mm` clear of heater block at `Y = -26.55`) splits front-to-back A4T heatsink exhaust left and right out the open A4T side vents (`1.15 mm` clear of the narrowest A4T lower part-cooling ducts).
   - Smooth planar front V-faces readily accept a strip of **reflective aluminum foil tape** (HVAC foil tape) for >90% IR radiant-heat rejection from the heater block and heatsink.
2. **Insulating dead-air gap (`81.2%` of Eddy front face air-gapped):**
   - Breaks direct solid heat conduction from the hot deflector into the cased Eddy housing (`1.40 mm` air gap at centerline, `0.48 mm` at Eddy outer corners).
   - Touches the flat Eddy face (`Y = -18.20`) **only** at the two teardrop-crested M3 clamping bosses (`Ø6.80 mm` with `45°` self-supporting underside ramps) and a `1.80 mm` bottom air-seal strip (`97.97 mm²` total contact vs `520.7 mm²` Eddy front face).
   - Bottom seal strip (`Z = 312.50..314.30`, `2.91 mm` above nozzle tip at nominal `noz + 2.5 mm`) blocks `100–110 °C` bed/heater-block updrafts from rising into the air gap while leaving the top (`Z = 347.50`) open as a chimney vent.
3. **Wrap-around side air-curtain cheeks (`|X| = [9.55, 12.00]`, `Y_BACK = -17.20`):**
   - Wrap `1.00 mm` past the Eddy front face (`0.50 mm` clear of Eddy flanks, `0.60 mm` clear of `Xol_Carriage_R4` front face `Y = -16.60`) so deflected exhaust jets cannot curl back behind the shield.

## Files
- **`Eddy_Duo_Air_Deflector_R4_PrintPose.stl`** — **Print this file** (single watertight 1-body STL upright on `Z = 0`, `12,264` facets, `1,452.52 mm³`, `24.00 × 4.04 × 35.00 mm`, `0.0014%` volume delta vs STEP).
- `Eddy_Duo_Air_Deflector_R4_PrintPose.step` / `Eddy_Duo_Air_Deflector_R4_AssemblyPose.step` — Native STEP files.
- `Eddy_Duo_Air_Deflector_R4_Assembly.FCStd` — FreeCAD inspection assembly with `Xol_Carriage_R4`, `Xol_Eddy_Mount_RearCased_R4`, `BTT_Eddy_Duo_Cased_Backwards`, `Ref_Bambu_TZ20_Hotend`, `A4T_Cowling_M3x45`, `A4T_HE_Duct_Bambu`, and `Ref_MGN12H_X_Block`.
- `validation.json` — Automated CAD solid, watertight STL, thermal-metric, and full-slot collision report.

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA mandatory** (sits `~1.9 mm` behind hotend heatsink and `~5.3 mm` behind heater block).
- **Orientation:** Already in upright print pose (`Z_BOT = 312.50 -> Z = 0`, `35.00 mm` tall, `42.61 mm²` flat V-beam base with `0.30 mm` anti-warp chamfer).
- **Slicer supports:** **OFF** (100% support-free: vertical chevron walls, `45°` underside boss ramps, and `45°` teardrop-crested `Ø6.00 mm` BHCS spot-faces).
- **Brim:** **Recommended: `5 mm` outer brim** (tall/thin `4.04 × 35.00 mm` upright profile; peels cleanly off the `0.30 mm` bottom chamfer).
- **Walls / Layer height / Infill:** `0.20 mm` layers, `3–4` walls (prints walls solid), `40%` gyroid infill.

## Fasteners & Clearances
- **Bolts:**
  - **Ideal:** **`2× M3×22` BHCS** — engages 100% of the DIN 562 M3 square nuts in `Xol_Eddy_Mount_RearCased_R4` while staying `0.20 mm` inside the bracket rear (`Y = +2.60` vs `+2.80`).
  - **Standard kit alternative:** **`2× M3×25` BHCS + `1×` standard `0.5 mm` M3 washer per screw** — engages 100% of the nut and stops at `Y = +5.10` (`0.30 mm` inside `Xol_Carriage_R4` rear `+5.40`, zero rear Y-travel loss).
  - **Existing hardware (dry-fit check):** Existing `2× M3×20` BHCS engages `0.95 mm` (~2 threads) of the `1.80 mm` DIN 562 square nut behind the `1.20 mm` clamping pad (`Y_CB_SEAT = -19.40`).
- **Bolt-head clearance to Bambu heatsink (`Y = -22.90`):** `M3 BHCS` head front sits at `Y = -21.05` (tucked inside the `-21.25` chevron nose, **`1.85 mm` clear** of heatsink fins). `M3 SHCS` sits at `Y = -22.40` (`0.50 mm` nominal — use BHCS).
- **Optional thermal boost:** Apply a single folded strip of **aluminum foil tape** across the two smooth front chevron faces (trimmed around the two M3 spot-faces) to reflect radiant heat from the heater block and heatsink.
- **Verified CAD clearances (`validation.json`, `0.0000 mm³` across all checks & full `5.00 mm` slot travel `dz = -2.48 .. +2.52 mm`):**
  - `BTT_Eddy_Duo_Cased_Backwards`: `0.0000 mm³` (flush rear boss & bottom-seal mate)
  - `Ref_Bambu_TZ20_Hotend`: `1.900 mm` clear
  - `A4T_Cowling_M3x45`: `1.150 mm` clear (narrowest at lower part-cooling ducts)
  - `Xol_Carriage_R4`: `0.600 mm` clear
  - `Ref_Eddy_CAN_Plug`: `1.683 mm` clear
  - `Xol_Eddy_Mount_RearCased_R4` / `MGN12H_X_Block` / `MGN12_X_Rail` / `A4T_HE_Duct`: `9.35 / 10.20 / 16.20 / 17.36 mm` clear

## Attribution & Builder Scripts
- Designed against [`AD5M_Trident_Xol_Carriage_R4`](../AD5M_Trident_Xol_Carriage_R4/) (upstream Armchair Heavy Industries `A4T` & `Xol-Carriage` in [`reference/a4t_xol/`](../../reference/a4t_xol/)).
- Builder: [`scripts/cad/build_trident_eddy_deflector_R4.py`](../../scripts/cad/build_trident_eddy_deflector_R4.py)
- Renderer: [`scripts/cad/render_trident_eddy_deflector_R4.py`](../../scripts/cad/render_trident_eddy_deflector_R4.py)
