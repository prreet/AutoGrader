"""
Grading Models
Defines structures for grading inputs, outputs, and results
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime


class CriterionGrade(BaseModel):
    """Grade for a single rubric criterion"""
    criterion_name: str
    level_awarded: str = Field(..., description="Level awarded (excellent/good/satisfactory/needs_improvement)")
    score: float = Field(..., ge=0, description="Score awarded")
    max_marks: float = Field(..., gt=0, description="Maximum possible marks")
    justification: str = Field(..., description="Grading justification")
    evidence: List[str] = Field(default_factory=list, description="Supporting evidence from context")
    missing_points: List[str] = Field(default_factory=list, description="Points the student missed")
    confidence: float = Field(..., ge=0, le=1, description="Confidence in grading (0-1)")


class StudentGrade(BaseModel):
    """Complete grading result for a student"""
    student_name: str
    roll_no: str
    filename: str
    assignment_type: str
    criterion_grades: List[CriterionGrade]
    total_score: float
    total_max_marks: float
    percentage: float
    overall_confidence: float = Field(..., ge=0, le=1, description="Overall confidence score")
    flagged_for_review: bool = Field(default=False, description="True if confidence < 50%")
    feedback: str = Field(..., description="Overall feedback summary")
    graded_at: datetime = Field(default_factory=datetime.utcnow)
    used_rag: bool = Field(default=True, description="Whether RAG was used for grading")
    
    def to_excel_row(self) -> Dict[str, any]:
        """Convert to Excel row format"""
        row = {
            "StudentName": self.student_name,
            "RollNo": self.roll_no,
            "FileName": self.filename,
            "Score": f"{self.total_score}/{self.total_max_marks}",
            "Percentage": f"{self.percentage:.1f}%",
            "Confidence": f"{self.overall_confidence*100:.1f}%",
            "Flagged": "YES" if self.flagged_for_review else "NO",
            "Feedback": self.feedback
        }
        
        # Add individual criterion scores
        for c_grade in self.criterion_grades:
            col_name = c_grade.criterion_name
            row[col_name] = f"{c_grade.score}/{c_grade.max_marks} ({c_grade.level_awarded})"
        
        return row


class GradingRequest(BaseModel):
    """Request to grade student assignments"""
    rubric: Dict  # Will be parsed as GradingRubric
    assignment_type: str
    use_rag: bool = True
    onedrive_folder_path: str = "/assignments"


class GradingResponse(BaseModel):
    """Response from grading operation"""
    job_id: str
    status: str
    total_students: int
    graded_count: int = 0
    message: str


class RetrievedContext(BaseModel):
    """Retrieved context from RAG"""
    chunk_text: str
    source_file: str
    relevance_score: float
    chunk_id: str