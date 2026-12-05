"""Job-description matcher: matched / partially matched / missing skills + match %."""
from skill_extractor import extract_skills_from_text
from ats_analyzer import tfidf_similarity


def _tokens(skill: str) -> set:
    return {t for t in skill.lower().replace("/", " ").replace("-", " ").split() if len(t) > 1}


def match_resume_to_jd(resume_text: str, jd_text: str) -> dict:
    r, j = set(extract_skills_from_text(resume_text)), set(extract_skills_from_text(jd_text))
    matched = sorted(r & j)
    partial, missing = [], []
    for s in sorted(j - r):
        hit = next((x for x in r if _tokens(s) & _tokens(x)), None)
        (partial if hit else missing).append(f"{s} (you have: {hit})" if hit else s)
        if hit is None:
            pass
    skill_pct = (len(matched) + 0.5 * len(partial)) / len(j) * 100 if j else 0
    sim = tfidf_similarity(resume_text, jd_text)
    pct = round(0.7 * skill_pct + 0.3 * min(sim * 250, 100)) if j else round(min(sim * 250, 100))
    return {"match_pct": min(pct, 100), "matched": matched, "partial": partial, "missing": missing,
            "jd_skills": sorted(j), "similarity": round(sim, 3)}
