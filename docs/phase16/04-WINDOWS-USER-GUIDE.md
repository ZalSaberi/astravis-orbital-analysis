# Windows user guide — research preview

## Existing environment

From the project directory (adjust path for other users):

```powershell
Set-Location 'D:\Work AghsiZadeh\Astravis\Codes'
$py = '.\.venv\Scripts\python.exe'
& $py -m pip check
& $py astravis_app.py
```

For a clean environment with Python 3.12: `py -3.12 -m venv .venv` and install the requirements using the committed, reviewed lock file if available: `& $py -m pip install -r requirements.txt -c requirements-lock.txt`. If no lock exists, install requirements in a separate clean environment, test, then freeze and review; do not replace the known-working environment indiscriminately. STK and Java/Maven are validation-only dependencies. No commercial AI API is required by the runtime. Font installation is optional; use authorized font sources. Do not distribute licensed binaries/fonts without review.

## UI navigation

| Page | Task |
|---|---|
| Overview | Review capacity, latest local timings, prior test evidence and RFP targets; do not mistake targets for achieved results |
| Satellite catalog | Import verified local TLE/OMM, inspect epoch and source; Online Data Center performs explicit guarded sync |
| Orbital mechanics | Inspect mean elements, state and ground track |
| Satellite visualization | 2D/3D, skyplot, time playback; estimated position, not live telemetry |
| Pass explorer | Select count, start/end interval, point, threshold and data source; read AOS/LOS and duration |
| Regional coverage | Define rectangular region and grid, inspect coverage and gaps |
| Emergency planner | Run hypothetical civil demonstration and inspect schedule, comparison and map |
| Orbit dynamics / Sensitivity lab / Machine learning | Optional educational research; not RFP gates |
| Validation | Previous validation workspace; Phase 15 audit is CLI-first |
| Reports & exports | Open original local run files, check timestamps and provenance |
| Diagnostics | Run regression suite; GUI smoke and layout checks from CLI |

Use explicit local data input for real runs. A synthetic default is only a demonstration, not scientific evidence. Do not describe the 3D view as live imagery of the satellite.

## Real dataset and independent references

Follow `PHASE15-REAL-VALIDATION.md`. Check `& $py data_center.py status` before any refresh. Honor cooldown and review failed attempts; no retries during cooldown. If the original authorized provider file and actual acquisition time are available, prepare it offline:

```powershell
# Only after verifying provenance; replace the timestamp and path with actual values.
& $py phase15.py prepare --file $actualSourceFile --source-url $actualSourceUrl --acquired-utc $actualAcquisitionUtc --confirm-public-source
if ($LASTEXITCODE -ne 0) { throw 'Preparation failed' }
& $py phase15.py run-local
if ($LASTEXITCODE -ne 0) { throw 'Local run failed' }
```

Do not overwrite a frozen evidence folder or substitute synthetic elements. If preparation fails after creating a partial folder, preserve it and use a separate `--folder` before the subcommand. Use the same folder for both runners and audit. Install STK and matching API from authorized sources; run STK and Orekit per Phase 15 guide, save logs, review settings, seal the actual reference outputs, then run `phase15.py audit`. Review `output/phase15/phase15_acceptance.json` and the full reference reports. `SUBMITTED_EVIDENCE_READY_FOR_REVIEW` is not formal acceptance.

## Troubleshooting

| Symptom | Action |
|---|---|
| Missing skyfield/sgp4/PyQt6 | Check interpreter path and `pip check`; use project venv |
| SSL handshake timeout | Check network/proxy and authorized HTTPS access; do not change cooldown or disable TLS verification |
| COOLDOWN | No new download; review status after elapsed time |
| Missing dataset_provenance.json | Prepare genuine source file first; stop on preparation failure |
| Fewer than 50 eligible objects | Obtain suitable authorized real dataset; no fabricated records |
| Maven build error | Verify JDK, Maven and dependencies; preserve build log |
| Missing Orekit data / EOP | Obtain verified official dataset covering epoch |
| STK API not found | Install matching API and valid licensed STK version |
| Old values in Overview | Check local report date and selected run; compare current Phase 15 audit manually |

## Checks before distribution

```powershell
& $py -m unittest discover -s tests -v
& $py astravis_app.py --smoke
& $py astravis_app.py --layout-audit
```

Run sequentially and inspect each exit status. Check all pages manually in dark/light modes, at compact and full size; verify actual creator links and responsive banner. Existing layout audit screenshots may be from earlier versions. A portable EXE is optional, not RFP-required; packaging and redistribution licensing are separate tasks.
