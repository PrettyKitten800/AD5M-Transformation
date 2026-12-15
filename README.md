# Top Percentage Rattata Mod (`TPR Mod` / AD5M-Transformation)

Mods to turn a FlashForge AD5M into a frankenstein'd Trident-like AWD printer.

This repository is the shared file workspace for the **Top Percentage Rattata Mod** (`TPR Mod`, formerly *The Moron Tridont Project* — FlashForge AD5M conversion): build notes, hardware references, printable toolhead brackets and CAD scripts. The printer currently runs **`AD5M_VoronTrident_Gantry_R1`** (`3× MGN12H` miniature Voron Trident CoreXY gantry) with the **`A4T` + `Xol_Carriage_R4` + `AD5M_Trident_Eddy_Mount_R5`** toolhead (`y_offset: 35.0`), an Orbiter v2.5 + LDO extruder, a TZ 2.0 clone hotend, **`EBB36 V1.2.1`** and **Eddy Duo** (both on CAN), external 25 A bed MOSFET on `HE0`/`PA0`, and Kalico + `eddy-ng` on `CurbyServer`. The full table is in [CURRENT_TOOLHEAD_SPEC.md](CURRENT_TOOLHEAD_SPEC.md). A future passive hotend swapper (INDX / SwapTek style) and frame conversion are longer-term work.

## Current printable designs

| Part | Files | Status |
| --- | --- | --- |
| **Installed:** Voron Trident + `BFI-VT` CoreXY gantry | [R1](outputs/AD5M_VoronTrident_Gantry_R1/) | **On the printer** (`3× 300 mm MGN12H`, front-right homing `X -12.0..214.1`, `Y 17.1..220.4`, `limited_corexy` `400 / 15900 / 6600`, smooth shapers `74.6 / 51.0 Hz`) |
| **Installed:** Trident `A4T` + `Xol_Carriage_R4` toolhead | [Toolhead R1](outputs/AD5M_Trident_Toolhead_R1/) · [Carriage R4](outputs/AD5M_Trident_Xol_Carriage_R4/) | **On the printer** with Orbiter v2.5 + LDO, centered TZ 2.0 clone, twin `4010` blowers, and rigid-mounted `EBB36 V1.2.1` |
| **Installed:** Set-back forwards cased Eddy Duo mount | [R5](outputs/AD5M_Trident_Eddy_Mount_R5/) | **On the printer (2026-12-15)** on `Xol_Carriage_R4`: `x_offset: 0.0`, `y_offset: 35.0`, zero rear gantry collision (`220.412 mm` StallGuard stop), `EDDY_AUTO_SETUP` calibrated (`tap_speed: 4.0`, `tap_threshold: 411`, `DC 15`, `0.0063 mm` tap / `0.005 mm` scan-height stddev) |
| Superseded: BambuMod × Orbiter v2.5 housing | [R8](outputs/BambuMod_Orbiter25_Remix_R8/) | Superseded by Trident/A4T rebuild (was on printer through Nov 30). Live parametric workspace: `scripts/cad/r8_live_builder.py` |
| Superseded: recovered Printables `1404902` fan shroud | [R4](outputs/BambuMod_Orbiter25_R8_FanDuct_1404902_R4/) | Superseded by A4T toolhead |
| BambuMod × Orbiter v2.5 carriage adapter remix (Primary & Alternate) | [R1](outputs/BambuMod_Orbiter25_Remix_R1/) | History; the Primary line led to the installed `R8`. Two watertight CC BY-NC-SA 4.0 remixes replacing stock extruder mount with ±30° slanted motor + 7:30 JST-PH relief and horizontal Orbiter v2.5 `XY` shelf: **Primary** (`X_mot = 0`, hotend `-6.335 mm` right, stock `3010` fan) & **Alternate** (`X_fil = 0`, motor `+6.335 mm` left, relocated `+X` `3010` fan pod); `0.0 mm³` CAD collisions; untested physically |
| **Phase 5 Gantry:** `3× MGN12H 300 mm` miniature Voron Trident CoreXY gantry | [R1](outputs/AD5M_MGN12_Gantry_R1/) | `16` support-free ABS/ASA parts (`parts_print_pose/` pre-oriented on `Z = 0`), `0.0000 mm³` CAD interference across 75 checks; spec in [`AD5M_MGN12_GANTRY_SPEC.md`](docs/plans/AD5M_MGN12_GANTRY_SPEC.md); untested physically |
| BambuMod × Orbiter v2.5 offset-hotend progression & live workspace | [R2](outputs/BambuMod_Orbiter25_Remix_R2/)..[R8](outputs/BambuMod_Orbiter25_Remix_R8/) | Append-only revisions adding restored `3010` shroud arch + C2 B-spline cooling duct, 4 blind carriage bores, twin rear M3 hex pockets (`R6`), reinforced `R7` bosses/fillets, and live parametric workspace `R8` (`scripts/cad/r8_live_builder.py`); `R2`–`R7` are history, `R8` is installed |
| Recovered Printables `1404902` part-cooling fan shroud | [R1](outputs/BambuMod_Orbiter25_R8_FanDuct_1404902_R1/)..[R4](outputs/BambuMod_Orbiter25_R8_FanDuct_1404902_R4/) | Aligns Printables `1404902` shroud onto `R8` (`R2`), trims magnet tab rear faces flush (`R3`), and flattens all 4 pinned faces (`R4`, `26,966` facets, watertight 1-solid manifold); `R4` physically mounted & height-adjusted on printer (2026-11-19) |
| Dragon Burner (`#1406257` v11) AD5M Mode-A Rear Eddy Duo adapter | [R1](outputs/Dragon_Burner_AD5M_Eddy_Adapter_R1/) | **Dropped (2026-11-20); history only.** Centered (`x_offset = 0.0`, `y_offset = 35.0 mm` behind nozzle, `+2.5 mm` above nozzle) rear Mode-A pocket for de-shelled Eddy Duo, `26.61 mm` M3 slots (`±1.0 mm` travel), `2.7 mm` min front thermal baffle, upward USB relief channel; watertight STL verified; untested physically |
| Custom toolhead housing + inline front Eddy Duo mount (`x_offset = 0`) | [R1](outputs/AD5M_custom_toolhead_inline_eddy_R1/) | **Rejected 2026-11-11** (only works without the part-cooling fan); history only. Not installed. New custom housing (`AD5M_Custom_Housing_R1`) + inline front Eddy bracket (`Eddy_Duo_Inline_Mount_R1`); CAD & watertight mesh verified; untested physically |
| EBB42 bracket with uniform angled posts | [R7](outputs/EBB42_uniform_posts_R7/) | Revised after R5 printed successfully enough for a fit check; R7 untested physically |
| Simple central wedge EBB42 mount | [R6](outputs/EBB42_simple_wedge_R6/) | User reported printing; requires PCB-back spacers |
| **Installed:** reinforced adjustable Eddy Duo mount | [R4](outputs/Eddy_Duo_adjustable_side_mount_R4/) | **On the printer** (user-confirmed 2026-11-20), board rotated 180° on Nov 11 (coil now 28.7 mm right of the nozzle). Side-mount proposal (`x_offset ≈ 44 mm`); live rapid-scan commissioning showed right-edge magnetic drop-off beyond `X = 196 mm`, motivating inline `R1` above |

Read each part's PRINT_AND_FIT.md or PRINT_AND_INSTALL.md. Older output revisions are retained as history, including superseded placements. CAD checks do not establish installed frame, motor, nozzle or cable clearance.

## Build records

- **[Official Bill of Materials (BOM.md)](BOM.md)** — consolidated hardware, rail, belt/pulley/bearing, hotend, and printable-part BOM
- [Build log: status, timeline, BOM, test record, open issues](BUILD_LOG.md)
- [Current specification: what is on the printer now](CURRENT_TOOLHEAD_SPEC.md)
- [Toolhead design journal, November 6–19 (history)](docs/history/TOOLHEAD_SPEC_JOURNAL_2026-11.md)
- Plans: [Upgrade roadmap](docs/plans/UPGRADE_ROADMAP.md) · [Frame conversion plan (Voron Trident 300×300×300 mm)](docs/plans/FRAME_CONVERSION.md)
- History (superseded hardware; read the banner at the top of each): [Build sequence](docs/history/BUILD_SEQUENCE.md) · [Toolhead-first plan](docs/history/TOOLHEAD_FIRST.md) · [Start-here handoff](docs/history/START_HERE_AD5M.txt) · [Rebuild handoff](docs/history/AD5M_REBUILD_HANDOFF.txt) · [Controller options, Nov 2](docs/history/BTT_CONTROLLER_OPTIONS_2026-11-02.md) · [Nov 2 handoff package](docs/history/AD5M_HANDOFF_2026-11-02/)
- [Working instructions and physical test status](AGENTS.md)
- [Cloud setup and remaining connection steps](CLOUD_SETUP.md)

## CAD and references

- [Outputs index (active vs. historical revisions)](outputs/INDEX.md)
- [Portable current CAD builders/renderers](scripts/cad/)
- [Original user-supplied BambuMod housing](reference/BambuMod/)
- [X1 hotend reference](reference/Bambu_X1_hotend_CAD/)
- Historical scripts and intermediate studies: [work/](work/) (see its README) and outputs/.

Native FreeCAD Python bindings are required for builders. NumPy, Pillow, trimesh and Shapely support rendering and checks. Python package dependencies are in requirements-cloud.txt. Windows-only historical scripts are preserved; prefer scripts/cad/ in the cloud.

Large downloaded upstream archives/checkouts and machine-specific flash backups are excluded from Git. Source metadata and download links remain under reference/. No local files were deleted. This is a curated source workspace, not an automatic backup of the entire Windows Desktop.

## Useful bookmarks

- [ScanRuler by CNC Kitchen](https://scanruler.com) — browser-local 3D scan & CAD/mesh analysis (STL, PLY, OBJ, 3MF, STEP: 3D measure, surface deviation, wall thickness, feature fitting, reverse engineering).

Per-revision details for every part (including the BambuMod × Orbiter `R1`–`R8` line) are in [outputs/INDEX.md](outputs/INDEX.md) and each folder's `PRINT_AND_FIT.md`.

## GitHub and Google Drive

GitHub (this repository) is the source of truth for text, printer configs, scripts and CAD revisions. The private Google Drive folder **3D Printing → 1 - The Moron Tridont Project** holds what does not belong in a public repository or that NotebookLM reads:

| Drive subfolder | Contents |
| --- | --- |
| `NotebookLM sources` | Master Spec Google Doc plus BTT, Eddy and AD5M frame PDFs: the files NotebookLM can read |
| `Current printables` | The installed fan shroud STL (same file as `outputs/BambuMod_Orbiter25_R8_FanDuct_1404902_R4/Fan_Shroud_Recovered_PrintPose_R4.stl`) and the OrcaSlicer printer bundle |
| `CAD references` | Large upstream STEP files (Orbiter v2.5, O2Flow, Bambu X1/P1 hotend); `Dropped - Dragon Burner/` holds the abandoned path |
| `Klipper configuration snapshots` | Zipped copies of each `klipper/` snapshot with its README |
| `Backups (PRIVATE)` | Full host and Kalico archives with databases, firmware images and unredacted paths. Never commit these or share the folder. |
| `Photos` | Carriage measurement photos and test-print photos |

Each Drive snapshot zip should also be committed here in sanitized form (AGENTS.md rule 5). Other printers' references are in **3D Printing → 2 - Voron Trident & Other Printers**.

## Attribution

This repository contains mixed original and third-party content. Preserve each source's license and attribution. BambuMod-derived brackets retain the stated CC BY-NC-SA 4.0 attribution in their installation notes. The Jorge hotend is an unchanged reference with its own source/license. Do not apply a blanket license to upstream material.

## Current Klipper configuration

- **[2026-12-15 Trident Kalico snapshot](klipper/2026-12-15-trident-kalico/) — current:** Kalico `v2026.11.00-73-gfb4e09bc` + `eddy-ng` (+ `cross_scan_mesh.py`, `stall_measure.py`) on `CurbyServer` for `AD5M_VoronTrident_Gantry_R1` + `A4T` / `Xol_Carriage_R4` / `AD5M_Trident_Eddy_Mount_R5` + `EBB36 V1.2.1`; front-right homing (`X -12.0..214.1`, `Y 17.1..220.4`), `Z215.0` post-home backoff, external bed MOSFET on `HE0`/`PA0`, Eddy `y_offset: 35.0` / `tap_speed: 4.0` / `tap_threshold: 411` / `DC 15`, `[bed_mesh]` `15,53..205,205` (`31×25` @ `225 mm/s`).
- **[2026-11-19 Kalico snapshot](klipper/2026-11-19-kalico/) — superseded (pre-Trident baseline):** Kalico `v2026.11.00-73-gfb4e09bc` + eddy-ng on the Intel host; `limited_corexy`, MPC hotend control, eddy-ng Eddy on CAN (`x_offset: 28.7`), `forge-x-macros.cfg` renamed `tridont_macros.cfg`, sanitized host units and firmware provenance.
- **[2026-11-19 printer snapshot](klipper/2026-11-19/) (mainline Klipper, superseded that evening; slicer presets still current):** Live 10-file active Klipper closure (`extruder.cfg` for Orbiter v2.5 + LDO: `4.69` rotation distance, `120 mm/s` / `3000 mm/s²` E limits, `0.85` current; `printer-behavior.cfg` & `forge-x-macros.cfg` with timed bed `PREHEAT` / `CANCEL_PREHEAT` macros) and updated `Moron_Tridont_04_Corrected.orca_printer` bundle (Sunlu ABS tuned `260 °C / 100 °C / 20 mm³/s / PA 0.02`, 4 ABS process profiles).
- **[2026-11-17 printer snapshot](klipper/2026-11-17/):** Baseline configs/calibration, historical config backups, custom modules, [host services/configs](klipper/2026-11-17/host/), [Intel host migration handoff](klipper/2026-11-17/migration/), presets, and the successful Siraya ASA-GF first-layer test.
