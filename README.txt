ASTRAVIS v0.14 — Overview identity update
Run from the root of your existing ASTRAVIS project:
  .\.venv\Scripts\python.exe <extracted-path>\apply_overview_update.py
The installer modifies only ui/main_window.py and ui/pleiades.qss, adds
ui/overview_identity.py and tests/test_overview_identity.py. It preserves
custom logo code, banner artwork, all scientific modules, and local data.
Backups: output/ui_backups/<timestamp>/ (existing files before update).
Tests: python -m unittest discover -s tests -p test_overview_identity.py -v
The quality card reads the latest output/test-results*.txt (UTF-8 or UTF-16).
It displays recorded test evidence, not live verification. Validation is
Pending or Review; no certification is inferred. RFP targets are labels,
not measured results. Links launch the OS browser or mail handler.
Sidebar navigation alone can scroll at compact window sizes.
Seven non-Qt tests passed; the link-click Qt test was skipped in the build
environment because PyQt6 is unavailable. Actual Windows rendering and OS
link handling remain to be tested.
