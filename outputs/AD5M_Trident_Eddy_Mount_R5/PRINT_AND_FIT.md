# AD5M Trident `Xol_Eddy_Mount_ForwardsCased_R5` — Set-Back Forwards Cased Eddy Duo Mount (`AD5M_Trident_Eddy_Mount_R5`)

Drop-in replacement Eddy Duo bracket for **`AD5M_Trident_Xol_Carriage_R4`** (`A4T` + `Xol_Carriage_R4` + full cased BTT Eddy Duo) that moves the Eddy Duo **`+17.6 mm` further back from the Bambu TZ 2.0 hotend** (`22.30 mm` Y-gap / `25.30 mm` 3D clearance vs. `4.70 mm` in `R4`) with **zero carriage reprint**, **zero extra rear bracket overhang beyond the Eddy itself**, **100% support-free upright printing**, and **unobstructed rear screw access**.

> **Physical status:** CAD single-solid B-Rep, watertight manifold STL (`trimesh` & FreeCAD verified, `Z_min = 0.0`), and all `16/16` nominal + `4×5` full-slot-travel collision checks (`0.0000 mm³`) verified (`2026-12-14`). **Not yet physically printed or fit-tested.** Hotend clearances use the nominal Bambu X1/P1 STEP (`reference/Bambu_X1_hotend_CAD/`; no TZ 2.0 clone STEP is in the repo), and physical rear Y-travel against the stock AD5M rear Z leadscrew/enclosure/drag chain must be dry-fit verified on the printer.

## Previews

![Mount R5 4-View Print Pose](Mount_preview.png)

![Mount R5 Full Assembly Cutaways & 3D Iso](Assembly_preview.png)

## How `R5` Solves Eddy Heat Soak (Compared to `R4`)

| Metric | `R4` (backwards in front of block) | **`R5` (forwards behind `MGN12H` block)** |
| :--- | :--- | :--- |
| Eddy orientation | Backwards (flat face `-Y`, coil `+Y`) | **Forwards (coil `-Y` under carriage, flat face `+Y`)** |
| Heatsink Y-gap (`Y_heatsink = -22.90`) | `4.70 mm` | **`22.30 mm` (`4.7×` further back)** |
| Heater-block Y-gap (`Y_block = -26.55`) | `8.35 mm` | **`25.95 mm` (`3.1×` further back)** |
| 3D min clearance to Bambu hotend | `4.70 mm` | **`25.30 mm`** |
| Thermal barrier between hotend & Eddy | Open air (needed bolt-on deflector) | **`Xol_Carriage_R4` + full-height `R5` stem (`Z = 344.0`) sealing the carriage center slot** |
| Probe offset (`x_offset`, `y_offset`) | `0.0`, `+21.45 mm` | **`0.0`, `≈ +39.55 mm`** |
| Height-adjustment screw access | Front (behind hotend / A4T cowling) | **Wide-open rear (`+Y`) — adjust without removing cowling** |
| Rearmost point (`Y_local`, incl. BHCS head) | `+2.80 mm` (`0 mm` past carriage) | **`+19.35 mm` (`+13.95 mm` past `Xol_Carriage_R4` rear `+5.40`)** |
| Carriage reprint required? | — | **No — bolts straight into `Xol_Carriage_R4` `#1/#3` inserts** |

## Key Mechanical Details
- **Zero carriage reprint:** Outer wings (`|X| = 9.30..20.50`, `Y = -7.85..+2.39`, `Z = 326.87..333.87`) bolt straight up into `Xol_Carriage_R4`'s native bottom `#1` & `#3` `M3×4.6×5.7` probe heat-set inserts (`X = ±16.24, Y = -2.72`) using `45°` self-supporting SHCS counterbores (`2.01 mm` solid rear radial wall behind the counterbore).
- **Full-height slot barrier & dead-flush `Face #2` mate:** Center stem (`|X| <= 9.30`, `Y = -3.31..+2.39`, `5.70 mm` thick, `Z = 326.87..344.00`) rises to `1.23 mm` below `Ref_MGN12H_X_Block` (`Z = 345.23`), sealing `Xol_Carriage_R4`'s relieved center slot against straight-through heatsink exhaust while mating dead-flush (`0.009 mm` nominal gap) against cased Eddy front `Face #2` (`Y = +2.399`).
- **Front-facing `45°` captive DIN 562 M3 square-nut dovetails:** Twin `5.00 mm` vertical M3 slots (`X = ±5.25, Z = 332.50..337.50`, centered on `nozzle + 2.50 mm`, range `noz + 0.02 .. +5.02 mm`) with drop-in top-loading dovetail channels (`5.65 -> 3.55 mm`, `2.55 mm` rear clamping wall). Because the front dovetail slot opens into `19+ mm` of open air ahead of the stem, `M3×20`, `M3×22`, and `M3×25` BHCS all clear cleanly.
- **Clean CAN plug routing:** With the Eddy flipped forwards behind `MGN12H_X_Block`, the top 4-pin JST-GH CAN plug (`10 × 4.5 × 10 mm`) rises straight up at `Y = [+12.40, +16.90]`, staying **`6.40 mm` clear behind `Ref_MGN12_X_Rail` (`Y = +6.00`)** across the entire `5.00 mm` vertical slot (both CoreXY belts run forward of the rail at `Y = -7.00`).

## Files
- **`Xol_Eddy_Mount_ForwardsCased_PrintPose_R5.stl`** — **Print this file** (single watertight 1-body STL upright on `Z = 0`, `5,176` facets, `2,507.53 mm³` FreeCAD / `2,507.56 mm³` trimesh, `41.00 × 10.24 × 17.13 mm`, `0.0087%` volume delta vs. STEP).
- `Xol_Eddy_Mount_ForwardsCased_PrintPose_R5.step` / `Xol_Eddy_Mount_ForwardsCased_AssemblyPose_R5.step` — Native STEP files.
- `Xol_Eddy_Mount_ForwardsCased_R5_Assembly.FCStd` — FreeCAD inspection assembly (`Xol_Eddy_Mount_ForwardsCased_R5`, `Xol_Carriage_R4`, `BTT_Eddy_Duo_Cased_Forwards`, `Ref_Eddy_CAN_Plug_Forwards`, `Ref_M3x20_BHCS_Pair`, `Ref_Bambu_TZ20_Hotend`, `A4T_Cowling_M3x45`, `A4T_HE_Duct_Bambu`, `Ref_MGN12H_X_Block`, `Ref_MGN12_X_Rail`).
- `validation.json` — Automated CAD solid, watertight STL, wall-thickness, nominal collision, and full-slot-travel report.

## Print Settings (OrcaSlicer)
- **Material:** **ABS or ASA** (`0.20 mm` layers, `4` walls, `40%` gyroid/cubic infill).
- **Orientation:** Already upright on `Z = 0` (`235.75 mm²` flat bed contact with `0.35 mm` anti-warp chamfer).
- **Slicer supports:** **OFF** (`100%` support-free: vertical walls, `45°` dovetails, and `45°` conical SHCS counterbore ceilings).

## Hardware & Installation Notes
- **Hardware (reuses `R4` hardware):**
  - `2× M3×8` or `M3×10` SHCS up through `#1` & `#3` wing counterbores into `Xol_Carriage_R4` `M3×4.6×5.7` inserts.
  - `2×` DIN 562 M3 square nuts (`5.4 × 5.4 × 1.8 mm`) — drop into the top of the front dovetail channels **before** bolting `Mount_R5` up onto `Xol_Carriage_R4`.
  - `2× M3×20` BHCS entering from the rear (`+Y`) through the cased Eddy Duo into the front square nuts (`19.66 mm` to full nut back -> `100%` nut engagement, `0.34 mm` spare inside the `-3.31` front face; `M3×22`/`M3×25` BHCS also fit).
- **Klipper / Kalico updates after installation:**
  - Update `[probe_eddy_ng btt_eddy]` `y_offset` to **`~39.55`** (measure exact physical nozzle-to-coil offset on the printer) and adjust `bed_mesh` `mesh_min` / `mesh_max` accordingly.
  - **Standing safety check:** Verify rear Y-axis travel by hand with motors off (Eddy BHCS head sits `+13.95 mm` behind `Xol_Carriage_R4` rear `+5.40`, i.e., `Y_local = +19.35 mm`), verify cold nozzle clearance, and run `EDDY_TAP` + thermal calibration before printing.

## Verified CAD Clearances (`validation.json`, `0.0000 mm³` across all 16 nominal + 20 slot checks)
- `Mount_R5` vs. `Xol_Carriage_R4` / `BTT_Eddy_Duo_Cased_Forwards`: `0.007 / 0.009 mm` (flush shelf & `Face #2` mate)
- `Mount_R5` vs. `Ref_MGN12H_X_Block` / `Ref_MGN12_X_Rail` / `A4T_Cowling` / `Ref_Bambu_TZ20_Hotend`: `1.23 / 8.73 / 8.75 / 15.05 mm` clear
- `BTT_Eddy_Duo_Cased_Forwards` (nom `noz + 2.5 mm`) vs. `Ref_Bambu_TZ20_Hotend` / `A4T_Cowling` / `Xol_Carriage_R4` / `Ref_MGN12H_X_Block` / `Ref_MGN12_X_Rail`: `25.30 / 19.75 / 0.65 / 2.81 / 7.04 mm` clear
- `BTT_Eddy_Duo_Cased_Forwards` at max upward slot limit (`dz = +2.52 mm`, `noz + 5.02 mm`) vs. `Ref_MGN12H_X_Block` / `Ref_MGN12_X_Rail`: `1.02 / 4.62 mm` clear
- `Ref_Eddy_CAN_Plug_Forwards` vs. `Ref_MGN12_X_Rail` across full `5.00 mm` slot: `6.40 mm` clear

## Attribution & Scripts
- Designed against [`AD5M_Trident_Xol_Carriage_R4`](../AD5M_Trident_Xol_Carriage_R4/) (derived from Armchair Heavy Industries `A4T` & `Xol-Carriage` in [`reference/a4t_xol/`](../../reference/a4t_xol/)).
- Builder: [`scripts/cad/build_trident_eddy_mount_R5.py`](../../scripts/cad/build_trident_eddy_mount_R5.py)
- Renderer: [`scripts/cad/render_trident_eddy_mount_R5.py`](../../scripts/cad/render_trident_eddy_mount_R5.py)
