import pandas as pd
import streamlit as st
from .components import api

def render():
    st.header("Call Monitoring")
    filters=st.columns(3); search=filters[0].text_input("Search call_id")
    agent_rows=api("/api/v1/agents?limit=1000").json(); agents=sorted({row["agent_id"] for row in agent_rows})
    agent=filters[1].selectbox("Agent",["All"]+agents); levels=["SAFE","LOW RISK","MEDIUM RISK","HIGH RISK","CRITICAL RISK"]
    risk=filters[2].selectbox("Risk level",["All"]+levels); offset=st.number_input("Page offset",min_value=0,step=100)
    params={"limit":100,"offset":int(offset)}
    if search: params["search"]=search
    if agent!="All": params["agent_id"]=agent
    if risk!="All": params["risk_level"]=risk
    records=api("/api/v1/calls",params=params).json(); st.caption(f"Showing {len(records)} conversations - 100 per page")
    st.dataframe(pd.DataFrame([{key:row[key] for key in ("call_id","agent_id","timestamp","risk_score","risk_category")} for row in records]),use_container_width=True,hide_index=True)
    if not records: return
    selected=st.selectbox("Open conversation",[row["call_id"] for row in records]); detail=api("/api/v1/calls/"+selected).json()
    st.subheader(f"Transcript - {selected} - {detail['risk_category']} ({detail['risk_score']}/100)")
    flags={}
    for violation in detail["violations"]:
        if violation.get("message_index") is not None: flags.setdefault(violation["message_index"],[]).append(violation)
    for index,message in enumerate(detail["messages"]):
        with st.container(border=True):
            st.markdown(f"**{message['speaker'].title()}**")
            if index in flags:
                st.markdown(f":red-background[{message['text']}]")
                for violation in flags[index]:
                    st.error(f"{violation['policy_category']} - {violation['severity']} - {violation['explanation']}")
                    st.caption(f"Rule {violation['detection_rule_id']} - Corrective action: {violation['recommended_action']}")
            else: st.write(message["text"])
