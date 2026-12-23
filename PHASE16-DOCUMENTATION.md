# ASTRAVIS | Phase 16 — Documentation and delivery preparation

**Status: documentation draft, 2026-12-23.** The v0.15 scientific gate is open. No v1.0 or formal acceptance is asserted. Both STK and Orekit remain required by the team; the RFP itself requires one independent reference.

This additive pack adds only this index and `docs/phase16/`. It does not replace the existing README, source, UI, logo, banner, data, environment, or reports. It does not make network requests or run computations.

| Document | Purpose |
|---|---|
| [RFP traceability](docs/phase16/01-RFP-TRACEABILITY.md) | All technical/educational requirements and seven deliverables |
| [Scientific method](docs/phase16/02-SCIENTIFIC-METHOD.md) | Assumptions, equations, limitations |
| [Architecture and data](docs/phase16/03-ARCHITECTURE-DATA.md) | Actual modules, interfaces and data definitions |
| [Windows user guide](docs/phase16/04-WINDOWS-USER-GUIDE.md) | Installation, UI and real-data workflow |
| [Verification and evidence](docs/phase16/05-VERIFICATION.md) | Prior evidence, pending dual-reference runs, acceptance criteria |
| [Training and delivery](docs/phase16/06-TRAINING-DELIVERY.md) | Learning evidence, delivery and video checklist |

Use the existing `PHASE15-REAL-VALIDATION.md` for exact reference run commands and `UI-GUIDE.md` / `UX-UPDATE-v0.10.2.md` for historical UI details. The current Phase 15 audit is CLI-first and writes to `output/phase15`, not `output/validation`.

Before release, review the actual local commit, the full Windows regression suite and GUI, complete Phase 15 with real data, attach genuine evidence, and obtain acceptance. Do not publish a release tag merely because these documents exist.
