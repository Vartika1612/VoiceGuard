import pandas as pd
import plotly.express as px
import streamlit as st
from .components import kpis

def render(analytics):
    st.header("Violation Analytics"); kpis(analytics); left,right=st.columns(2)
    with left:
        st.subheader("Violations by policy category"); values=analytics["by_category"]
        if values: st.plotly_chart(px.pie(names=list(values),values=list(values.values()),hole=.45),use_container_width=True)
        else: st.info("No violations detected.")
    with right:
        st.subheader("Severity distribution"); values=analytics["by_severity"]
        if values: st.plotly_chart(px.bar(x=list(values),y=list(values.values()),color=list(values)),use_container_width=True)
        else: st.info("No violations detected.")
    st.subheader("Agent comparison"); st.dataframe(pd.DataFrame(analytics["by_agent"]),use_container_width=True,hide_index=True)
    st.subheader("Weekly trend"); weekly=pd.DataFrame(analytics["weekly_trend"])
    if not weekly.empty: st.plotly_chart(px.bar(weekly,x="week",y="violations"),use_container_width=True)
    st.subheader("Labelled evaluation statistics"); st.json(analytics["evaluation"])
