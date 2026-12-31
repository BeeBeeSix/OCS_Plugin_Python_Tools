# Changelog
All notable changes to My OCS Tools (my.ocs.tools) will be documented in this file.

## [Unreleased]

## [0.4.0] - 2026-12-31
### Modified
• Updated for Open CAD Studio v2026.53 (Plugin API 108).

## [0.3.0] - 2026-12-22
• Compiled for Open CAD Studio v2026.52 (API plugin 81)

## [0.2.2] - 2026-12-18
### Modified
• Change PY_RESUME to MY_RESUME to ensure standalone python installation


## [0.2.1] - 2026-12-16
### Modified
• Grid Ticks Labels corrected to be proportional to annotation scale.

## [0.2.0] - 2026-12-16

### Added

• Dynamic Ribbon & Script Loader (scripts.txt): Automatically generates ribbon buttons and MY_* commands from OCS-py/scripts.txt without recompiling Rust.
• Bundled OCS-py Extraction: Automatically populates OCS-py/ files into the user's Open CAD Studio plugin directory on first launch or version upgrade.
• Polyline Area Labeler (MY_AREA2 / AREADLG): Computes exact straight and arc-bulge polyline areas, places centered MText labels scaled to CANNOSCALEVALUE, links polygons via OCS_PY_CFG XDATA, and includes one-click updates (MY_AREA_UPD).
• Grid Ticks & Labels (MY_GTD / GTDDLG): Generates DEFPOINTS borders, red GRID crosses/ticks, and rotated Easting/Northing labels proportional to annotation scale with interactive SW/NE corner picking.
• Text Along Spline / Curve (MY_TXTCURVE / TXTCURVEDLG): Places individual characters along fit-point splines, B-splines, polylines, arcs, circles, and lines with curvature-aware spacing, XDATA linking, and one-click refresh (MY_TXTCURVE_UPD).

### Modified



## [0.13.0]  - 2026-12-15

### Added
• Compiled for Open CAD Studio v2026.49 (API plugin 46)
• Initial plugin scaffolding based on opencad-python with MY_ command prefix and OCS_PY_CFG XDATA registration.