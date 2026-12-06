from .common import rule_match, emit


def detect(conversation, rules):
    misleading_rules = [r for r in rules if r["enabled"] and r["category"] == "MISLEADING_INFORMATION"]
    if not misleading_rules:
        return []
    out = []
    for i, m in enumerate(conversation.messages):
        if m.speaker != "agent":
            continue
        text = m.text
        for r in misleading_rules:
            match = rule_match(r, text)
            if match and not (
                r["rule_id"] == "MISLEADING_GUARANTEE"
                and "cannot " in text[max(0, match.start() - 30):match.start()].lower()
            ):
                out.append(emit(r, conversation, i, text[match.start():match.end()], match.group()))
    return out
