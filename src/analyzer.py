"""Deterministic resume-to-job-description compatibility and pruning engine for Pause.

Design rationale:
Rather than asking an LLM to invent an arbitrary match score, Pause decomposes
resume fit into four auditable signals: weighted skill overlap (45%), bigram TF-IDF
cosine similarity (30%), quantified impact density (15%), and ATS structural hygiene (10%).
Each experience bullet is scored individually so candidates know what to prune.
"""

import re
from typing import Dict, List, Set, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.taxonomy import (
    STANDARD_SECTION_HEADERS,
    STRONG_ACTION_VERBS,
    extract_skills,
)

def split_jd_priority(jd_text: str) -> Tuple[Set[str], Set[str]]:
    """Separate job description skills into required (1.0x) and preferred (0.5x) tiers."""
    marker = re.search(
        r"(?i)\b(preferred|nice to have|desirable|bonus qualifications|plus)\b",
        jd_text,
    )
    if not marker:
        return extract_skills(jd_text), set()
    req_skills = extract_skills(jd_text[: marker.start()])
    pref_skills = extract_skills(jd_text[marker.start() :]) - req_skills
    return req_skills, pref_skills

def extract_cv_bullets(cv_text: str) -> List[str]:
    """Extract experience and project bullets from pasted CV text (bulleted or plain lines)."""
    bullets: List[str] = []
    for raw_line in cv_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^[-*\u2022\u25e6\u25aa]\s+", line):
            cleaned = re.sub(r"^[-*\u2022\u25e6\u25aa]\s+", "", line).strip()
            if len(cleaned.split()) >= 5:
                bullets.append(cleaned)
            continue
        # Capture unbulleted lines copied from PDF/DOCX that start with an action verb
        first_word = (
            re.sub(r"[^a-zA-Z]", "", line.split()[0]).lower() if line.split() else ""
        )
        if first_word in STRONG_ACTION_VERBS and len(line.split()) >= 6:
            bullets.append(line)
    if not bullets:
        for para in re.split(r"\n{2,}", cv_text):
            cleaned = " ".join(para.split())
            if len(cleaned.split()) >= 8:
                bullets.append(cleaned)
    return bullets[:45]

def compute_tfidf_similarity(doc_a: str, doc_b: str) -> float:
    """Compute unigram + bigram TF-IDF cosine similarity between two texts (0.0 to 1.0)."""
    if not doc_a.strip() or not doc_b.strip():
        return 0.0
    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=2500)
        mat = vec.fit_transform([doc_a, doc_b])
        score = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return max(0.0, min(1.0, score))
    except ValueError:
        return 0.0

def audit_bullets(
    cv_text: str, jd_text: str, jd_skills: Set[str]
) -> List[Dict[str, object]]:
    """Score each CV bullet for JD alignment and flag irrelevant experience for pruning."""
    bullets = extract_cv_bullets(cv_text)
    if not bullets:
        return []
    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", max_features=2500)
        mat = vec.fit_transform([jd_text] + bullets)
        sims = cosine_similarity(mat[0:1], mat[1:]).flatten()
    except ValueError:
        sims = [0.0] * len(bullets)

    audited = []
    for idx, bullet in enumerate(bullets):
        b_skills = sorted(extract_skills(bullet) & jd_skills)
        relevance = min(100.0, round((float(sims[idx]) * 180.0) + (len(b_skills) * 18.0), 1))
        if relevance >= 35.0 or len(b_skills) >= 2:
            verdict = "Keep (Strong Evidence)"
            reason = (
                f"Matches {len(b_skills)} target skill(s) and aligns closely with JD terminology."
            )
        elif relevance >= 14.0 or len(b_skills) == 1:
            verdict = "Keep (Supporting)"
            reason = "Provides relevant transferable context for the target role."
        else:
            verdict = "Prune / Condense"
            reason = (
                "Zero target skill hits and minimal lexical overlap with this JD; "
                "remove or condense to save space."
            )
        audited.append(
            {
                "bullet": bullet,
                "relevance_score": relevance,
                "matched_skills": b_skills,
                "verdict": verdict,
                "reason": reason,
            }
        )
    return audited

def audit_ats_hygiene(cv_text: str, bullets: List[str]) -> Dict[str, object]:
    """Audit structural ATS parseability, action-verb openings, and quantified metrics."""
    lines = [ln.strip().lower().rstrip(":") for ln in cv_text.splitlines() if ln.strip()]
    found_headers = sorted({ln for ln in lines if ln in STANDARD_SECTION_HEADERS})
    has_email = bool(
        re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", cv_text)
    )
    has_link = bool(
        re.search(r"(github\.com|linkedin\.com|https?://)", cv_text, re.IGNORECASE)
    )
    table_rows = sum(1 for ln in cv_text.splitlines() if ln.count("|") >= 3)
    has_tables = "\t" in cv_text or table_rows >= 2

    verb_hits = 0
    metric_hits = 0
    for b in bullets:
        first_word = (
            re.sub(r"[^a-zA-Z]", "", b.split()[0]).lower() if b.split() else ""
        )
        if first_word in STRONG_ACTION_VERBS:
            verb_hits += 1
        if re.search(
            r"(\d+%|\$\d+|\b\d+[kKmMbB]\b|\b\d+\+?\s*(ms|sec|users|rows|records|postings|apis|endpoints|hours|days))",
            b,
            re.IGNORECASE,
        ):
            metric_hits += 1

    total_b = max(1, len(bullets))
    verb_ratio = verb_hits / total_b
    metric_ratio = metric_hits / total_b
    impact_score = round(((verb_ratio * 0.5) + (metric_ratio * 0.5)) * 100, 1)

    hdr_str = ", ".join(found_headers) if found_headers else "none"
    checks = [
        {
            "check": "Contact email detected",
            "passed": has_email,
            "detail": "Required by ATS parsers to index candidate contact details.",
        },
        {
            "check": "Portfolio or GitHub/LinkedIn link",
            "passed": has_link,
            "detail": "Technical recruiters verify code repositories and live demos early.",
        },
        {
            "check": "Standard ATS section headings",
            "passed": len(found_headers) >= 2,
            "detail": f"Detected headings: {hdr_str}.",
        },
        {
            "check": "Single-column plain text layout",
            "passed": not has_tables,
            "detail": "Tab or pipe-delimited tables often scramble reading order in older ATS systems.",
        },
        {
            "check": "Strong action-verb bullet openings",
            "passed": verb_ratio >= 0.5,
            "detail": f"{verb_hits} of {len(bullets)} bullets open with an engineering or impact verb.",
        },
        {
            "check": "Quantified outcomes in bullets",
            "passed": metric_ratio >= 0.35,
            "detail": f"{metric_hits} of {len(bullets)} bullets include measurable scale or metrics.",
        },
    ]
    hygiene_score = round(
        (sum(1 for c in checks if c["passed"]) / len(checks)) * 100, 1
    )
    return {
        "hygiene_score": hygiene_score,
        "impact_score": impact_score,
        "checks": checks,
    }

def analyze_compatibility(cv_text: str, jd_text: str) -> Dict[str, object]:
    """Run full deterministic compatibility, missing-skill, ATS, and bullet-pruning audit."""
    cv_skills = extract_skills(cv_text)
    req_skills, pref_skills = split_jd_priority(jd_text)
    all_jd_skills = req_skills | pref_skills

    matched_req = sorted(cv_skills & req_skills)
    missing_req = sorted(req_skills - cv_skills)
    matched_pref = sorted(cv_skills & pref_skills)
    missing_pref = sorted(pref_skills - cv_skills)

    denom = (len(req_skills) * 1.0) + (len(pref_skills) * 0.5)
    skill_score = (
        round(
            (((len(matched_req) * 1.0) + (len(matched_pref) * 0.5)) / denom) * 100,
            1,
        )
        if denom > 0
        else 0.0
    )
    semantic_score = min(
        100.0, round(compute_tfidf_similarity(cv_text, jd_text) * 240.0, 1)
    )

    bullet_audit = audit_bullets(cv_text, jd_text, all_jd_skills)
    ats = audit_ats_hygiene(cv_text, [b["bullet"] for b in bullet_audit])
    overall = round(
        (skill_score * 0.45)
        + (semantic_score * 0.30)
        + (ats["impact_score"] * 0.15)
        + (ats["hygiene_score"] * 0.10),
        1,
    )
    prune_candidates = [
        b for b in bullet_audit if b["verdict"] == "Prune / Condense"
    ]

    return {
        "overall_score": overall,
        "breakdown": {
            "skill_coverage_pct": skill_score,
            "domain_similarity_pct": semantic_score,
            "impact_density_pct": ats["impact_score"],
            "ats_hygiene_pct": ats["hygiene_score"],
        },
        "skills": {
            "matched_required": matched_req,
            "missing_required": missing_req,
            "matched_preferred": matched_pref,
            "missing_preferred": missing_pref,
            "extra_cv_skills": sorted(cv_skills - all_jd_skills),
        },
        "ats_checks": ats["checks"],
        "bullets": bullet_audit,
        "prune_count": len(prune_candidates),
    }

