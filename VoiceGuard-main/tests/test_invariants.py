import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_duplicate_call_rejected_and_not_reprocessed(client):
    client.post("/api/v1/conversations",json=payload()); assert client.post("/api/v1/conversations",json=payload()).status_code==409
    assert len(client.get("/api/v1/audits").json())==1

def test_invalid_input_does_not_persist(client):
    p=payload(); p["messages"]=[{"speaker":"bot","text":"bad"}]
    assert client.post("/api/v1/conversations",json=p).status_code==422 and client.get("/api/v1/audits").json()==[]

def test_transaction_failure_rolls_back(monkeypatch,client):
    from sqlalchemy.orm import Session
    from sqlalchemy.exc import OperationalError
    def fail_commit(self): raise OperationalError("commit",{},RuntimeError("injected failure"))
    monkeypatch.setattr(Session,"commit",fail_commit)
    response=client.post("/api/v1/calls",json=payload("rollback"))
    assert response.status_code==503
    monkeypatch.undo()
    assert client.get("/api/v1/calls").json()==[]

def test_concurrent_duplicate_ingestion_is_serialized(client):
    from concurrent.futures import ThreadPoolExecutor
    clients=[TestClient(app),TestClient(app)]
    def post(c):
        with c: return c.post("/api/v1/calls",json=payload("parallel")).status_code
    with ThreadPoolExecutor(max_workers=2) as pool: statuses=list(pool.map(post,clients))
    assert sorted(statuses)==[201,409]
    assert len(client.get("/api/v1/calls").json())==1
