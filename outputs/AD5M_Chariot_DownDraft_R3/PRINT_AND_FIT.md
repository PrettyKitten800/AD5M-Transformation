# AD5M Chariot + Voron DownDraft 4010 — R3 Print-Ready Package

**Status:** CAD-validated print-ready revision (untested physically — verify physical fit and top-fin clearance against your TZ 2.0 hotend before final assembly).

## Files to Print (`stl/` — all pre-oriented on `Z = 0`, watertight 1-body manifolds)

| File | Print Pose (already set) | Print Size (mm) | Volume | Key Changes vs. Stock Voron DownDraft 4010 |
|---|---|---:|---:|---|
| `DD_Bambu_TZ20_Mount_R3.stl` | Top face down (upside-down, **no supports**) | `51.1 × 44.6 × 39.1` | `25.82 cm³` | Monolithic Bambu/TZ 2.0 neck pocket (`0°` heater-rear), `4× M3×4.6×5.7` top bores (`Ø4.00 × 6.00`), `2×` front/rear side-entry DIN 562 M3 square-nut slots (`0.62 mm` closed floor, `1.15 mm` divider), `+X` stadium SHCS counterbore, `R = 1.50 mm` filleted trunk corners, flattened top face |
| `DD_4010_Front_Mount_Low_R3.stl` | Front face down (**no supports**) | `61.0 × 78.4 × 16.3` | `14.77 cm³` | All `4×` stock `M3×5×4` bores converted to `M3×4.6×5.7` (`Ø4.00 × 6.30` top, `Ø4.00 × 6.05` lower sides, `+0.40 mm` entry chamfers) |
| `DD_4010_Fan_Mount_Left_R3.stl` | Rear flat face down (4010 pocket up) | `19.8 × 73.6 × 43.0` | `19.29 cm³` | Flush inner radiator relief (`X = -16.25 / -15.80`) providing `1.55–2.00 mm` clearance to asymmetric `-14.25 mm` TZ 2.0 radiator without entering the hollow 4010 airway |
| `DD_4010_Fan_Mount_Right_R3.stl` | Rear flat face down (4010 pocket up) | `19.8 × 73.6 × 43.0` | `19.26 cm³` | Stock Voron DownDraft 4010 right duct (unmodified; included as part of the complete 4-part set) |

## Print Recommendations
- **Material:** ABS or ASA (Voron structural settings: `4` walls/perimeters, `5` top/bottom layers, `40%` gyroid/grid infill, `0.20 mm` layer height, `0.40 mm` nozzle).
- **Supports:** None required on `DD_Bambu_TZ20_Mount_R3` or `DD_4010_Front_Mount_Low_R3` (the `2.30 mm` square-nut slot floor bridges cleanly upside-down). Follow standard Voron DownDraft slicing on the two 4010 ducts (rear flat face down).

## Fastener & Insert Hardware Checklist
- **`8×` M3×4.6×5.7 brass heat-set inserts:**
  - `4×` into `DD_Bambu_TZ20_Mount_R3` top duct-mount pockets (`Ø4.00 × 6.00 mm`).
  - `2×` into `DD_4010_Front_Mount_Low_R3` top vertical pockets (`Ø4.00 × 6.30 mm`, mate to `DD_Bambu_TZ20_Mount`).
  - `2×` into `DD_4010_Front_Mount_Low_R3` lower side pockets (`Ø4.00 × 6.05 mm`, mate to `Left`/`Right` 4010 ducts).
- **`2×` DIN 562 M3 square nuts** (`5.5 × 5.5 × 1.8 mm`):
  - Slide one into the front (`-Y`) slot and one into the rear (`+Y`) slot of `DD_Bambu_TZ20_Mount_R3` until each stops against the `1.15 mm` center divider (self-aligning with the M3 bores).
- **`2×` M3×16 SHCS or BHCS** (from `+X` stadium counterbore through the TZ 2.0 hotend neck into the captive square nuts).
- **Hotend orientation:** Install the TZ 2.0 at **`0°` (ceramic heater & thermistor facing rear `+Y`)** so the full `25 mm` fin stack faces the front `2510` heatsink fan and the heater stays shielded from direct heatsink blast (`9.35 mm` air gap in front of the cased BTT Eddy Duo).

## CAD Verification Summary (`validation.json`)
- All 4 B-Reps: `valid = True`, `1` solid each.
- All 4 print-pose STLs (`trimesh`): `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `ZMin = 0.000 mm`.
- **CAD collisions:** `0.0000 mm³` across all pairs (`TZ20_Mount`, `LeftDuct_relieved`, `RightDuct`, `Faceplate`, `Chariot_Front_Plate`, `Ref_2510_Axial_Fan`, `Ref_BTT_Eddy_Duo_Cased`, `Ref_Bambu_0deg`), except Voron's original `0.7445 mm³` faceplate lip interlock on `DD_Blank_Hotend_Mount`.
- **Physical test-fit reminder:** Hotend neck and top-fin clearance (`0.28 mm` nominal gap above `Z = 348.27 mm` top fin) were verified against the nominal Bambu X1/P1 STEP; test-fit your physical TZ 2.0 clone before tightening.

## Reproducibility
- Builder: `scripts/cad/chariot_downdraft_r1/build_chariot_downdraft_r3.py`
- Renderer / mesh validator: `scripts/cad/chariot_downdraft_r1/render_chariot_downdraft_r3.py`
- Combined assembly STEP: `AD5M_Chariot_DownDraft_4010_R3_Assembly.step` (`7.18 MB`)
- 4-view preview: `DownDraft_4010_R3_4view.png`
