/**
 * API Service
 * Handles all API communication with the backend
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
});

// ==================== Authentication ====================

export const authAPI = {
  getAzureLoginUrl: async () => {
    const response = await api.get('/auth/azure/login');
    return response.data;
  },

  getAzureStatus: async () => {
    const response = await api.get('/auth/azure/status');
    return response.data;
  },

  refreshAzureToken: async () => {
    const response = await api.post('/auth/azure/refresh');
    return response.data;
  },

  getGoogleStatus: async () => {
    const response = await api.get('/auth/google/status');
    return response.data;
  },

  listOneDriveFolders: async () => {
    const response = await api.get('/auth/azure/folders');
    return response.data;
  }
};

// ==================== References ====================

export const referencesAPI = {
  listFiles: async (folderId) => {
    const response = await api.get('/references/list', {
      params: { folder_id: folderId }
    });
    return response.data;
  },

  ingestReferences: async (folderId) => {
    const response = await api.post('/references/ingest', {
      folder_id: folderId
    });
    return response.data;
  },

  getStats: async () => {
    const response = await api.get('/references/stats');
    return response.data;
  },

  clearVectorStore: async () => {
    const response = await api.delete('/references/clear');
    return response.data;
  },

  testRetrieval: async (query) => {
    const response = await api.post('/references/test-retrieval', null, {
      params: { query }
    });
    return response.data;
  }
};

// ==================== Grading ====================

export const gradingAPI = {
  startGrading: async (rubric, assignmentType, useRAG, onedriveFolderPath = '/assignments') => {
    const response = await api.post('/grading/start', {
      rubric,
      assignment_type: assignmentType,
      use_rag: useRAG,
      onedrive_folder_path: onedriveFolderPath
    });
    return response.data;
  },

  getStatus: async (jobId) => {
    const response = await api.get(`/grading/status/${jobId}`);
    return response.data;
  },

  getResults: async (jobId) => {
    const response = await api.get(`/grading/results/${jobId}`);
    return response.data;
  }
};

// ==================== Export ====================

export const exportAPI = {
  exportToExcel: async (jobId, includeDetails = false) => {
    const response = await api.post('/export/excel', {
      job_id: jobId,
      include_details: includeDetails
    });
    return response.data;
  },

  listExports: async () => {
    const response = await api.get('/export/list');
    return response.data;
  },

  deleteExport: async (filename) => {
    const response = await api.delete(`/export/delete/${filename}`);
    return response.data;
  }
};

// ==================== System ====================

export const systemAPI = {
  getInfo: async () => {
    const response = await api.get('/info');
    return response.data;
  },

  healthCheck: async () => {
    const response = await api.get('/health');
    return response.data;
  }
};

export default api;