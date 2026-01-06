"""
RAG Retriever
Chunks documents, embeds, and retrieves relevant context
"""

from typing import List, Dict
import logging
import re
from app.config import settings
from app.services.rag.embeddings import embeddings_service
from app.services.rag.vector_store import vector_store

logger = logging.getLogger(__name__)


class RAGRetriever:
    """Retrieval system for RAG pipeline"""

    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        self.top_k = settings.top_k_retrieval

    def chunk_text(self, text: str, source_file: str) -> List[Dict]:
        paragraphs = text.split("\n\n")
        chunks = []
        current = []
        length = 0
        cid = 0

        for p in paragraphs:
            p = p.strip()
            if not p:
                continue

            if length + len(p) > self.chunk_size:
                if current:
                    chunks.append({
                        "text": "\n\n".join(current),
                        "source_file": source_file,
                        "chunk_id": f"{source_file}_{cid}",
                        "chunk_index": cid
                    })
                    cid += 1

                current = [p]
                length = len(p)
            else:
                current.append(p)
                length += len(p)

        if current:
            chunks.append({
                "text": "\n\n".join(current),
                "source_file": source_file,
                "chunk_id": f"{source_file}_{cid}",
                "chunk_index": cid
            })

        return chunks

    async def ingest_documents(self, documents: List[Dict], use_cache: bool = True):
        all_chunks = []

        for doc in documents:
            all_chunks.extend(
                self.chunk_text(doc["text"], doc["source_file"])
            )

        texts = [c["text"] for c in all_chunks]
        embeddings = await embeddings_service.embed_batch(texts, use_cache=use_cache)

        import numpy as np
        vector_store.add_vectors(np.array(embeddings), all_chunks)
        vector_store.save()

    async def retrieve(self, query: str, top_k: int = None) -> List[Dict]:
        if top_k is None:
            top_k = self.top_k

        query_emb = await embeddings_service.embed_query(query)
        results = vector_store.search(query_emb, top_k)

        # ---- Confidence gate (scenario-safe) ----
        if not results or results[0]["similarity"] < 0.35:
            return []

        return results

    async def retrieve_for_grading(self, question_text: str) -> List[str]:
        results = await self.retrieve(question_text, self.top_k)

        # ---- Token-safe context packing ----
        max_chars = 2200
        packed = []
        total = 0

        for r in results:
            if total + len(r["text"]) > max_chars:
                break
            packed.append(r["text"])
            total += len(r["text"])

        return packed

    def get_stats(self) -> Dict:
        return {
            **vector_store.get_stats(),
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "top_k": self.top_k,
        }


rag_retriever = RAGRetriever()
