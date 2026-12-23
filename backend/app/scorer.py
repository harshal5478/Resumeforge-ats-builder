import re
from typing import List, Tuple
from .models import (
    ATSReport,
    CategoryScore,
    CheckResult,
    JDAnalysis,
    OnlineTestSimulation,
    ResumeData,
)
from .jd_analyzer import ACTION_VERBS_DB, TECH_SKILLS_DB, _contains_term, extract_skills_from_text
from .parser import DATE_RANGE_RE, resume_to_text

WEAK_PHRASES = [
    "responsible for",
    "duties included",
    "helped with",
    "worked on",
    "assisted with",
    "tasked with",
    "tried to",
    "team player",
    "hardworking",
    "go-getter",
    "think outside the box",
    "synergy",
    "detail-oriented self-starter",
]

FIRST_PERSON_RE = re.compile(r"\b(i|me|my|mine|myself|we|our|ours)\b", re.IGNORECASE)
METRIC_RE = re.compile(
    r"(\d+(?:\.\d+)?%|\$\d[\d,\.]*[kKmMbB]?|\b\d{1,3}(?:,\d{3})+\+?|\b\d+\+?\s*(?:users|monthly active users|customers|clients|requests|ms|sec|seconds|minutes|hours|days|weeks|months|years|x|times|projects|engineers|teams|apis|endpoints|services|microservices|pipelines|deployments|containers|queries|tests|records|rows|gb|tb|mb)\b)",
    re.IGNORECASE,
)


def _grade_from_score(score: int) -> str:
    if score >= 93:
        return "A+"
    if score >= 87:
        return "A"
    if score >= 80:
        return "A-"
    if score >= 75:
        return "B+"
    if score >= 68:
        return "B"
    if score >= 60:
        return "C+"
    if score >= 50:
        return "C"
    return "D"


def _skill_present(skill: str, text_lower: str, parsed_skills_lower: List[str]) -> bool:
    if skill.lower() in parsed_skills_lower:
        return True
    aliases = TECH_SKILLS_DB.get(skill, [skill.lower()])
    return any(_contains_term(text_lower, a) for a in aliases)


def evaluate_resume(resume: ResumeData, jd: JDAnalysis, raw_override: str | None = None) -> ATSReport:
    full_text = raw_override if raw_override is not None else (resume_to_text(resume) or resume.raw_text)
    text_lower = full_text.lower()
    parsed_skills_lower = [s.lower() for s in resume.skills]

    checks: List[CheckResult] = []

    # ==========================================================
    # 1. ATS PARSING (25 pts)
    # ==========================================================
    # 1a. Contact Info (7 pts)
    contact_score = 0
    missing_contact: List[str] = []
    if resume.contact.email:
        contact_score += 3
    else:
        missing_contact.append("email")
    if resume.contact.phone:
        contact_score += 2
    else:
        missing_contact.append("phone")
    if resume.contact.linkedin or resume.contact.github or resume.contact.portfolio:
        contact_score += 2
    else:
        missing_contact.append("LinkedIn/GitHub URL")

    checks.append(
        CheckResult(
            id="contact_info",
            name="Contact & Profile Links",
            category="ATS Parsing",
            status="pass" if contact_score >= 6 else ("warn" if contact_score >= 4 else "fail"),
            score=contact_score,
            max_score=7,
            message="All essential contact details detected." if not missing_contact else f"Missing: {', '.join(missing_contact)}.",
            recommendation="" if not missing_contact else f"Add your {', '.join(missing_contact)} in the top header.",
        )
    )

    # 1b. Standard Sections (8 pts)
    sec_present = {
        "Summary": bool(resume.summary),
        "Skills": bool(resume.skills),
        "Experience": bool(resume.experience),
        "Education": bool(resume.education),
    }
    sec_count = sum(1 for v in sec_present.values() if v)
    sec_score = sec_count * 2
    missing_secs = [k for k, v in sec_present.items() if not v]
    checks.append(
        CheckResult(
            id="standard_sections",
            name="Standard ATS Section Headings",
            category="ATS Parsing",
            status="pass" if sec_count == 4 else ("warn" if sec_count == 3 else "fail"),
            score=sec_score,
            max_score=8,
            message=f"Detected {sec_count}/4 core ATS sections." if missing_secs else "All 4 standard ATS sections (Summary, Skills, Experience, Education) present.",
            recommendation="" if not missing_secs else f"Add clear section header(s): {', '.join(missing_secs)}.",
        )
    )

    # 1c. Date Formatting Consistency (5 pts)
    exp_count = len(resume.experience)
    dated_count = sum(1 for e in resume.experience if e.dates and (DATE_RANGE_RE.search(e.dates) or re.search(r"\d{4}", e.dates)))
    if exp_count == 0:
        date_score = 2
        date_msg = "No work experience entries to verify dates."
    elif dated_count == exp_count:
        date_score = 5
        date_msg = f"All {exp_count} experience entries have clear, ATS-parseable date ranges."
    elif dated_count > 0:
        date_score = 3
        date_msg = f"{dated_count}/{exp_count} experience entries have parseable dates."
    else:
        date_score = 1
        date_msg = "Missing date ranges on experience entries."

    checks.append(
        CheckResult(
            id="date_formatting",
            name="Date & Chronology Parsing",
            category="ATS Parsing",
            status="pass" if date_score >= 5 else ("warn" if date_score >= 3 else "fail"),
            score=date_score,
            max_score=5,
            message=date_msg,
            recommendation="" if date_score == 5 else "Use 'MMM YYYY - MMM YYYY' (e.g., Jan 2023 - Present) on all roles.",
        )
    )

    # 1d. ATS-Safe Formatting (5 pts)
    bad_chars = len(re.findall(r"[┌┐└┘│─═║╔╗╚╝★☆❖◆▶►]", full_text))
    pipe_heavy_lines = sum(
        1 for ln in full_text.splitlines()
        if ln.count("|") >= 4 and "@" not in ln and "linkedin.com" not in ln.lower()
    )
    if bad_chars == 0 and pipe_heavy_lines == 0:
        layout_score = 5
        layout_msg = "Clean single-column text structure with zero decorative symbol traps."
    elif bad_chars <= 3 and pipe_heavy_lines <= 1:
        layout_score = 3
        layout_msg = "Minor table/decorative symbols detected that could confuse older ATS parsers."
    else:
        layout_score = 1
        layout_msg = "Heavy multi-column/table symbols detected; may break ATS text extraction."

    checks.append(
        CheckResult(
            id="ats_safe_layout",
            name="ATS-Safe Plain Layout",
            category="ATS Parsing",
            status="pass" if layout_score == 5 else ("warn" if layout_score >= 3 else "fail"),
            score=layout_score,
            max_score=5,
            message=layout_msg,
            recommendation="" if layout_score == 5 else "Avoid multi-column tables, text boxes, and decorative icons.",
        )
    )

    # ==========================================================
    # 2. KEYWORD MATCH (35 pts)
    # ==========================================================
    resume_detected_skills = set(extract_skills_from_text(full_text))
    matched_req: List[str] = []
    missing_req: List[str] = []
    for sk in jd.required_skills:
        if sk in resume_detected_skills or _skill_present(sk, text_lower, parsed_skills_lower):
            matched_req.append(sk)
        else:
            missing_req.append(sk)

    matched_pref: List[str] = []
    missing_pref: List[str] = []
    for sk in jd.preferred_skills:
        if sk in resume_detected_skills or _skill_present(sk, text_lower, parsed_skills_lower):
            matched_pref.append(sk)
        else:
            missing_pref.append(sk)

    req_ratio = (len(matched_req) / len(jd.required_skills)) if jd.required_skills else 1.0
    req_score = round(18 * req_ratio)
    checks.append(
        CheckResult(
            id="required_skills",
            name="Required Hard Skills Match",
            category="Keyword Match",
            status="pass" if req_ratio >= 0.78 else ("warn" if req_ratio >= 0.5 else "fail"),
            score=req_score,
            max_score=18,
            message=f"Matched {len(matched_req)}/{len(jd.required_skills)} required skills ({int(req_ratio * 100)}%)."
            if jd.required_skills
            else "No strict required skills detected in JD; baseline credit awarded.",
            recommendation="" if not missing_req else f"Incorporate if truthful: {', '.join(missing_req[:6])}.",
        )
    )

    pref_ratio = (len(matched_pref) / len(jd.preferred_skills)) if jd.preferred_skills else 1.0
    pref_score = round(5 * pref_ratio)
    checks.append(
        CheckResult(
            id="preferred_skills",
            name="Preferred & Bonus Skills",
            category="Keyword Match",
            status="pass" if pref_ratio >= 0.6 else ("warn" if pref_ratio >= 0.3 else "fail"),
            score=pref_score,
            max_score=5,
            message=f"Matched {len(matched_pref)}/{len(jd.preferred_skills)} preferred skills."
            if jd.preferred_skills
            else "No separate preferred skills listed in JD.",
            recommendation="" if not missing_pref else f"Highlight any experience with: {', '.join(missing_pref[:4])}.",
        )
    )

    # 2c. Target Role & Title Alignment (6 pts)
    role_tokens = [w for w in re.findall(r"[a-z0-9]+", jd.target_role.lower()) if len(w) > 2]
    top_area = f"{resume.headline} {resume.summary} {' '.join(e.role for e in resume.experience)}".lower()
    role_hits = sum(1 for t in role_tokens if t in top_area)
    role_ratio = (role_hits / len(role_tokens)) if role_tokens else 1.0
    role_score = round(6 * role_ratio)
    checks.append(
        CheckResult(
            id="role_alignment",
            name="Target Job Title Alignment",
            category="Keyword Match",
            status="pass" if role_ratio >= 0.7 else ("warn" if role_ratio >= 0.4 else "fail"),
            score=role_score,
            max_score=6,
            message=f"Target title '{jd.target_role}' alignment is {int(role_ratio * 100)}%.",
            recommendation="" if role_ratio >= 0.7 else f"Align your headline/summary with '{jd.target_role}'.",
        )
    )

    # 2d. Domain & Action Keywords (6 pts)
    all_kw = list(dict.fromkeys(jd.domain_phrases + jd.action_keywords + [s.lower() for s in jd.soft_skills]))
    matched_kw = [kw for kw in all_kw if _contains_term(text_lower, kw.lower())]
    missing_kw = [kw for kw in all_kw if kw not in matched_kw]
    kw_ratio = (len(matched_kw) / len(all_kw)) if all_kw else 1.0
    kw_score = min(6, round(6 * min(1.0, kw_ratio * 1.15)))
    checks.append(
        CheckResult(
            id="domain_keywords",
            name="Domain & Action Keywords",
            category="Keyword Match",
            status="pass" if kw_score >= 5 else ("warn" if kw_score >= 3 else "fail"),
            score=kw_score,
            max_score=6,
            message=f"Matched {len(matched_kw)}/{len(all_kw)} JD domain & action keywords.",
            recommendation="" if not missing_kw else f"Weave in relevant JD terms: {', '.join(missing_kw[:5])}.",
        )
    )

    # ==========================================================
    # 3. IMPACT & VERBS (22 pts)
    # ==========================================================
    all_bullets: List[str] = []
    for e in resume.experience:
        all_bullets.extend(e.bullets)
    for p in resume.projects:
        all_bullets.extend(p.bullets)

    total_bullets = len(all_bullets)
    quantified_bullets = [b for b in all_bullets if METRIC_RE.search(b)]
    quant_ratio = (len(quantified_bullets) / total_bullets) if total_bullets else 0.0
    # 55%+ quantified bullets gets full 10 pts
    quant_score = min(10, round(10 * min(1.0, quant_ratio / 0.55))) if total_bullets else 2
    checks.append(
        CheckResult(
            id="quantified_impact",
            name="Quantified Metrics & Impact",
            category="Impact & Verbs",
            status="pass" if quant_ratio >= 0.45 else ("warn" if quant_ratio >= 0.25 else "fail"),
            score=quant_score,
            max_score=10,
            message=f"{len(quantified_bullets)}/{total_bullets} bullets ({int(quant_ratio * 100)}%) contain measurable numbers/metrics.",
            recommendation="" if quant_ratio >= 0.45 else "Add numbers (%, $, latency, users, scale) to at least 50% of bullet points.",
        )
    )

    action_set = set(ACTION_VERBS_DB)
    verb_bullets = 0
    for b in all_bullets:
        first_word = re.sub(r"[^a-z]", "", b.strip().split(" ")[0].lower()) if b.strip() else ""
        if first_word in action_set or first_word.endswith("ed"):
            verb_bullets += 1
    verb_ratio = (verb_bullets / total_bullets) if total_bullets else 0.0
    verb_score = min(7, round(7 * min(1.0, verb_ratio / 0.8))) if total_bullets else 2
    checks.append(
        CheckResult(
            id="action_verbs",
            name="Strong Action Verb Leads",
            category="Impact & Verbs",
            status="pass" if verb_ratio >= 0.75 else ("warn" if verb_ratio >= 0.5 else "fail"),
            score=verb_score,
            max_score=7,
            message=f"{verb_bullets}/{total_bullets} bullets ({int(verb_ratio * 100)}%) start with strong action verbs.",
            recommendation="" if verb_ratio >= 0.75 else "Start every bullet with a past-tense impact verb (Architected, Scaled, Reduced).",
        )
    )

    found_weak = [w for w in WEAK_PHRASES if w in text_lower]
    weak_score = max(0, 5 - len(found_weak) * 2)
    checks.append(
        CheckResult(
            id="weak_phrasing",
            name="Zero Weak Phrasing & Clichés",
            category="Impact & Verbs",
            status="pass" if not found_weak else ("warn" if len(found_weak) == 1 else "fail"),
            score=weak_score,
            max_score=5,
            message="No passive filler or clichés detected." if not found_weak else f"Found weak phrasing: {', '.join(found_weak)}.",
            recommendation="" if not found_weak else f"Replace passive phrases ({', '.join(found_weak)}) with direct ownership verbs.",
        )
    )

    # ==========================================================
    # 4. FORMATTING & READABILITY (18 pts)
    # ==========================================================
    words = re.findall(r"\b\w+\b", full_text)
    word_count = len(words)
    if 260 <= word_count <= 900:
        wc_score = 6
        wc_msg = f"Ideal length ({word_count} words — fits cleanly in 1–2 ATS pages)."
    elif 190 <= word_count < 260 or 900 < word_count <= 1150:
        wc_score = 5
        wc_msg = f"Word count is {word_count} words (target: 260–850 words)."
    else:
        wc_score = 2
        wc_msg = f"Word count ({word_count}) is {'too short' if word_count < 190 else 'too dense'} for optimal ATS review."

    checks.append(
        CheckResult(
            id="word_count",
            name="Optimal Resume Length",
            category="Formatting & Readability",
            status="pass" if wc_score == 6 else ("warn" if wc_score >= 4 else "fail"),
            score=wc_score,
            max_score=6,
            message=wc_msg,
            recommendation="" if wc_score == 6 else "Aim for 350–850 words of concise, high-signal achievements.",
        )
    )

    if total_bullets >= 4:
        avg_bullet_words = sum(len(b.split()) for b in all_bullets) / total_bullets
        if 10 <= avg_bullet_words <= 28:
            bul_score = 6
            bul_msg = f"{total_bullets} bullets averaging {avg_bullet_words:.1f} words each (ideal scannability)."
        else:
            bul_score = 4
            bul_msg = f"{total_bullets} bullets averaging {avg_bullet_words:.1f} words (target: 12–26 words/bullet)."
    else:
        bul_score = 2
        bul_msg = f"Only {total_bullets} bullet points found; convert prose paragraphs into scannable bullets."

    checks.append(
        CheckResult(
            id="bullet_readability",
            name="Bullet Conciseness & Structure",
            category="Formatting & Readability",
            status="pass" if bul_score == 6 else ("warn" if bul_score >= 4 else "fail"),
            score=bul_score,
            max_score=6,
            message=bul_msg,
            recommendation="" if bul_score == 6 else "Keep bullets concise (12–26 words, 1–2 lines each).",
        )
    )

    pronouns = FIRST_PERSON_RE.findall(full_text)
    pronoun_score = 6 if len(pronouns) == 0 else (3 if len(pronouns) <= 2 else 0)
    checks.append(
        CheckResult(
            id="no_first_person",
            name="Impersonal Professional Tone",
            category="Formatting & Readability",
            status="pass" if len(pronouns) == 0 else ("warn" if len(pronouns) <= 2 else "fail"),
            score=pronoun_score,
            max_score=6,
            message="Zero first-person pronouns (I/me/my/we) detected." if not pronouns else f"Detected {len(pronouns)} first-person pronoun(s): {', '.join(set(p.lower() for p in pronouns))}.",
            recommendation="" if not pronouns else "Remove 'I', 'me', 'my', and 'we' for standard resume tone.",
        )
    )

    # ==========================================================
    # AGGREGATE SCORES & SIMULATED ONLINE RESUME TESTS
    # ==========================================================
    cat_map = {}
    for ch in checks:
        s, m = cat_map.get(ch.category, (0, 0))
        cat_map[ch.category] = (s + ch.score, m + ch.max_score)

    category_scores: List[CategoryScore] = []
    for cat_name in ["ATS Parsing", "Keyword Match", "Impact & Verbs", "Formatting & Readability"]:
        s, m = cat_map.get(cat_name, (0, 1))
        category_scores.append(
            CategoryScore(category=cat_name, score=s, max_score=m, percentage=round((s / m) * 100) if m else 0)
        )

    overall_score = sum(c.score for c in checks)
    grade = _grade_from_score(overall_score)

    def _cat_pct(name: str) -> int:
        for cs in category_scores:
            if cs.category == name:
                return cs.percentage
        return 0

    ats_pct = _cat_pct("ATS Parsing")
    kw_pct = _cat_pct("Keyword Match")
    imp_pct = _cat_pct("Impact & Verbs")
    fmt_pct = _cat_pct("Formatting & Readability")
    scan_pct = round(0.35 * ats_pct + 0.45 * kw_pct + 0.20 * fmt_pct)

    def _sim(platform: str, desc: str, score_val: int, threshold: int, pass_txt: str, fail_txt: str) -> OnlineTestSimulation:
        if score_val >= threshold:
            st = "PASS"
            det = pass_txt
        elif score_val >= threshold - 10:
            st = "BORDERLINE"
            det = fail_txt
        else:
            st = "FAIL"
            det = fail_txt
        return OnlineTestSimulation(
            platform=platform,
            description=desc,
            status=st,
            score=score_val,
            threshold=threshold,
            details=det,
        )

    online_tests: List[OnlineTestSimulation] = [
        _sim(
            "Workday / Greenhouse Parser",
            "Simulates enterprise ATS contact extraction, section segmentation, date parsing & layout safety.",
            ats_pct,
            80,
            "All contact fields, section headers, and dates extract cleanly.",
            "Missing standard sections, dates, or contact fields needed by enterprise ATS.",
        ),
        _sim(
            "Jobscan Keyword Match Test",
            "Benchmarks hard skills, role title alignment, and JD domain terminology density.",
            kw_pct,
            75,
            "Strong JD keyword alignment (>=75%) clears automated recruiter ranking filters.",
            "Below 75% JD keyword match; likely filtered out before human review.",
        ),
        _sim(
            "ResumeWorded Impact Audit",
            "Evaluates quantified results, strong action verbs, and absence of passive clichés.",
            imp_pct,
            75,
            "High-impact bullets with measurable metrics and strong ownership verbs.",
            "Needs more quantified metrics (%, $, scale) and stronger lead action verbs.",
        ),
        _sim(
            "Readability & Tone Checker",
            "Verifies page length, scannable bullet sizing, and pronoun-free professional writing.",
            fmt_pct,
            80,
            "Optimal word count, crisp bullets, and clean professional voice.",
            "Adjust length, bullet sizing, or remove first-person pronouns.",
        ),
        _sim(
            "Recruiter 6-Second Scan",
            "Checks top-half relevance: tailored headline, summary, skills visibility, and clarity.",
            scan_pct,
            78,
            "Headline, summary, and skills immediately signal strong fit for the target role.",
            "Top-third of resume doesn't yet spotlight the target role and top JD skills.",
        ),
    ]

    passed_all = all(t.status == "PASS" for t in online_tests)
    pass_prob = min(99, max(12, round(0.45 * overall_score + 0.35 * kw_pct + 0.20 * ats_pct)))

    top_recs = [c.recommendation for c in checks if c.recommendation and c.status != "pass"][:5]

    return ATSReport(
        overall_score=overall_score,
        grade=grade,
        pass_probability=pass_prob,
        passed_all_online_tests=passed_all,
        category_scores=category_scores,
        checks=checks,
        online_tests=online_tests,
        matched_skills=matched_req + [s for s in matched_pref if s not in matched_req],
        missing_required_skills=missing_req,
        missing_preferred_skills=missing_pref,
        matched_keywords=matched_kw,
        missing_keywords=missing_kw[:10],
        word_count=word_count,
        quantified_bullet_ratio=round(quant_ratio, 2),
        action_verb_ratio=round(verb_ratio, 2),
        top_recommendations=top_recs,
    )
