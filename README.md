# ResumeForge AI — Automatic Resume Tailoring & Online ATS Scorer

Automatically tailor an existing resume (`.pdf`, `.docx`, or `.txt`) to any target Job Description, verify that it passes simulated online ATS & resume checkers with an overall 0–100 score, inspect a before/after diff, edit inline with live re-scoring, and export clean ATS-friendly `.pdf` and `.docx` files.

## Features
- **Resume Upload & Smart Section Parsing**: Supports PDF (`pdfplumber` + `pypdf`), Word (`.docx`), and plain text resumes.
- **Hybrid Tailoring Engine**:
  - **AI Mode**: Optional Google Gemini (`GEMINI_API_KEY`) or OpenAI (`OPENAI_API_KEY`) contextual rewriting.
  - **Built-in Offline ATS Engine**: Zero-API-key deterministic NLP engine that aligns headlines, rewrites summaries, strengthens action verbs, strips weak/first-person phrasing, prioritizes JD-relevant skills and bullets, and flags missing skills honestly without fabricating experience.
- **Online Resume & ATS Testing Suite (0–100 Score)**:
  - **Workday / Greenhouse Parser Test** (contact info, standard headings, dates, ATS-safe layout)
  - **Jobscan Keyword Match Test** (required/preferred skills, role alignment, domain keywords)
  - **ResumeWorded Impact Audit** (quantified metrics ratio, strong action verb leads, zero clichés)
  - **Readability & Tone Checker** (word count, bullet conciseness, zero first-person pronouns)
  - **Recruiter 6-Second Scan** (top-third headline, summary, and skills signal)
- **Before vs. After Diff & Live Editor**: Review every change made and tweak bullets/skills with instant re-scoring.
- **ATS-Friendly Export**: Download clean single-column `.pdf` and `.docx` documents.

## Running Locally
1. **Backend**:
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend**:
   ```powershell
   cd frontend
   npm run dev
   ```
   Or run both with `.\start.ps1`.
