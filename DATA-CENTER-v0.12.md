# ASTRAVIS v0.12.0 — Online Data Center

## Scope
This update preserves the Pleiades design, all orbital engines, and Earth imagery. It adds public group/ID GP downloads, diagnostics and an explicit review of interrupted requests, a local inventory and selected OMM input to both point and rectangular regional access calculations. It does NOT certify satellite communication service, locate trapped people, or complete the civil emergency planning/independent reference validation milestones. Public group membership is not proof of operational service or terminal compatibility.

## Install on Windows
Close the app and other catalog jobs. Back up `data/catalog.sqlite3` (do not delete it) and keep `.venv`, `.git`, existing `data`, `output`, and `requirements-lock.txt`. Extract the update ZIP into `Codes`, replacing only matching source files. No new Python dependencies. Use the existing virtual environment.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_data_center.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
```

Expected: 16 new independent data-center tests; 264 discovered tests in total including one new Qt regression. The build environment ran 225 dependency-independent tests successfully. 39 were not run in that selected suite; full execution requires Skyfield and PyQt6. Provider connection is not verified by mocked network tests.

## Recover a legacy PENDING or FAILED record
```powershell
.\.venv\Scripts\python.exe data_center.py status
```
`wait_seconds` is the remaining global local cooldown. Do NOT clear the database or repeatedly request data. Inspect the error, provider policy and ensure all other fetch jobs have stopped. After the cooldown has elapsed, explicitly acknowledge the failed/interrupted request:

```powershell
.\.venv\Scripts\python.exe data_center.py recover --confirm-stopped
```

This changes only fetch status to REVIEWED. It makes no network request and does not erase the attempt timestamp or any element records. Then make ONE necessary request, e.g.:

```powershell
.\.venv\Scripts\python.exe data_center.py sync-id 25544
.\.venv\Scripts\python.exe data_center.py status
```

Do not immediately run a group request after the ID request. For a group-based workflow, choose ONE group instead of an ID. Examples: `stations`, `weather`, `education`, `amateur`, `iridium-NEXT`, `orbcomm`, `globalstar`. Each is a selectable public group, not a local service availability assessment. Choose only the dataset required; never run all groups in sequence. HTTP failures remain blocked until reviewed, even after two hours. If provider blocks access, stop and follow the provider guidance. See https://celestrak.org/usage-policy.php and https://celestrak.org/NORAD/documentation/gp-data-formats.php. An existing locally obtained CSV/JSON can still be imported offline via the catalog.

## Graphical workflow
Satellite catalog → Online Data Center. Inspect status and epoch, choose one public group or catalog ID, and sync. The execution log reports the result; status can be refreshed without network activity. Table displays the most recent record per ID, age at the present UTC, and approximate LEO class based on Kepler-derived perigee/apogee of 0–2000 km. The inventory is not the whole satellite population. The age flag is a project guard, not a guaranteed prediction accuracy.

Select explicit rows (Ctrl/Shift) and days; choose Pass Explorer or Regional coverage. The app creates an immutable-by-convention local JSON snapshot plus a provenance sidecar in `data/selections/`, checks 1–100 unique OMM records, approximate LEO and the seven-day guard over the whole selected interval. It does not silently substitute synthetic data. Set the observation point or rectangular region and other analysis options before computing. Both file-based CLIs require a timezone-aware start, exact element count and valid age across the entire interval. Existing synthetic workflows remain available when no file is supplied. Reports identify local-file vs synthetic inputs; use source/epoch/selection sidecar for provenance. Selection currently requires OMM, not a mixed TLE/OMM export.

`Satellite visualization` → Current UTC → choose up to 8 objects → Build tracks → Follow UTC. After sync from the Data Center, use the cache; do not immediately sync the same data again. Switching mode or starting a sync clears old tracking visuals; an expired Follow UTC window clears the report rather than showing the old position as current. This is SGP4 estimation, not live telemetry.

## Acceptance checks
1. Existing SQLite records remain intact after migration and explicit recovery.
2. A single legitimate download yields OK, a recent epoch and no unexpected ID; if it fails, keep the exact diagnostic and stop.
3. Current UTC tracks display a current UTC date, not January 2014.
4. Selected real local elements drive point and regional reports; `data_kind=local_file` and IDs are correct.
5. Regression tests and actual Windows UI layout/smoke pass.
6. Only after these checks publish a clean source snapshot. Keep local DB, downloaded GP files, images cache, fonts and generated analysis outputs outside Git.

Remaining milestones: integrated civil emergency scenario workflow; real reference dataset and formal runtime tests, STK/Orekit external validation; final user documentation and packaging. This research software is not an operational rescue or communication service.
