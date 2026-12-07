"""Utilities to extract clean text from uploaded PDF, DOCX, and TXT files."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from pypdf import PdfReader

from app.config import settings


class DocumentExtractionError(ValueError):
    """Raised when an uploaded file cannot be validated or extracted."""


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Validate file metadata and extract normalized plain text."""
    if not content:
        raise DocumentExtractionError("Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise DocumentExtractionError(
            f"File exceeds maximum size of {settings.max_upload_bytes // (1024 * 1024)} MB."
        )

    ext = Path(filename or "").suffix.lower()
    if ext not in settings.allowed_extensions:
        supported = ", ".join(settings.allowed_extensions)
        raise DocumentExtractionError(
            f"Unsupported file format '{ext or 'unknown'}'. Supported formats: {supported}."
        )

    if ext == ".pdf":
        text = _extract_pdf(content)
    elif ext == ".docx":
        text = _extract_docx(content)
    else:
        text = _extract_txt(content)

    cleaned = normalize_whitespace(text)
    if len(cleaned) < 20:
        raise DocumentExtractionError(
            "Could not extract readable text from the document. If this is a scanned image PDF, please paste the text directly."
        )
    return cleaned


def _extract_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentExtractionError(f"Invalid or unreadable PDF file: {exc}") from exc

    pages: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(page_text)
    return "\n".join(pages)


def _extract_docx(content: bytes) -> str:
    """Extract paragraph and table text from a DOCX archive using standard-library XML parsing."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise DocumentExtractionError("Invalid DOCX archive: missing word/document.xml.")
            xml_bytes = archive.read("word/document.xml")
    except DocumentExtractionError:
        raise
    except Exception as exc:
        raise DocumentExtractionError(f"Invalid or unreadable DOCX file: {exc}") from exc

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise DocumentExtractionError(f"Malformed DOCX XML content: {exc}") from exc

    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    blocks: list[str] = []

    for body in root.findall(f"{w_ns}body"):
        for child in body:
            if child.tag == f"{w_ns}p":
                text = _extract_paragraph_text(child, w_ns)
                if text:
                    blocks.append(text)
            elif child.tag == f"{w_ns}tbl":
                for row in child.findall(f"{w_ns}tr"):
                    cells = []
                    for cell in row.findall(f"{w_ns}tc"):
                        cell_parts = [
                            _extract_paragraph_text(p, w_ns)
                            for p in cell.findall(f"{w_ns}p")
                        ]
                        cell_text = " ".join(part for part in cell_parts if part)
                        if cell_text:
                            cells.append(cell_text)
                    if cells:
                        blocks.append(" | ".join(cells))

    return "\n".join(blocks)


def _extract_paragraph_text(paragraph: ET.Element, w_ns: str) -> str:
    tokens = [elem.text for elem in paragraph.iter(f"{w_ns}t") if elem.text]
    return "".join(tokens).strip()


def _extract_txt(content: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentExtractionError("Unable to decode text file encoding.")


def normalize_whitespace(text: str) -> str:
    """Normalize line breaks and excessive spaces while preserving section layout."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    collapsed = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return collapsed.strip()
