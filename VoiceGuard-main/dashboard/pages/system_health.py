import streamlit as st
from .components import api

def render():
    st.header("System Health"); status=api("/api/v1/system/health").json(); first,second,third=st.columns(3)
    first.metric("API status",status["status"].upper()); second.metric("Stored records",status["total_records"]); third.metric("Average processing / call",f"{status['average_processing_ms']:.3f} ms")
    st.subheader("Invariant verification"); st.success(f"{status['invariants']} - {status['invariant_failures']} failed stored checks")
    st.write("Each accepted audit records checks for unique call ID, violation references and enums, critical override, safe empty findings, score bounds, timestamp validity, atomic ingestion, duplicate prevention, and execution of safety analysis.")
    st.json(api("/api/v1/system/invariants").json())
