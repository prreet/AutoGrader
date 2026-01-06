/**
 * RAG Choice Component
 * Teacher decides whether to use RAG and provides Google Drive folder
 */

import React, { useState } from 'react';

function RAGChoice({ onChoice }) {
  const [showRAGForm, setShowRAGForm] = useState(null); // null, true, false
  const [googleDriveLink, setGoogleDriveLink] = useState('');
  const [error, setError] = useState(null);

  const extractFolderId = (link) => {
    // Extract folder ID from various Google Drive URL formats
    // https://drive.google.com/drive/folders/{FOLDER_ID}
    // https://drive.google.com/drive/u/0/folders/{FOLDER_ID}
    
    const patterns = [
      /\/folders\/([a-zA-Z0-9_-]+)/,
      /id=([a-zA-Z0-9_-]+)/,
      /^([a-zA-Z0-9_-]+)$/ // Direct folder ID
    ];

    for (const pattern of patterns) {
      const match = link.match(pattern);
      if (match) {
        return match[1];
      }
    }

    return null;
  };

  const handleUseRAG = () => {
    setShowRAGForm(true);
    setError(null);
  };

  const handleSkipRAG = () => {
    onChoice(false, null);
  };

  const handleSubmitRAG = () => {
    setError(null);

    if (!googleDriveLink.trim()) {
      setError('Please provide a Google Drive folder link or ID');
      return;
    }

    const folderId = extractFolderId(googleDriveLink.trim());
    
    if (!folderId) {
      setError('Invalid Google Drive link. Please provide a valid folder link or ID.');
      return;
    }

    onChoice(true, folderId);
  };

  if (showRAGForm === null) {
    // Initial choice screen
    return (
      <div className="card">
        <h2>🔧 RAG Configuration</h2>
        <p className="subtitle">
          Would you like to use reference materials for grading?
        </p>

        <div className="info-box">
          <h4>What is RAG (Retrieval-Augmented Generation)?</h4>
          <p>
            RAG enhances grading by retrieving relevant context from your reference materials 
            (lecture notes, textbooks, solution guides) before grading each assignment.
          </p>
          <ul>
            <li><strong>With RAG:</strong> Grading uses both student answer and reference materials from Google Drive</li>
            <li><strong>Without RAG:</strong> Grading based solely on the question and student answer</li>
          </ul>
        </div>

        <div className="info-box" style={{ backgroundColor: '#fef3c7', borderColor: '#f59e0b' }}>
          <h4>📌 Important:</h4>
          <ul>
            <li><strong>With RAG:</strong> You'll need OneDrive (students) and Google Drive (references) access</li>
            <li><strong>Without RAG:</strong> You'll only need OneDrive access</li>
          </ul>
        </div>

        <div className="button-group" style={{ marginTop: '2rem' }}>
          <button
            className="btn btn-primary btn-large"
            onClick={handleUseRAG}
          >
            ✓ Use RAG (with Reference Materials)
          </button>
          <button
            className="btn btn-secondary btn-large"
            onClick={handleSkipRAG}
          >
            ✗ Skip RAG (Standalone Grading)
          </button>
        </div>
      </div>
    );
  }

  // RAG form - asking for Google Drive folder
  return (
    <div className="card">
      <h2>📁 Google Drive Configuration</h2>
      <p className="subtitle">
        Provide the Google Drive folder containing your reference materials
      </p>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      <div className="info-box">
        <h4>How to get your Google Drive folder link:</h4>
        <ol>
          <li>Open Google Drive in your browser</li>
          <li>Navigate to the folder containing your reference materials (PDFs, DOCX, PPTX)</li>
          <li>Right-click the folder and select "Get link" or "Share"</li>
          <li>Make sure link sharing is enabled (at least "Anyone with the link can view")</li>
          <li>Copy the folder URL and paste it below</li>
        </ol>
      </div>

      <div className="form-group">
        <label htmlFor="google-drive-link">Google Drive Folder Link or ID *</label>
        <input
          id="google-drive-link"
          type="text"
          className="form-control"
          value={googleDriveLink}
          onChange={(e) => setGoogleDriveLink(e.target.value)}
          placeholder="https://drive.google.com/drive/folders/1a2b3c4d5e6f... or just the folder ID"
          required
        />
        <small className="form-help">
          Paste the full Google Drive folder URL or just the folder ID
        </small>
      </div>

      <div className="info-box">
        <h4>Example formats accepted:</h4>
        <ul>
          <li><code>https://drive.google.com/drive/folders/1a2b3c4d5e6f...</code></li>
          <li><code>https://drive.google.com/drive/u/0/folders/1a2b3c4d5e6f...</code></li>
          <li><code>1a2b3c4d5e6f...</code> (just the folder ID)</li>
        </ul>
      </div>

      <div className="button-group" style={{ marginTop: '2rem' }}>
        <button
          className="btn btn-primary btn-large"
          onClick={handleSubmitRAG}
        >
          Continue with RAG →
        </button>
        <button
          className="btn btn-secondary"
          onClick={() => setShowRAGForm(null)}
        >
          ← Back
        </button>
      </div>
    </div>
  );
}

export default RAGChoice;