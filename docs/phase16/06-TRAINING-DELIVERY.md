# Training and delivery register

## Training evidence (RFP section 4)

| Learning topic | Practical exercise / code | Evidence to record |
|---|---|---|
| Orbital mechanics and LEO | Interpret TLE mean elements, period and ground track (`orbital_analysis.py`) | Actual exercise, date, participant |
| TLE and propagation | Import a real record; inspect epoch, compute SGP4 state (`catalog.py`, `core.py`) | Source record, sample output, explanation |
| Computational programming | Unit tests, interval merging, batch and error handling | Actual code review/test log |
| Spatial processing | Compare point/grid coverage and visualize limitations | Screenshot, grid and interpretation |
| Engineering validation | Reproduce one scenario in STK and Orekit, compare independent outputs | Real outputs, settings and error report |

Record participant, source/course, date, duration, exercise, result and reviewer in a training log. Do not claim completion or hours without records. RFP learning themes are distinct from the engineering acceptance criteria.

## Repository/release review

```powershell
git status --short
git log -1 --oneline
git ls-tree -r --name-only HEAD | Select-String 'phase15|emergency|scientific_acceptance|stk_reference|AccessReference|banner_geometry|overview_identity'
git check-ignore data/catalog.sqlite3 output/phase15/benchmark.json .venv/Scripts/python.exe
git diff --stat
```

Inspect results; `v0.14.1` and `v0.11.0` previously pointed to the same commit in the user's terminal. That does not establish the full tree. Do not delete or move published tags. Check that `data/`, `output/`, `.venv/`, Maven `target/`, caches, secrets, and licensed assets are excluded as appropriate. Do not run blanket `git add -A` without review. Stage this documentation separately using `git add PHASE16-DOCUMENTATION.md docs/phase16`. Review changes before commit. No automatic push or tag is performed.

## Short video outline (proposed 3–4 min; duration not prescribed by RFP)

| Segment | Demonstration |
|---|---|
| 0:00–0:25 | Title, purpose and geometric-only limitation |
| 0:25–0:55 | Catalog, published input provenance, epoch |
| 0:55–1:35 | Pass Explorer: time, station, table and peaks |
| 1:35–2:10 | Map and coverage, interpret one gap |
| 2:10–2:45 | Hypothetical emergency case, no communication guarantee |
| 2:45–3:30 | Real benchmark and dual-reference results when available; close with scope |

Use actual screen recording, not fabricated UI/results. If references are unfinished, label them as pending or defer recording the final evidence segment. Avoid showing credentials or unrelated private data.

## Final handover checklist

- [ ] Real Phase 15 dataset and both independent reference calculations
- [ ] Reviewed performance and error evidence
- [ ] Full regression suite and fresh Windows launch / GUI review
- [ ] Verified GitHub tree, dependency lock, authorized assets and execution guide
- [ ] Scientific and technical documentation updated with actual evidence
- [ ] Training evidence and short actual demonstration video
- [ ] External review / handover approval

This pack is a documentation baseline, not a completed final delivery or acceptance certificate.
