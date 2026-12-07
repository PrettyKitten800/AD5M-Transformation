# AD5M Chariot + Voron DownDraft 4010 — Monolithic `TZ 2.0` + Rigid Right-Side `EBB42` Mount (`R9`)

**Status:** CAD-validated watertight 1-solid print-ready STL/STEP (untested physically — verify physical fit of TZ 2.0 top fin, Orbiter v2.5 thumbscrew clearance, `M3×4.6×5.7` heatset seating, and cable routing on first dry-fit).

> **Why `R9`:** Your onboard `ADXL345` accelerometer lives on the **BTT EBB42 V1.2.1** (`[mcu head]`). `R9` eliminates all intermediate bracket joints and 2-screw PCB cantilevering by fusing a **4-standoff, box-truss-ribbed right-side (`+X`) EBB42 tower** monolithically into `DD_Bambu_TZ20_Mount_R8`—turning the hotend clamp, Chariot carriage anchor, and all four EBB42 corners into one continuous ABS/ASA structure to remove bracket whip from Input Shaper sweeps.

## Previews
![Mount R9 Print-Pose 4-View](Mount_R9_4view.png)
![Assembly R9 Seated 4-View](Assembly_R9_4view.png)

## Key Design Features (`R9`)
- **Preserves 100% of `DD_Bambu_TZ20_Mount_R8`:**
  - Keyed Bambu/TZ 2.0 neck pocket (`0°` ceramic heater facing rear `+Y`, `0.28 mm` nominal top-fin clearance).
  - `2.00 mm × 30°` top PTFE entry funnel (`Ø4.50 → Ø8.50 mm`) and unbroken top Orbiter deck at `Z = 387.667 mm`.
  - `4×` bottom-entry `M3×4.6×5.7` duct heatset pockets (`Ø4.00 × 6.00 mm`, with the `+X` rear pocket stopped cleanly blind under the tower root).
  - Twin front/rear side-entry captive DIN 562 M3 square-nut slots and `+X` SHCS stadium counterbore—with horizontal `45°` teardrops **flipped to `+Z`** for clean upright printing.
  - Unused right-rear PCB square-nut pockets plugged solid into a `13.2 mm` tall structural root while keeping the upper-right Chariot M3 carriage bolt bore (`X = +16.20, Z = 378.72`) and its full front SHCS head corridor (`0.0 mm³` obstruction) open.
- **Monolithic Right-Side (`+X`) 4-Point `EBB42 V1.2.1` Box-Truss Tower:**
  - **All 4 EBB42 corners clamped (`31.0 × 31.0 mm`):** `4×` proud `Ø5.66 mm` circular standoffs (`3.60 mm` tall, `+0.44 mm` clear of the deepest `3.16 mm` rear solder pins) with `45°` support-free print keels and stepped anti-bulge `M3×4.6×5.7` heatset pockets (`Ø4.15 mm` front `2.50 mm` → `Ø4.00 mm` rear `3.70 mm`, `6.20 mm` deep + `0.35 mm` chamfer, `1.40 mm` closed back wall).
  - **Anti-flex box-truss stiffening (tucked behind the Orbiter flange in `Y ≥ -12.20 mm`, `+1.14 mm` clear of the `LDO-36STH20` motor):**
    - `4.00 mm` thick main `YZ` spine (`X = [17.70, 21.70]`, `+1.01 mm` clear of Orbiter housing).
    - `8.00 mm` deep bottom cantilever box-beam (`X = [13.70, 21.70]`, `Z = [387.67, 392.40]`, sitting `+2.24 mm` above `Chariot_Main_Carriage`).
    - `8.00 mm` deep full-height rear vertical L-flange behind both rear standoffs.
    - `63°` diagonal truss rib from the anchored Chariot ear root up to the rear-top standoff.
    - `45°`-underside-chamfered top horizontal L-flange (support-free).
  - **Integrated CAN umbilical strain relief:** Twin `2.2 × 4.2 mm` zip-tie slots through the rear L-flange (`Z = 407.5 / 415.5 mm`) right next to the top-rear CAN/24V Molex header so umbilical motion cannot tug on the EBB42 PCB during resonance sweeps.
  - **Ergonomic & zero-interference layout:**
    - EBB42 faces `+X` outward with **CAN/24V + USB-C at top-rear** and **HE0 / FAN / TH0 at bottom**.
    - PCB spans `Y = [-29.50, +10.50]` (`+3.09 mm` finger clearance behind the Orbiter tension thumbscrew; `+1.25 mm` past `Chariot_Rail_Clamp_04i`), `Z = [389.00, 429.00]` (`5.5 mm` below Orbiter filament inlet), `X_PCB_back = +25.35 mm` (`X_max_connector = +36.69 mm` vs. right 4010 duct `+30.48 mm`).

## Print & Hardware Guide
- **File to print:** `DD_Bambu_TZ20_EBB42_Side_Mount_R9.stl` (or `DD_Bambu_TZ20_EBB42_Side_Mount_PrintPose_R9.step`), pre-oriented **upright on the trunk bottom face (`Z = 0.000 mm`)**, `51.1 × 67.0 × 79.95 mm`, `34.84 cm³`.
- **Material & slicer settings (OrcaSlicer):**
  - **Material:** ABS or ASA (or ABS-GF / ASA-CF for even higher stiffness).
  - **Strength:** `4–5` walls/perimeters, `5` top/bottom layers, `40%` gyroid or cubic infill, `0.20 mm` layer height.
  - **Supports:** **Tree / snug supports ON — build plate only** under the flat horizontal underside of the top flange (`Z = 33.1 mm`) and the rear EBB42 cantilever beam (`Z = 39.1 mm`). Block supports inside the hotend neck pocket, hotend M3 bores (`+Z` teardrops are self-supporting), and on all 4 EBB42 standoffs (`45°` keels and `45°` top flange chamfer are self-supporting).
- **Hardware:**
  - `8× M3×4.6×5.7` brass heat-set inserts (`4×` bottom-entry duct mounts + `4×` EBB42 standoffs).
  - `4× M3×8` SHCS or BHCS (all 4 EBB42 V1.2.1 corners).
  - `2×` DIN 562 M3 square nuts + `2× M3×16` SHCS/BHCS (TZ 2.0 hotend clamp).
  - `1–2×` 2.5 mm zip ties for CAN umbilical strain relief on the rear L-flange.
  - Existing DownDraft R3 ducts, faceplate, Chariot carriage bolts (`2× M3×25` upper, `2× M3×35` lower), and Orbiter v2.5 screws.
- **Klipper / Kalico note:** Re-run `SHAPER_CALIBRATE` / Shake&Tune after installing. Because the EBB42 is mounted on the `+X` face facing outward, check/set `axes_map` under `[adxl345]` if you want aligned per-axis XYZ plots (total PSD magnitude works either way, and you can verify gravity reads `~9800 mm/s²` on `+Z` via `ACCELEROMETER_QUERY`).

## Verification (`validation.json`)
- **B-Rep:** `valid = True`, `1` solid, `34,834.07 mm³`.
- **Print-pose STL (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `14,158` facets, `34,840.33 mm³` (`0.018%` delta vs. STEP), `Z = [0.0000, 79.950] mm`.
- **CAD collisions:** `0.0000 mm³` across `Ref_BTT_EBB42` (all 2,371 solids), `R9 tower (Z > 387.68)` vs. `Ref_Orbiter_v25` (all 60 solids), `LeftDuct_R3`, `RightDuct_R3`, `Chariot_Front_Plate`, `Chariot_Rail_Clamp_04i`, `Ref_2510_Axial_Fan`, `Ref_Right_4010_Blower`, `Ref_BTT_Eddy_Duo_Cased`, `Ref_Bambu_0deg`, and `EBB42` vs. all neighbors. (Carried-over `0.7445 mm³` faceplate lip interlock and `0.0484 mm³` `0.0004 mm` coplanar rear-ear touch are unchanged from Voron's stock `DD_Blank_Hotend_Mount`.)
- **Fastener cavities:** `0.0000 mm³` obstruction on upper-right Chariot M3 shaft + SHCS head corridor, right-rear duct heatset bore, and all 4 EBB42 heatset pockets (`100%` closed back wall behind all 4 inserts).
- **Physical fit disclaimer:** CAD checks verify nominal geometry against reference STEP models only; physical frame travel, wiring harness bends, TZ 2.0 clone tolerances, and printed part shrinkage must be verified during dry-fit before powered homing.

## Attribution & Reproducibility
- Derived from Voron Design DownDraft (`VoronDesign/voron-downdraft`, GPLv3) with Orbiter v2.5 (`reference/Orbiter_v2_5/`, CC BY-NC-SA) and Bambu X1/P1 hotend (`reference/Bambu_X1_hotend_CAD/`) fit references.
- **Portable builder:** `scripts/cad/chariot_downdraft_r1/build_tz20_ebb42_side_r9.py`
- **Portable renderer:** `scripts/cad/chariot_downdraft_r1/render_tz20_ebb42_side_r9.py`
