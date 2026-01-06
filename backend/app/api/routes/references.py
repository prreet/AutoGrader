"""
Reference Material Routes
Manages teacher reference materials from Google Drive
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel
from typing import List
import logging

from app.services.auth.google_drive import google_drive_client
from app.services.file_processing.file_parser import file_parser
from app.services.rag.retriever import rag_retriever
from app.services.rag.vector_store import vector_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/references", tags=["References"])


# ==================== Models ====================

class ReferenceFile(BaseModel):
    id: str
    name: str
    file_type: str
    size: int


class IngestionStatus(BaseModel):
    status: str
    message: str
    files_processed: int
    chunks_created: int


class VectorStoreStats(BaseModel):
    total_vectors: int
    dimension: int
    metadata_entries: int


class IngestRequest(BaseModel):
    folder_id: str


# ==================== Reference Management ====================

@router.get("/list", response_model=List[ReferenceFile])
async def list_reference_files(
    folder_id: str = Query(..., description="Google Drive folder ID")
):
    """List all reference files in Google Drive"""
    try:
        if not folder_id:
            raise HTTPException(
                status_code=400,
                detail="folder_id is required. Please provide the Google Drive folder ID."
            )

        files = await google_drive_client.list_files_in_folder(folder_id)

        return [
            ReferenceFile(
                id=f["id"],
                name=f["name"],
                file_type=f.get("mimeType", "").split(".")[-1],
                size=f.get("size", 0)
            )
            for f in files
        ]

    except Exception as e:
        logger.error(f"Failed to list reference files: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest", response_model=IngestionStatus)
async def ingest_references(
    request: IngestRequest,
    background_tasks: BackgroundTasks
):
    """
    Ingest reference materials into vector store
    Downloads from Google Drive, parses, embeds, and stores
    """
    try:
        folder_id = request.folder_id

        if not folder_id:
            raise HTTPException(status_code=400, detail="folder_id is required")

        logger.info(f"Fetching reference materials from Google Drive folder: {folder_id}")
        materials = await google_drive_client.get_reference_materials(folder_id)

        if not materials:
            return IngestionStatus(
                status="success",
                message="No reference materials found in the specified folder",
                files_processed=0,
                chunks_created=0
            )

        logger.info(f"Downloaded {len(materials)} reference files")

        parsed_materials = await file_parser.parse_batch([
            {
                "content": m["content"],
                "filename": m["name"],
                "file_type": m["file_type"]
            }
            for m in materials
        ])

        documents = [
            {
                "text": parsed["extracted_text"],
                "source_file": parsed["filename"]
            }
            for parsed in parsed_materials
            if parsed["parse_status"] == "success"
        ]

        logger.info(f"Successfully parsed {len(documents)} files")

        await rag_retriever.ingest_documents(documents, use_cache=True)

        stats = vector_store.get_stats()

        return IngestionStatus(
            status="success",
            message="Reference materials ingested successfully",
            files_processed=len(documents),
            chunks_created=stats["total_vectors"]
        )

    except Exception as e:
        logger.error(f"Failed to ingest references: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=VectorStoreStats)
async def get_vector_store_stats():
    """Get vector store statistics"""
    try:
        stats = vector_store.get_stats()
        return VectorStoreStats(**stats)

    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/clear")
async def clear_vector_store():
    """Clear all reference materials from vector store"""
    try:
        vector_store.clear()
        logger.info("Vector store cleared")

        return {
            "status": "success",
            "message": "Vector store cleared successfully"
        }

    except Exception as e:
        logger.error(f"Failed to clear vector store: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test-retrieval")
async def test_retrieval(query: str):
    """Test RAG retrieval with a sample query"""
    try:
        results = await rag_retriever.retrieve(query, top_k=3)

        return {
            "query": query,
            "results_count": len(results),
            "results": [
                {
                    "text": r["text"][:200] + "...",
                    "source_file": r["source_file"],
                    "similarity": r.get("similarity", 0)
                }
                for r in results
            ]
        }

    except Exception as e:
        logger.error(f"Test retrieval failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
