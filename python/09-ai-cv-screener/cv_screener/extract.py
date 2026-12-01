"""Extract plain text from CV files (.pdf, .docx, .txt, .md)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from .pii import file_ref

SUPPORTED_SUFFIXES = {".pdf", ".docx", ".txt", ".md"}
MAX_CV_CHARS = 15_000  # keeps prompts small and cheap; a 3-page CV is ~6-9k chars

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class CVDocument:
    path: Path
    text: str

    @property
    def ref(self) -> str:
        return file_ref(self.path)


def _read_pdf(path: Path) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


def _read_docx(path: Path) -> str:
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        parts.extend(cell.text for row in table.rows for cell in row.cells)
    return "\n".join(parts)


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = _read_pdf(path)
    elif suffix == ".docx":
        text = _read_docx(path)
    elif suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="replace")
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    return "\n".join(line.rstrip() for line in text.splitlines()).strip()[:MAX_CV_CHARS]


def load_cvs(folder: Path) -> list[CVDocument]:
    if not folder.is_dir():
        raise FileNotFoundError(f"CV folder not found: {folder}")
    cvs: list[CVDocument] = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue
        try:
            text = extract_text(path)
        except Exception as exc:  # corrupt files must not stop the batch
            log.warning("Skipping %s: could not read (%s)", file_ref(path), type(exc).__name__)
            continue
        if len(text) < 50:
            log.warning("Skipping %s: no extractable text (scanned PDF?)", file_ref(path))
            continue
        cvs.append(CVDocument(path, text))
    log.info("Loaded %d CV(s) from %s", len(cvs), folder.name)
    return cvs
