"""
app.py  —  ResumeIQ | AI Career Intelligence Platform
Run with: streamlit run app.py
"""

import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import db
import secrets

from auth_ui import require_login
from resume_parser   import extract_text_from_pdf, detect_sections, extract_contact_info, clean_text
from skill_extractor import extract_skills_from_text, compute_skill_gap, group_skills_by_category
from ats_analyzer    import full_ats_report
from ai_resume_coach import (
    get_ats_feedback, rewrite_summary, generate_roadmap,
    improve_bullet_points, generate_cover_letter,
    generate_interview_questions, get_interview_feedback,
    chat_with_resume, recommend_career_paths,
    estimate_salary, optimize_linkedin, realtime_resume_tailor,
)
from job_search      import search_jobs
from resume_builder  import build_resume_pdf

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ResumeIQ – AI Career Intelligence",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global Login Gate ─────────────────────────────────────────────────────────
# If no uid in session_state, render a clean centered login/signup page and stop
if "uid" not in st.session_state:
    # Hide sidebar and Streamlit's automatic navigation on login screen
    st.markdown("""
    <style>
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="stSidebarNav"] { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

    # Centered login container
    st.markdown("""
    <div style='
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        min-height: 70vh;
        text-align: center;
        padding: var(--space-6);
    '>
      <div style='
          font-family: "DM Sans", sans-serif;
          font-size: var(--text-4xl);
          font-weight: 600;
          color: var(--fg);
          letter-spacing: normal;
          margin-bottom: var(--space-2);
      '>ResumeIQ</div>
      <div style='
          font-size: var(--text-lg);
          color: var(--fg-muted);
          margin-bottom: var(--space-8);
          max-width: 480px;
      '>Analyze. Improve. Apply.</div>
      <div style='
          font-size: var(--text-base);
          color: var(--fg-subtle);
          margin-bottom: var(--space-10);
          max-width: 480px;
          line-height: 1.6;
      '>Your AI career intelligence platform — ATS scoring, skill gap analysis, mock interviews, resume building, and live job search, all in one place.</div>
    </div>
    """, unsafe_allow_html=True)

    # Login/Signup tabs
    tab_in, tab_up = st.tabs(["Log in", "Sign up"])

    with tab_in:
        st.markdown("")  # spacing
        e = st.text_input("Email", key="li_e", label_visibility="collapsed", placeholder="Email")
        p = st.text_input("Password", type="password", key="li_p", label_visibility="collapsed", placeholder="Password")
        if st.button("Log in", use_container_width=True):
            import db
            uid, err = db.login(e, p)
            if uid:
                st.session_state.update(uid=uid, email=e.strip().lower())
                st.rerun()
            else:
                st.error(err)

    with tab_up:
        st.markdown("")  # spacing
        e = st.text_input("Email", key="su_e", label_visibility="collapsed", placeholder="Email")
        p = st.text_input("Password (8+ chars, letters + numbers)", type="password", key="su_p", label_visibility="collapsed", placeholder="Password")
        if st.button("Create account", use_container_width=True):
            import db
            uid, err = db.signup(e, p)
            if uid:
                st.session_state.update(uid=uid, email=e.strip().lower())
                st.rerun()
            else:
                st.error(err)

    # Continue as Guest button
    st.markdown("<div style='margin-top: var(--space-6);'></div>", unsafe_allow_html=True)
    if st.button("Continue as guest", use_container_width=True, type="secondary"):
        import db
        # Generate random guest credentials
        rand = secrets.token_hex(4)  # 8 random chars
        guest_email = f"guest_{rand}@guest.local"
        guest_password = secrets.token_urlsafe(12)
        uid, err = db.signup(guest_email, guest_password)
        if uid:
            st.session_state.update(uid=uid, email=guest_email, is_guest=True)
            st.rerun()
        else:
            st.error(err)

    st.stop()

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&display=swap');

:root {
  /* Paper/ink neutral ramp — warm, not blue */
  --bg: #faf9f6;           /* paper */
  --bg-elevated: #ffffff;  /* raised surface */
  --fg: #1a1a1a;           /* ink */
  --fg-muted: #6b6b6b;     /* muted ink */
  --fg-subtle: #a3a3a3;    /* subtle ink */
  --hairline: #e8e6e1;     /* paper fiber */
  --hairline-strong: #d4d1ca;

  /* Ember/coral accent — the highlighter */
  --accent: #e85d3a;       /* ember */
  --accent-hover: #d14a2e;
  --accent-light: #fef3f0; /* 6% accent tint */

  /* Functional colors (used sparingly, only for meaning) */
  --success: #1a7f37;
  --success-light: #f0fdf4;
  --warning: #b85c00;
  --warning-light: #fffbeb;
  --error: #c02828;
  --error-light: #fef2f2;

  /* Radius scale */
  --r-sm: 4px;
  --r-md: 8px;
  --r-lg: 12px;
  --r-xl: 16px;
  --r-full: 999px;

  /* Spacing scale (4px base) */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;

  /* Type scale */
  --text-xs: 12px;
  --text-sm: 14px;
  --text-base: 16px;
  --text-lg: 18px;
  --text-xl: 20px;
  --text-2xl: 24px;
  --text-3xl: 30px;
  --text-4xl: 36px;
}

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif !important; }
.stApp { background: var(--bg) !important; color: var(--fg) !important; }

/* Sidebar — quiet, paper-like */
section[data-testid="stSidebar"] {
  background: var(--bg-elevated) !important;
  border-right: 1px solid var(--hairline) !important;
}
section[data-testid="stSidebar"] * { color: var(--fg) !important; }
section[data-testid="stSidebar"] .stMarkdown { color: var(--fg) !important; }

.block-container {
  padding-top: var(--space-6) !important;
  padding-bottom: var(--space-10) !important;
  max-width: 1200px !important;
}

/* Metrics — clean, no gradient text */
[data-testid="stMetric"] {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--space-4) var(--space-5) !important;
}
[data-testid="stMetricLabel"] {
  font-size: var(--text-sm) !important;
  font-weight: 500 !important;
  color: var(--fg-muted) !important;
  text-transform: none !important;
  letter-spacing: normal !important;
}
[data-testid="stMetricValue"] {
  font-family: 'DM Sans', sans-serif !important;
  font-size: var(--text-3xl) !important;
  font-weight: 600 !important;
  color: var(--fg) !important;
  line-height: 1.2 !important;
}
[data-testid="stMetricDelta"] {
  font-size: var(--text-sm) !important;
  color: var(--fg-muted) !important;
}

/* Buttons — solid, purposeful */
.stButton > button {
  background: var(--accent) !important;
  border: none !important;
  color: white !important;
  border-radius: var(--r-md) !important;
  font-weight: 500 !important;
  font-size: var(--text-sm) !important;
  padding: var(--space-2) var(--space-4) !important;
  transition: background-color 0.15s ease, transform 0.05s ease !important;
}
.stButton > button:hover {
  background: var(--accent-hover) !important;
  opacity: 1 !important;
}
.stButton > button:active {
  transform: scale(0.98) !important;
}
.stButton > button:focus-visible {
  outline: 2px solid var(--accent) !important;
  outline-offset: 2px !important;
}

/* Secondary button style */
.stButton > button[kind="secondary"] {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
  color: var(--fg) !important;
}
.stButton > button[kind="secondary"]:hover {
  background: var(--accent-light) !important;
  border-color: var(--accent) !important;
}

/* Tabs — clean underline style */
.stTabs [data-baseweb="tab-list"] {
  background: transparent !important;
  border-bottom: 1px solid var(--hairline) !important;
  border-radius: 0 !important;
  gap: var(--space-6) !important;
  padding-bottom: var(--space-1) !important;
}
.stTabs [data-baseweb="tab"] {
  background: transparent !important;
  border: none !important;
  color: var(--fg-muted) !important;
  font-weight: 500 !important;
  font-size: var(--text-sm) !important;
  padding: var(--space-3) 0 !important;
  border-radius: 0 !important;
}
.stTabs [aria-selected="true"] {
  background: transparent !important;
  color: var(--accent) !important;
  border-bottom: 2px solid var(--accent) !important;
  margin-bottom: -1px !important;
}

/* File uploader — paper-like */
[data-testid="stFileUploader"] {
  background: var(--bg-elevated) !important;
  border: 1px dashed var(--hairline-strong) !important;
  border-radius: var(--r-lg) !important;
}
[data-testid="stFileUploader"]:hover {
  border-color: var(--accent) !important;
  background: var(--accent-light) !important;
}

/* Inputs — clean */
textarea, input[type="text"], input[type="email"], input[type="password"],
input[type="number"], input[type="search"], .stTextInput input, .stTextArea textarea,
.stSelectbox [data-baseweb="select"] > div {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
  border-radius: var(--r-md) !important;
  color: var(--fg) !important;
  font-size: var(--text-base) !important;
  padding: var(--space-2) var(--space-3) !important;
  transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
}
textarea:focus, input:focus, .stTextInput input:focus, .stTextArea textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px var(--accent-light) !important;
  outline: none !important;
}

/* Chat bubbles — document-like */
.chat-ai, .chat-user {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--space-3) var(--space-4) !important;
  margin: var(--space-2) 0 !important;
  color: var(--fg) !important;
  font-size: var(--text-base) !important;
  line-height: 1.6 !important;
}
.chat-ai {
  border-left: 2px solid var(--accent) !important;
}
.chat-user {
  text-align: right !important;
  border-right: 2px solid var(--accent) !important;
  margin-left: auto !important;
  max-width: 85% !important;
}

/* Chips — quiet, text-like */
.metric-chip {
  display: inline-block;
  padding: var(--space-1) var(--space-3) !important;
  border-radius: var(--r-full) !important;
  font-size: var(--text-xs) !important;
  font-weight: 500 !important;
  margin: var(--space-1) !important;
  border: 1px solid var(--hairline) !important;
  background: var(--bg-elevated) !important;
  color: var(--fg) !important;
}

/* Feature cards — raised paper */
.feature-card {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline) !important;
  border-radius: var(--r-lg) !important;
  padding: var(--space-5) !important;
  margin: var(--space-3) 0 !important;
}

/* Dividers */
hr, .stMarkdown hr {
  border: none !important;
  border-top: 1px solid var(--hairline) !important;
  margin: var(--space-6) 0 !important;
}

/* Progress bar — quiet */
.stProgress > div > div {
  background: var(--accent) !important;
  border-radius: var(--r-full) !important;
}
.stProgress > div {
  background: var(--hairline) !important;
  border-radius: var(--r-full) !important;
  height: 6px !important;
}

/* Expander */
.streamlit-expanderHeader {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline) !important;
  border-radius: var(--r-md) !important;
  font-weight: 500 !important;
  color: var(--fg) !important;
}
.streamlit-expanderContent {
  border: 1px solid var(--hairline) !important;
  border-top: none !important;
  border-radius: 0 0 var(--r-md) var(--r-md) !important;
  background: var(--bg) !important;
  padding: var(--space-4) !important;
}

/* Selectbox */
.stSelectbox [data-baseweb="select"] > div {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
}
.stSelectbox [data-baseweb="popover"] {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
}

/* Slider */
.stSlider [data-baseweb="slider"] {
  color: var(--accent) !important;
}

/* Download button */
.stDownloadButton > button {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
  color: var(--fg) !important;
}
.stDownloadButton > button:hover {
  background: var(--accent-light) !important;
  border-color: var(--accent) !important;
}

/* Link button */
.stLinkButton > a {
  background: var(--accent) !important;
  color: white !important;
  border-radius: var(--r-md) !important;
}
.stLinkButton > a:hover {
  background: var(--accent-hover) !important;
}

/* Info/warning/error boxes — quiet */
.stAlert {
  border-radius: var(--r-md) !important;
  border: 1px solid var(--hairline-strong) !important;
  background: var(--bg-elevated) !important;
}
.stAlert.info {
  border-left: 3px solid var(--accent) !important;
}
.stAlert.success {
  border-left: 3px solid var(--success) !important;
}
.stAlert.warning {
  border-left: 3px solid var(--warning) !important;
}
.stAlert.error {
  border-left: 3px solid var(--error) !important;
}

/* Dataframe */
.stDataFrame {
  border: 1px solid var(--hairline) !important;
  border-radius: var(--r-lg) !important;
  overflow: hidden !important;
}

/* Headings — calm hierarchy */
h1, h2, h3, h4, h5, h6 {
  font-family: 'DM Sans', sans-serif !important;
  font-weight: 600 !important;
  color: var(--fg) !important;
  line-height: 1.3 !important;
  letter-spacing: normal !important;
  text-transform: none !important;
}
h1 { font-size: var(--text-4xl) !important; }
h2 { font-size: var(--text-3xl) !important; }
h3 { font-size: var(--text-2xl) !important; }
h4 { font-size: var(--text-xl) !important; }
h5 { font-size: var(--text-lg) !important; }
h6 { font-size: var(--text-base) !important; }

/* Body text */
p, li, span, div {
  color: var(--fg) !important;
  line-height: 1.6 !important;
}
.stMarkdown p { color: var(--fg) !important; }

/* Caption / muted text */
.stCaption, .stMarkdown small, [data-testid="stCaption"] {
  color: var(--fg-muted) !important;
  font-size: var(--text-sm) !important;
}

/* Sidebar radio — clean list */
section[data-testid="stSidebar"] .stRadio > label {
  display: block !important;
  padding: var(--space-2) var(--space-3) !important;
  margin: var(--space-1) 0 !important;
  border-radius: var(--r-md) !important;
  cursor: pointer !important;
  font-weight: 500 !important;
  color: var(--fg) !important;
  font-size: var(--text-sm) !important;
  transition: background-color 0.15s ease, color 0.15s ease !important;
}
section[data-testid="stSidebar"] .stRadio > label:hover {
  background: var(--accent-light) !important;
  color: var(--accent) !important;
}
section[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"] {
  color: inherit !important;
}
section[data-testid="stSidebar"] .stRadio input:checked + label {
  background: var(--accent) !important;
  color: white !important;
}

/* Number input */
.stNumberInput input {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--hairline-strong) !important;
  border-radius: var(--r-md) !important;
}

/* Spinner */
.stSpinner > div {
  border-top-color: var(--accent) !important;
}

/* Plotly charts — will be handled in chart code */
.js-plotly-plot {
  background: transparent !important;
}

/* Hide Streamlit's automatic navigation */
[data-testid="stSidebarNav"] {
  display: none !important;
}

</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "resume_text":          "",
        "jd_text":              "",
        "ats_report":           None,
        "contact_info":         {},
        "sections":             {},
        "resume_skills":        [],
        "jd_skills":            [],
        "chat_history":         [],
        "analyzed":             False,
        "interview_questions":  [],
        "interview_answers":    [],
        "current_q":            0,
        "interview_role":       "",
        "applications":         [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: var(--space-3) 0 var(--space-5)'>
      <div style='font-family:"DM Sans",sans-serif;font-size:var(--text-2xl);
                  font-weight:600;color:var(--fg);letter-spacing:normal'>
        ResumeIQ</div>
      <div style='font-size:var(--text-xs);color:var(--fg-muted);margin-top:var(--space-1)'>
        Analyze. Improve. Apply.</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "ATS Analysis",
            "Skill Gap",
            "Career Match",
            "Learning Roadmap",
            "Resume Feedback",
            "Live Jobs",
            "Resume Chatbot",
            "Resume Builder",
            "Mock Interview",
            "Salary Estimator",
            "LinkedIn Optimizer",
            "Real-time Tailoring",
            "Application Tracker",
            "My Resumes",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Upload Resume**")
    pdf_file = st.file_uploader("", type=["pdf"], label_visibility="collapsed")
    if pdf_file:
        raw_bytes = pdf_file.read()
        text = clean_text(extract_text_from_pdf(raw_bytes))
        st.session_state.resume_text   = text
        st.session_state.sections      = detect_sections(text)
        st.session_state.contact_info  = extract_contact_info(text)
        st.session_state.resume_skills = extract_skills_from_text(text)
        st.success(f"{pdf_file.name}")

    st.markdown("**Job Description**")
    jd = st.text_area("", placeholder="Paste job description…",
                      height=100, label_visibility="collapsed", key="jd_input")
    if jd:
        st.session_state.jd_text   = jd
        st.session_state.jd_skills = extract_skills_from_text(jd)

    if st.button("Analyze Now", use_container_width=True):
        if not st.session_state.resume_text:
            st.error("Please upload a resume first.")
        else:
            with st.spinner("Analyzing your resume…"):
                st.session_state.ats_report = full_ats_report(
                    st.session_state.resume_text,
                    st.session_state.jd_text or "general tech role",
                    st.session_state.sections,
                )
                st.session_state.analyzed = True
            st.success("Analysis complete")

    st.markdown("---")
    # Guest notice
    if st.session_state.get("is_guest"):
        st.markdown("""
        <div style='
            background: var(--warning-light);
            border: 1px solid var(--warning);
            border-radius: var(--r-md);
            padding: var(--space-3) var(--space-4);
            margin-bottom: var(--space-3);
            font-size: var(--text-sm);
            color: var(--warning);
        '>
            ⚠ Guest session: your data is deleted when you log out.
        </div>
        """, unsafe_allow_html=True)

    if st.button("Log out", use_container_width=True, type="secondary"):
        if st.session_state.get("is_guest"):
            import db
            db.delete_account(st.session_state["uid"])
        st.session_state.clear()
        st.rerun()

def need_analysis():
    st.info("Upload your resume and click **Analyze Now** to get started.")


# ═══════════════════════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
if page == "Dashboard":
    st.markdown("### Resume Analysis Dashboard")

    if not st.session_state.analyzed:
        need_analysis()
        st.markdown("---")
        st.markdown("#### What ResumeIQ does")
        cols = st.columns(3)
        feats = [
            ("ATS Scoring",      "Score your resume against a job description"),
            ("Skill Gap",        "See exactly which skills you're missing"),
            ("Mock Interview",   "Practice with AI and get detailed feedback"),
        ]
        for col, (title, desc) in zip(cols, feats):
            col.markdown(f"**{title}**\n\n{desc}")
    else:
        r   = st.session_state.ats_report
        gap = r["skills"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("ATS Score",      f"{r['overall']}%")
        c2.metric("Skills Matched",  f"{len(gap['matched'])}/{len(gap['matched'])+len(gap['missing'])}")
        c3.metric("Keyword Match",   f"{r['keyword']['score']}%")
        c4.metric("Impact Score",    f"{r['impact']['score']}%")

        st.markdown("---")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### ATS Breakdown")
            cats = ["Keywords","Format","Sections","Impact","Skills"]
            vals = [r["keyword"]["score"], r["format"]["score"],
                    r["sections"]["score"], r["impact"]["score"], gap["score_pct"]]
            # Use ember accent color for all bars
            fig = go.Figure(go.Bar(
                x=vals, y=cats, orientation="h",
                marker=dict(color="#e85d3a"),
                text=[f"{v}%" for v in vals], textposition="outside",
                textfont=dict(color="#1a1a1a", size=12),
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="var(--fg)", size=12),
                margin=dict(l=10,r=40,t=10,b=10),
                xaxis=dict(range=[0,115], showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False), height=220,
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.markdown("#### Skill Match")
            matched_count = len(gap["matched"])
            missing_count = max(len(gap["missing"]), 1)
            fig2 = go.Figure(go.Pie(
                labels=["Matched","Missing"],
                values=[matched_count, missing_count],
                hole=0.7,
                marker=dict(colors=["#1a7f37", "#c02828"]),
                textinfo="none",
            ))
            fig2.add_annotation(
                text=f"{gap['score_pct']}%",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=28, color="#1a1a1a"),
            )
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                showlegend=True, height=220,
                font=dict(color="#1a1a1a"),
                margin=dict(l=10,r=10,t=10,b=10),
                legend=dict(orientation="h", y=-0.1),
            )
            st.plotly_chart(fig2, use_container_width=True)

        if r["recommendations"]:
            st.markdown("#### Top Recommendations")
            for rec in r["recommendations"]:
                st.markdown(f"- {rec}")


# ══════════════════════════════════════════════════════════════════════════════
# ATS ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "ATS Analysis":
    st.markdown("### ATS Analysis")
    if not st.session_state.analyzed:
        need_analysis()
    else:
        r = st.session_state.ats_report
        c1,c2,c3,c4,c5 = st.columns(5)
        c1.metric("Overall",  f"{r['overall']}%")
        c2.metric("Keywords", f"{r['keyword']['score']}%")
        c3.metric("Format",   f"{r['format']['score']}%")
        c4.metric("Sections", f"{r['sections']['score']}%")
        c5.metric("Impact",   f"{r['impact']['score']}%")
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### What's Working")
            for s in r["sections"]["present"]:
                st.markdown(f"**{s.title()}** section detected")
            if r["impact"]["has_metrics"]:
                st.markdown("Quantified achievements found")
            if r["impact"]["action_verbs"]:
                st.markdown(f"Action verbs: {', '.join(r['impact']['action_verbs'][:6])}")
        with col2:
            st.markdown("#### Issues Found")
            for issue in r["format"]["issues"]:
                st.markdown(f"- {issue}")
            for missing in r["sections"]["missing"]:
                st.markdown(f"- Missing: **{missing.title()}**")
        st.markdown("---")
        if st.button("Get AI Feedback"):
            with st.spinner("Analyzing…"):
                feedback = get_ats_feedback(
                    st.session_state.resume_text,
                    st.session_state.jd_text,
                    r["overall"],
                )
            st.markdown(feedback)


# ══════════════════════════════════════════════════════════════════════════════
# SKILL GAP
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Skill Gap":
    st.markdown("### Skill Gap")
    if not st.session_state.resume_skills:
        need_analysis()
    else:
        gap = compute_skill_gap(
            st.session_state.resume_skills,
            st.session_state.jd_skills
        ) if st.session_state.jd_skills else {
            "matched": st.session_state.resume_skills,
            "missing": [], "extra": [], "score_pct": 100
        }
        c1,c2,c3 = st.columns(3)
        c1.metric("Matched",   len(gap["matched"]))
        c2.metric("Missing",   len(gap["missing"]))
        c3.metric("Match Rate",f"{gap['score_pct']}%")
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Your Skills")
            grouped = group_skills_by_category(st.session_state.resume_skills)
            for cat, skills in grouped.items():
                st.markdown(f"**{cat}**")
                chips = " ".join(f'<span class="metric-chip">{s}</span>' for s in skills)
                st.markdown(chips, unsafe_allow_html=True)
                st.markdown("")
        with col2:
            st.markdown("#### Missing Skills" if gap["missing"] else "#### No Gaps")
            if gap["missing"]:
                for s in gap["missing"]:
                    st.markdown(f'<span class="metric-chip">{s}</span>', unsafe_allow_html=True)
            else:
                st.success("Your skills fully cover the JD.")


# ══════════════════════════════════════════════════════════════════════════════
# CAREER MATCH
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Career Match":
    st.markdown("### Career Match")
    if not st.session_state.resume_text:
        need_analysis()
    else:
        if st.button("Generate Career Recommendations"):
            with st.spinner("Analyzing your career potential…"):
                recs = recommend_career_paths(
                    st.session_state.resume_text,
                    st.session_state.resume_skills,
                )
            st.markdown(recs)


# ══════════════════════════════════════════════════════════════════════════════
# LEARNING ROADMAP
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Learning Roadmap":
    st.markdown("### Learning Roadmap")
    target_role = st.text_input("Target Role", placeholder="Senior ML Engineer")
    missing = st.session_state.ats_report["skills"]["missing"] if st.session_state.ats_report else []
    if st.button("Generate Roadmap"):
        if not target_role:
            st.warning("Please enter your target role.")
        else:
            with st.spinner("Building your roadmap…"):
                roadmap = generate_roadmap(missing, target_role)
            st.markdown(roadmap)


# ══════════════════════════════════════════════════════════════════════════════
# RESUME FEEDBACK
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Resume Feedback":
    st.markdown("### Resume Feedback")
    if not st.session_state.resume_text:
        need_analysis()
    else:
        tab1, tab2, tab3 = st.tabs(["Rewrite Summary", "Improve Bullets", "Cover Letter"])

        with tab1:
            if st.button("Rewrite My Summary"):
                with st.spinner("Writing…"):
                    s = rewrite_summary(st.session_state.resume_text, st.session_state.jd_text)
                st.success(s)

        with tab2:
            role    = st.text_input("Target role", placeholder="Senior ML Engineer")
            bullets = st.text_area("Paste your bullets", height=150)
            if st.button("Improve Bullets"):
                if bullets and role:
                    with st.spinner("Rewriting…"):
                        improved = improve_bullet_points(bullets, role)
                    st.success(improved)

        with tab3:
            col1, col2 = st.columns(2)
            company = col1.text_input("Company", placeholder="Google")
            role    = col2.text_input("Role",    placeholder="ML Engineer")
            if st.button("Generate Cover Letter"):
                if company and role:
                    with st.spinner("Writing…"):
                        letter = generate_cover_letter(
                            st.session_state.resume_text,
                            st.session_state.jd_text,
                            company, role,
                        )
                    st.markdown(letter)
                    st.download_button("Download", letter, file_name="cover_letter.txt")


# ══════════════════════════════════════════════════════════════════════════════
# LIVE JOBS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Live Jobs":
    st.markdown("### Live Jobs")
    col1, col2, col3 = st.columns([2,1,1])
    query    = col1.text_input("Search", placeholder="ML Engineer", label_visibility="collapsed")
    location = col2.text_input("Location", value="Remote",          label_visibility="collapsed")
    search   = col3.button("Search", use_container_width=True)

    if search or not query:
        q = query or "machine learning engineer"
        with st.spinner("Fetching jobs…"):
            jobs = search_jobs(q, location)
        for job in jobs:
            col1, col2 = st.columns([4,1])
            with col1:
                st.markdown(f"**{job['title']}** — {job['company']}")
                st.caption(f"{job['location']}  |  {job['salary']}  |  {job['posted']}")
            with col2:
                if job.get("url") and job["url"] != "#":
                    st.link_button("Apply", job["url"])
            st.markdown("---")


# ══════════════════════════════════════════════════════════════════════════════
# RESUME CHATBOT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Resume Chatbot":
    st.markdown("### AI Resume Coach")
    if not st.session_state.resume_text:
        need_analysis()
    else:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f'<div class="chat-user">{msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-ai">{msg["content"]}</div>', unsafe_allow_html=True)

        user_msg = st.chat_input("Ask me anything about your resume")
        if user_msg:
            st.session_state.chat_history.append({"role": "user", "content": user_msg})
            with st.spinner("Thinking…"):
                ats_score = st.session_state.ats_report["overall"] if st.session_state.ats_report else 0
                reply = chat_with_resume(
                    user_msg,
                    st.session_state.resume_text,
                    st.session_state.jd_text,
                    st.session_state.chat_history[:-1],
                    ats_score,
                )
            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            st.rerun()

        if st.button("Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# RESUME BUILDER
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Resume Builder":
    st.markdown("### Resume Builder")
    tab1, tab2, tab3, tab4 = st.tabs(["Personal", "Experience", "Education & Skills", "Export"])

    with tab1:
        col1, col2 = st.columns(2)
        name     = col1.text_input("Full Name",    key="b_name",  placeholder="Jane Smith")
        title    = col2.text_input("Job Title",    key="b_title", placeholder="ML Engineer")
        email    = col1.text_input("Email",        key="b_email", placeholder="jane@email.com")
        phone    = col2.text_input("Phone",        key="b_phone", placeholder="+91 9876543210")
        linkedin = col1.text_input("LinkedIn",     key="b_li",    placeholder="janesmith")
        github   = col2.text_input("GitHub",       key="b_gh",    placeholder="janesmith")
        location = st.text_input("Location",       key="b_loc",   placeholder="Pune, India")
        summary  = st.text_area("Summary",         key="b_sum",   height=100,
                                placeholder="2-3 sentences about your expertise")

    with tab2:
        exp_entries = []
        n_exp = st.number_input("Number of positions", 1, 6, 2, key="n_exp")
        for i in range(int(n_exp)):
            with st.expander(f"Position {i+1}", expanded=(i==0)):
                role     = st.text_input("Role",     key=f"e_role_{i}", placeholder="ML Engineer")
                company  = st.text_input("Company",  key=f"e_comp_{i}", placeholder="Google")
                duration = st.text_input("Duration", key=f"e_dur_{i}",  placeholder="Jan 2022 – Present")
                bullets  = st.text_area("Achievements", key=f"e_bul_{i}", height=100,
                                        placeholder="Reduced latency by 40%")
                exp_entries.append({
                    "role": role, "company": company, "duration": duration,
                    "bullets": [b.lstrip("•- ").strip() for b in bullets.splitlines() if b.strip()]
                })

    with tab3:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Education")
            edu_entries = []
            n_edu = st.number_input("Degrees", 1, 4, 1, key="n_edu")
            for i in range(int(n_edu)):
                degree = st.text_input("Degree", key=f"d_deg_{i}", placeholder="B.Tech CS")
                school = st.text_input("School", key=f"d_sch_{i}", placeholder="IIT Bombay")
                year   = st.text_input("Year",   key=f"d_yr_{i}",  placeholder="2021")
                gpa    = st.text_input("GPA",    key=f"d_gpa_{i}", placeholder="8.9/10")
                edu_entries.append({"degree": degree, "school": school, "year": year, "gpa": gpa})
        with col2:
            st.markdown("#### Skills")
            skills_raw = st.text_area("Skills (comma separated)", key="b_skills", height=100,
                                      placeholder="Python, TensorFlow, Docker")
            st.markdown("#### Certifications")
            certs_raw = st.text_area("Certifications", key="b_certs", height=80,
                                     placeholder="AWS ML Specialty\nGoogle Cloud")

    with tab4:
        if st.button("Generate & Download PDF", use_container_width=True):
            data = {
                "name":     st.session_state.get("b_name",""),
                "title":    st.session_state.get("b_title",""),
                "email":    st.session_state.get("b_email",""),
                "phone":    st.session_state.get("b_phone",""),
                "linkedin": st.session_state.get("b_li",""),
                "github":   st.session_state.get("b_gh",""),
                "location": st.session_state.get("b_loc",""),
                "summary":  st.session_state.get("b_sum",""),
                "experience": exp_entries,
                "education":  edu_entries,
                "skills": [s.strip() for s in st.session_state.get("b_skills","").split(",") if s.strip()],
                "certifications": [c.strip() for c in st.session_state.get("b_certs","").splitlines() if c.strip()],
            }
            with st.spinner("Building PDF…"):
                pdf_bytes = build_resume_pdf(data)
            st.download_button(
                "Download Resume PDF",
                data=pdf_bytes,
                file_name="My_Resume.pdf",
                mime="application/pdf",
                use_container_width=True,
            )


# ══════════════════════════════════════════════════════════════════════════════
# MOCK INTERVIEW AI  (NEW)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Mock Interview":
    st.markdown("### Mock Interview")
    st.markdown("Practice interview questions tailored to your resume and receive immediate AI feedback.")

    if not st.session_state.resume_text:
        need_analysis()
    else:
        if not st.session_state.interview_questions:
            col1, col2, col3 = st.columns(3)
            role       = col1.text_input("Target Role", placeholder="Software Engineer")
            difficulty = col2.select_slider("Difficulty", ["Easy", "Medium", "Hard"], value="Medium")
            q_type     = col3.selectbox("Question Type", ["Mixed", "Technical", "Behavioral", "HR"])

            if st.button("Start Interview", use_container_width=True):
                if not role:
                    st.warning("Please enter your target role.")
                else:
                    with st.spinner("Generating interview questions…"):
                        raw = generate_interview_questions(
                            st.session_state.resume_text,
                            st.session_state.jd_text,
                            role, difficulty
                        )
                        qs = [q.strip() for q in raw.split("\n") if q.strip() and q[0].isdigit()]
                        if not qs:
                            qs = [q.strip() for q in raw.split("\n") if q.strip()][:5]
                    st.session_state.interview_questions = qs[:5]
                    st.session_state.interview_answers   = [""] * len(qs[:5])
                    st.session_state.current_q           = 0
                    st.session_state.interview_role      = role
                    st.rerun()
        else:
            qs   = st.session_state.interview_questions
            curr = st.session_state.current_q
            role = st.session_state.interview_role

            st.progress((curr) / len(qs))
            st.markdown(f"**Question {curr+1} of {len(qs)}** — {role}")
            st.markdown("---")
            st.markdown(f"### {qs[curr]}")
            st.markdown("")

            answer = st.text_area(
                "Your Answer:",
                height=160,
                placeholder="Type your response here…",
                key=f"ans_{curr}"
            )

            col1, col2, col3 = st.columns(3)

            if col1.button("Submit & Get Feedback"):
                if answer.strip():
                    with st.spinner("Analyzing answer…"):
                        feedback = get_interview_feedback(qs[curr], answer, role)
                    st.markdown("---")
                    st.markdown("#### AI Feedback")
                    st.info(feedback)
                    st.session_state.interview_answers[curr] = answer
                else:
                    st.warning("Please enter an answer before submitting.")

            if col2.button("Next Question"):
                if curr < len(qs) - 1:
                    st.session_state.current_q += 1
                    st.rerun()
                else:
                    st.warning("This is the final question. Finish interview to view summary.")

            if col3.button("Finish Interview"):
                st.success("Interview completed.")
                answered = sum(1 for a in st.session_state.interview_answers if a)
                st.metric("Questions Answered", f"{answered}/{len(qs)}")
                st.session_state.interview_questions = []
                st.session_state.current_q = 0
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# SALARY ESTIMATOR  (NEW)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Salary Estimator":
    st.markdown("### Salary Estimator")
    st.markdown("Estimate realistic salary ranges for target roles and locations.")

    col1, col2 = st.columns(2)
    role       = col1.text_input("Target Role", placeholder="Software Engineer")
    city       = col2.text_input("City", placeholder="Bangalore, Remote, India")
    experience = st.slider("Years of Experience", 0, 20, 0)

    if st.button("Estimate My Salary", use_container_width=True):
        if not role:
            st.warning("Please enter your target role.")
        else:
            with st.spinner("Analyzing market data…"):
                result = estimate_salary(
                    role, city, experience,
                    st.session_state.resume_skills
                )
            st.markdown("---")
            st.markdown(result)


# ══════════════════════════════════════════════════════════════════════════════
# LINKEDIN OPTIMIZER  (NEW)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "LinkedIn Optimizer":
    st.markdown("### LinkedIn Profile Optimizer")
    st.markdown("Optimize your LinkedIn headline, About section, and skills for target roles.")

    if not st.session_state.resume_text:
        need_analysis()
    else:
        target_role = st.text_input(
            "Target Role for LinkedIn",
            placeholder="Machine Learning Engineer"
        )
        if st.button("Optimize My LinkedIn", use_container_width=True):
            if not target_role:
                st.warning("Please enter your target role.")
            else:
                with st.spinner("Optimizing LinkedIn content…"):
                    result = optimize_linkedin(
                        st.session_state.resume_text,
                        target_role
                    )
                st.markdown("---")
                st.markdown(result)
                st.download_button(
                    "Download LinkedIn Content",
                    data=result,
                    file_name="linkedin_optimized.txt",
                    mime="text/plain"
                )


# ══════════════════════════════════════════════════════════════════════════════
# REAL-TIME TAILORING  (NEW)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Real-time Tailoring":
    st.markdown("### Real-time Resume Tailoring")
    st.markdown("Tailor your resume to a target job description in one click.")

    if not st.session_state.resume_text:
        need_analysis()
    elif not st.session_state.jd_text:
        st.warning("Please paste a Job Description in the sidebar.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Your Current Resume")
            st.text_area("", value=st.session_state.resume_text[:800] + "...",
                         height=200, disabled=True, label_visibility="collapsed")
        with col2:
            st.markdown("#### Target Job Description")
            st.text_area("", value=st.session_state.jd_text[:800] + "...",
                         height=200, disabled=True, label_visibility="collapsed")

        st.markdown("---")
        if st.button("Tailor My Resume", use_container_width=True):
            with st.spinner("Tailoring resume…"):
                result = realtime_resume_tailor(
                    st.session_state.resume_text,
                    st.session_state.jd_text
                )
            st.markdown("### Tailoring Results")
            st.markdown(result)
            st.download_button(
                "Download Tailoring Report",
                data=result,
                file_name="resume_tailoring_report.txt",
                mime="text/plain"
            )


# ══════════════════════════════════════════════════════════════════════════════
# APPLICATION TRACKER  (NEW)
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Application Tracker":
    st.markdown("### Application Tracker")
    st.markdown("Track all your job applications in one place.")

    # Stats
    apps = st.session_state.applications
    if apps:
        df = pd.DataFrame(apps)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Applied",  len(df))
        c2.metric("Interviews",     len(df[df.status.isin(["Interview Scheduled","Interview Done"])]))
        c3.metric("Offers",         len(df[df.status == "Offer Received"]))
        c4.metric("Rejected",       len(df[df.status == "Rejected"]))
        st.markdown("---")

    # Add new application
    with st.expander("Add New Application", expanded=not apps):
        col1, col2 = st.columns(2)
        company  = col1.text_input("Company Name", placeholder="Google", key="app_co")
        role     = col2.text_input("Role Applied",  placeholder="Software Engineer", key="app_role")
        col3, col4 = st.columns(2)
        status   = col3.selectbox("Current Status", [
            "Applied", "Interview Scheduled", "Interview Done",
            "Offer Received", "Rejected", "Waitlisted"
        ], key="app_status")
        date     = col4.date_input("Applied Date", key="app_date")
        col5, col6 = st.columns(2)
        salary   = col5.text_input("Expected CTC", placeholder="12 LPA", key="app_sal")
        source   = col6.selectbox("Applied Via", ["LinkedIn", "Naukri", "Company Website", "Referral", "Other"], key="app_src")
        notes    = st.text_area("Notes", placeholder="HR name, next steps, follow-up date...", key="app_notes")

        if st.button("Add Application", use_container_width=True):
            if company and role:
                st.session_state.applications.append({
                    "company": company, "role": role, "status": status,
                    "date": str(date), "salary": salary,
                    "source": source, "notes": notes
                })
                st.success(f"{company} — {role} added")
                st.rerun()

    # Display applications
    if apps:
        st.markdown("### All Applications")
        status_filter = st.selectbox("Filter by Status", ["All"] + ["Applied","Interview Scheduled","Interview Done","Offer Received","Rejected","Waitlisted"])

        filtered = apps if status_filter == "All" else [a for a in apps if a["status"] == status_filter]

        for i, app in enumerate(filtered):
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                col1.write(f"{app['company']} — {app['role']}")
                col2.write(f"{app['date']}")
                col3.write(f"{app['status']}")
                if col4.button("Delete", key=f"del_{i}"):
                    idx = st.session_state.applications.index(app)
                    st.session_state.applications.pop(idx)
                    st.rerun()
                if app.get("notes"):
                    st.caption(f"{app['notes']}")
                st.markdown("---")

        # Export
        if st.button("Export as CSV"):
            csv = pd.DataFrame(apps).to_csv(index=False)
            st.download_button(
                "Download CSV",
                data=csv,
                file_name="job_applications.csv",
                mime="text/csv"
            )


# ═══════════════════════════════════════════════════════════════════════════════
# MY RESUMES  (NEW)
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "My Resumes":
    st.markdown("### My Resumes")
    st.markdown("Save and manage multiple versions of your resume for different target roles.")

    uid = st.session_state["uid"]

    # Save current resume section
    if st.session_state.resume_text:
        with st.expander("Save Current Resume", expanded=True):
            col1, col2 = st.columns(2)
            save_name = col1.text_input("Resume Name", placeholder="e.g., ML Engineer v2", key="save_resume_name")
            save_role = col2.text_input("Target Role", placeholder="e.g., ML Engineer, SDE", key="save_resume_role")

            ats_score = st.session_state.ats_report["overall"] if st.session_state.ats_report else 0
            st.caption(f"Current ATS Score: {ats_score}%")

            if st.button("Save Resume", use_container_width=True):
                if save_name and save_role:
                    db.save_resume(uid, save_name, save_role, st.session_state.resume_text, ats_score)
                    st.success(f"Saved as '{save_name}' for {save_role}")
                    st.rerun()
                else:
                    st.warning("Please enter both a name and target role.")
    else:
        st.info("Upload a resume in the sidebar to save it.")

    st.markdown("---")

    # List saved resumes
    st.markdown("#### Saved Resumes")
    saved = db.list_saved_resumes(uid)

    if not saved:
        st.info("No saved resumes yet. Save your current resume above.")
    else:
        for resume in saved:
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([3, 2, 1, 1, 1])
                col1.write(f"**{resume['name']}**")
                col2.write(f"{resume['role']}")
                col3.write(f"{resume['ats_score']}%")
                col4.write(f"{pd.to_datetime(resume['created_at'], unit='s').strftime('%Y-%m-%d')}")

                if col5.button("Load", key=f"load_{resume['id']}"):
                    st.session_state.resume_text = resume['resume_text']
                    st.session_state.sections = detect_sections(resume['resume_text'])
                    st.session_state.contact_info = extract_contact_info(resume['resume_text'])
                    st.session_state.resume_skills = extract_skills_from_text(resume['resume_text'])
                    st.session_state.analyzed = False
                    st.success(f"Loaded '{resume['name']}' as active resume")
                    st.rerun()

                # Rename and Delete buttons in an expander
                with st.expander("Options", expanded=False):
                    new_name = st.text_input("New name", value=resume['name'], key=f"rename_{resume['id']}")
                    rc1, rc2 = st.columns(2)
                    if rc1.button("Rename", key=f"do_rename_{resume['id']}"):
                        if new_name and new_name != resume['name']:
                            db.rename_saved_resume(uid, resume['id'], new_name)
                            st.success("Renamed")
                            st.rerun()
                    if rc2.button("Delete", key=f"do_delete_{resume['id']}", type="secondary"):
                        db.delete_saved_resume(uid, resume['id'])
                        st.success("Deleted")
                        st.rerun()

                st.markdown("---")
