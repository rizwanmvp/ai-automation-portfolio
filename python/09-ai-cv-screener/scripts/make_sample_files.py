"""Generate the fictional .pdf and .docx sample CVs used by the demo.

Run once from the project root:
    uv run --python 3.12 --with reportlab --with python-docx python scripts/make_sample_files.py
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parent.parent / "samples" / "cvs"

FATIMA_PDF = [
    ("title", "Fatima Noor"),
    ("body", "fatima.noor@example.com | +92 322 555 0107 | Multan"),
    ("body", "Total experience: 3.5 years"),
    ("h", "Summary"),
    ("body", "Integration developer building LLM assistants and n8n workflows for online retailers."),
    ("h", "Experience"),
    ("body", "<b>Automation Developer - Cobaltreef Digital (fictional) | 2023 - present</b>"),
    ("body", "- Built n8n workflows linking Shopify orders, the CRM and WhatsApp notifications."),
    ("body", "- Added Claude and OpenAI powered reply drafting for the support inbox."),
    ("body", "- Wrote Python microservices exposing REST APIs; SQL (PostgreSQL) for reporting."),
    ("body", "<b>Junior Python Developer - Larkspur Systems (fictional) | 2022 - 2023</b>"),
    ("body", "- Data cleaning scripts and scheduled exports."),
    ("h", "Skills"),
    ("body", "Python, SQL, REST APIs, n8n, OpenAI, Claude, Shopify"),
]

BILAL_DOCX = [
    "Bilal Hassan Zaidi",
    "bilal.zaidi@example.com | +92 336 555 0108 | Peshawar",
    "Total experience: 1 year",
    "EXPERIENCE",
    "Python Intern - Greenmoss Analytics (fictional) | 2025 - 2026",
    "- Wrote Python scripts to clean CSV exports and load them into SQL (SQLite).",
    "- Helped test internal dashboards.",
    "SKILLS",
    "Python, SQL, Excel, Power BI",
]


def make_pdf(path: Path) -> None:
    styles = getSampleStyleSheet()
    style_map = {"title": styles["Title"], "h": styles["Heading2"], "body": styles["BodyText"]}
    story = []
    for kind, text in FATIMA_PDF:
        story.append(Paragraph(text, style_map[kind]))
        if kind == "h":
            story.append(Spacer(1, 4))
    SimpleDocTemplate(str(path), pagesize=A4, title="Fatima Noor - CV (fictional)").build(story)


def make_docx(path: Path) -> None:
    doc = Document()
    doc.add_heading(BILAL_DOCX[0], level=1)
    for line in BILAL_DOCX[1:]:
        doc.add_paragraph(line)
    doc.save(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_pdf(OUT / "fatima_noor.pdf")
    make_docx(OUT / "bilal_zaidi.docx")
    print(f"Wrote sample PDF and DOCX CVs to {OUT}")
