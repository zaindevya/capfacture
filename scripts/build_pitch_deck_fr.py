#!/usr/bin/env python3
"""Build the French CapFacture customer pitch deck (docs/pitch/CapFacture-Pitch-Clients-FR.pptx)."""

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
OUT_PATH = PITCH_DIR / "CapFacture-Pitch-Clients-FR.pptx"

# Brand Palette
NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE_900 = RGBColor(0x0F, 0x17, 0x2A)
SLATE_600 = RGBColor(0x47, 0x55, 0x69)
SLATE_400 = RGBColor(0x94, 0xA3, 0xB8)
SLATE_200 = RGBColor(0xE2, 0xE8, 0xF0)
SLATE_50 = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE_700 = RGBColor(0x1D, 0x4E, 0xD8)
BLUE_200 = RGBColor(0xBF, 0xDB, 0xFE)
BLUE_50 = RGBColor(0xEF, 0xF6, 0xFF)
EMERALD_700 = RGBColor(0x04, 0x78, 0x57)
EMERALD_50 = RGBColor(0xEC, 0xFD, 0xF5)
AMBER_700 = RGBColor(0xB4, 0x53, 0x09)
RED_700 = RGBColor(0xB9, 0x1C, 0x1C)

FONT_MAIN = "Helvetica Neue"


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_eyebrow(slide, text: str, left=Inches(0.7), top=Inches(0.45), dark: bool = False) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(3.5), Inches(0.32))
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
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.88), Inches(11.9), Inches(0.6))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(27)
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
    p.text = "CapFacture  ·  Pré-contrôle facturation électronique 2026–2027  ·  Solution Compatible (Hors PA)"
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
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Couverture
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    add_eyebrow(s1, "Réforme Facturation Électronique  ·  2026–2027", top=Inches(1.15), dark=True)

    tb = s1.shapes.add_textbox(Inches(0.7), Inches(1.75), Inches(11.5), Inches(1.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "CapFacture"
    p.font.name = FONT_MAIN
    p.font.size = Pt(46)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    p2.text = "Préparez vos données clients et vos factures\navant la bascule en facturation électronique"
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(26)
    p2.font.bold = True
    p2.font.color.rgb = BLUE_200

    sb = s1.shapes.add_textbox(Inches(0.7), Inches(4.05), Inches(10.8), Inches(0.8))
    stf = sb.text_frame
    stf.word_wrap = True
    sp = stf.paragraphs[0]
    sp.text = (
        "Nettoyez vos fichiers clients via la base officielle INSEE/SIRENE, préparez vos lots "
        "Annuaire PPF (Chorus Pro), auditez vos modèles de factures PDF 2027 et validez vos "
        "Factur-X 1.10 — avant même de vous raccorder à votre Plateforme Agréée (PA)."
    )
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(14.5)
    sp.font.color.rgb = SLATE_400

    pills = [
        "Hébergé en France (Paris)",
        "Purge auto 24h (RGPD)",
        "Essai gratuit sans compte",
        "Solution Compatible (Hors PA)",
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
        "CapFacture est une Solution Compatible de préparation pré-émission conçue pour les TPE/PME et les cabinets d'expertise comptable avant l'échéance du 1er septembre 2027.",
    )

    # ------------------------------------------------------------------
    # Slide 2: L'urgence réglementaire 2026-2027
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, SLATE_50)
    add_eyebrow(s2, "Urgence réglementaire")
    add_title(
        s2,
        "Pourquoi préparer vos fichiers et factures dès maintenant ?",
        "La réception est déjà obligatoire (sept. 2026) ; l'émission TPE/PME devient obligatoire le 1er septembre 2027.",
    )

    stats = [
        ("1er sept. 2026", "En vigueur", "Réception obligatoire pour toutes les entreprises ; émission et e-reporting pour les GE et ETI.", BLUE_700),
        ("1er sept. 2027", "Échéance TPE / PME", "Émission électronique et e-reporting obligatoires pour toutes les PME, TPE et micro-entreprises.", AMBER_700),
        ("50 € / facture", "Loi de finances 2026", "Amende fiscale par facture émise hors circuit électronique, plafonnée à 15 000 € par an.", RED_700),
    ]
    sx = Inches(0.7)
    for big, label, desc, col in stats:
        add_card(s2, sx, Inches(2.1), Inches(3.8), Inches(1.75), f"{big}  —  {label}", desc, accent=col)
        sx += Inches(4.06)

    add_card(
        s2,
        Inches(0.7),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "1. Fichiers clients dégradés",
        "Les exports Excel suppriment les zéros initiaux, transforment les SIRET en notation scientifique (4,43E+13) et conservent des sociétés radiées.",
        accent=RED_700,
    )
    add_card(
        s2,
        Inches(4.76),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "2. Mentions 2027 manquantes",
        "Les factures Word ou Excel omettent souvent les 4 nouvelles mentions obligatoires du CGI (SIREN client, livraison, nature, TVA sur les débits).",
        accent=AMBER_700,
    )
    add_card(
        s2,
        Inches(8.82),
        Inches(4.15),
        Inches(3.8),
        Inches(2.5),
        "3. Rejets des Plateformes Agréées",
        "Les PA bloquent toute facture avec un SIREN invalide ou une mention manquante, retardant vos encaissements et fragilisant votre trésorerie.",
        accent=BLUE_700,
    )
    add_footer(s2, 2)
    add_notes(
        s2,
        "Rappeler l'amende de 50 € par facture (plafonnée à 15 000 €/an) et surtout le risque de rejet de facture et de retard de paiement.",
    )

    # ------------------------------------------------------------------
    # Slide 3: Positionnement clair (Hors PA)
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, SLATE_50)
    add_eyebrow(s3, "Positionnement clair")
    add_title(
        s3,
        "Ce qu'est CapFacture — et ce qu'il n'est pas",
        "Une Solution Compatible de préparation amont, sans aucun verrouillage vis-à-vis de votre future Plateforme Agréée.",
    )

    rows_data = [
        ["Critère", "CapFacture", "Plateforme Agréée (PA)", "Portail Public (PPF)"],
        ["Statut réglementaire", "Solution Compatible (pré-émission)", "Immatriculée par la DGFiP", "Infrastructure publique de l'État"],
        ["Rôle principal", "Nettoyage clients, audit PDF, Factur-X", "Émission, réception & routage fiscal", "Annuaire central & concentrateur"],
        ["Transmission de factures", "Non (export local uniquement)", "Oui (routage inter-PA et PPF)", "Non (annuaire et fiscalité uniquement)"],
        ["Fenêtre d'usage", "Préparation (T-90j à T0) & contrôles", "Exploitation quotidienne continue", "Exploitation continue"],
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
        "Zéro verrouillage fournisseur",
        "Utilisez CapFacture dès aujourd'hui pour assainir vos données et modèles — puis raccordez-vous librement à la Plateforme Agréée de votre choix.",
        accent=EMERALD_700,
        bg=EMERALD_50,
    )
    add_footer(s3, 3)
    add_notes(
        s3,
        "Lever toute ambiguïté : CapFacture n'est pas une PA et ne remplace pas la PA du client ; il prépare le terrain pour éviter les rejets.",
    )

    # ------------------------------------------------------------------
    # Slide 4: Prise en main immédiate
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, SLATE_50)
    add_eyebrow(s4, "Prise en main immédiate")
    add_title(
        s4,
        "Testez en quelques secondes, sans créer de compte",
        "Conçu pour les dirigeants, DAF et collaborateurs comptables — aucune compétence technique requise.",
    )
    add_framed_screenshot(s4, SHOTS_DIR / "01_home_hero.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s4, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.06),
        "Import CSV ou Excel (≤ 25 Mo)",
        "Détection automatique de l'encodage (accents) et des séparateurs.",
    )
    add_card(
        s4, Inches(8.3), Inches(3.28), Inches(4.33), Inches(1.06),
        "Démo en 1 clic (8 clients fictifs)",
        "Testez l'outil immédiatement sans exposer aucune donnée réelle.",
        accent=EMERALD_700,
    )
    add_card(
        s4, Inches(8.3), Inches(4.48), Inches(4.33), Inches(1.06),
        "Gratuit jusqu'à 100 clients",
        "Nettoyage complet, SIRENE, export CSV/Excel et Chorus Pro offerts jusqu'à 100 lignes.",
    )
    add_card(
        s4, Inches(8.3), Inches(5.68), Inches(4.33), Inches(1.06),
        "Aucune donnée sensible requise",
        "Seules Raison sociale, SIREN/SIRET et TVA suffisent (sans e-mail ni IBAN).",
        accent=EMERALD_700,
    )
    add_footer(s4, 4)
    add_notes(s4, "Montrer la simplicité de la page d'accueil : glisser-déposer, bouton exemple 1 clic, et badges de réassurance RGPD.")

    # ------------------------------------------------------------------
    # Slide 5: Module 1 — Assainissement clients
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, SLATE_50)
    add_eyebrow(s5, "Module 1 · Assainissement clients")
    add_title(
        s5,
        "Réparez vos fichiers Excel et vérifiez chaque client",
        "Visualisez chaque correction avant/après grâce à l'aperçu interactif et au rapprochement INSEE/SIRENE.",
    )
    # Crop 02_home_full.png cleanly right above "APERÇU CONCRET DU RÉSULTAT"
    full_path = SHOTS_DIR / "02_home_full.png"
    preview_path = SHOTS_DIR / "02_home_preview.png"
    if full_path.exists():
        with Image.open(full_path) as im:
            w, h = im.size
            im.crop((0, int(h * 0.51), w, int(h * 0.858))).save(preview_path)

    add_framed_screenshot(s5, preview_path, Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s5, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.06),
        "Réparation des erreurs Excel",
        "Restaure les zéros initiaux perdus et répare les SIRET en notation scientifique.",
    )
    add_card(
        s5, Inches(8.3), Inches(3.28), Inches(4.33), Inches(1.06),
        "Statut officiel SIRENE",
        "Signale immédiatement les entreprises et établissements fermés (radiés).",
        accent=RED_700,
    )
    add_card(
        s5, Inches(8.3), Inches(4.48), Inches(4.33), Inches(1.06),
        "Contrôle & calcul de TVA",
        "Vérifie la clé TVA française et calcule la TVA théorique manquante (hors franchise en base).",
    )
    add_card(
        s5, Inches(8.3), Inches(5.68), Inches(4.33), Inches(1.06),
        "Protection Non-Diffusibles",
        "Préserve intactes vos données d'origine pour les entités protégées INSEE.",
        accent=EMERALD_700,
    )
    add_footer(s5, 5)
    add_notes(s5, "Commenter le tableau avant/après : Boulangerie Dupont réparée, Atelier Morel zéro restauré, SARL Lefèvre signalée fermée.")

    # ------------------------------------------------------------------
    # Slide 6: Module 2 — Pont Annuaire PPF (Chorus Pro)
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, SLATE_50)
    add_eyebrow(s6, "Module 2 · Passerelle Annuaire PPF")
    add_title(
        s6,
        "Pont Annuaire PPF (Chorus Pro)",
        "Identifiez en masse quels clients disposent déjà d'une Plateforme Agréée déclarée dans l'Annuaire national.",
    )

    steps = [
        ("Étape 1", "Déduplication SIREN", "CapFacture extrait et déduplique tous les SIREN actifs à 9 chiffres de votre fichier.", BLUE_700),
        ("Étape 2", "Lots .txt conformes", "Génère des fichiers UTF-8 plafonnés à ≤ 5 000 SIREN et ≤ 900 Ko (< 1 Mo Chorus Pro).", BLUE_700),
        ("Étape 3", "Dépôt Chorus Pro", "Déposez le lot .txt sur facturation.chorus-pro.gouv.fr et téléchargez le CSV résultat.", AMBER_700),
        ("Étape 4", "Ré-import & fusion", "Réimportez le CSV dans CapFacture pour joindre le statut PA à chaque ligne client.", EMERALD_700),
    ]
    bx = Inches(0.7)
    for num, stitle, sdesc, col in steps:
        add_card(s6, bx, Inches(2.35), Inches(2.75), Inches(2.65), f"{num} : {stitle}", sdesc, accent=col)
        bx += Inches(3.06)

    add_card(
        s6,
        Inches(0.7),
        Inches(5.35),
        Inches(11.933),
        Inches(1.25),
        "Un gain de temps majeur hors Plateforme Agréée",
        "L'accès API direct à l'Annuaire étant réservé aux PA immatriculées, CapFacture automatise le découpage conforme des lots .txt "
        "et la réconciliation des résultats sans aucune formule Excel manuelle.",
        accent=BLUE_700,
        bg=BLUE_50,
    )
    add_footer(s6, 6)
    add_notes(s6, "Expliquer les limites Chorus Pro (≤ 5 000 SIREN et ≤ 900 Ko par fichier) gérées automatiquement.")

    # ------------------------------------------------------------------
    # Slide 7: Module 3 — Audit de factures PDF 2027
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, SLATE_50)
    add_eyebrow(s7, "Module 3 · Audit modèles de factures")
    add_title(
        s7,
        "Auditez vos factures PDF face aux mentions 2027",
        "Détecte les mentions manquantes sur PDF numériques ou scannés, avec un indice de préparation sur 100.",
    )
    add_framed_screenshot(s7, SHOTS_DIR / "03_audit_example.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s7, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.45),
        "4 nouvelles mentions CGI 2027",
        "Contrôle SIREN client, adresse de livraison distincte, nature de l'opération et option TVA d'après les débits.",
        accent=RED_700,
    )
    add_card(
        s7, Inches(8.3), Inches(3.68), Inches(4.33), Inches(1.45),
        "PDF natifs et scannés (200 DPI)",
        "Extraction directe du texte ou analyse visuelle par IA hébergée à Paris (zéro rétention).",
    )
    add_card(
        s7, Inches(8.3), Inches(5.28), Inches(4.33), Inches(1.45),
        "Rapports PDF en marque blanche",
        "Exportez des rapports Vert / Ambre / Rouge personnalisés avec le logo de votre cabinet.",
        accent=EMERALD_700,
    )
    add_footer(s7, 7)
    add_notes(s7, "Mettre en avant la jauge 75/100 et les recommandations concrètes en français clair.")

    # ------------------------------------------------------------------
    # Slide 8: Module 4 — Factur-X 1.10
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, SLATE_50)
    add_eyebrow(s8, "Module 4 · Moteur Factur-X 1.10")
    add_title(
        s8,
        "Générez et validez vos factures Factur-X 1.10",
        "Contrôle technique en 3 étapes traduit en français clair — sans avoir besoin de lire du XML.",
    )
    add_framed_screenshot(s8, SHOTS_DIR / "04_facturx.png", Inches(0.7), Inches(2.08), Inches(7.35), Inches(4.7))

    add_card(
        s8, Inches(8.3), Inches(2.08), Inches(4.33), Inches(1.45),
        "Validation en 3 étapes",
        "1. Conteneur PDF/A-3\n2. Schéma XML CII (XSD)\n3. Règles métier EN 16931 & BR-FR-CTC",
    )
    add_card(
        s8, Inches(8.3), Inches(3.68), Inches(4.33), Inches(1.45),
        "Traduction en français clair",
        "Chaque erreur technique Schematron est traduite en action corrective compréhensible.",
        accent=EMERALD_700,
    )
    add_card(
        s8, Inches(8.3), Inches(5.28), Inches(4.33), Inches(1.45),
        "Générateur de spécimen en 1 clic",
        "Créez une facture Factur-X 1.10 conforme pour vos tests et vérifiez-la aussitôt.",
    )
    add_footer(s8, 8)
    add_notes(s8, "Aligné sur Factur-X 1.10 (déc. 2026) et AFNOR XP Z12-012 v1.5.")

    # ------------------------------------------------------------------
    # Slide 9: Sécurité, RGPD & Souveraineté
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, SLATE_50)
    add_eyebrow(s9, "Confiance, Sécurité & RGPD")
    add_title(
        s9,
        "Souveraineté française et minimisation des données",
        "Pensé dès l'origine pour rassurer les dirigeants et les experts-comptables les plus exigeants.",
    )

    sec_cards = [
        ("Hébergement 100 % France / UE", "Serveurs applicatifs, PostgreSQL 16 et stockage S3 hébergés à Paris (Scaleway fr-par). Inférence PDF sur Google Cloud Paris (europe-west9).", EMERALD_700),
        ("Purge auto 24h + suppression 1 clic", "Double barrière de purge (tâche horaire + règle S3 à 1 jour). L'utilisateur peut aussi tout supprimer immédiatement en 1 clic.", BLUE_700),
        ("Zéro entraînement IA & zéro rétention", "Vertex AI UE fonctionne sans rétention ni entraînement sur vos documents. Les fichiers clients CSV/Excel ne sont jamais envoyés à une IA.", EMERALD_700),
        ("Cloisonnement strict & logs sans PII", "Chaque requête est isolée par dossier cabinet ou jeton signé. Les journaux techniques ne contiennent ni nom, ni SIREN, ni fichier.", BLUE_700),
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
    add_notes(s9, "Rassurer sur le registre Art. 30 RGPD, l'hébergement Paris, la purge 24h et la suppression en 1 clic.")

    # ------------------------------------------------------------------
    # Slide 10: Tarification B2B transparente
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, SLATE_50)
    add_eyebrow(s10, "Tarification B2B transparente")
    add_title(
        s10,
        "Gratuit TPE, Pass PME ou Pack Cabinet — sans abonnement",
        "Paiement sécurisé Stripe avec gestion automatique de la TVA B2B.",
    )
    add_framed_screenshot(s10, SHOTS_DIR / "05_tarifs.png", Inches(0.7), Inches(2.08), Inches(7.55), Inches(4.7))

    add_card(
        s10, Inches(8.5), Inches(2.08), Inches(4.13), Inches(1.42),
        "Gratuit TPE — 0 €",
        "Nettoyage complet + export CSV/Excel & Chorus Pro jusqu'à 100 clients + 1 audit PDF + outils Factur-X. Sans compte.",
        accent=SLATE_600,
    )
    add_card(
        s10, Inches(8.5), Inches(3.68), Inches(4.13), Inches(1.42),
        "Pass PME — 49 € HT",
        "Paiement unique jusqu'au 31/10/2027 : fichiers clients illimités (25 Mo), Chorus Pro illimité & 10 audits PDF.",
        accent=SLATE_900,
    )
    add_card(
        s10, Inches(8.5), Inches(5.28), Inches(4.13), Inches(1.42),
        "Pack Cabinet — 299 € HT",
        "Paiement unique valable jusqu'au 31/10/2027 : dossiers clients illimités, fichiers illimités & audits marque blanche.",
        accent=BLUE_700,
        bg=BLUE_50,
    )
    add_footer(s10, 10)
    add_notes(s10, "Insister sur l'absence de reconduction tacite : Gratuit TPE jusqu'à 100 clients, Pass PME 49 € HT (fichiers illimités, 10 audits PDF) ou Pack Cabinet 299 € HT jusqu'en octobre 2027.")

    # ------------------------------------------------------------------
    # Slide 11: Passez à l'action
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, NAVY)
    add_eyebrow(s11, "Prochaines étapes", top=Inches(0.95), dark=True)

    tb11 = s11.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(11.9), Inches(1.2))
    tf11 = tb11.text_frame
    tf11.word_wrap = True
    p11 = tf11.paragraphs[0]
    p11.text = "Fiabilisez vos données et factures avant septembre 2027"
    p11.font.name = FONT_MAIN
    p11.font.size = Pt(32)
    p11.font.bold = True
    p11.font.color.rgb = WHITE

    p11_sub = tf11.add_paragraph()
    p11_sub.space_before = Pt(8)
    p11_sub.text = "Démarrez sans engagement, sans création de compte et en toute confidentialité."
    p11_sub.font.name = FONT_MAIN
    p11_sub.font.size = Pt(14)
    p11_sub.font.color.rgb = SLATE_400

    cta_items = [
        ("1. Demandez une démo vidéo", "Ou un test gratuit sur un fichier anonymisé (jusqu'à 100 clients) avant tout déploiement."),
        ("2. Auditez votre modèle PDF", "Vérifiez les 4 nouvelles mentions 2027 et recevez votre indice de préparation sur 100."),
        ("3. Équipez votre cabinet", "Centralisez vos dossiers clients et éditez vos rapports en marque blanche jusqu'en oct. 2027."),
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
    cp_b.text = "Contact direct : contact@capfacture.fr   ·   Hébergé en France (Paris · Scaleway)   ·   Purge auto 24h"
    cp_b.font.name = FONT_MAIN
    cp_b.font.size = Pt(13)
    cp_b.font.bold = True
    cp_b.font.color.rgb = WHITE

    add_footer(s11, 11, dark=True)
    add_notes(s11, "Conclure avec les 3 étapes d'adoption et montrer la compatibilité mobile.")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    build_deck()
