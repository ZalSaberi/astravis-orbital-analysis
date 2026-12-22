# ASTRAVIS v0.10.2 — Pleiades Product Overhaul

## Installation (existing Windows project)

Close the app. Copy the contents of the update ZIP into the existing Codes directory and overwrite the listed source files. Keep `.git`, `.gitignore`, `.venv`, `data`, `output`, and `requirements-lock.txt`. No new Python dependencies. Do not remove historical reports. The full source ZIP is also available for clean checkout; it does not contain your database, output, or virtual environment.

```powershell
.\.venv\Scripts\python.exe install_fonts.py
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py --layout-audit
.\.venv\Scripts\python.exe astravis_app.py
```

Font installer uses internet only when explicitly invoked. It downloads three variable TTFs and their license notices into `assets/fonts/` from official Google Fonts repositories. No font files are included in the ZIP. The app starts offline with fallback fonts if they are missing; inspect `FONT_STATUS` printed at startup to confirm active families. Inter is used for body text and SVGs, Space Grotesk for headings, JetBrains Mono for console and selected numeric labels. External SVG viewers may need Inter installed separately. Qt variable-font rendering and actual screen/DPI behavior require Windows verification.

## Design and visual workflows

- Exact selected artwork (`assets/hero.webp`, 1916 x 821) displayed in the dashboard with preserved aspect ratio. Contain/letterboxing prevents crop of the baked-in wordmark and illustration. The banner is illustrative, not scientific satellite imagery or a legal border map. The old repeated decorative globe and hero Explore button are removed.
- Compact configuration panels, collapsible sidebar, advanced options for passes/orbit, no outer page scrolling. Internal table/log scrolling remains available. Default launch maximized; manual layout audit captures 11 pages at 1000x640, 1280x720, 1600x900 logical pixels. Check audit.json AND screenshots (not a guarantee at all DPI settings).
- Catalog: actual SQLite records with search, history/index, source, age status; select a row and send the catalog ID/index to Orbital Mechanics. Default ID 0 uses historical ISS. Analyze the selected record at its epoch unless a UTC start is provided. Orbital analysis shows actual geographic ground track, altitude/speed, mean elements and frame-labelled vectors. Approximate mean-element geometry is not osculating geometry.
- Pass Explorer: time windows, peak elevation, benchmark, data table with filtering and a sampled example Skyplot (first pass of first satellite with a pass). Use wheel to zoom, drag to pan, double click to reset, hover plotted values where available. To view a different full pass skyplot, arbitrary-pass selection will need the next visualization release.
- Regional Coverage: editable rectangular bounds (not arbitrary polygon, polar or antimeridian crossing), grid maximum 100 cells, historical synthetic satellites. Natural Earth low-resolution geographic basemap, absolute 0–100% coverage and relative local contrast explicitly separated, site comparison and visibility timeline. Reference A is the region center; Reference B remains the historical comparison point. Color is sampled geometry, not continuous terrain or communication coverage.
- Dynamics: position and velocity differences, separate J2 detail, log10 positive position difference view (zeros omitted), three WGS84 ground tracks and conservation diagnostics. Differences are relative to SGP4, not truth errors. 3D playback and selectable trajectory view remain for the later visualization phase.
- Sensitivity: human-readable factor values, signed changes and paired tornado summary.
- Scientific Validation: import a real external reference CSV, seal provenance with explicit operator confirmation or use existing sealed CSV, compare using existing scientific validation tool. STK/Orekit summaries, matched rows and signed timing errors; old reference reports do not count for new manifest/predicted CSV. Internal self-check is never external evidence. External STK/Orekit execution and formal acceptance are NOT complete.
- ML: Prediction Studio uses the existing verified full dataset, stores 100 trees as numeric JSON, not pickle. First prediction fits the model once if needed; later predictions reuse it as long as dataset hash matches. Full generation or verified reuse rebuilds the model. Optional Compare with SGP4 runs only the requested scenario. Prediction output includes fixed historical epoch/longitude, model dataset hash, and experimental status. Do not extrapolate beyond 450–750 km, 40–70 degrees inclination, latitude ±60, mask 5/10/20, count 6/9/12/15/18, phase 0–1, 3 planes, 24 hours. Model performance reflects held-out group split; prediction not an operational forecast. The stored JSON is local, not executable, and not an external validation artifact. Old metrics remain usable only for their own dataset; no automatic 300-scenario generation on page load.
- Scenario archive: GUI passes, orbit, coverage, dynamics and sensitivity commands run in distinct directories under `output/runs/`. The manifest identifies input values, file digest (where relevant) and output hashes. Only successfully finished runs with all expected files are published. Changing parameters does not show a different station's old results. Existing command-line outputs are preserved and visible in Reports but are not automatically attached to current GUI configuration. ML predictions retain dated individual JSON results, training files retain their dataset hash. Validation retains its frozen manifest; compare with matching data only.

## Testing

218 declared tests: 185 independent passed in build environment, 29 require Skyfield and 4 require PyQt6. Test data used for the stored-forest numerical parity test is artificial, not actual simulated coverage. The complete suite was not run successfully in the build environment because Skyfield/PyQt6 are unavailable. Use the same previously locked Python environment for full validation. Do not tag as stable until the full suite and visual audit pass on your system. No external reference or 3D functionality is claimed.

## Git publication (only after successful tests)

```powershell
git status --short
git add README.md UX-UPDATE-v0.10.2.md UI-GUIDE.md install_fonts.py assets/hero.webp assets/maps/ assets/fonts/README.md batch_demo.py catalog_demo.py coverage_demo.py dynamics_demo.py orbit_demo.py ml_demo.py ml_predict.py ui/ tests/test_ui_charts.py tests/test_ui_qt.py tests/test_ui_overhaul.py
git diff --cached --stat
git commit -m "feat: redesign Pleiades workspace and add cached ML prediction"
git push origin main
git tag -a v0.10.2 -m "ASTRAVIS v0.10.2 - Pleiades product overhaul"
git push origin v0.10.2
git status
git tag
```

Downloaded fonts stay local by default: if publishing font binaries later, include their original OFL license notices and review redistribution terms. Use `git status` to check for uncommitted earlier releases. Do not fabricate older tags or force-push. Preserve `requirements-lock.txt` since no dependencies changed.
