# ASTRAVIS v0.14.0 — Scientific acceptance evidence

## Scope and gate

Offline review of frozen, historical research results. No live tracking, new propagation algorithm, or operational use added. Existing STK/Orekit comparison tools from v0.8 remain in place. The proposal requires 30 complete matched passes, 10 distinct satellites and at least two elevation masks; maximum AOS/LOS error <=30 s relative to STK, no missing/extra passes, and separate Orekit evidence. Both references are conservatively tested against the same gate in this software. Duration and peak elevation are supplementary metrics without agreed numeric thresholds. Five independent runs of the 50-object, 24-hour, one-station, 10-degree workload must be <=10 s maximum on an agreed reference computer. 100 objects / 7 days and regional workload are separate tests. The rectangular-region implementation does not yet satisfy the polygonal case in the proposal.

## Installation and tests

Extract the update into Codes, keeping `.git`, `.venv`, `data`, `output`, existing `.gitignore` and lock file. No new dependencies. Close the GUI first.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_scientific_acceptance.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scientific_acceptance.py
.\.venv\Scripts\python.exe astravis_app.py
```

Validation > Audit submitted evidence writes JSON and CSV. Visual results > Acceptance dashboard displays the current canonical evidence status; Data & details shows metrics. `EVIDENCE_INCOMPLETE` is correct when no independent reports are available. The process completing does not mean scientific acceptance. The audit never sets `formal_acceptance=true`.

## Frozen archival benchmark workflow

The existing `validation_tools/README.md` documents the reference adapters and exact common inputs. Use only a fixed archival research dataset agreed with the reviewer, with source, epoch, station, software versions and EOP provenance recorded. Do not substitute artificial fixtures or ASTRAVIS results for independent reference data. Do not overwrite valuable existing evidence folders. The GUI's default Prepare button uses synthetic fixtures, not a real acceptance dataset.

The existing self-check can be run separately:

```powershell
.\.venv\Scripts\python.exe validation_demo.py self-check
```

For an already-prepared archival manifest, the existing compute action now also writes `astravis.peaks.csv` and its integrity metadata. See the existing guide for STK and Orekit independent computations. The Java runner is unchanged; Maven, Orekit data, and licensed STK were not available for execution in the build environment. The reference software and raw results must be supplied by an authorized operator. Ansys documents the AERSummary report with per-interval min/max/mean elevation; reference source: https://help.agi.com/stk/SubSystems/dataProviders/Content/htmlStyles/Access/AccessStyles.htm .

Use the canonical filenames `stk.csv` and `orekit.csv` in the same folder as the frozen manifest, with corresponding `.csv.meta.json` from the existing `validation_demo.py seal` command. Preserve the actual software version, source archive, configuration and raw files. External reports must not be relabelled from test fixtures. For noncanonical paths the CLI accepts `--stk`, `--orekit`, and `--benchmark` and `--folder`. These explicit paths are not remembered by the GUI. The existing GUI import/compare command still works, but the new audit dashboard reads canonical files only.

## Supplementary peak elevation

The new optional sidecar is `<reference basename>.peaks.csv`, e.g. `stk.peaks.csv`. Exact header:

```
case_id,start_utc,end_utc,peak_elevation_deg
```

One row per actual nonempty access interval, using the exact same UTC endpoints as its parent reference CSV. The independent peak must be the maximum geometric elevation over that reference interval; record the reference search/sampling settings. No rows for empty cases. The STK AERSummary report can supply this statistic. The existing Orekit Java runner returns timing only; separate independently obtained peak results are still required. Do not fill missing values with zero or ASTRAVIS values. `scientific_acceptance.py --seal-peaks output/validation/stk.csv` records the integrity hashes of an already sealed reference and its peak sidecar, not an external certificate. Likewise for Orekit. ASTRAVIS computes its own sidecar during `compute`. Peaks are compared only for complete one-to-one matched intervals; duration error is LOS error minus AOS error. All errors are ASTRAVIS minus reference. Missing peaks remain missing. `--seal-peaks` does not generate independent values.

## Benchmark evidence

The existing `batch_demo.py` writes benchmark reports. Provide a saved report through `--benchmark`; the default canonical location is `output/batch_50_1d.json`. Audit checks the workload shape, five positive finite timings, maximum, unique object count, interval duration, no stale elements and basic metadata. It cannot prove the timing was measured on the agreed computer, prove dataset authenticity, or certify performance. Synthetic timing stays labelled synthetic. Keep the actual input data and machine specification with the report. 100-object/7-day, memory, and regional timings still need separate documented review.

## Outputs

- `acceptance_report.json`: recomputed reference comparisons, source hashes and provenance, duration/peak statistics, benchmark checks and limitations.
- `acceptance_summary.csv`: compact reviewer table.
- `EVIDENCE_INCOMPLETE`: missing or insufficient evidence, including missing peaks.
- `REVIEW_REQUIRED`: invalid evidence or failed gate.
- `SUBMITTED_EVIDENCE_READY_FOR_REVIEW`: both submitted timing comparisons and supplemental peak evidence present, plus a reported local-file timing meeting the workload target. NOT a certificate, not approval of peak error or the reference computer, not formal acceptance.

Existing reference report charts are historical snapshots; use the new dashboard for re-verification of canonical raw files. Integrity hashes are not signatures or proof of authenticity. A reference identical byte-for-byte to the ASTRAVIS CSV is rejected conservatively. No external reference results have been produced or bundled with this release.

## Build QA

Eleven new tests passed using artificial inputs. Full discovery on the build environment found 275 tests; 215 passed, 49 errors from missing Skyfield, 10 skipped, and one pre-existing ML replay failure with Skyfield absent. Baseline v0.13 in the same environment found 264 tests and identical failures/errors/skips. PyQt6 is unavailable; actual GUI rendering and SGP4 peak export still require the user's environment. Expected full installed suite count is 289 based on v0.13's 278-test target plus eleven, not an observed successful run. The user's v0.13 full 278-test result has not been supplied. Actual STK and Orekit reference computations, live catalog sync, formal timing, polygonal region, and final release are open.
