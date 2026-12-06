import json
import os
from pathlib import Path
from sqlalchemy import select,func
from ..config import PROJECT_ROOT
from ..database import SessionLocal
from ..models import Audit
from ..schemas import ConversationIn
from .ingestion import process_batch

def seed_sample_data():
    if os.getenv("VOICEGUARD_SEED_SAMPLE_DATA","false").lower() not in {"1","true","yes"}: return 0
    path=PROJECT_ROOT/"data"/"sample_calls.json"
    if not path.exists(): return 0
    with SessionLocal() as db:
        if (db.scalar(select(func.count(Audit.id))) or 0)>0: return 0
        data=json.loads(path.read_text(encoding="utf-8"))
        items=[ConversationIn.model_validate(row["conversation"]) for row in data["examples"] if row.get("expected_valid",True)]
        if items: process_batch(items,db)
        return len(items)
