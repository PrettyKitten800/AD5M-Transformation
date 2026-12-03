# AD5M Trident Toolhead — Eddy Duo Air-Deflector Cover (`AD5M_Trident_Eddy_Deflector_R1`)

> **Physical status:** **CAD & watertight mesh verified; untested physically.** Do not claim physical fit or thermal reduction until printed, test-fitted on the A4T/Xol toolhead, and verified via live `btt_eddy` / `Eddy_MCU` temperature logs.
> **Hotend CAD caveat:** All clearance checks use the nominal Bambu X1/P1 hotend STEP (`reference/Bambu_X1_hotend_CAD/`). No TZ 2.0 clone STEP is in this repository, so verify physical clearance to the TZ 2.0 heatsink and silicone sock during installation.

## 1. Purpose

Standalone **drop-in ABS/ASA air-deflector cover and thermal baffle** for the naked BTT Eddy Duo mounted in [`AD5M_Trident_Toolhead_R1`](../AD5M_Trident_Toolhead_R1/) (A4T + Xol-Carriage).

- Splits the A4T front-to-back hotend fan exhaust (`Z = 331..350 mm`) sideways (`±X`) out the open A4T cowling side gaps (`Y = -22.9..-16.6 mm`) via a full-height chevron V-wedge (`23.0 mm` wide × `34.0 mm` tall, `1.8–2.2 mm` wall).
- Shields the vertical Eddy PCB (`Z = 313.0..343.0 mm`) and top CAN connector from both hotend heatsink exhaust and lower heater-block radiant heat while preserving the existing `Xol_Eddie_Module`, `4 mm` spacer, and `y_offset`.
- Twin side air-curtain cheeks (`|X| = 7.65..9.35 mm`, `Z = 325.1..338.0 mm`) limit deflected-air recirculation behind the chevron while preserving `±1.5 mm` of vertical Eddy Z-slot travel.

## 2. Files

| File | Description |
| --- | --- |
| [`Eddy_Duo_Air_Deflector_PrintPose_R1.stl`](Eddy_Duo_Air_Deflector_PrintPose_R1.stl) | Watertight 1-shell manifold STL (`11,570` facets, `1,796.07 mm³` / ~1.9 g ABS), pre-oriented right-side-up on `Z = 0.0` |
| [`Eddy_Duo_Air_Deflector_PrintPose_R1.step`](Eddy_Duo_Air_Deflector_PrintPose_R1.step) | Single valid BREP solid in print pose |
| [`Eddy_Duo_Air_Deflector_AssemblyPose_R1.step`](Eddy_Duo_Air_Deflector_AssemblyPose_R1.step) | Single valid BREP solid in `AD5M_Trident_Toolhead_R1` assembly coordinates |
| [`Eddy_Duo_Air_Deflector_Assembly_R1.FCStd`](Eddy_Duo_Air_Deflector_Assembly_R1.FCStd) | FreeCAD assembly with deflector, naked Eddy Duo, mount, 4 mm spacer, Bambu hotend, Xol carriage, and A4T cowling |
| [`validation.json`](validation.json) | Automated solid, mesh, SMD, neighbor, and `±1.5 mm` Z-slot clearance report |
| [`Deflector_preview.png`](Deflector_preview.png) / [`Assembly_preview.png`](Assembly_preview.png) | 4-view print-pose preview and assembly YZ/XY cross-sections + 3D cutaway |

## 3. Print Settings (Support-Free)

- **Material:** **ABS or ASA** (mandatory — sits `~2 mm` behind the hotend heatsink and `~3–6 mm` behind the heater block; do **not** use PLA or PETG).
- **Orientation:** Already in **right-side-up print pose** (`Z_BOT` flat on `Z = 0.0`, `38.39 mm²` contact area).
- **Supports:** **None.** Both M3 mounting bosses and both side cheeks have full-width 45° underside ramps, and both counterbores have 45° truncated teardrop roofs.
- **Brim:** Recommended **4–5 mm outer brim** (tall `34 mm` slim part on `38.4 mm²` base) so it stays anchored on ABS/ASA beds.
- **Walls / Layer height:** `0.20 mm` layers, `3–4` perimeters (prints solid through the `1.8–2.2 mm` chevron walls), `100%` infill or `4` walls + `40%` gyroid.
- **Temporary cooling tip (if printing on this printer before installation):** Run `SET_PART_FAN_FLOOR PCT=20` for the ~8–10 minute print so `btt_eddy` stays cooler until the cover is mounted, then restore `SET_PART_FAN_FLOOR PCT=0`.

## 4. Hardware & Installation

- **Fasteners:** `2× M3×16` SHCS or BHCS (replaces shorter `M3×14` bolts because the cover adds a `2.00 mm` clamping flange at `Y = -15.46..-13.46 mm`; `Ø5.90 mm` flat-seat counterbores recess standard SHCS/BHCS heads flush inside the V-wedge).
- **Installation steps:**
  1. Power off and let the hotend cool completely.
  2. Remove the A4T cowling (4× M3 screws) to expose the front of the Eddy Duo PCB and its two M3 mounting bolts (`X = ±5.25 mm`, `Z = 332.88 mm`).
  3. Unscrew the two Eddy M3 bolts while holding the naked Eddy Duo PCB and `4 mm` spacer in place.
  4. Route the 4-pin CAN plug/wires cleanly upward or sideways out the open top behind the V-wedge (`5.55 mm` center pocket clearance).
  5. Seat `Eddy_Duo_Air_Deflector_R1` flush over the front of the Eddy PCB and tighten `2× M3×16` bolts snugly (do not over-torque against FR4). Verify the cover sits cleanly in front of the `Xol_Carriage` lower cross-rib without binding and clears the horizontal Eddy coil PCB by `~1.8 mm`.
  6. Reinstall the A4T cowling and visually verify clearance between the V-wedge nose and the rear of the TZ 2.0 heatsink & silicone sock.
  7. After reassembly, verify cold nozzle-to-coil height (`~2.0–2.5 mm`) and run `EDDY_TAP` before printing.

## 5. Automated CAD Validation Summary (`validation.json`)

- **CAD solid:** Valid, `1` solid, `1,796.05 mm³`
- **STL mesh:** Watertight solid (`isSolid = true`, `hasNonManifolds = false`), `11,570` facets, `0.001%` volume delta vs STEP
- **Collisions at nominal Z (all `0.0000 mm³`):**
  - `Ref_Bambu_X1C_Hotend`: `0.0 mm³` (`min_dist = 2.05 mm`)
  - `A4T_Cowling`: `0.0 mm³` (`min_dist = 1.65 mm`)
  - `Xol_Carriage_MGN12H`: `0.0 mm³` (`min_dist = 0.60 mm`)
  - `Xol_Eddie_Module` / `Xol_Eddy_Spacer`: `0.0 mm³` (`min_dist = 5.61 / 1.61 mm`)
  - `Ref_BTT_Eddy_Duo` (all 820 shells — PCB + front SMDs): `0` penetrations (`min_dist = 0.16 mm` to closest SMD)
- **Z-slot adjustment range (`dz = -1.5 mm` and `+1.5 mm`):** `0.0000 mm³` collision with `Xol_Carriage`, `A4T_Cowling`, and `Ref_Bambu_X1C_Hotend`.

## 6. Builder / Renderer

- Builder: [`scripts/cad/build_trident_eddy_deflector_R1.py`](../../scripts/cad/build_trident_eddy_deflector_R1.py)
- Renderer: [`scripts/cad/render_trident_eddy_deflector_R1.py`](../../scripts/cad/render_trident_eddy_deflector_R1.py)
