# AI Resume — Resume Parser & Intelligent Job Matcher

A complete full-stack web application that parses candidate resumes (PDF, DOCX, TXT, or pasted text), extracts structured profile information, evaluates fit against any job description with a multi-factor similarity score, identifies matching and missing skills, suggests prioritized skills to learn with an interactive score simulator, and presents results in a modern analytics dashboard.

Open https://ai-resume-b1af-sage.vercel.app/ in your browser.

## Features

- **Resume Upload & Structured Extraction**: Upload `.pdf`, `.docx`, or `.txt` resumes (or paste text) to extract contact details, summary, categorized skills, work experience timeline, education, projects, and certifications.
- **Job Description Analyzer**: Paste a job description or upload a JD file to extract required vs. preferred skills, seniority level, minimum years of experience, and responsibilities.
- **Multi-Factor Similarity Scoring (0–100%)**:
  - **Skill Alignment (45%)** — Weighted required (2×) and preferred (1×) skill overlap with canonical alias normalization (e.g., `React.js` → `React`, `Postgres` → `PostgreSQL`).
  - **Semantic Fit (30%)** — Cosine similarity via Gemini embeddings in AI mode or TF-IDF (unigram + bigram) in Local NLP mode.
  - **Experience Alignment (15%)** & **Qualifications (10%)**.
- **Skill Gap Matrix & Learning Roadmap**: Visualizes matched vs. missing required/preferred skills, estimates score boost per missing skill, suggests learning topics and portfolio project ideas, and provides an interactive **What-If Score Simulator**.
- **Dual AI + Zero-Key Local NLP Mode**: Works out-of-the-box with zero external API keys using the built-in Local NLP engine, or unlock deep Gemini LLM extraction and embeddings by adding `GEMINI_API_KEY` in `.env` or via the in-app **AI Engine** settings modal.
- **Match History & Multi-Role Comparison**: SQLite persistence for comparing one resume across multiple target job descriptions.

## Quick Start

### 1. Backend (FastAPI)

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm run dev
```
