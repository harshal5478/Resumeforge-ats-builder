import copy
import io
from xml.sax.saxutils import escape
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import ResumeData


def _add_bottom_border(paragraph) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "1E3A8A")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _add_section_heading_docx(doc: Document, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(7)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(title.upper())
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(10.5)
    run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    _add_bottom_border(p)


def _add_right_tab_header_docx(
    doc: Document, left_bold: str, left_sub: str, right_text: str, content_width_in: float = 7.4
) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3.5)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.tab_stops.add_tab_stop(Inches(content_width_in), WD_TAB_ALIGNMENT.RIGHT)

    r_b = p.add_run(left_bold)
    r_b.bold = True
    r_b.font.size = Pt(10)
    r_b.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    if left_sub:
        r_s = p.add_run(f" — {left_sub}")
        r_s.font.size = Pt(9.8)
        r_s.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    if right_text:
        r_r = p.add_run(f"\t{right_text}")
        r_r.italic = True
        r_r.font.size = Pt(9.3)
        r_r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)


def generate_docx_bytes(resume: ResumeData) -> bytes:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.45)
        section.bottom_margin = Inches(0.45)
        section.left_margin = Inches(0.55)
        section.right_margin = Inches(0.55)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.8)
    style.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    # Name Header
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_after = Pt(1)
    r_name = p_name.add_run(resume.contact.name or "Candidate Name")
    r_name.bold = True
    r_name.font.size = Pt(16.5)
    r_name.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    if resume.headline:
        p_hl = doc.add_paragraph()
        p_hl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_hl.paragraph_format.space_after = Pt(1.5)
        r_hl = p_hl.add_run(resume.headline)
        r_hl.bold = True
        r_hl.font.size = Pt(10)
        r_hl.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    c = resume.contact
    contact_bits = [b for b in [c.email, c.phone, c.location, c.linkedin, c.github, c.portfolio] if b]
    if contact_bits:
        p_contact = doc.add_paragraph()
        p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_contact.paragraph_format.space_after = Pt(4)
        r_c = p_contact.add_run("  •  ".join(contact_bits))
        r_c.font.size = Pt(9)
        r_c.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    if resume.summary:
        _add_section_heading_docx(doc, "Professional Summary")
        p_sum = doc.add_paragraph(resume.summary.strip())
        p_sum.paragraph_format.space_after = Pt(2)

    if resume.skills:
        _add_section_heading_docx(doc, "Technical Skills")
        p_sk = doc.add_paragraph()
        p_sk.paragraph_format.space_after = Pt(2)
        r_lbl = p_sk.add_run("Core Stack & Competencies: ")
        r_lbl.bold = True
        p_sk.add_run(", ".join(resume.skills))

    if resume.experience:
        _add_section_heading_docx(doc, "Work Experience")
        for exp in resume.experience:
            sub = " | ".join(b for b in [exp.company, exp.location] if b)
            _add_right_tab_header_docx(doc, exp.role, sub, exp.dates)
            for bullet in exp.bullets:
                pb = doc.add_paragraph(style="List Bullet")
                pb.paragraph_format.space_before = Pt(0)
                pb.paragraph_format.space_after = Pt(1.5)
                pb.add_run(bullet.strip())

    if resume.projects:
        _add_section_heading_docx(doc, "Key Projects")
        for proj in resume.projects:
            _add_right_tab_header_docx(doc, proj.name, proj.tech_stack, proj.dates)
            for bullet in proj.bullets:
                pb = doc.add_paragraph(style="List Bullet")
                pb.paragraph_format.space_before = Pt(0)
                pb.paragraph_format.space_after = Pt(1.5)
                pb.add_run(bullet.strip())

    if resume.education:
        _add_section_heading_docx(doc, "Education")
        for edu in resume.education:
            sub = " | ".join(b for b in [edu.institution, edu.details] if b)
            _add_right_tab_header_docx(doc, edu.degree, sub, edu.dates)

    if resume.certifications:
        _add_section_heading_docx(doc, "Certifications")
        for cert in resume.certifications:
            pb = doc.add_paragraph(style="List Bullet")
            pb.paragraph_format.space_before = Pt(0)
            pb.paragraph_format.space_after = Pt(1.5)
            pb.add_run(cert)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _render_pdf_with_scale(
    resume: ResumeData,
    body_size: float,
    margin_in: float,
    sec_before: float,
    bullet_after: float,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=margin_in * inch,
        rightMargin=margin_in * inch,
        topMargin=(margin_in - 0.05) * inch,
        bottomMargin=(margin_in - 0.05) * inch,
    )
    content_width = LETTER[0] - 2 * margin_in * inch

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "ResumeName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=body_size + 7.5,
        leading=body_size + 10.5,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
    )
    headline_style = ParagraphStyle(
        "ResumeHeadline",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=body_size + 0.5,
        leading=body_size + 3,
        alignment=1,
        textColor=colors.HexColor("#1E3A8A"),
    )
    contact_style = ParagraphStyle(
        "ResumeContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=max(7.8, body_size - 0.7),
        leading=body_size + 1.8,
        alignment=1,
        textColor=colors.HexColor("#475569"),
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=body_size + 0.8,
        leading=body_size + 3.2,
        spaceBefore=sec_before,
        spaceAfter=1.5,
        textColor=colors.HexColor("#1E3A8A"),
    )
    body_style = ParagraphStyle(
        "ResumeBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=body_size,
        leading=body_size + 3.1,
        textColor=colors.HexColor("#1F2937"),
    )
    role_left_style = ParagraphStyle(
        "RoleHeaderLeft",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=body_size + 0.2,
        leading=body_size + 3.0,
        textColor=colors.HexColor("#0F172A"),
    )
    role_right_style = ParagraphStyle(
        "RoleHeaderRight",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=max(7.8, body_size - 0.4),
        leading=body_size + 3.0,
        alignment=2,
        textColor=colors.HexColor("#475569"),
    )
    bullet_style = ParagraphStyle(
        "ResumeBullet",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=body_size,
        leading=body_size + 2.9,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=bullet_after,
        textColor=colors.HexColor("#1F2937"),
    )

    story = []
    story.append(Paragraph(escape(resume.contact.name or "Candidate Name"), name_style))
    if resume.headline:
        story.append(Paragraph(escape(resume.headline), headline_style))
    c = resume.contact
    contact_bits = [b for b in [c.email, c.phone, c.location, c.linkedin, c.github, c.portfolio] if b]
    if contact_bits:
        story.append(Paragraph(escape("  •  ".join(contact_bits)), contact_style))
    story.append(Spacer(1, 3))

    def add_section(title: str) -> None:
        story.append(Paragraph(escape(title.upper()), section_style))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#1E3A8A"), spaceAfter=3))

    def add_split_header(left_bold: str, left_sub: str, right_txt: str) -> None:
        left_html = f"<b>{escape(left_bold)}</b>" + (f" &mdash; {escape(left_sub)}" if left_sub else "")
        tbl = Table(
            [[Paragraph(left_html, role_left_style), Paragraph(escape(right_txt), role_right_style)]],
            colWidths=[content_width * 0.74, content_width * 0.26],
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
                    ("VALIGN", (0, 0), (-1, -1), "BASELINE"),
                ]
            )
        )
        story.append(tbl)

    if resume.summary:
        add_section("Professional Summary")
        story.append(Paragraph(escape(resume.summary.strip()), body_style))

    if resume.skills:
        add_section("Technical Skills")
        skills_html = f"<b>Core Stack &amp; Competencies:</b> {escape(', '.join(resume.skills))}"
        story.append(Paragraph(skills_html, body_style))

    if resume.experience:
        add_section("Work Experience")
        for exp in resume.experience:
            sub = " | ".join(b for b in [exp.company, exp.location] if b)
            add_split_header(exp.role, sub, exp.dates)
            for b in exp.bullets:
                story.append(Paragraph(f"&bull; {escape(b.strip())}", bullet_style))

    if resume.projects:
        add_section("Key Projects")
        for proj in resume.projects:
            add_split_header(proj.name, proj.tech_stack, proj.dates)
            for b in proj.bullets:
                story.append(Paragraph(f"&bull; {escape(b.strip())}", bullet_style))

    if resume.education:
        add_section("Education")
        for edu in resume.education:
            sub = " | ".join(b for b in [edu.institution, edu.details] if b)
            add_split_header(edu.degree, sub, edu.dates)

    if resume.certifications:
        add_section("Certifications")
        for cert in resume.certifications:
            story.append(Paragraph(f"&bull; {escape(cert)}", bullet_style))

    doc.build(story)
    return buf.getvalue()


def generate_pdf_bytes(resume: ResumeData) -> bytes:
    """Render a strictly 1-page professional ATS-friendly PDF resume."""
    presets = [
        (9.5, 0.50, 6.0, 2.0),
        (9.0, 0.44, 4.5, 1.5),
        (8.5, 0.38, 3.5, 1.0),
        (8.0, 0.34, 2.5, 0.8),
    ]
    for body_size, margin_in, sec_before, bullet_after in presets:
        pdf_bytes = _render_pdf_with_scale(resume, body_size, margin_in, sec_before, bullet_after)
        if len(PdfReader(io.BytesIO(pdf_bytes)).pages) == 1:
            return pdf_bytes

    # If an extra-long edited resume still spills onto page 2, trim lower-priority trailing bullets
    trimmed = copy.deepcopy(resume)
    for _ in range(12):
        if trimmed.certifications:
            trimmed.certifications.pop()
        elif trimmed.projects and len(trimmed.projects[-1].bullets) > 1:
            trimmed.projects[-1].bullets.pop()
        elif trimmed.experience and len(trimmed.experience[-1].bullets) > 2:
            trimmed.experience[-1].bullets.pop()
        else:
            break
        pdf_bytes = _render_pdf_with_scale(trimmed, 8.2, 0.35, 3.0, 1.0)
        if len(PdfReader(io.BytesIO(pdf_bytes)).pages) == 1:
            return pdf_bytes

    return _render_pdf_with_scale(trimmed, 8.0, 0.34, 2.5, 0.8)
