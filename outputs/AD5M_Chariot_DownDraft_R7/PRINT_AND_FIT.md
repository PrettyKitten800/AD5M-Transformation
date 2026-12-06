# AD5M Chariot + Voron DownDraft 4010 — `DD_Bambu_TZ20_Mount` `R7`

**Status:** CAD & watertight print-pose STL verified (untested physically; supersedes `DD_Bambu_TZ20_Mount_R6`).

## Change vs. `R6`
- Modeled the X1C/TZ 2.0 front top-neck dip (`#1` flat step at `Z = 353.632 mm`, `#2` ~45° ramp `Y = -39.00 → -37.50 mm`) directly into the neck-pocket ceiling (`Z = 353.83 mm` flat step + `45°` ramp `Y = -39.15 → -37.74 mm` up to `Z = 355.24 mm`, maintaining `+0.20 mm` clearance and `0.0000 mm³` collision against `Ref_Bambu_0deg`).
- Prints **100% support-free** upside-down (forms a rising `45°` keying wedge on the pocket floor), positively keying the TZ 2.0 in `0°` (heater-rear) orientation and stiffening pitch/tilt resistance.

## Print & Verification (`validation.json`)
- **File to print:** `DD_Bambu_TZ20_Mount_R7.stl` (pre-oriented upside-down on `Z = 0`, `51.13 × 44.61 × 39.12 mm`, `26.23 cm³`, **no supports**).
- **Mesh check (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `Z = [0.0000, 39.120] mm`.
- **Builder:** `scripts/cad/chariot_downdraft_r1/live_push_tz20_mount.py`
