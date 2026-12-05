# AD5M Voron Chariot + DownDraft 4010 Clean CAD Project `R2` (`AD5M_Chariot_DownDraft_R2`)

> **Physical status:** **CAD layout / clean inspection project only (2026-12-05).** Replaces the bare Eddy PCB reference from `R1` with the official **cased BTT Eddy Duo** (`EDDY_official.step` outer case solid) mated front-foot-first against the user-pinned faces on `Chariot_Probe_Mount_Generic`.
> **Hotend CAD caveat:** Clearance checks use the nominal Bambu X1/P1 hotend STEP (`reference/Bambu_X1_hotend_CAD/`, scaled to `47.50 mm` TZ 2.0 height). No TZ 2.0 clone STEP is in this repository.

## 1. Files

| File | Description |
| --- | --- |
| [`AD5M_Chariot_DownDraft_4010_R2.FCStd`](AD5M_Chariot_DownDraft_4010_R2.FCStd) | Clean 4-group FreeCAD project with cased `Ref_BTT_Eddy_Duo_Cased` mated to `Chariot_Probe_Mount_Generic` |
| [`AD5M_Chariot_DownDraft_4010_R2_Assembly.step`](AD5M_Chariot_DownDraft_4010_R2_Assembly.step) | Lean combined STEP (includes `Ref_BTT_Eddy_Duo_Cased`, excludes PCB SMD clutter) |
| [`parts/`](parts/) | Individual `.step` solids for the 4 core DownDraft 4010 printed parts + `Ref_BTT_Eddy_Duo_Cased.step` |
| [`Assembly_preview.png`](Assembly_preview.png) | 3-panel YZ center cut, zoomed Eddy foot interface, and front envelope preview |
| [`validation.json`](validation.json) | Automated bounding-box, Eddy coil height, thermal gap, and overlap report |

## 2. Cased Eddy Duo Fit Verification (`validation.json`)

- **Mating alignment:** M3 holes coaxial with `Chariot_Probe_Mount_Generic` (`X = ±5.25 mm`, `Z = 332.830 mm`); upper front face flush at `Y = -2.50 mm`; 45° foot ramp parallel to Pin `#1` (`0.54 mm` normal clearance); front foot face (`Y = +0.50 mm`) parallel to Pin `#2` (`Y = +1.00 mm`, `0.50 mm` clearance).
- **Coil height above nozzle:** **`2.19 mm`** (`Z = 309.93 mm` vs. `Z_nozzle = 307.74 mm`) — right in the `2.0–2.5 mm` target band.
- **Hotend-to-Eddy spacing:** `9.35 mm` air gap from the rear of the Bambu/TZ 2.0 heatsink (`Y = -27.15 mm`) to the cased Eddy back (`Y = -17.80 mm`) — enough room to add a clean thermal baffle wall in front of the Eddy case so zero 2510 heatsink exhaust hits the case.
- **Overlaps (cased Eddy vs. all neighbors):** `0.0000 mm³` against `Chariot_Main_Carriage` (`0.67 mm` min), `Chariot_Front_Plate` (`0.62 mm` min), `DD_4010_Fan_Mount_Left` (`4.27 mm` min), `DD_4010_Fan_Mount_Right` (`4.23 mm` min), and `Ref_Bambu_X1C_Hotend` (`9.35 mm` min).

## 3. Attribution & Builder

- Upstream **Voron Chariot** (`VoronDesign/voron-chariot`) and **Voron DownDraft** (`VoronDesign/voron-downdraft`): GPL-3.0; BTT Eddy official STEP (`outputs/Eddy_Duo_BambuMod_mount_R1/EDDY_official.step`).
- Builder: [`scripts/cad/chariot_downdraft_r1/build_chariot_downdraft_r2.py`](../../scripts/cad/chariot_downdraft_r1/build_chariot_downdraft_r2.py).
