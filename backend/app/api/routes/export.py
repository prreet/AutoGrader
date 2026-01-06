"""
Export Routes
Handles Excel export of grading results
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import logging
import os

from app.services.export.excel_exporter import excel_exporter
from app.api.routes.grading import grading_jobs

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/export", tags=["Export"])


class ExportRequest(BaseModel):
    job_id: str
    include_details: bool = False


# ==================== Export Endpoints ====================

@router.post("/excel")
async def export_to_excel(request: ExportRequest):
    """
    Export grading results to Excel
    Returns file path for download
    """
    try:
        # Get job results
        if request.job_id not in grading_jobs:
            raise HTTPException(status_code=404, detail="Job not found")
        
        job = grading_jobs[request.job_id]
        
        if job["status"] != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Job not completed (status: {job['status']})"
            )
        
        student_grades = job["student_grades"]
        
        if not student_grades:
            raise HTTPException(
                status_code=400,
                detail="No grading results to export"
            )
        
        # Export to Excel
        logger.info(f"Exporting {len(student_grades)} student grades to Excel")
        
        if request.include_details:
            filepath = excel_exporter.export_with_details(student_grades)
        else:
            filepath = excel_exporter.export_grades(student_grades)
        
        # Get filename
        filename = os.path.basename(filepath)
        
        return {
            "status": "success",
            "message": "Excel file generated",
            "filename": filename,
            "filepath": filepath,
            "download_url": f"/export/download/{filename}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Excel export failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/download/{filename}")
async def download_excel(filename: str):
    """Download exported Excel file"""
    try:
        from app.config import settings
        filepath = os.path.join(settings.export_dir, filename)
        
        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="File not found")
        
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Download failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_exports():
    """List all exported Excel files"""
    try:
        from app.config import settings
        export_dir = settings.export_dir
        
        if not os.path.exists(export_dir):
            return {"files": []}
        
        files = [
            {
                "filename": f,
                "size": os.path.getsize(os.path.join(export_dir, f)),
                "download_url": f"/export/download/{f}"
            }
            for f in os.listdir(export_dir)
            if f.endswith(".xlsx")
        ]
        
        return {"files": files}
    
    except Exception as e:
        logger.error(f"List exports failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/delete/{filename}")
async def delete_export(filename: str):
    """Delete an exported file"""
    try:
        from app.config import settings
        filepath = os.path.join(settings.export_dir, filename)
        
        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="File not found")
        
        os.remove(filepath)
        logger.info(f"Deleted export file: {filename}")
        
        return {
            "status": "success",
            "message": f"File {filename} deleted"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
