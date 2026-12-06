# AD5M Chariot + Voron DownDraft 4010 — `DD_Bambu_TZ20_Mount` `R4`

**Status:** CAD & watertight print-pose STL verified (untested physically; supersedes `DD_Bambu_TZ20_Mount_R3` in `AD5M_Chariot_DownDraft_R3`). The other three `R3` parts (`DD_4010_Front_Mount_Low_R3`, `DD_4010_Fan_Mount_Left_R3`, `DD_4010_Fan_Mount_Right_R3`) and `DD_EBB42_Front_Mount_R1` are unchanged.

## Change vs. `R3`
- Removed Voron `DD_Blank_Hotend_Mount`'s two unused rear `Ø5.00 mm` blind pockets (`±7.30, -22.52`), overhanging `Ø7.60 mm` circular bosses, `Y = -23.40` step ledge, and inner ear-wall dimples.
- Replaced them with one single continuous planar rear wall (`Y = -21.20`) with a matching `0.40 mm` top perimeter chamfer and flat inner Chariot-ear walls (`X = ±8.80`). Zero internal overhangs/bridges in the rear bay, `-722` STL facets.

## Print & Verification (`validation.json`)
- **File to print:** `DD_Bambu_TZ20_Mount_R4.stl` (pre-oriented upside-down on `Z = 0`, `51.13 × 44.61 × 39.12 mm`, `26.21 cm³`, **no supports**).
- **Mesh check (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `11,546` facets, `Z = [0.0000, 39.120] mm`.
- **Hardware:** Same as `R3` (`4× M3×4.6×5.7` brass inserts on top, `2×` DIN 562 M3 square nuts in the front/rear side-entry slots, `2× M3×16` SHCS/BHCS for the TZ 2.0 hotend).
- **Builder:** `scripts/cad/chariot_downdraft_r1/live_push_tz20_mount.py`
