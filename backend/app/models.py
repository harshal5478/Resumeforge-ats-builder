from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""


class ExperienceItem(BaseModel):
    role: str = ""
    company: str = ""
    location: str = ""
    dates: str = ""
    bullets: List[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    tech_stack: str = ""
    dates: str = ""
    bullets: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str = ""
    institution: str = ""
    dates: str = ""
    details: str = ""


class ResumeData(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    headline: str = ""
    summary: str = ""
    skills: List[str] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    education: List[EducationItem] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    raw_text: str = ""


class JDAnalysis(BaseModel):
    target_role: str = ""
    company: str = ""
    seniority: str = "Mid-Level"
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    action_keywords: List[str] = Field(default_factory=list)
    domain_phrases: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)


class CheckResult(BaseModel):
    id: str
    name: str
    category: Literal["ATS Parsing", "Keyword Match", "Impact & Verbs", "Formatting & Readability"]
    status: Literal["pass", "warn", "fail"]
    score: int
    max_score: int
    message: str
    recommendation: str = ""


class OnlineTestSimulation(BaseModel):
    platform: str
    description: str
    status: Literal["PASS", "BORDERLINE", "FAIL"]
    score: int
    threshold: int
    details: str


class CategoryScore(BaseModel):
    category: str
    score: int
    max_score: int
    percentage: int


class ATSReport(BaseModel):
    overall_score: int
    grade: str
    pass_probability: int
    passed_all_online_tests: bool
    category_scores: List[CategoryScore]
    checks: List[CheckResult]
    online_tests: List[OnlineTestSimulation]
    matched_skills: List[str]
    missing_required_skills: List[str]
    missing_preferred_skills: List[str]
    matched_keywords: List[str]
    missing_keywords: List[str]
    word_count: int
    quantified_bullet_ratio: float
    action_verb_ratio: float
    top_recommendations: List[str]


class SectionChange(BaseModel):
    section: str
    before: str
    after: str
    reason: str


class TailorRequest(BaseModel):
    resume_text: str
    job_description: str
    provider: Literal["auto", "offline", "gemini", "openai"] = "auto"
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    allow_skill_suggestions: bool = True


class TailorResponse(BaseModel):
    engine_used: str
    jd_analysis: JDAnalysis
    original_resume: ResumeData
    tailored_resume: ResumeData
    original_text: str
    tailored_text: str
    original_report: ATSReport
    tailored_report: ATSReport
    score_delta: int
    changes: List[SectionChange]
    honest_gap_notes: List[str]


class AnalyzeRequest(BaseModel):
    resume_text: str
    job_description: str


class AnalyzeResponse(BaseModel):
    jd_analysis: JDAnalysis
    parsed_resume: ResumeData
    report: ATSReport


class ExportRequest(BaseModel):
    resume: ResumeData
    filename_prefix: str = "tailored_resume"


class RescoreRequest(BaseModel):
    resume: ResumeData
    job_description: str
