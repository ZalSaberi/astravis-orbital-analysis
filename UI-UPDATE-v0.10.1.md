# ASTRAVIS v0.10.1 — Pleiades Visual Workspace

Upgrade for v0.10.0 (including v0.9 boundary hotfix). Extract directly into Codes; replace files at the same paths. Preserve `.git`, `.venv`, `data`, `output`, `requirements-lock.txt` and all engine files. No new dependency.

## Design
- Fixed viewport: no page-level QScrollArea. Fixed navigation + two proportionally sized panels. Minimum designed window 1000 × 640 logical pixels; smaller displays/high DPI may require OS scaling or a larger window. Internal scroll for report tables and execution logs is intentional.
- Visual results and Execution log tabs. Auto-return to charts after a successful job; failed/cancelled runs stay on log. ML progress from actual simulation log. Warnings are preserved, not silenced. Refresh loads saved reports (which can reflect an older configuration); inspect metadata before interpreting. No chart is a live forecast.
- Pleiades palette retained; starfield, orbital lines, stylized Earth and satellite artwork are decorative, not a propagated scene.
- Charts use local CSV/JSON; no new dependencies. SVG export is available via the SVG button. No placeholder scientific values. Ground track is a latitude/longitude grid without geographic basemap. No interactive 3D yet.

## Checks (PowerShell)
```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_ui*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py
```
Expected: 27 UI tests, 203 total tests, GUI_SMOKE_OK; zero skips on the target environment. 170 independent tests passed in the build environment; 29 scientific and 4 Qt tests not run here (Skyfield and PyQt6 unavailable). Windows rendering and 1000×640 layout not yet verified. Test window resize and both themes; verify saved ML plots, pass timeline, region heatmap and export SVG. On ML select full and Refresh; no need to regenerate the dataset if reports already exist.

## Git (after passing checks)
```powershell
git status --short
git add ui/main_window.py ui/pleiades.qss ui/charts.py tests/test_ui_charts.py tests/test_ui_qt.py UI-UPDATE-v0.10.1.md README.md
git diff --cached --stat
git commit -m "feat: add responsive Pleiades visual analysis workspace"
git push origin main
git tag -a v0.10.1 -m "ASTRAVIS v0.10.1 - Pleiades visual workspace"
git push origin v0.10.1
```
If v0.10.0 changes were not committed yet, include those source files too before committing, after checking the diff. Do not tag an old release retroactively at the new commit.
