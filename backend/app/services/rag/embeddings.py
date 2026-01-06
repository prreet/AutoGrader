"""
Embeddings Service
Uses intfloat/e5-large for text embeddings
STRICT: This is the ONLY embedding model allowed
"""

from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List
import logging
import hashlib
import pickle
import os
from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingsService:
    """Service for generating text embeddings using e5-large"""

    def __init__(self):
        self.model_name = settings.embedding_model
        self.cache_dir = settings.cache_dir
        self.cache_path = os.path.join(self.cache_dir, "embeddings_cache.pkl")

        logger.info(f"Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)
        logger.info("Embedding model loaded successfully")

        self.cache = self._load_cache()

    def _load_cache(self) -> dict:
        if os.path.exists(self.cache_path):
            try:
                with open(self.cache_path, "rb") as f:
                    cache = pickle.load(f)
                logger.info(f"Loaded embeddings cache: {len(cache)} entries")
                return cache
            except Exception as e:
                logger.warning(f"Failed to load cache: {str(e)}")
        return {}

    def _save_cache(self):
        try:
            with open(self.cache_path, "wb") as f:
                pickle.dump(self.cache, f)
        except Exception as e:
            logger.error(f"Failed to save cache: {str(e)}")

    def _get_cache_key(self, text: str) -> str:
        return hashlib.md5(text.encode()).hexdigest()

    async def embed_text(self, text: str, use_cache: bool = True) -> np.ndarray:
        """
        Generate embedding for passage text
        """
        prefixed_text = "passage: " + text

        if use_cache:
            cache_key = self._get_cache_key(prefixed_text)
            if cache_key in self.cache:
                return self.cache[cache_key]

        embedding = self.model.encode(
            prefixed_text,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        if use_cache:
            self.cache[cache_key] = embedding
            self._save_cache()

        return embedding

    async def embed_batch(
        self,
        texts: List[str],
        use_cache: bool = True,
        batch_size: int = 32
    ) -> List[np.ndarray]:
        embeddings = []
        texts_to_encode = []
        indices = []

        for i, text in enumerate(texts):
            prefixed = "passage: " + text
            if use_cache:
                key = self._get_cache_key(prefixed)
                if key in self.cache:
                    embeddings.append((i, self.cache[key]))
                    continue

            texts_to_encode.append(prefixed)
            indices.append(i)

        if texts_to_encode:
            new_embeddings = self.model.encode(
                texts_to_encode,
                convert_to_numpy=True,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=len(texts_to_encode) > 50
            )

            if use_cache:
                for text, emb in zip(texts_to_encode, new_embeddings):
                    self.cache[self._get_cache_key(text)] = emb
                self._save_cache()

            for i, emb in zip(indices, new_embeddings):
                embeddings.append((i, emb))

        embeddings.sort(key=lambda x: x[0])
        return [e for _, e in embeddings]

    async def embed_query(self, query: str) -> np.ndarray:
        """
        Generate embedding for query text
        """
        return self.model.encode(
            "query: " + query,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

    def get_embedding_dimension(self) -> int:
        return self.model.get_sentence_embedding_dimension()

    def clear_cache(self):
        self.cache = {}
        if os.path.exists(self.cache_path):
            os.remove(self.cache_path)
        logger.info("Embeddings cache cleared")


embeddings_service = EmbeddingsService()
