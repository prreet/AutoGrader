"""
Rubric and Question Models
Defines the structure for grading rubrics and questions
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal


class RubricLevel(BaseModel):
    """Performance level for a criterion"""
    points: float = Field(..., description="Points for this level")
    description: str = Field(..., description="Description of this level")


class RubricCriterion(BaseModel):
    """Individual rubric criterion with performance levels"""
    criteria: str = Field(..., description="Criterion name")
    excellent: RubricLevel
    good: RubricLevel
    satisfactory: RubricLevel
    needs_improvement: RubricLevel


class AssignmentType(str):
    """Assignment type enum"""
    SCENARIO = "scenario"
    CASE_STUDY = "case_study"


class GradingRubric(BaseModel):
    """Complete grading rubric"""
    rubric_id: str = Field(..., description="Unique rubric identifier")
    title: str = Field(..., description="Rubric title")
    question_text: str = Field(..., description="The question/prompt given to students")
    assignment_type: Literal["scenario", "case_study"] = Field(..., description="Type of assignment")
    use_rag: bool = Field(default=True, description="Whether to use RAG for context retrieval")
    total_marks: float = Field(default=20, description="Total marks for assignment")
    rubric: List[RubricCriterion] = Field(..., description="List of grading criteria")
    
    def get_max_points(self) -> float:
        """Calculate maximum possible points"""
        return sum(c.excellent.points for c in self.rubric)


class StudentMetadata(BaseModel):
    """Student metadata extracted from filename"""
    student_name: str = Field(..., description="Student name")
    roll_no: str = Field(..., description="Roll number")
    filename: str = Field(..., description="Original filename")
    file_type: str = Field(..., description="File extension (pdf, docx, pptx)")