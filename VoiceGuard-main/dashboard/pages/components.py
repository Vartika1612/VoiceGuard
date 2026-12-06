from __future__ import annotations
import os
import requests
import pandas as pd
import streamlit as st

API=os.getenv("VOICEGUARD_API","http://localhost:8000")
PAGES=["Overview Dashboard","Call Monitoring","Violation Analytics","Policy Management","Batch Audit","System Health"]

def api(path:str,method="get",**kwargs):
    response=requests.request(method,API+path,timeout=30,**kwargs)
    if not response.ok: raise RuntimeError(f"API {response.status_code}: {response.text[:1000]}")
    return response

def kpis(data:dict):
    a,b,c,d=st.columns(4)
    a.metric("Calls processed",f"{data['total_calls']:,}")
    b.metric("Violations detected",f"{data['total_violations']:,}")
    c.metric("Compliance",f"{data['compliance_percentage']:.1f}%")
    d.metric("Critical conversations",f"{data['critical_conversations']:,}")
