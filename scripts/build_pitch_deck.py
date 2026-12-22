#!/usr/bin/env python3
"""Build the TiersCheck English customer pitch deck (docs/pitch/TiersCheck-Customer-Pitch.pptx)."""

from __future__ import annotations

import pathlib
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
PITCH_DIR = ROOT / "docs" / "pitch"
SHOTS_DIR = PITCH_DIR / "screenshots"
OUT_PATH = PITCH_DIR / "TiersCheck-Customer-Pitch.pptx"

# Brand Palette
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE_900 = RGBColor(0x0F, 0x17, 0x2A)
SLATE_700 = RGBColor(0x33, 0x41, 0x55)
SLATE_600 = RGBColor(0x47, 0x55, 0x69)
SLATE_400 = RGBColor(0x94, 0xA3, 0xB8)
SLATE_200 = RGBColor(0xE2, 0xE8, 0xF0)
SLATE_50 = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE_700 = RGBColor(0x1D, 0x4E, 0xD8)
BLUE_600 = RGBColor(0x25, 0x63, 0xEB)
BLUE_200 = RGBColor(0xBF, 0xDB, 0xFE)
BLUE_50 = RGBColor(0xEF, 0xF6, 0xFF)
EMERALD_700 = RGBColor(0x04, 0x78, 0x57)
EMERALD_50 = RGBColor(0xEC, 0xFD, 0xF5)
AMBER_700 = RGBColor(0xB4, 0x53, 0x09)
RED_700 = RGBColor(0xB9, 0x1C, 0x1C)
RED_50 = RGBColor(0xFE, 0xF2, 0xF2)

FONT_MAIN = "Helvetica Neue"


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_eyebrow(slide, text: str, left=Inches(0.7), top=Inches(0.45), dark: bool = False) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(3.2), Inches(0.32))
    box.adjustments[0] = 0.5
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B) if dark else BLUE_50
    box.line.color.rgb = RGBColor(0x33, 0x41, 0x55) if dark else BLUE_200
    box.line.width = Pt(1)
    tf = box.text_frame
    tf.word_wrap = False
    tf.margin_left = Inches(0.14)
    tf.margin_right = Inches(0.14)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.text = text.upper()
    p.font.name = FONT_MAIN
    p.font.size = Pt(9.5)
    p.font.bold = True
    p.font.color.rgb = BLUE_200 if dark else BLUE_700


def add_title(slide, title: str, subtitle: str | None = None, dark: bool = False) -> None:
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.88), Inches(11.9), Inches(0.7))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = WHITE if dark else SLATE_900

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.7), Inches(1.48), Inches(11.9), Inches(0.45))
        stf = sb.text_frame
        stf.word_wrap = True
        stf.margin_left = stf.margin_right = stf.margin_top = stf.margin_bottom = 0
        sp = stf.paragraphs[0]
        sp.text = subtitle
        sp.font.name = FONT_MAIN
        sp.font.size = Pt(13.5)
        sp.font.color.rgb = SLATE_400 if dark else SLATE_600


def add_footer(slide, page_num: int, total_pages: int = 11, dark: bool = False) -> None:
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(7.02), Inches(11.933), Inches(0.012)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B) if dark else SLATE_200
    line.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.7), Inches(7.08), Inches(9.5), Inches(0.28))
    p = tb.text_frame.paragraphs[0]
    p.text = "TiersCheck  ·  Pre-Flight E-Invoicing Readiness (France 2026–2027)  ·  Solution Compatible (Non-PA)"
    p.font.name = FONT_MAIN
    p.font.size = Pt(9.5)
    p.font.color.rgb = SLATE_400 if dark else SLATE_600

    nb = slide.shapes.add_textbox(Inches(11.2), Inches(7.08), Inches(1.433), Inches(0.28))
    np = nb.text_frame.paragraphs[0]
    np.alignment = PP_ALIGN.RIGHT
    np.text = f"{page_num} / {total_pages}"
    np.font.name = FONT_MAIN
    np.font.size = Pt(9.5)
    np.font.bold = True
    np.font.color.rgb = SLATE_400 if dark else SLATE_600


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def add_card(
    slide,
    left,
    top,
    width,
    height,
    title: str,
    body: str,
    accent: RGBColor = BLUE_700,
    bg: RGBColor = WHITE,
    border: RGBColor = SLATE_200,
) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = border
    card.line.width = Pt(1)

    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, left + Inches(0.18), top + Inches(0.18), Inches(0.06), Inches(0.26)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(
        left + Inches(0.34), top + Inches(0.14), width - Inches(0.52), height - Inches(0.28)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(13.5)
    p.font.bold = True
    p.font.color.rgb = SLATE_900

    p2 = tf.add_paragraph()
    p2.space_before = Pt(5)
    p2.text = body
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = SLATE_600


def add_framed_screenshot(
    slide, img_path: pathlib.Path, left, top, max_width, max_height
) -> None:
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_width / max_height
    if ratio > box_ratio:
        w = max_width
        h = max_width / ratio
    else:
        h = max_height
        w = max_height * ratio

    x = left + (max_width - w) / 2
    y = top + (max_height - h) / 2

    frame = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        x - Inches(0.06),
        y - Inches(0.06),
        w + Inches(0.12),
        h + Inches(0.12),
    )
    frame.adjustments[0] = 0.02
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = SLATE_200
    frame.line.width = Pt(1.25)

    slide.shapes.add_picture(str(img_path), x, y, width=w, height=h)


def build_deck() -> None:
    # Crop 02_home_full.png to 02_home_preview.png focused on the interactive preview table
    full_path = SHOTS_DIR / "02_home_full.png"
    preview_path = SHOTS_DIR / "02_home_preview.png"
    if full_path.exists():
        with Image.open(full_path) as im:
            w, h = im.size
            crop_box = (0, int(h * 0.51), w, int(h * 0.858))
            im.crop(crop_box).save(preview_path)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Cover
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    add_eyebrow(s1, "France E-Invoicing Reform  ·  2026–2027", top=Inches(1.15), dark=True)

    tb = s1.shapes.add_textbox(Inches(0.7), Inches(1.75), Inches(11.5), Inches(1.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "TiersCheck"
    p.font.name = FONT_MAIN
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    p2.text = "Pre-Flight Client Data Hygiene & Compliance Audit\nfor France's Mandatory E-Invoicing Reform"
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(26)
    p2.font.bold = True
    p2.font.color.rgb = BLUE_200

    sb = s1.shapes.add_textbox(Inches(0.7), Inches(4.05), Inches(10.5), Inches(0.8))
    stf = sb.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = (
        "Cleanse Excel client directories via official INSEE/SIRENE records, prepare Chorus Pro "
        "Annuaire batches, audit 2027 invoice PDFs, and validate Factur-X 1.10—before you connect "
        "to an accredited Plateforme Agréée (PA)."
    )
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(14.5)
    sp.font.color.rgb = SLATE_400

    pills = [
        "100% EU Hosted (Paris)",
        "24h Auto-Purge (GDPR)",
        "No Account Needed to Try",
        "Solution Compatible (Non-PA)",
    ]
    px = Inches(0.7)
    for label in pills:
        pill = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px, Inches(5.35), Inches(2.65), Inches(0.42))
        pill.adjustments[0] = 0.5
        pill.fill.solid()
        pill.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        pill.line.color.rgb = BLUE_700
        pill.line.width = Pt(1)
        ptf = pill.text_frame
        ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
        pp = ptf.paragraphs[0]
        pp.alignment = PP_ALIGN.CENTER
        pp.text = label
        pp.font.name = FONT_MAIN
        pp.font.size = Pt(11)
        pp.font.bold = True
        pp.font.color.rgb = WHITE
        px += Inches(2.85)

    add_footer(s1, 1, dark=True)
    add_notes(
        s1,
        "Welcome! TiersCheck is an upstream pre-flight SaaS built to help French SMEs and accounting "
        "firms clean their client data and audit their invoice templates before the Sept 1, 2027 mandate.",
    )

    # ------------------------------------------------------------------
    # Slide 2: The Problem & 2026-2027 Deadline
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, SLATE_50)
    add_eyebrow(s2, "Regulatory Urgency")
    add_title(
        s2,
        "Why Businesses & Accounting Firms Need Pre-Flight Readiness",
        "E-invoice reception is already mandatory (Sept 2026); SME emission becomes mandatory on Sept 1, 2027.",
    )

    # Top stat strip
    stats = [
        ("Sept 1, 2026", "In Force Now", "Mandatory e-invoice reception for all VAT-liable French businesses; emission for GE/ETI.", BLUE_700),
        ("Sept 1, 2027", "SME / TPE Cliff", "Mandatory e-invoice emission & e-reporting for all SMEs, TPEs, and micro-enterprises.", AMBER_700),
        ("€50 / invoice", "Loi de Finances 2026 Fine", "Direct tax penalty for emitting outside the electronic circuit, capped at €15,000 / year.", RED_700),
    ]
    sx = Inches(0.7)
    for big, label, desc, col in stats:
        add_card(s2, sx, Inches(2.1), Inches(3.8), Inches(1.75), f"{big}  —  {label}", desc, accent=col)
        sx += Inches(4.06)

    # Bottom 3 operational failure points
    add_card(
        s2,
        Inches(0.7),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "1. Corrupted Client Directories",
        "Legacy CRM & Excel exports silently strip leading zeros, turn SIRETs into scientific notation (4,43E+13), and keep closed or dissolved companies.",
        accent=RED_700,
    )
    add_card(
        s2,
        Inches(4.76),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "2. Missing 2027 Invoice Mentions",
        "Word/Excel invoice templates frequently omit the 4 new mandatory CGI mentions (buyer SIREN, delivery address, operation nature, TVA sur les débits).",
        accent=AMBER_700,
    )
    add_card(
        s2,
        Inches(8.82),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "3. PA Onboarding Bottlenecks",
        "Accredited platforms focus on live fiscal routing—leaving SMEs and accounting firms to clean up messy master data before go-live.",
        accent=BLUE_700,
    )
    add_footer(s2, 2)
    add_notes(
        s2,
        "Highlight the €50/invoice penalty (capped at €15,000/yr) and explain that accredited platforms reject invoices with bad SIRENs or missing 2027 mentions.",
    )

    # ------------------------------------------------------------------
    # Slide 3: What TiersCheck Is (and Isn't)
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, SLATE_50)
    add_eyebrow(s3, "Clear Positioning")
    add_title(
        s3,
        "What TiersCheck Is — and What It Intentionally Isn't",
        "An upstream Solution Compatible that prepares your data cleanly with zero lock-in to any Plateforme Agréée.",
    )

    rows_data = [
        ["Dimension", "TiersCheck", "Plateforme Agréée (PA)", "Portail Public (PPF)"],
        ["Regulatory Status", "Solution Compatible (Pre-Flight)", "DGFiP-Accredited Platform", "State Public Infrastructure"],
        ["Primary Role", "Client cleanup, PDF audit, Factur-X check", "Live emission, reception & routing", "Central Annuaire & tax hub"],
        ["Live Invoice Transmission", "No (local clean exports only)", "Yes (inter-PA & PPF routing)", "No (directory & tax data only)"],
        ["Usage Window", "Pre-onboarding (T-90d to T0) & checks", "Continuous daily operations", "Continuous operations"],
    ]
    tbl_shape = s3.shapes.add_table(5, 4, Inches(0.7), Inches(2.2), Inches(11.933), Inches(3.8))
    tbl = tbl_shape.table
    col_widths = [Inches(2.6), Inches(3.3), Inches(3.1), Inches(2.933)]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w

    for r_idx, row in enumerate(rows_data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif c_idx == 1:
                cell.fill.fore_color.rgb = BLUE_50
            else:
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else SLATE_50
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(11.5 if r_idx > 0 else 12)
            p.font.bold = r_idx == 0 or c_idx == 0 or c_idx == 1
            p.font.color.rgb = WHITE if r_idx == 0 else (BLUE_700 if c_idx == 1 else SLATE_900)

    add_card(
        s3,
        Inches(0.7),
        Inches(6.15),
        Inches(11.933),
        Inches(0.72),
        "Zero Lock-In Guarantee",
        "Use TiersCheck today to fix your client lists and invoice templates—then connect to whichever Plateforme Agréée (PA) you choose.",
        accent=EMERALD_700,
        bg=EMERALD_50,
    )
    add_footer(s3, 3)
    add_notes(
        s3,
        "Customers often confuse pre-flight tools with PAs. This table builds immediate trust by being transparent about our non-PA Solution Compatible boundary.",
    )

    # ------------------------------------------------------------------
    # Slide 4: Frictionless Self-Serve Experience
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, SLATE_50)
    add_eyebrow(s4, "Self-Serve Onboarding")
    add_title(
        s4,
        "Frictionless Experience — Test in Seconds",
        "Built for busy business owners and office managers, no account required.",
    )
    add_framed_screenshot(s4, SHOTS_DIR / "01_home_hero.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s4, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.06),
        "Drop Any CSV or Excel (≤ 25 MB)",
        "Auto-detects UTF-8/CP1252 encoding, French accents, and delimiters.",
    )
    add_card(
        s4, Inches(8.3), Inches(3.28), Inches(4.33), Inches(1.06),
        "1-Click Sample File Demo",
        "Try with 8 fictional clients before uploading any real customer data.",
        accent=EMERALD_700,
    )
    add_card(
        s4, Inches(8.3), Inches(4.48), Inches(4.33), Inches(1.06),
        "Free Up to 100 Clients",
        "Full cleaning, SIRENE enrichment, CSV/XLSX & Chorus Pro export free up to 100 rows.",
    )
    add_card(
        s4, Inches(8.3), Inches(5.68), Inches(4.33), Inches(1.06),
        "Zero Sensitive PII Needed",
        "Only Company Name, SIREN/SIRET, and VAT—no emails, phones, or IBANs.",
        accent=EMERALD_700,
    )
    add_footer(s4, 4)
    add_notes(s4, "Show how approachable the home page is: drag-and-drop, 1-click sample file, and clear EU hosting / 24h purge badges.")

    # ------------------------------------------------------------------
    # Slide 5: Module 1 — Client Directory Hygiene
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, SLATE_50)
    add_eyebrow(s5, "Module 1 · Client Data Hygiene")
    add_title(
        s5,
        "Repair Excel Corruptions & Verify Every Client Against INSEE",
        "Before/after transparency so you see every fix before exporting.",
    )
    add_framed_screenshot(s5, preview_path, Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s5, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.06),
        "Fixes Excel Formatting Bugs",
        "Restores stripped leading zeros and routes scientific-notation SIRETs to fuzzy matching.",
    )
    add_card(
        s5, Inches(8.3), Inches(3.28), Inches(4.33), Inches(1.06),
        "Official SIRENE Status Check",
        "Flags closed legal units and closed establishments (CLOSED_ENTITY) immediately.",
        accent=RED_700,
    )
    add_card(
        s5, Inches(8.3), Inches(4.48), Inches(4.33), Inches(1.06),
        "VAT Validation & Computation",
        "Validates French VAT keys and computes missing theoretical FR VAT (excluding VAT-exempt entities).",
    )
    add_card(
        s5, Inches(8.3), Inches(5.68), Inches(4.33), Inches(1.06),
        "INSEE Non-Diffusible Protection",
        "Preserves user-supplied names/addresses for protected [NON-DIFFUSIBLE] entities.",
        accent=EMERALD_700,
    )
    add_footer(s5, 5)
    add_notes(s5, "Walk through the interactive before/after table: Boulangerie Dupont scientific notation repaired, Atelier Morel leading zero restored, Lefèvre flagged closed.")

    # ------------------------------------------------------------------
    # Slide 6: Module 2 — Chorus Pro PPF Annuaire Bridge
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, SLATE_50)
    add_eyebrow(s6, "Module 2 · National Directory Bridge")
    add_title(
        s6,
        "Chorus Pro PPF Annuaire Batch Bridge",
        "Verify which of your clients already have a declared receiving Plateforme Agréée (PA) in the national directory.",
    )

    steps = [
        ("Step 1", "Deduplicate SIRENs", "TiersCheck extracts all verified, active 9-digit SIRENs from your cleaned file.", BLUE_700),
        ("Step 2", "Compliant .txt Chunks", "Generates UTF-8 .txt batches capped at ≤ 5,000 SIRENs & ≤ 900 KB (under Chorus Pro's 1 MB limit).", BLUE_700),
        ("Step 3", "Upload to Chorus Pro", "Drop the .txt batch on facturation.chorus-pro.gouv.fr and download the PA routing CSV.", AMBER_700),
        ("Step 4", "Re-Import & Merge", "Upload the Chorus Pro CSV back into TiersCheck to join PA routing IDs onto your client file.", EMERALD_700),
    ]
    bx = Inches(0.7)
    for num, stitle, sdesc, col in steps:
        add_card(s6, bx, Inches(2.35), Inches(2.75), Inches(2.65), f"{num}: {stitle}", sdesc, accent=col)
        bx += Inches(3.06)

    add_card(
        s6,
        Inches(0.7),
        Inches(5.35),
        Inches(11.933),
        Inches(1.25),
        "Why This Matters for Non-PA Businesses",
        "Direct programmatic Annuaire APIs are restricted to accredited PAs. TiersCheck's dual-capped .txt batch generator + 1-click CSV joiner "
        "saves hours of manual spreadsheet splitting and VLOOKUPs.",
        accent=BLUE_700,
        bg=BLUE_50,
    )
    add_footer(s6, 6)
    add_notes(s6, "Explain the Chorus Pro bridge: ≤ 5,000 SIRENs and ≤ 900 KB per file, then re-import to get PA routing statuses.")

    # ------------------------------------------------------------------
    # Slide 7: Module 3 — 2027 Invoice PDF Compliance Audit
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, SLATE_50)
    add_eyebrow(s7, "Module 3 · Invoice Template Audit")
    add_title(
        s7,
        "Audit Invoice PDFs Against 2027 Mandatory Mentions",
        "Detects missing legal mentions on both digital and scanned PDFs, with a clear 0–100 readiness score.",
    )
    add_framed_screenshot(s7, SHOTS_DIR / "03_audit_example.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s7, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.45),
        "4 New 2027 CGI Mentions",
        "Checks buyer 9-digit SIREN, distinct delivery address, operation nature (biens/services/mixtes), and TVA d'après les débits.",
        accent=RED_700,
    )
    add_card(
        s7, Inches(8.3), Inches(3.68), Inches(4.33), Inches(1.45),
        "Native & Scanned PDFs (200 DPI)",
        "Extracts text directly from digital PDFs or uses EU-hosted Vertex AI vision on scanned invoices.",
    )
    add_card(
        s7, Inches(8.3), Inches(5.28), Inches(4.33), Inches(1.45),
        "White-Label Cabinet Reports",
        "Export clean Green/Amber/Red PDF audit reports branded with your accounting firm's logo.",
        accent=EMERALD_700,
    )
    add_footer(s7, 7)
    add_notes(s7, "Point out the 75/100 radial score ring, Green/Amber/Red breakdown, and plain-French recommendations.")

    # ------------------------------------------------------------------
    # Slide 8: Module 4 — Factur-X 1.10 Generator & Validator
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, SLATE_50)
    add_eyebrow(s8, "Module 4 · Factur-X 1.10 Engine")
    add_title(
        s8,
        "Generate & Validate Factur-X 1.10 Invoices in Plain Language",
        "3-stage technical validation translated into clear, actionable guidance—no XML expertise needed.",
    )
    add_framed_screenshot(s8, SHOTS_DIR / "04_facturx.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s8, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.45),
        "3-Stage Validation Pipeline",
        "1. PDF/A-3 container check\n2. UN/CEFACT CII XSD schema\n3. EN 16931 & BR-FR-CTC Schematron",
    )
    add_card(
        s8, Inches(8.3), Inches(3.68), Inches(4.33), Inches(1.45),
        "Plain-French Error Translation",
        "Translates cryptic XPath/Schematron codes into clear remediation steps for non-technical staff.",
        accent=EMERALD_700,
    )
    add_card(
        s8, Inches(8.3), Inches(5.28), Inches(4.33), Inches(1.45),
        "1-Click Specimen Generator",
        "Generate a compliant Factur-X 1.10 PDF/A-3 specimen and verify it immediately in the validator.",
    )
    add_footer(s8, 8)
    add_notes(s8, "Factur-X 1.10 (Dec 2026) + AFNOR XP Z12-012 v1.5 aligned.")

    # ------------------------------------------------------------------
    # Slide 9: Security, GDPR & French Sovereignty
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, SLATE_50)
    add_eyebrow(s9, "Trust, Security & GDPR")
    add_title(
        s9,
        "Built for French Sovereignty & Strict Data Minimization",
        "Designed from day one so cautious SMEs and accounting firms can upload with confidence.",
    )

    sec_cards = [
        ("100% EU & French Hosting", "Application, PostgreSQL 16, and S3 object storage run in France (Scaleway fr-par). PDF AI extraction runs on Google Cloud Paris (europe-west9).", EMERALD_700),
        ("24h Auto-Purge + 1-Click Delete", "Dual-layer purge (hourly worker + S3 1-day lifecycle) deletes all files within 24h. Users can also purge immediately in 1 click.", BLUE_700),
        ("Zero AI Training & Zero Retention", "Vertex AI EU operates with zero data retention and zero model training. Client CSV/Excel files are never sent to any LLM.", EMERALD_700),
        ("Strict Tenant Isolation & Zero-PII Logs", "Every query is scoped by workspace or HMAC-signed session cookie. Logs record job IDs and counts only—never names, SIRENs, or payloads.", BLUE_700),
    ]
    positions = [
        (Inches(0.7), Inches(2.2)),
        (Inches(6.8), Inches(2.2)),
        (Inches(0.7), Inches(4.55)),
        (Inches(6.8), Inches(4.55)),
    ]
    for (st, sb, col), (lx, ty) in zip(sec_cards, positions):
        add_card(s9, lx, ty, Inches(5.83), Inches(2.05), st, sb, accent=col)

    add_footer(s9, 9)
    add_notes(s9, "Reassure buyers on GDPR Art. 30, zero-PII logs, 24h auto-purge, and 1-click delete.")

    # ------------------------------------------------------------------
    # Slide 10: Transparent B2B Pricing
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, SLATE_50)
    add_eyebrow(s10, "Transparent B2B Pricing")
    add_title(
        s10,
        "Free for TPE, Fixed Pass for PME & Accounting Firms",
        "No hidden subscriptions — Stripe Checkout with automatic B2B VAT invoicing.",
    )
    add_framed_screenshot(s10, SHOTS_DIR / "05_tarifs.png", Inches(0.7), Inches(2.08), Inches(7.55), Inches(4.7))

    add_card(
        s10, Inches(8.5), Inches(2.08), Inches(4.13), Inches(1.42),
        "Free TPE — €0",
        "Full cleaning & CSV/XLSX + Chorus Pro export up to 100 clients + 1 PDF audit + Factur-X tools. No account.",
        accent=SLATE_600,
    )
    add_card(
        s10, Inches(8.5), Inches(3.68), Inches(4.13), Inches(1.42),
        "Pass PME — €49 excl. VAT",
        "One-time pass through Oct 31, 2027: unlimited client files (25 MB), Chorus Pro exports & 10 PDF audits.",
        accent=SLATE_900,
    )
    add_card(
        s10, Inches(8.5), Inches(5.28), Inches(4.13), Inches(1.42),
        "Cabinet Pack — €299 excl. VAT",
        "One-time pass valid through Oct 31, 2027: unlimited isolated client folders, unlimited file unlocks & white-label PDFs.",
        accent=BLUE_700,
        bg=BLUE_50,
    )
    add_footer(s10, 10)
    add_notes(s10, "Emphasize no recurring subscription trap: Free up to 100 clients, €49 one-off Pass PME (unlimited files, 10 PDF audits), €299 Cabinet Pack through Oct 2027.")

    # ------------------------------------------------------------------
    # Slide 11: Closing CTA
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, NAVY)
    add_eyebrow(s11, "Next Steps", top=Inches(0.95), dark=True)

    tb11 = s11.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(11.9), Inches(1.2))
    tf11 = tb11.text_frame
    tf11.word_wrap = True
    p11 = tf11.paragraphs[0]
    p11.text = "Get Your Client Data & Invoices Ready Before September 2027"
    p11.font.name = FONT_MAIN
    p11.font.size = Pt(32)
    p11.font.bold = True
    p11.font.color.rgb = WHITE

    p11_sub = tf11.add_paragraph()
    p11_sub.space_before = Pt(8)
    p11_sub.text = "Start with zero commitment, no account creation, in complete confidentiality."
    p11_sub.font.name = FONT_MAIN
    p11_sub.font.size = Pt(14)
    p11_sub.font.color.rgb = SLATE_400

    cta_items = [
        ("1. Request a Video Demo", "Or a free test on an anonymized file (up to 100 clients) before any deployment."),
        ("2. Audit Your Invoice PDF", "Check the 4 new 2027 CGI mentions and download your readiness scorecard."),
        ("3. Equip Your Cabinet", "Unlock unlimited client folders & white-label reports through October 2027."),
    ]
    cx = Inches(0.7)
    for ct, cd in cta_items:
        card = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, cx, Inches(3.1), Inches(3.78), Inches(2.2))
        card.adjustments[0] = 0.06
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        card.line.color.rgb = RGBColor(0x33, 0x41, 0x55)
        ctf = card.text_frame
        ctf.word_wrap = True
        ctf.margin_left = Inches(0.24)
        ctf.margin_right = Inches(0.24)
        ctf.margin_top = Inches(0.24)
        cp1 = ctf.paragraphs[0]
        cp1.text = ct
        cp1.font.name = FONT_MAIN
        cp1.font.size = Pt(15)
        cp1.font.bold = True
        cp1.font.color.rgb = BLUE_200
        cp2 = ctf.add_paragraph()
        cp2.space_before = Pt(10)
        cp2.text = cd
        cp2.font.name = FONT_MAIN
        cp2.font.size = Pt(12.5)
        cp2.font.color.rgb = SLATE_400
        cx += Inches(4.07)

    contact_box = s11.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(5.65), Inches(11.933), Inches(0.85)
    )
    contact_box.adjustments[0] = 0.15
    contact_box.fill.solid()
    contact_box.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    contact_box.line.color.rgb = BLUE_700
    contact_box.line.width = Pt(1.25)
    ctf_b = contact_box.text_frame
    ctf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    cp_b = ctf_b.paragraphs[0]
    cp_b.alignment = PP_ALIGN.CENTER
    cp_b.text = "Direct contact: contact@tierscheck.fr   ·   Hosted in France (Paris · Scaleway)   ·   24h Auto-Purge"
    cp_b.font.name = FONT_MAIN
    cp_b.font.size = Pt(13)
    cp_b.font.bold = True
    cp_b.font.color.rgb = WHITE

    add_footer(s11, 11, dark=True)
    add_notes(s11, "Close with a clear 3-step call to action and show that TiersCheck works cleanly on mobile too.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_deck()
