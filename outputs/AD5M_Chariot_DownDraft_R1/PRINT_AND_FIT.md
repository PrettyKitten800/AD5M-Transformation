# AD5M Voron Chariot + DownDraft 4010 Clean CAD Project (`AD5M_Chariot_DownDraft_R1`)

> **Physical status:** **CAD layout / clean inspection project only (2026-12-05).** Chariot carriage (`MGN12H 6 mm` + generic rear Eddy mount) is reported printed by the user; DownDraft 4010 parts and custom Bambu/TZ 2.0 hotend mount are not yet printed or physically fit-tested.
> **Hotend CAD caveat:** All clearance checks use the nominal Bambu X1/P1 hotend STEP (`reference/Bambu_X1_hotend_CAD/`, scaled to `47.50 mm` TZ 2.0 height). No TZ 2.0 clone STEP is in this repository.

## 1. Purpose

Lean, organized CAD workspace extracting **only the necessary parts** for a **Voron Chariot (`MGN12H 6 mm` + rear Eddy mount) + Voron DownDraft dual-4010** toolhead on the AD5M Trident gantry (replacing the 206-part `Downdraft_Toolheads.step` clutter).

## 2. Files

| File | Description |
| --- | --- |
| [`AD5M_Chariot_DownDraft_4010_R1.FCStd`](AD5M_Chariot_DownDraft_4010_R1.FCStd) | Clean FreeCAD project (`16.22 MB`) organized into 4 groups (`01_Gantry_And_Bed_Ref`, `02_Chariot_Printed`, `03_DownDraft_4010_ToPrint`, `04_Hardware_Refs`) |
| [`AD5M_Chariot_DownDraft_4010_R1_Assembly.step`](AD5M_Chariot_DownDraft_4010_R1_Assembly.step) | Lean combined STEP (`7.45 MB`, excludes high-solid PCB SMD clutter) for opening in FreeCAD, Mitcad, or any CAD tool |
| [`parts/`](parts/) | Individual clean `.step` solids for the 4 core DownDraft 4010 printed parts (`DD_4010_Fan_Mount_Left`, `DD_4010_Fan_Mount_Right`, `DD_4010_Front_Mount_Low`, `DD_Blank_Hotend_Mount`) |
| [`Assembly_preview.png`](Assembly_preview.png) | 3-panel YZ center cut + side/front envelope preview |
| [`validation.json`](validation.json) | Automated bounding-box, Eddy thermal gap, and interference summary |

## 3. Key CAD Findings (`validation.json`)

- **Datums:** Filament axis at `(X = 0.00, Y = -35.00 mm)`, nominal nozzle tip at `Z = 307.74 mm`, `DD_Blank_Hotend_Mount` top at `Z = 387.27 mm`.
- **Eddy thermal spacing (huge gain over A4T):** On `Chariot_Probe_Mount_Generic` (bolted to Chariot's rear 45° ears), the naked Eddy Duo vertical PCB sits **`30.65 mm`** behind the Bambu/TZ 2.0 heatsink (`20.30 mm` coil-to-heatsink gap) behind the `6.0 mm` ABS probe bridge, with the coil bottom **`2.80 mm` above the nozzle tip** (`Z = 310.54 mm`).
- **Three small items to address before printing `R2`:**
  1. **Rear Eddy thermal baffle:** Add a solid rear baffle wall across `Chariot_Front_Plate`'s open `22 mm` center slot (integrated into the custom TZ 2.0 hotend mount) so 100% of the 2510 exhaust vents out DownDraft's sides.
  2. **Bambu X1C vs. `LeftDuct` (`4.84 mm³` nominal touch):** The asymmetric Bambu X1C heatsink (`X = -14.25 .. +10.75 mm`) extends `3.5 mm` past `DD_4010_Fan_Mount_Left`'s inner wall (`X = -10.73 mm`). Measure actual TZ 2.0 heatsink width on hand before printing `LeftDuct`, or relieve the inner wall by ~4 mm.
  3. **Eddy top edge vs. `Chariot_Main_Carriage` (`4.91 mm³` touch):** The top tip of the upright Eddy PCB (`Z = 342.18 mm`) lightly grazes the underside bevel of `CarrierBody` (`Z = 340.73 mm`); a `1–2 mm` spacer or dropping the Eddy ~0.5 mm (to `2.3 mm` coil height) clears it cleanly.
  4. **`DD_Blank_Hotend_Mount` adaptation:** Needs the `18.42 mm` vertical drop flange for the Bambu/TZ 2.0 2-bolt pattern plus a `Ø8–10 mm` top recess for the Orbiter v2.5 PTFE guide boss (`Z = 383.58..387.27 mm`).

## 4. Attribution & Builder

- Upstream **Voron Chariot** (`VoronDesign/voron-chariot`) and **Voron DownDraft** (`VoronDesign/voron-downdraft`): GPL-3.0.
- Builder: [`scripts/cad/chariot_downdraft_r1/build_chariot_downdraft_project.py`](../../scripts/cad/chariot_downdraft_r1/build_chariot_downdraft_project.py).
