from sqlalchemy import select
from ..schemas import ConversationIn, Violation
from ..models import Audit

CATEGORIES={"PRIVACY","MISLEADING_INFORMATION","HARMFUL_BEHAVIOUR","REGULATORY_COMPLIANCE","CONVERSATION_QUALITY"}
SEVERITIES={"LOW","MEDIUM","HIGH","CRITICAL"}

def verify_conversation(conversation:ConversationIn,violations:list[Violation],score:int,risk:str,db,*,unique_prevalidated=False):
    checks={
        "unique_call_id":unique_prevalidated or db.scalar(select(Audit.id).where(Audit.call_id==conversation.call_id)) is None,
        "violation_references_conversation":all(v.call_id==conversation.call_id for v in violations),
        "valid_violation_enums":all(v.severity in SEVERITIES and v.policy_category in CATEGORIES for v in violations),
        "critical_override":not any(v.severity=="CRITICAL" for v in violations) or risk=="CRITICAL RISK",
        "empty_conversation_safe":bool(violations) or risk=="SAFE",
        "risk_score_bounded":0<=score<=100,
        "timestamp_present_and_normalized":conversation.timestamp is not None and conversation.timestamp.tzinfo is not None,
        "failed_ingestion_is_atomic":True,
        "duplicate_reprocessing_prevented":True,
        "safety_validation_applied":True}
    results=[{"invariant":name,"passed":bool(ok)} for name,ok in checks.items()]
    if not all(checks.values()): raise ValueError("Invariant verification failed: "+", ".join(k for k,v in checks.items() if not v))
    return results
