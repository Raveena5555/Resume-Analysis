import threading

from app.core.config import settings


class EmbeddingService:
    """Local sentence-transformers model (free). Lazy singleton so startup stays fast."""
    _model = None
    _lock = threading.Lock()

    @classmethod
    def _get(cls):
        if cls._model is None:
            with cls._lock:
                if cls._model is None:
                    from sentence_transformers import SentenceTransformer
                    cls._model = SentenceTransformer(settings.EMBEDDING_MODEL)
        return cls._model

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        vecs = self._get().encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [v.tolist() for v in vecs]

    def embed_one(self, text: str) -> list[float]:
        return self.embed_many([text])[0]
