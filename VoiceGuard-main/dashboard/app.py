import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import streamlit as st
from dashboard.pages.components import API, PAGES, api
from dashboard.pages import overview,monitoring,violation_analytics,policy_management,batch_audit,system_health

st.set_page_config(page_title="VoiceGuard | Safety Monitor",page_icon="VG",layout="wide")
st.markdown("<style>.block-container{padding-top:1.4rem}.vg-title{font-size:2rem;font-weight:700}.vg-muted{color:#62748a}</style>",unsafe_allow_html=True)
st.markdown('<div class="vg-title">VoiceGuard</div><div class="vg-muted">AI voice agent safety, policy and invariant monitoring</div>',unsafe_allow_html=True)
page=st.sidebar.radio("Workspace",PAGES); st.sidebar.caption(f"Backend - {API}")
try:
    if page == PAGES[0]:
        overview.render(api("/api/v1/analytics/overview").json())
    elif page == PAGES[1]:
        monitoring.render()
    elif page == PAGES[2]:
        violation_analytics.render(api("/api/v1/analytics/overview").json())
    elif page == PAGES[3]:
        policy_management.render()
    elif page == PAGES[4]:
        batch_audit.render()
    else:
        system_health.render()
except Exception as exc:
    st.error(f"Backend unavailable: {exc}")
    st.stop()
