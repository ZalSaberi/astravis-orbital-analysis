# ASTRAVIS v0.13.0 — Civil Emergency Communication Planner

Research preview; geometric access only. This is a hypothetical civil disaster study, not a radio service, live emergency response tool, rubble detection system, or operational recommendation. No link budget, obstructions, antenna/device compatibility, authorization, terrain or real disaster data are modeled. Independent STK/Orekit acceptance is still pending.

## Upgrade

Close ASTRAVIS; extract the update ZIP into the existing Codes directory. Preserve `.git`, `.venv`, `data`, `output`, existing fonts, `.gitignore`, and lock file. No added Python dependencies. This update assumes v0.12.0. It neither contacts CelesTrak nor clears its cooldown.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_emergency.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py
```

Expected on the existing fully provisioned environment: 14 new tests, 278 total. Build environment: 12 new tests passed, 2 skipped due to missing Skyfield/PyQt6; 236 selected independent tests passed. Full discovery attempted without dependencies failed in existing Skyfield-dependent tests. Do not treat these as a Windows GUI or actual propagation test.

## Catalog correction

Search is local, not an Internet lookup. A search for an absent object now produces an explicit no-match message, matching object/record counts, a graphic summary of the local cache, and a Records table. The chart distinguishes matching objects from stored records and total objects. Successful GP sync still opens Online Data Center rather than the search-summary chart.

## New workspace

Workspace → Emergency planner. The default **synthetic** case uses 12 fictional satellites, historical epoch, a sample rectangle centered approximately on Mashhad (36.3 N, 59.6 E), ±0.25 degrees, 3×3 cells, 24 hours, 10° elevation mask, and 0 m WGS84 ellipsoidal height. Sample A is the center, B/C are formula-generated offsets, not verified or recommended real sites. Grid side 1–5, 1–100 elements, 1–7 days. Latitude/longitude and rectangle size are editable; arbitrary custom site lists, polygon outlines, terrain and communications-service modeling are not included. Site metrics are geometric comparisons, not location recommendations. The calculation uses the existing event-based engine, merging overlapping access intervals; gaps include the boundaries of the analysis. Weighted mean is a sampled spherical-area estimate; simultaneous percentage requires every sampled cell to have at least one visible selected satellite (not necessarily the same one). No timing or throughput acceptance is implied by regional runs.

Click Analyze research case. The results contain seven views: overview, access schedule, sample site coverage, longest geometric gap, geographic coverage map, sampled heatmap and visible count timeline. The Data & details tab lists site metrics; detailed pass/gap CSVs are in Reports. Results open only for matching scenario inputs and verified report hashes. Cancelled or incomplete GUI runs are not published in the archive.

## Local elements

Use `local_file` mode and Advanced settings → Elements file and Start UTC, or select fresh OMM rows in Online Data Center, set days, and click Emergency planner. Select a count matching the unique satellite records. Local file mode requires an explicit timezone-aware start. The seven-day epoch guard applies to the whole interval; it is not a guarantee of prediction accuracy. Historical local elements can be analyzed at their historical epoch only. Input file and per-element hashes are recorded. The local-file label alone does not establish operator source or data authenticity. Never silently substitutes synthetic data.

Example reproducible offline CLI smoke (small synthetic research case):

```powershell
.\.venv\Scripts\python.exe emergency_demo.py --mode synthetic --count 3 --grid 2 --days 1
```

The CLI creates a new timestamped folder under `output/emergency/`. GUI archives use `output/runs/emergency-*/output/` and the manifest. Each case produces eight files:

- emergency_report.json (source mode, UTC bounds, input hashes, settings, site metrics, grid aggregates, disclaimer, `formal_acceptance: false`)
- emergency_sites.csv (3 sample site metrics)
- emergency_region.csv (cell bounds, weighted sampling and coverage)
- emergency_windows.csv (union access windows by sample site)
- emergency_gaps.csv (geometric gaps by sample site)
- emergency_counts.csv (exact count segments by sample site)
- emergency_passes.csv (per-satellite event windows with clipping indicators)
- emergency_heatmap.svg (sample-cell heatmap)

## Git

Review `git status --short` and `git diff --stat` first. Stage only project source, docs, tests, and approved static assets; do not stage `.venv`, `data`, `output`, credentials, fonts downloaded locally, or caches. If older releases are not fully committed, review those changes before tagging. Do not move existing tags. After Windows acceptance, commit and tag `v0.13.0`; full scientific acceptance remains a separate release gate.
