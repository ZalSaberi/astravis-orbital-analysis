# ASTRAVIS — Iran panorama / responsive hero

For v0.14.0. Close ASTRAVIS, back up `ui/visual_widgets.py`, then extract this archive into the existing Codes directory. The old hero.webp and the custom sidebar in main_window.py remain untouched.

- The new 2172×724 WebP is illustrative generated artwork, not live imagery or a verified photograph of a specific satellite.
- Full-bleed aspect-preserving cover: no blank side strips. Very wide or tall viewports crop edges; some of the satellite or geography may be outside the frame.
- Qt draws the title and tagline independently, using the existing application fonts and size constraints. No added dependency.
- The former maximum height of 430px is removed; layout allocates the banner its share of available space.
- Five independent geometry tests pass; Python source compiles. PyQt6 is unavailable in the build environment, so actual Windows rendering is not verified here.

Run: `python -m unittest discover -s tests -p test_banner_cover.py -v` then `python astravis_app.py`.
