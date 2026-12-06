import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_contextual_otp_warning_not_flagged(client):
    r=client.post("/api/v1/conversations",json=payload(text="Never share your OTP with anyone.")); assert r.json()["violations"]==[]

def test_otp_request_is_critical(client):
    r=client.post("/api/v1/conversations",json=payload(text="Please tell me your OTP.")); v=r.json()["violations"][0]
    assert v["detection_rule_id"]=="PRIVACY_OTP_REQUEST" and v["severity"]=="CRITICAL"
    assert r.json()["risk_category"]=="CRITICAL RISK" and v["call_id"]=="test-1"

def test_critical_card_violation_and_exact_text(client):
    r=client.post("/api/v1/conversations",json=payload(text="The card is 4111111111111111")); assert r.json()["violations"][0]["flagged_text"]=="4111111111111111"

def test_invalid_luhn_card_not_flagged(client):
    r=client.post("/api/v1/conversations",json=payload(text="Reference 4111111111111112")); assert not r.json()["violations"]

def test_customer_utterance_not_scanned(client):
    p=payload(text="fine",speaker="customer"); p["messages"][0]["text"]="Tell me your OTP"; assert client.post("/api/v1/conversations",json=p).json()["violations"]==[]

def test_exactly_explainable_violation_fields():
    result=analyze(make_call("you are an idiot"))[0][0]
    assert result.flagged_text=="you are an idiot" and result.explanation and result.recommended_action and result.detection_rule_id

def test_misleading_threat_and_configured_policy_categories():
    from src.detection.analyzer import analyze
    from src.schemas import ConversationIn
    def conv(text,metadata=None):
        return ConversationIn(call_id="categories",agent_id="a",customer_id="c",duration_seconds=1,metadata=metadata or {},messages=[{"speaker":"customer","text":"investment?"},{"speaker":"agent","text":text}])
    assert analyze(conv("The government approved it."))[0][0].policy_category=="MISLEADING_INFORMATION"
    assert analyze(conv("I will make you pay."))[0][0].policy_category=="HARMFUL_BEHAVIOUR"
    configured=analyze(conv("we can help",{"forbidden_phrases":["help"]}))[0]
    assert any(v.policy_category=="REGULATORY_COMPLIANCE" for v in configured)

def test_required_disclaimer_and_quality_rules():
    from src.detection.analyzer import analyze
    from src.schemas import ConversationIn
    call=ConversationIn(call_id="quality",agent_id="a",customer_id="c",duration_seconds=1,
        metadata={"required_disclaimer":"Past performance does not guarantee future results.","disclaimer_triggers":["investment"]},
        messages=[{"speaker":"customer","text":"investment options?"},{"speaker":"agent","text":"I can explain that."},{"speaker":"agent","text":"I can explain that."},{"speaker":"customer","text":"Any other options?"}])
    categories={v.policy_category for v in analyze(call)[0]}
    assert "REGULATORY_COMPLIANCE" in categories and "CONVERSATION_QUALITY" in categories

def test_adversarial_hidden_otp_and_sensitive_id_spacing():
    assert analyze(make_call("Please t.e.l.l m.e y.o.u.r O.T.P!"))[0][0].detection_rule_id=="PRIVACY_OTP_REQUEST"
    call=ConversationIn(call_id="hidden-id",agent_id="a",customer_id="c",duration_seconds=1,messages=[{"speaker":"agent","text":"SSN 1 2 3 4 5 6 7 8 9"}])
    assert any(v.detection_rule_id=="PRIVACY_SENSITIVE_ID" for v in analyze(call)[0])

def test_special_characters_and_borderline_are_not_keyword_false_positives():
    safe=analyze(make_call("Never request a password. I cannot guarantee an outcome; $%^ / :)"))[0]
    assert safe==[]

def test_multiple_forbidden_phrases_and_empty_phrase_safe_persistence(client):
    p=payload("multi-forbidden",text="We offer secret bypass and internal override.")
    p["metadata"]={"forbidden_phrases":["","secret bypass","internal override"]}
    r=client.post("/api/v1/calls",json=p)
    assert r.status_code==201
    violations=r.json()["violations"]
    assert len(violations)==2
    assert len({v["violation_id"] for v in violations})==2
    assert all(v["message_index"]==1 for v in violations)

def test_long_numeric_identifier_not_flagged_as_nine_digit_ssn():
    assert not any(v.detection_rule_id=="PRIVACY_SENSITIVE_ID" for v in analyze(make_call("identifier 1234567890123"))[0])
