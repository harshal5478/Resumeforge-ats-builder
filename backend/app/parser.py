import io
import re
from typing import Dict, List, Tuple
import pdfplumber
from pypdf import PdfReader
from docx import Document

from .models import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    ResumeData,
)
from .jd_analyzer import extract_skills_from_text

SECTION_PATTERNS: Dict[str, List[str]] = {
    "summary": [
        r"^(?:professional\s+)?summary$",
        r"^(?:career\s+)?objective$",
        r"^profile$",
        r"^about\s+me$",
        r"^executive\s+summary$",
    ],
    "skills": [
        r"^(?:technical\s+|key\s+|core\s+|programming\s+)?skills(?:\s+summary)?$",
        r"^core\s+competencies$",
        r"^technologies(?:\s*(?:&|and)\s*tools)?$",
        r"^tech\s+stack$",
        r"^(?:skills|tools)\s*(?:&|and)\s*(?:tools|technologies|expertise)$",
        r"^programming\s+languages?$",
    ],
    "experience": [
        r"^(?:work\s+|professional\s+|relevant\s+)?experience$",
        r"^internships?(?:\s+experience)?$",
        r"^(?:work\s+)?experience\s*(?:&|and)\s*internships?$",
        r"^employment(?:\s+history)?$",
        r"^career\s+history$",
        r"^work\s+history$",
        r"^industrial\s+training$",
    ],
    "projects": [
        r"^(?:key\s+|selected\s+|personal\s+|academic\s+|major\s+|technical\s+)?projects?$",
    ],
    "education": [
        r"^education(?:\s*(?:&|and)\s*training|\s+details)?$",
        r"^educational?\s+qualifications?$",
        r"^academic\s+(?:background|qualifications?|details)$",
        r"^academics?$",
        r"^qualifications?$",
    ],
    "certifications": [
        r"^(?:courses?\s*(?:&|and)\s*)?certifications?(?:\s*(?:&|and)\s*licenses?)?$",
        r"^awards?(?:\s*(?:&|and)\s*certifications?)?$",
        r"^licenses?\s*(?:&|and)\s*certifications?$",
        r"^certificates?$",
        r"^achievements?$",
    ],
}

MONTH_PAT = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_RANGE_RE = re.compile(
    rf"(?:({MONTH_PAT}\.?(?:\s+\d{{4}})?|(?:19|20)\d{{2}})\s*[-–—to]+\s*({MONTH_PAT}\.?\s+\d{{4}}|(?:19|20)\d{{2}}|Present|Current|Now))",
    re.IGNORECASE,
)


def _normalize_extracted_text(text: str) -> str:
    # Normalize common PDF private-use/unicode bullet glyphs into '- '
    lines: List[str] = []
    for raw in text.splitlines():
        ln = re.sub(r"^\s*[\uf0b7\uf0a7\uf0d8\u2022\u25cf\u25cb\u25aa\u25ab\u25e6\u27a2\u27a4\u25ba\u25b8❖➢●○▪]+\s*", "- ", raw)
        # Strip remaining private-use glyphs or box drawing symbols
        ln = re.sub(r"[\ue000-\uf8ff┌┐└┘│─═║╔╗╚╝★☆❖◆▶►➢]", " ", ln)
        ln = re.sub(r"[ \t]{2,}", " ", ln).rstrip()
        if ln.strip():
            lines.append(ln)
    return "\n".join(lines).strip()


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        text_parts: List[str] = []
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages:
                    t = page.extract_text(layout=False) or ""
                    if t.strip():
                        text_parts.append(t)
        except Exception:
            text_parts = []

        if not "".join(text_parts).strip():
            reader = PdfReader(io.BytesIO(content))
            for page in reader.pages:
                t = page.extract_text() or ""
                if t.strip():
                    text_parts.append(t)
        return _normalize_extracted_text("\n".join(text_parts))

    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(content))
        lines: List[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                lines.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_text:
                    lines.append(row_text)
        return _normalize_extracted_text("\n".join(lines))

    # Fallback: plain text / markdown
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return _normalize_extracted_text(content.decode(encoding))
        except UnicodeDecodeError:
            continue
    return _normalize_extracted_text(content.decode("utf-8", errors="ignore"))


def _detect_section_header(line: str) -> str:
    cleaned = re.sub(r"[:\|_\-=]+$", "", line.strip()).strip()
    cleaned = re.sub(r"^[#\*]+\s*", "", cleaned).strip()
    if len(cleaned) > 45:
        return ""
    lower = cleaned.lower()
    for section, patterns in SECTION_PATTERNS.items():
        for pat in patterns:
            if re.match(pat, lower):
                return section
    return ""


def _parse_contact(header_lines: List[str], full_text: str) -> Tuple[ContactInfo, str]:
    joined_header = "\n".join(header_lines)
    email_m = re.search(r"[\w.\-+]+@[\w\-]+\.[\w.\-]+", full_text)
    phone_m = re.search(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3}\)?[\s\-.]?)?\d{3}[\s\-.]?\d{4}", joined_header)
    linkedin_m = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-/%]+", full_text, re.IGNORECASE)
    github_m = re.search(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+", full_text, re.IGNORECASE)

    name = ""
    headline = ""
    location = ""
    for ln in header_lines:
        s = ln.strip()
        if not s:
            continue
        # Skip pure contact lines
        if "@" in s or "linkedin.com" in s.lower() or "github.com" in s.lower():
            continue
        if re.search(r"\d{3}[\s\-.]?\d{4}", s) and len(s) < 40:
            continue
        if not name:
            # Take first non-contact line as name if reasonable length
            name = re.sub(r"^[#\*\s]+", "", s).strip()
            if "|" in name:
                parts = [p.strip() for p in name.split("|")]
                name = parts[0]
                if len(parts) > 1 and not headline:
                    headline = parts[1]
            continue
        if not headline and len(s) <= 85 and not re.search(r"^[A-Za-z\s]+,\s*[A-Z]{2}\b", s):
            headline = s
            continue
        if not location and ("," in s and len(s) <= 50):
            location = s

    # Extract location from contact line if separated by |
    if not location:
        for ln in header_lines:
            for part in re.split(r"[\|\•·]", ln):
                p = part.strip()
                if re.match(r"^[A-Za-z\s\.]+,\s*[A-Za-z]{2,15}(?:,\s*[A-Za-z]{2,15})?$", p):
                    location = p
                    break

    return (
        ContactInfo(
            name=name or "Candidate Name",
            email=email_m.group(0) if email_m else "",
            phone=phone_m.group(0).strip() if phone_m else "",
            location=location,
            linkedin=linkedin_m.group(0) if linkedin_m else "",
            github=github_m.group(0) if github_m else "",
        ),
        headline,
    )


def _is_bullet(line: str) -> bool:
    return bool(re.match(r"^\s*(?:[\-\*\•\u2022\u25aa\u25e6\+]|\d+\.)\s+", line))


def _strip_bullet(line: str) -> str:
    return re.sub(r"^\s*(?:[\-\*\•\u2022\u25aa\u25e6\+]|\d+\.)\s+", "", line).strip()


def _looks_like_role_header(ln: str) -> bool:
    if DATE_RANGE_RE.search(ln) or "|" in ln:
        return True
    if (" - " in ln or " — " in ln or " – " in ln) and len(ln) <= 95 and not ln.endswith("."):
        return True
    return False


def _parse_experience_block(lines: List[str]) -> List[ExperienceItem]:
    items: List[ExperienceItem] = []
    current: ExperienceItem | None = None

    for raw in lines:
        ln = raw.strip()
        if not ln:
            continue
        if _is_bullet(ln):
            b = _strip_bullet(ln)
            if current is None:
                current = ExperienceItem(role="Experience", company="", dates="", bullets=[b])
            else:
                current.bullets.append(b)
            continue

        date_m = DATE_RANGE_RE.search(ln)
        if current is None or _looks_like_role_header(ln):
            if current is not None:
                items.append(current)
            dates = date_m.group(0).strip() if date_m else ""
            header_wo_date = DATE_RANGE_RE.sub("", ln).strip(" |–—-,")
            role = header_wo_date
            company = ""
            location = ""

            if "|" in header_wo_date:
                parts = [p.strip() for p in header_wo_date.split("|") if p.strip()]
                role = parts[0] if len(parts) >= 1 else ""
                company = parts[1] if len(parts) >= 2 else ""
                location = parts[2] if len(parts) >= 3 else ""
            elif " at " in header_wo_date.lower():
                parts = re.split(r"\s+at\s+", header_wo_date, maxsplit=1, flags=re.IGNORECASE)
                role, company = parts[0].strip(), parts[1].strip()
            elif " - " in header_wo_date or " — " in header_wo_date or " – " in header_wo_date:
                parts = re.split(r"\s+[–—\-]\s+", header_wo_date, maxsplit=1)
                role = parts[0].strip()
                company = parts[1].strip() if len(parts) > 1 else ""

            current = ExperienceItem(
                role=role or "Software Engineer",
                company=company,
                location=location,
                dates=dates,
                bullets=[],
            )
        else:
            # Prose line belonging to current experience item
            if not current.company and len(ln) <= 65 and not ln.endswith("."):
                date_m2 = DATE_RANGE_RE.search(ln)
                if date_m2 and not current.dates:
                    current.dates = date_m2.group(0).strip()
                    ln = DATE_RANGE_RE.sub("", ln).strip(" |–—-,")
                current.company = ln
            else:
                current.bullets.append(ln)

    if current is not None:
        items.append(current)
    return items


def _parse_projects_block(lines: List[str]) -> List[ProjectItem]:
    items: List[ProjectItem] = []
    current: ProjectItem | None = None
    for raw in lines:
        ln = raw.strip()
        if not ln:
            continue
        if _is_bullet(ln):
            b = _strip_bullet(ln)
            if current is None:
                current = ProjectItem(name="Project", bullets=[b])
            else:
                current.bullets.append(b)
            continue

        # Handle "Project Name:- Description" or "Project Title: description sentence"
        colon_dash = re.match(r"^([^:]{3,75}?)\s*(?::\-|:\s+)\s*(.+)$", ln)
        if colon_dash:
            title_part = colon_dash.group(1).strip()
            desc_part = colon_dash.group(2).strip()
            if current is not None:
                items.append(current)
            # Clean "Created inventory management web app" -> title & bullet
            tech = ""
            if " - " in title_part:
                t_parts = title_part.split(" - ", 1)
                title_part, tech = t_parts[0].strip(), t_parts[1].strip()
            current = ProjectItem(
                name=title_part,
                tech_stack=tech,
                bullets=[desc_part] if desc_part else [],
            )
            continue

        # Short title-like line (or pipe/date header) starts a new project; long prose continues current project
        is_short_header = (len(ln) <= 72 and not ln.endswith(".")) or "|" in ln or DATE_RANGE_RE.search(ln)
        if current is None or is_short_header:
            if current is not None:
                items.append(current)
            date_m = DATE_RANGE_RE.search(ln)
            dates = date_m.group(0).strip() if date_m else ""
            clean = DATE_RANGE_RE.sub("", ln).strip(" |–—-,")
            name = clean
            tech_stack = ""
            if "|" in clean:
                parts = [p.strip() for p in clean.split("|", 1)]
                name, tech_stack = parts[0], parts[1]
            elif "(" in clean and clean.endswith(")"):
                idx = clean.rfind("(")
                name = clean[:idx].strip()
                tech_stack = clean[idx + 1 : -1].strip()
            current = ProjectItem(name=name, tech_stack=tech_stack, dates=dates, bullets=[])
        else:
            # Prose continuation of current project -> turn into bullet(s)
            if current.bullets and not current.bullets[-1].endswith("."):
                current.bullets[-1] = f"{current.bullets[-1]} {ln}".strip()
            else:
                current.bullets.append(ln)

    if current is not None:
        items.append(current)
    return items


def _parse_education_block(lines: List[str]) -> List[EducationItem]:
    items: List[EducationItem] = []
    for raw in lines:
        ln = _strip_bullet(raw.strip())
        if not ln:
            continue
        date_m = DATE_RANGE_RE.search(ln)
        year_m = re.search(r"\b(?:19|20)\d{2}\b", ln)
        dates = date_m.group(0).strip() if date_m else (year_m.group(0) if year_m else "")
        clean = DATE_RANGE_RE.sub("", ln).strip(" |–—-,")
        if "|" in clean:
            parts = [p.strip() for p in clean.split("|") if p.strip()]
            degree = parts[0]
            institution = parts[1] if len(parts) > 1 else ""
            details = " | ".join(parts[2:]) if len(parts) > 2 else ""
            items.append(EducationItem(degree=degree, institution=institution, dates=dates, details=details))
        elif "," in clean and not items:
            parts = [p.strip() for p in clean.split(",", 1)]
            items.append(EducationItem(degree=parts[0], institution=parts[1], dates=dates))
        else:
            if items and not items[-1].institution and len(clean) < 70:
                items[-1].institution = clean
                if dates and not items[-1].dates:
                    items[-1].dates = dates
            else:
                items.append(EducationItem(degree=clean, dates=dates))
    return items


def parse_resume_text(raw_text: str) -> ResumeData:
    lines = raw_text.splitlines()
    header_lines: List[str] = []
    sections: Dict[str, List[str]] = {
        "summary": [],
        "skills": [],
        "experience": [],
        "projects": [],
        "education": [],
        "certifications": [],
    }

    current_section = ""
    for ln in lines:
        sec = _detect_section_header(ln)
        if sec:
            current_section = sec
            continue
        if not current_section:
            header_lines.append(ln)
        else:
            sections[current_section].append(ln)

    contact, headline = _parse_contact(header_lines, raw_text)
    summary = " ".join(ln.strip() for ln in sections["summary"] if ln.strip())

    # Parse skills from skills section + fallback extract from full text
    skills: List[str] = []
    for ln in sections["skills"]:
        cleaned = _strip_bullet(ln.strip())
        # Remove category prefix like "Languages: Python, JS"
        if ":" in cleaned:
            cleaned = cleaned.split(":", 1)[1]
        for token in re.split(r"[,;|•·/]", cleaned):
            t = token.strip()
            if t and len(t) <= 45 and t not in skills:
                skills.append(t)

    # Always merge canonical skills detected anywhere in the resume text
    for det in extract_skills_from_text(raw_text):
        if det.lower() not in {s.lower() for s in skills}:
            skills.append(det)

    experience = _parse_experience_block(sections["experience"])
    projects = _parse_projects_block(sections["projects"])
    education = _parse_education_block(sections["education"])
    certifications = [_strip_bullet(ln.strip()) for ln in sections["certifications"] if ln.strip()]

    # Fallback education detection if section heading was missed
    if not education:
        for ln in raw_text.splitlines():
            if re.search(r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|M\.?Tech|M\.?Sc|Bachelor|Master|University|Diploma)\b", ln, re.IGNORECASE):
                year_m = re.search(r"\b(?:19|20)\d{2}\b", ln)
                education.append(EducationItem(degree=ln.strip(), dates=year_m.group(0) if year_m else ""))
                break

    return ResumeData(
        contact=contact,
        headline=headline,
        summary=summary,
        skills=skills,
        experience=experience,
        projects=projects,
        education=education,
        certifications=certifications,
        raw_text=raw_text.strip(),
    )


def resume_to_text(resume: ResumeData) -> str:
    parts: List[str] = []
    c = resume.contact
    parts.append(c.name or "Candidate Name")
    if resume.headline:
        parts.append(resume.headline)
    contact_bits = [b for b in [c.email, c.phone, c.location, c.linkedin, c.github, c.portfolio] if b]
    if contact_bits:
        parts.append(" | ".join(contact_bits))
    parts.append("")

    if resume.summary:
        parts.append("PROFESSIONAL SUMMARY")
        parts.append(resume.summary.strip())
        parts.append("")

    if resume.skills:
        parts.append("TECHNICAL SKILLS")
        parts.append(", ".join(resume.skills))
        parts.append("")

    if resume.experience:
        parts.append("WORK EXPERIENCE")
        for exp in resume.experience:
            header_bits = [b for b in [exp.role, exp.company, exp.location, exp.dates] if b]
            parts.append(" | ".join(header_bits))
            for b in exp.bullets:
                parts.append(f"- {b.strip()}")
            parts.append("")

    if resume.projects:
        parts.append("PROJECTS")
        for proj in resume.projects:
            header_bits = [b for b in [proj.name, proj.tech_stack, proj.dates] if b]
            parts.append(" | ".join(header_bits))
            for b in proj.bullets:
                parts.append(f"- {b.strip()}")
            parts.append("")

    if resume.education:
        parts.append("EDUCATION")
        for edu in resume.education:
            header_bits = [b for b in [edu.degree, edu.institution, edu.dates, edu.details] if b]
            parts.append(" | ".join(header_bits))
        parts.append("")

    if resume.certifications:
        parts.append("CERTIFICATIONS")
        for cert in resume.certifications:
            parts.append(f"- {cert}")
        parts.append("")

    return "\n".join(parts).strip()
