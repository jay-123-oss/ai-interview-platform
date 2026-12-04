"""DOCX and plain-text resume parsers reusing PDFResumeParser entity extraction."""

from __future__ import annotations

from datetime import datetime, timezone

import docx

from ..domain.resume import Resume
from .pdf_parser import PDFResumeParser


class DOCXResumeParser(PDFResumeParser):
    """Parse DOCX resumes using python-docx and shared entity extraction."""

    def parse(self, file_path: str) -> Resume:
        doc = docx.Document(file_path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        text_content = "\n".join(parts)
        resume = Resume(
            file_name=file_path.rsplit("/", 1)[-1],
            file_path=file_path,
            parsed_at=datetime.now(timezone.utc),
            text_content=text_content.strip(),
        )
        return self._extract_entities(resume)


class TextResumeParser(PDFResumeParser):
    """Parse TXT and Markdown resumes."""

    def parse(self, file_path: str) -> Resume:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            text_content = f.read()
        resume = Resume(
            file_name=file_path.rsplit("/", 1)[-1],
            file_path=file_path,
            parsed_at=datetime.now(timezone.utc),
            text_content=text_content.strip(),
        )
        return self._extract_entities(resume)
