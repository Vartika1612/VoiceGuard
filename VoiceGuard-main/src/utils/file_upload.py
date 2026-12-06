import csv
import io
import json
from fastapi import HTTPException
from ..config import MAX_UPLOAD_BYTES,MAX_UPLOAD_CALLS
from ..schemas import ConversationIn

def parse_conversation_file(raw:bytes,filename:str):
    if len(raw)>MAX_UPLOAD_BYTES: raise HTTPException(413,"Upload exceeds 20 MB limit")
    try:
        suffix=filename.lower()
        if suffix.endswith(".json"):
            data=json.loads(raw.decode("utf-8-sig"))
            if isinstance(data,dict) and "examples" in data:
                records=[example["conversation"] for example in data["examples"] if example.get("expected_valid",True)]
            else: records=data.get("conversations",[]) if isinstance(data,dict) else data
        elif suffix.endswith(".csv"):
            records=[]
            for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
                item={key:value for key,value in row.items() if value not in (None,"")}
                for key in ("messages","metadata","expected_violations"):
                    if key in item: item[key]=json.loads(item[key])
                if "expected_violations" in item: item.setdefault("metadata",{})["expected_violations"]=item.pop("expected_violations")
                if "transcript" in item and "messages" not in item: item["messages"]=[{"speaker":"agent","text":item.pop("transcript")}]
                if "duration_seconds" in item: item["duration_seconds"]=int(item["duration_seconds"])
                records.append(item)
        else: raise HTTPException(415,"Upload a .csv or .json file")
        if not isinstance(records,list) or not records: raise HTTPException(422,"File must contain conversations")
        if len(records)>MAX_UPLOAD_CALLS: raise HTTPException(413,"A file may contain at most 10,000 conversations")
        return [ConversationIn.model_validate(record) for record in records]
    except HTTPException: raise
    except Exception as exc: raise HTTPException(422,f"Malformed or invalid conversation file: {exc}") from exc
