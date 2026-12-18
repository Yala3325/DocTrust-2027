# GovTrust 2027

### An Explainable Multi-Agent AI Framework for Intelligent Government Document Verification with LLM-Assisted Fraud Intelligence

*(Upgraded from DocTrust 2027 while preserving the existing repository, deployment configuration, and database compatibility.)*

> **Preliminary Assessment Disclaimer:** GovTrust 2027 performs automated OCR, rule-based checks, RAG-assisted reasoning, and LLM fraud intelligence as preliminary risk indicators only. It does **not** perform live official government registry verification (UIDAI, Income Tax/NSDL, Passport Seva, Parivahan/Sarathi, DigiLocker, or e-District) and does not independently establish document authenticity or fraud.

---

## Supported Government & Academic Documents

1. **Aadhaar Card** (12-digit validation, non-0/1 start check, mathematical Verhoeff checksum)
2. **PAN Card** (`[A-Z]{5}[0-9]{4}[A-Z]` structure and 4th-character holder entity code validation)
3. **Passport** (`[A-Z][0-9]{7}` format, MRZ `P<` detection, issue/expiry date order validation)
4. **Driving Licence** (State-RTO-Year-Serial structure, address & validity timeline validation)
5. **Educational Certificates** (student/institution/roll/CGPA/percentage bounds & timeline checks)
6. **Income Certificates** (revenue officer designation, monetary bounds, issue/validity & address checks)

---

## Exact Six-Agent LangGraph Architecture

1. **Document Acquisition Agent** (`backend/agents/document_acquisition_agent.py`)
   - Accepts PDF, JPG, JPEG, PNG, and TXT files (max 10 MB), validates signature & size, computes SHA-256, generates UUID, and stores safely.
2. **OCR and Text Extraction Agent** (`backend/agents/ocr_extraction_agent.py`)
   - Extracts text using PyMuPDF (`fitz`) with EasyOCR fallback for scanned pages/images, cleans whitespace/control chars, and detects extraction issues.
3. **Information Extraction Agent** (`backend/agents/information_extraction_agent.py`)
   - Uses Google Gemini (`google-genai`) to classify document category and structure extracted JSON fields (`names`, `dates`, `addresses`, `document_identifiers`, `amounts`, `issuing_authorities`) plus missing fields.
4. **Rule Validation Agent** (`backend/agents/rule_validation_agent.py`)
   - Executes deterministic mandatory field checks, Aadhaar Verhoeff checksums, PAN/Passport/DL regex checks, temporal ordering, and numeric/grade scale bounds.
5. **Consistency and Fraud Intelligence Agent** (`backend/agents/consistency_fraud_agent.py`)
   - Retrieves category-relevant validation rules and fraud patterns from the separate RAG knowledge base (`backend/knowledge_base/gov_document_rules.json` via `backend/services/rag_service.py`), computes real historical database baselines when available, and runs Gemini LLM reasoning to calculate a 0–100 risk score (`LOW`, `MEDIUM`, `HIGH`).
6. **Explainable Decision Generation Agent** (`backend/agents/explainable_decision_agent.py`)
   - Combines outputs from Agents 1–5 into the final decision (`APPROVED_LOW_RISK`, `REVIEW_RECOMMENDED`, `ESCALATE_HIGH_RISK`), evidence-backed explanation, reviewer recommendations, and downloadable ReportLab PDF report.

Architecture sources:
- Mermaid diagram source: `docs/architecture.mmd`
- Vector SaaS diagram: `docs/GovTrust_2027_System_Architecture.svg`

---

## Local Setup & Execution (Windows PowerShell / CMD)

### Backend

```powershell
cd DocTrust-2027\backend
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Configure `backend/.env` (never commit secrets):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ALLOWED_ORIGIN_REGEX=^https://.*\.vercel\.app$
MAX_FILE_SIZE_MB=10
# Optional PostgreSQL URL for production (defaults to SQLite doctrust.db):
# DATABASE_URL=postgresql+psycopg2://user:password@host:5432/govtrust
```

### Frontend

```powershell
cd DocTrust-2027\frontend
npm install
npm run dev
```

- **Frontend:** http://localhost:5173
- **Backend API:** http://127.0.0.1:8000
- **Swagger Docs:** http://127.0.0.1:8000/docs

---

## Deployment Preservation (Vercel + Render)

- **Frontend (Vercel):** Uses `frontend/vercel.json` SPA rewrites and reads `VITE_API_BASE_URL` (with `VITE_API_URL` fallback preserved). Root Directory: `DocTrust-2027/frontend`.
- **Backend (Render):** Uses `uvicorn main:app --host 0.0.0.0 --port $PORT`, `Root Directory: DocTrust-2027/backend`, Python `3.11.11`, and supports both SQLite (`DATA_DIR`) and PostgreSQL (`DATABASE_URL`).
