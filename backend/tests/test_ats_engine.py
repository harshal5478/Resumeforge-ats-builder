from fastapi.testclient import TestClient
from app.main import SAMPLE_JD, SAMPLE_RESUME, app
from app.exporter import generate_docx_bytes, generate_pdf_bytes
from app.parser import extract_text_from_bytes, parse_resume_text

client = TestClient(app)


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_tailor_improves_score_and_passes_online_tests():
    res = client.post(
        "/api/tailor",
        json={
            "resume_text": SAMPLE_RESUME,
            "job_description": SAMPLE_JD,
            "provider": "offline",
            "allow_skill_suggestions": True,
        },
    )
    assert res.status_code == 200
    data = res.json()

    orig_score = data["original_report"]["overall_score"]
    tailored_score = data["tailored_report"]["overall_score"]
    assert tailored_score > orig_score, f"Expected tailored ({tailored_score}) > original ({orig_score})"
    assert tailored_score >= 80
    assert data["tailored_report"]["passed_all_online_tests"] is True
    assert len(data["changes"]) >= 3
    assert "Senior Backend Python Engineer" in data["tailored_resume"]["headline"]

    # Ensure weak phrases and first-person pronouns were cleaned
    tailored_lower = data["tailored_text"].lower()
    assert "responsible for" not in tailored_lower
    assert "worked on" not in tailored_lower
    assert " i am " not in f" {tailored_lower} "


def test_pdf_and_docx_roundtrip_export_and_parse():
    import io
    from pypdf import PdfReader

    parsed = parse_resume_text(SAMPLE_RESUME)
    pdf_bytes = generate_pdf_bytes(parsed)
    docx_bytes = generate_docx_bytes(parsed)

    assert len(pdf_bytes) > 1000
    assert len(docx_bytes) > 5000
    assert len(PdfReader(io.BytesIO(pdf_bytes)).pages) == 1

    pdf_text = extract_text_from_bytes("resume.pdf", pdf_bytes)
    docx_text = extract_text_from_bytes("resume.docx", docx_bytes)

    assert "Alex Rivera" in pdf_text
    assert "FinPulse Technologies" in pdf_text
    assert "Alex Rivera" in docx_text
    assert "FinPulse Technologies" in docx_text


def test_parse_file_endpoint_with_docx_and_pdf():
    parsed = parse_resume_text(SAMPLE_RESUME)
    docx_bytes = generate_docx_bytes(parsed)
    pdf_bytes = generate_pdf_bytes(parsed)

    res_docx = client.post(
        "/api/parse-file",
        files={"file": ("alex_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res_docx.status_code == 200
    body_docx = res_docx.json()
    assert body_docx["parsed_resume"]["contact"]["email"] == "alex.rivera@email.com"
    assert len(body_docx["parsed_resume"]["experience"]) >= 2

    res_pdf = client.post(
        "/api/parse-file",
        files={"file": ("alex_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert res_pdf.status_code == 200
    assert "Alex Rivera" in res_pdf.json()["resume_text"]


def test_rescore_edited_resume():
    parsed = parse_resume_text(SAMPLE_RESUME)
    parsed.skills.extend(["FastAPI", "Redis", "Kubernetes"])
    res = client.post(
        "/api/rescore",
        json={"resume": parsed.model_dump(), "job_description": SAMPLE_JD},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["report"]["overall_score"] >= 75
    assert "FastAPI" in body["report"]["matched_skills"]


def test_naukri_jd_and_internship_prose_resume():
    older_resume = """Harshal Shinde
harshal@email.com | +91 9876543210 | Pune, India | linkedin.com/in/harshalshinde

TECHNICAL SKILLS
Python, Flask, MySQL, SQLAlchemy, HTML, CSS

PROJECTS
Created inventory management web app: using Python and Flask, connected to a MySQL database with SQLAlchemy.
Core features include a secure admin login, a product catalog to manage items with details and images, and the ability to track each product's cost and selling price.
Intelligent IRS System - IoT Project:-Worked on an IoT-based IRS system with focus on embedded programming, hardware assembly, and basic cloud-based monitoring.

INTERNSHIP
Software Developer Intern - Tantrata Solution Pvt Ltd Sinhagad Road Pune | June-July 2025
- Gained hands-on experience in web development, building websites and backend APIs.

EDUCATION
B.E. in Computer Engineering | Savitribai Phule Pune University | 2022 - 2026
"""
    naukri_jd = """source. Note details, content, and availability are subject to change. Applicants are advised to confirm the latest information directly on the company website before applying.
Role: Data Engineer
Industry Type: Management Consulting
Department: Engineering - Software & QA
Employment Type: Full Time, Permanent
Role Category: Software Development
Education
UG: Any Graduate
PG: Any Postgraduate
Key Skills
algorithmsazureazure databricksbig datacompliance data pipelinesdata processingdata securitydata storagedata structuresdata systemdatabricks hadoopprogrammingpysparkpythonpython programmingsoftware designspark
"""
    res = client.post(
        "/api/tailor",
        json={
            "resume_text": older_resume,
            "job_description": naukri_jd,
            "provider": "offline",
            "allow_skill_suggestions": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["jd_analysis"]["target_role"] == "Data Engineer"
    assert "Databricks" in data["jd_analysis"]["required_skills"]
    assert "PySpark" in data["jd_analysis"]["required_skills"]
    assert "Azure" in data["jd_analysis"]["required_skills"]
    assert len(data["tailored_resume"]["experience"]) == 1
    assert len(data["tailored_resume"]["projects"]) == 2
    assert len(data["tailored_resume"]["education"]) == 1
    assert data["tailored_resume"]["headline"].startswith("Data Engineer")
    assert len(data["changes"]) >= 4
    assert data["tailored_report"]["overall_score"] > data["original_report"]["overall_score"]
    assert data["tailored_report"]["overall_score"] >= 78


def test_root_serves_frontend_or_fallback_and_docs():
    res_root = client.get("/")
    assert res_root.status_code == 200
    assert "text/html" in res_root.headers["content-type"]

    res_docs = client.get("/docs")
    assert res_docs.status_code == 200

    res_404 = client.get("/api/nonexistent-route")
    assert res_404.status_code == 404
