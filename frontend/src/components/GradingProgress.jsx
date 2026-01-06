/**
 * Grading Progress Component
 * Shows real-time grading progress and handles completion
 */

import React, { useState, useEffect } from 'react';
import { gradingAPI } from '../services/api';

function GradingProgress({ jobId, onComplete }) {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);
  const [polling, setPolling] = useState(true);

  useEffect(() => {
    if (!jobId) return;

    // Poll for status updates
    const pollInterval = setInterval(async () => {
      if (!polling) {
        clearInterval(pollInterval);
        return;
      }

      try {
        const statusData = await gradingAPI.getStatus(jobId);
        setStatus(statusData);

        // Check if completed or error
        if (statusData.status === 'completed') {
          setPolling(false);
          clearInterval(pollInterval);
          
          // Fetch results and notify parent
          const results = await gradingAPI.getResults(jobId);
          onComplete(results);
        } else if (statusData.status === 'error') {
          setPolling(false);
          clearInterval(pollInterval);
          setError(statusData.error || 'Grading failed');
        }
      } catch (error) {
        console.error('Status poll error:', error);
      }
    }, 2000); // Poll every 2 seconds

    return () => clearInterval(pollInterval);
  }, [jobId, polling, onComplete]);

  if (!status && !error) {
    return (
      <div className="grading-progress card">
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Initializing grading job...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="grading-progress card">
      <h2>⚡ Grading in Progress</h2>
      <p className="subtitle">Job ID: {jobId}</p>

      {error && (
        <div className="alert alert-error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {status && (
        <>
          {/* Status Badge */}
          <div className="status-section">
            <div className={`status-badge status-${status.status}`}>
              {status.status.toUpperCase()}
            </div>
            <div className="status-message">{status.message}</div>
          </div>

          {/* Progress Bar */}
          <div className="progress-section">
            <div className="progress-header">
              <span>Progress</span>
              <span>{status.graded_count} / {status.total_students} students</span>
            </div>
            
            <div className="progress-bar">
              <div 
                className="progress-fill"
                style={{ width: `${status.progress_percentage}%` }}
              />
            </div>
            
            <div className="progress-percentage">
              {status.progress_percentage.toFixed(1)}%
            </div>
          </div>

          {/* Details */}
          <div className="details-section">
            <div className="detail-item">
              <span className="detail-label">Total Students:</span>
              <span className="detail-value">{status.total_students}</span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Graded:</span>
              <span className="detail-value">{status.graded_count}</span>
            </div>
            {status.flagged_count > 0 && (
              <div className="detail-item">
                <span className="detail-label">⚠️ Flagged for Review:</span>
                <span className="detail-value" style={{ color: '#f59e0b', fontWeight: 'bold' }}>
                  {status.flagged_count}
                </span>
              </div>
            )}
            <div className="detail-item">
              <span className="detail-label">Started:</span>
              <span className="detail-value">
                {new Date(status.started_at).toLocaleString()}
              </span>
            </div>
            {status.completed_at && (
              <div className="detail-item">
                <span className="detail-label">Completed:</span>
                <span className="detail-value">
                  {new Date(status.completed_at).toLocaleString()}
                </span>
              </div>
            )}
          </div>

          {/* Status-specific messages */}
          {status.status === 'processing' && (
            <div className="info-box">
              <p>
                <strong>What's happening:</strong>
              </p>
              <ol>
                <li>Fetching student assignments from OneDrive</li>
                <li>Parsing files using OCR (PDF) and text extraction (DOCX/PPTX)</li>
                <li>Retrieving relevant context from reference materials</li>
                <li>Grading each criterion using LLM</li>
                <li>Aggregating scores and generating feedback</li>
              </ol>
              <p className="note">
                This may take several minutes depending on the number of students and API rate limits.
              </p>
            </div>
          )}

          {status.status === 'pending' && (
            <div className="info-box">
              <p>Job is queued and will start processing soon...</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default GradingProgress;