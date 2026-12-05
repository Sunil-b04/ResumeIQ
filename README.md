# ResumeIQ

**Analyze. Improve. Apply.**
An AI career platform that scores your resume against a job description, shows exactly which skills you are missing, and helps you rewrite, tailor and track applications in one place.

**Live demo:** [https://resumeiq-hyl69gm5rfvhhu2zss6ubu.streamlit.app/](https://resumeiq-hyl69gm5rfvhhu2zss6ubu.streamlit.app/)

![Dashboard](docs/screenshots/dashboard.png)

## Features

| Area | What it does |
| --- | --- |
| **ATS Analysis** | Scores a resume against a pasted job description with a breakdown for skills, impact, sections, format and keywords |
| **Skill Gap** | Lists matched and missing skills for the target role |
| **Career Match** | Suggests career paths that fit the resume |
| **Learning Roadmap** | Generates a study plan for the missing skills |
| **Resume Feedback** | Rewrites the summary, improves bullet points and drafts a cover letter |
| **Resume Chatbot** | Ask questions about your own resume |
| **Resume Builder** | Builds a downloadable resume PDF |
| **Mock Interview** | Generates interview questions and gives feedback on your answers |
| **Salary Estimator** | Estimates salary ranges for the target role |
| **LinkedIn Optimizer** | Suggests a headline, About section and skills |
| **Real-time Tailoring** | Tailors the resume to a specific job description |
| **Application Tracker** | Saves applications, filters by status and exports to CSV |
| **Live Jobs** | Job search page (set `RAPIDAPI_KEY` to enable live results) |

## Screenshots

| Resume Feedback | Application Tracker |
| --- | --- |
| ![Resume Feedback](docs/screenshots/resume-feedback.png) | ![Application Tracker](docs/screenshots/tracker.png) |

## Tech stack

- **Frontend / app:** Streamlit, Plotly, pandas
- **AI layer:** Groq API (open-source LLMs with model fallback)
- **NLP / ML:** scikit-learn for skill extraction and matching
- **Storage:** SQLite
- **Testing:** pytest

## Run locally

```bash
git clone https://github.com/Sunil-b04/ResumeIQ.git
cd ResumeIQ

python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env      # then add your keys
python -m streamlit run app.py
```

### Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | Yes | Powers all AI features. Get a free key at console.groq.com/keys |
| `RAPIDAPI_KEY` | No | Enables live job search |

Never commit your `.env` file. It is already listed in `.gitignore`.

## Project structure

```
app.py               Main Streamlit app and navigation
pages/               Extra pages (Job Match, Tracker)
ai_resume_coach.py   LLM-powered features (feedback, cover letter, interview, etc.)
ats_analyzer.py      ATS scoring
skill_extractor.py   Skill extraction and skill-gap logic
resume_parser.py     PDF text extraction and section detection
jd_matcher.py        Resume vs job description matching
job_search.py        Job search integration
resume_builder.py    Resume PDF generation
auth_ui.py, db.py    Login and database layer
tests/               Automated tests
```

## Run the tests

```bash
pytest -q
```

## Roadmap

- Multiple saved resume versions per user
- Multiple resume templates with ATS-friendly PDF export
- Public shareable resume link
- DOCX export
- Score history and progress charts

## Author

**Sunil Bhamkar**
[GitHub](https://github.com/Sunil-b04) · [LinkedIn](https://linkedin.com/in/sunilbhamkar-aiml)
