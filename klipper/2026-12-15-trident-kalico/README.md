# Top Percentage Rattata Mod (`TPR Mod`) — Trident + A4T/Xol + R5 Eddy Kalico Snapshot (2026-12-15)

This snapshot captures the commissioned **Kalico (`v2026.11.00-73-gfb4e09bc`) + `eddy-ng` (`v0.1-188-ga09ec8e`)** configuration live on CurbyServer (`http://192.168.4.31`) for **`AD5M_VoronTrident_Gantry_R1`** carrying the **`A4T` + `Xol_Carriage_R4` + `AD5M_Trident_Eddy_Mount_R5` + `EBB36 V1.2.1`** toolhead after moving the cased BTT Eddy Duo `35.0 mm` behind the nozzle, verifying full rear Y travel via StallGuard, adding post-home Z switch backoff, and recalibrating `eddy-ng`.

Historical snapshots under [`klipper/2026-11-17/`](../2026-11-17/), [`klipper/2026-11-19/`](../2026-11-19/), and [`klipper/2026-11-19-kalico/`](../2026-11-19-kalico/) remain intact.

## Contents

- `config/`: Live 10-file active Klipper/Kalico include closure (`printer.cfg`, `mainsail.cfg`, `bed-heater-check.cfg`, `motion-check.cfg`, `extruder.cfg`, `calibration.cfg`, `eddy-duo.cfg`, `eddy-macros.cfg`, `tridont_macros.cfg`, `printer-behavior.cfg`) plus 2 custom Kalico host plugins (`cross_scan_mesh.py`, `stall_measure.py`).
- `host/`: Sanitized systemd units (`klipper.service`, `can0.service`, `ad5m-camera.service`).
- `firmware-build-configs/README.md`: Kalico & `eddy-ng` repository commits, CAN UUIDs (including EBB36 V1.2.1 `cc1f5c1df4ed`), bootloader offsets, and compiled `.bin` SHA-256 checksums.
- `MANIFEST.json`: Inventory (`active_config_files`, `custom_plugins`, and `files`) with exact byte sizes and SHA-256 hashes.

## Key Calibration & Configuration State (2026-12-15)

- **Kinematics, Front-Right Homing & Travel (`config/printer.cfg`, `config/motion-check.cfg`):**
  - `[printer]` `kinematics: limited_corexy`, `max_velocity: 400`, `max_accel: 15900`, `max_x_accel: 15900`, `max_y_accel: 6600`, `scale_xy_accel: False`, `max_z_velocity: 40`, `max_z_accel: 300`.
  - `[input_shaper]` Kalico smooth shapers: `smooth_mzv @ 74.6 Hz` (X) and `smooth_ei @ 51.0 Hz` (Y), `enabled_extruders: extruder`.
  - **Front-right sensorless XY homing** (`SGTHRS=64`, `run_current: 0.950`, `home_current: 0.600`, `homing_speed: 20`, `homing_accel: 500`) to avoid rear-left umbilical/PTFE interference and use solid front/rear physical stops:
    - `stepper_x`: `position_min: -12.0`, `position_max/endstop: 214.1` (`homing_positive_dir: True`; measured X span `228.881 mm` to left stall `-14.781`).
    - `stepper_y`: `position_min/endstop: 17.1`, `position_max: 220.4` (`homing_positive_dir: False`; `MEASURE_GANTRY_TRAVEL AXIS=Y` with Eddy at `35 mm` rear offset stalled at `220.412 mm` / `203.312 mm` span vs. prior `220.697 mm`, confirming zero rear Eddy collision; `position_max` set to full StallGuard rear stop).
  - **Z axis (`stepper_z`):** Moved from `MOTOR5` to `MOTOR0` (`PF13/PF12/!PF14`, `uart_pin: PC4`) on 2026-12-13; optical Z-max on `STOP2` (`^PG10`, `position_endstop = 223.255`, `position_max: 225.0`, `position_min: -2.0`). `[homing_override]` now backs Z off to **`Z215.0`** immediately after `G28 Z` so the bed never parks inside the optical switch beam.
- **Toolhead & Thermal (`config/extruder.cfg`, `config/bed-heater-check.cfg`, `config/printer.cfg`):**
  - **BTT EBB36 V1.2.1** on CAN (`canbus_uuid: cc1f5c1df4ed`), twin `24 V 4010` part-cooling blowers on `head:PA0`, `24 V 2510` hotend fan on `head:PA1`, onboard `adxl345` on `head:PB12`.
  - **Orbiter v2.5 + LDO-36STH20** (`rotation_distance: 4.69`, `run_current: 0.85`, `pressure_advance: 0.025`, `max_extrude_only_accel: 6000`) + TZ 2.0 clone hotend under Kalico **MPC** (`heater_power: 60`, `block_heat_capacity = 15.3800`, `sensor_responsiveness = 0.0871727`, `ambient_transfer = 0.155352`).
  - **Bed heater:** External 25 A ReliaBot MOSFET controlled by Octopus Pro `HE0` (`PA0`, `max_power: 1.0`, `max_temp: 120`, `110 °C` PID `Kp 71.228 / Ki 1.153 / Kd 1099.580`).
- **Eddy Duo `R5` Set-Back Mount & `eddy-ng` (`config/eddy-duo.cfg`, `config/calibration.cfg`, `config/printer.cfg`):**
  - `AD5M_Trident_Eddy_Mount_R5` installed on `Xol_Carriage_R4`: **`x_offset: 0.0`, `y_offset: 35.0`**, `tap_start_z: 2.3`, `tap_target_z: -0.200`, **`tap_speed: 4.0`**.
  - `EDDY_AUTO_SETUP` (60 °C bed, 2026-12-15): tap signal peaks `837, 823, 824` (noise `112`) -> **`tap_threshold = 411`**, lift-off tap stddev `0.0058 mm`, calibrated **`DC 15`** (`0.002..15.000 mm`, fit `0.010 mm`, active for homing & tap) and **`DC 16`** (`0.002..15.000 mm`, fit `0.009 mm`).
  - Post-calibration verification: `EDDY_TAP` at `X110 Y110` gave `0.093 mm` mean (`0.0063 mm` stddev, `0.135 mm` overshoot); `EDDY_ACCURACY` (`0.5..5.0 mm`) gave **`0.005 mm` stddev at `Z = 2.0 mm`** (`0.011 mm` overall).
  - `[bed_mesh]`: `cross_scan_mesh` rapid scan @ `225 mm/s`, `horizontal_move_z: 2.0`, `mesh_min: 15, 53`, `mesh_max: 205, 205`, `probe_count: 31, 25` (`6.33 × 6.33 mm` isotropic grid, `775` pts, nozzle `Y = 18.0..170.0`), `zero_reference_position: 110, 110`.
  - `[screws_tilt_adjust]`: front screws `Y = 18.0` (coil `Y = 53.0`), rear screws `Y = 169.0` (dead-on coil `Y = 204.0`).

## Exclusions & Safety Notes

- Credentials, Moonraker databases, `moonraker.conf`, `.bin` firmware blobs, `protected-meshes/`, and dated `config_backups/` are excluded from this public Git snapshot and archived privately in Google Drive (`Backups (PRIVATE)/TPR_Mod_Kalico_PRIVATE_2026-12-15.zip`).
- Home-folder paths are written as `/home/<user>` in `host/*.service`, this README, and `firmware-build-configs/README.md`.
