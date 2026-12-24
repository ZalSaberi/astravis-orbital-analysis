<div align="center">

<h1>ASTRAVIS</h1>
<h3>Orbital Analysis Studio</h3>
<p><b>LEO satellite access · geometric coverage · orbital research</b></p>
<p>Scientific desktop software for emergency communication planning research.</p>
<p><sub>Developed by Grovity / Sepehr</sub></p>

<img src="docs/images/hero-banner.webp" width="100%" alt="Illustrative orbital panorama of Iran and the surrounding region">

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52?style=flat-square&logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat-square)
![SGP4](https://img.shields.io/badge/Propagation-SGP4-6454C9?style=flat-square)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Status](https://img.shields.io/badge/Status-Research%20Preview-8974D9?style=flat-square)

[Overview](#overview) · [Features](#highlights) · [Gallery](#workspace-gallery) · [Architecture](#architecture) · [Quick start](#quick-start) · [Validation](#scientific-verification) · [Contact](#creator--contact)

</div>

---

## Overview

**ASTRAVIS** is a modular scientific desktop application for low-Earth-orbit (LEO) satellite analysis. It transforms published orbital elements into estimated trajectories, geometric access windows and coverage indicators for a selected ground point or region. The workspace brings together Python-based numerical computation, an English PyQt6 interface, local orbital-data management and reproducible research workflows.

The project focuses on a civilian emergency-communication planning research use case. It also provides separate experimental tools for orbital dynamics, sensitivity studies and coverage regression.

> [!IMPORTANT]
> A geometric line of sight is not proof of an available communications service. ASTRAVIS does not establish a radio link, locate disaster victims, provide live satellite telemetry or guarantee emergency communications. Illustrative Earth artwork and historical/synthetic demonstrations are not current observational data.

## Highlights

<table>
<tr>
<td width="50%" valign="top">
<h3>🛰️ Orbital science</h3>
<ul><li>SGP4-based propagation using Skyfield</li><li>TLE and compatible OMM ingestion</li><li>Orbital elements, state vectors and ground tracks</li><li>WGS84 ground geometry and elevation constraints</li><li>Access windows, peak elevation and duration</li></ul>
</td>
<td width="50%" valign="top">
<h3>🌍 Coverage research</h3>
<ul><li>Point and gridded regional analysis</li><li>Temporal coverage and visibility counts</li><li>Access gaps and comparative site indicators</li><li>Geographic maps and coverage heatmaps</li><li>Hypothetical civilian emergency scenario</li></ul>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<h3>📊 Interactive desktop</h3>
<ul><li>13 dedicated workspaces</li><li>2D maps and interactive 3D Earth</li><li>Skyplot and time playback</li><li>Light/dark themes and responsive branding</li><li>Local reports and isolated run archives</li></ul>
</td>
<td width="50%" valign="top">
<h3>🔬 Research tools</h3>
<ul><li>Two-body and J2 model comparison</li><li>Orbital sensitivity experiments</li><li>Experimental coverage regression</li><li>Independent STK and Orekit verification workflow</li><li>Automated unit and integration checks</li></ul>
</td>
</tr>
</table>

## Workspace gallery

<!-- ASTRAVIS-GALLERY:BEGIN -->

> Screenshots captured from the locally installed desktop application (13 pages). Historical/synthetic examples and local reports may be shown; these images do not certify scientific acceptance.

<p align="center">
  <a href="docs/images/ui-collage.jpg"><img src="docs/images/ui-collage.jpg" alt="ASTRAVIS workspace gallery" width="100%"></a>
</p>

### Mission Overview

[![Mission Overview](docs/images/home.png)](docs/images/home.png)

### Explore the workspace

<table>
  <tr>
    <td width="50%" align="center"><a href="docs/images/catalog.png"><img src="docs/images/catalog.png" alt="Satellite Catalog" width="100%"></a><br><b>Satellite Catalog</b></td>
    <td width="50%" align="center"><a href="docs/images/orbit.png"><img src="docs/images/orbit.png" alt="Orbital Mechanics" width="100%"></a><br><b>Orbital Mechanics</b></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="docs/images/tracking.png"><img src="docs/images/tracking.png" alt="Satellite Visualization" width="100%"></a><br><b>Satellite Visualization</b></td>
    <td width="50%" align="center"><a href="docs/images/passes.png"><img src="docs/images/passes.png" alt="Pass Explorer" width="100%"></a><br><b>Pass Explorer</b></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="docs/images/coverage.png"><img src="docs/images/coverage.png" alt="Regional Coverage" width="100%"></a><br><b>Regional Coverage</b></td>
    <td width="50%" align="center"><a href="docs/images/emergency.png"><img src="docs/images/emergency.png" alt="Emergency Planner" width="100%"></a><br><b>Emergency Planner</b></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="docs/images/dynamics.png"><img src="docs/images/dynamics.png" alt="Orbit Dynamics" width="100%"></a><br><b>Orbit Dynamics</b></td>
    <td width="50%" align="center"><a href="docs/images/sensitivity.png"><img src="docs/images/sensitivity.png" alt="Sensitivity Lab" width="100%"></a><br><b>Sensitivity Lab</b></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="docs/images/ml.png"><img src="docs/images/ml.png" alt="Machine Learning" width="100%"></a><br><b>Machine Learning</b></td>
    <td width="50%" align="center"><a href="docs/images/validation.png"><img src="docs/images/validation.png" alt="Scientific Validation" width="100%"></a><br><b>Scientific Validation</b></td>
  </tr>
  <tr>
    <td width="50%" align="center"><a href="docs/images/reports.png"><img src="docs/images/reports.png" alt="Reports & Exports" width="100%"></a><br><b>Reports & Exports</b></td>
    <td width="50%" align="center"><a href="docs/images/tests.png"><img src="docs/images/tests.png" alt="Diagnostics" width="100%"></a><br><b>Diagnostics</b></td>
  </tr>
</table>

<sub>Click any screenshot to inspect the full-size image.</sub>

<!-- ASTRAVIS-GALLERY:END -->

---

## Application modules

| Workspace | Main purpose |
| :--- | :--- |
| 🏠 **Overview** | Research status, capacity, recorded timings and quality indicators |
| 🗂️ **Satellite Catalog** | Import, inspect and manage orbital elements; guarded online data access |
| 🌐 **Orbital Mechanics** | Orbital parameters, state vectors and ground-track analysis |
| 🛰️ **Satellite Visualization** | Estimated 2D/3D motion, skyplot and playback |
| ⏱️ **Pass Explorer** | Geometric access schedules, start/end times and peak elevation |
| 🗺️ **Regional Coverage** | Gridded point-based coverage, gaps and geographic maps |
| 🚑 **Emergency Planner** | Hypothetical civilian disruption scenario and comparative geometric coverage |
| 🧮 **Orbit Dynamics** | Numerical two-body and J2 comparisons with SGP4 |
| 🎚️ **Sensitivity Lab** | Controlled changes to research scenario parameters |
| 🧠 **Machine Learning** | Experimental coverage regression and model evaluation |
| 🧪 **Validation** | Phase 15 submitted evidence and separate legacy scientific checks |
| 📁 **Reports & Exports** | Local CSV/JSON/SVG outputs and run records |
| 🛠️ **Diagnostics** | Automated software tests and local engineering checks |

## Architecture

ASTRAVIS separates data acquisition, scientific calculation, analysis, desktop presentation and verification. Long-running analysis jobs are launched through Qt process workers rather than executed directly inside UI rendering callbacks.

```mermaid
flowchart TD
    A["Published TLE / OMM or explicitly labeled demo data"] --> B["Input validation and local catalog"]
    B --> C["SGP4 and orbital geometry"]
    C --> D["Access and coverage analysis"]
    C --> E["Orbital visualization"]
    D --> F["PyQt6 desktop workspace"]
    E --> F
    D --> G["Local CSV / JSON / SVG and run manifests"]
    B --> H["Frozen real-data verification input"]
    H --> I["ASTRAVIS"]
    H --> J["STK reference"]
    H --> K["Orekit reference"]
    I --> L["Comparison and evidence review"]
    J --> L
    K --> L
```

| Layer | Main implementation |
| :--- | :--- |
| Data management | `catalog.py`, `celestrak.py`, `data_center.py` |
| Orbital engine | `core.py`, `orbital_analysis.py`, `batch.py` |
| Coverage and visualization | `coverage_analysis.py`, `tracking.py`, `emergency.py` |
| Experimental research | `dynamics.py`, `sensitivity.py`, `ml_engine.py`, `ml_predict.py` |
| Desktop presentation | `astravis_app.py`, `ui/`, `assets/` |
| Verification | `validation.py`, `scientific_acceptance.py`, `phase15.py`, `validation_tools/` |

See the [architecture and data dictionary](docs/phase16/03-ARCHITECTURE-DATA.md) for a more detailed breakdown.

## Technology stack

| Technology | Role |
| :--- | :--- |
| Python 3.12 | Project development environment |
| PyQt6 | Native desktop interface and process orchestration |
| Skyfield / sgp4 | Orbital propagation and geometric calculations |
| NumPy / SciPy | Numerical processing and differential-equation models |
| scikit-learn | Experimental regression models |
| SQLite | Local catalog persistence |
| CelesTrak | Public GP orbital-element source |
| NASA GIBS | Optional contextual Earth imagery |
| Ansys STK / Orekit | Separate scientific reference workflows |
| unittest | Automated regression checks |

## Quick start

### 1. Clone the repository

```powershell
git clone https://github.com/ZalSaberi/astravis-orbital-analysis.git
cd astravis-orbital-analysis
```

### 2. Create the environment

On Windows with Python 3.12 installed:

```powershell
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
if (Test-Path requirements-lock.txt) {
    & $py -m pip install -r requirements.txt -c requirements-lock.txt
} else {
    & $py -m pip install -r requirements.txt
}
& $py -m pip check
```

Use the reviewed lock file if available. Resolve dependency conflicts rather than silently updating a previously verified environment. STK and Java/Maven are separate validation-only prerequisites.

### 3. Launch ASTRAVIS

```powershell
& $py astravis_app.py
```

The software supports local historical and explicitly labeled synthetic research examples. The bundled ISS sample is historical; it is not an up-to-date 50-object validation dataset. Online synchronization is optional and subject to source availability and provider usage restrictions.

### 4. Run diagnostics

```powershell
& $py -m unittest discover -s tests -v
& $py astravis_app.py --smoke
```

See the [Windows user guide](docs/phase16/04-WINDOWS-USER-GUIDE.md) for the page-by-page workflow and troubleshooting.

## Scientific verification

**Submitted evidence — 23 December 2026.** The original RFP requests at least 50 LEO objects, a typical computation within 10 seconds, and timing differences of no more than 30 seconds against one independent reference. The team additionally completed comparison against both STK and Orekit.

| Requirement | Target | Submitted result |
| :--- | :---: | :--- |
| Frozen public GP dataset | ≥ 50 objects | 50 real orbital objects from CelesTrak |
| Typical computation | ≤ 10 s | 0.278115100 s maximum, five local runs |
| Access timing difference | ≤ 30 s | 0.331733 s maximum across both references |
| Independent comparisons | ≥ 1 reference | STK 11.2.0 and Orekit 13.1.4 |
| Matched access windows | — | 261/261 per reference; 260 complete |
| Software regression | — | 322/322 recorded on Windows, before this display update |

| Comparison metric | STK 11.2.0 | Orekit 13.1.4 |
| :--- | ---: | ---: |
| Max AOS difference (s) | 0.331733 | 0.331596 |
| Max LOS difference (s) | 0.293441 | 0.293303 |
| Mean absolute AOS difference (s) | 0.049945456 | 0.050072958 |
| Mean absolute LOS difference (s) | 0.049654062 | 0.049504708 |
| Duration RMSE (s) | 0.080249088 | 0.080224295 |
| Peak elevation RMSE (deg) | 0.003175034 | 0.004074574 |
| Missed / extra / ambiguous windows | 0 / 0 / 0 | 0 / 0 / 0 |

The benchmark covered a 24-hour single-site geometric scenario, 50 real orbital objects and a 10-degree elevation mask. Five local computations averaged 0.277098460 seconds; the reported timing excludes online downloads. Reference comparisons used 100 cases (10 and 30 degree masks), the common frozen TLE dataset, and operator-attested independent reference settings. These results were obtained while development in Iran faced substantial Internet access difficulties; local engine timings are not Internet performance measurements.

**Status:** `SUBMITTED_EVIDENCE_READY_FOR_REVIEW`. Both reference reports record `PASS_ON_SUBMITTED_REFERENCE`; the benchmark records `TIMING_ON_SUBMITTED_REPORT_OK`. These are numerical comparisons, not observed orbit truth, guaranteed communication availability or formal RFP acceptance. Final approval remains external. The public dataset is supported by operator declaration and integrity hashes, not cryptographic source authentication.

The desktop Overview and Validation workspace read the local Phase 15 report and check its associated evidence hashes. Missing or inconsistent evidence is shown as unavailable rather than a numerical pass. The original reports and raw data remain under `output/phase15/` and are not distributed by this display update. Legacy synthetic results remain separate.

```powershell
.\.venv\Scripts\python.exe phase15.py audit
```

Read the [dual-reference workflow](PHASE15-REAL-VALIDATION.md), [scientific methodology](docs/phase16/02-SCIENTIFIC-METHOD.md) and [verification register](docs/phase16/05-VERIFICATION.md).

## Project structure

```text
astravis-orbital-analysis/
├── assets/                   # Artwork, maps and UI resources
├── ui/                       # PyQt6 workspace and charts
├── samples/                  # Historical sample orbital elements
├── tests/                    # Software and numerical regression tests
├── validation_tools/         # Independent reference adapters
│   ├── stk_reference.py
│   └── orekit/
├── docs/
│   ├── images/                # README screenshots and collage
│   └── phase16/               # Scientific and technical documentation
├── scripts/
│   └── update_readme_gallery.py
├── astravis_app.py
├── core.py
├── catalog.py
├── batch.py
├── coverage_analysis.py
├── tracking.py
├── emergency.py
├── phase15.py
├── requirements.txt
└── README.md
```

The tree is an overview of the intended source layout, not an exhaustive listing. Runtime databases, raw provider data, private files and generated results should remain outside tracked source unless explicitly reviewed for redistribution.

## Documentation

| Document | Content |
| :--- | :--- |
| [RFP traceability](docs/phase16/01-RFP-TRACEABILITY.md) | Requirements, acceptance gates and delivery items |
| [Scientific method](docs/phase16/02-SCIENTIFIC-METHOD.md) | Orbital geometry, assumptions and numerical methods |
| [Architecture & data](docs/phase16/03-ARCHITECTURE-DATA.md) | Software layers and data definitions |
| [Windows user guide](docs/phase16/04-WINDOWS-USER-GUIDE.md) | Installation and operational workflow |
| [Verification register](docs/phase16/05-VERIFICATION.md) | Recorded evidence and outstanding acceptance checks |
| [Training & delivery](docs/phase16/06-TRAINING-DELIVERY.md) | Training, documentation and demonstration plan |
| [Phase 15 dual validation](PHASE15-REAL-VALIDATION.md) | Frozen real-data workflow, STK and Orekit |

## Development roadmap

- [x] Orbital engine, data catalog and coverage workspaces
- [x] Interactive desktop and research tools
- [x] Hypothetical emergency-planning demonstration
- [x] Dual-reference verification framework
- [ ] Real 50-satellite dataset and final benchmark
- [ ] Independent STK and Orekit reference runs
- [ ] Final scientific report and reproducible delivery
- [ ] Final regression, demonstration video and release review

## Creator & contact

<table>
<tr>
<td valign="top">
<h3>Sara Saberi</h3>
<p>Developer · ASTRAVIS</p>
<p><a href="https://github.com/ZalSaberi"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-ZalSaberi-181717?style=flat-square&logo=github&logoColor=white"></a> <a href="https://www.linkedin.com/in/saberisara/"><img alt="LinkedIn" src="https://img.shields.io/badge/LinkedIn-saberisara-0A66C2?style=flat-square"></a> <a href="mailto:Zal.saberi.s@gmail.com"><img alt="Email" src="https://img.shields.io/badge/Email-Contact-EA4335?style=flat-square&logo=gmail&logoColor=white"></a></p>
</td>
<td valign="top">
<h3>Grovity / Sepehr</h3>
<p>Research and software development project team.</p>
<p>Scientific desktop software · Aerospace research</p>
</td>
</tr>
</table>

## References & repository notes

- [Skyfield documentation](https://rhodesmill.org/skyfield/) · [CelesTrak GP data formats](https://celestrak.org/NORAD/documentation/gp-data-formats.php) · [CelesTrak usage policy](https://celestrak.org/usage-policy.php)
- [Orekit](https://www.orekit.org/) · [STK documentation](https://help.agi.com/stk/) · [NASA GIBS](https://www.earthdata.nasa.gov/data/tools/gibs)
- Respect the applicable terms for third-party data, imagery, fonts and software. STK is a separate licensed product. No open-source license is asserted for this repository without an explicit license file.
- Screenshots illustrate the interface and may show historical or synthetic examples. Review all captures for private paths or data before publishing. The header artwork is illustrative, not live imagery.

---

<div align="center">
<b>ASTRAVIS · Orbital Analysis Studio</b><br>
<sub>Grovity / Sepehr · Research preview</sub>
</div>
