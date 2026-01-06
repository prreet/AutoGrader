"""
Grading Routes
Main endpoints for grading student assignments
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional, Dict
import logging
import asyncio
from datetime import datetime

from app.models.grading import StudentGrade, GradingResponse
from app.services.auth.azure_msal import azure_client
from app.services.file_processing.file_parser import file_parser
from app.services.rag.retriever import rag_retriever
from app.services.grading.groq_grader import groq_grader
from app.services.grading.aggregator import grade_aggregator
from app.utils.helpers import generate_id

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/grading", tags=["Grading"])


# In-memory job storage (use database in production)
grading_jobs = {}


class GradingJobRequest(BaseModel):
    rubric: Dict
    assignment_type: str
    use_rag: bool = True
    onedrive_folder_path: str = "/assignments"


class GradingJobStatus(BaseModel):
    job_id: str
    status: str  # pending, processing, completed, error
    total_students: int
    graded_count: int
    flagged_count: int = 0
    progress_percentage: float
    message: str
    error: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


# ==================== Grading Job Management ====================

@router.post("/start", response_model=GradingResponse)
async def start_grading(
    request: GradingJobRequest,
    background_tasks: BackgroundTasks
):
    """
    Start a grading job
    Processes student assignments from OneDrive in the background
    """
    try:
        # Validate assignment type
        if request.assignment_type not in ["scenario", "case_study"]:
            raise ValueError(f"Invalid assignment type: {request.assignment_type}")
        
        # Generate job ID
        job_id = generate_id(f"{request.assignment_type}_{datetime.utcnow()}")
        
        # Initialize job status
        grading_jobs[job_id] = {
            "job_id": job_id,
            "status": "pending",
            "total_students": 0,
            "graded_count": 0,
            "flagged_count": 0,
            "progress_percentage": 0.0,
            "message": "Job initiated",
            "started_at": datetime.utcnow(),
            "completed_at": None,
            "student_grades": [],
            "assignment_type": request.assignment_type,
            "used_rag": request.use_rag
        }
        
        # Start background processing
        background_tasks.add_task(
            process_grading_job,
            job_id=job_id,
            rubric_dict=request.rubric,
            assignment_type=request.assignment_type,
            use_rag=request.use_rag,
            onedrive_folder_path=request.onedrive_folder_path
        )
        
        return GradingResponse(
            job_id=job_id,
            status="pending",
            total_students=0,
            graded_count=0,
            message=f"Grading job started for {request.assignment_type} assignments. "
                    f"RAG: {'enabled' if request.use_rag else 'disabled'}. "
                    f"Check status at /grading/status/{job_id}"
        )
    
    except Exception as e:
        logger.error(f"Failed to start grading job: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{job_id}", response_model=GradingJobStatus)
async def get_grading_status(job_id: str):
    """Get status of a grading job"""
    if job_id not in grading_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = grading_jobs[job_id]
    
    return GradingJobStatus(
        job_id=job["job_id"],
        status=job["status"],
        total_students=job["total_students"],
        graded_count=job["graded_count"],
        flagged_count=job.get("flagged_count", 0),
        progress_percentage=job["progress_percentage"],
        message=job["message"],
        error=job.get("error"),
        started_at=job["started_at"],
        completed_at=job.get("completed_at")
    )


@router.get("/results/{job_id}")
async def get_grading_results(job_id: str) -> List[StudentGrade]:
    """Get completed grading results"""
    if job_id not in grading_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = grading_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job status is '{job['status']}', not completed"
        )
    
    return job["student_grades"]


# ==================== Background Processing ====================

async def process_grading_job(
    job_id: str,
    rubric_dict: Dict,
    assignment_type: str,
    use_rag: bool,
    onedrive_folder_path: str
):
    """Background task to process grading job"""
    try:
        # Update status
        grading_jobs[job_id]["status"] = "processing"
        grading_jobs[job_id]["message"] = "Fetching student assignments..."
        
        # Parse rubric
        from app.models.rubric import GradingRubric
        rubric = GradingRubric(**rubric_dict)
        
        # Step 1: Fetch assignments from OneDrive
        logger.info(f"Job {job_id}: Fetching assignments from OneDrive")
        assignments = await azure_client.get_student_assignments(onedrive_folder_path)
        
        grading_jobs[job_id]["total_students"] = len(assignments)
        grading_jobs[job_id]["message"] = f"Found {len(assignments)} assignments. Parsing files..."
        
        # Step 2: Parse files
        logger.info(f"Job {job_id}: Parsing {len(assignments)} files")
        parsed_assignments = await file_parser.parse_batch([
            {
                "content": a["content"],
                "filename": a["metadata"]["filename"],
                "file_type": a["metadata"]["file_type"]
            }
            for a in assignments
        ])
        
        grading_jobs[job_id]["message"] = "Files parsed. Starting grading..."
        
        # Step 3: Grade each student
        student_grades = []
        
        for idx, (assignment, parsed) in enumerate(zip(assignments, parsed_assignments)):
            try:
                logger.info(
                    f"Job {job_id}: Grading student {idx+1}/{len(assignments)} - "
                    f"{assignment['metadata']['student_name']}"
                )
                
                # Get student's answer (use parsed text)
                student_answer = parsed["extracted_text"]
                
                # Retrieve context ONCE using only the question (if RAG enabled)
                context = []
                if use_rag:
                    context = await rag_retriever.retrieve_for_grading(
                        question_text=rubric.question_text
                    )
                    logger.info(f"Retrieved {len(context)} context chunks for grading")
                
                # Prepare rubric criteria for grading
                rubric_criteria_data = []
                for criterion in rubric.rubric:
                    rubric_criteria_data.append({
                        "name": criterion.criteria,
                        "levels": {
                            "excellent": {
                                "points": criterion.excellent.points,
                                "description": criterion.excellent.description
                            },
                            "good": {
                                "points": criterion.good.points,
                                "description": criterion.good.description
                            },
                            "satisfactory": {
                                "points": criterion.satisfactory.points,
                                "description": criterion.satisfactory.description
                            },
                            "needs_improvement": {
                                "points": criterion.needs_improvement.points,
                                "description": criterion.needs_improvement.description
                            }
                        }
                    })
                
                # Grade ALL criteria at once in a single API call
                criterion_grades = await groq_grader.grade_all_criteria(
                    assignment_type=assignment_type,
                    question_text=rubric.question_text,
                    student_answer=student_answer,
                    rubric_criteria=rubric_criteria_data,
                    context=context
                )
                
                # Aggregate student grade
                student_grade = grade_aggregator.aggregate_student(
                    student_name=assignment["metadata"]["student_name"],
                    roll_no=assignment["metadata"]["roll_no"],
                    filename=assignment["metadata"]["filename"],
                    assignment_type=assignment_type,
                    criterion_grades=criterion_grades,
                    total_max_marks=rubric.total_marks,
                    used_rag=use_rag
                )
                
                student_grades.append(student_grade)
                
                # Update progress
                grading_jobs[job_id]["graded_count"] = idx + 1
                grading_jobs[job_id]["progress_percentage"] = (
                    (idx + 1) / len(assignments) * 100
                )
                grading_jobs[job_id]["message"] = (
                    f"Graded {idx + 1}/{len(assignments)} students"
                )
            
            except Exception as e:
                logger.error(
                    f"Job {job_id}: Failed to grade "
                    f"{assignment['metadata']['student_name']}: {str(e)}"
                )
                continue
        
        # Count flagged assignments
        flagged_count = sum(1 for sg in student_grades if sg.flagged_for_review)
        
        # Mark job as completed
        grading_jobs[job_id]["status"] = "completed"
        grading_jobs[job_id]["completed_at"] = datetime.utcnow()
        grading_jobs[job_id]["student_grades"] = student_grades
        grading_jobs[job_id]["flagged_count"] = flagged_count
        grading_jobs[job_id]["message"] = (
            f"Grading completed: {len(student_grades)}/{len(assignments)} students graded. "
            f"{flagged_count} flagged for manual review."
        )
        
        logger.info(f"Job {job_id}: Completed successfully. {flagged_count} flagged for review.")
    
    except Exception as e:
        logger.error(f"Job {job_id}: Fatal error: {str(e)}")
        grading_jobs[job_id]["status"] = "error"
        grading_jobs[job_id]["error"] = str(e)
        grading_jobs[job_id]["message"] = f"Error: {str(e)}"
        grading_jobs[job_id]["completed_at"] = datetime.utcnow()