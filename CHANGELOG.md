# AQUADIFF changelog

AQUADIFF (Automated QUality Assurance for DIFFusion) is a fork of
[MR-BIAS](https://github.com/JamesCKorte/mrbias) v2.0.0. This file lists what the
fork adds. Keep it in step with `AQUADIFF_CHANGES` in `mrbias/aquadiff_report.py`,
which prints the same list on the report's title page.

## 0.1.0 (16 December 2026)

- Restyled report: AQUADIFF title page with version, code revision and library
  versions, plus a clearer image sorting table.
- GSTT Siemens MAGNETOM Vida 3T diffusion configuration and a command-line run script.
- Pinned, tested dependencies (`requirements-lock.txt`); scikit-image declared;
  pandas held below 3.
- SimpleITK 2.x compatibility fix in shape-based diffusion ROI detection.
