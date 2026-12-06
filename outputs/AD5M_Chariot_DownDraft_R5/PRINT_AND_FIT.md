# AD5M Chariot + Voron DownDraft 4010 — `DD_Bambu_TZ20_Mount` `R5`

**Status:** CAD & watertight print-pose STL verified (untested physically; supersedes `DD_Bambu_TZ20_Mount_R4`).

## Change vs. `R4`
- Replaced the two rectangular inner-ear dimple plugs (`Face201` & mirror) with exact profile extrusions sampled from `DD_Blank_Hotend_Mount` at `Z = 378.5 mm`, so both inner Chariot-ear vertical fillets (`Face134` & mirror) flow smoothly top-to-bottom (`Z = 375.47 → 387.27 mm`) with zero step or tab.

## Print & Verification (`validation.json`)
- **File to print:** `DD_Bambu_TZ20_Mount_R5.stl` (pre-oriented upside-down on `Z = 0`, `51.13 × 44.61 × 39.12 mm`, `26.20 cm³`, **no supports**).
- **Mesh check (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `11,762` facets, `Z = [0.0000, 39.120] mm`.
- **Builder:** `scripts/cad/chariot_downdraft_r1/live_push_tz20_mount.py`
