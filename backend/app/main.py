import re
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from .exporter import generate_docx_bytes, generate_pdf_bytes
from .jd_analyzer import analyze_job_description
from .models import AnalyzeRequest, AnalyzeResponse, ExportRequest, RescoreRequest, TailorRequest, TailorResponse
from .parser import extract_text_from_bytes, parse_resume_text, resume_to_text
from .scorer import evaluate_resume
from .tailor import tailor_resume_hybrid

app = FastAPI(
    title="ResumeForge AI — Automatic Resume Tailoring & ATS Scorer",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SAMPLE_RESUME = """Alex Rivera
alex.rivera@email.com | (555) 234-8910 | Austin, TX | linkedin.com/in/alexrivera | github.com/arivera

SUMMARY
I am a software engineer with 4 years of experience working on backend web applications and APIs. Responsible for building services and helping my team deliver features.

SKILLS
Python, JavaScript, SQL, Git, HTML, CSS, React, Flask, Docker

EXPERIENCE
Software Engineer | FinPulse Technologies | Jan 2022 - Present
- Responsible for building REST API endpoints in Python and Flask serving 50,000+ monthly active users.
- Worked on migrating legacy SQL queries to PostgreSQL, cutting average API latency by 35%.
- Helped with setting up Docker containers and GitHub Actions CI/CD pipelines for automated deployments.
- Collaborated with frontend engineers on React dashboards and unit testing with pytest.

Junior Developer | CloudNest Labs | Jun 2020 - Dec 2021
- Worked on building internal reporting tools using Python and JavaScript.
- Assisted with writing automated tests and fixing production bugs across 12 microservices.
- Maintained AWS EC2 and S3 deployments for client data pipelines.

EDUCATION
B.S. in Computer Science | University of Texas at Austin | 2020
"""

SAMPLE_JD = """Job Title: Senior Backend Python Engineer
Company: ScaleFlow AI

About the Role:
We are looking for a Senior Backend Python Engineer to architect and scale high-throughput REST APIs, microservices, and LLM-powered workflows.

Requirements:
- 3+ years of production experience with Python, FastAPI or Flask, and PostgreSQL
- Strong experience designing REST APIs, Microservices, and distributed systems
- Hands-on experience with Docker, CI/CD (GitHub Actions), and AWS (EC2, S3, Lambda)
- Proficiency in writing automated tests using pytest and maintaining high code quality
- Strong cross-functional collaboration, problem-solving, and ownership skills

Preferred Qualifications:
- Experience with Redis caching, Kubernetes, or TypeScript / React
- Exposure to Generative AI, RAG pipelines, or OpenAI / Gemini APIs
"""


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ResumeForge ATS Backend"}


@app.get("/api/samples")
def get_samples():
    return {"resume_text": SAMPLE_RESUME, "job_description": SAMPLE_JD}


@app.post("/api/parse-file")
async def parse_resume_file(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    text = extract_text_from_bytes(file.filename or "resume.txt", content)
    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Could not extract readable text from file. If this is a scanned image PDF, please paste the text directly.",
        )
    parsed = parse_resume_text(text)
    return {"filename": file.filename, "resume_text": text, "parsed_resume": parsed}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze_resume_endpoint(req: AnalyzeRequest):
    if not req.resume_text.strip() or not req.job_description.strip():
        raise HTTPException(status_code=400, detail="Both resume_text and job_description are required.")
    jd = analyze_job_description(req.job_description)
    parsed = parse_resume_text(req.resume_text)
    report = evaluate_resume(parsed, jd, raw_override=req.resume_text)
    return AnalyzeResponse(jd_analysis=jd, parsed_resume=parsed, report=report)


@app.post("/api/tailor", response_model=TailorResponse)
async def tailor_resume_endpoint(req: TailorRequest):
    if not req.resume_text.strip() or not req.job_description.strip():
        raise HTTPException(status_code=400, detail="Both resume_text and job_description are required.")

    jd = analyze_job_description(req.job_description)
    original_resume = parse_resume_text(req.resume_text)
    original_report = evaluate_resume(original_resume, jd, raw_override=req.resume_text)

    tailored_resume, changes, honest_gaps, engine_used = await tailor_resume_hybrid(
        original=original_resume,
        jd_text=req.job_description,
        jd=jd,
        provider=req.provider,
        api_key=req.api_key,
        model_name=req.model_name,
        allow_skill_suggestions=req.allow_skill_suggestions,
    )

    tailored_text = resume_to_text(tailored_resume)
    tailored_report = evaluate_resume(tailored_resume, jd, raw_override=tailored_text)

    return TailorResponse(
        engine_used=engine_used,
        jd_analysis=jd,
        original_resume=original_resume,
        tailored_resume=tailored_resume,
        original_text=req.resume_text.strip(),
        tailored_text=tailored_text,
        original_report=original_report,
        tailored_report=tailored_report,
        score_delta=tailored_report.overall_score - original_report.overall_score,
        changes=changes,
        honest_gap_notes=honest_gaps,
    )


@app.post("/api/rescore")
def rescore_edited_resume(req: RescoreRequest):
    jd = analyze_job_description(req.job_description)
    text = resume_to_text(req.resume)
    report = evaluate_resume(req.resume, jd, raw_override=text)
    return {"tailored_text": text, "report": report}


@app.post("/api/export/docx")
def export_docx(req: ExportRequest):
    data = generate_docx_bytes(req.resume)
    safe_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", req.filename_prefix) or "tailored_resume"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.docx"'},
    )


@app.post("/api/export/pdf")
def export_pdf(req: ExportRequest):
    data = generate_pdf_bytes(req.resume)
    safe_name = re.sub(r"[^a-zA-Z0-9_\-]", "_", req.filename_prefix) or "tailored_resume"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if (FRONTEND_DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str):
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="API route not found")

    if FRONTEND_DIST_DIR.is_dir():
        target = (FRONTEND_DIST_DIR / full_path).resolve()
        if full_path and target.is_file() and str(target).startswith(str(FRONTEND_DIST_DIR.resolve())):
            return FileResponse(str(target))
        index_file = FRONTEND_DIST_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))

    return HTMLResponse(
        status_code=200,
        content="""
        <html>
          <body style="font-family: system-ui, sans-serif; background:#0f172a; color:#f8fafc; padding:40px; max-width:720px; margin:auto;">
            <h2>ResumeForge AI Backend is Live</h2>
            <p>The API is running at <code>/api/health</code> and <code>/docs</code>, but the React frontend bundle (<code>frontend/dist</code>) has not been built on this server yet.</p>
            <p>In Render Dashboard → <b>Settings → Build Command</b>, set:</p>
            <pre style="background:#1e293b; padding:14px; border-radius:8px; overflow:auto;">pip install -r backend/requirements.txt && npm --prefix frontend install && npm --prefix frontend run build</pre>
            <p>Then click <b>Manual Deploy → Clear build cache &amp; deploy</b>.</p>
          </body>
        </html>
        """,
    )
