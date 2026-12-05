import streamlit as st
import db
from auth_ui import require_login
from jd_matcher import match_resume_to_jd
from ats_analyzer import full_ats_report
from resume_parser import extract_text_from_pdf, detect_sections, clean_text
from ai_resume_coach import realtime_resume_tailor

st.set_page_config(page_title="Job Match | ResumeIQ", layout="wide")
uid = require_login()
st.header("Job Description Matcher")

up = st.file_uploader("Upload resume (PDF)", type=["pdf"])
if up and up.size > 5 * 1024 * 1024:
    st.error("File too large (max 5 MB)."); st.stop()
if up and "resume_text" not in st.session_state or (up and st.session_state.get("_fn") != up.name):
    st.session_state.resume_text = clean_text(extract_text_from_pdf(up.read())); st.session_state._fn = up.name
resume = st.text_area("Resume text", st.session_state.get("resume_text", ""), height=200)
jd = st.text_area("Paste the job description", height=200)
c1, c2 = st.columns(2)
company, role = c1.text_input("Company"), c2.text_input("Role")

if st.button("Analyze match", type="primary") and resume.strip() and jd.strip():
    m = match_resume_to_jd(resume, jd)
    rep = full_ats_report(resume, jd, detect_sections(resume))
    st.session_state.result = (m, rep)
    db.add_score(uid, rep["overall"], m["match_pct"])

if "result" in st.session_state:
    m, rep = st.session_state.result
    a, b = st.columns(2)
    a.metric("Job match", f"{m['match_pct']}%"); b.metric("ATS score", f"{rep['overall']}/100")
    st.success("Matched: " + (", ".join(m["matched"]) or "none"))
    st.warning("Partial: " + (", ".join(m["partial"]) or "none"))
    st.error("Missing: " + (", ".join(m["missing"]) or "none"))
    for r in rep["recommendations"]: st.write("•", r)
    d1, d2 = st.columns(2)
    if d1.button("Tailor my resume with AI"):
        with st.spinner("Tailoring..."):
            st.session_state.tailored = realtime_resume_tailor(resume, jd)
    if d2.button("Save to tracker"):
        db.add_application(uid, company or "Unknown", role or "Unknown", m["match_pct"], jd); st.toast("Saved to tracker")
if "tailored" in st.session_state:
    st.subheader("Tailored resume")
    st.write(st.session_state.tailored)
    st.download_button("Download .txt", st.session_state.tailored, "tailored_resume.txt")
