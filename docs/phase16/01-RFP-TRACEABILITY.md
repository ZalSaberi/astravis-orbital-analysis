# RFP traceability | ASTRAVIS

Source: `(LEO) satellites.docx`, Detailed Pre-growth Needs Statement, sections 4–7, pages 1–2. The revised proposal is the working scope; its approval is not evidenced here. Status reflects the available source snapshot and previous reports, not a fresh inspection of the user's Windows checkout.

| ID | RFP technical requirement | Implementation / evidence | Status |
|---|---|---|---|
| T01 | Valid LEO orbital data and appropriate propagation | `catalog.py`, `core.py`, `phase15.py`; historical ISS sample; real 50-object frozen source absent | Implemented; final dataset pending |
| T02 | Simultaneous analysis of at least 50 satellites | `batch.py`; prior synthetic 50/100-object runs | Demonstrated internally; real run pending |
| T03 | Define a geographic point or region and time interval | `Station`, `coverage_analysis.py`, `coverage_demo.py`, `emergency_demo.py`; GUI rectangle/grid and coordinates | Implemented; final UI check pending |
| T04 | Access start/end, duration, maximum elevation | `OrbitEngine.find_passes`, pass table; `validation_demo.py` | Implemented; independent comparison pending |
| T05 | Time table and coverage map | Pass Explorer, Regional Coverage, Satellite Visualization | Implemented; real-scenario review pending |
| T06 | Timing difference <=30 s relative to independent reference | `validation.py`, `scientific_acceptance.py`, `phase15.py`, STK/Orekit runners | NOT VERIFIED |
| T07 | Typical >=50-satellite computation <=10 s | Phase 15 `benchmark`; prior synthetic timings not acceptance | NOT VERIFIED |
| T08 | Complete hypothetical or real crisis-region scenario | Emergency Planner; saved synthetic demonstration | Demonstrated internally; real-data demonstration proposed |
| T09 | Language, architecture, library and UI chosen by team | Python, Skyfield/sgp4, PyQt6, SQLite | Implemented |

## Seven required deliverables (section 6)

| ID | Deliverable | Review evidence / remaining task |
|---|---|---|
| D01 | Executable prototype or dashboard | Launch `astravis_app.py`; verify clean Windows setup |
| D02 | Access table: start, end, duration | Pass Explorer and `astravis.csv` with derived duration; review real input |
| D03 | Ground track or geometric coverage map | Regional Coverage / Satellite Visualization; review chosen scenario |
| D04 | Emergency communication demonstration | Emergency Planner, hypothetical regional case; no real service claim |
| D05 | Independent validation report | Pending both STK and Orekit, per team decision |
| D06 | Source, technical documentation and execution guide | Source exists; this draft pack adds documentation; Git tree / fresh install pending |
| D07 | Short video of prototype | Pending recording of actual software |

## Educational requirements (section 4)

Orbital mechanics and LEO; TLE and propagation; computational software; spatial visualization and processing; engineering validation. See [training register](06-TRAINING-DELIVERY.md). Code implementation alone does not establish completion of a course or learning hours.

## Scope boundary

The RFP defines geometric visibility, not an actual link. Link budgets, hardware, ground-station construction and connection to satellite services are excluded. Live GP fetching, 100-object capacity, 7-day analysis, 3D playback, ML, J2 and sensitivity are added research capabilities, not independent RFP acceptance obligations. Both independent references are a stronger team requirement. Five timing repeats and two masks are methodological choices. The RFP does not mandate EXE installer, Excel, PDF reports or a polygon editor.
