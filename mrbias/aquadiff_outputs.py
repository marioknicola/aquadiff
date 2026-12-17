"""
AQUADIFF session outputs for diffusion phantom QA:

- a one-page summary placed after the title page, with the detail pages as numbered appendices
  (or left out, global option 'include_appendices: False');
- an Excel workbook per session;
- a master spreadsheet with one row per session, one sheet per scanner plus an 'All sessions' sheet
  (global option 'master_spreadsheet', default <output_directory>/AQUADIFF_QA_master.xlsx).
"""
import datetime
import io
from collections import OrderedDict
import os

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Table, TableStyle, Paragraph

import mrbias.misc_utils as mu
from mrbias.misc_utils import LogLevels
from mrbias import aquadiff_report as ar

# %bias grade bands: |bias| up to each limit gets that grade; above the last limit, the last grade.
# Defaults are the local bands used for the 2024 qCal pilot; provisional until limits are agreed.
DEFAULT_BIAS_BANDS = [5.0, 10.0, 30.0]
GRADE_NAMES = ["Excellent", "Good", "Poor", "Very poor"]
GRADE_COLOURS = [colors.HexColor("#1B7F3B"), colors.HexColor("#0E7C86"),
                 colors.HexColor("#C7781A"), colors.HexColor("#B3261E")]
GRADE_FILLS = ["#E3F2E7", "#DCEFF0", "#F8EBDA", "#F6DEDC"]

PROTOCOL_FIELDS = [("Rows", "Matrix rows"), ("Columns", "Matrix columns"), ("PixelSpacing", "Pixel spacing (mm)"),
                   ("SliceThickness", "Slice thickness (mm)"), ("EchoTime", "TE (ms)"),
                   ("RepetitionTime", "TR (ms)")]


# ------------------------------------------------------------------------------------------------
# data gathering
# ------------------------------------------------------------------------------------------------
def _clean(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v) in ("nan", "None"):
        return ""
    return str(v)


def grade_for(abs_bias, bands):
    for limit, name in zip(bands, GRADE_NAMES):
        if abs_bias <= limit:
            return name
    return GRADE_NAMES[len(bands)] if len(bands) < len(GRADE_NAMES) else GRADE_NAMES[-1]


def _pvp_labels(pooled):
    """Name each vial by PVP concentration, from the order of the reference ADC values (highest is water)."""
    refs = sorted(pooled["ref"].unique(), reverse=True)
    conc = {r: "%d%%" % (10 * i) for i, r in enumerate(refs)} if len(refs) == 6 else {r: "ref %g" % r for r in refs}
    labels, counts = [], {}
    for _, r in pooled.iterrows():
        cname = conc[r["ref"]]
        counts[cname] = counts.get(cname, 0) + 1
        base = "Water" if cname == "0%" else (cname + " PVP" if cname.endswith("%") else cname)
        labels.append((cname, "%s %s" % (base, "ABC"[counts[cname] - 1] if counts[cname] <= 3 else counts[cname])))
    return labels


def session_info(ss, experiment_config, n_passes):
    info = {"Scanner": "", "Scanner serial": "", "Field strength (T)": "", "Institution": "",
            "Scan date": "", "Scan time": ""}
    if ss is not None and ss.meta_data_df is not None and len(ss.meta_data_df):
        df = ss.meta_data_df
        dw = df[df["Category"] == "dw"]
        r = (dw if len(dw) else df).iloc[0]
        info["Scanner"] = " ".join(x for x in [_clean(r.get("Manufacturer")),
                                               _clean(r.get("ManufacturerModelName"))] if x)
        info["Scanner serial"] = _clean(r.get("DeviceSerialNumber"))
        info["Field strength (T)"] = _clean(r.get("MagneticFieldStrength"))
        info["Institution"] = _clean(r.get("InstitutionName"))
        info["Scan date"] = ar._fmt_date(r.get("SeriesDate"))
        info["Scan time"] = ar._fmt_time(r.get("SeriesTime"))
    info["Phantom"] = "CaliberMRI %s" % experiment_config.get_phantom_serial_number()
    info["Temperature (C)"] = experiment_config.get_temperature_celsius()
    info["Temperature source"] = "entered in the configuration file"
    info["DWI passes"] = n_passes
    info["Analysed"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    info["AQUADIFF version"] = ar.AQUADIFF_VERSION
    info["Code revision"] = ar.git_revision()
    return info


def protocol_checks(ss):
    """Compare the acquisition header of each DWI pass with pass 1."""
    rows, warnings = [], []
    if ss is None or ss.meta_data_df is None:
        return pd.DataFrame(), ["No DICOM session available for protocol checks"]
    df = ss.meta_data_df
    dw = df[df["Category"] == "dw"]
    sets = [s for s in pd.unique(dw["ImageSet"]) if s]
    for k, s in enumerate(sets):
        r = dw[dw["ImageSet"] == s].iloc[0]
        row = {"Pass": k + 1, "Image set": s, "Series": _clean(r.get("SeriesNumber"))}
        for col, name in PROTOCOL_FIELDS:
            row[name] = _clean(r.get(col))
        rows.append(row)
    tab = pd.DataFrame(rows)
    if len(tab) > 1:
        for name, values in _protocol_values(tab):
            if len(set(values)) > 1:
                groups = OrderedDict()
                for p, v in zip(tab["Pass"], values):
                    groups.setdefault(v, []).append(int(p))
                warnings.append("%s: %s" % (name, "; ".join("%s in %s" % (v, _passes(ps)) for v, ps in groups.items())))
    return tab, warnings


def _num(v, nd=2):
    try:
        return ("%%.%df" % nd % float(v)).rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(v)


def _passes(ps):
    if len(ps) == 1:
        return "pass %d" % ps[0]
    if ps == list(range(ps[0], ps[-1] + 1)):
        return "passes %d\u2013%d" % (ps[0], ps[-1])
    return "passes " + ", ".join(str(p) for p in ps)


def _protocol_values(tab):
    """Human-readable value of each checked header field, per pass (matrix and pixel size combined)."""
    def px(v):
        if isinstance(v, str) and v.startswith("["):
            v = [x.strip() for x in v.strip("[]").split(",")]
        if isinstance(v, (list, tuple)) and len(v) == 2:
            a, b = _num(v[0]), _num(v[1])
            return "%s mm" % a if a == b else "%s \u00d7 %s mm" % (a, b)
        return "%s mm" % _num(v)
    out = [("Matrix", ["%s \u00d7 %s" % (r, c) for r, c in zip(tab["Matrix rows"], tab["Matrix columns"])]),
           ("Pixel size", [px(v) for v in tab["Pixel spacing (mm)"]]),
           ("Slice thickness", ["%s mm" % _num(v) for v in tab["Slice thickness (mm)"]]),
           ("TE", ["%s ms" % _num(v, 1) for v in tab["TE (ms)"]]),
           ("TR", ["%s ms" % _num(v, 0) for v in tab["TR (ms)"]])]
    return out


def per_pass_table(mdl_list):
    frames = []
    for k, mdl in enumerate(mdl_list):
        d = mdl.get_summary_dataframe().copy()
        d.insert(0, "Pass", k + 1)
        frames.append(d)
    if not frames:
        return pd.DataFrame()
    d = pd.concat(frames, ignore_index=True)
    keep = ["Pass", "ImageSetLabel", "RoiIndex", "RoiLabel", "ADC (mean)", "ADC (std.dev.)", "ADC_reference",
            "ADC (mean percent error)", "Preprocessing", "ModelName", "PhantomSN", "PhantomTemp"]
    return d[[c for c in keep if c in d.columns]]


def vial_table(pooled, bands):
    t = pooled.copy().reset_index(drop=True)
    labels = _pvp_labels(t)
    t.insert(0, "PVP", [a for a, _ in labels])
    t.insert(0, "Vial", [b for _, b in labels])
    t["Grade"] = [grade_for(abs(b), bands) for b in t["bias (%)"]]
    order = {"%d%%" % (10 * i): i for i in range(6)}
    t["_o"] = t["PVP"].map(lambda p: order.get(p, 99))
    t = t.sort_values(["_o", "Vial"]).drop(columns="_o").reset_index(drop=True)
    return t.rename(columns={"ref": "Reference ADC", "mean": "Mean ADC", "std": "SD", "RC_st": "RC",
                             "CV_st": "CV (%)", "bias (%)": "Bias (%)", "RoiLabel": "ROI"})


# ------------------------------------------------------------------------------------------------
# summary page
# ------------------------------------------------------------------------------------------------
def _bias_chart_png(vt, bands, width_in, height_in):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=200)
    y = np.arange(len(vt))[::-1]
    lim = max(bands[1] * 1.6, float(np.nanmax(np.abs(vt["Bias (%)"]))) * 1.15)
    ax.axvspan(-bands[0], bands[0], color="#E3F2E7", zorder=0)
    ax.axvspan(-bands[1], -bands[0], color="#EEF6F7", zorder=0)
    ax.axvspan(bands[0], bands[1], color="#EEF6F7", zorder=0)
    cols = [GRADE_COLOURS[GRADE_NAMES.index(g)].hexval().replace("0x", "#") for g in vt["Grade"]]
    ax.barh(y, vt["Bias (%)"], color=cols, height=0.65, zorder=2)
    ax.axvline(0, color="#14213D", lw=1, zorder=3)
    for yy, b in zip(y, vt["Bias (%)"]):
        ax.text(b + (0.012 * lim if b >= 0 else -0.012 * lim), yy, "%+.1f" % b, va="center",
                ha="left" if b >= 0 else "right", fontsize=9, color="#14213D")
    ax.set_yticks(y)
    ax.set_yticklabels(vt["Vial"], fontsize=9)
    ax.set_xlim(-lim, lim)
    ax.set_xlabel("ADC bias against reference (%)", fontsize=9)
    ax.tick_params(axis="x", labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def _card(c, x, y, w, h, label, value, colour=ar.DARK, fill=colors.white):
    c.setFillColor(fill)
    c.setStrokeColor(ar.LINE)
    c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
    c.setFont(ar.FONT, 11)
    c.setFillColor(ar.MUTED)
    c.drawString(x + 14, y + h - 22, label)
    c.setFont(ar.FONT_BOLD, 24)
    c.setFillColor(colour)
    c.drawString(x + 14, y + 16, value)


def write_summary_page(c, info, vt, bands, warnings, appendix_index):
    pdf = mu.PDFSettings()
    W, H = pdf.page_width, pdf.page_height
    m = 40

    # header band
    c.setFillColor(ar.ACCENT_LIGHT)
    c.rect(0, H - 104, W, 104, stroke=0, fill=1)
    ar.draw_logo(c, m, H - 88, 72)
    c.setFont(ar.FONT_BOLD, 22)
    c.setFillColor(ar.DARK)
    c.drawRightString(W - m, H - 48, "Diffusion QA summary")
    c.setFont(ar.FONT, 13)
    c.setFillColor(ar.MUTED)
    c.drawRightString(W - m, H - 70, "  |  ".join(x for x in [
        info["Scanner"], ("%s T" % info["Field strength (T)"]) if info["Field strength (T)"] else "",
        "%s %s" % (info["Scan date"], info["Scan time"])] if x.strip()))

    # result cards
    worst = max(vt["Grade"], key=GRADE_NAMES.index)
    gi = GRADE_NAMES.index(worst)
    imax = int(np.argmax(np.abs(vt["Bias (%)"].values)))
    cv_max = float(vt["CV (%)"].max())
    cw, ch, gap, top = (W - 2 * m - 3 * 16) / 4.0, 70, 16, H - 124
    _card(c, m, top - ch, cw, ch, "Overall grade (worst vial)", worst, GRADE_COLOURS[gi],
          colors.HexColor(GRADE_FILLS[gi]))
    _card(c, m + (cw + gap), top - ch, cw, ch, "Largest bias: %s" % vt["Vial"].iloc[imax],
          "%+.1f%%" % vt["Bias (%)"].iloc[imax])
    _card(c, m + 2 * (cw + gap), top - ch, cw, ch, "Largest CV across %d passes" % info["DWI passes"],
          "%.2f%%" % cv_max)
    _card(c, m + 3 * (cw + gap), top - ch, cw, ch, "Temperature (%s)" % info["Temperature source"],
          u"%.1f \u00b0C" % float(info["Temperature (C)"]))

    # vial table (left)
    y_top = top - ch - 24
    hdr = ["Vial", u"Reference\n(\u00b5m\u00b2/s)", u"Mean ADC\n(\u00b5m\u00b2/s)", "Bias (%)", "CV (%)",
           u"RC\n(\u00b5m\u00b2/s)", "Grade"]
    rows = [hdr]
    for _, r in vt.iterrows():
        rows.append([r["Vial"], "%.0f" % r["Reference ADC"], "%.0f" % r["Mean ADC"], "%+.1f" % r["Bias (%)"],
                     "%.2f" % r["CV (%)"], "%.1f" % r["RC"], r["Grade"]])
    t = Table(rows, colWidths=[92, 74, 74, 62, 56, 62, 72])
    st = [("FONT", (0, 0), (-1, 0), ar.FONT_BOLD, 10), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
          ("BACKGROUND", (0, 0), (-1, 0), ar.DARK), ("FONT", (0, 1), (-1, -1), ar.FONT, 10.5),
          ("TEXTCOLOR", (0, 1), (-1, -1), ar.DARK), ("ALIGN", (1, 0), (-2, -1), "RIGHT"),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3.2),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2)]
    for i, (_, r) in enumerate(vt.iterrows(), start=1):
        st.append(("BACKGROUND", (0, i), (-1, i), ar.ROW_A if i % 2 else ar.ROW_B))
        g = GRADE_NAMES.index(r["Grade"])
        st += [("TEXTCOLOR", (-1, i), (-1, i), GRADE_COLOURS[g]), ("FONT", (-1, i), (-1, i), ar.FONT_BOLD, 10.5)]
    t.setStyle(TableStyle(st))
    tw, th = t.wrap(W, H)
    t.drawOn(c, m, y_top - th)

    # bias chart (right)
    cx = m + tw + 30
    cw_in, ch_pt = (W - m - cx) / 72.0, th
    png = _bias_chart_png(vt, bands, cw_in, ch_pt / 72.0)
    c.drawImage(ImageReader(png), cx, y_top - th, width=W - m - cx, height=ch_pt)

    # bottom: notes, protocol checks, appendices
    y = y_top - th - 30
    small = ParagraphStyle("s", fontName=ar.FONT, fontSize=10.5, leading=14, textColor=ar.DARK)
    col_w = (W - 2 * m - 40) / 3.0

    def block(x, title, lines):
        c.setFont(ar.FONT_BOLD, 12)
        c.setFillColor(ar.DARK)
        c.drawString(x, y, title)
        yy = y - 8
        for ln in lines:
            p = Paragraph(ln, small)
            pw, ph = p.wrap(col_w, H)
            p.drawOn(c, x, yy - ph)
            yy -= ph + 3

    band_txt = ", ".join(u"%s \u2264 %g%%" % (n, b) for n, b in zip(GRADE_NAMES, bands)) + \
        ", %s above" % GRADE_NAMES[len(bands)]
    block(m, "Session", [
        "<b>Phantom:</b> %s &nbsp; <b>Reference:</b> %s" % (info["Phantom"], info["Reference values"]),
        "<b>Scanner serial:</b> %s &nbsp; <b>Site:</b> %s" % (info["Scanner serial"] or "-", info["Institution"] or "-"),
        "<b>Analysed:</b> %s with AQUADIFF v%s (%s)" % (info["Analysed"], info["AQUADIFF version"],
                                                       info["Code revision"]),
        "<b>Grades</b> (provisional local bands on |bias|): %s" % band_txt,
        "<b>Metrics:</b> bias = 100 x (mean - reference) / reference; CV = SD / mean over passes; RC = 2.77 x SD",
    ])
    chk = ["<font color='#B3261E'><b>Differs:</b></font> %s" % w for w in warnings] + \
          (["All passes should be acquired and reconstructed identically."] if warnings else []) or \
          ["<font color='#1B7F3B'><b>OK:</b></font> all DWI passes have the same matrix, pixel size, "
           "slice thickness, TE and TR"]
    block(m + col_w + 20, "Protocol checks", chk)
    block(m + 2 * (col_w + 20), "Appendices", appendix_index or ["Detail pages not included in this report"])
    c.showPage()


# ------------------------------------------------------------------------------------------------
# footers, merging
# ------------------------------------------------------------------------------------------------
def _stamp_footers(pdf_path, info, sections, n_front):
    from pypdf import PdfReader, PdfWriter
    writer = PdfWriter(clone_from=pdf_path)
    n = len(writer.pages)
    for i, page in enumerate(writer.pages):
        w, h = float(page.mediabox.width), float(page.mediabox.height)
        buf = io.BytesIO()
        if i == n - 1:
            continue  # no footer on the title/version page (last page)
        oc = rl_canvas.Canvas(buf, pagesize=(w, h))
        oc.setFont(ar.FONT, 9)
        oc.setFillColor(ar.MUTED)
        oc.drawString(40, 16, "AQUADIFF v%s  |  %s  |  %s %s" % (ar.AQUADIFF_VERSION, info["Scanner"],
                                                              info["Scan date"], info["Scan time"]))
        oc.drawRightString(w - 40, 16, "Page %d of %d" % (i + 1, n))
        if i >= n_front:
            label = ""
            for k, (letter, name, start) in enumerate(sections):
                if i + 1 >= start:
                    label = "Appendix %s: %s" % (letter, name)
            if label:
                oc.setFont(ar.FONT_BOLD, 10)
                oc.setFillColor(ar.ACCENT)
                oc.drawRightString(w - 40, h - 18, label)
        oc.save()
        buf.seek(0)
        page.merge_page(PdfReader(buf).pages[0])
    with open(pdf_path, "wb") as f:
        writer.write(f)


def _appendix_sections(marks, n_front):
    """Group the raw page marks into lettered appendices with their first page in the final report."""
    groups = []
    import re
    for name, page in marks:
        key = name.split(",")[0] if name.startswith("Vial detection") else name
        key = re.sub(r"\bdw_(\d+)\b", lambda m: "pass %d" % (int(m.group(1)) + 1), key)
        if groups and groups[-1][0] == key:
            continue
        groups.append((key, page))
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return [(letters[k % 26], name, page + n_front) for k, (name, page) in enumerate(groups)]


# ------------------------------------------------------------------------------------------------
# spreadsheets
# ------------------------------------------------------------------------------------------------
def _style_sheet(ws, header_row=1):
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    for cell in ws[header_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14213D")
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    for row in ws.iter_rows(min_row=header_row + 1):
        for cell in row:
            if isinstance(cell.value, float):
                cell.number_format = "0.00"

    def shown(v):
        return "%.2f" % v if isinstance(v, float) else ("" if v is None else str(v))
    for col in ws.columns:
        width = max(len(shown(c.value)) for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(10, width + 2), 60)


def write_workbook(path, info, vt, per_pass, proto_tab, warnings, sorting_df):
    run = pd.DataFrame([(k, v) for k, v in info.items()], columns=["Item", "Value"])
    for k, v in ar.build_details():
        if k not in ("AQUADIFF", "Code revision"):
            run.loc[len(run)] = [k, v]
    checks = proto_tab.copy()
    for col in checks.columns:
        num = pd.to_numeric(checks[col], errors="coerce")
        if num.notna().all():
            checks[col] = num
    if sorting_df is not None and "SeriesTime" in sorting_df.columns:
        sorting_df = sorting_df.copy()
        sorting_df["SeriesTime"] = [ar._fmt_time(t) for t in sorting_df["SeriesTime"]]
    warn = pd.DataFrame({"Protocol check": warnings or ["All DWI passes match pass 1"]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        vt.to_excel(xw, sheet_name="Summary", index=False)
        per_pass.to_excel(xw, sheet_name="Per-pass fits", index=False)
        if len(checks):
            checks.to_excel(xw, sheet_name="Protocol checks", index=False)
            warn.to_excel(xw, sheet_name="Protocol checks", index=False, startrow=len(checks) + 2)
        if sorting_df is not None and len(sorting_df):
            sorting_df.to_excel(xw, sheet_name="Image sorting", index=False)
        run.to_excel(xw, sheet_name="Run info", index=False)
        for ws in xw.book.worksheets:
            _style_sheet(ws)


def master_row(info, vt, warnings, report_path):
    row = {"Scan date": info["Scan date"], "Scan time": info["Scan time"], "Scanner": info["Scanner"],
           "Scanner serial": info["Scanner serial"], "Field strength (T)": info["Field strength (T)"],
           "Institution": info["Institution"], "Phantom": info["Phantom"], "Reference values": info["Reference values"],
           "Temperature (C)": info["Temperature (C)"], "Overall grade": max(vt["Grade"], key=GRADE_NAMES.index),
           "Largest |bias| (%)": round(float(np.abs(vt["Bias (%)"]).max()), 2),
           "Largest CV (%)": round(float(vt["CV (%)"].max()), 3)}
    for p, g in vt.groupby("PVP", sort=False):
        name = "Water" if p == "0%" else "%s PVP" % p
        row["%s bias (%%)" % name] = round(float(g["Bias (%)"].mean()), 2)
        row["%s ADC (um2/s)" % name] = round(float(g["Mean ADC"].mean()), 1)
    row["Protocol warnings"] = len(warnings)
    row["AQUADIFF version"] = info["AQUADIFF version"]
    row["Code revision"] = info["Code revision"]
    row["Analysed"] = info["Analysed"]
    row["Report"] = report_path
    return row


def _sheet_name(info):
    name = " ".join(x for x in [info["Scanner"].replace("Siemens Healthineers", "Siemens"),
                                info["Scanner serial"]] if x) or "Unknown scanner"
    for ch in '[]:*?/\\':
        name = name.replace(ch, "-")
    return name[:31]


def update_master(path, row, info):
    """Add (or replace) this session's row in the scanner's sheet and in 'All sessions'."""
    sheets = {}
    if os.path.isfile(path):
        sheets = pd.read_excel(path, sheet_name=None, dtype=str)
    key_cols = ["Scanner serial", "Scan date", "Scan time"]
    new = pd.DataFrame([row]).astype(str)
    for name in ("All sessions", _sheet_name(info)):
        df = sheets.get(name, pd.DataFrame(columns=new.columns))
        if len(df):
            same = (df[key_cols].astype(str) == new[key_cols].iloc[0].values).all(axis=1)
            df = df[~same]
        df = pd.concat([df, new], ignore_index=True).sort_values(["Scan date", "Scan time"])
        sheets[name] = df
    order = ["All sessions"] + sorted(k for k in sheets if k != "All sessions")
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        for name in order:
            df = sheets[name]
            for col in df.columns:  # store numbers as numbers where possible
                conv = pd.to_numeric(df[col], errors="coerce")
                if conv.notna().sum() == df[col].replace("", np.nan).notna().sum() and conv.notna().any():
                    df[col] = conv
            df.to_excel(xw, sheet_name=name, index=False)
        for ws in xw.book.worksheets:
            _style_sheet(ws)


# ------------------------------------------------------------------------------------------------
# entry point, called at the end of MRBIAS.analyse()
# ------------------------------------------------------------------------------------------------
def finalise(mrbias_obj, out_dir, appendix_pdf, ss, dw_mdl_list, pooled_df, marks):
    gc = mrbias_obj.global_config
    include_appendices = bool(gc.get("include_appendices", True))
    master_path = gc.get("master_spreadsheet", os.path.join(mrbias_obj.output_dir, "AQUADIFF_QA_master.xlsx"))
    bands = [float(b) for b in gc.get("bias_grade_bands_percent", DEFAULT_BIAS_BANDS)][:3]
    report_path = os.path.join(out_dir, "aquadiff_report.pdf")

    have_summary = pooled_df is not None and len(dw_mdl_list) > 0
    # page order: summary, appendices (MR-BIAS detail pages), then the title/version page at the back
    from pypdf import PdfWriter, PdfReader
    n_front = 1 if have_summary else 0
    sections = _appendix_sections(marks, n_front) if include_appendices else []
    n_app = len(PdfReader(appendix_pdf).pages) if include_appendices else 0
    about_page = n_front + n_app + 1
    pdf = mu.PDFSettings()
    front_path = os.path.join(out_dir, "_front.pdf")
    back_path = os.path.join(out_dir, "_back.pdf")
    info = session_info(ss, mrbias_obj.experiment_config, len(dw_mdl_list))
    info["Reference values"] = getattr(mrbias_obj, "_aquadiff_reference", None) or "-"
    vt, proto_tab, warnings = None, pd.DataFrame(), []
    if have_summary:
        c = rl_canvas.Canvas(front_path, pagesize=(pdf.page_width, pdf.page_height))
        vt = vial_table(pooled_df, bands)
        proto_tab, warnings = protocol_checks(ss)
        index = ["<b>%s</b> &nbsp;%s, page %d" % (L, name, p) for L, name, p in sections]
        if not sections:
            index.append("Detail pages not included in this report")
        index.append("Version, changes and credits, page %d" % about_page)
        write_summary_page(c, info, vt, bands, warnings, index)
        c.save()
    c = rl_canvas.Canvas(back_path, pagesize=(pdf.page_width, pdf.page_height))
    ar.write_title_page(c)
    c.save()

    w = PdfWriter()
    parts = ([front_path] if have_summary else []) + ([appendix_pdf] if include_appendices else []) + [back_path]
    for pth in parts:
        for page in PdfReader(pth).pages:
            w.add_page(page)
    with open(report_path, "wb") as f:
        w.write(f)
    for pth in (front_path, back_path, appendix_pdf):
        if os.path.exists(pth):
            os.remove(pth)
    _stamp_footers(report_path, info, sections, n_front)
    mu.log("AQUADIFF: report written to %s" % report_path, LogLevels.LOG_INFO)

    if have_summary:
        sorting_df = None
        if ss is not None:
            d = ss.meta_data_df.drop_duplicates(subset=["SeriesInstanceUID", "Category"])
            cols = [c for c in ["SeriesNumber", "SeriesTime", "SeriesDescription", "Category", "DiffusionBValue",
                                "ImageSet", "GeomSet", "ReferenceGeometryImage", "ReferenceImageSet",
                                "SeriesInstanceUID"] if c in d.columns]
            sorting_df = d[cols]
        xlsx = os.path.join(out_dir, "aquadiff_results.xlsx")
        write_workbook(xlsx, info, vt, per_pass_table(dw_mdl_list), proto_tab, warnings, sorting_df)
        mu.log("AQUADIFF: workbook written to %s" % xlsx, LogLevels.LOG_INFO)
        if master_path:
            update_master(master_path, master_row(info, vt, warnings, report_path), info)
            mu.log("AQUADIFF: master spreadsheet updated: %s" % master_path, LogLevels.LOG_INFO)
    return report_path
