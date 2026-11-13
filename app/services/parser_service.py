from pathlib import Path

from app.core.exceptions import AppError


class ParserService:
    """File -> plain text. PDF via PyMuPDF, DOCX via python-docx."""

    def parse(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext == ".pdf":
            text = self._pdf(path)
        elif ext == ".docx":
            text = self._docx(path)
        else:
            raise AppError(f"Unsupported file type: {ext}")
        text = "\n".join(line.rstrip() for line in text.splitlines())
        if len(text.strip()) < 50:
            raise AppError("No extractable text found (scanned/image PDF? OCR is not enabled in this POC).")
        return text

    @staticmethod
    def _pdf(path: Path) -> str:
        import pymupdf
        with pymupdf.open(path) as doc:
            return "\n".join(page.get_text("text") for page in doc)

    @staticmethod
    def _docx(path: Path) -> str:
        from docx import Document
        doc = Document(str(path))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        return "\n".join(parts)
