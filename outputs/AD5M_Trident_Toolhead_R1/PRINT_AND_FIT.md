# AD5M Trident Toolhead (`AD5M_Trident_Toolhead_R1`) — A4T + Xol-Carriage + Eddy Duo + EBB42

> **Physical status:** **Printed by user (2026-11-28/29); awaiting physical assembly and installation.** Do not claim installed fit or alignment until assembled and checked on the printer.

## 1. Printed Parts Inventory (`print_ready/` and `parts/`)

| Part | STEP File | STL File | Notes |
| --- | --- | --- | --- |
| **A4T Cowling (Bambu + Orbiter, M3×45)** | [`A4T_Cowling_Bambu_Orbiter_Xol_M3x45.step`](print_ready/A4T_Cowling_Bambu_Orbiter_Xol_M3x45.step) (`3.73 MB`, `6` solids w/ 5 supports) | [`A4T_Cowling_Bambu_Orbiter_Xol_M3x45.stl`](print_ready/A4T_Cowling_Bambu_Orbiter_Xol_M3x45.stl) (`28.16 MB`) | Lower front counterbores (`X = ±16.25, Y = +26.50`) deepened for M3×45 SHCS; includes 5 pre-modeled breakaway supports. |
| **Xol MGN12H Carriage (Hex Nuts + M3×4.6×5.7)** | [`Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.step`](print_ready/Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.step) (`4.04 MB`, `3` solids w/ 2 supports) | [`Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.stl`](print_ready/Xol-Carriage_MGN12H_6mm_basic_belts_HexNut_M3x46x57.stl) (`2.02 MB`) | 4 structural cowling mounts converted to `Ø3.50 mm` through-bores + rear captive M3 hex nut pockets (`AF = 5.85 mm`); 3 accessory bores (`probe_L/R`, `rear_pcb`) converted to `Ø4.00 × 6.30 mm` bores for `M3×4.6×5.7` heat-set inserts; includes 2 breakaway supports. |
| **A4T Hotend Fan Duct (Bambu)** | [`A4T_HE_Duct_Bambu.step`](print_ready/A4T_HE_Duct_Bambu.step) (`424.7 KB`) | [`A4T_HE_Duct.stl`](parts/A4T_HE_Duct.stl) (assembly pose) | Official A4T Bambu hotend duct. |
| **A4T Orbiter Adapter (Xol)** | [`A4T_Orbiter_Adapter_Xol.step`](print_ready/A4T_Orbiter_Adapter_Xol.step) (`203.4 KB`) | [`A4T_Orbiter_Adapter.stl`](parts/A4T_Orbiter_Adapter.stl) (assembly pose) | Official A4T Orbiter extruder adapter. |
| **Xol Eddy Duo Inverted-T Mount** | [`Xol_Eddy_Mount_InvertedT_PrintPose.step`](print_ready/Xol_Eddy_Mount_InvertedT_PrintPose.step) (`178.8 KB`) / [`Xol_Eddie_Module.step`](parts/Xol_Eddie_Module.step) | [`Xol_Eddy_Mount_InvertedT_PrintPose.stl`](print_ready/Xol_Eddy_Mount_InvertedT_PrintPose.stl) | Custom FreeCAD BREP inverted-T adjustable mount for naked BTT Eddy Duo PCB (`1` valid solid, `2,259.35 mm³`). |
| **Xol Eddy Duo 4 mm PCB Spacer** | [`Xol_Eddy_Spacer_4mm_PrintPose.step`](print_ready/Xol_Eddy_Spacer_4mm_PrintPose.step) (`261.9 KB`) / [`Xol_Eddy_Spacer.step`](parts/Xol_Eddy_Spacer.step) | [`Xol_Eddy_Spacer_4mm_PrintPose.stl`](print_ready/Xol_Eddy_Spacer_4mm_PrintPose.stl) | Custom FreeCAD BREP 4 mm spacer between Eddy Duo PCB and mount face (`1` valid solid, `433.38 mm³`). |
| **A4T EBB42 Mount** | [`A4T_EBB42_Mount.step`](print_ready/A4T_EBB42_Mount.step) (`568.3 KB`) | — | User-supplied STEP (`ebb42.step`, `44.50 × 9.08 × 71.00 mm`, `7,247.05 mm³`, `1` valid solid). |
| **Xol 6 mm Belt Clamps (`×2`)** | *STL-only* | [`Xol_Belt_Clamp_6mm_x2_PrintPose.stl`](print_ready/Xol_Belt_Clamp_6mm_x2_PrintPose.stl) | Print-ready pair with pre-modeled breakaway side supports from official Xol STL. |
| **A4T Backflow Inhibitor (`×2`)** | *STL-only* | [`A4T_Backflow_Inhibitor_x2.stl`](print_ready/A4T_Backflow_Inhibitor_x2.stl) | Official A4T STL (`A4T Backflow Inhibitor [x2].stl`). |
| **A4T Backflow Inhibitor Spacer Tool** | *STL-only* | [`A4T_Backflow_Inhibitor_Spacer_Tool.stl`](print_ready/A4T_Backflow_Inhibitor_Spacer_Tool.stl) | Official A4T STL (`A4T Backflow Inhibitor install spacer tool.stl`). |

## 2. Summary of AD5M Modifications

- **A4T Cowling (`M3×45` counterbores):** Deepened the two lower front counterbores (`X = ±16.25, Y = +26.50`, `r = 2.95 mm` in BREP / `r = 3.02 mm` in Blender) so `M3×45` SHCS bolts reach fully through the captive M3 hex nuts in `Xol-Carriage` (`M3×50` bolts not on hand). Print-ready STL was exported via Blender Manifold boolean ([`cut_a4t_cowling_m3x45_blender.py`](../../scripts/cad/trident_toolhead_r1/cut_a4t_cowling_m3x45_blender.py)); print-pose STEP is exported via FreeCAD BREP ([`export_a4t_cowling_m3x45.py`](../../scripts/cad/trident_toolhead_r1/export_a4t_cowling_m3x45.py)).
- **Xol-Carriage (`HexNut + M3×4.6×5.7`):** Replaced the 4 structural cowling heat-set bores with `Ø3.50 mm` through-bores and rear captive M3 hex nut pockets (`AF = 5.85 mm`), and converted the 3 accessory bores (`probe_L/R`, `rear_pcb`) to `Ø4.00 × 6.30 mm` bores sized for `M3×4.6×5.7` heat-set inserts ([`export_xol_carriage_nuts.py`](../../scripts/cad/trident_toolhead_r1/export_xol_carriage_nuts.py)).
- **Eddy Duo Mount & 4 mm Spacer:** Custom FreeCAD BREP inverted-T adjustable mount and 4 mm PCB spacer ([`build_trident_toolhead_r1.py`](../../scripts/cad/trident_toolhead_r1/build_trident_toolhead_r1.py), [`export_eddy_mount_printpose.py`](../../scripts/cad/trident_toolhead_r1/export_eddy_mount_printpose.py)).

## 3. Attribution & Scripts

- **Upstream A4T & Xol-Carriage:** Armchair Heavy Industries (`A4T` and `Xol-Toolhead`), source STEPs/STLs archived in [`reference/a4t_xol/`](../../reference/a4t_xol/).
- **A4T EBB42 Mount:** User-supplied `ebb42.step` (archived as [`A4T_EBB42_Mount.step`](print_ready/A4T_EBB42_Mount.step)).
- **Builder / Exporters / Viewer:** [`scripts/cad/trident_toolhead_r1/`](../../scripts/cad/trident_toolhead_r1/).
