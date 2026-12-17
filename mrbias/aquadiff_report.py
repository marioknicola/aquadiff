"""
AQUADIFF report styling: logo, title page and the image sorting summary page.

AQUADIFF (Automated QUality Assurance for DIFFusion) is built on MR-BIAS
(https://github.com/JamesCKorte/mrbias, BSD-3-Clause). The title page keeps
the MR-BIAS credit and citations.
"""
import datetime
import math
import os
import platform
import subprocess

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import ParagraphStyle

import mrbias.misc_utils as mu

AQUADIFF_NAME = "AQUADIFF"
AQUADIFF_TAGLINE = "Automated Quality Assurance for Diffusion"
# the same words with the letters that make up the name in bold
AQUADIFF_TAGLINE_MARKUP = "<b>A</b>utomated <b>Qu</b>ality <b>A</b>ssurance for <b>Diff</b>usion"
AQUADIFF_URL = "https://github.com/marioknicola/aquadiff"
AQUADIFF_VERSION = "0.3.1"
AQUADIFF_VERSION_DATE = "17 December 2026"

# What AQUADIFF adds on top of MR-BIAS, newest first. Keep in step with CHANGELOG.md.
AQUADIFF_CHANGES = [
    ("0.3.1", "Summary is page 1; version, changes and credits moved to the last page; user guide added"),
    ("0.3.0", "Reference ADC from our phantom's certificate (128-0258), interpolated linearly to the phantom temperature"),
    ("0.2.0", "One-page summary at the front of the report, detail pages as numbered appendices (optional)"),
    ("0.2.0", "Excel workbook per session and a master spreadsheet with one row per session, by scanner"),
    ("0.2.0", "Protocol check: flags passes whose matrix, pixel size, slice thickness, TE or TR differ"),
    ("0.1.0", "Restyled report: AQUADIFF title page with version and build details, clearer image sorting table"),
    ("0.1.0", "GSTT Siemens MAGNETOM Vida 3T diffusion configuration and a command-line run script"),
    ("0.1.0", "Pinned, tested dependencies (requirements-lock.txt); scikit-image declared; pandas below 3"),
    ("0.1.0", "SimpleITK 2.x compatibility fix in shape-based diffusion ROI detection"),
]


def git_revision():
    """Short commit hash and branch of the code that made the report, with a flag for local edits."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=here, capture_output=True, text=True,
                                        timeout=5).stdout.strip()
        rev = run("rev-parse", "--short", "HEAD")
        if not rev:
            return "not a git checkout"
        branch = run("rev-parse", "--abbrev-ref", "HEAD")
        dirty = run("status", "--porcelain", "--untracked-files=no")
        return "%s (%s)%s" % (rev, branch, ", with uncommitted changes" if dirty else "")
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def build_details():
    vers = {}
    for name in ("SimpleITK", "pandas", "numpy", "scipy", "lmfit", "skimage"):
        try:
            vers[name] = __import__(name).__version__
        except Exception:
            vers[name] = "?"
    return [
        ("AQUADIFF", "v%s (%s)" % (AQUADIFF_VERSION, AQUADIFF_VERSION_DATE)),
        ("Code revision", git_revision()),
        ("Based on", "MR-BIAS v%s (%s)" % (mu.MRBIAS_VERSION_NUMBER, mu.MRBIAS_VERSION_DATE)),
        ("Report created", datetime.datetime.now().strftime("%d %b %Y %H:%M")),
        ("Python", platform.python_version()),
        ("Libraries", ", ".join("%s %s" % kv for kv in vers.items())),
    ]

# palette
DARK = colors.HexColor("#14213D")
ACCENT = colors.HexColor("#0E7C86")
ACCENT_LIGHT = colors.HexColor("#DCEFF0")
AMBER = colors.HexColor("#C7781A")
MUTED = colors.HexColor("#5D6B7E")
LINE = colors.HexColor("#C9D3DA")
ROW_A = colors.white
ROW_B = colors.HexColor("#F3F6F8")

FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_MONO = "Courier"

# Caliber diffusion phantom vial layout (as seen on an axial image, CMRI label at the bottom),
# angle in degrees and PVP concentration (%), used for the logo mark
_INNER = [(90, 40), (30, 50), (-30, 0), (-90, 10), (-150, 20), (150, 30)]
_OUTER = [(120, 30), (60, 40), (0, 50), (-60, 0), (-120, 10), (180, 20)]


def _vial_colour(pvp):
    """Water is lightest, 50% PVP (slowest diffusion) is darkest."""
    t = pvp / 50.0
    c0 = np.array([0xB8, 0xE3, 0xE6]) / 255.0
    c1 = np.array([0x0A, 0x4F, 0x57]) / 255.0
    r, g, b = (1 - t) * c0 + t * c1
    return colors.Color(r, g, b)


def draw_logo_mark(c, cx, cy, radius):
    """The phantom seen from above: an outer ring and the 13 vials shaded by PVP."""
    c.saveState()
    c.setStrokeColor(DARK)
    c.setFillColor(colors.white)
    c.setLineWidth(radius * 0.06)
    c.circle(cx, cy, radius, stroke=1, fill=1)
    vial_r = radius * 0.155
    for ring_r, ring in ((0.0, [(0, 0)]), (0.40, _INNER), (0.72, _OUTER)):
        for ang, pvp in ring:
            x = cx + ring_r * radius * math.cos(math.radians(ang))
            y = cy + ring_r * radius * math.sin(math.radians(ang))
            c.setFillColor(_vial_colour(pvp))
            c.setStrokeColor(colors.white)
            c.setLineWidth(radius * 0.02)
            c.circle(x, y, vial_r, stroke=1, fill=1)
    c.restoreState()


def draw_logo(c, x, y, height):
    """Mark plus wordmark. (x, y) is the lower-left corner; returns the drawn width."""
    radius = height / 2.0
    draw_logo_mark(c, x + radius, y + radius, radius)
    tx = x + 2 * radius + height * 0.28
    word_size = height * 0.56
    c.saveState()
    c.setFont(FONT_BOLD, word_size)
    c.setFillColor(DARK)
    c.drawString(tx, y + height * 0.36, "AQUA")
    w_aqua = c.stringWidth("AQUA", FONT_BOLD, word_size)
    c.setFillColor(ACCENT)
    c.drawString(tx + w_aqua, y + height * 0.36, "DIFF")
    w_word = w_aqua + c.stringWidth("DIFF", FONT_BOLD, word_size)
    tag_size = height * 0.16
    tag_style = ParagraphStyle("tag", fontName=FONT, fontSize=tag_size, leading=tag_size * 1.2,
                               textColor=MUTED)
    tag = Paragraph(AQUADIFF_TAGLINE_MARKUP, tag_style)
    tag_w = c.stringWidth(AQUADIFF_TAGLINE, FONT_BOLD, tag_size) + 4
    tag.wrap(tag_w, height)
    tag.drawOn(c, tx + height * 0.02, y + height * 0.04)
    c.restoreState()
    return (tx - x) + max(w_word, tag_w)


def _link_text(c, x, y, text, url, font, size, colour=ACCENT):
    c.setFont(font, size)
    c.setFillColor(colour)
    c.drawString(x, y, text)
    w = c.stringWidth(text, font, size)
    c.linkURL(url, (x, y - 2, x + w, y + size), relative=0, thickness=0)


def write_title_page(c):
    pdf = mu.PDFSettings()
    W, H = pdf.page_width, pdf.page_height
    left = W * 0.12

    # header band
    c.setFillColor(ACCENT_LIGHT)
    c.rect(0, H - H * 0.31, W, H * 0.31, stroke=0, fill=1)
    logo_h = H * 0.15
    draw_logo(c, left, H - H * 0.215, logo_h)

    _link_text(c, left, H - H * 0.27, AQUADIFF_URL, AQUADIFF_URL, FONT, 14)

    # version control and build details
    y = H * 0.62
    c.setFont(FONT_BOLD, 16)
    c.setFillColor(DARK)
    c.drawString(left, y, "Version")
    yy = y - 24
    val = ParagraphStyle("val", fontName=FONT, fontSize=12, leading=15, textColor=DARK)
    x2 = W * 0.55
    for k, v in build_details():
        c.setFont(FONT_BOLD, 12)
        c.setFillColor(MUTED)
        c.drawString(left, yy, k)
        p = Paragraph(v, val)
        pw, ph = p.wrap(x2 - left - 160, H)
        p.drawOn(c, left + 120, yy - ph + 12)
        yy -= max(ph, 15) + 4

    # what AQUADIFF adds
    c.setFont(FONT_BOLD, 16)
    c.setFillColor(DARK)
    c.drawString(x2, y, "Added in AQUADIFF")
    item = ParagraphStyle("item", fontName=FONT, fontSize=12, leading=15, textColor=DARK)
    yy2 = y - 12
    for ver, text in AQUADIFF_CHANGES:
        p = Paragraph("<font color='#0E7C86'><b>v%s</b></font>&nbsp;&nbsp;%s" % (ver, text), item)
        pw, ph = p.wrap(W * 0.36, H)
        p.drawOn(c, x2, yy2 - ph)
        yy2 -= ph + 6

    # credits and citations
    y = min(yy, yy2) - 40
    c.setFont(FONT_BOLD, 16)
    c.setFillColor(DARK)
    c.drawString(left, y, "Based on MR-BIAS")
    c.setFont(FONT, 13)
    c.setFillColor(MUTED)
    c.drawString(left, y - 22, "AQUADIFF is a fork of MR-BIAS by James C Korte and colleagues (BSD-3-Clause). "
                               "Please cite the MR-BIAS papers when you use these results:")
    _link_text(c, left, y - 42, mu.MRBIAS_URL, mu.MRBIAS_URL, FONT, 12)

    cites = [
        ("Diffusion",
         "Korte JC, Norris SA, Carr ME, Holloway L, Cahoon GD, Neijndorff B, van Houdt P, Franich R. "
         "Open-source quality assurance for multi-parametric MRI: a diffusion analysis update for the magnetic "
         "resonance biomarker assessment software (MR-BIAS). Magnetic Resonance Materials in Physics, Biology "
         "and Medicine, 2025.",
         mu.MRBIAS_DIFFUSION_DOI_URL),
        ("Relaxometry",
         "Korte JC, Chin Z, Carr M, Holloway L, Franich R. Magnetic resonance biomarker assessment software "
         "(MR-BIAS): an automated open-source tool for the ISMRM/NIST system phantom. Physics in Medicine & "
         "Biology, 2023.",
         mu.MRBIAS_RELAXOMETRY_DOI_URL),
    ]
    body = ParagraphStyle("cite", fontName=FONT, fontSize=12, leading=16, textColor=DARK)
    yy = y - 74
    for k, (label, text, url) in enumerate(cites):
        cx = left if k == 0 else x2
        c.setFont(FONT_BOLD, 12)
        c.setFillColor(ACCENT)
        c.drawString(cx, yy, label)
        p = Paragraph(text, body)
        pw, ph = p.wrap(W * 0.36, H)
        p.drawOn(c, cx, yy - 8 - ph)
        _link_text(c, cx, yy - 8 - ph - 18, url, url, FONT, 12)
    c.showPage()


def _fmt_time(t):
    s = str(t).split(".")[0]
    if s.isdigit() and len(s) in (5, 6):
        s = s.zfill(6)
        return "%s:%s:%s" % (s[:2], s[2:4], s[4:])
    return s


def _fmt_date(d):
    s = str(d).split(".")[0]
    if s.isdigit() and len(s) == 8:
        return "%s-%s-%s" % (s[:4], s[4:6], s[6:])
    return s


def _fmt_b(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v) in ("", "nan", "None"):
        return ""
    s = str(v).strip("[]b'\" ")
    try:
        return "%g" % float(s.split(",")[0])
    except ValueError:
        return s


def _blank(v):
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) or str(v) == "nan" else str(v)


_CAT_COLOURS = {"dw": ACCENT, "adc": AMBER}


def write_sorting_page(c, df, unknown_label):
    """One row per series, grouped by image set, with the scanner and date in the heading."""
    pdf = mu.PDFSettings()
    W, H = pdf.page_width, pdf.page_height
    margin = 0.6 * 72
    first = df.iloc[0]

    c.setFont(FONT_BOLD, 22)
    c.setFillColor(DARK)
    c.drawString(margin, H - margin - 10, "Image sorting")
    c.setFont(FONT, 13)
    c.setFillColor(MUTED)
    sub = "  |  ".join(s for s in [
        " ".join(_blank(first.get(k)) for k in ("Manufacturer", "ManufacturerModelName")).strip(),
        ("%s T" % _blank(first.get("MagneticFieldStrength"))) if _blank(first.get("MagneticFieldStrength")) else "",
        _fmt_date(first.get("SeriesDate")),
        "%d series" % len(df)] if s)
    c.drawString(margin, H - margin - 32, sub)

    cell = ParagraphStyle("cell", fontName=FONT, fontSize=10, leading=12, textColor=DARK)
    header = ["Series", "Time", "Description", "Category", "b-value\n(s/mm²)", "Image set",
              "Geometry set", "Ref. geometry", "Ref. image set", "Series UID (end)"]
    rows = [header]
    group_of_row = []
    cur_set, grp = None, -1
    for _, r in df.iterrows():
        img_set = _blank(r.ImageSet)
        if img_set == "" or img_set != cur_set:
            grp += 1
            cur_set = img_set
        group_of_row.append(grp)
        cat = _blank(r.Category)
        rows.append([
            _blank(r.SeriesNumber),
            _fmt_time(r.SeriesTime),
            Paragraph(_blank(r.SeriesDescription), cell),
            "" if cat == unknown_label else cat,
            _fmt_b(r.get("DiffusionBValue")) if cat == "dw" else "",
            img_set, _blank(r.GeomSet), _blank(r.ReferenceGeometryImage), _blank(r.ReferenceImageSet),
            "…" + str(r.SeriesInstanceUID)[-14:],
        ])
    col_w = [56, 66, 360, 72, 66, 76, 86, 92, 96, 130]
    t = Table(rows, colWidths=col_w, repeatRows=1)
    style = [
        ("FONT", (0, 0), (-1, 0), FONT_BOLD, 10),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 0), (-1, 0), DARK),
        ("FONT", (0, 1), (-1, -1), FONT, 10),
        ("FONT", (-1, 1), (-1, -1), FONT_MONO, 9),
        ("TEXTCOLOR", (0, 1), (-1, -1), DARK),
        ("TEXTCOLOR", (-1, 1), (-1, -1), MUTED),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 1), (1, -1), "RIGHT"),
        ("ALIGN", (4, 1), (4, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, 0), 1, DARK),
    ]
    for i, g in enumerate(group_of_row, start=1):
        style.append(("BACKGROUND", (0, i), (-1, i), ROW_A if g % 2 == 0 else ROW_B))
        if i > 1 and g != group_of_row[i - 2]:
            style.append(("LINEABOVE", (0, i), (-1, i), 0.6, LINE))
        cat = rows[i][3]
        if cat in _CAT_COLOURS:
            style.append(("TEXTCOLOR", (3, i), (3, i), _CAT_COLOURS[cat]))
            style.append(("FONT", (3, i), (3, i), FONT_BOLD, 10))
        if cat == "":
            style.append(("TEXTCOLOR", (0, i), (-2, i), MUTED))
    t.setStyle(TableStyle(style))
    tw, th = t.wrap(W - 2 * margin, H)
    top = H - margin - 52
    if th > top - margin:  # too many series for one page: let reportlab split it
        parts = t.split(W - 2 * margin, top - margin)
        for k, part in enumerate(parts):
            pw, ph = part.wrap(W - 2 * margin, H)
            part.drawOn(c, margin, top - ph)
            if k < len(parts) - 1:
                c.showPage()
                top = H - margin
    else:
        t.drawOn(c, margin, top - th)

    c.setFont(FONT, 10)
    c.setFillColor(MUTED)
    c.drawString(margin, margin * 0.6 + 14,
                 "Rows are grouped by image set (shaded bands). dw = diffusion-weighted, adc = scanner ADC map; "
                 "series without a category were not used in the analysis.")
    c.showPage()
