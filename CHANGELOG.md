# AQUADIFF changelog

AQUADIFF (Automated QUality Assurance for DIFFusion) is a fork of
[MR-BIAS](https://github.com/JamesCKorte/mrbias) v2.0.0. This file lists what the
fork adds. Keep it in step with `AQUADIFF_CHANGES` in `mrbias/aquadiff_report.py`,
which prints the same list on the report's title page.

## 0.3.1 (17 December 2026)

- Report page order: summary first, appendices, then the version, changes and credits page last.
- New [AQUADIFF user guide](documentation/aquadiff_user_guide.md): how to run AQUADIFF and what
  every output, including the master spreadsheet, contains.

## 0.3.0 (17 December 2026)

- Reference ADC values from the CaliberMRI certificate of our phantom (128-0258, 3.0 T,
  0-37 °C), chosen by `phantom_serial_number`; falls back to the MR-BIAS 128-0155 values
  with a warning on the summary page. Thermometer cell transition temperatures stored too.
- Reference ADC interpolated linearly to the phantom temperature (was: nearest table row).
- README rewritten for AQUADIFF (name, placeholder logo, quick start, outputs, options).

## 0.2.0 (17 December 2026)

- One-page summary at the front of the report, detail pages as numbered appendices
  (optional: `include_appendices` in the global config).
- Excel workbook per session (`aquadiff_results.xlsx`) and a master spreadsheet with
  one row per session, on an "All sessions" sheet and a sheet per scanner
  (`master_spreadsheet`).
- Protocol check: flags passes whose matrix, pixel size, slice thickness, TE or TR differ.

## 0.1.0 (16 December 2026)

- Restyled report: AQUADIFF title page with version, code revision and library
  versions, plus a clearer image sorting table.
- GSTT Siemens MAGNETOM Vida 3T diffusion configuration and a command-line run script.
- Pinned, tested dependencies (`requirements-lock.txt`); scikit-image declared;
  pandas held below 3.
- SimpleITK 2.x compatibility fix in shape-based diffusion ROI detection.
