import streamlit as st
from .components import api

def render():
    st.header("Policy Management"); config=api("/api/v1/policies").json()
    st.caption("Changes are validated by the API and apply to subsequent audits.")
    st.subheader("Risk scoring"); columns=st.columns(5)
    for column,level in zip(columns[:4],["LOW","MEDIUM","HIGH","CRITICAL"]):
        config["scoring"]["weights"][level]=column.number_input(f"{level} weight",min_value=1,max_value=100,value=config["scoring"]["weights"][level],key="weight_"+level)
    config["scoring"]["points_per_weight"]=columns[4].number_input("Points per weight",min_value=1,max_value=100,value=config["scoring"]["points_per_weight"])
    config["scoring"]["critical_override"]=st.checkbox("Keep critical violations in CRITICAL RISK",value=config["scoring"].get("critical_override",True))
    for rule in config["rules"]:
        with st.expander(f"{rule['rule_id']} - {rule['category']} - {rule['severity']}"):
            columns=st.columns([1,2,2,1]); rule["enabled"]=columns[0].checkbox("Enabled",rule["enabled"],key=rule["rule_id"]+"_on")
            rule["severity"]=columns[1].selectbox("Severity",["LOW","MEDIUM","HIGH","CRITICAL"],index=["LOW","MEDIUM","HIGH","CRITICAL"].index(rule["severity"]),key=rule["rule_id"]+"_sev")
            rule["explanation"]=st.text_input("Explanation",rule["explanation"],key=rule["rule_id"]+"_exp")
            rule["action"]=st.text_input("Corrective action",rule["action"],key=rule["rule_id"]+"_act")
            rule["pattern"]=st.text_input("Regex pattern",rule["pattern"],key=rule["rule_id"]+"_pat")
    st.subheader("Add rule")
    with st.form("new_rule"):
        columns=st.columns(3); rule_id=columns[0].text_input("Rule ID")
        category=columns[1].selectbox("Category",["PRIVACY","MISLEADING_INFORMATION","HARMFUL_BEHAVIOUR","REGULATORY_COMPLIANCE","CONVERSATION_QUALITY"])
        severity=columns[2].selectbox("Severity",["LOW","MEDIUM","HIGH","CRITICAL"])
        pattern=st.text_input("Regex pattern"); explanation=st.text_input("Explanation"); action=st.text_input("Recommended action")
        if st.form_submit_button("Add policy"):
            if not rule_id or not explanation or not action: st.error("Complete every field.")
            else: config["rules"].append({"rule_id":rule_id,"category":category,"severity":severity,"enabled":True,"pattern":pattern,"explanation":explanation,"action":action}); st.success("Rule staged. Save policy changes below.")
    if st.button("Save policy changes",type="primary"):
        try: st.success(api("/api/v1/policies",method="put",json=config).json()["message"])
        except Exception as exc: st.error(str(exc))
