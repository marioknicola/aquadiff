# AQUADIFF user guide

How to run an AQUADIFF diffusion QA analysis on one phantom session, and what it produces.
AQUADIFF (**A**utomated **Qu**ality **A**ssurance for **Diff**usion) is a fork of
[MR-BIAS](https://github.com/JamesCKorte/mrbias); see the [README](../README.md) for background.

## 1. Install (once)

```bash
git clone https://github.com/marioknicola/aquadiff.git
cd aquadiff
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements-lock.txt
```

`requirements-lock.txt` holds the versions AQUADIFF was tested with (Python 3.13).

## 2. Scan the phantom

Use the CaliberMRI Model 128 diffusion phantom at room temperature and the site protocol:
a 3D T1 temperature series before and after, and four identical DWI passes
(b = 0, 500, 1000, 1500, 2000 s/mm²). All four passes must be acquired **and reconstructed**
the same way (same matrix, no extra interpolation); AQUADIFF flags any difference.

Export the whole session as DICOM into one folder.

## 3. Set the temperature and check the config

Open [config/gstt/diffusion_gstt_siemens_vida_3T.yaml](../config/gstt/diffusion_gstt_siemens_vida_3T.yaml):

- `temperature_celsius`: the phantom temperature read from the liquid-crystal thermometer on the
  T1 temperature series (average of pre and post). The reference ADC is interpolated to it.
- `phantom_serial_number`: `128-0258` (our phantom). Its certificate values are in
  `mrbias/roi_reference_values/diffusion_phantom/sn_128-0258/`.
- `output_directory`: where results go.
- `master_spreadsheet`: the master spreadsheet to update (see below).
- `include_appendices`: `False` for a two-page report.

Keep a copy of the config per scanner if settings differ.

## 4. Run

```bash
python examples/gstt/run_gstt_diffusion.py <dicom_folder> [config.yaml]
```

With no config given, the GSTT Vida config above is used. A run takes about one to two minutes;
progress is printed and also written to `mri_bias.log`.

## 5. Outputs

Each session gets its own sub-folder of `output_directory`, named
`<institution>_<scanner>-<field>-<serial>_<date>-<time>`:

| File | Contents |
|---|---|
| `aquadiff_report.pdf` | Page 1: one-page summary. Then the detail pages as appendices (image sorting, vial detection, curve fits per pass). Last page: version, changes and credits |
| `aquadiff_results.xlsx` | Sheets: Summary (per vial), Per-pass fits, Protocol checks, Image sorting, Run info |
| `repeatability_metrics.csv` | Mean ADC, SD, RC, CV and bias per vial (MR-BIAS format) |
| `dw_00N_.../` | Per-pass curve-fit data |
| `data_map_000.csv`, `mri_bias.log` | Series-to-analysis map and full log |

### The summary page

- **Cards**: overall grade (the worst vial), largest bias, largest CV across the passes, and the
  temperature used.
- **Vial table and chart**: reference ADC, mean ADC over the passes, bias, CV, RC and grade for
  each of the 13 vials. Grades use provisional local bands on |bias|: Excellent ≤ 5%,
  Good ≤ 10%, Poor ≤ 30%, Very poor above (`bias_grade_bands_percent`).
- **Session**: phantom and which reference values were used, scanner, AQUADIFF version and
  code revision.
- **Protocol checks**: any DWI pass whose matrix, pixel size, slice thickness, TE or TR differs.
- **Appendices**: page numbers of the detail pages.

Metrics: bias = 100 × (mean − reference) / reference; CV = 100 × SD / mean over passes;
RC = 2.77 × SD.

### The master spreadsheet

Every run also adds **one summary row for the session** to the master spreadsheet (default
`<output_directory>/AQUADIFF_QA_master.xlsx`), so results can be tracked over time. It has:

- an **All sessions** sheet, and
- **one sheet per scanner** (named from the model and serial number).

Each row holds: scan date and time, scanner, serial number, field strength, site, phantom,
reference values used, temperature, overall grade, largest |bias|, largest CV, mean bias and
mean ADC for water and each PVP concentration, the number of protocol warnings, AQUADIFF version
and code revision, analysis time, and the path of the PDF report.

Running the same session again **updates its row** instead of adding a duplicate (rows are
matched on scanner serial, scan date and scan time). Set `master_spreadsheet: ""` to switch it off.
Close the spreadsheet in Excel before a run: on Windows an open file cannot be updated.
