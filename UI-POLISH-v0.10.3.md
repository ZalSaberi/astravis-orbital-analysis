# ASTRAVIS v0.10.3 — Pleiades UI polish

This update is deliberately UI-only, based on the v0.10.2 distribution. No scientific engine, dependency, generated result, database or font file is changed.

## Changes
- Existing selected `assets/hero.webp` remains byte-for-byte unchanged. The banner uses the available width with safe-band vertical cropping, preserves its aspect ratio, and blends into a palette-matched background when a very wide/short viewport cannot contain the complete safe band. Rounded corners; no duplicate wordmark and no Explore button. The title, satellite and highlighted Iran lie in the designated safe band (9–84% of original image height); decorative edges may be cropped or feathered. The artwork is an artistic illustration, not a geographic reference.
- The sidebar's text branding is replaced by a single 160×44 logical-pixel vector logo with the small ASTRAVIS wordmark. The wordmark is outlined, so it does not depend on installed font files. Dark/light themes use distinct foreground colors.
- All 11 pages have a distinct transparent 112×42 logical-pixel decorative footer mark, adapted to their subject. On analysis pages it stays at the bottom of the scenario panel; on Overview in the simulation card; on Reports below the viewer. Fixed sizes are in logical pixels and follow OS DPI scaling. They are decorative, not computed geometry or navigation controls.
- No new Python dependencies. Existing Inter / Space Grotesk / JetBrains Mono setup remains unchanged.

## Installation (PowerShell)
Close ASTRAVIS. Extract the update ZIP directly into the existing Codes directory and overwrite only the named files. Keep `.git`, `.venv`, `.gitignore`, `requirements-lock.txt`, `data`, `output`, installed fonts, and `assets/hero.webp`.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_ui_polish.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py --layout-audit
.\.venv\Scripts\python.exe astravis_app.py
```
Expected on the project environment: 6 polish tests (including one real Qt test), 224 total tests, and `GUI_SMOKE_OK`. Review the layout audit (`output/layout_audit/audit.json`) and check screenshots in both themes; expand advanced settings and collapse/reopen the sidebar. The audit checks default page geometry at 1000×640, 1280×720 and 1600×900; visual inspection at your actual Windows DPI is still necessary. Do not tag if tests fail, skip unexpectedly, or visible controls are clipped.

## Verification in build environment
190 independent tests passed, including 5 new tests. The new Qt test was skipped because PyQt6 is unavailable; 4 existing Qt tests and 29 Skyfield-dependent tests were not run here. SVG logo was rendered with CairoSVG and the source geometry tested; real Windows UI rendering has not been verified. No scientific validation or live tracking is implied by this update.

## Release
Ensure v0.10.2 was committed and tagged separately before copying this patch, if possible. Do not create a historical tag on the wrong commit. Verify staged files before committing, including only intended source files (not the environment, downloaded fonts, data or outputs).

```powershell
git status --short
git add README.md UI-GUIDE.md UI-POLISH-v0.10.3.md ui/main_window.py ui/visual_widgets.py ui/branding_geometry.py ui/pleiades.qss assets/branding/ tests/test_ui_polish.py
git diff --cached --stat
git commit -m "fix(ui): refine hero layout and add fixed vector branding"
git push origin main
git tag -a v0.10.3 -m "ASTRAVIS v0.10.3 - Pleiades UI polish"
git push origin v0.10.3
git status
git ls-remote --tags origin v0.10.3
```
If v0.10.2 was not published, stage and review its intended outstanding changes as well, and do not retroactively label the new commit as v0.10.2.
