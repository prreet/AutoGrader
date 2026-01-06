"""
Helper Utilities
Common helper functions used across the application
"""

import hashlib
import re
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


def generate_id(text: str) -> str:
    """Generate unique ID from text"""
    return hashlib.md5(text.encode()).hexdigest()[:12]


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage"""
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 200:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:190] + ('.' + ext if ext else '')
    return filename


def extract_student_metadata(filename: str) -> Dict[str, str]:
    """
    Extract student metadata from filename
    Expected format: studentName_rollno.ext
    
    Examples:
        - RahulSharma_21CS045.pdf -> {name: RahulSharma, roll: 21CS045}
        - AnanyaPatel_19IT102.docx -> {name: AnanyaPatel, roll: 19IT102}
    """
    try:
        # Remove extension
        name_part = filename.rsplit(".", 1)[0]
        extension = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
        
        # Split by underscore
        parts = name_part.split("_")
        
        if len(parts) < 2:
            raise ValueError("Filename must follow format: studentName_rollno.ext")
        
        student_name = parts[0]
        roll_no = parts[1]
        
        return {
            "student_name": student_name,
            "roll_no": roll_no,
            "filename": filename,
            "file_type": extension
        }
    
    except Exception as e:
        logger.error(f"Error parsing filename '{filename}': {str(e)}")
        raise ValueError(f"Invalid filename format: {filename}")


def validate_score(score: float, max_marks: float) -> float:
    """Validate and cap score within bounds"""
    return max(0, min(score, max_marks))


def format_percentage(score: float, max_marks: float) -> str:
    """Format score as percentage string"""
    if max_marks == 0:
        return "0.00%"
    percentage = (score / max_marks) * 100
    return f"{percentage:.2f}%"


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def clean_text(text: str) -> str:
    """Clean extracted text"""
    # Remove excessive whitespace
    text = ' '.join(text.split())
    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    return text.strip()


def parse_rubric_criteria(rubric_dict: Dict[str, Any]) -> list:
    """Parse rubric dictionary into structured criteria list"""
    criteria = []
    for key, value in rubric_dict.items():
        if isinstance(value, dict) and 'description' in value and 'max_marks' in value:
            criteria.append({
                'name': key,
                'description': value['description'],
                'max_marks': value['max_marks']
            })
    return criteria


def is_valid_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def batch_items(items: list, batch_size: int) -> list:
    """Split list into batches"""
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safe division with default on zero denominator"""
    return numerator / denominator if denominator != 0 else default
