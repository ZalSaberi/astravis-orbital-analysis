# Architecture and data dictionary

```mermaid
flowchart TD
  A[Local TLE or OMM / authorized CelesTrak import] --> B[Catalog and provenance]
  B --> C[Skyfield SGP4 core]
  C --> D[Access windows and batch]
  D --> E[Coverage, region and emergency]
  C --> F[Orbit state and visualization]
  D --> G[Qt dashboard and reports]
  E --> G
  F --> G
  B --> H[Frozen Phase 15 input]
  H --> I[ASTRAVIS]
  H --> J[STK independent]
  H --> K[Orekit independent]
  I --> L[Comparison and review]
  J --> L
  K --> L
```

| Layer | Files | Responsibilities |
|---|---|---|
| Data | `catalog.py`, `celestrak.py`, `data_center.py` | Validation, SQLite catalog, source, epoch, cache, guarded refresh |
| Physics | `core.py`, `orbital_analysis.py` | Station, TLE/OMM, state, look angles and events |
| Batch and coverage | `batch.py`, `coverage_analysis.py` | Multiple objects, merged windows, gaps, count, finite region sampling |
| Civil research | `emergency.py`, `emergency_demo.py` | Hypothetical emergency scenario, summary and map |
| Visualization | `tracking.py`, `earth_imagery.py`, `ui/tracking_page.py` | 2D/3D predicted tracks, Earth imagery, playback |
| Optional research | `dynamics.py`, `sensitivity.py`, `ml_engine.py`, `ml_predict.py` | Educational models and experimental surrogate |
| UI | `astravis_app.py`, `ui/main_window.py`, `ui/workspace.py`, `ui/charts.py`, `ui/visual_widgets.py`, `ui/theme.py` | Native PyQt6 workspace, background processes and charts |
| Reports | `ui/runs.py`, module-specific demos | Local run folders, metadata and hashes |
| Validation | `validation.py`, `validation_demo.py`, `scientific_acceptance.py`, `phase15.py`, `validation_tools/` | Common inputs, independent references, comparison and evidence review |
| Tests | `tests/` | Unit, integration and UI checks |

## Data fields (logical dictionary)

| Field | Type / units | Meaning |
|---|---|---|
| NORAD_CAT_ID / catalog_id | Integer | Public catalog identifier; not service eligibility |
| OBJECT_NAME / name | Text | Display name |
| EPOCH / epoch | UTC timestamp | GP reference time; not retrieval time |
| received_at / acquired_utc | UTC timestamp | Retrieval time as recorded by operator/application |
| source / source_url | Text | Data provenance |
| MEAN_MOTION | rev/day | GP mean motion |
| ECCENTRICITY | Dimensionless | GP mean eccentricity |
| INCLINATION, RA_OF_ASC_NODE, ARG_OF_PERICENTER, MEAN_ANOMALY | Degrees | GP mean angular elements |
| BSTAR | GP drag term | Used by SGP4, not a direct measured drag acceleration |
| latitude_deg, longitude_deg, height_m | Degrees, degrees, m | WGS84 station; ellipsoid height |
| start_utc, end_utc | UTC timestamp | Analysis boundaries or access window, by schema |
| mask_deg | Degrees | Minimum elevation |
| duration_s | Seconds | End minus start |
| peak_elevation_deg | Degrees | Highest candidate/sample/refined elevation within window |
| coverage_percent | % | Union duration divided by analysis duration |
| max_gap_s | Seconds | Longest no-access interval |
| source_sha256, manifest_sha256 | Hex string | Integrity digests, not provider authentication |

Field names differ across outputs; inspect each CSV header and JSON schema rather than assuming this logical dictionary is a single physical table. The SQLite schema is defined in `catalog.py` / `celestrak.py`. Do not edit fetch logs manually.

## Files and state separation

- Source code + documentation: version-controlled; no credentials, local caches, proprietary software or unpublished outputs.
- `data/catalog.sqlite3`, `data/orekit-data/`: local state; preserve between updates.
- `output/runs/`: UI run archives, not necessarily fresh.
- `output/validation/`: earlier validation workflow; may contain self-check only.
- `output/phase15/`: frozen real-data workflow, manifest, common TLE, independent reports and acceptance summary. This is the current evidence path; the existing GUI Validation page does not automatically ingest it.
- `.venv/`, `requirements-lock.txt`: preserve tested environment. Record actual installed versions before release. Never commit `.venv/`.

A hash detects content changes only; a matching hash does not prove authenticity or independent execution. Keep raw source, actual provider outputs and notes.
