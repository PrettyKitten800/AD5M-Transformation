# AD5M Trident Toolhead — Eddy Duo Air-Deflector Cover `R2` (`AD5M_Trident_Eddy_Deflector_R2`)

> **Physical status:** **CAD & watertight mesh verified; untested physically.** Do not claim physical fit or thermal reduction until printed, test-fitted on the A4T/Xol toolhead, and verified via live `btt_eddy` / `Eddy_MCU` temperature logs.
> **Hotend CAD caveat:** All clearance checks use the nominal Bambu X1/P1 hotend STEP (`reference/Bambu_X1_hotend_CAD/`). No TZ 2.0 clone STEP is in this repository, so verify physical clearance to the TZ 2.0 heatsink, silicone sock, and M3 bolt heads during installation.

## 1. Changes from `R1`

Driven by FreeCAD 26.3 pin annotations on `R1` (`Face6` / `Face33`):
- **Removed `Ø7.70 mm` outer counterbore collars completely** to maximize front-side PCB switch clearance.
- **Shallow `~0.5 mm` spot-face counterbores** (`Y_CB_SEAT = -19.05 mm`: `0.51 mm` deep at outer rim `X = ±8.20`, `1.10 mm` at bolt center `X = ±5.25`), staying strictly inside the front chevron wall with zero rear breakthrough.
- **Slim `Ø5.30 mm` twin M3 through-posts** (`Ø3.30 mm` clearance bores, `1.00 mm` radial wall) with matching slim 45° underside support ramps.
- **Nearly 2× wider center switch corridor:** opened from `2.80 mm` (`R1`) to **`5.20 mm` wide (`X = [-2.60, +2.60]`) × `5.54 mm` deep (`Y = -19.00 .. -13.46`)**, raising minimum SMD clearance from `0.16 mm` to `0.37 mm`.

## 2. Files

| File | Description |
| --- | --- |
| [`Eddy_Duo_Air_Deflector_PrintPose_R2.stl`](Eddy_Duo_Air_Deflector_PrintPose_R2.stl) | Watertight 1-shell manifold STL (`10,990` facets, `1,848.08 mm³` / ~1.9 g ABS), pre-oriented right-side-up on `Z = 0.0` |
| [`Eddy_Duo_Air_Deflector_PrintPose_R2.step`](Eddy_Duo_Air_Deflector_PrintPose_R2.step) | Single valid BREP solid in print pose |
| [`Eddy_Duo_Air_Deflector_AssemblyPose_R2.step`](Eddy_Duo_Air_Deflector_AssemblyPose_R2.step) | Single valid BREP solid in `AD5M_Trident_Toolhead_R1` assembly coordinates |
| [`Eddy_Duo_Air_Deflector_Assembly_R2.FCStd`](Eddy_Duo_Air_Deflector_Assembly_R2.FCStd) | FreeCAD assembly with `R2` deflector, naked Eddy Duo, mount, 4 mm spacer, Bambu hotend, Xol carriage, and A4T cowling |
| [`validation.json`](validation.json) | Automated solid, mesh, SMD, bolt-head, neighbor, and `±1.5 mm` Z-slot clearance report |
| [`Deflector_preview.png`](Deflector_preview.png) / [`Assembly_preview.png`](Assembly_preview.png) | 4-view print-pose preview and assembly YZ/XY cross-sections + 3D cutaway |

## 3. Print Settings (Support-Free)

- **Material:** **ABS or ASA** (mandatory — sits `~2 mm` behind the hotend heatsink; do **not** use PLA or PETG).
- **Orientation:** Already in **right-side-up print pose** (`Z_BOT` flat on `Z = 0.0`, `38.39 mm²` base).
- **Supports:** **None.** Full-width 45° underside ramps support both slim `Ø5.30 mm` posts and both side cheeks, plus truncated 45° teardrop tops on the shallow spot-faces.
- **Brim:** Recommended **4–5 mm outer brim** for bed adhesion.
- **Walls / Layer height:** `0.20 mm` layers, `3–4` perimeters (prints solid through the `1.8–2.2 mm` chevron walls and `1.00 mm` post walls), `100%` infill.

## 4. Hardware & Installation

- **Fasteners:** **`2× M3×20` BHCS** (recommended — `1.65 mm` low-profile button head leaves `2.19 mm` clearance to the nominal Bambu heatsink rear face `Y = -22.89` and sits flush behind the `Y = -21.20` V-nose). `2× M3×20` SHCS also clear the nominal heatsink by `0.84 mm`, but BHCS gives significantly better margin for the TZ 2.0 clone.
- **Installation steps:**
  1. Power off and let the hotend cool completely.
  2. Remove the A4T cowling (4× M3 screws) to access the Eddy Duo M3 bolts (`X = ±5.25 mm`, `Z = 332.88 mm`).
  3. Unscrew the existing Eddy bolts while holding the naked PCB and `4 mm` spacer in place.
  4. Seat `Eddy_Duo_Air_Deflector_R2` flush against the front of the Eddy PCB, verifying the PCB switch sits freely inside the `5.20 × 5.54 mm` center pocket, and tighten `2× M3×20` BHCS snugly (do not over-torque against FR4).
  5. Reinstall the A4T cowling and visually confirm clearance to the TZ 2.0 heatsink, silicone sock, and M3 bolt heads.
  6. Re-verify cold nozzle-to-coil clearance (`~2.0–2.5 mm`) and run `EDDY_TAP` before printing.

## 5. Automated CAD Validation Summary (`validation.json`)

- **CAD solid:** Valid, `1` solid, `1,848.07 mm³`
- **STL mesh:** Watertight solid (`isSolid = true`, `hasNonManifolds = false`), `10,990` facets, `0.0009%` volume delta vs STEP
- **Switch corridor:** `5.20 mm` wide (`X = [-2.60, +2.60]`) × `5.54 mm` deep (`Y = -19.00 .. -13.46`), `Ø5.30 mm` slim posts
- **Collisions at nominal Z (all `0.0000 mm³`):**
  - `Ref_Bambu_X1C_Hotend`: `0.0 mm³` (`min_dist = 2.05 mm`; BHCS head clear `2.19 mm`, SHCS head clear `0.84 mm`)
  - `A4T_Cowling`: `0.0 mm³` (`min_dist = 1.65 mm`)
  - `Xol_Carriage_MGN12H`: `0.0 mm³` (`min_dist = 0.60 mm`)
  - `Xol_Eddie_Module` / `Xol_Eddy_Spacer`: `0.0 mm³` (`min_dist = 5.61 / 1.61 mm`)
  - `Ref_BTT_Eddy_Duo` (all 820 shells — PCB + front SMDs): `0` penetrations (`min_dist = 0.37 mm`)
- **Z-slot adjustment range (`dz = -1.5 mm` and `+1.5 mm`):** `0.0000 mm³` collision with `Xol_Carriage`, `A4T_Cowling`, and `Ref_Bambu_X1C_Hotend`.

## 6. Builder / Renderer

- Builder: [`scripts/cad/build_trident_eddy_deflector_R2.py`](../../scripts/cad/build_trident_eddy_deflector_R2.py)
- Renderer: [`scripts/cad/render_trident_eddy_deflector_R2.py`](../../scripts/cad/render_trident_eddy_deflector_R2.py)
