"""
Vector Store using FAISS
Local, free-tier safe vector storage and retrieval
"""

import faiss
import numpy as np
import pickle
import os
from typing import List, Dict
import logging
from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """FAISS-based vector store for RAG"""

    def __init__(self):
        self.store_path = settings.vector_store_path
        self.index_file = os.path.join(self.store_path, "faiss.index")
        self.metadata_file = os.path.join(self.store_path, "metadata.pkl")

        self.index = None
        self.metadata: List[Dict] = []
        self.dimension = 1024  # e5-large dimension

        self._load_or_create_index()

    def _load_or_create_index(self):
        if os.path.exists(self.index_file) and os.path.exists(self.metadata_file):
            try:
                self.index = faiss.read_index(self.index_file)
                with open(self.metadata_file, "rb") as f:
                    self.metadata = pickle.load(f)

                logger.info(
                    f"Loaded vector store: {self.index.ntotal} vectors"
                )
                return
            except Exception as e:
                logger.warning(f"Failed to load index: {str(e)}")

        self.index = faiss.IndexFlatL2(self.dimension)
        self.metadata = []
        logger.info("Created new FAISS index")

    def add_vectors(self, vectors: np.ndarray, metadata: List[Dict]):
        if len(vectors) != len(metadata):
            raise ValueError("Vectors and metadata length mismatch")

        vectors = np.asarray(vectors, dtype="float32")
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)

        self.index.add(vectors)
        self.metadata.extend(metadata)

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict]:
        if self.index.ntotal == 0:
            return []

        query_vector = np.asarray(query_vector, dtype="float32")
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)

        top_k = min(top_k, self.index.ntotal)
        distances, indices = self.index.search(query_vector, top_k)

        results = []
        for d, i in zip(distances[0], indices[0]):
            if i < len(self.metadata):
                r = self.metadata[i].copy()
                r["distance"] = float(d)
                r["similarity"] = 1.0 / (1.0 + float(d))
                results.append(r)

        return results

    def save(self):
        faiss.write_index(self.index, self.index_file)
        with open(self.metadata_file, "wb") as f:
            pickle.dump(self.metadata, f)

    def clear(self):
        self.index = faiss.IndexFlatL2(self.dimension)
        self.metadata = []

    def get_stats(self) -> Dict:
        return {
            "total_vectors": self.index.ntotal,
            "dimension": self.dimension,
            "metadata_entries": len(self.metadata),
        }


vector_store = VectorStore()
