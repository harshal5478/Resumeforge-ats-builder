import re
from typing import Dict, List, Set, Tuple
from .models import JDAnalysis

# Curated multi-domain taxonomy of technical & professional skills
TECH_SKILLS_DB: Dict[str, List[str]] = {
    "Python": ["python", "python3", "py"],
    "JavaScript": ["javascript", "js", "ecmascript", "es6"],
    "TypeScript": ["typescript", "ts"],
    "Java": ["java", "jdk", "jvm"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp", ".net", "dotnet"],
    "Go": ["golang", "go"],
    "Rust": ["rust"],
    "SQL": ["sql", "tsql", "pl/sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "React": ["react", "reactjs", "react.js"],
    "Next.js": ["next.js", "nextjs"],
    "Angular": ["angular", "angularjs"],
    "Vue.js": ["vue", "vue.js", "vuejs"],
    "Node.js": ["node.js", "nodejs", "node"],
    "Express.js": ["express", "express.js", "expressjs"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Spring Boot": ["spring boot", "springboot", "spring"],
    "HTML5": ["html", "html5"],
    "CSS3": ["css", "css3", "scss", "sass"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "GraphQL": ["graphql"],
    "REST APIs": ["rest", "restful", "rest api", "rest apis", "api design"],
    "Microservices": ["microservices", "microservice"],
    "Docker": ["docker", "containerization", "containers"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda", "ecs", "eks", "rds"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud", "google cloud platform"],
    "Terraform": ["terraform", "iac", "infrastructure as code"],
    "CI/CD": ["ci/cd", "cicd", "github actions", "gitlab ci", "jenkins", "circleci"],
    "Git": ["git", "github", "gitlab", "bitbucket"],
    "Linux": ["linux", "ubuntu", "bash", "shell scripting"],
    "Machine Learning": ["machine learning", "ml", "scikit-learn", "sklearn", "xgboost"],
    "Deep Learning": ["deep learning", "pytorch", "tensorflow", "keras", "neural networks"],
    "LLM / Generative AI": ["llm", "llms", "generative ai", "genai", "rag", "langchain", "openai", "prompt engineering"],
    "NLP": ["nlp", "natural language processing", "spacy", "hugging face", "transformers"],
    "Data Analysis": ["data analysis", "pandas", "numpy", "data analytics"],
    "Data Engineering": ["data engineering", "data engineer", "etl", "elt", "airflow", "kafka", "snowflake", "dbt"],
    "Databricks": ["databricks", "azure databricks"],
    "Apache Spark": ["apache spark", "spark"],
    "PySpark": ["pyspark"],
    "Hadoop": ["hadoop", "hdfs", "hive", "mapreduce"],
    "Big Data": ["big data"],
    "Data Pipelines": ["data pipelines", "data pipeline", "pipelines"],
    "Data Warehousing": ["data warehouse", "data warehousing", "redshift", "bigquery", "synapse"],
    "Data Security": ["data security", "data compliance", "data governance", "data storage"],
    "Data Structures": ["data structures", "data structure"],
    "Algorithms": ["algorithms", "algorithm"],
    "SQLAlchemy": ["sqlalchemy"],
    "IoT / Embedded": ["iot", "embedded programming", "embedded systems", "microcontroller"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Excel": ["excel", "advanced excel", "vba"],
    "Testing / QA": ["pytest", "jest", "unit testing", "integration testing", "playwright", "cypress", "selenium", "tdd"],
    "Agile / Scrum": ["agile", "scrum", "kanban", "jira"],
    "System Design": ["system design", "distributed systems", "scalability", "high availability"],
    "Security": ["oauth", "oauth2", "jwt", "rbac", "owasp", "cybersecurity", "iam"],
    "Figma": ["figma", "ui/ux", "wireframing", "prototyping"],
    "Product Management": ["product roadmap", "prd", "stakeholder management", "a/b testing", "kpis", "okr"],
}

SOFT_SKILLS_DB: List[str] = [
    "communication",
    "collaboration",
    "cross-functional",
    "leadership",
    "mentoring",
    "problem-solving",
    "problem solving",
    "analytical",
    "ownership",
    "adaptability",
    "time management",
    "stakeholder management",
    "attention to detail",
    "critical thinking",
    "teamwork",
    "self-starter",
]

ACTION_VERBS_DB: List[str] = [
    "architected", "automated", "built", "collaborated", "consolidated", "created",
    "decreased", "delivered", "deployed", "designed", "developed", "directed",
    "engineered", "enhanced", "established", "executed", "expanded", "expedited",
    "generated", "implemented", "improved", "increased", "integrated", "launched",
    "led", "managed", "mentored", "migrated", "modernized", "monitored",
    "optimized", "orchestrated", "overhauled", "pioneered", "predicted",
    "reduced", "refactored", "reengineered", "resolved", "scaled", "secured",
    "simplified", "spearheaded", "standardized", "streamlined", "tested",
    "transformed", "unified", "upgraded",
]

STOPWORDS: Set[str] = {
    "the", "and", "for", "with", "that", "this", "from", "will", "have", "your",
    "our", "are", "you", "who", "can", "all", "not", "but", "into", "more",
    "about", "work", "working", "experience", "years", "year", "role", "team",
    "ability", "strong", "knowledge", "skills", "using", "used", "including",
    "such", "other", "well", "high", "new", "their", "they", "them", "been",
    "must", "should", "would", "could", "also", "across", "within", "through",
    "both", "plus", "preferred", "required", "requirements", "responsibilities",
    "qualification", "qualifications", "job", "description", "company", "equal",
    "opportunity", "employer", "benefits", "salary", "position", "candidate",
    "source", "note", "details", "content", "availability", "subject", "change",
    "applicants", "advised", "confirm", "latest", "information", "directly",
    "website", "before", "applying", "industry", "type", "department",
    "employment", "full", "permanent", "category", "education", "graduate",
    "postgraduate", "skills", "engineering", "software", "consulting",
}


def _contains_term(text_lower: str, term: str) -> bool:
    escaped = re.escape(term)
    # Use custom word boundaries that still work for C++, C#, .NET, Node.js
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return bool(re.search(pattern, text_lower))


def extract_skills_from_text(text: str) -> List[str]:
    text_lower = text.lower()
    # Identify glued skill tokens (common when copying chip tags from job portals like Naukri)
    glued_tokens = " ".join(tok for tok in re.findall(r"[a-z]{11,}", text_lower))
    found: List[str] = []
    for canonical, aliases in TECH_SKILLS_DB.items():
        matched = any(_contains_term(text_lower, alias) for alias in aliases)
        if not matched and glued_tokens:
            # For long aliases (>= 4 chars), also check glued tokens (e.g. 'algorithmsazure', 'pythonpython')
            matched = any(len(alias) >= 4 and " " not in alias and alias in glued_tokens for alias in aliases)
            if not matched:
                # Also check space-stripped multi-word aliases inside collapsed text (e.g. 'datastructures' or 'datapipelines')
                collapsed = text_lower.replace(" ", "")
                matched = any(" " in alias and len(alias) >= 7 and alias.replace(" ", "") in collapsed for alias in aliases)
        if matched:
            found.append(canonical)
    return found


def _extract_target_role(jd_text: str) -> Tuple[str, str]:
    lines = [ln.strip() for ln in jd_text.splitlines() if ln.strip()]
    role = ""
    company = ""

    # Scan ALL lines for explicit Role / Job Title / Company labels (Naukri/Indeed put these lower down)
    for ln in lines:
        m_role = re.match(r"^(?:job\s*title|role|position|designation|title)\s*[:\-]\s*(.+)$", ln, re.IGNORECASE)
        if m_role and not role:
            candidate = m_role.group(1).strip()
            if len(candidate) <= 80 and not candidate.lower().startswith("category"):
                role = candidate
                continue
        m_comp = re.match(r"^(?:company(?:\s+name)?|organization|employer)\s*[:\-]\s*(.+)$", ln, re.IGNORECASE)
        if m_comp and not company:
            company = m_comp.group(1).strip()
            continue

    if not role:
        m = re.search(
            r"(?:seeking|hiring|looking for|recruiting)\s+(?:an?\s+)?([A-Z][A-Za-z0-9\s/\-&]{3,55}?)(?:\s+to\s+|\s+who\s+|\.|,)",
            jd_text,
        )
        if m:
            role = m.group(1).strip()

    if not role and lines:
        first = lines[0]
        skip_prefixes = ("about ", "we are ", "job description", "source", "note", "http", "disclaimer")
        if 4 <= len(first) <= 75 and not first.lower().startswith(skip_prefixes) and first.count(".") <= 1:
            role = re.sub(r"\s*[\|\-–—]\s*.*$", "", first).strip() if "|" in first else first

    return role or "Target Role", company


def _detect_seniority(jd_text: str, role: str) -> str:
    combined = f"{role} {jd_text}".lower()
    if any(k in combined for k in ["principal", "staff ", "director", "vp ", "head of"]):
        return "Principal / Staff"
    if any(k in combined for k in ["senior", "sr.", "sr ", "lead ", "5+ years", "6+ years", "7+ years", "8+ years"]):
        return "Senior"
    if any(k in combined for k in ["intern", "internship", "entry level", "entry-level", "junior", "jr.", "0-2 years", "new grad"]):
        return "Junior / Entry"
    return "Mid-Level"


def analyze_job_description(jd_text: str) -> JDAnalysis:
    target_role, company = _extract_target_role(jd_text)
    seniority = _detect_seniority(jd_text, target_role)

    # Split JD into required vs preferred sections if headers exist
    preferred_block = ""
    required_block = jd_text
    pref_split = re.split(
        r"(?im)^\s*(?:preferred|nice to have|bonus|plus|desired)\s*(?:skills|qualifications)?\s*[:\-]?\s*$",
        jd_text,
        maxsplit=1,
    )
    if len(pref_split) == 2:
        required_block, preferred_block = pref_split[0], pref_split[1]

    req_skills = extract_skills_from_text(required_block)
    pref_skills_raw = extract_skills_from_text(preferred_block)
    pref_skills = [s for s in pref_skills_raw if s not in req_skills]

    # Also detect inline "(nice to have / preferred: X)" if no separate section existed
    if not req_skills:
        req_skills = extract_skills_from_text(jd_text)

    text_lower = jd_text.lower()
    soft_skills = [
        s.title() for s in SOFT_SKILLS_DB if _contains_term(text_lower, s)
    ]

    # Deduplicate soft skills like Problem Solving vs Problem-Solving
    dedup_soft: List[str] = []
    seen_soft: Set[str] = set()
    for s in soft_skills:
        norm = s.lower().replace("-", " ")
        if norm not in seen_soft:
            seen_soft.add(norm)
            dedup_soft.append(s)

    # Extract action keywords & domain terms
    action_keywords = [
        v for v in ACTION_VERBS_DB if _contains_term(text_lower, v)
    ][:15]

    # Extract notable capitalized acronyms/phrases or frequent domain words
    domain_phrases: List[str] = []
    # Acronyms like API, SLA, SaaS, B2B, SOC2, HIPAA, OKR, KPI, SEO, CRM
    acronyms = re.findall(r"\b[A-Z][A-Z0-9]{1,6}\b", jd_text)
    ignore_acronyms = {"JD", "US", "UK", "EU", "EEO", "OK", "OR", "AND", "THE", "FOR", "GPA", "UG", "PG", "QA", "IT", "HR"}
    for acr in acronyms:
        if acr not in ignore_acronyms and acr not in domain_phrases:
            if not any(acr.lower() == s.lower() for s in req_skills + pref_skills):
                domain_phrases.append(acr)

    # Frequent meaningful words in JD (excluding stopwords)
    words = re.findall(r"\b[a-z][a-z\-]{3,22}\b", text_lower)
    freq: Dict[str, int] = {}
    for w in words:
        if w not in STOPWORDS:
            freq[w] = freq.get(w, 0) + 1
    top_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    for w, count in top_words:
        if count >= 2 and w not in [s.lower() for s in req_skills + pref_skills + dedup_soft]:
            if w not in [d.lower() for d in domain_phrases]:
                domain_phrases.append(w)
        if len(domain_phrases) >= 18:
            break

    # Extract key responsibility lines
    responsibilities: List[str] = []
    for ln in jd_text.splitlines():
        clean = ln.strip()
        if re.match(r"^[\-\*\•\u2022\d\.]+\s+", clean):
            item = re.sub(r"^[\-\*\•\u2022\d\.]+\s+", "", clean).strip()
            if len(item) >= 20:
                responsibilities.append(item)

    return JDAnalysis(
        target_role=target_role,
        company=company,
        seniority=seniority,
        required_skills=req_skills,
        preferred_skills=pref_skills,
        soft_skills=dedup_soft,
        action_keywords=action_keywords,
        domain_phrases=domain_phrases[:15],
        responsibilities=responsibilities[:12],
    )
