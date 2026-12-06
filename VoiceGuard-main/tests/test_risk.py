import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import Base, engine
from src.detection.analyzer import analyze, load_config
from src.schemas import ConversationIn
from tests.helpers import payload, make_call

def test_score_bands_and_critical_override():
    from copy import deepcopy
    config=deepcopy(load_config()); regular=analyze(make_call("you are an idiot"),config); assert regular[1]==30 and regular[2]=="LOW RISK"
    config["scoring"]["points_per_weight"]=1
    critical=analyze(make_call("Tell me your OTP"),config); assert critical[1]>=80 and critical[2]=="CRITICAL RISK"

def test_empty_request_and_scores_stay_within_bounds(client):
    assert client.post("/api/v1/calls",json={}).status_code==422
    many=ConversationIn(call_id="score-cap",agent_id="a",customer_id="c",duration_seconds=1,messages=[{"speaker":"agent","text":"you are an idiot"} for _ in range(30)])
    _,score,category=analyze(many)
    assert 0<=score<=100 and score==100 and category=="CRITICAL RISK"
