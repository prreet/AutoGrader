/**
 * Authentication Setup Component
 * Handles Azure MSAL and Google Drive authentication
 */

import React, { useState, useEffect } from 'react';
import { authAPI } from '../services/api';

function AuthSetup({ onComplete }) {
  const [azureStatus, setAzureStatus] = useState({ authenticated: false });
  const [googleStatus, setGoogleStatus] = useState({ authenticated: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    checkAuthStatus();
  }, []);

  const checkAuthStatus = async () => {
    try {
      const [azure, google] = await Promise.all([
        authAPI.getAzureStatus(),
        authAPI.getGoogleStatus()
      ]);
      
      setAzureStatus(azure);
      setGoogleStatus(google);

      // Auto-proceed if both are authenticated
      if (azure.authenticated && google.authenticated) {
        setTimeout(() => onComplete(), 1000);
      }
    } catch (error) {
      console.error('Auth status check failed:', error);
    }
  };

  const handleAzureLogin = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await authAPI.getAzureLoginUrl();
      
      // Open auth URL in new window
      window.open(response.auth_url, '_blank', 'width=600,height=700');
      
      // Poll for auth completion
      const pollInterval = setInterval(async () => {
        const status = await authAPI.getAzureStatus();
        if (status.authenticated) {
          clearInterval(pollInterval);
          setAzureStatus(status);
          checkAllAuth();
        }
      }, 2000);

      // Stop polling after 2 minutes
      setTimeout(() => clearInterval(pollInterval), 120000);
    } catch (error) {
      setError('Azure authentication failed: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const checkAllAuth = () => {
    if (azureStatus.authenticated && googleStatus.authenticated) {
      onComplete();
    }
  };

  return (
    <div className="auth-setup card">
      <h2>🔐 Authentication Setup</h2>
      <p className="subtitle">
        Connect to OneDrive (student assignments) and Google Drive (reference materials)
      </p>

      {error && (
        <div className="alert alert-error">
          {error}
        </div>
      )}

      {/* Azure MSAL */}
      <div className="auth-section">
        <div className="auth-header">
          <h3>Microsoft OneDrive</h3>
          <span className={`status-badge ${azureStatus.authenticated ? 'connected' : 'disconnected'}`}>
            {azureStatus.authenticated ? '✓ Connected' : '○ Not Connected'}
          </span>
        </div>
        
        <p>Required to access student assignments from OneDrive</p>
        
        {!azureStatus.authenticated && (
          <button 
            className="btn btn-primary"
            onClick={handleAzureLogin}
            disabled={loading}
          >
            {loading ? 'Connecting...' : 'Connect to OneDrive'}
          </button>
        )}

        {azureStatus.authenticated && (
          <div className="success-message">
            ✓ Successfully connected to OneDrive
          </div>
        )}
      </div>

      {/* Google Drive */}
      <div className="auth-section">
        <div className="auth-header">
          <h3>Google Drive</h3>
          <span className={`status-badge ${googleStatus.authenticated ? 'connected' : 'disconnected'}`}>
            {googleStatus.authenticated ? '✓ Connected' : '○ Not Connected'}
          </span>
        </div>
        
        <p>
          {googleStatus.authenticated 
            ? `Connected - ${googleStatus.reference_files_count || 0} reference files found`
            : 'Service account authentication (configured via .env)'
          }
        </p>
        
        {!googleStatus.authenticated && (
          <div className="info-message">
            ℹ Google Drive uses service account credentials from your .env file.
            Make sure GOOGLE_DRIVE_CREDENTIALS is configured.
          </div>
        )}
      </div>

      {/* Continue Button */}
      {azureStatus.authenticated && googleStatus.authenticated && (
        <div className="action-section">
          <button 
            className="btn btn-success btn-large"
            onClick={onComplete}
          >
            Continue to Reference Setup →
          </button>
        </div>
      )}
    </div>
  );
}

export default AuthSetup;