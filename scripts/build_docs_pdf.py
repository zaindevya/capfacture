#!/usr/bin/env python3
"""Build publication-grade v0.3.0 validation PDFs from docs/*.md using headless Chrome."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
PDF_DIR = DOCS_DIR / "pdf"
CHROME_BIN = pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

DOCUMENTS = [
    {
        "src": DOCS_DIR / "00-project-overview-en.md",
        "out": PDF_DIR / "00-project-overview-en.pdf",
        "category": "Project Overview",
        "title": "TiersCheck — Project Overview",
        "subtitle": "Upstream Readiness, Client-Data Hygiene, and Pre-Emission Compliance for France's 2026–2027 E-Invoicing Reform",
        "lang": "English",
    },
    {
        "src": DOCS_DIR / "00-project-overview-fr.md",
        "out": PDF_DIR / "00-project-overview-fr.pdf",
        "category": "Présentation du Projet",
        "title": "TiersCheck — Présentation du Projet",
        "subtitle": "Préparation, fiabilisation des référentiels clients et audit de conformité pré-émission pour la réforme de la facturation électronique (2026–2027)",
        "lang": "Français",
    },
    {
        "src": DOCS_DIR / "01-cahier-des-charges.md",
        "out": PDF_DIR / "01-cahier-des-charges.pdf",
        "category": "Doc 1 — Cahier des Charges",
        "title": "Cahier des Charges — TiersCheck",
        "subtitle": "Préparation, assainissement des référentiels clients et audit de conformité pré-émission",
        "lang": "Français",
    },
    {
        "src": DOCS_DIR / "02-software-requirements.md",
        "out": PDF_DIR / "02-software-requirements.pdf",
        "category": "Doc 2 — Software Requirements Specification",
        "title": "Software Requirements Specification (SRS) — TiersCheck",
        "subtitle": "ISO/IEC/IEEE 29148 + SMART Software Requirements (SWE-*) & Traceability Matrix",
        "lang": "English",
    },
    {
        "src": DOCS_DIR / "03-technical-conception.md",
        "out": PDF_DIR / "03-technical-conception.pdf",
        "category": "Doc 3 — Technical Conception Document",
        "title": "Technical Conception Document (TCD) — TiersCheck",
        "subtitle": "C4 Architecture, Mermaid Flows, PostgreSQL DDL, OpenAPI Contracts & ADRs",
        "lang": "English",
    },
    {
        "src": DOCS_DIR / "04-deployment-runbook.md",
        "out": PDF_DIR / "04-deployment-runbook.pdf",
        "category": "Doc 4 — Operations & Deployment",
        "title": "Production Deployment & Operations Runbook — TiersCheck",
        "subtitle": "Scaleway fr-par, Docker Compose, Caddy TLS, S3 Lifecycle & Incident Playbooks",
        "lang": "English",
    },
    {
        "src": DOCS_DIR / "05-gdpr-compliance-pack.md",
        "out": PDF_DIR / "05-gdpr-compliance-pack.pdf",
        "category": "Doc 5 — Conformité RGPD & Légal",
        "title": "Dossier de Conformité RGPD & Pré-Lancement Légal — TiersCheck",
        "subtitle": "Registre Art. 30 RGPD, Sous-traitants, Procédure CNIL 72h & Liste LCEN",
        "lang": "Français",
    },
    {
        "src": DOCS_DIR / "06-qa-launch-checklist.md",
        "out": PDF_DIR / "06-qa-launch-checklist.pdf",
        "category": "Doc 6 — Pre-Launch QA",
        "title": "Pre-Launch QA & Compliance Checklist — TiersCheck",
        "subtitle": "Automated Gates, Live Dry-Runs, Regulatory Alignment & Security Sign-Off",
        "lang": "English",
    },
    {
        "src": DOCS_DIR / "07-post-launch-roadmap.md",
        "out": PDF_DIR / "07-post-launch-roadmap.pdf",
        "category": "Doc 7 — Roadmap",
        "title": "Post-Launch Roadmap (Phase 2 & 2027+) — TiersCheck",
        "subtitle": "Pilot Readiness, June 2027 Launch & Post-Launch Scale Evolutions",
        "lang": "English",
    },
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html_title}</title>
<style>
  :root {{
    --navy: #0f2537;
    --blue: #1d4ed8;
    --slate: #334155;
    --muted: #64748b;
    --border: #e2e8f0;
    --bg-soft: #f8fafc;
    --code-bg: #f1f5f9;
  }}

  @page {{
    size: A4;
    margin: 20mm 16mm 20mm 16mm;
    @top-left {{
      content: "{running_title}";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 7.5pt;
      color: #64748b;
      border-bottom: 0.5pt solid #e2e8f0;
      padding-bottom: 4pt;
      margin-bottom: 8pt;
    }}
    @top-right {{
      content: "v0.3.0";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 7.5pt;
      font-weight: 600;
      color: #1d4ed8;
      border-bottom: 0.5pt solid #e2e8f0;
      padding-bottom: 4pt;
      margin-bottom: 8pt;
    }}
    @bottom-left {{
      content: "{footer_copy}";
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 7.5pt;
      color: #64748b;
      border-top: 0.5pt solid #e2e8f0;
      padding-top: 4pt;
    }}
    @bottom-right {{
      content: "Page " counter(page) " / " counter(pages);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 7.5pt;
      color: #64748b;
      border-top: 0.5pt solid #e2e8f0;
      padding-top: 4pt;
    }}
  }}

  @page :first {{
    @top-left {{ content: none; border: none; }}
    @top-right {{ content: none; border: none; }}
    @bottom-left {{ content: none; border: none; }}
    @bottom-right {{ content: none; border: none; }}
  }}

  * {{
    box-sizing: border-box;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 9.8pt;
    line-height: 1.55;
    color: #1e293b;
    margin: 0;
    padding: 0;
  }}

  /* Cover Page */
  .cover {{
    page-break-after: always;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 250mm;
    padding: 6mm 0 4mm 0;
  }}
  .cover-top-bar {{
    height: 6pt;
    width: 100%;
    background: linear-gradient(90deg, #0f2537 0%, #1d4ed8 65%, #38bdf8 100%);
    border-radius: 3pt;
    margin-bottom: 18mm;
  }}
  .brand-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 14mm;
  }}
  .brand-name {{
    font-size: 13pt;
    font-weight: 800;
    letter-spacing: 0.04em;
    color: #0f2537;
    text-transform: uppercase;
  }}
  .category-badge {{
    display: inline-block;
    background: #eff6ff;
    color: #1d4ed8;
    border: 1pt solid #bfdbfe;
    padding: 3pt 9pt;
    border-radius: 999pt;
    font-size: 8.5pt;
    font-weight: 600;
  }}
  .cover-title {{
    font-size: 24pt;
    font-weight: 800;
    line-height: 1.18;
    color: #0f2537;
    margin: 0 0 6mm 0;
  }}
  .cover-subtitle {{
    font-size: 11.5pt;
    line-height: 1.45;
    color: #475569;
    margin: 0 0 12mm 0;
    max-width: 92%;
  }}
  .meta-grid {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 6pt 14pt;
    background: #f8fafc;
    border: 1pt solid #e2e8f0;
    border-left: 3.5pt solid #1d4ed8;
    border-radius: 4pt;
    padding: 10pt 12pt;
    margin-bottom: 12mm;
  }}
  .meta-item {{
    font-size: 8.8pt;
  }}
  .meta-label {{
    color: #64748b;
    font-weight: 600;
    text-transform: uppercase;
    font-size: 7.2pt;
    letter-spacing: 0.05em;
    display: block;
  }}
  .meta-val {{
    color: #0f2537;
    font-weight: 600;
  }}
  .toc-box {{
    border-top: 1pt solid #e2e8f0;
    padding-top: 8mm;
  }}
  .toc-title {{
    font-size: 9pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748b;
    margin: 0 0 5pt 0;
  }}
  .toc-list {{
    list-style: none;
    padding: 0;
    margin: 0;
    columns: 2;
    column-gap: 14pt;
  }}
  .toc-list li {{
    font-size: 8.8pt;
    color: #334155;
    padding: 2pt 0;
    break-inside: avoid;
  }}
  .cover-footer {{
    font-size: 8pt;
    color: #64748b;
    border-top: 0.75pt solid #e2e8f0;
    padding-top: 6pt;
    display: flex;
    justify-content: space-between;
  }}

  /* Main Content */
  h1 {{
    font-size: 18pt;
    color: #0f2537;
    border-bottom: 1.5pt solid #1d4ed8;
    padding-bottom: 4pt;
    margin-top: 0;
    break-after: avoid;
  }}
  h2 {{
    font-size: 13.5pt;
    color: #0f2537;
    margin-top: 16pt;
    margin-bottom: 6pt;
    padding-bottom: 3pt;
    border-bottom: 0.75pt solid #e2e8f0;
    break-after: avoid;
  }}
  h3 {{
    font-size: 11pt;
    color: #1e3a5f;
    margin-top: 12pt;
    margin-bottom: 4pt;
    break-after: avoid;
  }}
  h4 {{
    font-size: 10pt;
    color: #334155;
    margin-top: 9pt;
    margin-bottom: 3pt;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 7pt 0;
  }}
  ul, ol {{
    margin: 0 0 8pt 0;
    padding-left: 16pt;
  }}
  li {{
    margin-bottom: 2.5pt;
  }}
  hr {{
    border: none;
    border-top: 0.75pt solid #e2e8f0;
    margin: 12pt 0;
  }}
  a {{
    color: #1d4ed8;
    text-decoration: none;
  }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 8.3pt;
    background: var(--code-bg);
    color: #0f172a;
    padding: 1pt 3.5pt;
    border-radius: 2.5pt;
    overflow-wrap: anywhere;
  }}
  pre {{
    background: #f8fafc;
    border: 0.75pt solid #e2e8f0;
    border-left: 3pt solid #64748b;
    border-radius: 4pt;
    padding: 8pt 10pt;
    font-size: 7.8pt;
    line-height: 1.42;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    word-break: break-word;
    break-inside: avoid;
    margin: 6pt 0 10pt 0;
  }}
  pre code {{
    background: transparent;
    padding: 0;
    font-size: inherit;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6pt 0 11pt 0;
    font-size: 8.3pt;
    line-height: 1.4;
  }}
  thead {{
    display: table-header-group;
  }}
  tr {{
    break-inside: avoid;
  }}
  th {{
    background: #0f2537;
    color: #ffffff;
    font-weight: 600;
    text-align: left;
    padding: 5pt 6pt;
    border: 0.5pt solid #0f2537;
  }}
  td {{
    padding: 4.5pt 6pt;
    border: 0.5pt solid #cbd5e1;
    vertical-align: top;
    overflow-wrap: anywhere;
  }}
  tbody tr:nth-child(even) {{
    background: #f8fafc;
  }}

  /* Callouts */
  .callout {{
    border-radius: 4pt;
    padding: 8pt 11pt;
    margin: 8pt 0 10pt 0;
    break-inside: avoid;
    font-size: 9.2pt;
  }}
  .callout-title {{
    font-weight: 700;
    font-size: 8.2pt;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 3pt;
  }}
  .callout-important {{
    background: #eff6ff;
    border: 0.75pt solid #bfdbfe;
    border-left: 3.5pt solid #1d4ed8;
  }}
  .callout-important .callout-title {{ color: #1d4ed8; }}
  .callout-warning {{
    background: #fffbeb;
    border: 0.75pt solid #fde68a;
    border-left: 3.5pt solid #d97706;
  }}
  .callout-warning .callout-title {{ color: #b45309; }}
  .callout-note {{
    background: #f8fafc;
    border: 0.75pt solid #cbd5e1;
    border-left: 3.5pt solid #475569;
  }}
  .callout-note .callout-title {{ color: #334155; }}

  blockquote {{
    border-left: 3pt solid #cbd5e1;
    margin: 6pt 0 8pt 0;
    padding: 3pt 0 3pt 10pt;
    color: #475569;
  }}

  /* Mermaid */
  .mermaid-wrap {{
    background: #ffffff;
    border: 0.75pt solid #e2e8f0;
    border-radius: 4pt;
    padding: 8pt;
    margin: 8pt 0 12pt 0;
    text-align: center;
    break-inside: avoid;
  }}
  .mermaid svg {{
    max-width: 100% !important;
    height: auto !important;
  }}
</style>
</head>
<body>
  <section class="cover">
    <div>
      <div class="cover-top-bar"></div>
      <div class="brand-row">
        <span class="brand-name">TiersCheck</span>
        <span class="category-badge">{category}</span>
      </div>
      <h1 class="cover-title" style="border:none;padding:0;">{doc_title}</h1>
      <p class="cover-subtitle">{doc_subtitle}</p>
      <div class="meta-grid">
        <div class="meta-item"><span class="meta-label">Version</span><span class="meta-val">{version_label}</span></div>
        <div class="meta-item"><span class="meta-label">Date</span><span class="meta-val">{date_label}</span></div>
        <div class="meta-item"><span class="meta-label">{lang_label}</span><span class="meta-val">{lang}</span></div>
        <div class="meta-item"><span class="meta-label">{scope_label}</span><span class="meta-val">{scope_val}</span></div>
      </div>
      <div class="toc-box">
        <div class="toc-title">{toc_label}</div>
        <ul class="toc-list" id="toc-list"></ul>
      </div>
    </div>
    <div class="cover-footer">
      <span>{repo_label}</span>
      <span>{confidential_label}</span>
    </div>
  </section>

  <main id="content"></main>

  <script type="application/json" id="md-source">{md_json}</script>
  <script src="https://cdn.jsdelivr.net/npm/marked@15/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
  <script>
    (async function () {{
      const rawMd = JSON.parse(document.getElementById("md-source").textContent);
      const contentEl = document.getElementById("content");
      contentEl.innerHTML = marked.parse(rawMd, {{ gfm: true, breaks: false }});

      // Remove duplicate top H1 since it's on the cover page
      const firstH1 = contentEl.querySelector("h1");
      if (firstH1) firstH1.remove();

      // Build TOC from h2 headings
      const tocList = document.getElementById("toc-list");
      contentEl.querySelectorAll("h2").forEach((h2) => {{
        const li = document.createElement("li");
        li.textContent = h2.textContent;
        tocList.appendChild(li);
      }});

      // Convert GitHub-style alert blockquotes into styled callouts
      contentEl.querySelectorAll("blockquote").forEach((bq) => {{
        const firstP = bq.querySelector("p");
        if (!firstP) return;
        const match = firstP.innerHTML.match(/^\\s*\\[!(IMPORTANT|NOTE|WARNING|TIP)\\]\\s*/i);
        if (!match) return;
        const kind = match[1].toLowerCase();
        firstP.innerHTML = firstP.innerHTML.replace(match[0], "");
        const wrap = document.createElement("div");
        wrap.className = "callout callout-" + (kind === "tip" ? "note" : kind);
        const title = document.createElement("div");
        title.className = "callout-title";
        title.textContent = match[1].toUpperCase();
        wrap.appendChild(title);
        while (bq.firstChild) wrap.appendChild(bq.firstChild);
        bq.replaceWith(wrap);
      }});

      // Convert mermaid code blocks
      const mermaidBlocks = contentEl.querySelectorAll("pre > code.language-mermaid");
      mermaidBlocks.forEach((code) => {{
        const pre = code.parentElement;
        const wrap = document.createElement("div");
        wrap.className = "mermaid-wrap";
        const div = document.createElement("div");
        div.className = "mermaid";
        div.textContent = code.textContent;
        wrap.appendChild(div);
        pre.replaceWith(wrap);
      }});

      if (mermaidBlocks.length > 0 && window.mermaid) {{
        mermaid.initialize({{
          startOnLoad: false,
          theme: "base",
          themeVariables: {{
            primaryColor: "#eff6ff",
            primaryTextColor: "#0f2537",
            primaryBorderColor: "#1d4ed8",
            lineColor: "#475569",
            secondaryColor: "#f8fafc",
            tertiaryColor: "#f1f5f9",
            fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif",
            fontSize: "12px"
          }}
        }});
        await mermaid.run({{ querySelector: ".mermaid" }});
      }}
      window.__PDF_READY__ = true;
    }})();
  </script>
</body>
</html>
"""


def build_pdf(doc: dict[str, object], tmp_dir: pathlib.Path) -> None:
    src = pathlib.Path(doc["src"])
    out = pathlib.Path(doc["out"])
    out.parent.mkdir(parents=True, exist_ok=True)

    is_fr = doc["lang"] == "Français"
    md_text = src.read_text(encoding="utf-8")
    html_text = HTML_TEMPLATE.format(
        html_title=doc["title"],
        running_title=doc["title"],
        category=doc["category"],
        doc_title=doc["title"],
        doc_subtitle=doc["subtitle"],
        lang=doc["lang"],
        version_label="v0.3.0 (Copie de validation)" if is_fr else "v0.3.0 (Validation Copy)",
        date_label="22 décembre 2026" if is_fr else "December 22, 2026",
        lang_label="Langue" if is_fr else "Language",
        scope_label="Périmètre produit" if is_fr else "Product Scope",
        scope_val="Solution Compatible pré-émission (Hors PA)" if is_fr else "Pre-Flight Solution Compatible (Non-PA)",
        toc_label="Sommaire" if is_fr else "Contents",
        repo_label="Dépôt : facture-preflight" if is_fr else "Repository: facture-preflight",
        confidential_label="Document de projet — Diffusion interne" if is_fr else "Project Brief — Internal Distribution",
        footer_copy="TiersCheck — Copie de validation v0.3.0" if is_fr else "TiersCheck — Validation Copy v0.3.0",
        md_json=json.dumps(md_text),
    )

    html_path = tmp_dir / f"{src.stem}.html"
    html_path.write_text(html_text, encoding="utf-8")

    cmd = [
        str(CHROME_BIN),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--virtual-time-budget=12000",
        f"--print-to-pdf={out}",
        html_path.as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not out.exists() or out.stat().st_size == 0:
        raise RuntimeError(
            f"Failed to build {out.name} (exit {res.returncode}):\n{res.stderr}"
        )
    print(f"Built {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


def main() -> int:
    if not CHROME_BIN.exists():
        print(f"Error: Chrome not found at {CHROME_BIN}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="tierscheck-docs-") as tmp:
        tmp_dir = pathlib.Path(tmp)
        for doc in DOCUMENTS:
            build_pdf(doc, tmp_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
