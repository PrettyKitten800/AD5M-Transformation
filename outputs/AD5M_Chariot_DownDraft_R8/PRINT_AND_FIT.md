# AD5M Chariot + Voron DownDraft 4010 — `DD_Bambu_TZ20_Mount` `R8`

**Status:** CAD & watertight print-pose STL verified (untested physically; supersedes `DD_Bambu_TZ20_Mount_R7`).

## Change vs. `R7`
- Replaced the `0.40 mm × 45°` top PTFE entry bevel with a larger, shallower **`2.00 mm` radial-width × `30°` cone chamfer** (`Ø4.50 → Ø8.50 mm`, `1.155 mm` deep) for smooth filament / Orbiter PTFE lead-in.
- Matched `Z_MOUNT_TOP = 387.667 mm` exactly to `DD_Blank_Hotend_Mount`'s top plane so the rear-bay fill merges seamlessly into one unbroken top deck.

## Print & Verification (`validation.json`)
- **File to print:** `DD_Bambu_TZ20_Mount_R8.stl` (pre-oriented upside-down on `Z = 0`, `51.13 × 44.61 × 39.12 mm`, `26.21 cm³`, **no supports** — note the `30°` funnel spans `1.155 mm` / ~6 layers at `0.20 mm` right off the build plate).
- **Mesh check (`trimesh`):** `is_watertight = True`, `is_winding_consistent = True`, `body_count = 1`, `Z = [0.0000, 39.117] mm`.
- **Builder:** `scripts/cad/chariot_downdraft_r1/live_push_tz20_mount.py`
