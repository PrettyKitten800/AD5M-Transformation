# Top Percentage Rattata Mod (`TPR Mod`) — Current Toolhead Specification

Updated December 15, 2026, from the live commissioned Trident + A4T/`Xol_Carriage_R4`/`AD5M_Trident_Eddy_Mount_R5` + `EBB36 V1.2.1` hardware and the [2026-12-15 Trident Kalico snapshot](klipper/2026-12-15-trident-kalico/) on `CurbyServer`.

This page records **what is physically on the printer now**. When hardware changes, edit the table below rather than appending dated sections. The design reasoning and per-revision notes from November 6–19 are kept in [`docs/history/TOOLHEAD_SPEC_JOURNAL_2026-11.md`](docs/history/TOOLHEAD_SPEC_JOURNAL_2026-11.md). Where the journal or any older handoff disagrees with this page, this page wins.

## On the printer now

| Subsystem | Installed | Evidence |
| --- | --- | --- |
| Gantry | **`AD5M_VoronTrident_Gantry_R1`**: [`outputs/AD5M_VoronTrident_Gantry_R1/`](outputs/AD5M_VoronTrident_Gantry_R1/) (`3× 300 mm MGN12H` miniature Voron Trident CoreXY gantry, `+6.5 mm` raised, `20T` pulleys, `6 mm` GT2 belts) | Live `CurbyServer` commissioning, Dec 2026 |
| Toolhead & carriage | **`A4T` cowling + `Xol_Carriage_R4`** ([`outputs/AD5M_Trident_Toolhead_R1/`](outputs/AD5M_Trident_Toolhead_R1/), [`outputs/AD5M_Trident_Xol_Carriage_R4/`](outputs/AD5M_Trident_Xol_Carriage_R4/)); twin `24 V 4010` part-cooling blowers on `head:PA0`, `24 V 2510` hotend fan on `head:PA1` | `config/printer.cfg`, `config/extruder.cfg`; live prints |
| Extruder | **Orbiter v2.5 + LDO-36STH20-1004AHG** on the EBB36 driver: `rotation_distance: 4.69`, `run_current: 0.85`, `120 mm/s` / `6000 mm/s²` extrude-only limits, `pressure_advance: 0.025` fallback. `4.69` is verified on this printer (50 mm requested = 50 mm measured); if `rotation_distance` ever changes, set new flow = 0.95 × new value ÷ 4.69. | `config/extruder.cfg`; user |
| Hotend | **TZ 2.0 clone** (Bambu X1C-style mount, centered on `Xol_Carriage_R4`), `0.4 mm` nozzle, `Generic 3950` thermistor (`head:PA3`), heater on `head:PB13`, Kalico **MPC** control (`heater_power: 60`, `block_heat_capacity: 15.3800`) | `config/extruder.cfg`, `config/printer.cfg` |
| Travel limits & homing | **Front-right sensorless XY homing** (`SGTHRS=64`, `run_current: 0.950`, `home_current: 0.600`) to avoid rear-left umbilical/PTFE interference and hit solid front/rear physical stops. X `-12.0 .. 214.1` (right endstop `214.1`, left stall `-14.781`); Y `17.1 .. 220.4` (front endstop `17.1`, rear StallGuard stall `220.412` -> full `203.3 mm` travel). Z optical Z-max on `STOP2` (`^PG10`, `position_endstop: 223.255`, `position_max: 225.0`, `position_min: -2.0`) with post-`G28 Z` backoff to `Z215.0`. | `config/motion-check.cfg`, live `MEASURE_GANTRY_TRAVEL`, 2026-12-15 |
| Motion & input shaper | `limited_corexy` (`max_velocity: 400`, `max_accel: 15900`, `max_x_accel: 15900`, `max_y_accel: 6600`, `max_z_velocity: 40`, `max_z_accel: 300`); Kalico smooth shapers `smooth_mzv @ 74.6 Hz` (X) and `smooth_ei @ 51.0 Hz` (Y) | `config/printer.cfg`, `config/calibration.cfg` |
| Toolboard | **BTT EBB36 V1.2.1** (STM32G0B1, CAN `1 Mbps`, MCU name `head`, UUID `cc1f5c1df4ed`, rigid mount, onboard `adxl345` on `head:PB12`) — replaced EBB42 on 2026-12-13 | `config/printer.cfg`, `config/extruder.cfg` |
| Mainboard | **BTT Octopus Pro V1.1** (STM32H723), Kalico USB-to-CAN bridge on `can0` at `1 Mbps` (`stepper_z` moved from `MOTOR5` to `MOTOR0` `PF13/PF12/!PF14`/`PC4` on 2026-12-13) | `config/printer.cfg`, `config/motion-check.cfg` |
| Bed probe | **BTT Eddy Duo on CAN** (MCU name `eddy`, UUID `632e1e4d52f7`), `eddy-ng` `[probe_eddy_ng btt_eddy]`, **`x_offset: 0.0`, `y_offset: 35.0`** (35 mm behind nozzle), `tap_speed: 4.0`, `tap_threshold: 411`, `DC 15` (`0.010 mm` fit, active for homing & tap) & `DC 16` (`0.009 mm` fit); `EDDY_TAP` `0.0063 mm` stddev, `EDDY_ACCURACY` `0.005 mm` stddev at `Z = 2.0`. `[bed_mesh]` `15,53 .. 205,205` (`31 × 25` `cross_scan_mesh` @ `225 mm/s`); `[screws_tilt_adjust]` front `Y = 18.0`, rear `Y = 169.0`. | `config/eddy-duo.cfg`, `config/calibration.cfg`, live `EDDY_AUTO_SETUP` / `EDDY_TAP` / `EDDY_ACCURACY`, 2026-12-15 |
| Probe mount | **`AD5M_Trident_Eddy_Mount_R5`** (set-back forwards cased Eddy mount on `Xol_Carriage_R4`): [`outputs/AD5M_Trident_Eddy_Mount_R5/`](outputs/AD5M_Trident_Eddy_Mount_R5/). Verified zero rear gantry collision via `MEASURE_GANTRY_TRAVEL AXIS=Y` (`220.412 mm` vs prior `220.697 mm`). | User & live `MEASURE_GANTRY_TRAVEL`, 2026-12-15 |
| Firmware | **Kalico** `v2026.11.00-73-gfb4e09bc` + **eddy-ng** `v0.1-188-ga09ec8e` (+ custom `cross_scan_mesh.py` and `stall_measure.py`) on all three MCUs | [`klipper/2026-12-15-trident-kalico/`](klipper/2026-12-15-trident-kalico/) |
| Host | **Intel Linux PC** (`CurbyServer`); the Raspberry Pi 5 is retired | User, 2026-11-20 |
| Bed heater | **External 25 A ReliaBot MOSFET controlled by Octopus Pro `HE0` (`PA0`)** (installed and tested 2026-12-10; supersedes direct `BED-OUT`/`PA1` wiring). PID control tuned at `110 °C` (`Kp 71.228`, `Ki 1.153`, `Kd 1099.580`) with `max_power: 1.0`, `max_temp: 120`. Bed thermistor remains on `TB` (`PF3`). `BED-OUT`/`BED-POWER` unused. | User & live Kalico `PID_CALIBRATE`, 2026-12-10; `config/bed-heater-check.cfg` |
| Slicer | OrcaSlicer (`Moron_Tridont_TridentA4T_20261204_v2.orca_printer`, Sunlu ABS `260 °C / 100 °C`, `20 mm³/s`, arc fitting on, prime tower off) | `printer_data/config/slicer-presets/` |

All `config/` paths above are inside [`klipper/2026-12-15-trident-kalico/`](klipper/2026-12-15-trident-kalico/).

## Not yet recorded

- **Bed current:** exact cold resistance is still unmeasured, though moving bed load off Octopus Pro `BED-OUT` (10 A continuous / 12 A max) onto the external 25 A ReliaBot MOSFET (`HE0`/`PA0`) removes the board-channel current limit and allows `max_power: 1.0`. The stock `A-350GF-24-CX` PSU (`24 V / 14.6 A / 350 W`) remains the system-level power ceiling if a cold bed and hotend are ramped simultaneously.
- **EBB42 bracket on `R8`:** the `R8` CAD was checked against the EBB42 `R7` short-bridge reference, but which bracket is physically mounted is not recorded.
- **Hotend geometry in CAD:** every clearance check from `R1` to `R8` used the original Bambu X1/P1 hotend STEP in [`reference/Bambu_X1_hotend_CAD/`](reference/Bambu_X1_hotend_CAD/). No TZ 2.0 clone model is in the repository, so treat hotend clearances as nominal.

## Replaced or dropped

These are kept in the repository as history only. Do not design against them or restore them without a new user decision.

- **Dragon Burner v8 path: dropped** (user, 2026-11-20). Kept for reference: `outputs/Dragon_Burner_AD5M_Eddy_Adapter_R1/`, `outputs/Dragon_Burner_AD5M_Slim_15mm_R1/`, `outputs/Dragon_Burner_AD5M_Slim_20mm_R1/`, `reference/Dragon_Burner_v8_STLs/`, `reference/AD5M_Dragon_Burner_Adapter_1406257/`, and the `scripts/cad/*dragon_burner*` builders.
- **Inline Eddy toolhead `R1`: rejected** (user, 2026-11-11). It only works without the part-cooling fan. Rule: any probe or duct layout must keep the part-cooling blower and a working duct. The follow-up [`outputs/AD5M_toolhead_R2/`](outputs/AD5M_toolhead_R2/) was never printed.
- **Eddy wraparound drilling locator (shipped with side mounts `R3`/`R4`): do not use.** It collides with the gantry rods/belts (user report). The mounting plate itself fits; [`outputs/Eddy_Duo_nonwrap_marking_guides_R5/`](outputs/Eddy_Duo_nonwrap_marking_guides_R5/) holds the replacement marking buttons.
- **Original BambuMod housing (Printables 1574762):** replaced on the printer by the `R8` remix. [`reference/BambuMod/`](reference/BambuMod/) remains the source geometry and license record.
- **Stock AD5M feeder and motor:** replaced by the Orbiter v2.5 + LDO.
- **Bambu X1C hotend** named in earlier records: the installed hotend is a TZ 2.0 clone.
- **Eddy Duo over USB:** moved to CAN on 2026-11-15 (see the `eddy-duo.cfg.pre-can-20261115-225700` backup in `klipper/2026-11-17/config/`).
- **Raspberry Pi 5 host:** replaced by the Intel host.
- **Mainline Klipper:** replaced by Kalico + eddy-ng.
- **EBB42 V1.2.1:** used through Dec 12, then replaced on 2026-12-13 by the rigid-mounted **EBB36 V1.2.1** (`cc1f5c1df4ed`). **EBB42 Gen2 and Manta M8P V2:** considered, not used in this build.
- **BambuMod `R8` housing + `1404902` shroud `R4` + Eddy side mount `R4`:** superseded by the `AD5M_VoronTrident_Gantry_R1` + `A4T` / `Xol_Carriage_R4` / `AD5M_Trident_Eddy_Mount_R5` rebuild.

## Standing rules

- A CAD or mesh check is not a physical fit test. Record physical results only when the user reports them.
- After any nozzle, hotend, probe-mount or bed-plate change, re-verify cold nozzle clearance and run `EDDY_TAP` before printing. Do not carry `tap_adjust_z` or `position_endstop` across hardware changes blindly.
- New geometry goes in a new `outputs/<part>_R<n+1>/` folder (see [`AGENTS.md`](AGENTS.md)); the current design list is [`outputs/INDEX.md`](outputs/INDEX.md).
- Long-term direction (updated 2026-12-11): XY linear rails first, then a **single toolhead + passive hotend swapper (INDX / SwapTek style)** rather than a multi-toolhead changer; frame plan in [`docs/plans/FRAME_CONVERSION.md`](docs/plans/FRAME_CONVERSION.md).
