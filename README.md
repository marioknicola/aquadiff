<p align="center">
  <img src="assets/aquadiff_logo.png" alt="AQUADIFF logo (placeholder)" width="520">
</p>

# AQUADIFF

**A**utomated **Qu**ality **A**ssurance for **Diff**usion: diffusion-weighted MRI quality
assurance with the CaliberMRI (NIST/NCI/RSNA/QIBA) Model 128 diffusion phantom.

AQUADIFF is an in-house fork of [MR-BIAS](https://github.com/JamesCKorte/mrbias) v2.0.0 by
James C Korte and colleagues, developed by the MR Physics team at Guy's and St Thomas' NHS
Foundation Trust (GSTT). It is a work in progress and has not yet been validated for clinical
QA; the validation plan compares it with qCal. The logo is a placeholder.

What AQUADIFF adds is listed in [CHANGELOG.md](CHANGELOG.md). In short:

- **Report**: a one-page summary first (overall grade, vial table, bias chart, protocol checks);
  the MR-BIAS detail pages follow as appendices, or can be left out; version, changes and
  credits are on the last page.
- **Spreadsheets**: an Excel workbook per session and a master spreadsheet with one row per
  session, with a sheet per scanner, for tracking results over time.
- **Reference values**: our phantom's own certificate (serial 128-0258), with the reference
  ADC interpolated linearly to the phantom temperature.
- **Protocol check**: flags DWI passes whose matrix, pixel size, slice thickness, TE or TR differ.
- **Compatibility**: SimpleITK 2.x fix, pinned and declared dependencies.

Scanners supported first: Siemens (MAGNETOM Vida, Sola). Philips is not in scope yet.

## Quick start

```bash
git clone https://github.com/marioknicola/aquadiff.git
cd aquadiff
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements-lock.txt      # tested versions (or requirements.txt)
```

1. Read the phantom temperature from the liquid-crystal thermometer on the T1 temperature
   series (pre and post), and set `temperature_celsius` in
   [config/gstt/diffusion_gstt_siemens_vida_3T.yaml](config/gstt/diffusion_gstt_siemens_vida_3T.yaml).
2. Run the analysis on one session's DICOM folder:

```bash
python examples/gstt/run_gstt_diffusion.py <dicom_directory> [config.yaml]
```

Full step-by-step instructions and a description of every output are in the
[AQUADIFF user guide](documentation/aquadiff_user_guide.md).

Output goes to the config's `output_directory`, in a sub-folder per session:

| File | Contents |
|---|---|
| `aquadiff_report.pdf` | One-page summary first, detail pages as appendices, version and credits on the last page |
| `aquadiff_results.xlsx` | Summary, per-pass fits, protocol checks, image sorting, run info |
| `repeatability_metrics.csv` | Mean ADC, SD, RC, CV and bias per vial |
| `mri_bias.log` | Full analysis log |

Each run also adds one summary row for the session to the master spreadsheet
(`master_spreadsheet` in the config), on an "All sessions" sheet and a sheet per scanner, for
tracking QA results over time. Re-running a session updates its row instead of duplicating it.

### Example output

From the first test scan: CaliberMRI phantom 128-0258 on a Siemens MAGNETOM Vida 3T,
11 Dec 2026, four DWI passes (b = 0, 500, 1000, 1500, 2000 s/mm²), temperature entered as 20 °C.

**Page 1 of the report: the QA summary.** Overall grade, worst bias, repeatability, and per-vial
ADC against the phantom's own certificate (session details and protocol checks follow below it on the page).

![AQUADIFF summary page for the Vida pilot](documentation/assets/examples/summary_page.png)

**Appendix: vial detection.** The 13 vials are found automatically on the b = 0 image, with no
manual ROI placement.

![Automatic vial detection](documentation/assets/examples/vial_detection.png)

**Appendix: curve fits.** Mono-exponential fit of mean ROI signal against b-value for every vial,
with fitted and reference ADC.

![ADC curve fits for pass 1](documentation/assets/examples/curve_fits.png)

### AQUADIFF configuration options

In the `global` section of the config file:

| Option | Default | Meaning |
|---|---|---|
| `include_appendices` | `True` | `False` gives a two-page report (title and summary) |
| `master_spreadsheet` | `<output_directory>/AQUADIFF_QA_master.xlsx` | Path of the master spreadsheet; `""` switches it off |
| `bias_grade_bands_percent` | `[5, 10, 30]` | Upper limits of \|bias\| for Excellent, Good and Poor; above the last is Very poor. Provisional local bands |

### Phantom reference values

Certificate values live in `mrbias/roi_reference_values/diffusion_phantom/sn_<serial>/` as
`DW_3T_*.csv` (and `DW_1p5T_*.csv` where available). AQUADIFF uses them when
`phantom_serial_number` matches; otherwise it falls back to the MR-BIAS values for phantom
128-0155 and says so on the summary page. The same folder holds the thermometer cells' measured
transition temperatures.

## MR-BIAS documentation

The upstream MR-BIAS tutorials still apply to the analysis pipeline:

- [Installation](./documentation/how_to_install.md)
- [How to analyse diffusion images](./documentation/basic_analysis_diffusion.md)
- [Writing a configuration file](./documentation/writing_a_config_file.md) and
  [all configuration options](./documentation/configuration_options_all.md)
- [Adding a new scanner](./documentation/adding_a_new_scanner.md) and
  [an ROI template](./documentation/adding_a_roi_template.md)

## Credit and licence

AQUADIFF is built on MR-BIAS and keeps its BSD-3-Clause licence ([LICENSE](LICENSE)). Questions
about AQUADIFF go to the AQUADIFF maintainers, not to the MR-BIAS authors.

## Citation
If you use AQUADIFF, please cite the MR-BIAS papers it is built on:

*Korte, J.C., Chin, Z., Carr, M., Holloway, L. and Franich, R.D.*, 2023. [Magnetic resonance biomarker assessment software (MR-BIAS): an automated open-source tool for the ISMRM/NIST system phantom](https://doi.org/10.1088/1361-6560/acbcbb). Physics in Medicine and Biology.

*Korte, J.C., Norris, S.A., Carr, M.A., Holloway, L., Cahoon, G.D., Neijndorff, B., van Houdt, P. and Franich, R.D.*, 2025. [Open-source quality assurance for multi-parametric MRI: a diffusion analysis update for the magnetic resonance biomarker assessment software (MR-BIAS)](https://doi.org/10.1007/s10334-025-01252-4). Magnetic Resonance Materials in Physics, Biology and Medicine.










