import pandas as pd
import streamlit as st
import db
from auth_ui import require_login

st.set_page_config(page_title="Tracker | ResumeIQ", layout="wide")
uid = require_login()
st.header("Application Tracker")
apps = db.list_applications(uid)
if not apps:
    st.info("No applications yet. Analyze a job on the Job Match page and click Save.")
for a in apps:
    c = st.columns([3, 2, 1, 2, 1])
    c[0].write(f"**{a['company']}** · {a['role']}"); c[1].write(f"Match: {a['match_pct']}%")
    new = c[3].selectbox("Status", db.STATUSES, index=db.STATUSES.index(a["status"]), key=f"s{a['id']}", label_visibility="collapsed")
    if new != a["status"]: db.update_status(uid, a["id"], new); st.rerun()
    if c[4].button("Delete", key=f"d{a['id']}"): db.delete_application(uid, a["id"]); st.rerun()
h = db.score_history(uid)
if h:
    st.subheader("Score history")
    st.line_chart(pd.DataFrame(h)[["ats_score", "match_pct"]])
with st.expander("Danger zone"):
    if st.button("Delete my account and data"): db.delete_account(uid); st.session_state.clear(); st.rerun()
