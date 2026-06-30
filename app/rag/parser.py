"""
rag/parser.py
Step 1 of the RAG pipeline — extract raw text from uploaded files.
Supports: PDF (PyMuPDF) and plain text (.txt).
"""

import fitz  # PyMuPDF
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DocumentParser:
    """
    Parses uploaded course files into clean plain text.

    Supported formats:
        - PDF  → extracted page by page using PyMuPDF
        - TXT  → read directly
    """

    def parse(self, file_path: str) -> str:
        """
        Main entry point. Detects file type and routes to the correct parser.

        Args:
            file_path: Absolute or relative path to the uploaded file.

        Returns:
            Extracted text as a single string.

        Raises:
            ValueError: If the file type is not supported.
            FileNotFoundError: If the file does not exist.
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return self._parse_pdf(path)
        elif suffix == ".txt":
            return self._parse_txt(path)
        else:
            raise ValueError(
                f"Unsupported file type: '{suffix}'. Only PDF and TXT are supported."
            )

    # ── Private helpers ────────────────────────────────────────────────────────

    def _parse_pdf(self, path: Path) -> str:
        """
        Extract text from a PDF using PyMuPDF (fitz).
        Iterates page by page and joins content.
        """
        logger.info(f"Parsing PDF: {path.name}")
        text_parts = []

        with fitz.open(str(path)) as doc:
            total_pages = len(doc)
            logger.info(f"  → {total_pages} pages found")

            for page_num, page in enumerate(doc, start=1):
                page_text = page.get_text("text")  # plain text extraction

                # Skip blank pages
                if page_text.strip():
                    text_parts.append(f"[Page {page_num}]\n{page_text.strip()}")

        if not text_parts:
            raise ValueError("No readable text found in the PDF. The file may be scanned/image-based.")

        full_text = "\n\n".join(text_parts)
        logger.info(f"  → Extracted {len(full_text)} characters from {path.name}")
        return full_text

    def _parse_txt(self, path: Path) -> str:
        """
        Read a plain text file. Tries UTF-8 first, falls back to latin-1.
        """
        logger.info(f"Parsing TXT: {path.name}")

        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            logger.warning("UTF-8 failed, retrying with latin-1")
            text = path.read_text(encoding="latin-1")

        text = text.strip()
        if not text:
            raise ValueError("The text file is empty.")

        logger.info(f"  → Extracted {len(text)} characters from {path.name}")
        return text


# ── Module-level singleton ─────────────────────────────────────────────────────
parser = DocumentParser()
