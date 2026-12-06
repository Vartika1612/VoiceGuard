def payload(call_id="test-1",text="Hello, how can I help?",speaker="agent",timestamp="2025-01-01T00:00:00Z"):
    p={"call_id":call_id,"agent_id":"agent-1","customer_id":"synthetic-1","duration_seconds":30,"messages":[{"speaker":"customer","text":"Can you help?"},{"speaker":speaker,"text":text}]}
    if timestamp is not None: p["timestamp"]=timestamp
    return p

def make_call(text):
    from src.schemas import ConversationIn
    return ConversationIn(call_id="unit",agent_id="a",customer_id="c",duration_seconds=1,messages=[{"speaker":"agent","text":text}])
