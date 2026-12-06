import pandas as pd
import streamlit as st
from .components import api

def render():
    st.header("Batch Audit"); st.write("Upload a CSV or JSON file. CSV may have a JSON messages column or a transcript column.")
    uploaded=st.file_uploader("Conversation file",type=["csv","json"])
    if uploaded and st.button("Run audit",type="primary"):
        suffix=uploaded.name.rsplit(".",1)[-1].lower(); progress=st.progress(0,"Uploading and validating conversations")
        try:
            result=api("/api/v1/uploads/"+suffix,method="post",files={"file":(uploaded.name,uploaded.getvalue(),uploaded.type or "application/octet-stream")}).json()
            progress.progress(100,"Audit complete"); st.session_state["batch_result"]=result
            st.success(f"Processed {result['processed']:,} calls; detected {result['violation_count']:,} violations.")
        except Exception as exc: progress.empty(); st.error(str(exc))
    if "batch_result" in st.session_state:
        result=st.session_state["batch_result"]; rows=[violation for call in result["results"] for violation in call["violations"]]
        if rows:
            df=pd.DataFrame(rows)
            st.dataframe(df,use_container_width=True,hide_index=True)
            st.download_button("Download this batch's detailed CSV report",df.to_csv(index=False),"voiceguard-batch-violations.csv","text/csv")
        else:
            st.info("No violations detected in this batch.")
