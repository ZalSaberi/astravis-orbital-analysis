# Scientific method and assumptions

## 1. Inputs and orbit model

A public GP TLE or compatible OMM record contains mean elements and epoch, not observed instantaneous state or telemetry. SGP4 (Skyfield 1.53 with sgp4) is the authoritative prediction path. WGS84 is used for station geodetic coordinates; do not confuse that ellipsoid with the SGP4 gravity constants. Phase 15 OMM-to-TLE export explicitly uses WGS72; the common TLE representation may round original fields. Preserve raw input. Define UTC start/end with timezone and an elevation threshold; use inputs sufficiently close to epoch. `core.py` warns beyond seven days, whereas Phase 15 imposes a stricter 72-hour age limit across the complete window. The approximate LEO proxy for Phase 15 is perigee >=150 km and apogee <=2000 km.

For interpretation only, with mean motion n in revolutions/day, angular rate omega = 2*pi*n/86400 rad/s, period P = 86400/n s, approximate semi-major axis a = (mu/omega^2)^(1/3) km, eccentricity e, and approximate heights hp = a(1-e)-R and ha = a(1+e)-R. These are Keplerian proxies; not SGP4 propagation equations or precise osculating elements.

## 2. Geometry and events

Compute relative position r = r_sat - r_station in a common frame. In local east/north/up coordinates (E,N,U), slant range rho = sqrt(E^2+N^2+U^2), elevation = atan2(U,sqrt(E^2+N^2)), azimuth = atan2(E,N) modulo 360 degrees. Skyfield performs the frame and look-angle calculations; equations describe the geometry, not a separately implemented replacement. No atmospheric refraction is applied in `OrbitEngine.look`. Access is the condition elevation >= mask. Rise and set are paired; culmination and interval boundaries supply peak candidates. Boundary-clipped intervals are labeled; the 1 ms normalization applies only to small search conversion overshoots, not to arbitrary invalid events. Windows are treated as half-open [start,end) in coverage calculations.

## 3. Coverage and region

For analysis length T and union U of all access intervals, time coverage = 100 * duration(U)/T. Gap intervals are the complement of U, including initial/final gaps; maximum gap is the longest such interval. A sweep of start/end events counts distinct visible spacecraft; per-object overlapping intervals are merged before counting. Mean count is time-weighted. No-access first waiting time is undefined, not zero. Region metrics evaluate a finite grid; the area proxy uses latitude weighting, and all-sampled-points simultaneous access is a separate metric from the weighted mean of local coverage. Resolution and grid geometry affect estimates; unsampled locations are not guaranteed covered. The tracking footprint is a spherical visualization approximation, not the WGS84 access solver or a radio footprint.

## 4. Independent validation and performance

Freeze one published 50-object dataset, station, UTC interval and two masks (10/30 deg). Compare complete AOS/LOS windows using case identity and interval overlap; report missing, extra and ambiguous matches separately. Let d_i = t_prediction - t_reference: MAE = sum(abs(d_i))/N; RMSE = sqrt(sum(d_i^2)/N); max absolute error = max(abs(d_i)). Require both independent references to satisfy <=30 s maximum AOS/LOS, zero missed/extra/ambiguous windows and sample-adequacy checks (>=30 complete matches, >=10 satellites and both masks). Duration and elevation discrepancies are reported, without invented acceptance limits. Five independent repeated computations with 50 objects, 24 hours, one station, 10 deg; report maximum and median elapsed compute time, and require maximum <=10 s on the agreed PC. Exclude network, file I/O and UI rendering; report hardware/software. Actual settings, UTC/EOP coverage and engine versions must be reviewed.

## 5. Optional research modules

`dynamics.py` compares two-body and J2 propagation with SGP4 starting from a compatible state; their differences are not measured orbital truth. `sensitivity.py` performs controlled hypothetical parameter sweeps. `ml_engine.py` estimates simulated time coverage from fictional scenarios; train/test split by scenario family avoids related samples crossing sets. ML is not part of acceptance and cannot replace SGP4.

## 6. Limitations

No link quality, availability, service authorization, equipment compatibility, RF interference, terrain masking or operational guarantee. Agreement among engines sharing GP elements is cross-model consistency, not measurement validation. No real-time spacecraft telemetry or actual distress service. Educational or civil planning preview only.

## References (implementation and official documentation links)

- Source: `core.py`, `orbital_analysis.py`, `batch.py`, `coverage_analysis.py`, `tracking.py`, `phase15.py`, `validation.py`.
- Skyfield: https://rhodesmill.org/skyfield/earth-satellites.html
- CelesTrak GP formats: https://celestrak.org/NORAD/documentation/gp-data-formats.php
- STK developer documentation: https://help.agi.com/stkdevkit/Content/python/pythonProgrammingGuide.htm
- Orekit: https://www.orekit.org/ ; data: https://gitlab.orekit.org/orekit/orekit-data
