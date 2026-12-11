# DocTrust 2027

### Intelligent Document Verification. Trusted Decisions.

DocTrust 2027 is a full-stack, multi-agent AI document verification and fraud risk assessment platform built with **React**, **Vite**, **Tailwind CSS**, **FastAPI**, **LangGraph**, **Google Gemini**, **EasyOCR**, **PyMuPDF**, **ReportLab**, and **SQLite**.

> **Disclaimer:** AI-generated risk assessments are preliminary indicators and do not independently establish document authenticity or fraud.

---

## Architecture Overview

1. **Document Ingestion & OCR (`backend/services/document_processor.py`)**
   - Supports **PDF**, **JPG**, **JPEG**, **PNG**, and **TXT** up to **10 MB**.
   - Validates file extension, binary signature (magic bytes), and readable text content.
   - Uses **PyMuPDF** page-by-page extraction with automatic **EasyOCR** fallback for scanned PDF pages and images.

2. **Four-Agent LangGraph Pipeline (`backend/services/verification_service.py`)**
   - **Agent 1 — Document Classification:** Classifies category and document type, identifies purpose, and extracts key fields (names, dates, amounts, IDs, issuing authorities).
   - **Agent 2 — Fraud Detection:** Detects suspicious textual wording, unusual amounts, date anomalies, and structural red flags with evidence.
   - **Agent 3 — Consistency Verification:** Checks missing required fields and cross-field contradictions.
   - **Agent 4 — Explainable AI (XAI):** Combines all upstream agent findings into a 0–100 risk score (`LOW RISK` 0–30, `MEDIUM RISK` 31–60, `HIGH RISK` 61–100), rationale, and actionable recommendations.

3. **Persistence & Reporting**
   - Stores verification records and full structured JSON analyses in SQLite (`backend/doctrust.db`).
   - Generates downloadable enterprise PDF verification reports via **ReportLab**.

---

## Prerequisites

- **Python 3.11 or 3.12** (recommended for full EasyOCR / PyTorch / PyMuPDF compatibility)
- **Node.js 18+** and **npm**
- A valid **Google Gemini API Key**

---

## Windows CMD Setup & Execution

### 1. Backend Setup

```cmd
cd DocTrust-2027\backend
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Configure `backend\.env` with your Gemini API key:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
MAX_FILE_SIZE_MB=10
```

Start the FastAPI backend:

```cmd
python -m uvicorn main:app --reload
```

### 2. Frontend Setup

Open a second CMD terminal:

```cmd
cd DocTrust-2027\frontend
npm install
npm run dev
```

---

## Application URLs

- **Frontend UI:** http://localhost:5173
- **Backend API:** http://127.0.0.1:8000
- **Swagger API Docs:** http://127.0.0.1:8000/docs

---

## API Endpoints

- `GET /` — Application status
- `GET /api/health` — Backend, Gemini API, OCR, SQLite, and LangGraph readiness
- `POST /api/verify` — Upload & run synchronous 4-agent verification
- `POST /api/verify/stream` — Upload & stream real-time NDJSON agent execution events
- `GET /api/history` — List, search, filter, and sort verification history
- `GET /api/verification/{file_id}` — Retrieve full verification analysis
- `GET /api/verification/{file_id}/report` — Download formatted PDF verification report
- `GET /api/dashboard` — Dashboard metrics, risk distribution, and recent activity
- `GET /api/analytics` — Monthly volume, document categories, risk trends, and top indicators
- `DELETE /api/verification/{file_id}` — Delete verification record, uploaded file, and report


---

## Production Deployment (Render Backend + Vercel Frontend)

### 1. Deploy Backend on Render

1. Push the `DocTrust-2027` repository to GitHub (`.gitignore` excludes `backend/.env`, `venv/`, `node_modules/`, `*.db`, and runtime uploads/reports).
2. In **Render Dashboard** -> **New +** -> **Blueprint** (uses `render.yaml`) or **Web Service**:
   - **Root Directory:** `backend` (or `DocTrust-2027/backend` if repo root is one level above)
   - **Runtime:** Python 3 (`PYTHON_VERSION=3.11.11`)
   - **Build Command:** `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
3. Set Environment Variables on Render:
   - `GEMINI_API_KEY` = your Google Gemini API key
   - `GEMINI_MODEL` = `gemini-2.5-flash`
   - `ALLOWED_ORIGIN_REGEX` = `^https://.*\.vercel\.app$`
   - `ALLOWED_ORIGINS` = `https://your-vercel-domain.vercel.app`
   - *(Optional for persistent SQLite storage across redeploys)* Attach a Render Persistent Disk mounted at `/var/data` and set `DATA_DIR=/var/data`.
4. Copy the deployed Render URL (e.g. `https://doctrust-2027-api.onrender.com`).

> **Note on Render Plans:** `easyocr` + `torch` require ~500 MB+ RAM during OCR execution; Render **Starter** (or **Standard**) is recommended over the 512 MB Free tier if you process image/scanned PDF OCR in production.

### 2. Deploy Frontend on Vercel

1. In **Vercel Dashboard** -> **Add New Project** -> import your GitHub repo.
2. Set **Root Directory** to `frontend` (or `DocTrust-2027/frontend`).
3. Framework Preset: **Vite** (`Build Command`: `npm run build`, `Output Directory`: `dist`).
4. Add Environment Variable:
   - `VITE_API_URL` = `https://your-doctrust-backend.onrender.com` *(no trailing slash needed)*
5. Deploy. `frontend/vercel.json` automatically rewrites SPA routes (`/verify`, `/history`, `/results/*`, `/analytics`, `/settings`) to `/index.html`.
