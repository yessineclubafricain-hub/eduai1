"""
rag/chunker.py
Step 2 of the RAG pipeline — split raw text into overlapping chunks.
Uses LangChain's RecursiveCharacterTextSplitter for smart splitting.
"""

import logging
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.core.config import settings

logger = logging.getLogger(__name__)


class TextChunker:
    """
    Splits a long document into smaller, overlapping chunks suitable
    for embedding and semantic retrieval.

    Strategy: RecursiveCharacterTextSplitter tries to split on:
        \n\n → paragraphs  (preferred)
        \n    → lines
        .      → sentences
        (space)→ words     (last resort)

    This preserves semantic units better than fixed-size splitting.
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        self.chunk_size    = chunk_size    or settings.chunk_size     # default 500
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap  # default 50

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ".", "!", "?", ",", " ", ""],
        )

    def split(self, text: str, course_id: str) -> list[dict]:
        """
        Split text into chunks and attach metadata.

        Args:
            text:      Full extracted text from the document.
            course_id: UUID of the course — stored as chunk metadata.

        Returns:
            List of dicts: [{ "text": str, "metadata": { course_id, chunk_index } }]
        """
        if not text or not text.strip():
            raise ValueError("Cannot chunk empty text.")

        raw_chunks = self._splitter.split_text(text)

        # Filter out chunks that are too short to be meaningful
        chunks = [c for c in raw_chunks if len(c.strip()) > 50]

        logger.info(
            f"Chunked course {course_id}: "
            f"{len(raw_chunks)} raw → {len(chunks)} valid chunks "
            f"(size={self.chunk_size}, overlap={self.chunk_overlap})"
        )

        return [
            {
                "text": chunk.strip(),
                "metadata": {
                    "course_id": course_id,
                    "chunk_index": i,
                    "chunk_total": len(chunks),
                },
            }
            for i, chunk in enumerate(chunks)
        ]

    def split_texts(self, texts: list[str], course_id: str) -> list[dict]:
        """
        Convenience method to chunk multiple texts (e.g. one per page)
        and merge results.
        """
        combined = "\n\n".join(texts)
        return self.split(combined, course_id)


# ── Module-level singleton ─────────────────────────────────────────────────────
chunker = TextChunker()
