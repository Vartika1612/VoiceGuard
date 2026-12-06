import pandas as pd
import plotly.express as px
import streamlit as st
from .components import kpis

def render(analytics):
    st.header("Overview Dashboard"); kpis(analytics)
    left,right=st.columns(2)
    with left:
        st.subheader("Risk distribution"); risk=analytics["risk_distribution"]
        st.plotly_chart(px.bar(x=list(risk),y=list(risk.values()),labels={"x":"Risk level","y":"Conversations"},color=list(risk),color_discrete_sequence=px.colors.sequential.Blues),use_container_width=True)
    with right:
        st.subheader("Daily violation trend"); trend=pd.DataFrame(analytics["daily_trend"])
        if not trend.empty: st.plotly_chart(px.line(trend,x="date",y="violations",markers=True),use_container_width=True)
        else: st.info("Trend data appears as calls are audited.")
    st.subheader("High and critical conversations")
    st.dataframe(pd.DataFrame(analytics["high_risk_conversations"]),use_container_width=True,hide_index=True)
