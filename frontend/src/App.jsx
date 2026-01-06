/**
 * Main App Component
 * AI Autograding System Frontend
 */

import React, { useState, useEffect } from 'react';
import AuthSetup from './components/AuthSetup';
import ReferenceUpload from './components/ReferenceUpload';
import RAGChoice from './components/RAGChoice';
import GradingConfig from './components/GradingConfig';
import GradingProgress from './components/GradingProgress';
import ResultsView from './components/ResultsView';
import { systemAPI } from './services/api';
import './styles/App.css';

function App() {
  const [step, setStep] = useState('rag_choice'); // rag_choice, auth, references, config, grading, results
  const [systemInfo, setSystemInfo] = useState(null);
  const [jobId, setJobId] = useState(null);
  const [results, setResults] = useState(null);
  const [useRAG, setUseRAG] = useState(null); // Track RAG choice
  const [googleDriveFolderId, setGoogleDriveFolderId] = useState(null); // Track folder ID

  useEffect(() => {
    loadSystemInfo();
  }, []);

  const loadSystemInfo = async () => {
    try {
      const info = await systemAPI.getInfo();
      setSystemInfo(info);
    } catch (error) {
      console.error('Failed to load system info:', error);
    }
  };

  const handleRAGChoice = (ragEnabled, folderId) => {
    setUseRAG(ragEnabled);
    if (ragEnabled) {
      setGoogleDriveFolderId(folderId);
    }
    setStep('auth');
  };

  const handleAuthComplete = () => {
    if (useRAG) {
      // If RAG enabled, go to references
      setStep('references');
    } else {
      // If RAG disabled, skip references
      setStep('config');
    }
  };

  const handleReferencesReady = () => {
    setStep('config');
  };

  const handleGradingStart = (newJobId) => {
    setJobId(newJobId);
    setStep('grading');
  };

  const handleGradingComplete = (gradingResults) => {
    setResults(gradingResults);
    setStep('results');
  };

  const handleReset = () => {
    setStep('rag_choice');
    setJobId(null);
    setResults(null);
    setUseRAG(null);
    setGoogleDriveFolderId(null);
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="app-header">
        <div className="container">
          <h1>🎓 AI Autograding System</h1>
          <p>Scenario-based assignment grading using OCR + RAG + LLM</p>
        </div>
      </header>

      {/* Progress Indicator */}
      <div className="progress-indicator">
        <div className="container">
          <div className="steps">
            <div className={`step ${step === 'rag_choice' ? 'active' : ['auth', 'references', 'config', 'grading', 'results'].includes(step) ? 'completed' : ''}`}>
              <div className="step-number">1</div>
              <div className="step-label">RAG Choice</div>
            </div>
            <div className={`step ${step === 'auth' ? 'active' : ['references', 'config', 'grading', 'results'].includes(step) ? 'completed' : ''}`}>
              <div className="step-number">2</div>
              <div className="step-label">Authentication</div>
            </div>
            <div className={`step ${step === 'references' ? 'active' : ['config', 'grading', 'results'].includes(step) && useRAG ? 'completed' : ''}`}>
              <div className="step-number">3</div>
              <div className="step-label">References {!useRAG && useRAG !== null ? '(Skipped)' : ''}</div>
            </div>
            <div className={`step ${step === 'config' ? 'active' : ['grading', 'results'].includes(step) ? 'completed' : ''}`}>
              <div className="step-number">4</div>
              <div className="step-label">Configuration</div>
            </div>
            <div className={`step ${step === 'grading' ? 'active' : step === 'results' ? 'completed' : ''}`}>
              <div className="step-number">5</div>
              <div className="step-label">Grading</div>
            </div>
            <div className={`step ${step === 'results' ? 'active' : ''}`}>
              <div className="step-number">6</div>
              <div className="step-label">Results</div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="app-main">
        <div className="container">
          {step === 'rag_choice' && (
            <RAGChoice onChoice={handleRAGChoice} />
          )}

          {step === 'auth' && (
            <AuthSetup onComplete={handleAuthComplete} requireGoogle={useRAG} />
          )}

          {step === 'references' && (
            <ReferenceUpload onReady={handleReferencesReady} folderId={googleDriveFolderId} />
          )}

          {step === 'config' && (
            <GradingConfig onStart={handleGradingStart} initialRAG={useRAG} />
          )}

          {step === 'grading' && (
            <GradingProgress 
              jobId={jobId} 
              onComplete={handleGradingComplete}
            />
          )}

          {step === 'results' && (
            <ResultsView 
              jobId={jobId}
              results={results}
              onReset={handleReset}
            />
          )}
        </div>
      </main>

      {/* Footer */}
      <footer className="app-footer">
        <div className="container">
          <div className="system-info">
            {systemInfo && (
              <>
                <span>Model: {systemInfo.system.llm_model}</span>
                <span>•</span>
                <span>Embeddings: {systemInfo.system.embedding_model}</span>
                <span>•</span>
                <span>Vectors: {systemInfo.vector_store.total_vectors}</span>
              </>
            )}
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;