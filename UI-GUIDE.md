# Updated for v0.10.3

See [UI-POLISH-v0.10.3.md](UI-POLISH-v0.10.3.md) for the latest visual adjustments. The v0.10.2 workflow and font setup remain valid.

# Updated for v0.10.2

The current UI guide is [UX-UPDATE-v0.10.2.md](UX-UPDATE-v0.10.2.md). The following is retained as historical documentation for v0.10.

# ASTRAVIS v0.10 — Pleiades Desktop Workspace

This version adds a native English-language PyQt6 desktop front end to the existing v0.9 engine and UTC boundary hotfix. Existing scientific code is unchanged relative to the hotfix baseline. It is not a new physics engine.

## Windows (PowerShell)

From the existing repository, preserve `.git`, `.venv`, `data`, `output`, `.gitignore`, and `requirements-lock.txt`. Copy the patch files into the repository. The full archive is also supplied for reproducible source snapshots.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_ui*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py
```

Expected with all dependencies: 14 new UI tests (12 Qt-free and 2 real Qt smoke/process tests), 190 total, zero errors and zero skips. `--smoke` opens the window, visits every page, switches both themes and exits with `GUI_SMOKE_OK`. Visual review on Windows remains required. Qt and Skyfield were not available in the build environment; 159 independent tests passed there, with the two Qt tests skipped in the isolated UI run. No Windows GUI screenshot is claimed.

## Workflow

- Overview reads the local `output/ml/full/metrics.json`. No embedded result numbers. The orbital artwork is decorative, not a propagated trajectory.
- Satellite catalog: search and import a local TLE/OMM file. No automatic network access. The existing catalog demo may add the documented historical ISS sample on inspection.
- Orbital mechanics: historical ISS state and ground track.
- Pass explorer: select satellite count, days, repeats, station, mask, and optionally a local data file with an explicit ISO timezone start. File record count must equal the requested count; the existing engine validates the rest. Synthetic fixtures are not real spacecraft.
- Regional coverage: fixed historical classroom region, grid dimensions and number of fictional satellites. Arbitrary region editing is not included in this release.
- Orbit dynamics: historical ISS, model comparison and sampling settings.
- Sensitivity lab: choose factor and duration using the existing experimental workflow.
- Machine learning: smoke/full and reuse verified local data; check metrics in Overview and Reports. No serialized-model inference interface yet.
- Validation: self-check, prepare and compute. For external reference sealing/comparison, continue to follow `validation_tools/README.md` and the existing CLI. External validation remains pending.
- Reports: preview CSV (first 200 rows), JSON (up to 2 MB), SVG; open original file or output directory. Reports are persistent and may be from prior runs. Check timestamp and scenario provenance. A cancelled or failed process does not guarantee complete fresh outputs.
- Diagnostics: launch the full regression suite.

One computational subprocess at a time; it uses the exact Python interpreter that launched the GUI, without a shell. The interface remains available during processing, displays logs and permits cancellation. Cancelling a process can leave incomplete output, so rerun the analysis before relying on its files. The progress bar is indeterminate, not a fabricated percentage.

## Design system

`ui/pleiades.qss` contains CSS-like Qt styles; `ui/theme.py` defines dark/light design tokens. Core colors: #443784, #322B71, #252266, #1C1B5A. Supporting colors provide readable text and states. No remote fonts, imagery, or assets are required. The orbit artwork is drawn with QPainter.

The next phase adds engineering visualization (actual map/ground tracks, charts, 3D rendering and playback). The current decorative orbit is not a scientific visualization. The UI is a research workspace, not a formally validated communication availability product.

## Release

Only after the tests and manual GUI checks pass, freeze dependencies, commit the explicit UI files and push/tag v0.10.0. Preserve v0.9.0 as a separate commit and tag; never move an existing published tag. PyQt6 licensing should be reviewed before distributing a proprietary executable.

### Satellite visualization (v0.11.0)

Use the new workspace to build historical or catalog tracks, switch 2D/3D/Skyplot/Data, play UTC samples, rotate the globe, and zoom/pan the map. See TRACKING-v0.11.md. The dark scientific viewport is maintained in both application themes for track contrast.

### Blue Marble & online tracking (v0.11.1)
Choose the Earth layer below the visualization. Fetch NASA image requests a dated daily composite; switch back to the offline Blue Marble texture any time. Sync & track online fetches public orbital elements once and builds the requested current-time track. See TRACKING-v0.11.1.md.

### Online Data Center (v0.12.0)
Open Satellite catalog → Online Data Center to inspect cache age and fetch status, explicitly sync one public group or ID, or review interrupted requests after cooldown. Select OMM rows and send the snapshot to Pass Explorer or Regional coverage. The data source must be inspected; geometry does not establish a working radio link. See DATA-CENTER-v0.12.md.

### Emergency planner (v0.13.0)

Workspace → Emergency planner. Run the default fictional historical research case, or explicitly load a compatible local file via Advanced settings or Online Data Center. Select a visual result and open Reports for full CSVs. The catalog now shows matching counts and a graphic local-search summary; no match is not a download failure. See EMERGENCY-v0.13.md. All results are geometric research estimates only.

## v0.14.0 — Scientific acceptance
Validation > Audit submitted evidence; Visual results > Acceptance dashboard. The dashboard reads canonical sealed files under `output/validation` and recomputes comparison status; no certification is implied. See SCIENTIFIC-ACCEPTANCE-v0.14.md.
