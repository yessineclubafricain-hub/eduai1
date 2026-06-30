"""
rag/vectorstore.py
Step 4 of the RAG pipeline — persist and query chunk embeddings.
Uses ChromaDB running locally. 100% free, no server needed.
"""

import logging
import chromadb
from chromadb import Settings as ChromaSettings
from app.core.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Manages ChromaDB collections — one collection per course.

    Collection naming: "course_{course_id}"
    Each document stored = one text chunk with its embedding + metadata.

    ChromaDB persists data to disk at CHROMA_PERSIST_DIR so vectors
    survive server restarts without re-processing.
    """

    def __init__(self):
        logger.info(f"Initialising ChromaDB at: {settings.chroma_persist_dir}")
        self._client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        logger.info("ChromaDB ready.")

    # ── Write ──────────────────────────────────────────────────────────────────

    def add_chunks(self, course_id: str, chunks: list[dict]) -> int:
        """
        Store embedded chunks into a course-specific collection.

        Args:
            course_id: UUID of the course (used as collection name).
            chunks:    List of dicts with keys: text, embedding, metadata
                       (output of Embedder.embed_chunks()).

        Returns:
            Number of chunks stored.
        """
        collection = self._get_or_create_collection(course_id)

        ids         = [f"{course_id}_chunk_{c['metadata']['chunk_index']}" for c in chunks]
        documents   = [c["text"]      for c in chunks]
        embeddings  = [c["embedding"] for c in chunks]
        metadatas   = [c["metadata"]  for c in chunks]

        collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        logger.info(f"Stored {len(chunks)} chunks for course {course_id}")
        return len(chunks)

    # ── Read ───────────────────────────────────────────────────────────────────

    def query(
        self,
        course_id: str,
        query_embedding: list[float],
        top_k: int | None = None,
    ) -> list[dict]:
        """
        Retrieve the top-K most similar chunks for a query embedding.

        Args:
            course_id:       UUID of the course to search in.
            query_embedding: Embedding of the question/task.
            top_k:           Number of chunks to return (default from settings).

        Returns:
            List of dicts: [{ "text": str, "metadata": dict, "distance": float }]
        """
        k = top_k or settings.retriever_top_k

        try:
            collection = self._client.get_collection(self._collection_name(course_id))
        except Exception:
            logger.warning(f"Collection for course {course_id} not found.")
            return []

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        chunks = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            chunks.append({"text": doc, "metadata": meta, "distance": dist})

        logger.debug(f"Retrieved {len(chunks)} chunks for course {course_id}")
        return chunks

    def query_by_text(
        self,
        course_id: str,
        query_embedding: list[float],
        top_k: int | None = None,
    ) -> str:
        """
        Shortcut: query and return chunks joined as a single context string.
        Ready to inject into a prompt.
        """
        chunks = self.query(course_id, query_embedding, top_k)
        return "\n\n---\n\n".join(c["text"] for c in chunks)

    # ── Delete ─────────────────────────────────────────────────────────────────

    def delete_course(self, course_id: str) -> None:
        """
        Delete all vectors for a course (called when a course is deleted).
        """
        name = self._collection_name(course_id)
        try:
            self._client.delete_collection(name)
            logger.info(f"Deleted ChromaDB collection: {name}")
        except Exception:
            logger.warning(f"Collection {name} not found — nothing to delete.")

    def course_exists(self, course_id: str) -> bool:
        """Check whether a course has already been indexed."""
        try:
            col = self._client.get_collection(self._collection_name(course_id))
            return col.count() > 0
        except Exception:
            return False

    def get_chunk_count(self, course_id: str) -> int:
        """Return the number of chunks stored for a course."""
        try:
            col = self._client.get_collection(self._collection_name(course_id))
            return col.count()
        except Exception:
            return 0

    # ── Private ────────────────────────────────────────────────────────────────

    def _collection_name(self, course_id: str) -> str:
        # ChromaDB collection names must be alphanumeric + underscores
        return f"course_{course_id.replace('-', '_')}"

    def _get_or_create_collection(self, course_id: str):
        name = self._collection_name(course_id)
        return self._client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},  # cosine similarity
        )


# ── Module-level singleton ─────────────────────────────────────────────────────
vector_store = VectorStore()
