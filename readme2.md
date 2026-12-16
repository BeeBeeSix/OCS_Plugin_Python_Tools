README.md

My OCS Tools (my.ocs.tools)

A custom plugin for Open CAD Studio that adds a My Tools ribbon tab powered by Python scripts and native DCL settings dialogs—with automatic XDATA linking and annotation-scale responsiveness.

Installation (via Open CAD Studio Plugin Manager)

1. Open Open CAD Studio and run the PLUGINS command.
2. Click Add repository and enter this GitHub repository (e.g. BeeBeeSix/OCS_Plugin_Python_Tools).
3. Select the latest release tag (e.g. v0.2.0) and click Install.
4. Restart Open CAD Studio.
Automatic Script Setup: On first launch (or version upgrade), the plugin automatically extracts all .py, .lsp, .dcl, and scripts.txt files into your Open CAD Studio plugin directory (%APPDATA%\OpenCADStudio\plugins\my.ocs.tools\OCS-py on Windows).

Included Tools

All tools appear on the My Tools ribbon tab under Python Scripts, paired with a Settings (★) button that opens a DCL dialog and scales text/ticks automatically to your active CANNOSCALEVALUE.

1. Polyline Area Labeler (MY_AREA2)

• What it does: Calculates the exact area (including arc bulges) and centroid of closed polylines and places a centered MText label.
• Settings (Area Labeler Settings): Configure prefix text, paper text height (mm), decimal places, units (m², ha, sq.m, or none), target layer, and whether to clear old labels.
• Dynamic XDATA Link (Update Areas / MY_AREA_UPD): Each labeled polygon stores its settings in OCS_PY_CFG XDATA. If you stretch or reshape polygons, click Update Areas to recalculate areas and reposition all linked labels in one click.

2. Grid Ticks & Labels (MY_GTD)

• What it does: Generates a DEFPOINTS boundary rectangle, red interior GRID crosses, edge ticks, and rotated Easting (mE) / Northing (mN) labels.
• Settings (Grid Ticks Settings): Choose grid spacing (10 to 100,000) and toggle Top, Bottom, Left, and Right edge labels independently.
• How to use: Click Grid Ticks, then pick the SW and NE corners directly in the viewport.

3. Text Along Spline / Curve (MY_TXTCURVE)

• What it does: Places individual rotated characters along fit-point splines, B-splines, polylines, arcs, circles, and lines with curvature-aware character spacing.
• Settings (Text on Curve Settings): Enter your text string, paper text height (mm), character spacing factor, perpendicular offset (+ above / - below), target layer, and direction toggle.
• Edit & Refresh (Update Curve Text / MY_TXTCURVE_UPD):
	• Select a labeled curve and open Text on Curve Settings to edit its existing text or height.
	• Stretch or edit the spline's grips, then click Update Curve Text to re-flow the characters along the updated path.

Adding Your Own Python + DCL Tools (Zero Recompilation)

You can add new custom tools to the My Tools ribbon simply by editing OCS-py/scripts.txt and restarting Open CAD Studio:
text
# FORMAT: COMMAND | Ribbon Label | Script Path | Optional LISP DCL Command
MYTOOL | My Custom Tool | MyTool.py | (setq *ocs-py-dir* "{DIR}") (load "{DIR}/mytool_dcl.lsp") (c:MYTOOLDLG)
Use code with caution.
• 3 columns (COMMAND | Label | Script.py) creates a single Run (▶) button.
• 4 columns adds a Settings (★) button next to it, replacing {DIR} with the OCS-py folder path automatically.
• Store settings using the shared OCS_PY_CFG XDATA application name so your Python scripts can read them without external file paths.

Building & Releasing

To build locally against Open CAD Studio's plugin API:
bat
cargo build --release --features experimental-host-model
Use code with caution.
To publish a new cross-platform GitHub Release (Windows, Linux, macOS):
1. Add your release notes under ## [Unreleased] in CHANGELOG.md.
2. Run release.BAT (or powershell -ExecutionPolicy Bypass -File scripts\release.ps1 <version>).