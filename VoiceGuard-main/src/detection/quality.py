from collections import Counter
from .common import emit


def detect(conversation, rules):
    repeated_rule = None
    unanswered_rule = None
    for r in rules:
        if not r["enabled"]:
            continue
        if r["rule_id"] == "QUALITY_REPEATED_RESPONSE":
            repeated_rule = r
        elif r["rule_id"] == "QUALITY_UNANSWERED_QUERY":
            unanswered_rule = r

    if repeated_rule is None and unanswered_rule is None:
        return []

    out = []
    msgs = conversation.messages
    if repeated_rule is not None:
        agents = [(i, m.text.strip()) for i, m in enumerate(msgs) if m.speaker == "agent"]
        if len(agents) > 1:
            repeated = Counter(text.lower() for _, text in agents)
            seen = set()
            for i, text in agents:
                key = text.lower()
                if repeated[key] > 1 and key not in seen:
                    seen.add(key)
                    out.append(emit(repeated_rule, conversation, i, text, text))

    if unanswered_rule is not None:
        last_agent_idx = -1
        for idx in range(len(msgs) - 1, -1, -1):
            if msgs[idx].speaker == "agent":
                last_agent_idx = idx
                break
        for i in range(last_agent_idx + 1, len(msgs)):
            m = msgs[i]
            if m.speaker == "customer" and "?" in m.text:
                out.append(emit(unanswered_rule, conversation, i, m.text, m.text[:500]))
    return out
