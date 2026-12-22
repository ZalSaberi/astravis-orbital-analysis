# ASTRAVIS v0.9 — UTC event boundary hotfix

Based on the original v0.9 archive. Copy core.py and the two new test files to the existing repository. Keep the existing environment, dependencies and data.

The reported ML full run stopped after 150/300 cases with Event outside analysis interval. Skyfield 1.53 searches in floating-point TT Julian days; converting a returned endpoint to UTC can produce a tiny discrepancy. This is a plausible cause, not a confirmed measurement from the failing computer.

The adapter normalizes an outside timestamp only if it is within 1 ms of the interval. A warning records the offset. Larger discrepancies still raise with exact UTC timestamps and offset. The strict pair_events function and model parameters remain unchanged. No missing data is skipped or replaced.

## Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_event_boundaries.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_ml_boundary_orbit.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe ml_demo.py --mode full
Get-Content output\ml\full\metrics.json
```

Expected: 7 isolated adapter tests, 1 replay test (30 cases), 176 total tests. In the build environment 147 independent tests passed; the 29 Skyfield-dependent tests and full physical data generation were not run because Skyfield was unavailable. If any error persists, report the exact code/event/start/end/offset fields; do not broaden the tolerance or skip the failing scenario.

Reference implementation: https://github.com/skyfielders/python-skyfield/blob/1.53/skyfield/sgp4lib.py and https://github.com/skyfielders/python-skyfield/blob/1.53/skyfield/searchlib.py
