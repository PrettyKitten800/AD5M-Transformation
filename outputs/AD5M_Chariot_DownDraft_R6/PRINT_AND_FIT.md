# AD5M Chariot + Voron DownDraft 4010 — `DD_Bambu_TZ20_Mount` `R6`

**Status:** CAD & watertight print-pose STL verified (untested physically; supersedes `DD_Bambu_TZ20_Mount_R5`).

## Change vs. `R5`
- Trimmed `DD_Blank_Hotend_Mount`'s overhanging `0.40 mm` 45° front corner chamfers (`Face116` & `Face178`, `Z = 376.36..382.07 mm`) cleanly back to the `R = 1.50 mm` front corner fillets (`Face180` & `Face182`) all the way up to the flat underside of the top flange (`Z = 381.67 mm`).

## Print & Verification (`validation.json`)
- **File to print:** `DD_Bambu_TZ20_Mount_R6.stl` (pre-oriented upside-down on `Z = 0`, `51.13 × 44.61 × 39.12 mm`, `26.20 cm³`, **no supports**).
- **Mesh check (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `Z = [0.0000, 39.120] mm`.
- **Builder:** `scripts/cad/chariot_downdraft_r1/live_push_tz20_mount.py`
