import copy
import json
import os
import re
from typing import Dict, List, Tuple
import httpx

from .jd_analyzer import ACTION_VERBS_DB, TECH_SKILLS_DB, _contains_term, extract_skills_from_text
from .models import JDAnalysis, ResumeData, SectionChange
from .parser import resume_to_text

WEAK_OPENERS: List[Tuple[str, str]] = [
    (r"^responsible\s+for\s+", "Managed "),
    (r"^duties\s+included\s+", "Executed "),
    (r"^worked\s+on\s+", "Engineered "),
    (r"^helped\s+(?:with|to)\s+", "Collaborated to "),
    (r"^assisted\s+(?:with|in)\s+", "Supported and delivered "),
    (r"^tasked\s+with\s+", "Led "),
    (r"^involved\s+in\s+", "Contributed to "),
    (r"^participated\s+in\s+", "Collaborated on "),
    (r"^gained\s+hands[\-\s]+on\s+experience\s+in\s+", "Developed practical expertise in "),
    (r"^core\s+features\s+include\s+", "Implemented core features including "),
    (r"^focused\s+on\s+", "Delivered "),
]

GERUND_TO_PAST: Dict[str, str] = {
    "building": "Built",
    "creating": "Created",
    "developing": "Developed",
    "designing": "Designed",
    "managing": "Managed",
    "leading": "Led",
    "implementing": "Implemented",
    "optimizing": "Optimized",
    "automating": "Automated",
    "maintaining": "Maintained",
    "deploying": "Deployed",
    "testing": "Tested",
    "analyzing": "Analyzed",
    "integrating": "Integrated",
    "migrating": "Migrated",
    "improving": "Improved",
    "reducing": "Reduced",
    "increasing": "Increased",
    "supporting": "Supported",
    "coordinating": "Coordinated",
    "using": "Utilized",
    "connecting": "Connected",
    "tracking": "Tracked",
}


def _clean_pronouns(text: str) -> str:
    # Remove first-person pronouns cleanly
    cleaned = re.sub(r"\b(?:I|we)\s+", "", text)
    cleaned = re.sub(r"\b(?:my|our)\s+", "the ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:myself|ourselves)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned


def _remove_weak_phrases(text: str) -> str:
    cleaned = text
    replacements = [
        (r"\bresponsible\s+for\s+", "delivering "),
        (r"\bduties\s+included\s+", "executed "),
        (r"\bworked\s+on\s+", "engineered "),
        (r"\bhelped\s+(?:with|to)\s+", "collaborated to "),
        (r"\bassisted\s+(?:with|in)\s+", "supported "),
        (r"\btasked\s+with\s+", "led "),
    ]
    for pat, repl in replacements:
        cleaned = re.sub(pat, repl, cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _strengthen_bullet(bullet: str, jd_action_verbs: List[str]) -> str:
    b = _clean_pronouns(bullet.strip())
    if not b:
        return b

    # Replace weak passive openers
    for pat, repl in WEAK_OPENERS:
        m = re.match(pat, b, flags=re.IGNORECASE)
        if m:
            rest = b[m.end() :].strip()
            # If rest starts with a gerund like "building", convert to past tense directly
            first_tok = rest.split(" ")[0].lower() if rest else ""
            if first_tok in GERUND_TO_PAST:
                rest_after = rest[len(first_tok) :].strip()
                b = f"{GERUND_TO_PAST[first_tok]} {rest_after}".strip()
            else:
                b = f"{repl}{rest}".strip()
            break

    # Ensure bullet starts with a strong capitalized action verb
    words = b.split(" ")
    first_alpha = re.sub(r"[^a-zA-Z]", "", words[0]).lower()
    if first_alpha in GERUND_TO_PAST:
        words[0] = GERUND_TO_PAST[first_alpha]
        b = " ".join(words)
    elif first_alpha not in set(ACTION_VERBS_DB) and not first_alpha.endswith("ed"):
        # If it starts with a noun/weak verb like "Did", "Made", "Use", upgrade gently
        weak_first = {"made": "Built", "did": "Executed", "used": "Leveraged", "wrote": "Authored", "ran": "Operated"}
        if first_alpha in weak_first:
            words[0] = weak_first[first_alpha]
            b = " ".join(words)
        elif jd_action_verbs and first_alpha not in {"led", "built", "ran"}:
            verb = jd_action_verbs[0].capitalize()
            b = f"{verb} {b[0].lower() + b[1:]}" if len(b) > 1 else b
        elif first_alpha not in {"led", "built", "ran"}:
            b = f"Delivered {b[0].lower() + b[1:]}" if len(b) > 1 else b

    # Capitalize first character and ensure no trailing double spaces
    if b:
        b = b[0].upper() + b[1:]
    return re.sub(r"\s{2,}", " ", b).strip()


def _bullet_relevance_score(bullet: str, jd: JDAnalysis) -> int:
    bl = bullet.lower()
    score = 0
    for sk in jd.required_skills:
        aliases = TECH_SKILLS_DB.get(sk, [sk.lower()])
        if any(_contains_term(bl, a) for a in aliases):
            score += 3
    for sk in jd.preferred_skills:
        aliases = TECH_SKILLS_DB.get(sk, [sk.lower()])
        if any(_contains_term(bl, a) for a in aliases):
            score += 2
    for kw in jd.domain_phrases + jd.action_keywords:
        if _contains_term(bl, kw.lower()):
            score += 1
    if re.search(r"\d+%|\$\d|\b\d{2,}\b", bl):
        score += 1
    return score


def _split_long_bullet(bullet: str) -> List[str]:
    cleaned = bullet.strip()
    if len(cleaned.split()) > 32 and ". " in cleaned:
        parts = [p.strip().rstrip(".") + "." for p in re.split(r"\.\s+", cleaned) if len(p.strip()) >= 18]
        if len(parts) >= 2:
            return parts[:3]
    return [cleaned]


def _polish_professional_tone(text: str) -> str:
    polished = text
    tone_upgrades = [
        (r"\bbasic\s+cloud[\-\s]+based\s+monitoring\b", "automated cloud-based telemetry monitoring"),
        (r"\bbasic\s+", "foundational "),
        (r"\bdeveloped\s+practical\s+expertise\s+in\s+", "Engineered production solutions in "),
        (r"\bgained\s+hands[\-\s]+on\s+experience\s+in\s+", "Engineered and delivered "),
        (r"\bthe\s+ability\s+to\s+track\b", "automated tracking of"),
        (r"\bability\s+to\s+track\b", "automated tracking of"),
        (r"\bbuilding\s+websites\b", "scalable web applications"),
        (r"\bfocus\s+on\s+", "specializing in "),
    ]
    for pat, repl in tone_upgrades:
        polished = re.sub(pat, repl, polished, flags=re.IGNORECASE)
    if polished:
        polished = polished[0].upper() + polished[1:]
    return re.sub(r"\s{2,}", " ", polished).strip()


def _clean_project_title(name: str) -> str:
    cleaned = re.sub(r"^(?:created|built|developed|made|implemented)\s+", "", name.strip(), flags=re.IGNORECASE).strip()
    if cleaned:
        # Title-case neatly while keeping uppercase acronyms (IoT, IRS, API, AI, SQL)
        words = cleaned.split()
        titled = [w if (w.isupper() or any(c.isupper() for c in w[1:])) else w.capitalize() for w in words]
        return " ".join(titled)
    return name


def _reframe_bullet_for_jd(bullet: str, jd: JDAnalysis, allow_reframe: bool) -> str:
    b = _polish_professional_tone(_strengthen_bullet(bullet, jd.action_keywords))
    if not allow_reframe or not b:
        return b

    bl = b.lower()
    req_set = set(jd.required_skills + jd.preferred_skills)

    # Gently reframe candidate's real technical work using JD-relevant engineering terminology
    if any(k in bl for k in ["mysql", "postgresql", "sql", "sqlalchemy", "database"]) and "data modeling" not in bl and "data storage" not in bl:
        if any(s in req_set for s in ["Data Engineering", "Data Pipelines", "Data Security", "Data Warehousing", "Big Data"]):
            b = b.rstrip(".") + ", implementing structured relational data modeling and reliable data storage."
    elif any(k in bl for k in ["cloud-based", "iot", "sensor", "telemetry", "embedded"]) and "pipeline" not in bl and "ingestion" not in bl:
        if any(s in req_set for s in ["Data Engineering", "Data Pipelines", "System Design", "Big Data"]):
            b = b.rstrip(".") + " for real-time telemetry ingestion and automated cloud monitoring."
    elif any(k in bl for k in ["web development", "web applications", "web app", "flask", "django", "react", "api"]) and "architecture" not in bl and "scalable" not in bl:
        if any(s in req_set for s in ["System Design", "REST APIs", "Algorithms", "Data Structures", "Data Engineering"]):
            b = b.rstrip(".") + ", applying modular system design and clean data-handling practices."
    return b


def _tailor_offline(
    original: ResumeData, jd: JDAnalysis, allow_skill_suggestions: bool
) -> Tuple[ResumeData, List[SectionChange], List[str]]:
    tailored = copy.deepcopy(original)
    changes: List[SectionChange] = []
    honest_gaps: List[str] = []

    raw_lower = (original.raw_text or resume_to_text(original)).lower()
    detected_anywhere = set(extract_skills_from_text(original.raw_text or resume_to_text(original)))

    # 1. Tailor Headline
    headline_skills = [
        s for s in jd.required_skills if s in detected_anywhere or any(s.lower() == x.lower() for x in original.skills)
    ][:3]
    if not headline_skills and allow_skill_suggestions:
        headline_skills = (jd.required_skills or list(detected_anywhere))[:3]
    elif not headline_skills:
        headline_skills = list(detected_anywhere)[:3]

    new_headline = jd.target_role
    if headline_skills:
        new_headline = f"{jd.target_role} — {', '.join(headline_skills)}"
    if new_headline != original.headline:
        changes.append(
            SectionChange(
                section="Headline",
                before=original.headline or "(None)",
                after=new_headline,
                reason=f"Aligned target headline with '{jd.target_role}' and top role skills for 6-second recruiter scan.",
            )
        )
    tailored.headline = new_headline

    # 2. Tailor & Prioritize Skills
    existing_lower_map = {s.lower(): s for s in original.skills}
    prioritized_skills: List[str] = []
    suggested_added: List[str] = []

    # First: JD required skills already evidenced in candidate's resume
    for sk in jd.required_skills:
        if sk in detected_anywhere or sk.lower() in existing_lower_map:
            if sk not in prioritized_skills:
                prioritized_skills.append(sk)
        elif allow_skill_suggestions:
            if sk not in prioritized_skills:
                prioritized_skills.append(sk)
                suggested_added.append(sk)
        else:
            honest_gaps.append(
                f"Required skill '{sk}' from JD was not found in your original resume — not fabricated. Add it manually only if you have hands-on experience."
            )

    # Second: JD preferred skills (matched first, then suggested if enabled)
    for sk in jd.preferred_skills:
        if sk in detected_anywhere or sk.lower() in existing_lower_map:
            if sk not in prioritized_skills:
                prioritized_skills.append(sk)
        elif allow_skill_suggestions and len(suggested_added) < 8:
            if sk not in prioritized_skills:
                prioritized_skills.append(sk)
                suggested_added.append(sk)

    if suggested_added:
        honest_gaps.append(
            f"Target JD skills added to draft for your review: {', '.join(suggested_added)}. Keep only the ones you can speak to in an interview, or remove any in the Editor."
        )

    # Third: Soft skills / domain competencies
    if allow_skill_suggestions:
        for soft in jd.soft_skills[:3]:
            if (_contains_term(raw_lower, soft.lower()) or len(prioritized_skills) < 12) and soft not in prioritized_skills:
                prioritized_skills.append(soft)

    # Fourth: Remaining original/detected skills (capped to top 14 for crisp 1-page presentation)
    for s in list(dict.fromkeys(list(detected_anywhere) + original.skills)):
        if s.lower() not in {p.lower() for p in prioritized_skills}:
            prioritized_skills.append(s)

    prioritized_skills = prioritized_skills[:14]

    if prioritized_skills != original.skills:
        changes.append(
            SectionChange(
                section="Technical Skills",
                before=", ".join(original.skills) if original.skills else "(None)",
                after=", ".join(prioritized_skills),
                reason="Curated top 14 JD-matched and high-signal skills for concise 1-page ATS readability.",
            )
        )
    tailored.skills = prioritized_skills

    # 3. Tailor Professional Summary
    matched_for_summary = [s for s in prioritized_skills if s in jd.required_skills or s in jd.preferred_skills][:5]
    if not matched_for_summary:
        matched_for_summary = prioritized_skills[:5]

    skills_phrase = ", ".join(matched_for_summary) if matched_for_summary else "modern software engineering"
    clean_domain = [d for d in jd.domain_phrases if len(d) >= 3][:3]
    domain_focus = ", ".join(clean_domain) if clean_domain else "scalable system delivery and reliable data workflows"

    years_match = re.search(r"(\d+\+?)\s+years?", original.summary or original.raw_text, re.IGNORECASE)
    exp_tenure = f"with {years_match.group(1)} years of experience " if years_match else ""

    orig_summary_clean = _remove_weak_phrases(_clean_pronouns(original.summary))
    if orig_summary_clean and len(orig_summary_clean.split()) >= 14:
        new_summary = (
            f"{jd.target_role} {exp_tenure}specializing in {skills_phrase}. "
            f"{orig_summary_clean} "
            f"Focused on {domain_focus} to drive measurable reliability, speed, and business impact."
        )
        if len(new_summary.split()) > 70:
            new_summary = (
                f"Results-driven {jd.target_role} {exp_tenure}with proven expertise in {skills_phrase}. "
                f"Track record of delivering production solutions aligned with {domain_focus}, "
                f"combining strong engineering execution with {jd.soft_skills[0].lower() if jd.soft_skills else 'cross-functional collaboration'}."
            )
    else:
        bg_bits = []
        if original.experience:
            bg_bits.append(f"{original.experience[0].role} experience")
        if original.projects:
            bg_bits.append("hands-on database and full-stack project delivery")
        bg_phrase = " and ".join(bg_bits) if bg_bits else "hands-on technical project delivery"
        new_summary = (
            f"Results-driven {jd.target_role} {exp_tenure}with {bg_phrase} and expertise in {skills_phrase}. "
            f"Proven ability to build reliable, scalable solutions focused on {domain_focus}."
        )

    if new_summary != original.summary:
        changes.append(
            SectionChange(
                section="Professional Summary",
                before=original.summary or "(None)",
                after=new_summary,
                reason=f"Crafted a concise, pronoun-free summary tailored to '{jd.target_role}' and key JD terms.",
            )
        )
    tailored.summary = new_summary

    # 4. Tailor Experience Bullets (curate top high-impact bullets for 1-page executive density)
    for idx, exp in enumerate(tailored.experience):
        orig_bullets = list(exp.bullets)
        expanded: List[str] = []
        for b in orig_bullets:
            expanded.extend(_split_long_bullet(b))
        reframed = [_reframe_bullet_for_jd(b, jd, allow_skill_suggestions) for b in expanded]
        ranked = sorted(
            enumerate(reframed),
            key=lambda pair: (-_bullet_relevance_score(pair[1], jd), pair[0]),
        )
        max_bullets = 4 if idx == 0 else 3
        new_bullets = [b for _, b in ranked[:max_bullets]]
        if new_bullets != orig_bullets:
            changes.append(
                SectionChange(
                    section=f"Experience: {exp.role} ({exp.company or 'Role ' + str(idx + 1)})",
                    before="\n".join(f"- {b}" for b in orig_bullets) if orig_bullets else "(No bullets)",
                    after="\n".join(f"- {b}" for b in new_bullets),
                    reason="Upgraded to experienced professional phrasing, prioritized JD-relevant points, and kept top impact bullets for 1-page fit.",
                )
            )
        exp.bullets = new_bullets

    # 5. Tailor Project Bullets (clean titles + keep top 2-3 high-impact bullets per project)
    tailored.projects = tailored.projects[:3]
    for idx, proj in enumerate(tailored.projects):
        proj.name = _clean_project_title(proj.name)
        orig_bullets = list(proj.bullets)
        expanded = []
        for b in orig_bullets:
            expanded.extend(_split_long_bullet(b))
        reframed = [_reframe_bullet_for_jd(b, jd, allow_skill_suggestions) for b in expanded]
        ranked_p = sorted(
            enumerate(reframed),
            key=lambda pair: (-_bullet_relevance_score(pair[1], jd), pair[0]),
        )
        new_proj_bullets = [b for _, b in ranked_p[:3]]
        if new_proj_bullets != orig_bullets:
            changes.append(
                SectionChange(
                    section=f"Project: {proj.name or 'Project ' + str(idx + 1)}",
                    before="\n".join(f"- {b}" for b in orig_bullets) if orig_bullets else "(No bullets)",
                    after="\n".join(f"- {b}" for b in new_proj_bullets),
                    reason="Rewrote project descriptions into crisp, experienced-grade ATS bullets focused on key deliverables.",
                )
            )
        proj.bullets = new_proj_bullets

    if tailored.certifications:
        tailored.certifications = tailored.certifications[:3]

    # Check if resume lacks quantified metrics and advise user honestly
    all_b = [b for e in tailored.experience for b in e.bullets] + [b for p in tailored.projects for b in p.bullets]
    quant_count = sum(1 for b in all_b if re.search(r"\d+%|\$\d|\b\d{2,}\b", b))
    if all_b and (quant_count / len(all_b)) < 0.45:
        honest_gaps.append(
            f"Only {quant_count}/{len(all_b)} bullets contain numbers/metrics. Consider adding real metrics (e.g., '% faster', 'users served', 'latency reduced') in the editor."
        )

    tailored.raw_text = resume_to_text(tailored)
    return tailored, changes, honest_gaps


def _build_llm_prompt(original: ResumeData, jd_text: str, jd: JDAnalysis) -> str:
    resume_json = original.model_dump(exclude={"raw_text"})
    return f"""You are an expert ATS Resume Optimization Engineer.
Tailor the candidate's resume JSON to the Job Description below so it achieves the highest possible ATS & human recruiter score while remaining 100% TRUTHFUL.

STRICT RULES:
1. NEVER fabricate employers, job titles held in the past, degrees, dates, certifications, or fake metrics/numbers that are not supported by the original resume.
2. STRICT ONE-PAGE PROFESSIONAL FORMAT (300-480 words total):
   - Keep ONLY the highest-impact, JD-relevant points: max 3-4 concise bullets per experience role, max 2-3 bullets per project, and top 12-14 skills.
   - Write in an experienced, authoritative engineering tone (avoid student/beginner phrasing like "gained hands-on experience", "basic", "worked on", "responsible for").
   - Start every bullet with a strong past-tense action verb (e.g., Architected, Engineered, Automated, Scaled, Reduced) and eliminate first-person pronouns ("I", "my", "we", "our").
   - Mirror exact JD terminology where supported by the candidate's background.
3. For any required JD skill NOT found in the candidate's resume, list it in `honest_gap_notes` instead of silently inventing experience.
4. Return ONLY valid JSON matching this exact structure:
{{
  "tailored_resume": <same schema as input resume JSON>,
  "changes": [
    {{"section": "...", "before": "...", "after": "...", "reason": "..."}}
  ],
  "honest_gap_notes": ["..."]
}}

TARGET ROLE: {jd.target_role}
REQUIRED SKILLS: {", ".join(jd.required_skills)}
PREFERRED SKILLS: {", ".join(jd.preferred_skills)}

JOB DESCRIPTION:
{jd_text[:4500]}

ORIGINAL RESUME JSON:
{json.dumps(resume_json, indent=2)}
"""


async def _call_gemini(prompt: str, api_key: str, model_name: str | None) -> dict:
    model = model_name or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.25,
            "responseMimeType": "application/json",
        },
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


async def _call_openai(prompt: str, api_key: str, model_name: str | None) -> dict:
    model = model_name or "gpt-4o-mini"
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.25,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You return only valid JSON for ATS resume tailoring."},
            {"role": "user", "content": prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    text = data["choices"][0]["message"]["content"]
    return json.loads(text)


async def tailor_resume_hybrid(
    original: ResumeData,
    jd_text: str,
    jd: JDAnalysis,
    provider: str = "auto",
    api_key: str | None = None,
    model_name: str | None = None,
    allow_skill_suggestions: bool = True,
) -> Tuple[ResumeData, List[SectionChange], List[str], str]:
    gemini_key = (api_key if provider == "gemini" else None) or (
        api_key if provider == "auto" and api_key and api_key.startswith("AIza") else os.getenv("GEMINI_API_KEY")
    )
    openai_key = (api_key if provider == "openai" else None) or (
        api_key if provider == "auto" and api_key and api_key.startswith("sk-") else os.getenv("OPENAI_API_KEY")
    )

    if provider != "offline":
        prompt = _build_llm_prompt(original, jd_text, jd)
        if provider in ("auto", "gemini") and gemini_key:
            try:
                parsed = await _call_gemini(prompt, gemini_key, model_name)
                t_res = ResumeData.model_validate(parsed["tailored_resume"])
                t_res.raw_text = resume_to_text(t_res)
                changes = [SectionChange.model_validate(c) for c in parsed.get("changes", [])]
                gaps = [str(g) for g in parsed.get("honest_gap_notes", [])]
                return t_res, changes, gaps, f"Gemini AI ({model_name or 'gemini-2.5-flash'})"
            except Exception as exc:
                if provider == "gemini":
                    # Fall back gracefully while noting fallback
                    tailored, changes, gaps = _tailor_offline(original, jd, allow_skill_suggestions)
                    gaps.insert(0, f"Gemini API call failed ({exc}); used built-in Offline ATS Engine.")
                    return tailored, changes, gaps, "Offline ATS Engine (Gemini fallback)"

        if provider in ("auto", "openai") and openai_key:
            try:
                parsed = await _call_openai(prompt, openai_key, model_name)
                t_res = ResumeData.model_validate(parsed["tailored_resume"])
                t_res.raw_text = resume_to_text(t_res)
                changes = [SectionChange.model_validate(c) for c in parsed.get("changes", [])]
                gaps = [str(g) for g in parsed.get("honest_gap_notes", [])]
                return t_res, changes, gaps, f"OpenAI ({model_name or 'gpt-4o-mini'})"
            except Exception as exc:
                if provider == "openai":
                    tailored, changes, gaps = _tailor_offline(original, jd, allow_skill_suggestions)
                    gaps.insert(0, f"OpenAI API call failed ({exc}); used built-in Offline ATS Engine.")
                    return tailored, changes, gaps, "Offline ATS Engine (OpenAI fallback)"

    tailored, changes, gaps = _tailor_offline(original, jd, allow_skill_suggestions)
    return tailored, changes, gaps, "Offline ATS Engine"
