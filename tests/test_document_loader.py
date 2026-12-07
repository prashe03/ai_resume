"""Tests for PDF, DOCX, and TXT document extraction."""

from __future__ import annotations

import io
import zipfile

import pytest

from app.services.document_loader import DocumentExtractionError, extract_text_from_bytes


def test_extract_txt_success() -> None:
    content = b"Jane Doe\nPython Developer with FastAPI and PostgreSQL experience."
    text = extract_text_from_bytes("resume.txt", content)
    assert "Jane Doe" in text
    assert "FastAPI" in text


def test_extract_docx_success() -> None:
    doc_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
    <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
      <w:body>
        <w:p><w:r><w:t>John Smith</w:t></w:r></w:p>
        <w:p><w:r><w:t>Senior React and TypeScript Engineer with 5 years experience.</w:t></w:r></w:p>
      </w:body>
    </w:document>"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", doc_xml)

    text = extract_text_from_bytes("resume.docx", buf.getvalue())
    assert "John Smith" in text
    assert "TypeScript" in text


def test_reject_unsupported_extension() -> None:
    with pytest.raises(DocumentExtractionError, match="Unsupported file format"):
        extract_text_from_bytes("resume.png", b"fake image bytes")


def test_reject_empty_file() -> None:
    with pytest.raises(DocumentExtractionError, match="empty"):
        extract_text_from_bytes("resume.txt", b"")
