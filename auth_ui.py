"""Streamlit login gate shared by all pages."""
import streamlit as st
import db


def require_login() -> int:
    if st.session_state.get("uid"):
        with st.sidebar:
            st.caption(f"Signed in: {st.session_state.get('email', '')}")
            if st.button("Log out"):
                st.session_state.clear(); st.rerun()
        return st.session_state["uid"]
    st.title("ResumeIQ")
    tab_in, tab_up = st.tabs(["Log in", "Sign up"])
    with tab_in:
        e, p = st.text_input("Email", key="li_e"), st.text_input("Password", type="password", key="li_p")
        if st.button("Log in"):
            uid, err = db.login(e, p)
            if uid: st.session_state.update(uid=uid, email=e.strip().lower()); st.rerun()
            else: st.error(err)
    with tab_up:
        e, p = st.text_input("Email", key="su_e"), st.text_input("Password (8+ chars, letters + numbers)", type="password", key="su_p")
        if st.button("Create account"):
            uid, err = db.signup(e, p)
            if uid: st.session_state.update(uid=uid, email=e.strip().lower()); st.rerun()
            else: st.error(err)
    st.stop()
