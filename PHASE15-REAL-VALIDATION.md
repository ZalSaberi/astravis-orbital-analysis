# ASTRAVIS v0.15 — Real GP data and dual independent verification

## Scope and status

This additive update does not replace the UI, the existing catalog, or the previous reports. It requires both STK and Orekit as requested by the team. The RFP itself requires one independent reference; the dual-reference gate is a deliberate stronger team requirement. The thresholds remain 50 satellites, <=10 s for a typical workload, and <=30 s for AOS/LOS. For repeatability this workflow fixes 50 unique LEOs, 24 hours, one station, five benchmark repetitions, two masks (10/30 degrees), at least 30 complete matches spanning at least 10 satellites and both masks, zero missed/extra/ambiguous intervals. The default civil research station is the same hypothetical Mashhad study centre (36.3 N, 59.6 E, 0 m ellipsoid height, not a real emergency terminal). These extra test settings are methodological choices, not new RFP requirements.

No real 50-object dataset is bundled: the build environment could not download the official GP file. No external reference outputs have been generated. No synthetic data are used as fallback. Test-only artificial records in unit tests verify code behavior and are not reference evidence. Authenticity requires checking the actual provider and preserving its original file; checksums alone cannot authenticate a source.

## 1. Install and preflight

Extract the patch into Codes, keeping `.git`, `.venv`, `data`, `output`, current logo and hero. The only existing source replaced is `validation_tools/orekit/src/main/java/AccessReference.java` (adds peak elevation output). Back it up first. From PowerShell:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_phase15.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
java -version
mvn -version
```

Python needs the existing Skyfield/sgp4 stack. STK Desktop and its matching official Python API wheel (included in a compatible STK installation) are separate licensed prerequisites. Use an authorized install; no license bypass. Orekit needs JDK 17+ and Maven, plus Orekit-data with UTC and Earth orientation data covering the chosen epoch.

## 2. Acquire real GP elements once

CelesTrak public GP documentation: https://celestrak.org/NORAD/documentation/gp-data-formats.php
Usage policy: https://celestrak.org/usage-policy.php
Public amateur-satellite group CSV: https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=CSV
Historical source request: https://celestrak.org/NORAD/archives/request.php

Use an already acquired authorized source file if available. Otherwise, when the provider's cooldown allows, obtain one CSV from the official public group. Do not retry repeatedly, bypass an HTTP block, or change the data-center database cooldown. The group is a proposed civilian research source, not a guarantee of 50 eligible objects. If there are insufficient eligible records, obtain a suitable larger public archived collection under the provider rules. An archived real TLE file also works. No requirement to use today's data: a fixed real historical snapshot close to its epochs is scientifically preferable to a moving dataset. Never use `samples/iss_historical.csv` as a 50-object dataset.

Save the actual file under `data/phase15-source.csv` (or `.tle`) and record its actual acquisition UTC and URL. Example for a freshly acquired CSV:

```powershell
$acquired = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.ffffffZ')
.\.venv\Scripts\python.exe phase15.py prepare --file data/phase15-source.csv --source-url 'https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=CSV' --acquired-utc $acquired --confirm-public-source
```

Only use `--confirm-public-source` when you have actually verified the input provenance. For an older file replace `$acquired` with the actual acquisition timestamp. `--start` optionally fixes a specific UTC start. The default start is the first hour at or after the latest eligible epoch. The program accepts only public numeric-ID legacy-compatible LEO records (approximate perigee >=150 km, apogee <=2000 km), with epochs preceding the start and at most 72 hours old by the end of the run. It selects the lowest 50 eligible unique NORAD IDs, taking the latest record per ID, without looking at outcomes. If CSV/JSON OMM is supplied, sgp4 exports the common legacy TLE representation; this can round mean elements. The raw original input remains archived and the exact same TLEs are supplied to all three engines. No live telemetry or observed truth is inferred. If a valid OMM cannot be represented in the common TLE format, preparation stops. A new `--folder` is required for a different frozen dataset. The existing dataset is not overwritten.

## 3. Run ASTRAVIS

```powershell
.\.venv\Scripts\python.exe phase15.py run-local
```

This produces ASTRAVIS windows/peak values and five measured 50-object runs, along with an incomplete audit until the independent references exist. The timing excludes network, file I/O and UI rendering. The real benchmark must be reviewed on the agreed reference PC. The code records the software versions, operating system, CPU identifier and same dataset hash. The current workflow is CLI-first; existing Validation UI uses the previous `output/validation` folder and is intentionally left unchanged to preserve local customizations.

## 4. STK (mandatory for the team)

Official STK Python guide: https://help.agi.com/stkdevkit/Content/python/pythonProgrammingGuide.htm
STK SGP4 guide: https://help.agi.com/stk/Content/stk/vehSat_orbitProp_msgp4.htm
STK access reports: https://help.agi.com/stk/SubSystems/dataProviders/Content/htmlStyles/Access/AccessStyles.htm

The adapter targets the legacy `agi.stk12`/`agi.stk13` Desktop Python API. Install the matching wheel from the legitimate STK installation if not present. Close unrelated STK scenarios first. The runner starts a new visible STK session, uses frozen local TLEs, two masks and the exact station/time from the manifest, disables automatic TLE updates and signal delay/aberration, then reads access windows and sampled AER peaks directly from STK. Run:

```powershell
.\.venv\Scripts\python.exe validation_tools/stk_reference.py --api 12
# use --api 13 only for the corresponding legacy STK 13 API
```

The adapter is source-reviewed and Python syntax-checked, not executed against STK in the build environment. API differences, licenses or unsupported Python versions may require adaptation. Do not seal failed/partial runs. It is also possible to generate the same tables manually using the instructions in `validation_tools/README.md`. Preserve the original STK project and raw reports. Manual export must include all cases, with explicit blank rows for no access, and each nonempty interval must have a peak row in `stk.peaks.csv`. Use the AERSummary/maximum elevation from STK, or a documented fine sampling scheme. The sample-based peak from this script is not an exact extremum. Review the saved scenario, check EOP settings and time/terrain/refraction/other constraints, and confirm the actual STK version; do not assume these settings are automatically verified.

## 5. Orekit (mandatory for the team)

Orekit data: https://gitlab.orekit.org/orekit/orekit-data
Maven setup: https://maven.apache.org/install.html
Orekit TLE docs: https://test.orekit.org/site-orekit-13.1.4/apidocs/org/orekit/propagation/analytical/tle/TLEPropagator.html

Use a valid local Orekit-data snapshot with EOP and UTC history covering the frozen interval, extracted under `data/orekit-data`. The existing pom pins Orekit 13.1.4. The revised Java code computes access using its own ElevationDetector (10 s max check, 0.001 s convergence) and samples/refines elevation extrema independently of ASTRAVIS. The runner has not been compiled or executed here because Maven and its dependencies are unavailable.

```powershell
Push-Location validation_tools/orekit
mvn compile exec:java '-Dexec.args=../../output/phase15/orekit_cases.tsv ../../data/orekit-data ../../output/phase15/orekit.csv' 2>&1 | Tee-Object -FilePath ../../output/phase15/orekit-run.log
$orekitExit = $LASTEXITCODE
Pop-Location
if ($orekitExit -ne 0) { throw 'Orekit failed; do not seal.' }
```

Review actual EOP coverage, UTC, model assumptions and outputs. The independent elevation peak uses a 5-second grid and local refinement; inspect unusual short or multi-peak passages. If no EOP coverage or data missing, resolve before sealing. Neither reference proves observed orbital truth or service availability.

## 6. Seal actual references and audit

Only after both references really ran and settings were reviewed, enter the actual software versions and notes. The following commands prompt you to avoid invented provenance. Include actual STK project and EOP/constraint details, and actual Orekit-data snapshot, Java/Maven versions in notes.

```powershell
$stkVersion = Read-Host 'Actual STK version'
$stkNote = Read-Host 'Actual STK project path, settings and EOP evidence'
.\.venv\Scripts\python.exe phase15.py seal --provider STK --version $stkVersion --note $stkNote --confirmed-settings
$orekitNote = Read-Host 'Actual Orekit-data snapshot, EOP coverage, Java/Maven versions'
.\.venv\Scripts\python.exe phase15.py seal --provider Orekit --version '13.1.4' --note $orekitNote --confirmed-settings
.\.venv\Scripts\python.exe phase15.py audit
```

`seal` records operator attestation and hashes, not digital signature or third-party certification. `audit` requires both independently generated reports, complete peak tables and matching frozen benchmark. The status `SUBMITTED_EVIDENCE_READY_FOR_REVIEW` is not formal acceptance; `formal_acceptance` is always false until external sign-off. AOS/LOS maximum <=30 seconds, zero extra/missing/ambiguous windows and sample criteria are tested for each reference; peak and duration errors are reported without inventing additional acceptance thresholds. No reference can be replaced by ASTRAVIS's own output. Matching windows from independent engines can still be very close because the input/model is shared. Review unexpected differences before delivery.

Report location: `output/phase15/`. Preserve original input, manifest, TLEs, all STK/Orekit outputs, run logs, settings and reports. The audit generates `phase15_acceptance.json`, `phase15_summary.csv`, `stk_report.json`, `stk_details.csv`, `orekit_report.json`, `orekit_details.csv` as applicable. Package `output/phase15/*` for review, excluding licensed proprietary files if sharing is not authorized.

## 7. Git

After tests and real reference runs, stage only code and documentation. Do not commit provider raw data without checking redistribution conditions, local output, licensed software, credentials or environment files.

```powershell
git add phase15.py PHASE15-REAL-VALIDATION.md tests/test_phase15.py validation_tools/stk_reference.py validation_tools/orekit/src/main/java/AccessReference.java
git diff --cached --stat
git commit -m "feat: add frozen real-data dual-reference scientific verification workflow"
git push origin main
```

Tag v0.15.0 only after reviewing the commit and evidence. Do not move previous tags. The patch itself is not a completed scientific acceptance.
