# BambuMod × Orbiter v2.5 `R8` — Recovered 1404902 Fan Shroud `R8` (`V3.2`)

> **Physical status:** **CAD-validated only — not yet printed or physically fit-tested.** Do not cite CAD clearance as a physical test.

## What Changed in `R8` (`V3.2` — Overhang-Fixed Duct Curve)

Printed `R7` parts showed repetitive curling ripples ("tree-bark" patterning) exclusively on the downward-facing exterior overhang belly of the curved ducts (`57°–87°` from vertical), caused by stacking the `R6` `-5.20 mm` shortened print height (`Y_REAR = -26.450`, `Y_FRONT = -44.394`) with the `R7` `-3.650 mm` nozzle drop (`NOZZLE_TIP Z = -31.88 mm` for the `47.8 mm` real Bambu hotend).

`R8` keeps **every functional and mounting datum from `R7` unchanged**:
- Flush `Y_REAR_WALL = -26.450 mm` slip fit to the thinned `R8` chassis and `Y_FRONT_WALL = -44.3939 mm` (`Z_print = 0.000 mm` bed face)
- Both upper 5015 M3 mounting posts (`X = +30.624, Z = +23.152` and `X = -11.662, Z = +62.102`)
- Both symmetrical `M2×16` ISO 7380 button-head counterbore seats (`X = -16.80` & `+24.30`, `Z = +5.80`)
- Unobstructed `5015` plenum (`PLENUM_X0 = -14.200`) and `+X` alignment tab
- Exact `-3.650 mm` dropped cooling duct exit locations & aiming vectors (`NOZZLE_TIP = (6.335, -11.78, -31.88)`)

**Geometry fix:** Removed `R7`'s duplicate horizontal `st0/st1` lock right below the plenum and smoothly re-swept both C2 B-spline cooling ducts rearward in `+Y` immediately below the plenum root.

### Overhang Comparison (`R4` vs `R7` vs `R8` in `PrintPose`)

| Metric | `R4` (original) | `R7` (`V3.1`) | **`R8` (`V3.2`)** | Change (`R7` → `R8`) |
| --- | --- | --- | --- | --- |
| Exterior duct belly `≥ 55°` | `402.2 mm²` | `518.8 mm²` | **`385.0 mm²`** | **-25.8%** (below `R4`) |
| Exterior duct belly `≥ 60°` | `290.0 mm²` | `390.8 mm²` | **`182.9 mm²`** | **-53.2%** |
| Exterior duct belly `≥ 70°` | `88.9 mm²` | `195.7 mm²` | **`49.8 mm²`** (`L: 4.9 / R: 16.1 mm²`) | **-74.6%** |

## CAD & Mesh Verification ([`r8_recovered_shroud_r8_report.json`](r8_recovered_shroud_r8_report.json))

- **BREP (`Fan_Shroud_Recovered_R8_R8.step`):** `1` solid, `brep_valid = True`, volume `13,117.25 mm³`.
- **Assembly STL (`Fan_Shroud_Recovered_R8_R8.stl`):** `watertight = True`, `winding_consistent = True`, `1` body, `85,308` facets, volume `13,115.51 mm³`, `non_manifolds = False`, `self_intersections = False`.
- **Print-Pose STL (`Fan_Shroud_Recovered_PrintPose_R8.stl`):** `watertight = True`, `winding_consistent = True`, `1` body, `62,220` facets, volume `13,114.28 mm³`, `zmin = 0.0000 mm`, flat bed-contact area `1,068.46 mm²`.
- **Zero Interferences (`0.0000 mm³`):** against `R8` chassis, Orbiter v2.5, X1C hotend, extended real X1C hotend (`min_dist = 2.067 mm`), `3010` fan, gray carriage, and lowered Bare Eddy Duo PCB (`min_dist = 10.548 mm`), with `2.095 mm` nozzle-to-bed clearance (`nozzle_bed_clearance_mm = 2.095`).

## Print & Slicer Notes

- Slice **`Fan_Shroud_Recovered_PrintPose_R8.step`** (recommended for smooth NURBS curves) or **`Fan_Shroud_Recovered_PrintPose_R8.stl`** directly on its pre-oriented flat front face (`Z = 0.000 mm`, **`1,068.46 mm²`** bed contact), **zero supports**.
- Use **`Inner/Outer`** wall order (`2–3` walls) so the inner perimeter anchors the outer perimeter on the curve.
- Built by [`scripts/cad/build_r8_recovered_shroud_R8.py`](../../scripts/cad/build_r8_recovered_shroud_R8.py).
