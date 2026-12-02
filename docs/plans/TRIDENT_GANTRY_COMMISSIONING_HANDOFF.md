# AD5M Voron Trident Gantry + A4T/Xol Toolhead — Commissioning Handoff

> **Date:** 2026-12-01  
> **Prepared for:** Local agent with direct LAN/SSH/Mainsail access to `CurbyServer` (`http://192.168.4.31`, Mainsail `:80`, Fluidd `:8080`).  
> **Physical status:** User confirmed the physical transformation (`AD5M_VoronTrident_Gantry_R1` + `AD5M_Trident_Toolhead_R1`) is **complete**, and the initial bring-up config below has been applied in Mainsail and restarted cleanly.

---

## 1. Installed Hardware & Confirmed Wiring (2026-12-01)

| Subsystem | Confirmed State | Notes |
|---|---|---|
| **Gantry** | `AD5M_VoronTrident_Gantry_R1` (`3× 300 mm MGN12H`, `+6.5 mm` raised, `20T` GT2 pulleys, `6 mm` belts) | CAD datums in [`scripts/cad/trident_gantry_r1/build_trident_gantry_r1.py`](../../scripts/cad/trident_gantry_r1/build_trident_gantry_r1.py) |
| **Toolhead** | `AD5M_Trident_Toolhead_R1` (`A4T` cowling + `Xol-Carriage MGN12H` + `Orbiter v2.5` + `A4T EBB42` rear mount + inverted-T naked `Eddy Duo` mount) | CAD datums in [`outputs/AD5M_Trident_Toolhead_R1/validation.json`](../../outputs/AD5M_Trident_Toolhead_R1/validation.json) |
| **XY Motors** | **Stock AD5M XY motors kept** (`run_current: 0.800`, `home_current: 0.600`) | New Trident rear A/B drive orientation — **verify `dir_pin` and CoreXY A/B mapping before homing** |
| **XY Endstops** | **Sensorless homing kept** (TMC2209 StallGuard, `diag_pin: ^PG15` / `^PG14`) | Re-tune `driver_SGTHRS` (was `64`) for lower-friction `MGN12H` rails |
| **Z Endstop** | Stock lower optical switch (`^PG10`, `homing_positive_dir: True`) | **Gantry raised `+6.5 mm` + A4T nozzle height changed** — old `206.473` endstop was removed |
| **Hotend** | **Unchanged** (`TZ 2.0` clone, `0.4 mm` nozzle, `48 W` heater, `Generic 3950`) | Existing Kalico MPC `SAVE_CONFIG` constants retained in `printer.cfg` |
| **Part-Cooling Fans** | **Twin `24 V 4010` blowers** on **`head:PA0` (`FAN1`)** and **`head:PA1` (`FAN2`)** | Combined via `[multi_pin part_cooling_fans]` in `printer.cfg` |
| **Hotend Fan** | **`5 V` fan** wired directly to **`5V` + `GND`** on EBB42 `RGB` header (**always-on**, `PD3` unconnected) | **Do NOT re-enable `[heater_fan hotend_fan]` on `head:PA1`**, and **never drive a fan from `PD3`** |
| **Probe** | Naked **BTT Eddy Duo** (CAN, `eddy-ng`) centered under Xol-Carriage | CAD nominal: **`x_offset: 0.0`**, **`y_offset: 14.6`** (coil behind nozzle, `~2.0 mm` above nozzle tip) |

---

## 2. Bring-Up Config Already Applied on `CurbyServer` (Baseline: `klipper/2026-11-19-kalico/`)

Kalico restarted cleanly on `CurbyServer` with these changes applied over the `2026-11-19-kalico` baseline:

1. **`extruder.cfg`**: Commented out `[heater_fan hotend_fan]` (`head:PA1` now drives the second `4010` blower; `5 V` hotend fan is always-on on RGB `5V/GND`).
2. **`printer.cfg`**:
   - Temporary safe `[printer]` bring-up limits: `max_velocity: 200`, `max_accel: 2000`, `max_x_accel: 2000`, `max_y_accel: 2000`, `max_z_velocity: 30`, `max_z_accel: 200`.
   - Replaced `[fan]` with `[multi_pin part_cooling_fans]` (`pins: head:PA0, head:PA1`) + `[fan]` (`pin: multi_pin:part_cooling_fans`).
   - Pruned stale `SAVE_CONFIG` sections (`[input_shaper]`, `[stepper_z]`, `[probe_eddy_ng btt_eddy]`); **kept** `#*# [extruder]` MPC block.
3. **`motion-check.cfg`**:
   - `rotation_distance: 40.0` on `[stepper_x]` and `[stepper_y]` (for `20T` GT2 pulleys).
   - Provisional limits: `X: 0..220` (`position_endstop: 220`, centered nozzle), `Y: 0..195` (`position_endstop: 195`, conservative for Trident `~188 mm` CAD stroke).
   - Safe short Z bring-up limit: `position_endstop: 195.0`, `position_max: 220.0`, `position_min: -0.5`; `z_stop = 190.0` in `[homing_override]`.
4. **`eddy-duo.cfg`**: `x_offset: 0.0`, `y_offset: 14.6`.
5. **`calibration.cfg`**: Updated `[bed_mesh]` (`mesh_min: 15, 25`, `mesh_max: 205, 190`) and `[screws_tilt_adjust]` (`(16,5)`, `(204,5)`, `(204,189)`, `(16,189)`).
6. **`tridont_macros.cfg`**: `variable_commissioned: False` safety lock enabled in `START_PRINT`.

---

## 3. Commissioning & Test Sequence (Run Next on `CurbyServer`)

### Step 1 — No-Motion Bus, Sensor & Fan Verification
- Confirm all 3 CAN MCUs (`mcu`, `head`, `eddy`) report online and thermistors read room temperature.
- Confirm the `5 V` hotend fan is spinning continuously.
- Run `M106 S128` → confirm **both `4010` blowers** spin smoothly; run `M107` to stop.
- Run `QUERY_ENDSTOPS` → verify `z:open` (off bottom stop) or `z:TRIGGERED` (at bottom stop).

### Step 2 — CoreXY Motor Direction & A/B Verification
Center the toolhead by hand, keep a hand on power, and run:
```gcode
STEPPER_BUZZ STEPPER=stepper_x
STEPPER_BUZZ STEPPER=stepper_y
```
- Standard CoreXY:
  - `stepper_x` (Left / B motor) first pulse → toolhead moves **back-right (`+X, +Y`)**.
  - `stepper_y` (Right / A motor) first pulse → toolhead moves **front-right (`+X, -Y`)**.
- Adjust `!` on `dir_pin` (`PA14` / `PE3`) or swap X/Y stepper configs if axes are inverted or swapped, then verify small `10 mm` jogs (`G91` / `G1 X10`, `G1 Y10`) move in the expected `+X` right / `+Y` rear directions.

### Step 3 — Sensorless Homing & True XY Bed Limits
- Test `G28 Z` first (bed moves down to optical switch `^PG10`).
- Test `G28 Y` (rear stop) and `G28 X` (right stop) individually; re-tune `driver_SGTHRS` on `[tmc2209 stepper_x]` and `[tmc2209 stepper_y]` if stalling too early or banging the stops (start at `64`).
- Once homing is crisp, jog slowly across the `220 × 220 mm` bed to record:
  - Exact nozzle `X` and `Y` coordinates over bed `(0, 0)` and `(220, 220)` vs. hard stops.
  - Update `position_endstop`, `position_max`, `position_min` in `motion-check.cfg`.
  - Update `[bed_mesh]` (`mesh_min`, `mesh_max`), `[screws_tilt_adjust]`, `_CLIENT_VARIABLE` park (`printer-behavior.cfg`), and `_FORGE_PURGE_SETTINGS` (`tridont_macros.cfg`).

### Step 4 — Cold Z Height & `eddy-ng` Calibration
- Visually/physically verify the naked Eddy Duo coil bottom sits **`~2.0–2.5 mm`** above the nozzle tip, and measure actual nozzle-to-coil-center `y_offset` with a ruler (update `eddy-duo.cfg` if different from `14.6`).
- Home Z (`G28 Z`), move nozzle to bed center, and slowly step Z down to paper touch to measure the true `stepper_z` `position_endstop`. Update `position_endstop`, `position_max`, and `_Z_ZONE_MOVE` / `z_stop` zones accordingly.
- Run `eddy-ng` drive-current + height calibration (`PROBE_EDDY_NG_SETUP`), then cold paper-verified `EDDY_TAP` (`tap_adjust_z`), then `EDDY_MESH` (confirm clean rapid-scan mesh without left/right edge roll-off now that `x_offset: 0.0`).

### Step 5 — Input Shaper, Speeds & First Test Print
- Run `SHAPER_CALIBRATE` using the EBB42 onboard `adxl345` (`head:PB12`) to generate new Kalico `smooth_*` shaper values for the `MGN12H` gantry + `A4T/Xol` toolhead.
- Restore `[printer]` `max_velocity`, `max_accel`, `max_x_accel`, `max_y_accel`, `max_z_velocity`, and `max_z_accel` based on the new shaper results.
- Optional: verify hotend temperature stability under twin-4010 part-cooling airflow; re-run `MPC_CALIBRATE` only if `fan_ambient_transfer` drifts noticeably.
- Set `variable_commissioned: True` in `tridont_macros.cfg`, `SAVE_CONFIG`, and run a supervised first-layer + test print.

### Step 6 — Repository Documentation & Snapshot Wrap-Up
Following [`AGENTS.md`](../../AGENTS.md):
1. Commit a clean new config snapshot in `klipper/2026-12-01-trident-kalico/` (active include closure only, `/home/<user>` sanitized, `MANIFEST.json`, `README.md`; exclude `*.pre-*`, dated backups, Moonraker DBs, credentials).
2. Update [`CURRENT_TOOLHEAD_SPEC.md`](../../CURRENT_TOOLHEAD_SPEC.md), [`BUILD_LOG.md`](../../BUILD_LOG.md), [`AGENTS.md`](../../AGENTS.md), [`README.md`](../../README.md), and [`outputs/INDEX.md`](../../outputs/INDEX.md) with the newly commissioned hardware, offsets, limits, and calibration results.
