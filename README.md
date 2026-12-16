# OCS_Plugin_Python_Tools
• Dynamic Ribbon & Script Loader (scripts.txt): Automatically generates ribbon buttons and MY_* commands from OCS-py/scripts.txt without recompiling Rust.

## Available Commands

| Command | Ribbon Label | Script Path | Optional LISP DCL Command |
| :--- | :--- | :--- | :--- |
| `AREA` | Area Labeler | `Area.py` | `(setq *ocs-py-dir* "{DIR}") (load "{DIR}/Area_dcl.lsp") (c:AREADLG)` |
| `AREA_UPD` | Update Areas | `AreaUpdate.py` | — |
| `GTD` | Grid Ticks | `GridTicks.py` | `(setq *ocs-py-dir* "{DIR}") (load "{DIR}/GridTicks_dcl.lsp") (c:GTDDLG)` |
| `TXTCURVE` | Text on Curve | `TextOnCurve.py` | `(setq *ocs-py-dir* "{DIR}") (load "{DIR}/TextOnCurve_dcl.lsp") (c:TXTCURVEDLG)` |
| `TXTCURVE_UPD` | Update Curve Text | `TextOnCurveUpdate.py` | — |

• Bundled OCS-py Extraction: Automatically populates OCS-py/ files into the user's Open CAD Studio plugin directory on first launch or version upgrade.

## Included Tools
• Polyline Area Labeler (MY_AREA2 / AREADLG): Computes exact straight and arc-bulge polyline areas, places centered MText labels scaled to CANNOSCALEVALUE, links polygons via OCS_PY_CFG XDATA, and includes one-click updates (MY_AREA_UPD).
<img width="600" height="400" alt="image" src="https://github.com/user-attachments/assets/a85f712c-3c10-4c61-bfe6-a110acd7b4df" />

• Grid Ticks & Labels (MY_GTD / GTDDLG): Generates DEFPOINTS borders, red GRID crosses/ticks, and rotated Easting/Northing labels proportional to annotation scale with interactive SW/NE corner picking.

<img width="400" height="500" alt="image" src="https://github.com/user-attachments/assets/88a32cb6-a8fa-4b70-b33b-369ebc825281" />

• Text Along Spline / Curve (MY_TXTCURVE / TXTCURVEDLG): Places individual characters along fit-point splines, B-splines, polylines, arcs, circles, and lines with curvature-aware spacing, XDATA linking, and one-click refresh (MY_TXTCURVE_UPD).

<img width="525" height="395" alt="image" src="https://github.com/user-attachments/assets/7a14c29c-c0c6-4ad0-a7ec-fdf732a86036" />

