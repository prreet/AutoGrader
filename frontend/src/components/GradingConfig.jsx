/**
 * Grading Configuration Component
 * Configure assignment type, RAG, and start grading
 */

import React, { useState, useEffect } from 'react';
import { gradingAPI, authAPI } from '../services/api';

// Predefined rubrics
const SCENARIO_RUBRIC = {
  "rubric": [
    {
      "criteria": "Understanding of Scenario/Problem Context",
      "excellent": { "points": 4, "description": "Demonstrates clear understanding of the scenario/problem; correctly identifies key issues, constraints, and objectives." },
      "good": { "points": 3, "description": "Demonstrates good understanding; identifies most relevant aspects." },
      "satisfactory": { "points": 2, "description": "Basic understanding; identifies some key elements." },
      "needs_improvement": { "points": 1, "description": "Minimal understanding; fails to identify key elements of the scenario." }
    },
    {
      "criteria": "Analysis & Application of Concepts",
      "excellent": { "points": 6, "description": "Applies relevant technical knowledge; shows logical reasoning; may include diagrams, calculations, or references." },
      "good": { "points": 4.5, "description": "Applies mostly relevant knowledge with minor errors or gaps." },
      "satisfactory": { "points": 3, "description": "Applies basic or partially relevant concepts; analysis is limited in clarity." },
      "needs_improvement": { "points": 1.5, "description": "Analysis is weak or mostly incorrect." }
    },
    {
      "criteria": "Solution / Decision-Making & Justification",
      "excellent": { "points": 6, "description": "Provides feasible, well-thought-out solution; justifies with data, theory, or best practices." },
      "good": { "points": 4.5, "description": "Valid solution; justification lacks strong supporting evidence." },
      "satisfactory": { "points": 3, "description": "Basic or partially feasible solution; justification is weak." },
      "needs_improvement": { "points": 1.5, "description": "Vague, unclear, or impractical solution; little to no justification." }
    },
    {
      "criteria": "Report / Assignment Quality",
      "excellent": { "points": 4, "description": "Well-organized, clearly written; includes relevant figures/tables." },
      "good": { "points": 3, "description": "Minor issues in formatting or clarity." },
      "satisfactory": { "points": 2, "description": "Basic or inconsistent." },
      "needs_improvement": { "points": 1, "description": "Poorly organized or incomplete." }
    }
  ]
};

const CASE_STUDY_RUBRIC = {
  "rubric": [
    {
      "criteria": "Problem Identification (20%)",
      "excellent": { "points": 4, "description": "Clearly and comprehensively identifies all key issues in the case." },
      "good": { "points": 3, "description": "Identifies most key issues with minor omissions." },
      "satisfactory": { "points": 2, "description": "Identifies some key issues but misses important points." },
      "needs_improvement": { "points": 1, "description": "Fails to identify key issues or misunderstands the problem." }
    },
    {
      "criteria": "Analysis of Engineering Principles (30%)",
      "excellent": { "points": 4, "description": "Demonstrates in-depth understanding and application of relevant engineering principles." },
      "good": { "points": 3, "description": "Shows good understanding and application of most relevant principles." },
      "satisfactory": { "points": 2, "description": "Basic application of some relevant principles with minor errors." },
      "needs_improvement": { "points": 1, "description": "Poor understanding or misapplication of engineering principles." }
    },
    {
      "criteria": "Critical Thinking and Evaluation (25%)",
      "excellent": { "points": 4, "description": "Strong evidence of critical thinking. Insightful evaluation of alternatives." },
      "good": { "points": 3, "description": "Some evidence of critical thinking. Evaluation of alternatives is present but may lack depth." },
      "satisfactory": { "points": 2, "description": "Limited evidence of critical thinking. Evaluation of alternatives is superficial." },
      "needs_improvement": { "points": 1, "description": "No critical thinking or evaluation." }
    },
    {
      "criteria": "Conclusions and Recommendations (25%)",
      "excellent": { "points": 4, "description": "Conclusions are well-supported and insightful. Recommendations are detailed, practical, and innovative." },
      "good": { "points": 3, "description": "Conclusions are mostly supported by the analysis. Recommendations are relevant but may lack detail." },
      "satisfactory": { "points": 2, "description": "Conclusions are vague or unsupported. Recommendations are limited or impractical." },
      "needs_improvement": { "points": 1, "description": "Poor conclusions and recommendations." }
    }
  ]
};

function GradingConfig({ onStart, initialRAG = true }) {
  const [assignmentType, setAssignmentType] = useState('scenario');
  const [useRAG, setUseRAG] = useState(initialRAG);
  const [questionText, setQuestionText] = useState('');
  const [rubricJson, setRubricJson] = useState(JSON.stringify(SCENARIO_RUBRIC, null, 2));
  const [onedrivePath, setOnedrivePath] = useState('/assignments');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [folders, setFolders] = useState([]);
  const [loadingFolders, setLoadingFolders] = useState(false);

  useEffect(() => {
    loadAvailableFolders();
  }, []);

  useEffect(() => {
    // Update useRAG when initialRAG prop changes
    setUseRAG(initialRAG);
  }, [initialRAG]);

  useEffect(() => {
    // Update rubric when assignment type changes
    if (assignmentType === 'scenario') {
      setRubricJson(JSON.stringify(SCENARIO_RUBRIC, null, 2));
    } else {
      setRubricJson(JSON.stringify(CASE_STUDY_RUBRIC, null, 2));
    }
  }, [assignmentType]);

  const loadAvailableFolders = async () => {
    try {
      setLoadingFolders(true);
      const data = await authAPI.listOneDriveFolders();
      setFolders(data.folders || []);
    } catch (error) {
      console.error('Failed to load folders:', error);
    } finally {
      setLoadingFolders(false);
    }
  };

  const handleStart = async () => {
    try {
      setLoading(true);
      setError(null);

      // Validate question text
      if (!questionText.trim()) {
        throw new Error('Please provide the question/scenario text');
      }

      // Parse rubric
      const rubricData = JSON.parse(rubricJson);
      
      // Add required fields
      const completeRubric = {
        rubric_id: `${assignmentType}_${Date.now()}`,
        title: `${assignmentType === 'scenario' ? 'Scenario-Based' : 'Case Study'} Assignment Rubric`,
        question_text: questionText.trim(),
        assignment_type: assignmentType,
        use_rag: useRAG,
        total_marks: 20,
        ...rubricData
      };

      // Start grading job
      const response = await gradingAPI.startGrading(completeRubric, assignmentType, useRAG, onedrivePath);
      
      onStart(response.job_id);
    } catch (error) {
      if (error instanceof SyntaxError) {
        setError('Invalid JSON: ' + error.message);
      } else {
        setError('Failed to start grading: ' + error.message);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grading-config card">
      <h2>⚙️ Grading Configuration</h2>
      <p className="subtitle">
        Configure assignment type, RAG settings, and grading parameters
      </p>

      {error && <div className="alert alert-error">{error}</div>}

      {/* RAG Status Info */}
      <div className={useRAG ? "alert alert-success" : "info-box"} style={{ marginBottom: '1.5rem' }}>
        <strong>RAG Status:</strong> {useRAG ? '✓ Enabled' : '✗ Disabled'}
        {useRAG && (
          <p style={{ marginTop: '0.5rem', marginBottom: 0 }}>
            Grading will use reference materials uploaded in the previous step for context retrieval.
          </p>
        )}
        {!useRAG && (
          <p style={{ marginTop: '0.5rem', marginBottom: 0 }}>
            Grading will be performed without reference materials. The LLM will grade based solely on the question and student answer.
          </p>
        )}
      </div>

      {/* Assignment Type Selection */}
      <div className="form-group">
        <label>Assignment Type</label>
        <div className="button-group">
          <button
            type="button"
            className={`btn ${assignmentType === 'scenario' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setAssignmentType('scenario')}
          >
            📝 Scenario-Based Assignments
          </button>
          <button
            type="button"
            className={`btn ${assignmentType === 'case_study' ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setAssignmentType('case_study')}
          >
            📊 Case Studies
          </button>
        </div>
        <small className="form-help">
          Different assignment types use different rubrics and grading approaches
        </small>
      </div>

      {/* Question Text */}
      <div className="form-group">
        <label htmlFor="question-text">Question / Scenario / Case Study Prompt *</label>
        <textarea
          id="question-text"
          className="form-control"
          rows="5"
          value={questionText}
          onChange={(e) => setQuestionText(e.target.value)}
          placeholder={assignmentType === 'scenario' 
            ? "Enter the scenario/problem statement given to students...\n\nExample: You are tasked with designing a sustainable water management system for a rural community..."
            : "Enter the case study question/prompt...\n\nExample: Analyze the following case study about renewable energy implementation and provide recommendations..."
          }
          required
        />
        <small className="form-help">
          This question will be shown to the LLM during grading to provide context
        </small>
      </div>

      {/* OneDrive Path */}
      <div className="form-group">
        <label htmlFor="onedrive-path">OneDrive Folder Path</label>
        <input
          id="onedrive-path"
          type="text"
          className="form-control"
          value={onedrivePath}
          onChange={(e) => setOnedrivePath(e.target.value)}
          placeholder="/assignments or assignments"
        />
        <small className="form-help">
          Path to folder containing student assignments (e.g., /assignments or assignments)
        </small>
        
        {/* Available Folders */}
        {loadingFolders ? (
          <div className="info-message" style={{ marginTop: '0.5rem' }}>
            Loading available folders...
          </div>
        ) : folders.length > 0 ? (
          <div className="info-box" style={{ marginTop: '0.5rem' }}>
            <strong>Available folders in OneDrive:</strong>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '0.5rem' }}>
              {folders.map((folder, idx) => (
                <button
                  key={idx}
                  type="button"
                  className="btn btn-small btn-secondary"
                  onClick={() => setOnedrivePath(folder.path)}
                  style={{ fontSize: '0.75rem' }}
                >
                  📁 {folder.name}
                </button>
              ))}
            </div>
          </div>
        ) : null}
      </div>

      {/* Rubric Preview */}
      <div className="form-group">
        <label>Rubric Preview ({assignmentType === 'scenario' ? 'Scenario-Based' : 'Case Study'})</label>
        <textarea
          className="form-control code-input"
          rows="15"
          value={rubricJson}
          onChange={(e) => setRubricJson(e.target.value)}
          spellCheck="false"
        />
        <small className="form-help">
          Total marks: 20 (automatically calculated from rubric)
        </small>
      </div>

      {/* Grading Info */}
      <div className="info-box">
        <h4>Grading Process:</h4>
        <ul>
          <li><strong>Assignment Type:</strong> {assignmentType === 'scenario' ? 'Scenario-Based' : 'Case Study'}</li>
          <li><strong>RAG:</strong> {useRAG ? 'Enabled ✓ (uses reference materials)' : 'Disabled ✗ (standalone grading)'}</li>
          <li><strong>Question:</strong> {questionText ? 'Provided ✓' : 'Not provided yet'}</li>
          <li><strong>Total Marks:</strong> 20</li>
          <li><strong>Confidence Threshold:</strong> Assignments with confidence &lt; 50% will be flagged for manual review</li>
          <li><strong>Output:</strong> Excel file with scores, confidence, and flag status</li>
        </ul>
      </div>

      {/* Start Button */}
      <div className="action-section">
        <button
          className="btn btn-success btn-large"
          onClick={handleStart}
          disabled={loading}
        >
          {loading ? 'Starting Grading Job...' : 'Start Grading →'}
        </button>
      </div>
    </div>
  );
}

export default GradingConfig;