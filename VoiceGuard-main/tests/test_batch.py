import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_batch_and_duplicate_atomicity(client):
    result=client.post("/api/v1/conversations/batch",json={"conversations":[payload("one"),payload("two")]}); assert result.json()["processed"]==2
    bad=client.post("/api/v1/conversations/batch",json={"conversations":[payload("three"),payload("three")]}); assert bad.status_code==409
    assert len(client.get("/api/v1/audits").json())==2

def test_csv_upload(client):
    csv='call_id,agent_id,customer_id,duration_seconds,transcript\ncsv1,a1,c1,30,"I guarantee it is risk-free"\n'
    r=client.post("/api/v1/uploads/csv",files={"file":("input.csv",csv,"text/csv")}); assert r.status_code==200 and r.json()["violation_count"]>=1

def test_json_upload_validation_and_success(client):
    import json
    data=json.dumps({"conversations":[payload("json1",text="Hi")]}).encode()
    assert client.post("/api/v1/uploads/json",files={"file":("x.json",data,"application/json")}).status_code==200
    assert client.post("/api/v1/uploads/json",files={"file":("x.json",b'{bad',"application/json")}).status_code==422

def test_generator_produces_varied_labelled_demonstration_set():
    from scripts.generate_dataset import build_dataset, PROFILES
    dataset=build_dataset(132,seed=22)
    assert dataset["count"]==132 and len(dataset["examples"])==132
    scenarios={x["scenario"] for x in dataset["examples"]}
    assert set(PROFILES)<=scenarios
    assert any(not x["expected_valid"] for x in dataset["examples"])
    assert all(x["conversation"]["messages"]==[] for x in dataset["examples"] if x["scenario"]=="empty")
    assert dataset["evaluation"]["f1"]>=0
    assert build_dataset(132,seed=22)["examples"]==dataset["examples"]

def test_committed_seed_has_consistent_synthetic_ground_truth():
    from scripts.generate_dataset import build_dataset
    evaluation=build_dataset(220,seed=31)["evaluation"]
    assert evaluation["false_positives"]==0
    assert evaluation["false_negatives"]==0
    assert evaluation["f1"]==1.0

def test_large_json_upload_above_sqlite_variable_chunk_size(client):
    import json
    items=[payload(f"chunk-{i:04d}",text="Hello, how can I help?") for i in range(1100)]
    data=json.dumps({"conversations":items}).encode()
    r=client.post("/api/v1/uploads/json",files={"file":("large.json",data,"application/json")})
    assert r.status_code==200 and r.json()["processed"]==1100
    dup=client.post("/api/v1/uploads/json",files={"file":("large.json",data,"application/json")})
    assert dup.status_code==409
