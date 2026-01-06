"""
Groq LLM Grading Service
Grades student answers using Groq API with strict rate limiting
STRICT: Groq API only, temperature ≤ 0.2, structured JSON output
"""

from groq import AsyncGroq
import json
import asyncio
from typing import List, Dict
from datetime import datetime, timedelta
import logging
from tenacity import retry, stop_after_attempt, wait_exponential
from app.config import settings
from app.models.grading import CriterionGrade

logger = logging.getLogger(__name__)


class GroqGrader:
    """LLM-based grader using Groq API"""
    
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.groq_api_key)
        self.model = settings.grading_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        
        # Rate limiting
        self.rpm_limit = settings.groq_rpm_limit
        self.rpd_limit = settings.groq_rpd_limit
        
        # Track requests for rate limiting
        self.request_times: List[datetime] = []
        self.daily_requests = 0
        self.daily_reset = datetime.now() + timedelta(days=1)
    
    async def _check_rate_limits(self):
        """Check and enforce rate limits"""
        now = datetime.now()
        
        # Reset daily counter
        if now >= self.daily_reset:
            self.daily_requests = 0
            self.daily_reset = now + timedelta(days=1)
        
        # Check daily limit
        if self.daily_requests >= self.rpd_limit:
            raise Exception(f"Daily rate limit exceeded ({self.rpd_limit} requests/day)")
        
        # Check per-minute limit
        # Remove requests older than 1 minute
        self.request_times = [
            t for t in self.request_times 
            if (now - t).total_seconds() < 60
        ]
        
        # Wait if at limit
        if len(self.request_times) >= self.rpm_limit:
            oldest = min(self.request_times)
            wait_seconds = 60 - (now - oldest).total_seconds()
            if wait_seconds > 0:
                logger.info(f"Rate limit reached, waiting {wait_seconds:.1f}s")
                await asyncio.sleep(wait_seconds)
                # Recursive call after waiting
                await self._check_rate_limits()
        
        # Record this request
        self.request_times.append(now)
        self.daily_requests += 1
    
    def _create_scenario_prompt(
        self,
        question_text: str,
        student_answer: str,
        criterion_name: str,
        criterion_levels: Dict,
        context: List[str]
    ) -> str:
        """Create grading prompt for scenario-based assignments"""
        
        context_section = ""
        if context:
            context_text = "\n\n".join([f"[Context {i+1}]:\n{ctx}" for i, ctx in enumerate(context)])
            context_section = f"""
REFERENCE CONTEXT (Use as guidance):
{context_text}

"""
        
        prompt = f"""You are a strict university examiner grading a scenario-based engineering assignment. Grade conservatively and objectively.

QUESTION/SCENARIO GIVEN TO STUDENTS:
{question_text}

STUDENT ANSWER:
{student_answer}

{context_section}GRADING CRITERION: {criterion_name}

PERFORMANCE LEVELS:
- EXCELLENT ({criterion_levels['excellent']['points']} points): {criterion_levels['excellent']['description']}
- GOOD ({criterion_levels['good']['points']} points): {criterion_levels['good']['description']}
- SATISFACTORY ({criterion_levels['satisfactory']['points']} points): {criterion_levels['satisfactory']['description']}
- NEEDS IMPROVEMENT ({criterion_levels['needs_improvement']['points']} points): {criterion_levels['needs_improvement']['description']}

GRADING INSTRUCTIONS FOR SCENARIO-BASED ASSIGNMENTS:
1. Evaluate how well the student addresses the given scenario/question
2. Assess application of technical knowledge and logical reasoning
3. Check for feasibility and justification of proposed solutions
4. Consider organization and clarity of presentation
5. Be CONSERVATIVE - excellent grades are rare
6. Penalize vague, unsupported, or impractical responses
7. Ignore minor formatting or OCR errors
8. Focus on substance over style

OUTPUT FORMAT (JSON only, no markdown):
{{
  "level_awarded": "<excellent|good|satisfactory|needs_improvement>",
  "score": <float>,
  "justification": "<brief explanation of grade>",
  "evidence": ["<specific point from answer supporting this grade>"],
  "missing_points": ["<key element the student should have included>"],
  "confidence": <float between 0 and 1>
}}

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _create_case_study_prompt(
        self,
        question_text: str,
        student_answer: str,
        criterion_name: str,
        criterion_levels: Dict,
        context: List[str]
    ) -> str:
        """Create grading prompt for case study assignments"""
        
        context_section = ""
        if context:
            context_text = "\n\n".join([f"[Context {i+1}]:\n{ctx}" for i, ctx in enumerate(context)])
            context_section = f"""
REFERENCE CONTEXT (Use as guidance):
{context_text}

"""
        
        prompt = f"""You are a strict university examiner grading a case study analysis. Grade conservatively and objectively.

CASE STUDY QUESTION/PROMPT:
{question_text}

STUDENT ANSWER:
{student_answer}

{context_section}GRADING CRITERION: {criterion_name}

PERFORMANCE LEVELS:
- EXCELLENT ({criterion_levels['excellent']['points']} points): {criterion_levels['excellent']['description']}
- GOOD ({criterion_levels['good']['points']} points): {criterion_levels['good']['description']}
- SATISFACTORY ({criterion_levels['satisfactory']['points']} points): {criterion_levels['satisfactory']['description']}
- NEEDS IMPROVEMENT ({criterion_levels['needs_improvement']['points']} points): {criterion_levels['needs_improvement']['description']}

GRADING INSTRUCTIONS FOR CASE STUDIES:
1. Evaluate how well the student addresses the case study question
2. Assess depth of problem identification and understanding
3. Check application and analysis of engineering principles
4. Evaluate critical thinking and evaluation of alternatives
5. Assess quality of conclusions and recommendations
6. Look for evidence-based reasoning and practical solutions
7. Be CONSERVATIVE - excellent grades require exceptional work
8. Penalize superficial analysis or unsupported claims
9. Ignore minor formatting or OCR errors
10. Focus on analytical depth and engineering insight

OUTPUT FORMAT (JSON only, no markdown):
{{
  "level_awarded": "<excellent|good|satisfactory|needs_improvement>",
  "score": <float>,
  "justification": "<brief explanation of grade>",
  "evidence": ["<specific point from answer supporting this grade>"],
  "missing_points": ["<key element the student should have included>"],
  "confidence": <float between 0 and 1>
}}

Respond ONLY with valid JSON, no additional text."""
        
        return prompt
    
    def _create_complete_grading_prompt(
        self,
        assignment_type: str,
        question_text: str,
        student_answer: str,
        rubric_criteria: List[Dict],
        context: List[str]
    ) -> str:
        """Create grading prompt for ALL criteria at once"""
        
        context_section = ""
        if context:
            context_text = "\n\n".join([f"[Context {i+1}]:\n{ctx}" for i, ctx in enumerate(context)])
            context_section = f"""
REFERENCE CONTEXT (Use as guidance):
{context_text}

"""
        
        # Build rubric section with all criteria
        rubric_text = ""
        for idx, criterion in enumerate(rubric_criteria, 1):
            rubric_text += f"""
CRITERION {idx}: {criterion['name']}
Performance Levels:
- EXCELLENT ({criterion['levels']['excellent']['points']} points): {criterion['levels']['excellent']['description']}
- GOOD ({criterion['levels']['good']['points']} points): {criterion['levels']['good']['description']}
- SATISFACTORY ({criterion['levels']['satisfactory']['points']} points): {criterion['levels']['satisfactory']['description']}
- NEEDS IMPROVEMENT ({criterion['levels']['needs_improvement']['points']} points): {criterion['levels']['needs_improvement']['description']}

"""
        
        instructions = f"""You are a strict university examiner grading {'a scenario-based engineering assignment' if assignment_type == 'scenario' else 'a case study analysis'}. Grade conservatively and objectively.

QUESTION/PROMPT GIVEN TO STUDENTS:
{question_text}

STUDENT ANSWER:
{student_answer}

{context_section}GRADING RUBRIC (Grade ALL criteria):
{rubric_text}

GRADING INSTRUCTIONS:
1. Grade ALL criteria listed above in a single response
2. Evaluate how well the student addresses the given question/scenario
3. Be CONSERVATIVE - excellent grades are rare
4. Penalize vague, unsupported, or impractical responses
5. Ignore minor formatting or OCR errors
6. Focus on substance and analytical depth

OUTPUT FORMAT (JSON only, no markdown):
{{
  "criteria_grades": [
    {{
      "criterion_name": "<exact name from rubric>",
      "level_awarded": "<excellent|good|satisfactory|needs_improvement>",
      "score": <float>,
      "justification": "<brief explanation>",
      "evidence": ["<specific point from answer>"],
      "missing_points": ["<key element missing>"],
      "confidence": <float between 0 and 1>
    }},
    ... (one object for EACH criterion in the rubric)
  ]
}}

CRITICAL: You MUST grade ALL {len(rubric_criteria)} criteria. Return a complete array with one grade object for each criterion.

Respond ONLY with valid JSON, no additional text."""
        
        return instructions
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _call_llm(self, prompt: str) -> str:
        """Call Groq API with retry logic"""
        await self._check_rate_limits()
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a strict university examiner. Respond only with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )
            return response.choices[0].message.content
        
        except Exception as e:
            logger.error(f"Groq API call failed: {str(e)}")
            raise
    
    async def grade_all_criteria(
        self,
        assignment_type: str,
        question_text: str,
        student_answer: str,
        rubric_criteria: List[Dict],
        context: List[str]
    ) -> List[CriterionGrade]:
        """
        Grade ALL rubric criteria in a single API call
        
        Args:
            assignment_type: 'scenario' or 'case_study'
            question_text: The question/prompt given to students
            student_answer: Student's complete answer
            rubric_criteria: List of criterion dicts with name and levels
            context: List of relevant context strings (empty if RAG disabled)
        
        Returns:
            List of CriterionGrade objects for all criteria
        """
        # Create prompt for all criteria
        prompt = self._create_complete_grading_prompt(
            assignment_type=assignment_type,
            question_text=question_text,
            student_answer=student_answer,
            rubric_criteria=rubric_criteria,
            context=context
        )
        
        # Call LLM once for all criteria
        logger.info(f"Grading ALL {len(rubric_criteria)} criteria in single API call (type: {assignment_type}, RAG: {bool(context)})")
        response_text = await self._call_llm(prompt)
        
        # Parse JSON response
        try:
            response_json = json.loads(response_text)
            
            if "criteria_grades" not in response_json:
                raise ValueError("Response missing 'criteria_grades' field")
            
            grades = []
            for grade_data in response_json["criteria_grades"]:
                criterion_name = grade_data.get("criterion_name", "")
                level_awarded = grade_data.get("level_awarded", "needs_improvement")
                
                # Find the matching criterion from rubric to get max marks
                matching_criterion = next(
                    (c for c in rubric_criteria if c["name"] == criterion_name),
                    None
                )
                
                if not matching_criterion:
                    logger.warning(f"Criterion '{criterion_name}' not found in rubric")
                    continue
                
                # Get score for the awarded level
                score = float(matching_criterion["levels"][level_awarded]["points"])
                max_marks = float(matching_criterion["levels"]["excellent"]["points"])
                
                # Validate score
                score = max(0, min(score, max_marks))
                
                # Create CriterionGrade
                grade = CriterionGrade(
                    criterion_name=criterion_name,
                    level_awarded=level_awarded,
                    score=score,
                    max_marks=max_marks,
                    justification=grade_data.get("justification", ""),
                    evidence=grade_data.get("evidence", []),
                    missing_points=grade_data.get("missing_points", []),
                    confidence=float(grade_data.get("confidence", 0.5))
                )
                
                grades.append(grade)
                logger.info(f"  ✓ {criterion_name}: {score}/{max_marks} ({level_awarded}) - confidence: {grade.confidence:.2f}")
            
            if len(grades) != len(rubric_criteria):
                logger.warning(
                    f"Expected {len(rubric_criteria)} grades but got {len(grades)}. "
                    "Some criteria may be missing."
                )
            
            return grades
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response: {response_text}")
            # Return zero scores for all criteria on parse failure
            return [
                CriterionGrade(
                    criterion_name=c["name"],
                    level_awarded="needs_improvement",
                    score=0,
                    max_marks=c["levels"]["excellent"]["points"],
                    justification="Error: Failed to parse grading response",
                    evidence=[],
                    missing_points=[],
                    confidence=0.0
                )
                for c in rubric_criteria
            ]
        except Exception as e:
            logger.error(f"Grading error: {str(e)}")
            # Return zero scores for all criteria on error
            return [
                CriterionGrade(
                    criterion_name=c["name"],
                    level_awarded="needs_improvement",
                    score=0,
                    max_marks=c["levels"]["excellent"]["points"],
                    justification=f"Error: {str(e)}",
                    evidence=[],
                    missing_points=[],
                    confidence=0.0
                )
                for c in rubric_criteria
            ]
    
    def get_stats(self) -> Dict:
        """Get grader statistics"""
        return {
            "model": self.model,
            "temperature": self.temperature,
            "rpm_limit": self.rpm_limit,
            "rpd_limit": self.rpd_limit,
            "requests_today": self.daily_requests,
            "requests_last_minute": len(self.request_times)
        }


# Global instance
groq_grader = GroqGrader()