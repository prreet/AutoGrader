/**
 * Reference Upload Component
 * Manages teacher reference materials from Google Drive
 */

import React, { useState, useEffect } from 'react';
import { referencesAPI } from '../services/api';

function ReferenceUpload({ onReady, folderId }) {
  const [files, setFiles] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [filesData, statsData] = await Promise.all([
        referencesAPI.listFiles(folderId),
        referencesAPI.getStats()
      ]);
      
      setFiles(filesData);
      setStats(statsData);
    } catch (error) {
      setError('Failed to load reference data: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleIngest = async () => {
    try {
      setIngesting(true);
      setError(null);
      setSuccess(null);
      
      const result = await referencesAPI.ingestReferences(folderId);
      
      setSuccess(`Successfully ingested ${result.files_processed} files, created ${result.chunks_created} vector chunks`);
      
      // Reload stats
      const newStats = await referencesAPI.getStats();
      setStats(newStats);
    } catch (error) {
      setError('Ingestion failed: ' + error.message);
    } finally {
      setIngesting(false);
    }
  };

  const handleClear = async () => {
    if (!window.confirm('Are you sure you want to clear all reference materials?')) {
      return;
    }

    try {
      setLoading(true);
      await referencesAPI.clearVectorStore();
      setSuccess('Vector store cleared');
      loadData();
    } catch (error) {
      setError('Clear failed: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const canProceed = stats && stats.total_vectors > 0;

  return (
    <div className="reference-upload card">
      <h2>📚 Reference Materials</h2>
      <p className="subtitle">
        Ingest teacher reference materials from Google Drive for RAG retrieval
      </p>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      {/* Files List */}
      <div className="section">
        <h3>Google Drive Files ({files.length})</h3>
        
        {loading ? (
          <div className="loading">Loading files...</div>
        ) : files.length === 0 ? (
          <div className="info-message">
            No reference files found in Google Drive folder.
            Make sure files are uploaded to the configured folder.
          </div>
        ) : (
          <div className="files-list">
            {files.map((file, idx) => (
              <div key={idx} className="file-item">
                <span className="file-icon">📄</span>
                <span className="file-name">{file.name}</span>
                <span className="file-type">{file.file_type}</span>
                <span className="file-size">{(file.size / 1024).toFixed(1)} KB</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Vector Store Stats */}
      <div className="section">
        <h3>Vector Store Status</h3>
        
        {stats ? (
          <div className="stats-grid">
            <div className="stat-item">
              <div className="stat-label">Total Vectors</div>
              <div className="stat-value">{stats.total_vectors}</div>
            </div>
            <div className="stat-item">
              <div className="stat-label">Embedding Dimension</div>
              <div className="stat-value">{stats.dimension}</div>
            </div>
            <div className="stat-item">
              <div className="stat-label">Metadata Entries</div>
              <div className="stat-value">{stats.metadata_entries}</div>
            </div>
          </div>
        ) : (
          <div className="info-message">No vectors ingested yet</div>
        )}
      </div>

      {/* Actions */}
      <div className="actions">
        <button
          className="btn btn-primary"
          onClick={handleIngest}
          disabled={ingesting || files.length === 0}
        >
          {ingesting ? 'Ingesting...' : 'Ingest Reference Materials'}
        </button>

        {stats && stats.total_vectors > 0 && (
          <button
            className="btn btn-secondary"
            onClick={handleClear}
            disabled={loading}
          >
            Clear Vector Store
          </button>
        )}
      </div>

      {/* Continue */}
      {canProceed && (
        <div className="action-section">
          <div className="success-message">
            ✓ Reference materials ready ({stats.total_vectors} vectors)
          </div>
          <button 
            className="btn btn-success btn-large"
            onClick={onReady}
          >
            Continue to Grading Configuration →
          </button>
        </div>
      )}
    </div>
  );
}

export default ReferenceUpload;