"""
rag/retriever.py
Step 5 of the RAG pipeline — semantic search + context assembly.
Combines the embedder and vector store into a single retrieval interface
used by all services (summary, quiz, correction).
"""

import logging
from app.rag.embedder import embedder
from app.rag.vectorstore import vector_store
from app.core.config import settings

logger = logging.getLogger(__name__)


class Retriever:
    """
    High-level retrieval interface for the RAG pipeline.

    Usage in a service:
        context = retriever.get_context(course_id, "Explain photosynthesis")
        prompt  = SUMMARY_PROMPT.format(context=context)
    """

    def get_context(
        self,
        course_id: str,
        query: str,
        top_k: int | None = None,
    ) -> str:
        """
        Retrieve the most relevant course chunks for a query.

        Steps:
            1. Embed the query text
            2. Search ChromaDB for top-K similar chunks
            3. Join chunks into a single context string

        Args:
            course_id: UUID of the course to search.
            query:     Natural language query or task description.
            top_k:     Number of chunks to retrieve (default from settings).

        Returns:
            Context string ready to inject into a prompt.
        """
        k = top_k or settings.retriever_top_k

        logger.debug(f"Retrieving context for course {course_id} | query: {query[:60]}...")

        # Step 1 — embed query
        query_vector = embedder.embed_query(query)

        # Step 2 — search vector store
        chunks = vector_store.query(course_id, query_vector, top_k=k)

        if not chunks:
            logger.warning(f"No chunks found for course {course_id}")
            return ""

        # Step 3 — build context string
        context = self._build_context(chunks)
        logger.debug(f"Context built: {len(context)} characters from {len(chunks)} chunks")
        return context

    def get_full_context(self, course_id: str, max_chunks: int = 20) -> str:
        """
        Retrieve a broad context covering the entire course.
        Used for summary and key-point generation where we want wide coverage.

        Queries with a general topic to get diverse chunks.
        """
        # Use a generic educational query to spread across the course
        queries = [
            "main topics and concepts",
            "important definitions and principles",
            "key examples and applications",
        ]

        all_chunks = []
        seen_texts = set()

        for q in queries:
            query_vector = embedder.embed_query(q)
            chunks = vector_store.query(course_id, query_vector, top_k=max_chunks // len(queries))
            for chunk in chunks:
                if chunk["text"] not in seen_texts:
                    all_chunks.append(chunk)
                    seen_texts.add(chunk["text"])

        # Sort by chunk index so context reads naturally
        all_chunks.sort(key=lambda c: c["metadata"].get("chunk_index", 0))
        all_chunks = all_chunks[:max_chunks]

        return self._build_context(all_chunks)

    def get_context_for_questions(
        self,
        course_id: str,
        questions: list[str],
    ) -> str:
        """
        Retrieve context relevant to a list of questions.
        Used by the correction service to find course content
        related to the questions a student got wrong.
        """
        combined_query = " ".join(questions)
        return self.get_context(course_id, combined_query, top_k=8)

    # ── Private ────────────────────────────────────────────────────────────────

    def _build_context(self, chunks: list[dict]) -> str:
        """
        Join retrieved chunks into a clean, numbered context string.
        """
        parts = []
        for i, chunk in enumerate(chunks, start=1):
            parts.append(f"[Excerpt {i}]\n{chunk['text']}")
        return "\n\n".join(parts)


# ── Module-level singleton ─────────────────────────────────────────────────────
retriever = Retriever()
