"""LLM layer for ResumeIQ (Groq / LLaMA). Keys come from env vars or Streamlit secrets, never from code."""
import os
import time

from groq import Groq

MODELS = [m.strip() for m in os.getenv("GROQ_MODEL", "openai/gpt-oss-120b,openai/gpt-oss-20b").split(",") if m.strip()]
_client = None


def _api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        try:
            import streamlit as st

            def walk(o):
                for k, v in o.items():
                    if str(k).strip().lower() == "groq_api_key" and isinstance(v, str):
                        return v
                    if hasattr(v, "items"):
                        r = walk(v)
                        if r:
                            return r
                return ""

            key = walk(st.secrets)
        except Exception:
            key = ""
    return key.strip().strip(chr(34)).strip(chr(39))


def _get_client() -> Groq:
    global _client
    if _client is None:
        key = _api_key()
        if not key:
            raise RuntimeError("GROQ_API_KEY is not set (add it to .env or Streamlit secrets).")
        _client = Groq(api_key=key)
    return _client


def _ask(system, user, max_tokens=1024, retries=2):
    """Try each model in MODELS (fallback on model-not-found); retry transient errors."""
    last = ""
    for model in MODELS:
        for attempt in range(retries):
            try:
                r = _get_client().chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": system},
                              {"role": "user", "content": user}],
                    max_tokens=max(max_tokens, 2048),
                    temperature=0.4,
                )
                return (r.choices[0].message.content or "").strip()
            except RuntimeError as e:
                return f"AI Error: {e}"
            except Exception as e:
                last = str(e)
                if "model_not_found" in last or "does not exist" in last or "decommissioned" in last:
                    break
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
    return f"AI Error: {last}"


def get_ats_feedback(resume_text, jd_text, ats_score):
    system = "You are an expert ATS specialist and resume coach. Give concise, actionable feedback in bullet points. Use emojis for clarity."
    user = f"ATS SCORE: {ats_score}/100\nRESUME:\n{resume_text[:3000]}\nJOB DESCRIPTION:\n{jd_text[:2000]}\nGive 5 specific actionable improvements. Each bullet starts with an emoji."
    return _ask(system, user)

def rewrite_summary(resume_text, jd_text, candidate_name=""):
    system = "You are a professional resume writer. Write punchy ATS-optimized summaries. 2-3 sentences max."
    user = f"Write a tailored summary.\nRESUME:\n{resume_text[:2500]}\nJOB DESCRIPTION:\n{jd_text[:1500]}\nOutput ONLY the summary, no labels."
    return _ask(system, user)

def generate_roadmap(missing_skills, target_role):
    system = "You are a senior tech career coach. Create realistic specific learning plans as numbered list."
    skills_str = ", ".join(missing_skills) if missing_skills else "No major gaps found"
    user = f"TARGET ROLE: {target_role}\nSKILLS TO LEARN: {skills_str}\nCreate 3-month roadmap with resources, time estimate, and project idea per skill."
    return _ask(system, user)

def improve_bullet_points(bullets_text, target_role):
    system = "You are a resume expert. Transform weak bullets into powerful quantified achievements."
    user = f"TARGET ROLE: {target_role}\nORIGINAL:\n{bullets_text}\nRewrite with action verb, metric, and impact. Output ONLY rewritten bullets."
    return _ask(system, user)

def generate_cover_letter(resume_text, jd_text, company, role):
    system = "You are an expert cover letter writer. Write compelling personalized letters under 350 words."
    user = f"COMPANY: {company}\nROLE: {role}\nRESUME:\n{resume_text[:2500]}\nJD:\n{jd_text[:1500]}\nWrite 3-paragraph cover letter. Sound human."
    return _ask(system, user)

def generate_interview_questions(resume_text, jd_text, role, difficulty):
    system = "You are an expert interviewer. Generate exactly 5 interview questions as a numbered list only. No extra text."
    user = f"Generate 5 {difficulty} level interview questions for: {role}\nCandidate background: {resume_text[:1000]}\nJob context: {jd_text[:500]}"
    return _ask(system, user)

def get_interview_feedback(question, answer, role):
    system = "You are an expert interview coach. Give constructive feedback on the answer."
    user = f"Role: {role}\nQuestion: {question}\nAnswer: {answer}\n\nFeedback format:\nScore: X/10\nStrengths: (2 points)\nImprovements: (2 points)\nBetter approach: (1 sentence)"
    return _ask(system, user)

def chat_with_resume(message, resume_text, jd_text, chat_history, ats_score):
    system = f"You are ResumeIQ, expert AI career coach.\nRESUME:\n{resume_text[:2500]}\nJD:\n{jd_text[:1500]}\nATS SCORE: {ats_score}/100\nBe specific and encouraging. Under 200 words."
    return _ask(system, message)

def recommend_career_paths(resume_text, matched_skills):
    system = "You are a senior career strategist. Suggest realistic career paths."
    user = f"RESUME:\n{resume_text[:2000]}\nSKILLS: {', '.join(matched_skills[:20])}\nRecommend 3 career paths with title, salary range in INR LPA, why fit, one skill gap, top 2 companies hiring."
    return _ask(system, user)

def estimate_salary(role, city, experience, skills):
    system = "You are a salary expert for Indian job market. Give realistic salary information in INR LPA."
    user = f"Role: {role}\nCity: {city or 'India'}\nExperience: {experience} years\nSkills: {', '.join(skills[:15]) if skills else 'General'}\n\nProvide fresher, mid, senior salary ranges, top 5 companies, negotiation tip, market demand."
    return _ask(system, user)

def optimize_linkedin(resume_text, target_role):
    system = "You are a LinkedIn optimization expert. Write compelling keyword-rich LinkedIn content."
    user = f"RESUME:\n{resume_text[:2500]}\nTARGET ROLE: {target_role}\n\nProvide: optimized headline, about section (3 paragraphs), top 10 skills, one visibility tip."
    return _ask(system, user)

def realtime_resume_tailor(resume_text, jd_text):
    system = "You are an expert resume tailoring specialist."
    user = f"RESUME:\n{resume_text[:2500]}\n\nJOB DESCRIPTION:\n{jd_text[:1500]}\n\nProvide: tailored summary, top 10 JD keywords, 3 rewritten bullets, 3 things to remove, ATS score improvement estimate."
    return _ask(system, user)
