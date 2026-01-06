# AI Autograding System

Production-ready AI autograding system for scenario-based and case-study university assignments using OCR + RAG + LLM.

## Features

* **Automated Grading** : Grade student assignments using LLM-based evaluation with rubric criteria
* **Two Assignment Types** : Scenario-based assignments and Case Studies with type-specific grading
* **Optional RAG** : Choose whether to use reference materials for grading
* **OCR Support** : Extract text from PDF (Google Document AI), DOCX, and PPTX files
* **RAG Pipeline** : Retrieve relevant context from teacher reference materials (when enabled)
* **Student Metadata** : Automatic extraction from filename format (studentName_rollno.ext)
* **Confidence Scoring** : Every assignment gets confidence score; <50% flagged for manual review
* **Excel Export** : Generate downloadable Excel files with detailed results including confidence scores
* **Rate-Limit Safe** : Built-in rate limiting and caching for free-tier usage
* **Optimized Performance** : Grade all criteria in single API call (75% fewer API calls)

## Architecture

```
Frontend (React) → FastAPI Backend → External Services
                       ↓
         ┌─────────────┼─────────────┐
         ↓             ↓             ↓
    File Parser   RAG Engine   LLM Grader
         ↓          (Optional)       ↓
   Document AI    e5-large      Groq API
                    FAISS
```

## Prerequisites

### Required Services (Free Tiers)

1. **Microsoft Azure Account**
   * Azure AD App Registration (OneDrive access for student assignments)
2. **Groq Account**
   * API key for LLM grading
3. **Google Cloud Account** (Only if using RAG)
   * Document AI API (OCR for PDFs)
   * Drive API (reference materials)

### Software Requirements

* Python 3.9+
* Node.js 18+
* pip and npm

## Installation

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
```

### 2. Configure Environment Variables

Edit `backend/.env` with your credentials:

```bash
# Groq API (Required)
GROQ_API_KEY=your_groq_api_key_here

# Azure MSAL (Required - for student assignments)
AZURE_CLIENT_ID=your_azure_app_client_id
AZURE_CLIENT_SECRET=your_azure_app_client_secret
AZURE_TENANT_ID=your_azure_tenant_id

# Google Cloud (Required only if using RAG)
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
GOOGLE_CLOUD_PROJECT=your_gcp_project_id
DOCUMENT_AI_PROCESSOR_ID=your_processor_id
DOCUMENT_AI_LOCATION=us

# Google Drive (Required only if using RAG)
GOOGLE_DRIVE_CREDENTIALS=path/to/google-drive-credentials.json
# Note: Folder ID is now provided by teacher at runtime, not in .env
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment template
cp .env.example .env
```

## Service Setup Guides

### Azure MSAL Setup (Required)

1. Go to [Azure Portal](https://portal.azure.com/)
2. Navigate to Azure Active Directory → App registrations
3. Create new registration
4. Add redirect URI: `http://localhost:8000/auth/callback`
5. Create client secret under Certificates & secrets
6. Grant permissions: **`Files.Read.All`,** `User.Read`
7. Copy Client ID, Tenant ID, and Client Secret to `.env`

### Groq API Setup (Required)

1. Go to [Groq Console](https://console.groq.com/)
2. Create account and generate API key
3. Copy API key to `.env`

### Google Document AI Setup (Only if using RAG)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Document AI API
4. Create a Document OCR processor
5. Create service account and download JSON key
6. Set `GOOGLE_APPLICATION_CREDENTIALS` to key path

### Google Drive API Setup (Only if using RAG)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable Google Drive API
3. Create service account credentials (or use same from Document AI)
4. Download JSON credentials file
5. Set `GOOGLE_DRIVE_CREDENTIALS` to credentials path

**Important:** You'll provide the specific Google Drive folder link when setting up RAG (not in .env)

## Usage

### 1. Start Backend

```bash
cd backend
source venv/bin/activate
python -m app.main
```

Backend will run on `http://localhost:8000`

### 2. Start Frontend

```bash
cd frontend
npm run dev
```

Frontend will run on `http://localhost:3000`

### 3. Grading Workflow

#### Step 1: RAG Configuration

* **Choose whether to use RAG**
  * With RAG: Uses reference materials for context-aware grading
  * Without RAG: Standalone grading based on question and student answer only
* **If using RAG** : Provide Google Drive folder link
* Right-click folder in Google Drive → Get link
* Make sure link sharing is enabled
* Paste full URL or just folder ID

#### Step 2: Authentication

* **OneDrive** : Always required (for student assignments)
* **Google Drive** : Only checked if using RAG (for reference materials)

#### Step 3: References (Only if RAG enabled)

* System fetches files from your provided Google Drive folder
* Click "Ingest Reference Materials"
* Wait for embedding completion

#### Step 4: Configure Grading

* **Select Assignment Type** :
* Scenario-Based Assignments (practical problem-solving)
* Case Studies (analytical evaluation)
* **Enter Question Text** (Required): The question/scenario given to students
* **Review Rubric** : Auto-loaded based on assignment type
* **Select OneDrive Folder** : Where student assignments are stored

#### Step 5: Monitor Progress

* View real-time grading progress
* See how many assignments are flagged for review
* Wait for completion

#### Step 6: Export Results

* View results with confidence scores
* See flagged assignments (confidence < 50%)
* Download Excel file with complete details

## Student Assignment Format

Student files **must** follow this naming convention:

```
studentName_rollno.ext
```

Examples:

* `RahulSharma_21CS045.pdf`
* `AnanyaPatel_19IT102.docx`
* `PriyaGupta_20ME078.pptx`

## Assignment Types & Rubrics

### Scenario-Based Assignments (20 marks total)

1. **Understanding of Scenario/Problem Context** (4 marks)
   * Excellent: 4 points
   * Good: 3 points
   * Satisfactory: 2 points
   * Needs Improvement: 1 point
2. **Analysis & Application of Concepts** (6 marks)
   * Excellent: 6 points
   * Good: 4.5 points
   * Satisfactory: 3 points
   * Needs Improvement: 1.5 points
3. **Solution / Decision-Making & Justification** (6 marks)
   * Excellent: 6 points
   * Good: 4.5 points
   * Satisfactory: 3 points
   * Needs Improvement: 1.5 points
4. **Report / Assignment Quality** (4 marks)
   * Excellent: 4 points
   * Good: 3 points
   * Satisfactory: 2 points
   * Needs Improvement: 1 point

### Case Studies (20 marks total)

1. **Problem Identification** (4 marks - 20%)
2. **Analysis of Engineering Principles** (4 marks - 30%)
3. **Critical Thinking and Evaluation** (4 marks - 25%)
4. **Conclusions and Recommendations** (4 marks - 25%)

Each criterion has the same 4-level scoring (Excellent/Good/Satisfactory/Needs Improvement)

## Excel Export Format

Exported Excel files contain:

| StudentName | RollNo  | FileName | Score | %   | Confidence | Flagged            | Feedback      | Criterion1         | Criterion2         | ... |
| ----------- | ------- | -------- | ----- | --- | ---------- | ------------------ | ------------- | ------------------ | ------------------ | --- |
| RahulSharma | 21CS045 | file.pdf | 16/20 | 80% | 85%        | NO                 | Good work     | 4/4 (excellent)    | 5/6 (good)         | ... |
| JaneDoe     | 21CS046 | file.pdf | 10/20 | 50% | 45%        | **YES** ⚠️ | Review needed | 2/4 (satisfactory) | 3/6 (satisfactory) | ... |

 **Flagged Assignments** : Rows with confidence < 50% are highlighted in yellow and marked for manual review.

## System Optimizations

### Single API Call Grading

The system grades **all criteria in a single API call** per student, resulting in:

* **75% fewer API calls** (30 students: 30 calls instead of 120)
* **4x faster processing** (~2 minutes instead of ~8 minutes)
* **75% lower costs**
* **Reduced rate limit risk**

### Intelligent RAG

When RAG is enabled:

* Uses **only the question text** for context retrieval
* Retrieves context **once per student** (not per criterion)
* More relevant chunks retrieved
* Cleaner, more efficient processing

### Rate Limiting

The system respects free-tier rate limits:

* **Groq** : 30 requests/minute, 14,400 requests/day
* **Document AI** : 60 requests/minute
* **Caching** : Embeddings and OCR results are cached
* **Batch Processing** : Students processed with controlled concurrency

## Troubleshooting

### Backend won't start

* Verify all required environment variables are set
* Check service account credentials are valid
* Ensure required APIs are enabled in Google Cloud (if using RAG)

### OCR failing

* Verify Document AI processor is created
* Check service account has permissions
* Ensure PDF files are not corrupted

### Authentication errors

* **Azure** : Verify app redirect URI matches exactly
* Check client secret hasn't expired
* Ensure OneDrive folder permissions are correct
* **Google** : Verify service account credentials path is correct

### Google Drive folder not found

* Make sure the folder link sharing is enabled
* Verify service account has access to the folder
* Try using the folder ID directly instead of full URL

### Vector store empty

* Choose "Use RAG" in first step
* Provide valid Google Drive folder link
* Upload files to the folder (PDF, DOCX, PPTX)
* Click "Ingest Reference Materials"
* Wait for embedding completion

### Low confidence scores

* If many assignments flagged (<50% confidence):
  * Check if reference materials are relevant
  * Verify question text is clear and complete
  * Ensure student answers are being parsed correctly
  * Consider manual review of flagged assignments

## 📦 Project Structure

```
ai-autograding-system/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry point
│   │   ├── config.py                  # Configuration
│   │   ├── models/                    # Pydantic models
│   │   ├── services/                  # Business logic
│   │   │   ├── auth/                  # Azure MSAL, Google Drive
│   │   │   ├── file_processing/       # OCR, parsers
│   │   │   ├── rag/                   # Embeddings, retrieval
│   │   │   ├── grading/               # LLM grading
│   │   │   └── export/                # Excel export
│   │   ├── api/routes/                # API endpoints
│   │   └── utils/                     # Utilities
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx                    # Main component
│   │   ├── components/                # React components
│   │   │   ├── RAGChoice.jsx          # RAG configuration
│   │   │   ├── AuthSetup.jsx          # Authentication
│   │   │   ├── ReferenceUpload.jsx    # Reference management
│   │   │   ├── GradingConfig.jsx      # Grading setup
│   │   │   ├── GradingProgress.jsx    # Progress tracking
│   │   │   └── ResultsView.jsx        # Results display
│   │   ├── services/api.js            # API client
│   │   └── styles/App.css             # Styles
│   └── package.json
└── data/                              # Local storage
    ├── vector_store/                  # FAISS index
    ├── cache/                         # Cached embeddings
    └── exports/                       # Excel files
```
