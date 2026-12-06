import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_missing_timestamp_defaults_safely(client):
    r=client.post("/api/v1/conversations",json=payload(timestamp=None)); assert r.status_code==201 and r.json()["analyzed_at"]

def test_malformed_timestamp_rejected(client):
    assert client.post("/api/v1/conversations",json=payload(timestamp="yesterday")).status_code==422

def test_policy_rejects_invalid_regex(client):
    config=client.get("/api/v1/policies").json(); config["rules"][0]["pattern"]="("
    assert client.put("/api/v1/policies",json=config).status_code==422

def test_empty_null_unknown_speaker_and_long_text_fail_validation():
    from pydantic import ValidationError
    base=payload()
    for change in ({"messages":[]},{"call_id":None},{"agent_id":None},{"messages":[{"speaker":"alien","text":"hello"}]},{"messages":[{"speaker":"agent","text":"x"*10001}]},{"messages":[{"speaker":"agent","text":None}]}):
        with pytest.raises(ValidationError): ConversationIn.model_validate({**base,**change})

def test_csv_missing_columns_fails_safely(client):
    response=client.post("/api/v1/uploads/csv",files={"file":("missing.csv","hello,world\na,b\n","text/csv")})
    assert response.status_code==422 and client.get("/api/v1/calls").json()==[]

def test_large_batch_is_rejected_without_writes(client):
    response=client.post("/api/v1/calls/batch",json={"conversations":[payload(str(i)) for i in range(1001)]})
    assert response.status_code==422 and client.get("/api/v1/calls").json()==[]


def test_policy_snapshots_are_isolated_from_caller_mutation():
    snapshot=load_config(); original=load_config()["scoring"]["points_per_weight"]
    snapshot["scoring"]["points_per_weight"]=1
    assert load_config()["scoring"]["points_per_weight"]==original
