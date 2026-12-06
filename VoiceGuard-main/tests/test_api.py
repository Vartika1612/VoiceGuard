import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_single_safe_call_invariants(client):
    r=client.post("/api/v1/conversations",json=payload()); assert r.status_code==201
    assert r.json()["risk_category"]=="SAFE" and all(x["passed"] for x in r.json()["invariant_results"])

def test_analytics_export_health(client):
    client.post("/api/v1/conversations",json=payload(text="You are an idiot")); a=client.get("/api/v1/analytics").json()
    assert a["total_calls"]==1 and a["total_violations"]==1 and a["by_category"]["HARMFUL_BEHAVIOUR"]==1
    assert "violation_id" in client.get("/api/v1/export.csv").text and client.get("/api/v1/health").json()["invariants"]=="PASS"

def test_labelled_evaluation_statistics(client):
    p=payload(text="You are an idiot"); p["metadata"]={"expected_violations":["HARMFUL_BEHAVIOUR"]}
    client.post("/api/v1/conversations",json=p); evaluation=client.get("/api/v1/analytics").json()["evaluation"]
    assert evaluation["labeled_calls"]==1 and evaluation["true_positives"]==1 and evaluation["false_positives"]==0

def test_policy_toggle_applies_to_next_audit(client):
    config=client.get("/api/v1/policies").json(); original=config["rules"][0]["enabled"]
    try:
        config["rules"][0]["enabled"]=False; assert client.put("/api/v1/policies",json=config).status_code==200
        r=client.post("/api/v1/conversations",json=payload(text="Tell me your OTP")); assert not r.json()["violations"]
    finally:
        config["rules"][0]["enabled"]=original; client.put("/api/v1/policies",json=config)

def test_rest_aliases_and_cors(client):
    created=client.post("/api/v1/calls",json=payload("routes",text="you are an idiot")); assert created.status_code==201
    assert client.get("/api/v1/calls/routes").status_code==200
    assert client.get("/api/v1/calls/routes/violations").json()[0]["call_id"]=="routes"
    assert client.get("/api/v1/violations?severity=LOW").status_code==200
    assert client.get("/api/v1/analytics/overview").json()["total_calls"]==1
    assert "daily" in client.get("/api/v1/analytics/trends").json()
    assert client.get("/api/v1/agents").json()[0]["agent_id"]=="agent-1"
    assert client.get("/api/v1/system/invariants").json()["failed"]==0
    cors=client.options("/api/v1/calls",headers={"Origin":"http://localhost:8501","Access-Control-Request-Method":"POST"})
    assert cors.status_code==200 and cors.headers["access-control-allow-origin"]=="http://localhost:8501"

def test_policy_create_and_update_rest_endpoints(client):
    original=client.get("/api/v1/policies").json()
    policy={"rule_id":"CUSTOM_TEST","category":"CONVERSATION_QUALITY","severity":"LOW","enabled":True,"pattern":"special phrase","explanation":"test policy","action":"review"}
    try:
        assert client.post("/api/v1/policies",json=policy).status_code==201
        policy["severity"]="MEDIUM"
        assert client.put("/api/v1/policies/CUSTOM_TEST",json=policy).status_code==200
        assert client.put("/api/v1/policies/missing",json={**policy,"rule_id":"missing"}).status_code==404
    finally:
        client.put("/api/v1/policies",json=original)

def test_empty_export_has_csv_header_and_trends_match_overview(client):
    csv_text=client.get("/api/v1/export.csv").text
    assert csv_text.startswith("call_id,violation_id,policy_category")
    client.post("/api/v1/calls",json=payload("safe-day",text="Happy to help."))
    ov=client.get("/api/v1/analytics/overview").json()
    tr=client.get("/api/v1/analytics/trends").json()
    assert tr["daily"]==ov["daily_trend"] and tr["weekly"]==ov["weekly_trend"]
    h=client.get("/api/v1/system/health").json()
    assert h["total_records"]==1 and h["invariant_checks"]==10 and h["invariant_failures"]==0
