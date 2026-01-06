"""
Excel Export Module
Generates Excel files with grading results
STRICT COLUMNS: StudentName, RollNo, FileName, Score, Feedback, [rubric columns]
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from typing import List
import os
from datetime import datetime
import logging
from app.config import settings
from app.models.grading import StudentGrade

logger = logging.getLogger(__name__)


class ExcelExporter:
    """Export grading results to Excel"""
    
    def __init__(self):
        self.export_dir = settings.export_dir
    
    def export_grades(
        self,
        student_grades: List[StudentGrade],
        rubric_title: str = "Grading Results"
    ) -> str:
        """
        Export student grades to Excel file
        
        Args:
            student_grades: List of StudentGrade objects
            rubric_title: Title for the sheet
        
        Returns:
            Path to exported Excel file
        """
        if not student_grades:
            raise ValueError("No grades to export")
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Grading Results"
        
        # Collect all unique criterion names
        all_criteria = set()
        for grade in student_grades:
            for cg in grade.criterion_grades:
                all_criteria.add(cg.criterion_name)
        
        criterion_names = sorted(list(all_criteria))
        
        # Define headers
        headers = [
            "StudentName",
            "RollNo",
            "FileName",
            "Score",
            "Percentage",
            "Confidence",
            "Flagged",
            "Feedback"
        ] + criterion_names
        
        # Write headers with styling
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_alignment = Alignment(horizontal="center", vertical="center")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
            cell.border = border
        
        # Write data rows
        for row_idx, grade in enumerate(student_grades, 2):
            # Convert grade to row dict
            row_data = grade.to_excel_row()
            
            # Write base columns
            ws.cell(row=row_idx, column=1).value = row_data["StudentName"]
            ws.cell(row=row_idx, column=2).value = row_data["RollNo"]
            ws.cell(row=row_idx, column=3).value = row_data["FileName"]
            ws.cell(row=row_idx, column=4).value = row_data["Score"]
            ws.cell(row=row_idx, column=5).value = row_data["Percentage"]
            ws.cell(row=row_idx, column=6).value = row_data["Confidence"]
            ws.cell(row=row_idx, column=7).value = row_data["Flagged"]
            ws.cell(row=row_idx, column=8).value = row_data["Feedback"]
            
            # Write criterion scores
            for col_idx, criterion_name in enumerate(criterion_names, 9):
                score = row_data.get(criterion_name, "N/A")
                ws.cell(row=row_idx, column=col_idx).value = score
            
            # Highlight flagged rows
            if grade.flagged_for_review:
                flagged_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
                for col_idx in range(1, len(headers) + 1):
                    ws.cell(row=row_idx, column=col_idx).fill = flagged_fill
            
            # Apply borders
            for col_idx in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=col_idx).border = border
        
        # Auto-adjust column widths
        for col_idx, header in enumerate(headers, 1):
            if header == "Feedback":
                ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = 50
            elif header in ["StudentName", "FileName"]:
                ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = 20
            else:
                ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = 15
        
        # Add summary row
        summary_row = len(student_grades) + 3
        ws.cell(row=summary_row, column=1).value = "Summary"
        ws.cell(row=summary_row, column=1).font = Font(bold=True)
        
        ws.cell(row=summary_row + 1, column=1).value = "Total Students:"
        ws.cell(row=summary_row + 1, column=2).value = len(student_grades)
        
        avg_percentage = sum(g.percentage for g in student_grades) / len(student_grades)
        ws.cell(row=summary_row + 2, column=1).value = "Average Score:"
        ws.cell(row=summary_row + 2, column=2).value = f"{avg_percentage:.2f}%"
        
        avg_confidence = sum(g.overall_confidence for g in student_grades) / len(student_grades)
        ws.cell(row=summary_row + 3, column=1).value = "Average Confidence:"
        ws.cell(row=summary_row + 3, column=2).value = f"{avg_confidence*100:.2f}%"
        
        flagged_count = sum(1 for g in student_grades if g.flagged_for_review)
        ws.cell(row=summary_row + 4, column=1).value = "Flagged for Review:"
        ws.cell(row=summary_row + 4, column=2).value = flagged_count
        ws.cell(row=summary_row + 4, column=2).font = Font(bold=True, color="FF9800" if flagged_count > 0 else "000000")
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"grading_results_{timestamp}.xlsx"
        filepath = os.path.join(self.export_dir, filename)
        
        # Save workbook
        wb.save(filepath)
        
        logger.info(f"Exported grades to: {filepath}")
        return filepath
    
    def export_with_details(
        self,
        student_grades: List[StudentGrade],
        include_justifications: bool = True
    ) -> str:
        """
        Export grades with detailed justifications
        
        Args:
            student_grades: List of StudentGrade objects
            include_justifications: Include criterion justifications
        
        Returns:
            Path to exported Excel file
        """
        if not student_grades:
            raise ValueError("No grades to export")
        
        wb = Workbook()
        
        # Summary sheet
        ws_summary = wb.active
        ws_summary.title = "Summary"
        
        # Write summary (same as basic export)
        # ... (reuse logic from export_grades)
        
        # Detailed sheets per student (if requested)
        if include_justifications:
            for grade in student_grades[:10]:  # Limit to first 10 for performance
                ws_detail = wb.create_sheet(title=f"{grade.roll_no[:20]}")
                
                row = 1
                ws_detail.cell(row=row, column=1).value = "Student:"
                ws_detail.cell(row=row, column=2).value = grade.student_name
                ws_detail.cell(row=row, column=2).font = Font(bold=True)
                
                row += 1
                ws_detail.cell(row=row, column=1).value = "Roll No:"
                ws_detail.cell(row=row, column=2).value = grade.roll_no
                
                row += 2
                
                for qg in grade.question_grades:
                    ws_detail.cell(row=row, column=1).value = f"Question {qg.question_id}"
                    ws_detail.cell(row=row, column=1).font = Font(bold=True, size=12)
                    row += 1
                    
                    for cg in qg.criterion_grades:
                        ws_detail.cell(row=row, column=1).value = cg.criterion_name
                        ws_detail.cell(row=row, column=2).value = f"{cg.score}/{cg.max_marks}"
                        row += 1
                        
                        ws_detail.cell(row=row, column=1).value = "Justification:"
                        ws_detail.cell(row=row, column=2).value = cg.justification
                        ws_detail.cell(row=row, column=2).alignment = Alignment(wrap_text=True)
                        row += 1
                        
                        row += 1
        
        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"grading_results_detailed_{timestamp}.xlsx"
        filepath = os.path.join(self.export_dir, filename)
        
        wb.save(filepath)
        
        logger.info(f"Exported detailed grades to: {filepath}")
        return filepath


# Global instance
excel_exporter = ExcelExporter()