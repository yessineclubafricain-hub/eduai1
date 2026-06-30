"""
rag/embedder.py
Step 3 of the RAG pipeline — convert text chunks into vector embeddings.
Uses sentence-transformers locally. 100% free, no API key needed.
"""

import logging
from sentence_transformers import SentenceTransformer
from app.core.config import settings

logger = logging.getLogger(__name__)


class Embedder:
    """
    Wraps sentence-transformers to produce dense vector embeddings.

    Model: all-MiniLM-L6-v2 (default)
        - 384-dimensional vectors
        - Fast on CPU (no GPU needed)
        - Great multilingual performance (French, Arabic, English)
        - ~90MB download, cached locally after first run

    The model is loaded once at startup and reused for all requests.
    """

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.embedding_model
        logger.info(f"Loading embedding model: {self.model_name} ...")
        self._model = SentenceTransformer(self.model_name)
        self.dimension = self._model.get_sentence_embedding_dimension()
        logger.info(f"Embedding model ready — dimension: {self.dimension}")

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a list of text strings.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of float vectors, one per input text.
        """
        if not texts:
            return []

        logger.debug(f"Embedding {len(texts)} texts ...")
        embeddings = self._model.encode(
            texts,
            batch_size=32,          # process 32 chunks at a time
            show_progress_bar=False,
            normalize_embeddings=True,  # cosine similarity works better
            convert_to_numpy=True,
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """
        Embed a single query string (used at retrieval time).

        Args:
            query: The student's question or the task prompt.

        Returns:
            A single float vector.
        """
        embedding = self._model.encode(
            query,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return embedding.tolist()

    def embed_chunks(self, chunks: list[dict]) -> list[dict]:
        """
        Add embeddings directly to chunk dicts (from chunker output).

        Args:
            chunks: Output of TextChunker.split() —
                    [{ "text": str, "metadata": dict }]

        Returns:
            Same list with "embedding" key added to each chunk.
        """
        texts = [c["text"] for c in chunks]
        vectors = self.embed_texts(texts)

        for chunk, vector in zip(chunks, vectors):
            chunk["embedding"] = vector

        return chunks


# ── Module-level singleton (model loaded once at import) ──────────────────────
embedder = Embedder()
