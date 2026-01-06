/**
 * Results View Component
 * Displays grading results and handles Excel export
 */

import React, { useState } from 'react';
import { exportAPI } from '../services/api';

function ResultsView({ jobId, results, onReset }) {
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(null);
  const [selectedStudent, setSelectedStudent] = useState(null);

  if (!results || results.length === 0) {
    return (
      <div className="results-view card">
        <div className="alert alert-warning">
          No grading results available
        </div>
      </div>
    );
  }

  const handleExport = async (includeDetails = false) => {
    try {
      setExporting(true);
      setExportError(null);

      const response = await exportAPI.exportToExcel(jobId, includeDetails);
      
      // Download file
      window.location.href = response.download_url;
      
    } catch (error) {
      setExportError('Export failed: ' + error.message);
    } finally {
      setExporting(false);
    }
  };

  // Calculate statistics
  const avgScore = results.reduce((sum, r) => sum + r.percentage, 0) / results.length;
  const avgConfidence = results.reduce((sum, r) => sum + (r.overall_confidence * 100), 0) / results.length;
  const flaggedCount = results.filter(r => r.flagged_for_review).length;
  const passingCount = results.filter(r => r.percentage >= 50).length;

  return (
    <div className="results-view">
      <div className="card">
        <h2>✅ Grading Complete</h2>
        <p className="subtitle">
          Successfully graded {results.length} student{results.length !== 1 ? 's' : ''}
        </p>

        {exportError && (
          <div className="alert alert-error">{exportError}</div>
        )}

        {/* Summary Statistics */}
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">👥</div>
            <div className="stat-value">{results.length}</div>
            <div className="stat-label">Total Students</div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">📊</div>
            <div className="stat-value">{avgScore.toFixed(1)}%</div>
            <div className="stat-label">Average Score</div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">✅</div>
            <div className="stat-value">{passingCount}</div>
            <div className="stat-label">Passing (≥50%)</div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">🎯</div>
            <div className="stat-value">{avgConfidence.toFixed(1)}%</div>
            <div className="stat-label">Avg Confidence</div>
          </div>
          {flaggedCount > 0 && (
            <div className="stat-card" style={{ borderColor: '#f59e0b' }}>
              <div className="stat-icon">⚠️</div>
              <div className="stat-value" style={{ color: '#f59e0b' }}>{flaggedCount}</div>
              <div className="stat-label">Flagged for Review</div>
            </div>
          )}
        </div>

        {flaggedCount > 0 && (
          <div className="alert alert-warning">
            <strong>⚠️ Manual Review Required:</strong> {flaggedCount} assignment{flaggedCount !== 1 ? 's' : ''} flagged due to low confidence (&lt;50%). 
            Please review these assignments manually.
          </div>
        )}

        {/* Export Buttons */}
        <div className="export-section">
          <h3>Export Results</h3>
          <div className="button-group">
            <button
              className="btn btn-primary"
              onClick={() => handleExport(false)}
              disabled={exporting}
            >
              {exporting ? 'Exporting...' : '📥 Export to Excel'}
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => handleExport(true)}
              disabled={exporting}
            >
              📥 Export with Details
            </button>
          </div>
        </div>
      </div>

      {/* Student Results Table */}
      <div className="card">
        <h3>Student Results</h3>
        <div className="table-container">
          <table className="results-table">
            <thead>
              <tr>
                <th>Student Name</th>
                <th>Roll No</th>
                <th>Score</th>
                <th>Percentage</th>
                <th>Confidence</th>
                <th>Status</th>
                <th>Feedback</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {results
                .sort((a, b) => (b.flagged_for_review ? 1 : 0) - (a.flagged_for_review ? 1 : 0))
                .map((result, idx) => (
                <tr key={idx} style={{ backgroundColor: result.flagged_for_review ? '#fef3c7' : 'transparent' }}>
                  <td>{result.student_name}</td>
                  <td>{result.roll_no}</td>
                  <td>{result.total_score} / {result.total_max_marks}</td>
                  <td>
                    <span className={`percentage-badge ${getScoreClass(result.percentage)}`}>
                      {result.percentage.toFixed(1)}%
                    </span>
                  </td>
                  <td>
                    <span style={{ 
                      color: result.overall_confidence >= 0.5 ? '#10b981' : '#ef4444',
                      fontWeight: 'bold'
                    }}>
                      {(result.overall_confidence * 100).toFixed(1)}%
                    </span>
                  </td>
                  <td>
                    {result.flagged_for_review ? (
                      <span style={{ color: '#f59e0b', fontWeight: 'bold' }}>⚠️ Review</span>
                    ) : (
                      <span style={{ color: '#10b981' }}>✓ OK</span>
                    )}
                  </td>
                  <td className="feedback-cell">{result.feedback}</td>
                  <td>
                    <button
                      className="btn btn-small btn-secondary"
                      onClick={() => setSelectedStudent(result)}
                    >
                      View Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Student Detail Modal */}
      {selectedStudent && (
        <div className="modal-overlay" onClick={() => setSelectedStudent(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{selectedStudent.student_name} ({selectedStudent.roll_no})</h3>
              <button 
                className="modal-close"
                onClick={() => setSelectedStudent(null)}
              >
                ×
              </button>
            </div>
            
            <div className="modal-body">
              <div className="detail-section">
                <p><strong>File:</strong> {selectedStudent.filename}</p>
                <p><strong>Assignment Type:</strong> {selectedStudent.assignment_type === 'scenario' ? 'Scenario-Based' : 'Case Study'}</p>
                <p><strong>Total Score:</strong> {selectedStudent.total_score} / {selectedStudent.total_max_marks}</p>
                <p><strong>Percentage:</strong> {selectedStudent.percentage.toFixed(1)}%</p>
                <p><strong>Overall Confidence:</strong> <span style={{ 
                  color: selectedStudent.overall_confidence >= 0.5 ? '#10b981' : '#ef4444',
                  fontWeight: 'bold'
                }}>{(selectedStudent.overall_confidence * 100).toFixed(1)}%</span></p>
                {selectedStudent.flagged_for_review && (
                  <p style={{ color: '#f59e0b', fontWeight: 'bold' }}>⚠️ FLAGGED FOR MANUAL REVIEW</p>
                )}
                <p><strong>Feedback:</strong> {selectedStudent.feedback}</p>
                <p><strong>RAG Used:</strong> {selectedStudent.used_rag ? 'Yes' : 'No'}</p>
              </div>

              <h4>Detailed Grades:</h4>
              {selectedStudent.criterion_grades.map((cg, cIdx) => (
                <div key={cIdx} className="criterion-detail">
                  <div className="criterion-header">
                    <span className="criterion-name">{cg.criterion_name}</span>
                    <span className="criterion-score">
                      {cg.score} / {cg.max_marks} ({cg.level_awarded})
                    </span>
                  </div>
                  <p style={{ fontSize: '0.875rem', color: '#6b7280', marginTop: '0.25rem' }}>
                    Confidence: {(cg.confidence * 100).toFixed(1)}%
                  </p>
                  <p className="justification">{cg.justification}</p>
                  {cg.evidence.length > 0 && (
                    <div className="evidence">
                      <strong>Evidence:</strong>
                      <ul>
                        {cg.evidence.map((e, eIdx) => (
                          <li key={eIdx}>{e}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {cg.missing_points.length > 0 && (
                    <div className="missing">
                      <strong>Missing:</strong>
                      <ul>
                        {cg.missing_points.map((m, mIdx) => (
                          <li key={mIdx}>{m}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Reset Button */}
      <div className="card">
        <button
          className="btn btn-secondary"
          onClick={onReset}
        >
          ← Start New Grading Session
        </button>
      </div>
    </div>
  );
}

function getScoreClass(percentage) {
  if (percentage >= 90) return 'excellent';
  if (percentage >= 75) return 'good';
  if (percentage >= 60) return 'satisfactory';
  if (percentage >= 50) return 'passing';
  return 'failing';
}

export default ResultsView;