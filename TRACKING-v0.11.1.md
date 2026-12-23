# ASTRAVIS v0.11.1 — Blue Marble & online tracking

Requires the working v0.11.0 project; no new Python dependency. Close the app and overlay the update zip in Codes. Preserve .git, .venv, data, output, fonts, and requirements-lock.txt.

- Satellite visualization defaults to NASA Blue Marble HD (5400 × 2700), with bilinear sampling, antialiased edge, decorative lighting, atmospheric rim, and adaptive resolution while dragging. The viewport is still CPU-based orthographic rendering, not GPU terrain or a globe mesh. Map and globe use the same selected layer.
- Political map switches to the earlier offline Natural Earth map.
- Fetch NASA image: choose UTC date (default yesterday). One explicit WMS request for a 2048 × 1024 NOAA-20 VIIRS daily composite. Validated PNG is cached by date in data/earth_imagery. Select Blue Marble again to restore the historical background. Missing/transparent areas stay dark. Imagery date is independent of orbit time. Availability depends on NASA; not live video. No automatic retries.
- Sync & track online: prompts for a public catalog ID, uses existing CelesTrak CSV retrieval, then selects the requested object and builds current-time tracks on success. Existing two-hour global cooldown and fail-stop remain. If cooldown is active, use a previously saved fresh object with Current UTC / Build tracks instead. Follow UTC uses local SGP4 samples every 10 s; no network request per frame. Stale data age guard remains seven days. No spacecraft telemetry or actual communication availability.
- For testing use the historical ISS first, then online sync for ISS (25544) if allowed. Test NASA imagery on a known historical date (e.g. 2024-01-03), then recent date if desired. All online downloads need a working network and are not verified in the build environment.

PowerShell:
```
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_earth_imagery.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py
```

Keep the original v0.11.0 tag if already published. Commit and tag this update separately only after tests and visual/network checks. Never force-push or move existing tags. The two-phase Git procedure is in the accompanying chat instructions.
