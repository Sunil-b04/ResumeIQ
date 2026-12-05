# ResumeIQ: AI Career Intelligence Platform

Upload a resume and a job description. ResumeIQ scores ATS compatibility, finds skill gaps, and uses an LLM to
rewrite summaries, generate cover letters, interview questions and learning roadmaps.

## How it works
- **Parsing:** `resume_parser.py` (pdfminer) extracts text, sections and contact info
- **Scoring:** `ats_analyzer.py` blends keyword overlap with **TF-IDF cosine similarity (scikit-learn)**, plus format, section, impact and skill-gap scores
- **LLM coach:** `ai_resume_coach.py` calls **Groq (LLaMA 3.3 70B)** with retries and backoff
- **UI:** Streamlit (`app.py`)

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env        # add your free key from console.groq.com/keys
streamlit run app.py
pytest -q                   # run tests
```

## Deploy (Streamlit Community Cloud)
Settings → Secrets: `GROQ_API_KEY = "..."`. Never commit keys.

## Notes
- `job_search.py` shows **sample listings** unless `RAPIDAPI_KEY` is set.
- Roadmap: FastAPI backend, React frontend, evaluation set for scoring quality.
