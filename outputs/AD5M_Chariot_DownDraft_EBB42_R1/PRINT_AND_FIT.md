# AD5M Chariot + Voron DownDraft 4010 — Front `EBB42` Mount (`R1`)

**Status:** CAD-validated watertight print-ready STL/STEP (untested physically — verify screw engagement, `M3×4.6×5.7` heat-set seating, and Orbiter clearance on first dry-fit).

## Design Summary
- **Mounts directly to `DD_Bambu_TZ20_Mount_R3` with zero R3 reprinting:** Bolts straight down onto the `2×` top-front M3 faceplate screw holes `(-10.703, -52.203)` and `(+10.643, -52.203)` at `Z = 387.67 mm` using `2× M3×12` SHCS/BHCS into the existing `M3×4.6×5.7` inserts in `DD_4010_Front_Mount_Low_R3`.
- **Zero travel loss:** Reclaims all rear Y travel (EBB42 removed from behind the Orbiter motor), adds `0 mm` X width (`46.0 mm` wide vs. `61.0 mm` faceplate), and seats the frontmost EBB42 connector flush within `0.19 mm` of the `-64.40 mm` faceplate nose (`5.0°` backward lean, `ZMax = 434.23 mm < 434.49 mm` Orbiter inlet).
- **Proven EBB42 V1.2.1 standoff & pin bay:** Full-width `40.60 × 3.55 mm` rear solder-pin clearance bay, `2.70 mm` side retaining cheeks, twin `Ø5.66 mm` circular standoffs with `45°` support-free print keels, stepped anti-bulge `M3×4.6×5.7` heat-set pockets (`Ø4.15 mm` front `2.50 mm` → `Ø4.00 mm` rear `3.50 mm`, `6.00 mm` total depth + `0.35 mm` lead-in chamfer), and lowered center bridge (`Z = 396.50 mm`) clearing the Orbiter's upper front housing.

## Print & Hardware Guide
- **File to print:** `DD_EBB42_Front_Mount_R1.stl` (pre-oriented flat on `Z = 0`, `46.0 × 10.7 × 12.9 mm`, `2.63 cm³`, **100% support-free**).
- **Material & settings:** ABS or ASA (`4` walls, `5` top/bottom layers, `40%` infill, `0.20 mm` layers, supports **OFF**).
- **Hardware:**
  - `2× M3×4.6×5.7` brass heat-set inserts (into the twin `Ø5.66 mm` front standoffs).
  - `2× M3×12` SHCS or BHCS (drop into the front base pockets before mounting the EBB42, tighten straight down through the vertical hex-key grooves into `DD_4010_Front_Mount_Low_R3`).
  - `2× M3×8` SHCS or BHCS (through the bottom two EBB42 V1.2.1 holes into the standoffs).

## Verification (`validation.json`)
- B-Rep: `valid = True`, `1` solid (`2,626.7 mm³`).
- Print-pose STL (`trimesh`): `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `3,342` facets, `Z = [0.0000, 12.930] mm`.
- **CAD collisions:** `0.0000 mm³` across all 7 checks (`Ref_BTT_EBB42` all 2,371 solids, `Ref_Orbiter_v25` all 60 solids, `DD_Bambu_TZ20_Mount_R3`, `DD_4010_Front_Mount_Low_R3`, `LeftDuct_R3`, `RightDuct_R3`, and `EBB42 vs Orbiter`).
- Preview: `DD_EBB42_Front_Mount_R1_4view.png`
- Builder: `scripts/cad/chariot_downdraft_r1/live_push_ebb42_mount.py`
