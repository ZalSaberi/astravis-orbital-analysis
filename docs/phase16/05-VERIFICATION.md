# Verification register and acceptance evidence

**Current state: incomplete.** The following values come from the supplied v0.14 report archive or the user's subsequent terminal excerpts, not a new local run in this documentation phase.

| Evidence | Observed result | Interpretation |
|---|---|---|
| `batch_50_1d.json` | 50 synthetic objects, 24 h, 0.397400 s, 230 passes, one repeat | Preliminary only |
| `batch_100_7d.json` | 100 synthetic objects, 7 days, 2.880838 s, 3173 passes, one repeat | Extended internal capability, not acceptance |
| `runs/emergency-151349ed5da4/output/emergency_report.json` | 12 synthetic objects, 9 cells, 26.6964% weighted coverage | Hypothetical demonstration, not actual service |
| `ml/full/metrics.json` | 300 fictional scenarios; RF test MAE 6.2372 percentage points, RMSE 7.6191, R² 0.6855 | Optional experimental surrogate |
| `validation/acceptance_report.json` | REVIEW_REQUIRED, STK MISSING, Orekit MISSING, benchmark INVALID | Earlier self-check data, not independent validation |
| Phase 15 unit tests | 13/13 successful per user | User-reported; full post-patch regression still to verify |
| Orekit build | BUILD SUCCESS, 19.387 s, 2026-12-23 05:05:42 +03:30 | Compiled Java; no reference calculation yet |
| CelesTrak HTTPS | HTTP 200 on homepage per user | Connectivity confirmed at that moment; GP download not yet evidenced |

## Final acceptance register — do not fill without evidence

| Gate | Required | Actual / status |
|---|---|---|
| Source | Published input, >=50 eligible unique LEOs, provenance and common TLE | PENDING |
| ASTRAVIS | Real frozen input, all 100 cases (50 x 2 masks) | PENDING |
| Speed | 5 runs, maximum <=10 s, agreed PC | PENDING |
| STK | Actual independent run, settings reviewed, max AOS/LOS <=30 s | PENDING |
| Orekit | Actual independent run, settings reviewed, max AOS/LOS <=30 s | PENDING |
| Matching | Per reference: >=30 complete matches, >=10 objects, both masks; zero missed/extra/ambiguous | PENDING |
| Peak / duration | Report metrics and inspect anomalies | PENDING |
| Emergency scenario | Review recorded geographic demonstration and limitations | Preliminary synthetic only |
| Delivery | Source, docs, video, verified launch and sign-off | PENDING |

The RFP asks one reference, but this team requires both. Evidence integrity and operator declarations do not equal authenticity or observed orbital truth. Record the actual versions, EOP/UTC coverage, station height, SGP4 settings, time limits, CPU, RAM, OS, data acquisition time, source URL, hashes, raw reports and logs. STK access constraints and peak sampling must be reviewed. Orekit build success does not establish data coverage or successful computation. Independent STK execution remains unverified.

## Final report contents

Collect actual `dataset_provenance.json`, `manifest.json`, `reference_elements.tle`, original source, `astravis.csv`, `stk.csv`, `orekit.csv`, peaks, seals, benchmark, `phase15_acceptance.json`, `phase15_summary.csv`, detailed provider reports, logs and reference settings. Use the same frozen input. Archive only material authorized for sharing. A reviewer must determine formal acceptance, even if the script status is `SUBMITTED_EVIDENCE_READY_FOR_REVIEW`. Never copy synthetic or self-check results into these fields.
