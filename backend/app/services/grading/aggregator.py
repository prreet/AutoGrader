"""
Score Aggregation Module
Combines criterion grades into final student grades with confidence scoring
"""

from typing import List
import logging
from app.models.grading import CriterionGrade, StudentGrade

logger = logging.getLogger(__name__)


class GradeAggregator:
    """Aggregates criterion grades into final grades"""
    
    @staticmethod
    def aggregate_student(
        student_name: str,
        roll_no: str,
        filename: str,
        assignment_type: str,
        criterion_grades: List[CriterionGrade],
        total_max_marks: float,
        used_rag: bool
    ) -> StudentGrade:
        """
        Aggregate all criterion grades for a student
        
        Returns:
            StudentGrade object with confidence and flagging
        """
        # Calculate totals
        total_score = sum(cg.score for cg in criterion_grades)
        percentage = (total_score / total_max_marks * 100) if total_max_marks > 0 else 0
        
        # Calculate overall confidence (weighted average by max marks)
        if criterion_grades:
            weighted_confidence = sum(
                cg.confidence * cg.max_marks 
                for cg in criterion_grades
            )
            overall_confidence = weighted_confidence / total_max_marks
        else:
            overall_confidence = 0.0
        
        # Flag for manual review if confidence < 50%
        flagged_for_review = overall_confidence < 0.5
        
        # Generate feedback
        feedback = GradeAggregator._generate_feedback(
            criterion_grades=criterion_grades,
            percentage=percentage,
            overall_confidence=overall_confidence,
            flagged=flagged_for_review
        )
        
        student_grade = StudentGrade(
            student_name=student_name,
            roll_no=roll_no,
            filename=filename,
            assignment_type=assignment_type,
            criterion_grades=criterion_grades,
            total_score=round(total_score, 2),
            total_max_marks=total_max_marks,
            percentage=round(percentage, 2),
            overall_confidence=round(overall_confidence, 3),
            flagged_for_review=flagged_for_review,
            feedback=feedback,
            used_rag=used_rag
        )
        
        log_msg = (
            f"Aggregated grades for {student_name} ({roll_no}): "
            f"{student_grade.total_score}/{total_max_marks} ({percentage:.1f}%) "
            f"- Confidence: {overall_confidence*100:.1f}%"
        )
        if flagged_for_review:
            log_msg += " [FLAGGED FOR REVIEW]"
        logger.info(log_msg)
        
        return student_grade
    
    @staticmethod
    def _generate_feedback(
        criterion_grades: List[CriterionGrade],
        percentage: float,
        overall_confidence: float,
        flagged: bool
    ) -> str:
        """
        Generate concise examiner-style feedback
        
        Args:
            criterion_grades: List of CriterionGrade objects
            percentage: Overall percentage
            overall_confidence: Confidence score (0-1)
            flagged: Whether flagged for manual review
        
        Returns:
            Feedback string
        """
        # Overall assessment based on percentage
        if percentage >= 90:
            overall = "Excellent work"
        elif percentage >= 75:
            overall = "Good performance"
        elif percentage >= 60:
            overall = "Satisfactory"
        elif percentage >= 50:
            overall = "Needs improvement"
        else:
            overall = "Significant gaps in understanding"
        
        # Identify strengths and weaknesses
        strengths = []
        weaknesses = []
        
        for cg in criterion_grades:
            if cg.level_awarded == "excellent":
                strengths.append(cg.criterion_name)
            elif cg.level_awarded in ["needs_improvement", "satisfactory"]:
                weaknesses.append(cg.criterion_name)
        
        # Build feedback
        feedback_parts = [overall + "."]
        
        if strengths:
            unique_strengths = list(set(strengths))[:2]  # Max 2
            feedback_parts.append(
                f"Strong in: {', '.join(unique_strengths)}."
            )
        
        if weaknesses:
            unique_weaknesses = list(set(weaknesses))[:2]  # Max 2
            feedback_parts.append(
                f"Needs work on: {', '.join(unique_weaknesses)}."
            )
        
        # Add confidence warning if flagged
        if flagged:
            feedback_parts.append(
                f"⚠️ Low grading confidence ({overall_confidence*100:.0f}%) - Recommended for manual review."
            )
        
        return " ".join(feedback_parts)
    
    @staticmethod
    def batch_aggregate(
        students_data: List[dict]
    ) -> List[StudentGrade]:
        """
        Aggregate grades for multiple students
        
        Args:
            students_data: List of dicts with student info and criterion_grades
        
        Returns:
            List of StudentGrade objects
        """
        student_grades = []
        
        for student_data in students_data:
            try:
                grade = GradeAggregator.aggregate_student(
                    student_name=student_data['student_name'],
                    roll_no=student_data['roll_no'],
                    filename=student_data['filename'],
                    assignment_type=student_data['assignment_type'],
                    criterion_grades=student_data['criterion_grades'],
                    total_max_marks=student_data['total_max_marks'],
                    used_rag=student_data.get('used_rag', True)
                )
                student_grades.append(grade)
            
            except Exception as e:
                logger.error(
                    f"Failed to aggregate grades for "
                    f"{student_data.get('student_name', 'Unknown')}: {str(e)}"
                )
                continue
        
        return student_grades


# Global instance
grade_aggregator = GradeAggregator()